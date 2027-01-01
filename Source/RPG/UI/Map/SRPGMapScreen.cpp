#include "UI/Map/SRPGMapScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "Misc/Paths.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"

#define LOCTEXT_NAMESPACE "RPGMapScreen"

/** Everything here is in art pixels, see RPGArtPainter.h. Screen in Tools/UI/make_map.py lays it out the same way. */
namespace RPGMapScreenPrivate
{
	constexpr int32 SheetWidth = 832;
	constexpr int32 SheetHeight = 468;
	constexpr int32 PanelWidth = 248;
	constexpr int32 TravelWidth = 108;
	constexpr int32 TravelHeight = 22;
	constexpr int32 MaxBodyLines = 6;
	/** Side of a cell of map_markers.png. */
	constexpr int32 MarkerCell = 48;
	/** Half the side of the square around a seal that answers the mouse. */
	constexpr int32 SealReach = 20;

	/** The cells of map_markers.png, from the left. markers() in Tools/UI/make_map.py. */
	enum class EMarker : uint8
	{
		Cleared,
		Open,
		Locked,
		Here,
		Chosen,
		Glow
	};

	/** A cell of the markers or the whole sheet, with the geometry that FRPGArtPainter uses. */
	void DrawPart(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Source,
		const FIntRect& From, const FIntPoint& To, const FLinearColor& Tint)
	{
		if (!Source || !Source->IsReady())
		{
			return;
		}
		const float LayoutScale = FMath::Max(Allotted.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
		const FVector2f DeviceSize = FVector2f(Allotted.GetLocalSize()) * LayoutScale;
		const int32 PixelScale = FRPGArtPainter::GetPixelScale(DeviceSize);
		const FGeometry Geometry = Allotted.MakeChild(DeviceSize / static_cast<float>(PixelScale), FSlateLayoutTransform(PixelScale / LayoutScale));

		const FVector2f Texture(static_cast<float>(Source->GetSize().X), static_cast<float>(Source->GetSize().Y));
		FSlateBrush Brush = Source->GetBrush();
		Brush.SetUVRegion(FBox2f(FVector2f(From.Min.X / Texture.X, From.Min.Y / Texture.Y), FVector2f(From.Max.X / Texture.X, From.Max.Y / Texture.Y)));
		FSlateDrawElement::MakeBox(Elements, Layer,
			Geometry.ToPaintGeometry(FVector2f(static_cast<float>(From.Width()), static_cast<float>(From.Height())),
				FSlateLayoutTransform(FVector2f(static_cast<float>(To.X), static_cast<float>(To.Y)))),
			&Brush, ESlateDrawEffect::None, Tint);
	}

	void DrawMarker(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Markers,
		EMarker Marker, const FIntPoint& Center, const FLinearColor& Tint)
	{
		const int32 Left = static_cast<int32>(Marker) * MarkerCell;
		DrawPart(Elements, Allotted, Layer, Markers, FIntRect(Left, 0, Left + MarkerCell, MarkerCell),
			Center - FIntPoint(MarkerCell / 2, MarkerCell / 2), Tint);
	}
}

void SRPGMapScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	FallbackZone = InArgs._CurrentZone;
	OnBack = InArgs._OnBack;
	OnTravelled = InArgs._OnTravelled;

	ProgressComponent = FindProgress();

	const FName Biome = ReadZones();
	const FName Current = GetCurrentZone();
	Chosen = Zones.IndexOfByPredicate([Current](const FZone& Zone) { return Zone.Id == Current; });
	if (Chosen == INDEX_NONE && Zones.Num() > 0)
	{
		Chosen = 0;
	}

	FString SheetFile = FString::Printf(TEXT("map_%s.png"), *Biome.ToString().ToLower());
	if (!FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("UI") / SheetFile))
	{
		SheetFile = TEXT("map_biome1.png");
	}

	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("Travel", "Travel"), FSimpleDelegate::CreateSP(this, &SRPGMapScreen::Travel),
		TAttribute<bool>::CreateLambda([this]() { return CanTravelToChosen(); }) });
	Menu.Add({ LOCTEXT("Close", "Close"), OnBack, true });
	SetupMenu(MoveTemp(Menu), 0, { SheetFile, TEXT("map_markers.png") });
}

