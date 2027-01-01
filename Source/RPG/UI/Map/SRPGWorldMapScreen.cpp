#include "UI/Map/SRPGWorldMapScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGKeys.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/Paths.h"
#include "UI/Map/RPGMapPicture.h"

#define LOCTEXT_NAMESPACE "RPGWorldMap"

namespace RPGWorldMapPrivate
{
	constexpr int32 SheetWidth = 832;
	constexpr int32 SheetHeight = 468;
	constexpr int32 PanelWidth = 236;
	constexpr int32 PanelHeight = 148;
	constexpr int32 ButtonWidth = 102;
	constexpr int32 ButtonHeight = 22;
	/** Half the side of the square around a fire that answers the mouse. */
	constexpr int32 FireReach = 13;
	/** One cell of the veil. The grid and the sheet have the same shape. */
	constexpr int32 CellSize = SheetWidth / FRPGMapGrid::Columns;
	static_assert(CellSize * FRPGMapGrid::Columns == SheetWidth && CellSize * FRPGMapGrid::Rows == SheetHeight, "The veil does not fit the sheet");

	const FLinearColor Veil(FColor(9, 6, 9));
	const FLinearColor Land(FColor(222, 190, 146));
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
		TearVeil();
	}
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		if (View.Fires[Index].bLit && (Chosen == INDEX_NONE || View.Fires[Index].bLast))
		{
			Chosen = Index;
		}
	}

	FString SheetFile = FString::Printf(TEXT("map_%s.png"), *View.ZoneId.ToString().ToLower());
	if (!FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("UI") / SheetFile))
	{
		SheetFile = TEXT("map_biome1.png");
	}
	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("Travel", "Travel"), FSimpleDelegate::CreateSP(this, &SRPGWorldMapScreen::Travel),
		TAttribute<bool>::CreateLambda([this]() { return CanTravelToChosen(); }) });
	Menu.Add({ LOCTEXT("Close", "Close"), OnBack, true });
	SetupMenu(MoveTemp(Menu), 0, { SheetFile, TEXT("map_markers.png") });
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
		const FVector2D Way = (View.Grid.ToMap(View.Fires[Index].At) - From) * FVector2D(RPGWorldMapPrivate::SheetWidth, RPGWorldMapPrivate::SheetHeight);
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

FIntPoint SRPGWorldMapScreen::GetSheet(const FIntPoint& Screen) const
{
	using namespace RPGWorldMapPrivate;
	FIntPoint Sheet((Screen.X - SheetWidth) / 2, (Screen.Y - SheetHeight) / 2);
	const FVector2D Place = View.Grid.IsValid() ? View.Grid.ToMap(View.Fires.IsValidIndex(Chosen) ? View.Fires[Chosen].At : View.Player) : FVector2D(0.5, 0.5);
	if (Screen.X < SheetWidth)
	{
		Sheet.X = FMath::Clamp(Screen.X / 2 - FMath::RoundToInt32(Place.X * SheetWidth), Screen.X - SheetWidth, 0);
	}
	if (Screen.Y < SheetHeight)
	{
		Sheet.Y = FMath::Clamp(Screen.Y / 2 - FMath::RoundToInt32(Place.Y * SheetHeight), Screen.Y - SheetHeight, 0);
	}
	return Sheet;
}

FIntPoint SRPGWorldMapScreen::ToSheet(const FIntPoint& Sheet, const FVector2D& Point) const
{
	const FVector2D Place = View.Grid.ToMap(Point);
	return Sheet + FIntPoint(FMath::RoundToInt32(Place.X * RPGWorldMapPrivate::SheetWidth), FMath::RoundToInt32(Place.Y * RPGWorldMapPrivate::SheetHeight));
}

