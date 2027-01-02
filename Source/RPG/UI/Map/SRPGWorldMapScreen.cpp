#include "UI/Map/SRPGWorldMapScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGKeys.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Map/RPGMapSheet.h"
#include "UI/Shell/RPGShellComponent.h"

#define LOCTEXT_NAMESPACE "RPGWorldMap"

namespace RPGWorldMapPrivate
{
	/** Where the panel lies in the field: a little larger than what the frame leaves free, so that it runs on behind the wood. */
	const FVector2f SheetCorner(48.f, 39.f);
	const FVector2f SheetSize(864.f, 486.f);
	constexpr int32 SlipWidth = 250;
	constexpr int32 SlipHeight = 182;
	constexpr int32 ButtonWidth = 98;
	constexpr int32 ButtonHeight = 26;
	/** Half the side of the square around a fire that answers the mouse. */
	constexpr float FireReach = 14.f;
	constexpr float HoldReach = 22.f;

	const FLinearColor FireLight(FColor(255, 130, 40));
	const FLinearColor GraveLight(FColor(110, 170, 230));
}

UActorComponent* SRPGWorldMapScreen::FindProgress(const UWorld* InWorld)
{
	const APlayerController* Player = InWorld ? InWorld->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (Pawn)
	{
		for (UActorComponent* Component : Pawn->GetComponents())
		{
			if (Cast<IRPGWorldProgress>(Component))
			{
				return Component;
			}
		}
	}
	return nullptr;
}

bool SRPGWorldMapScreen::HasMap(const UWorld* InWorld)
{
	const IRPGWorldProgress* Source = Cast<IRPGWorldProgress>(FindProgress(InWorld));
	FRPGWorldMapView Unused;
	return Source && Source->GetWorldMap(Unused);
}

IRPGWorldProgress* SRPGWorldMapScreen::GetProgress() const
{
	return Cast<IRPGWorldProgress>(Progress.Get());
}

void SRPGWorldMapScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnBack = InArgs._OnBack;
	OnTravelled = InArgs._OnTravelled;
	Progress = FindProgress(InArgs._World);
	if (const IRPGWorldProgress* Source = GetProgress())
	{
		Source->GetWorldMap(View);
		Sheet = MakeUnique<FRPGMapSheet>(View.ZoneId);
		for (const FRPGMapStronghold& Hold : View.Strongholds)
		{
			Faces.Add(FRPGMapSheet::FindFace(InArgs._World, View.ZoneId, Hold.Name));
		}
		// Of what can be walked on, so that the deep wood does not count.
		int32 Cells = 0;
		int32 Seen = 0;
		for (int32 Index = 0; View.Grid.IsValid() && Index < FRPGMapGrid::Columns * FRPGMapGrid::Rows; ++Index)
		{
			const int32 Column = Index % FRPGMapGrid::Columns;
			const int32 Row = Index / FRPGMapGrid::Columns;
			const FVector2D Size = View.Grid.Area.GetSize();
			const FVector2D Place(View.Grid.Area.Max.X - (Row + 0.5) / FRPGMapGrid::Rows * Size.X, View.Grid.Area.Min.Y + (Column + 0.5) / FRPGMapGrid::Columns * Size.Y);
			if (View.Floors.ContainsByPredicate([&Place](const FBox2D& Floor) { return Floor.IsInside(Place); }))
			{
				++Cells;
				Seen += FRPGMapGrid::IsSeen(View.Seen, Column, Row) ? 1 : 0;
			}
		}
		Known = Cells > 0 ? static_cast<float>(Seen) / Cells : 0.f;
	}
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		if (View.Fires[Index].bLit && (Chosen == INDEX_NONE || View.Fires[Index].bLast))
		{
			Chosen = Index;
		}
	}

	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("Travel", "Travel"), FSimpleDelegate::CreateSP(this, &SRPGWorldMapScreen::Travel),
		TAttribute<bool>::CreateLambda([this]() { return CanTravelToChosen(); }) });
	Menu.Add({ LOCTEXT("Close", "Close"), OnBack, true });
	SetupMenu(MoveTemp(Menu), 0);
}

// --- State -----------------------------------------------------------------------------------------------------------

bool SRPGWorldMapScreen::CanTravelToChosen() const
{
	const IRPGWorldProgress* Source = GetProgress();
	return Source && View.Fires.IsValidIndex(Chosen) && View.Fires[Chosen].bLit && Source->CanTravel();
}