FName SRPGMapScreen::ReadZones()
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	if (!Data)
	{
		return NAME_None;
	}

	// The biome of the area the player is in, otherwise the first one there is.
	const FRPGZoneRow* Here = Data->FindZone(GetCurrentZone());
	FName Biome = Here ? Here->Biome : NAME_None;
	for (const FName Id : Data->GetZoneIds())
	{
		const FRPGZoneRow* Row = Data->FindZone(Id);
		if (Biome.IsNone() && Row)
		{
			Biome = Row->Biome;
		}
	}

	for (const FName Id : Data->GetZoneIds())
	{
		const FRPGZoneRow* Row = Data->FindZone(Id);
		if (!Row || Biome.IsNone() || Row->Biome != Biome)
		{
			continue;
		}
		FZone Zone;
		Zone.Id = Id;
		Zone.Name = Row->DisplayName;
		Zone.Description = Row->MapText;
		Zone.LevelMin = Row->LevelMin;
		Zone.Levels = (Row->LevelMax > Row->LevelMin
			? FText::Format(LOCTEXT("Levels", "Levels {0} to {1}"), Row->LevelMin, Row->LevelMax)
			: FText::Format(LOCTEXT("Level", "Level {0}"), Row->LevelMin)).ToString();
		// Inside the torn rim, with room for the name below.
		Zone.Place = FVector2f(FMath::Clamp(Row->MapX, 0.08f, 0.92f), FMath::Clamp(Row->MapY, 0.1f, 0.86f));
		Zone.OpensAfter = Row->OpensAfter;
		for (int32 Index = 0; Index < Row->OpensAfter.Num(); ++Index)
		{
			const FRPGZoneRow* Before = Data->FindZone(Row->OpensAfter[Index]);
			const FString BeforeName = Before ? Before->DisplayName : Row->OpensAfter[Index].ToString();
			if (Index > 0)
			{
				Zone.Needs += Index + 1 < Row->OpensAfter.Num() ? FString(TEXT(", ")) : LOCTEXT("And", " and ").ToString();
			}
			Zone.Needs += BeforeName;
		}
		Zones.Add(MoveTemp(Zone));
	}
	Zones.StableSort([](const FZone& A, const FZone& B) { return A.LevelMin < B.LevelMin; });
	return Biome;
}

// --- State -----------------------------------------------------------------------------------------------------------

UActorComponent* SRPGMapScreen::FindProgress() const
{
	const UWorld* Loaded = World.Get();
	const APlayerController* Player = Loaded ? Loaded->GetFirstPlayerController() : nullptr;
	if (!Player)
	{
		return nullptr;
	}
	const AActor* const Owners[] = { Player->GetPawn(), Player, Player->GetHUD() };
	for (const AActor* Owner : Owners)
	{
		if (!Owner)
		{
			continue;
		}
		for (UActorComponent* Component : Owner->GetComponents())
		{
			if (Cast<IRPGWorldProgress>(Component))
			{
				return Component;
			}
		}
	}
	return nullptr;
}

IRPGWorldProgress* SRPGMapScreen::GetProgress() const
{
	return Cast<IRPGWorldProgress>(ProgressComponent.Get());
}

FName SRPGMapScreen::GetCurrentZone() const
{
	const IRPGWorldProgress* Progress = GetProgress();
	const FName Current = Progress ? Progress->GetCurrentZone() : NAME_None;
	return Current.IsNone() ? FallbackZone : Current;
}

SRPGMapScreen::EState SRPGMapScreen::GetState(const FZone& Zone) const
{
	const IRPGWorldProgress* Progress = GetProgress();
	if (Progress && Progress->IsZoneCleared(Zone.Id))
	{
		return EState::Cleared;
	}
	// The player is there, so it cannot be shut.
	return (Progress && Progress->IsZoneOpen(Zone.Id)) || Zone.Id == GetCurrentZone() ? EState::Open : EState::Locked;
}