FRPGArtRect SRPGWorldMapScreen::GetPanel(const FIntPoint& Screen) const
{
	using namespace RPGWorldMapPrivate;
	const FIntPoint Sheet = GetSheet(Screen);
	// The camp is at the bottom left and the castle at the top right, which leaves the bottom right.
	return { FMath::Min(Sheet.X + SheetWidth, Screen.X) - PanelWidth - 14, FMath::Min(Sheet.Y + SheetHeight, Screen.Y) - PanelHeight - 12, PanelWidth, PanelHeight };
}

TArray<FRPGArtRect> SRPGWorldMapScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGWorldMapPrivate;
	const FRPGArtRect Panel = GetPanel(Screen);
	const int32 Y = Panel.Y + PanelHeight - ButtonHeight - 10;
	return { { Panel.X + 12, Y, ButtonWidth, ButtonHeight }, { Panel.X + PanelWidth - 12 - ButtonWidth, Y, ButtonWidth, ButtonHeight } };
}

// --- Input -----------------------------------------------------------------------------------------------------------

int32 SRPGWorldMapScreen::FindFireAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const
{
	const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const FIntPoint Screen = FRPGArtPainter::GetArtSize(MyGeometry);
	if (GetPanel(Screen).Contains(Mouse) || !View.Grid.IsValid())
	{
		return INDEX_NONE;
	}
	const FIntPoint Sheet = GetSheet(Screen);
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		const FIntPoint Away = ToSheet(Sheet, View.Fires[Index].At) - Mouse;
		if (FMath::Max(FMath::Abs(Away.X), FMath::Abs(Away.Y)) <= RPGWorldMapPrivate::FireReach && (View.Fires[Index].bLit || IsSeen(View.Fires[Index].At)))
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

FReply SRPGWorldMapScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FReply Reply = SRPGMenuScreen::OnMouseMove(MyGeometry, MouseEvent);
	Hovered = FindFireAt(MyGeometry, MouseEvent);
	return Reply;
}