void SRPGWorldMapScreen::Travel()
{
	IRPGWorldProgress* Source = GetProgress();
	if (!Source || !CanTravelToChosen())
	{
		return;
	}
	if (!Source->TravelToFire(View.Fires[Chosen].Id))
	{
		bRefused = true;
		return;
	}
	// Last, and from a copy, because the delegate may destroy this widget.
	const FSimpleDelegate Done = OnTravelled.IsBound() ? OnTravelled : OnBack;
	Done.ExecuteIfBound();
}

void SRPGWorldMapScreen::SetChosen(int32 Index)
{
	if (View.Fires.IsValidIndex(Index) && View.Fires[Index].bLit && Index != Chosen)
	{
		Chosen = Index;
		bRefused = false;
		PlayCue(TEXT("Hover"));
	}
}

void SRPGWorldMapScreen::Step(const FVector2D& Direction)
{
	if (!View.Fires.IsValidIndex(Chosen))
	{
		return;
	}
	const FVector2D From = View.Grid.ToMap(View.Fires[Chosen].At);
	int32 Best = INDEX_NONE;
	double BestScore = TNumericLimits<double>::Max();
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		const FVector2D Way = (View.Grid.ToMap(View.Fires[Index].At) - From) * FVector2D(RPGWorldMapPrivate::SheetSize);
		const double Along = FVector2D::DotProduct(Way, Direction);
		// What lies aside counts twice.
		const double Score = Along + 2.0 * FMath::Abs(FVector2D::CrossProduct(Way, Direction));
		if (Index != Chosen && View.Fires[Index].bLit && Along > 1.0 && Score < BestScore)
		{
			BestScore = Score;
			Best = Index;
		}
	}
	SetChosen(Best);
}

bool SRPGWorldMapScreen::IsSeen(const FVector2D& Point) const
{
	const FVector2D Place = View.Grid.ToMap(Point) * FVector2D(FRPGMapGrid::Columns, FRPGMapGrid::Rows);
	return FRPGMapGrid::IsSeen(View.Seen, FMath::FloorToInt32(Place.X), FMath::FloorToInt32(Place.Y));
}

// --- Layout ----------------------------------------------------------------------------------------------------------

FVector2f SRPGWorldMapScreen::ToSheet(const FVector2D& Point) const
{
	return RPGWorldMapPrivate::SheetCorner + FVector2f(View.Grid.ToMap(Point)) * RPGWorldMapPrivate::SheetSize;
}

FRPGArtRect SRPGWorldMapScreen::GetSlip() const
{
	using namespace RPGWorldMapPrivate;
	const FVector2f At = View.Grid.IsValid() && View.Fires.IsValidIndex(Chosen) ? ToSheet(View.Fires[Chosen].At) : FVector2f::ZeroVector;
	const bool bLeft = At.X > RPGAltar::Width * 0.5f + 60.f && At.Y > RPGAltar::Height * 0.5f;
	return { bLeft ? 46 : RPGAltar::Width - 46 - SlipWidth, 322, SlipWidth, SlipHeight };
}

TArray<FRPGArtRect> SRPGWorldMapScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGWorldMapPrivate;
	const FRPGArtRect Slip = GetSlip();
	const int32 Y = Slip.Y + 128;
	return { RPGAltar::ToScreen({ Slip.X + 24, Y, ButtonWidth, ButtonHeight }, Screen), RPGAltar::ToScreen({ Slip.Right() - 24 - ButtonWidth, Y, ButtonWidth, ButtonHeight }, Screen) };
}

// --- Input -----------------------------------------------------------------------------------------------------------

int32 SRPGWorldMapScreen::FindFireAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const
{
	const FVector2f Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	if (!View.Grid.IsValid() || GetSlip().Contains(FIntPoint(FMath::FloorToInt32(Mouse.X), FMath::FloorToInt32(Mouse.Y))))
	{
		return INDEX_NONE;
	}
	return View.Fires.IndexOfByPredicate([&](const FRPGMapFire& Fire)
	{
		return (Fire.bLit || IsSeen(Fire.At)) && (ToSheet(Fire.At) - Mouse).GetAbsMax() <= RPGWorldMapPrivate::FireReach;
	});
}