bool SRPGMapScreen::CanTravelToChosen() const
{
	const IRPGWorldProgress* Progress = GetProgress();
	return Progress && Zones.IsValidIndex(Chosen) && Zones[Chosen].Id != GetCurrentZone() && GetState(Zones[Chosen]) != EState::Locked
		&& Progress->CanTravel();
}

void SRPGMapScreen::Travel()
{
	IRPGWorldProgress* Progress = GetProgress();
	if (!Progress || !CanTravelToChosen())
	{
		return;
	}
	if (!Progress->TravelTo(Zones[Chosen].Id))
	{
		bRefused = true;
		return;
	}
	// Last, and from a copy, because the delegate may destroy this widget.
	const FSimpleDelegate Done = OnTravelled.IsBound() ? OnTravelled : OnBack;
	Done.ExecuteIfBound();
}

void SRPGMapScreen::SetChosen(int32 Index)
{
	if (Zones.IsValidIndex(Index) && Index != Chosen)
	{
		Chosen = Index;
		bRefused = false;
		PlayCue(TEXT("Hover"));
	}
}

// --- Layout ----------------------------------------------------------------------------------------------------------

SRPGMapScreen::FLayout SRPGMapScreen::GetLayout(const FIntPoint& Screen) const
{
	using namespace RPGMapScreenPrivate;
	FLayout Layout;
	Layout.Sheet = FIntPoint((Screen.X - SheetWidth) / 2, (Screen.Y - SheetHeight) / 2);
	// A window below 1080p cannot show the whole sheet, so it slides to keep the chosen area in view.
	const FVector2f Place = Zones.IsValidIndex(Chosen) ? Zones[Chosen].Place : FVector2f(0.5f, 0.5f);
	if (Screen.X < SheetWidth)
	{
		Layout.Sheet.X = FMath::Clamp((Screen.X - PanelWidth) / 2 - FMath::RoundToInt32(Place.X * SheetWidth), Screen.X - SheetWidth, 0);
	}
	if (Screen.Y < SheetHeight)
	{
		Layout.Sheet.Y = FMath::Clamp(Screen.Y / 2 - FMath::RoundToInt32(Place.Y * SheetHeight), Screen.Y - SheetHeight, 0);
	}
	Layout.PanelX = FMath::Min(Layout.Sheet.X + SheetWidth, Screen.X) - PanelWidth - 14;
	Layout.PanelBottom = FMath::Min(Layout.Sheet.Y + SheetHeight, Screen.Y) - 12;
	return Layout;
}

FIntPoint SRPGMapScreen::GetNode(const FLayout& Layout, const FZone& Zone)
{
	using namespace RPGMapScreenPrivate;
	return Layout.Sheet + FIntPoint(FMath::RoundToInt32(Zone.Place.X * SheetWidth), FMath::RoundToInt32(Zone.Place.Y * SheetHeight));
}

FRPGArtRect SRPGMapScreen::GetLabel(const FIntPoint& Node, const FZone& Zone)
{
	const int32 Width = FMath::Max(FRPGArtPainter::MeasureText(Zone.Name, ERPGPixelFont::Bold),
		FRPGArtPainter::MeasureText(Zone.Levels, ERPGPixelFont::Text)) + 20;
	return { Node.X - Width / 2, Node.Y + 20, Width, 32 };
}

SRPGMapScreen::FPanelText SRPGMapScreen::GetPanelText() const
{
	using namespace RPGMapScreenPrivate;
	FPanelText Words;
	if (!Zones.IsValidIndex(Chosen))
	{
		Words.Body = FRPGArtPainter::WrapText(LOCTEXT("Nothing", "Nothing is charted yet.").ToString(), PanelWidth - 24);
		return Words;
	}

	const FZone& Zone = Zones[Chosen];
	const EState State = GetState(Zone);
	Words.Body = FRPGArtPainter::WrapText(Zone.Description, PanelWidth - 24);
	if (Words.Body.Num() > MaxBodyLines)
	{
		Words.Body.SetNum(MaxBodyLines);
	}

	FText Opens;
	if (!Zone.Needs.IsEmpty())
	{
		Opens = FText::Format(State == EState::Locked ? LOCTEXT("ClearToOpen", "Clear {0} to open it.") : LOCTEXT("OpenedBy", "Opened by clearing {0}."),
			FText::FromString(Zone.Needs));
	}
	else if (State != EState::Locked)
	{
		Opens = LOCTEXT("FromTheStart", "Open from the start.");
	}
	Words.Opens = FRPGArtPainter::WrapText(Opens.ToString(), PanelWidth - 24);

	if (Zone.Id == GetCurrentZone())
	{
		Words.Status = LOCTEXT("Here", "You are here.").ToString();
	}
	else if (bRefused || (State != EState::Locked && !CanTravelToChosen()))
	{
		Words.Status = LOCTEXT("NotNow", "You cannot travel now.").ToString();
	}
	return Words;
}