FReply SRPGWorldMapScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const int32 Index = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton ? FindFireAt(MyGeometry, MouseEvent) : INDEX_NONE;
	if (Index != INDEX_NONE)
	{
		SetChosen(Index);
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

void SRPGWorldMapScreen::DrawLand(FRPGArtPainter& Painter, const FIntPoint& Sheet) const
{
	// Until the sheet is painted for this world, the ground itself says where one can walk.
	for (const FBox2D& Floor : View.Floors)
	{
		const FIntPoint A = ToSheet(Sheet, FVector2D(Floor.Max.X, Floor.Min.Y));
		const FIntPoint B = ToSheet(Sheet, FVector2D(Floor.Min.X, Floor.Max.Y));
		Painter.Rect(A.X, A.Y, FMath::Max(2, B.X - A.X), FMath::Max(2, B.Y - A.Y), RPGWorldMapPrivate::Land.CopyWithNewOpacity(0.34f));
	}
}

void SRPGWorldMapScreen::DrawVeil(FRPGArtPainter& Painter, const FIntPoint& Sheet) const
{
	using namespace RPGWorldMapPrivate;
	constexpr float Opacities[] = { 0.f, 0.5f, 0.78f, 0.93f };
	for (const FVeilRun& Run : VeilRuns)
	{
		Painter.Rect(Sheet.X + Run.X, Sheet.Y + Run.Y, Run.Width, Run.Height, Veil.CopyWithNewOpacity(Opacities[Run.Depth]));
	}
}

void SRPGWorldMapScreen::TearVeil()
{
	using namespace RPGWorldMapPrivate;
	VeilRuns.Reset();
	const auto IsOpen = [this](int32 Column, int32 Row)
	{
		// Beyond the sheet it goes on like its last cell.
		return FRPGMapGrid::IsSeen(View.Seen, FMath::Clamp(Column, 0, FRPGMapGrid::Columns - 1), FMath::Clamp(Row, 0, FRPGMapGrid::Rows - 1)) ? 1.f : 0.f;
	};
	/** Uneven like torn cloth, and the same whenever the map is opened. */
	const auto GetFray = [](double X, double Y)
	{
		return 0.30 * FMath::PerlinNoise2D(FVector2D(X, Y) / 9.0) + 0.16 * FMath::PerlinNoise2D(FVector2D(X + 300.0, Y) / 3.7);
	};
	for (int32 Row = 0; Row < FRPGMapGrid::Rows; ++Row)
	{
		// Most of the sheet is either seen or not, and only the edge is worth a look at every pixel.
		for (int32 Line = 0; Line < CellSize; ++Line)
		{
			const int32 Y = Row * CellSize + Line;
			const float V = (Y + 0.5f) / CellSize - 0.5f;
			const int32 Low = FMath::FloorToInt32(V);
			FVeilRun Run;
			Run.Y = Y;
			Run.Depth = INDEX_NONE;
			for (int32 Column = 0; Column < FRPGMapGrid::Columns; ++Column)
			{
				float Near[3][2];
				float Sum = 0.f;
				for (int32 Side = 0; Side < 3; ++Side)
				{
					for (int32 Step = 0; Step < 2; ++Step)
					{
						Near[Side][Step] = IsOpen(Column + Side - 1, Low + Step);
						Sum += Near[Side][Step];
					}
				}
				for (int32 X = Column * CellSize; X < (Column + 1) * CellSize; ++X)
				{
					int32 Depth = Sum <= 0.f ? 3 : 0;
					if (Sum > 0.f && Sum < 6.f)
					{
						const float U = (X + 0.5f) / CellSize - 0.5f - (Column - 1);
						const int32 Left = FMath::Clamp(FMath::FloorToInt32(U), 0, 1);
						const float Upper = FMath::Lerp(Near[Left][0], Near[Left + 1][0], U - Left);
						const float Lower = FMath::Lerp(Near[Left][1], Near[Left + 1][1], U - Left);
						const double Open = FMath::Lerp(Upper, Lower, V - Low) + GetFray(X, Y);
						Depth = Open > 0.5 ? 0 : Open > 0.36 ? 1 : Open > 0.2 ? 2 : 3;
					}
					if (Depth != Run.Depth)
					{
						if (Run.Depth > 0)
						{
							Run.Width = X - Run.X;
							VeilRuns.Add(Run);
						}
						Run.X = X;
						Run.Depth = Depth;
					}
				}
			}
			if (Run.Depth > 0)
			{
				Run.Width = FRPGMapGrid::Columns * CellSize - Run.X;
				VeilRuns.Add(Run);
			}
		}
	}
	// Equal runs below each other are one rectangle.
	TArray<FVeilRun> Joined;
	TMap<FIntVector, int32> Last;
	for (const FVeilRun& Run : VeilRuns)
	{
		const FIntVector Key(Run.X, Run.Width, Run.Depth);
		const int32* const Above = Last.Find(Key);
		if (Above && Joined[*Above].Y + Joined[*Above].Height == Run.Y)
		{
			++Joined[*Above].Height;
			continue;
		}
		Last.Add(Key, Joined.Add(Run));
	}
	VeilRuns = MoveTemp(Joined);
}

namespace RPGWorldMapPrivate
{
	/** A fire bowl on three legs, 13 by 15. The flame is only there when it burns. */
	void DrawBowl(FRPGArtPainter& Painter, int32 X, int32 Y, bool bLit, float Pulse)
	{
		static const TCHAR* const Flame[] = {
			TEXT("      #      "), TEXT("     #o#     "), TEXT("    #oo#  #  "), TEXT("  # #oyo##o# "), TEXT(" #o#oyyo#oo# "), TEXT(" #oooywyooo# ") };
		static const TCHAR* const Cold[] = {
			TEXT("             "), TEXT("             "), TEXT("             "), TEXT("    ##  ##   "), TEXT("   #kk##kk#  "), TEXT("  #kkgkkgkk# ") };
		static const TCHAR* const Bowl[] = {
			TEXT("#############"), TEXT("#ilimmmmmddi#"), TEXT(" #ilmmmmddi# "), TEXT("  #immmddi#  "), TEXT("   ##idi##   "), TEXT("   #i#i#i#   "), TEXT("  #i##i##i#  "),
			TEXT("  #i# # #i#  "), TEXT("  ##     ##  ") };
		const auto DrawRow = [&](const TCHAR* Row, int32 Line)
		{
			for (int32 First = 0; Row[First];)
			{
				int32 Last = First;
				while (Row[Last + 1] == Row[First])
				{
					++Last;
				}
				FLinearColor Color = FLinearColor::Transparent;
				switch (Row[First])
				{
				case TEXT('#'): Color = FLinearColor(FColor(16, 10, 10)); break;
				case TEXT('o'): Color = FLinearColor(FColor(232, 84, 24)) * FLinearColor(Pulse, Pulse, Pulse, 1.f); break;
				case TEXT('y'): Color = FLinearColor(FColor(255, 172, 56)); break;
				case TEXT('w'): Color = FLinearColor(FColor(255, 240, 180)); break;
				case TEXT('k'): Color = FLinearColor(FColor(58, 42, 36)); break;
				case TEXT('g'): Color = FLinearColor(FColor(104, 92, 86)); break;
				case TEXT('l'): Color = FLinearColor(FColor(196, 176, 148)); break;
				case TEXT('m'): Color = FLinearColor(FColor(118, 104, 98)); break;
				case TEXT('d'): Color = FLinearColor(FColor(70, 60, 62)); break;
				case TEXT('i'): Color = FLinearColor(FColor(92, 80, 78)); break;
				default: break;
				}
				if (Color.A > 0.f)
				{
					Painter.Rect(X - 6 + First, Y - 8 + Line, Last - First + 1, 1, Color);
				}
				First = Last + 1;
			}
		};
		for (int32 Line = 0; Line < 6; ++Line)
		{
			DrawRow(bLit ? Flame[Line] : Cold[Line], Line);
		}
		for (int32 Line = 0; Line < 9; ++Line)
		{
			DrawRow(Bowl[Line], 6 + Line);
		}
	}
}

void SRPGWorldMapScreen::DrawFires(FRPGArtPainter& Painter, const FIntPoint& Sheet) const
{
	using namespace RPGWorldMapPrivate;
	const float Pulse = 0.75f + 0.25f * FMath::Sin(GetAge() * 5.f);
	for (int32 Index = 0; Index < View.Fires.Num(); ++Index)
	{
		const FRPGMapFire& Fire = View.Fires[Index];
		if (!Fire.bLit && !IsSeen(Fire.At))
		{
			continue;
		}
		const FIntPoint At = ToSheet(Sheet, Fire.At);
		if (Index == Chosen || Index == Hovered)
		{
			Painter.Rect(At.X - 8, At.Y - 10, 17, 19, (Index == Chosen ? RPGArtColor::Gold : RPGArtColor::Cream).CopyWithNewOpacity(0.55f));
		}
		DrawBowl(Painter, At.X, At.Y, Fire.bLit, Pulse);
	}
	if (View.Grave.bDug && IsSeen(View.Grave.At))
	{
		// A small cross.
		const FIntPoint At = ToSheet(Sheet, View.Grave.At);
		Painter.Rect(At.X - 4, At.Y - 6, 9, 12, FLinearColor(FColor(16, 14, 18)));
		Painter.Rect(At.X, At.Y - 5, 1, 10, FLinearColor(FColor(160, 210, 240)));
		Painter.Rect(At.X - 2, At.Y - 2, 5, 1, FLinearColor(FColor(160, 210, 240)));
	}
}

void SRPGWorldMapScreen::DrawEvent(FRPGArtPainter& Painter, const FIntPoint& Sheet) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get());
	if (!Events || !Events->NightEvent.IsSet())
	{
		return;
	}
	const FRPGNightEventView& Event = Events->NightEvent.GetValue();
	const FString Words = FString::Printf(TEXT("%s  %d"), *Event.Name, FMath::CeilToInt32(Event.SecondsLeft));
	FIntPoint At(Sheet.X + RPGWorldMapPrivate::SheetWidth / 2, Sheet.Y + 44);
	if (!Event.bEverywhere)
	{
		// Seen through the veil: it wants to be found.
		At = ToSheet(Sheet, Event.At);
		const float Pulse = 0.6f + 0.4f * FMath::Sin(GetAge() * 6.f);
		for (int32 Ring = 0; Ring < 6; ++Ring)
		{
			// A diamond, row by row.
			const int32 Half = 6 - Ring;
			Painter.Rect(At.X - Half, At.Y + Ring, Half * 2 + 1, 1, Event.Color.CopyWithNewOpacity(Pulse));
			Painter.Rect(At.X - Half, At.Y - Ring, Half * 2 + 1, 1, Event.Color.CopyWithNewOpacity(Pulse));
		}
	}
	const int32 Width = FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Bold) + 16;
	const FRPGArtRect Label = { At.X - Width / 2, At.Y + 10, Width, 20 };
	Painter.Tooltip(Label);
	Painter.Text(Words, Label.CenterX(), Label.Y + 5, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void SRPGWorldMapScreen::DrawPanel(FRPGArtPainter& Painter, const FIntPoint& Screen) const
{
	using namespace RPGWorldMapPrivate;
	const FRPGArtRect Panel = GetPanel(Screen);
	Painter.Panel(Panel);
	const bool bFire = View.Fires.IsValidIndex(Chosen);
	Painter.Text(bFire ? View.Fires[Chosen].Name : LOCTEXT("NoFire", "No fire burns yet").ToString(), Panel.CenterX(), Panel.Y + 14, ERPGPixelFont::Bold, RPGArtColor::Gold,
		ERPGTextAlign::Center);
	if (bFire)
	{
		Painter.Text(View.Fires[Chosen].Place, Panel.CenterX(), Panel.Y + 28, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
	}
	Painter.Divider(Panel.CenterX(), Panel.Y + 41);

	// The seals on the door of the castle
	const int32 Left = Panel.CenterX() - View.Seals * 9;
	for (int32 Index = 0; Index < View.Seals; ++Index)
	{
		const bool bBroken = Index < View.BrokenSeals;
		Painter.Rect(Left + Index * 18 + 3, Panel.Y + 55, 12, 12, FLinearColor(FColor(20, 11, 9)));
		Painter.Rect(Left + Index * 18 + 5, Panel.Y + 57, 8, 8, FLinearColor(bBroken ? FColor(66, 52, 46) : FColor(190, 30, 26)));
		if (bBroken)
		{
			Painter.Rect(Left + Index * 18 + 8, Panel.Y + 55, 2, 12, FLinearColor(FColor(20, 11, 9)));
		}
	}
	const FText Seals = View.BrokenSeals < View.Seals
		? FText::Format(LOCTEXT("Seals", "{0} of {1} seals are broken"), View.BrokenSeals, View.Seals) : LOCTEXT("DoorOpen", "The door of the castle stands open");
	Painter.Text(Seals.ToString(), Panel.CenterX(), Panel.Y + 74, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);

	const IRPGWorldProgress* Source = GetProgress();
	const FText Status = bRefused || (bFire && Source && !Source->CanTravel()) ? LOCTEXT("NotNow", "You cannot travel now.")
		: bFire ? FText::GetEmpty() : LOCTEXT("LightOne", "Walk up to a watchfire to light it.");
	Painter.Text(Status.ToString(), Panel.CenterX(), Panel.Y + 92, ERPGPixelFont::Text, RPGArtColor::Frost, ERPGTextAlign::Center);
}

int32 SRPGWorldMapScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGWorldMapPrivate;

	const float Appear = FMath::Clamp(GetAge() * 7.f, 0.f, 1.f);
	FRPGArtPainter Back(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Back.GetSize();
	Back.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.88f * Appear));
	const FIntPoint Sheet = GetSheet(Size);

	// The sheet and the markers are pictures of their own, so each change of picture needs a new layer and painter.
	const int32 SheetLayer = Back.GetLayer() + 1;
	RPGMapPicture::DrawPart(OutDrawElements, AllottedGeometry, SheetLayer, GetPicture(0), FIntRect(0, 0, SheetWidth, SheetHeight), Sheet, FLinearColor(1.f, 1.f, 1.f, Appear));
	if (!View.Grid.IsValid())
	{
		return SheetLayer;
	}
	FRPGArtPainter Cover(OutDrawElements, AllottedGeometry, SheetLayer + 1);
	Cover.SetOpacity(Appear);
	DrawLand(Cover, Sheet);
	FRPGArtPainter Cloth(OutDrawElements, AllottedGeometry, Cover.GetLayer() + 1);
	Cloth.SetOpacity(Appear);
	DrawVeil(Cloth, Sheet);

	const int32 MarkerLayer = Cloth.GetLayer() + 1;
	const FRPGUIPicture* const Markers = GetPicture(1);
	const FLinearColor Tint(1.f, 1.f, 1.f, Appear);
	for (const FRPGMapStronghold& Stronghold : View.Strongholds)
	{
		if (IsSeen(Stronghold.At) || Stronghold.bFreed)
		{
			const RPGMapPicture::EMarker Marker = Stronghold.bFreed ? RPGMapPicture::EMarker::Cleared
				: Stronghold.bBig && View.BrokenSeals < View.Seals ? RPGMapPicture::EMarker::Locked : RPGMapPicture::EMarker::Open;
			RPGMapPicture::DrawMarker(OutDrawElements, AllottedGeometry, MarkerLayer, Markers, Marker, ToSheet(Sheet, Stronghold.At), Tint);
		}
	}
	// The player breathes.
	RPGMapPicture::DrawMarker(OutDrawElements, AllottedGeometry, MarkerLayer + 1, Markers, RPGMapPicture::EMarker::Here,
		ToSheet(Sheet, View.Player) - FIntPoint(0, 12 + FMath::RoundToInt32(FMath::Sin(GetAge() * 2.5f))), Tint);

	FRPGArtPainter Top(OutDrawElements, AllottedGeometry, MarkerLayer + 2);
	Top.SetOpacity(Appear);
	DrawFires(Top, Sheet);
	for (const FRPGMapStronghold& Stronghold : View.Strongholds)
	{
		if (IsSeen(Stronghold.At) || Stronghold.bFreed)
		{
			const FIntPoint At = ToSheet(Sheet, Stronghold.At);
			Top.Text(Stronghold.Name, At.X, At.Y + 20, ERPGPixelFont::Bold, Stronghold.bFreed ? RPGArtColor::Muted : RPGArtColor::Cream, ERPGTextAlign::Center);
		}
	}
	DrawEvent(Top, Sheet);
	if (View.Fires.IsValidIndex(Hovered) && Hovered != Chosen)
	{
		const FIntPoint At = ToSheet(Sheet, View.Fires[Hovered].At);
		const int32 Width = FRPGArtPainter::MeasureText(View.Fires[Hovered].Name, ERPGPixelFont::Text) + 14;
		Top.Tooltip({ At.X - Width / 2, At.Y - 30, Width, 18 });
		Top.Text(View.Fires[Hovered].Name, At.X, At.Y - 26, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
	}
	Top.TitlePlate(Size.X / 2, FMath::Max(Sheet.Y - 4, 2), View.Name);
	DrawPanel(Top, Size);
	DrawButtons(Top);
	return Top.GetLayer();
}

#undef LOCTEXT_NAMESPACE