int32 SRPGWorldMapScreen::FindHoldAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const
{
	const FVector2f Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	if (!View.Grid.IsValid() || GetSlip().Contains(FIntPoint(FMath::FloorToInt32(Mouse.X), FMath::FloorToInt32(Mouse.Y))))
	{
		return INDEX_NONE;
	}
	return View.Strongholds.IndexOfByPredicate([&](const FRPGMapStronghold& Hold)
	{
		return !Hold.bFreed && (ToSheet(Hold.At) - Mouse).GetAbsMax() <= RPGWorldMapPrivate::HoldReach;
	});
}

IRPGGoalSource* SRPGWorldMapScreen::GetGoals() const
{
	const APlayerController* PC = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
	for (UActorComponent* Component : PC && PC->GetPawn() ? PC->GetPawn()->GetComponents() : TSet<UActorComponent*>())
	{
		if (IRPGGoalSource* Source = Cast<IRPGGoalSource>(Component))
		{
			return Source;
		}
	}
	return nullptr;
}

void SRPGWorldMapScreen::Follow(const FVector2D& At, const FString& Name)
{
	if (IRPGGoalSource* Goals = GetGoals())
	{
		Goals->FollowGoal(At, Name);
		Followed = At;
		URPGEventSubsystem::PlayCue(World.Get(), TEXT("Click"));
	}
}

FReply SRPGWorldMapScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FReply Reply = SRPGMenuScreen::OnMouseMove(MyGeometry, MouseEvent);
	Hovered = FindFireAt(MyGeometry, MouseEvent);
	HoveredHold = Hovered == INDEX_NONE ? FindHoldAt(MyGeometry, MouseEvent) : INDEX_NONE;
	const TOptional<ERPGWing> Wing = RPGAltar::FindGable(RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition())));
	HoveredGable = Wing.IsSet() ? static_cast<int32>(Wing.GetValue()) : INDEX_NONE;
	return Reply;
}

FReply SRPGWorldMapScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const TOptional<ERPGWing> Wing = RPGAltar::FindGable(RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition())));
	if (Wing.IsSet())
	{
		// Last, because it removes this widget.
		URPGShellComponent::Turn(World.Get(), Wing.GetValue());
		return FReply::Handled();
	}
	const int32 Index = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton ? FindFireAt(MyGeometry, MouseEvent) : INDEX_NONE;
	if (Index != INDEX_NONE)
	{
		SetChosen(Index);
		Follow(View.Fires[Index].At, View.Fires[Index].Name);
		return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
	}
	if (const int32 Hold = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton ? FindHoldAt(MyGeometry, MouseEvent) : INDEX_NONE; Hold != INDEX_NONE)
	{
		Follow(View.Strongholds[Hold].At, View.Strongholds[Hold].Name);
		return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
	}
	return SRPGMenuScreen::OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGWorldMapScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const int32 Index = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton ? FindFireAt(MyGeometry, MouseEvent) : INDEX_NONE;
	if (Index != INDEX_NONE && Index == Chosen)
	{
		Travel();
		return FReply::Handled();
	}
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGWorldMapScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	if (RPGKeys::Matches(ERPGAction::Map, InKeyEvent.GetKey()) && !RPGKeys::IsMenuKey(InKeyEvent.GetKey()))
	{
		if (!InKeyEvent.IsRepeat())
		{
			Choose(1);
		}
		return FReply::Handled();
	}
	Select(0);
	switch (GetNavigation(InKeyEvent.GetKey()))
	{
	case ENavigation::Up:
		Step(FVector2D(0.0, -1.0));
		return FReply::Handled();
	case ENavigation::Down:
		Step(FVector2D(0.0, 1.0));
		return FReply::Handled();
	case ENavigation::Left:
		Step(FVector2D(-1.0, 0.0));
		return FReply::Handled();
	case ENavigation::Right:
		Step(FVector2D(1.0, 0.0));
		return FReply::Handled();
	case ENavigation::Accept:
		if (!InKeyEvent.IsRepeat())
		{
			Choose(0);
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
}

// --- Picture ---------------------------------------------------------------------------------------------------------

void SRPGWorldMapScreen::DrawFires(FRPGArtPainter& Painter) const
{
	using namespace RPGWorldMapPrivate;
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		const FRPGMapFire& Fire = View.Fires[Index];
		if (!Fire.bLit && !IsSeen(Fire.At))
		{
			continue;
		}
		const FVector2f At = ToSheet(Fire.At);
		const bool bHere = Index == Chosen || Index == Hovered;
		if (Fire.bLit)
		{
			Painter.Light(At.X, At.Y, 20.f, FireLight, 0.5f + 0.1f * FMath::Sin(GetAge() * 6.f + Index * 1.9f));
		}
		Painter.CarvedCentered(Fire.bLit ? TEXT("mark_fire") : TEXT("mark_ash"), At.X, At.Y - 2.f, bHere ? 0.8f : 0.68f);
		if (bHere)
		{
			RPGAltar::Claws(Painter, At.X, At.Y - 1.f, 8.f, Index == Chosen ? RPGAltar::EClaws::Chosen : RPGAltar::EClaws::Hover);
		}
	}
	if (View.Grave.bDug && IsSeen(View.Grave.At))
	{
		const FVector2f At = ToSheet(View.Grave.At);
		Painter.Light(At.X, At.Y, 16.f, GraveLight, 0.4f);
		Painter.CarvedCentered(TEXT("mark_grave"), At.X, At.Y, 0.66f);
	}
}