FRPGArtRect SRPGMapScreen::GetPanel(const FLayout& Layout, const FPanelText& Words)
{
	using namespace RPGMapScreenPrivate;
	const int32 Height = 56 + Words.Body.Num() * 14 + 8 + Words.Opens.Num() * 14 + (Words.Status.IsEmpty() ? 0 : 14) + 40;
	return { Layout.PanelX, Layout.PanelBottom - Height, PanelWidth, Height };
}

TArray<FRPGArtRect> SRPGMapScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMapScreenPrivate;
	const FLayout Layout = GetLayout(Screen);
	const int32 Y = Layout.PanelBottom - TravelHeight - 10;
	return { { Layout.PanelX + 12, Y, TravelWidth, TravelHeight }, { Layout.PanelX + PanelWidth - 12 - TravelWidth, Y, TravelWidth, TravelHeight } };
}

// --- Input -----------------------------------------------------------------------------------------------------------

int32 SRPGMapScreen::FindZoneAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const
{
	using namespace RPGMapScreenPrivate;
	const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const FLayout Layout = GetLayout(FRPGArtPainter::GetArtSize(MyGeometry));
	if (GetPanel(Layout, GetPanelText()).Contains(Mouse))
	{
		return INDEX_NONE;
	}
	for (int32 Index = Zones.Num() - 1; Index >= 0; --Index)
	{
		const FIntPoint Node = GetNode(Layout, Zones[Index]);
		const FRPGArtRect Seal = { Node.X - SealReach, Node.Y - SealReach, SealReach * 2, SealReach * 2 };
		if (Seal.Contains(Mouse) || GetLabel(Node, Zones[Index]).Contains(Mouse))
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

FReply SRPGMapScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FReply Reply = SRPGMenuScreen::OnMouseMove(MyGeometry, MouseEvent);
	const int32 Index = FindZoneAt(MyGeometry, MouseEvent);
	if (Index != Hovered)
	{
		Hovered = Index;
		if (Index != INDEX_NONE && Index != Chosen)
		{
			PlayCue(TEXT("Hover"));
		}
	}
	return Reply;
}

FReply SRPGMapScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		const int32 Index = FindZoneAt(MyGeometry, MouseEvent);
		if (Index != INDEX_NONE)
		{
			SetChosen(Index);
			return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
		}
	}
	return SRPGMenuScreen::OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGMapScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		const int32 Index = FindZoneAt(MyGeometry, MouseEvent);
		if (Index != INDEX_NONE && Index == Chosen)
		{
			Travel();
			return FReply::Handled();
		}
	}
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGMapScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	if (RPGKeys::Matches(ERPGAction::Map, InKeyEvent.GetKey()) && !RPGKeys::IsMenuKey(InKeyEvent.GetKey()))
	{
		if (!InKeyEvent.IsRepeat())
		{
			Choose(1);
		}
		return FReply::Handled();
	}
	// The road leads up and to the right.
	switch (GetNavigation(InKeyEvent.GetKey()))
	{
	case ENavigation::Up:
	case ENavigation::Right:
		Select(0);
		SetChosen(Chosen + 1);
		return FReply::Handled();
	case ENavigation::Down:
	case ENavigation::Left:
		Select(0);
		SetChosen(Chosen - 1);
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

void SRPGMapScreen::DrawRoads(FRPGArtPainter& Painter, const FLayout& Layout) const
{
	for (int32 Index = 0; Index < Zones.Num(); ++Index)
	{
		const bool bOpen = GetState(Zones[Index]) != EState::Locked;
		for (const FName Id : Zones[Index].OpensAfter)
		{
			const FZone* Before = Zones.FindByPredicate([Id](const FZone& Zone) { return Zone.Id == Id; });
			if (!Before)
			{
				continue;
			}
			const FIntPoint FromNode = GetNode(Layout, *Before);
			const FIntPoint ToNode = GetNode(Layout, Zones[Index]);
			const FVector2f Start(static_cast<float>(FromNode.X), static_cast<float>(FromNode.Y));
			const FVector2f End(static_cast<float>(ToNode.X), static_cast<float>(ToNode.Y));
			// Bent to one side and then the other, like a road.
			const FVector2f Along = End - Start;
			const FVector2f Side = FVector2f(-Along.Y, Along.X) / FMath::Max(Along.Size(), 1.f);
			const FVector2f Bend = (Start + End) * 0.5f + Side * (Index % 2 ? 20.f : -20.f);

			constexpr int32 Steps = 240;
			float Travelled = 0.f;
			FVector2f Last = Start;
			for (int32 Step = 1; Step < Steps; ++Step)
			{
				const float T = static_cast<float>(Step) / (Steps - 1);
				const FVector2f Point = Start * FMath::Square(1.f - T) + Bend * (2.f * (1.f - T) * T) + End * FMath::Square(T);
				Travelled += FVector2f::Distance(Point, Last);
				Last = Point;
				if (Travelled >= 8.f && FVector2f::Distance(Point, Start) > 21.f && FVector2f::Distance(Point, End) > 21.f)
				{
					Travelled = 0.f;
					const int32 X = FMath::RoundToInt32(Point.X);
					const int32 Y = FMath::RoundToInt32(Point.Y);
					Painter.Rect(X - 2, Y - 2, 5, 5, FLinearColor(FColor(24, 12, 10)).CopyWithNewOpacity(bOpen ? 0.9f : 0.5f));
					Painter.Rect(X - 1, Y - 1, 3, 3, FLinearColor(bOpen ? FColor(196, 40, 30) : FColor(104, 82, 62)));
				}
			}
		}
	}
}

void SRPGMapScreen::DrawLabels(FRPGArtPainter& Painter, const FLayout& Layout) const
{
	for (int32 Index = 0; Index < Zones.Num(); ++Index)
	{
		const FZone& Zone = Zones[Index];
		const FRPGArtRect Label = GetLabel(GetNode(Layout, Zone), Zone);
		const bool bLocked = GetState(Zone) == EState::Locked;
		const bool bMarked = Index == Chosen || Index == Hovered;
		Painter.Tooltip(Label);
		Painter.Text(Zone.Name, Label.CenterX(), Label.Y + 6, ERPGPixelFont::Bold,
			bMarked ? RPGArtColor::Gold : bLocked ? RPGArtColor::Muted : RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.Text(Zone.Levels, Label.CenterX(), Label.Y + 18, ERPGPixelFont::Text,
			bLocked ? RPGArtColor::Disabled : RPGArtColor::Muted, ERPGTextAlign::Center);
	}
}

void SRPGMapScreen::DrawPanel(FRPGArtPainter& Painter, const FLayout& Layout) const
{
	const FPanelText Words = GetPanelText();
	const FRPGArtRect Panel = GetPanel(Layout, Words);
	Painter.Panel(Panel);

	const bool bArea = Zones.IsValidIndex(Chosen);
	const EState State = bArea ? GetState(Zones[Chosen]) : EState::Locked;
	if (bArea)
	{
		const FZone& Zone = Zones[Chosen];
		Painter.Text(Zone.Name, Panel.CenterX(), Panel.Y + 14, ERPGPixelFont::Bold, RPGArtColor::Gold, ERPGTextAlign::Center);
		Painter.Text(Zone.Levels, Panel.X + 14, Panel.Y + 30, ERPGPixelFont::Text, RPGArtColor::Muted);
		const FText Label = State == EState::Cleared ? LOCTEXT("StateCleared", "Cleared")
			: State == EState::Open ? LOCTEXT("StateOpen", "Open") : LOCTEXT("StateLocked", "Locked");
		const FLinearColor Color = State == EState::Cleared ? RPGArtColor::Green : State == EState::Open ? RPGArtColor::Gold : RPGArtColor::Red;
		Painter.Text(Label.ToString(), Panel.Right() - 14, Panel.Y + 30, ERPGPixelFont::Bold, Color, ERPGTextAlign::Right);
		Painter.Divider(Panel.CenterX(), Panel.Y + 41);
	}

	int32 Y = Panel.Y + 56;
	for (const FString& Line : Words.Body)
	{
		Painter.Text(Line, Panel.X + 12, Y);
		Y += 14;
	}
	Y += 8;
	for (const FString& Line : Words.Opens)
	{
		Painter.Text(Line, Panel.X + 12, Y, ERPGPixelFont::Text, State == EState::Locked ? RPGArtColor::Red : RPGArtColor::Muted);
		Y += 14;
	}
	Painter.Text(Words.Status, Panel.X + 12, Y, ERPGPixelFont::Text, RPGArtColor::Frost);
}

int32 SRPGMapScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGMapScreenPrivate;

	const float Age = GetAge();
	const float Appear = FMath::Clamp(Age * 7.f, 0.f, 1.f);
	const FLinearColor Fade(1.f, 1.f, 1.f, Appear);

	// The sheet and the markers are pictures of their own, so each change of picture needs a new layer and painter.
	FRPGArtPainter Back(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Back.GetSize();
	Back.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.88f * Appear));
	const FLayout Layout = GetLayout(Size);

	const int32 SheetLayer = Back.GetLayer() + 1;
	DrawPart(OutDrawElements, AllottedGeometry, SheetLayer, GetPicture(0), FIntRect(0, 0, SheetWidth, SheetHeight), Layout.Sheet, Fade);

	FRPGArtPainter Roads(OutDrawElements, AllottedGeometry, SheetLayer + 1);
	Roads.SetOpacity(Appear);
	DrawRoads(Roads, Layout);

	const int32 MarkerLayer = Roads.GetLayer() + 1;
	const FRPGUIPicture* const Markers = GetPicture(1);
	const float Pulse = 0.55f + 0.45f * FMath::Sin(Age * 3.f);
	const FName Current = GetCurrentZone();
	for (int32 Index = 0; Index < Zones.Num(); ++Index)
	{
		const FIntPoint Node = GetNode(Layout, Zones[Index]);
		const EState State = GetState(Zones[Index]);
		const auto Put = [&](EMarker Marker, const FIntPoint& Center, const FLinearColor& Tint)
		{
			DrawMarker(OutDrawElements, AllottedGeometry, MarkerLayer, Markers, Marker, Center, Tint.CopyWithNewOpacity(Tint.A * Appear));
		};
		// An area that waits to be cleared glows.
		if (State == EState::Open)
		{
			Put(EMarker::Glow, Node, FLinearColor(FColor(255, 150, 70)).CopyWithNewOpacity(Pulse));
		}
		else if (Index == Hovered && Index != Chosen)
		{
			Put(EMarker::Glow, Node, FLinearColor(1.f, 1.f, 1.f, 0.6f));
		}
		Put(State == EState::Cleared ? EMarker::Cleared : State == EState::Open ? EMarker::Open : EMarker::Locked, Node, FLinearColor::White);
		if (Index == Chosen)
		{
			Put(EMarker::Chosen, Node, FLinearColor::White);
		}
		if (Zones[Index].Id == Current)
		{
			// The mage stands over the seal and breathes.
			Put(EMarker::Here, Node - FIntPoint(0, 34 + FMath::RoundToInt32(FMath::Sin(Age * 2.5f))), FLinearColor::White);
		}
	}

	FRPGArtPainter Top(OutDrawElements, AllottedGeometry, MarkerLayer + 1);
	Top.SetOpacity(Appear);
	DrawLabels(Top, Layout);
	Top.TitlePlate(Size.X / 2, FMath::Max(Layout.Sheet.Y - 4, 2), LOCTEXT("Title", "The map").ToString());
	DrawPanel(Top, Layout);
	DrawButtons(Top);
	return Top.GetLayer();
}

#undef LOCTEXT_NAMESPACE