void SRPGWorldMapScreen::DrawHolds(FRPGArtPainter& Painter) const
{
	const IRPGGoalSource* Goals = GetGoals();
	const FRPGGoalView Goal = Goals ? Goals->GetGoal() : FRPGGoalView();
	const FVector2D Led = Followed.X < 1.0e8 ? Followed : Goal.bThere ? Goal.At : FVector2D(1.0e9);
	// Everybody in this land knows where the strongholds are. What lies between stays bare wood.
	for (int32 Index = 0; Index < View.Strongholds.Num(); ++Index)
	{
		const FRPGMapStronghold& Hold = View.Strongholds[Index];
		const FVector2f At = ToSheet(Hold.At);
		const bool bLed = Hold.At.Equals(Led, 1.0);
		const RPGAltar::EMedal Kind = Hold.bFreed ? RPGAltar::EMedal::Freed : Hold.bBig && View.BrokenSeals < View.Seals ? RPGAltar::EMedal::Locked : RPGAltar::EMedal::Open;
		const float Scale = bLed ? 1.25f : Index == HoveredHold ? 1.05f : 0.95f;
		if (bLed)
		{
			Painter.Light(At.X, At.Y, 42.f, RPGArtColor::Gold, 0.30f + 0.08f * FMath::Sin(GetAge() * 3.f));
		}
		RPGAltar::Shade(Painter, At.X - 26.f * Scale, At.Y - 23.f * Scale, 52.f * Scale, 52.f * Scale, 0.8f);
		RPGAltar::Medal(Painter, At.X, At.Y, Faces.IsValidIndex(Index) ? Faces[Index] : NAME_None, Kind, Scale);
		const float Below = At.Y + 27.f * Scale + 3.f;
		const ERPGPixelFont Font = bLed ? ERPGPixelFont::Name : ERPGPixelFont::Bold;
		RPGAltar::Soot(Painter, At.X, Below + 1.f, FRPGArtPainter::MeasureText(Hold.Name, Font) + 50.f, 0.9f);
		Painter.Text(Hold.Name, At.X, Below, Font, Hold.bFreed ? RPGArtColor::Muted : RPGArtColor::Cream, ERPGTextAlign::Center);
		if (bLed)
		{
			Painter.Text(LOCTEXT("Led", "Your goal").ToString(), At.X, Below + 15.f, ERPGPixelFont::Text, RPGArtColor::Gold, ERPGTextAlign::Center);
		}
	}
	if (Goal.bThere && !View.Strongholds.ContainsByPredicate([&Led](const FRPGMapStronghold& Hold) { return Hold.At.Equals(Led, 1.0); }) && Led.X < 1.0e8)
	{
		const FVector2f At = ToSheet(Led);
		Painter.CarvedCentered(TEXT("mark_goal"), At.X + 9.f, At.Y - 12.f, 0.7f);
	}
}

void SRPGWorldMapScreen::DrawEvent(FRPGArtPainter& Painter) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get());
	if (!Events || !Events->NightEvent.IsSet())
	{
		return;
	}
	const FRPGNightEventView& Event = Events->NightEvent.GetValue();
	const FString Words = FString::Printf(TEXT("%s  %d"), *Event.Name, FMath::CeilToInt32(Event.SecondsLeft));
	FVector2f At(RPGAltar::Width * 0.5f, 66.f);
	if (!Event.bEverywhere)
	{
		// Seen on bare wood as well: it wants to be found.
		At = ToSheet(Event.At);
		const float Pulse = 0.5f + 0.5f * FMath::Sin(GetAge() * 6.f);
		Painter.Light(At.X, At.Y, 22.f, Event.Color, 0.3f + 0.25f * Pulse);
		Painter.CarvedCentered(TEXT("mark_event"), At.X, At.Y, 0.72f + 0.05f * Pulse);
		At.Y += 17.f;
	}
	RPGAltar::Soot(Painter, At.X, At.Y, FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Bold) + 50.f);
	Painter.Text(Words, At.X, At.Y, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void SRPGWorldMapScreen::DrawSlip(FRPGArtPainter& Painter) const
{
	const FRPGArtRect Area = GetSlip();
	const float Middle = static_cast<float>(Area.CenterX());
	RPGAltar::Slip(Painter, Area.X, Area.Y, Area.W, Area.H);
	const bool bFire = View.Fires.IsValidIndex(Chosen);
	const FString Name = bFire ? View.Fires[Chosen].Name : LOCTEXT("NoFire", "No fire burns yet").ToString();
	const bool bLong = FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Title) > Area.W - 44;
	Painter.Ink(Name, Middle, Area.Y + (bLong ? 26.f : 22.f), bLong ? ERPGPixelFont::Name : ERPGPixelFont::Title, RPGInk::Black, ERPGTextAlign::Center);
	const IRPGWorldProgress* Source = GetProgress();
	const bool bNotNow = bRefused || (bFire && Source && !Source->CanTravel());
	const FString Status = bNotNow ? LOCTEXT("NotNow", "You cannot travel now.").ToString() : bFire ? View.Fires[Chosen].Place
		: LOCTEXT("LightOne", "Walk up to a watchfire to light it.").ToString();
	Painter.Ink(Status, Middle, Area.Y + 45.f, ERPGPixelFont::Text, bNotNow ? RPGInk::Bad : RPGInk::Pale, ERPGTextAlign::Center);
	RPGAltar::InkLine(Painter, Area.X + 30.f, Area.Y + 60.f, Area.W - 60.f);

	// The seals on the door of the castle. A broken one has lost its colour and its shape.
	constexpr float Apart = 31.f;
	for (int32 Index = 0; Index < View.Seals; ++Index)
	{
		const bool bBroken = Index < View.BrokenSeals;
		RPGAltar::Seal(Painter, Middle + (Index - 0.5f * (View.Seals - 1)) * Apart, Area.Y + 81.f, bBroken ? ERPGRarity::Common : ERPGRarity::Legendary, bBroken ? 0.72f : 0.85f,
			bBroken ? FLinearColor(0.35f, 0.32f, 0.32f, 0.75f) : FLinearColor(FColor(255, 70, 90)));
	}
	const FText Seals = View.BrokenSeals < View.Seals
		? FText::Format(LOCTEXT("Seals", "{0} of {1} seals are broken"), View.BrokenSeals, View.Seals) : LOCTEXT("DoorOpen", "The door of the castle stands open");
	Painter.Ink(Seals.ToString(), Middle, Area.Y + 102.f, ERPGPixelFont::Bold, RPGInk::Black, ERPGTextAlign::Center);
}

void SRPGWorldMapScreen::DrawLegend(FRPGArtPainter& Painter) const
{
	struct FSign
	{
		const TCHAR* Name;
		FText Words;
	};
	const FSign Signs[] =
	{
		{ TEXT("mark_fire"), LOCTEXT("FireSign", "Watchfire") }, { TEXT("mark_grave"), LOCTEXT("GraveSign", "Your blood") }, { TEXT("mark_event"), LOCTEXT("EventSign", "Tonight") }
	};
	float Whole = 0.f;
	for (const FSign& Sign : Signs)
	{
		Whole += 32.f + FRPGArtPainter::MeasureText(Sign.Words.ToString());
	}
	// In the corner that the slip leaves free.
	float X = GetSlip().X > RPGAltar::Width / 2 ? 48.f : RPGAltar::Width - 48.f - Whole;
	RPGAltar::Soot(Painter, X + Whole * 0.5f, 491.f, Whole * 1.5f, 0.9f);
	for (const FSign& Sign : Signs)
	{
		const FString Words = Sign.Words.ToString();
		Painter.CarvedCentered(Sign.Name, X + 10.f, 494.f, 0.62f);
		Painter.Text(Words, X + 22.f, 490.f, ERPGPixelFont::Text, RPGArtColor::Cream);
		X += 32.f + FRPGArtPainter::MeasureText(Words);
	}
}

int32 SRPGWorldMapScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGWorldMapPrivate;

	RPGLetters::FKeepScale KeepScale;
	RPGAltar::FView Frame;
	Frame.Wing = ERPGWing::Map;
	Frame.Age = RPGAltar::Touch();
	Frame.Hovered = HoveredGable;
	Frame.bPad = URPGShellComponent::UsesPad(World.Get());
	Frame.Hints = Frame.bPad
		? TArray<RPGAltar::FHint>({ { TEXT("PadA"), TEXT("Travel") }, { TEXT("PadB"), TEXT("Close") } })
		: TArray<RPGAltar::FHint>({ { TEXT("LMB"), TEXT("Choose, and make it your goal") }, { TEXT("Enter"), TEXT("Travel") }, { RPGKeys::GetCapLabel(ERPGAction::Map), TEXT("Close") } });

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const float Open = RPGAltar::GetOpening(Frame.Age);
	RPGAltar::Back(Painter, Open);
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	Painter.SetOpacity(Open);
	RPGAltar::Boards(Painter, 0.f, 0.f, RPGAltar::Width, RPGAltar::Height);
	if (View.Grid.IsValid() && Sheet.IsValid() && Sheet->IsReady())
	{
		// The edge of the paint is uneven, and the same whenever the map is opened.
		Sheet->Draw(Painter, SheetCorner, SheetSize, [this](const FVector2f& Share)
		{
			const float Seen = FRPGMapSheet::GetSeen(View, Share);
			const float Fray = 0.35f * FMath::PerlinNoise2D(FVector2D(Share.X * 46.0, Share.Y * 26.0)) + 0.2f * FMath::PerlinNoise2D(FVector2D(Share.X * 130.0 + 7.0, Share.Y * 74.0));
			return Seen <= 0.02f ? 0.f : FMath::SmoothStep(0.22f, 0.62f, Seen + Fray);
		});
		RPGAltar::Shade(Painter, 20.f, 40.f, 40.f, 490.f, 0.6f);
		RPGAltar::Shade(Painter, 900.f, 40.f, 40.f, 490.f, 0.6f);
		DrawFires(Painter);
		DrawHolds(Painter);
		DrawEvent(Painter);

		// The player looks where the arrow points, and breathes.
		const FVector2f Me = ToSheet(View.Player);
		const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
		const FVector Ahead = Player && Player->GetPawn() ? Player->GetPawn()->GetActorForwardVector() : FVector::ForwardVector;
		Painter.Light(Me.X, Me.Y, 26.f, RPGArtColor::Cream, 0.34f + 0.1f * FMath::Sin(GetAge() * 2.5f));
		Painter.CarvedTurned(TEXT("mark_here"), Me.X, Me.Y, FMath::Atan2(static_cast<float>(Ahead.Y), static_cast<float>(Ahead.X)), 1.05f);

		if (View.Fires.IsValidIndex(Hovered) && Hovered != Chosen)
		{
			const FVector2f At = ToSheet(View.Fires[Hovered].At);
			const FString& Name = View.Fires[Hovered].Name;
			RPGAltar::Soot(Painter, At.X, At.Y - 24.f, FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Bold) + 50.f);
			Painter.Text(Name, At.X, At.Y - 24.f, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
		}
		Painter.Text(View.Name, 52.f, 72.f, ERPGPixelFont::Title, RPGArtColor::Title);
		Painter.Text(FText::Format(LOCTEXT("Known", "You have seen {0} of it"), FText::AsPercent(Known)).ToString(), 52.f, 94.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	}
	DrawLegend(Painter);
	DrawSlip(Painter);
	DrawButtons(Painter);
	Painter.SetOpacity(1.f);
	RPGAltar::Frame(Painter, Frame);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
