#include "UI/Tree/SRPGUpgradeScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGPanelSkin.h"
#include "Crafting/RPGStatText.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "UI/Art/RPGPanelCanvas.h"
#include "UI/Tree/RPGTreeArt.h"

#define LOCTEXT_NAMESPACE "RPGUpgradeScreen"

/** Everything here is in units of FRPGPanelCanvas. Tools/UI/tree_mockup.py has the same numbers. */
namespace RPGUpgradeScreenPrivate
{
	constexpr int32 HeaderHeight = 38;
	constexpr int32 PanelWidth = 216;
	constexpr int32 ButtonWidth = 94;
	constexpr int32 ButtonHeight = 22;
	constexpr int32 GoalHeight = 15;
	constexpr int32 MaxGoals = 3;
	constexpr int32 DragThreshold = 4;
	constexpr int32 ZoomLevels = 3;
	/** Distance of neighbours at the two close zoom levels. The first level fits the whole tree. */
	constexpr int32 CloseUnit = 40;
	constexpr int32 ClosestUnit = 56;

	/** Life, Damage, Class, Speed: the way each branch leads. */
	const FIntPoint Outward[] = { FIntPoint(0, -1), FIntPoint(1, 0), FIntPoint(0, 1), FIntPoint(-1, 0) };

	int32 FindBranch(FName Branch)
	{
		static const FName Names[] = { TEXT("Life"), TEXT("Damage"), TEXT("Class"), TEXT("Speed") };
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
		{
			if (Names[Index] == Branch)
			{
				return Index;
			}
		}
		return 0;
	}

	FLinearColor GetBranchColor(int32 Branch, const FLinearColor& ClassColor)
	{
		switch (Branch)
		{
		case 0: return FLinearColor(FColor(232, 84, 96));
		case 1: return FLinearColor(FColor(246, 196, 72));
		case 3: return FLinearColor(FColor(104, 188, 255));
		default: return ClassColor;
		}
	}

	FLinearColor Shade(const FLinearColor& Color, float Light)
	{
		return FLinearColor(Color.R * Light, Color.G * Light, Color.B * Light, Color.A);
	}

	void Write(FRPGPanelCanvas& Canvas, const FString& String, int32 X, int32 Y, RPGPanelSkin::EText Style, const FLinearColor& Color,
		ERPGTextAlign Align = ERPGTextAlign::Left)
	{
		RPGPanelSkin::Text(Canvas, String, static_cast<float>(X), static_cast<float>(Y), Style, Color, Align);
	}

	int32 Measure(const FString& String, RPGPanelSkin::EText Style)
	{
		return FMath::CeilToInt32(RPGPanelSkin::MeasureText(String, Style));
	}

	void DrawButton(FRPGPanelCanvas& Canvas, const FRPGArtRect& Area, const FText& Label, bool bEnabled, const FIntPoint& Point)
	{
		RPGPanelSkin::Button(Canvas, static_cast<float>(Area.X), static_cast<float>(Area.Y), static_cast<float>(Area.W), static_cast<float>(Area.H),
			Label.ToString(), !bEnabled ? RPGPanelSkin::EButton::Disabled
				: Area.Contains(Point) ? RPGPanelSkin::EButton::Hovered : RPGPanelSkin::EButton::Ready);
	}

	/** The number that a next big upgrade has, on the tree and in the panel. 9 by 11. */
	void DrawBadge(FRPGPanelCanvas& Canvas, int32 X, int32 Y, int32 Number)
	{
		Canvas.Rect(X - 1, Y - 1, 11, 13, RPGArtColor::Gold);
		Canvas.Rect(X, Y, 9, 11, FLinearColor(FColor(22, 17, 14)));
		Write(Canvas, FString::FromInt(Number), X + 5, Y + 2, RPGPanelSkin::EText::Small, RPGArtColor::Cream, ERPGTextAlign::Center);
	}

	/** A line between two nodes: straight or at 45 degrees. */
	void DrawLine(FRPGPanelCanvas& Canvas, const FIntPoint& From, const FIntPoint& To, int32 Width, const FLinearColor& Color)
	{
		const FIntPoint Along = To - From;
		if (Along.X == 0 || Along.Y == 0)
		{
			Canvas.Rect(FMath::Min(From.X, To.X) - Width / 2, FMath::Min(From.Y, To.Y) - Width / 2, FMath::Abs(Along.X) + Width,
				FMath::Abs(Along.Y) + Width, Color);
			return;
		}
		const int32 Length = FMath::Max(FMath::Abs(Along.X), FMath::Abs(Along.Y));
		for (int32 Step = 0; Step <= Length; Step += FMath::Max(1, Width - 1))
		{
			Canvas.Rect(From.X + FMath::Sign(Along.X) * Step - Width / 2, From.Y + FMath::Sign(Along.Y) * Step - Width / 2, Width, Width, Color);
		}
	}
}

void SRPGUpgradeScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnBack = InArgs._OnBack;
	OnAskReset = InArgs._OnAskReset;
	SourceComponent = RPGTreeArt::FindClassSource(World.Get());
	ReadTree();
	SetupMenu(TArray<FRPGMenuEntry>(), 0, { TEXT("tree_atlas.png") });
}

void SRPGUpgradeScreen::ReadTree()
{
	const IRPGClassSource* Source = GetSource();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const FName ClassId = Source ? Source->GetClassId() : NAME_None;
	const FRPGClassRow* Class = Data ? Data->FindClass(ClassId) : nullptr;
	if (!Class)
	{
		return;
	}
	ClassName = Class->DisplayName;
	ClassColor = Class->Color;

	TArray<const FRPGUpgradeRow*> Rows;
	TMap<FName, int32> Places;
	for (const FName Id : Data->GetUpgradeIds())
	{
		const FRPGUpgradeRow* Row = Data->FindUpgrade(Id);
		if (!Row || Row->ClassId != ClassId)
		{
			continue;
		}
		FNode Node;
		Node.Id = Id;
		Node.Name = Row->DisplayName;
		Node.Kind = Row->Kind;
		Node.Branch = RPGUpgradeScreenPrivate::FindBranch(Row->Branch);
		Node.Place = FIntPoint(FMath::RoundToInt32(Row->X), FMath::RoundToInt32(Row->Y));
		for (const TPair<ERPGStat, float>& Stat : Row->Stats)
		{
			Node.Stats.Emplace(Stat.Key, Stat.Value);
		}
		Extent = FMath::Max3(Extent, FMath::Abs(Node.Place.X), FMath::Abs(Node.Place.Y));
		// The small nodes of a branch carry its name.
		if (Node.Kind == ERPGUpgradeKind::Small && BranchNames[Node.Branch].IsEmpty())
		{
			BranchNames[Node.Branch] = Node.Name;
		}
		if (Node.Kind == ERPGUpgradeKind::Start)
		{
			Chosen = Nodes.Num();
		}
		Places.Add(Id, Nodes.Num());
		Rows.Add(Row);
		Nodes.Add(MoveTemp(Node));
	}
	// The links of the row first, in their order, then the ones that only the other side names.
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		for (const FName Id : Rows[Index]->Links)
		{
			if (const int32* Other = Places.Find(Id))
			{
				Nodes[Index].Links.AddUnique(*Other);
			}
		}
	}
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		for (const FName Id : Rows[Index]->Links)
		{
			if (const int32* Other = Places.Find(Id))
			{
				Nodes[*Other].Links.AddUnique(Index);
			}
		}
	}
	if (Chosen == INDEX_NONE && Nodes.Num() > 0)
	{
		Chosen = 0;
	}
}

// --- State -----------------------------------------------------------------------------------------------------------

IRPGClassSource* SRPGUpgradeScreen::GetSource() const
{
	return Cast<IRPGClassSource>(SourceComponent.Get());
}

SRPGUpgradeScreen::FReach SRPGUpgradeScreen::GetReach() const
{
	const IRPGClassSource* Source = GetSource();
	FReach Reach;
	Reach.Points = Source ? Source->GetUpgradePoints() : 0;
	Reach.Owned.Init(false, Nodes.Num());
	Reach.Cost.Init(MAX_int32, Nodes.Num());
	Reach.From.Init(INDEX_NONE, Nodes.Num());

	TArray<int32> Queue;
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		Reach.Owned[Index] = Nodes[Index].Kind == ERPGUpgradeKind::Start || (Source && Source->OwnsUpgrade(Nodes[Index].Id));
		if (Reach.Owned[Index])
		{
			Reach.Cost[Index] = 0;
			Queue.Add(Index);
		}
	}
	for (int32 Head = 0; Head < Queue.Num(); ++Head)
	{
		const int32 Here = Queue[Head];
		for (const int32 Other : Nodes[Here].Links)
		{
			if (Reach.Cost[Other] == MAX_int32)
			{
				Reach.Cost[Other] = Reach.Cost[Here] + 1;
				Reach.From[Other] = Here;
				Queue.Add(Other);
			}
		}
	}
	return Reach;
}

TArray<int32> SRPGUpgradeScreen::GetGoals(const FReach& Reach) const
{
	TArray<int32> Goals;
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const ERPGUpgradeKind Kind = Nodes[Index].Kind;
		if (!Reach.Owned[Index] && (Kind == ERPGUpgradeKind::Notable || Kind == ERPGUpgradeKind::Keystone))
		{
			Goals.Add(Index);
		}
	}
	Goals.StableSort([&Reach](int32 A, int32 B) { return Reach.Cost[A] < Reach.Cost[B]; });
	if (Goals.Num() > RPGUpgradeScreenPrivate::MaxGoals)
	{
		Goals.SetNum(RPGUpgradeScreenPrivate::MaxGoals);
	}
	return Goals;
}

bool SRPGUpgradeScreen::CanReset(const FReach& Reach) const
{
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		if (Reach.Owned[Index] && Nodes[Index].Kind != ERPGUpgradeKind::Start)
		{
			return OnAskReset.IsBound();
		}
	}
	return false;
}

void SRPGUpgradeScreen::SetChosen(int32 Index)
{
	if (Nodes.IsValidIndex(Index) && Index != Chosen)
	{
		Chosen = Index;
		PlayCue(TEXT("Hover"));
	}
}

void SRPGUpgradeScreen::Buy(int32 Index)
{
	IRPGClassSource* Source = GetSource();
	if (Source && Nodes.IsValidIndex(Index) && Source->CanBuyUpgrade(Nodes[Index].Id) && Source->BuyUpgrade(Nodes[Index].Id))
	{
		PlayCue(TEXT("Click"));
	}
}

void SRPGUpgradeScreen::AskReset()
{
	if (CanReset(GetReach()))
	{
		PlayCue(TEXT("Click"));
		OnAskReset.ExecuteIfBound(FSimpleDelegate::CreateSP(this, &SRPGUpgradeScreen::ResetTree));
	}
}

void SRPGUpgradeScreen::ResetTree()
{
	if (IRPGClassSource* Source = GetSource())
	{
		Source->ResetUpgrades();
	}
}

void SRPGUpgradeScreen::Close()
{
	PlayCue(TEXT("Click"));
	// A copy, because the delegate may destroy this widget.
	const FSimpleDelegate Back = OnBack;
	Back.ExecuteIfBound();
}

// --- Layout ----------------------------------------------------------------------------------------------------------

SRPGUpgradeScreen::FLayout SRPGUpgradeScreen::GetLayout(const FIntPoint& Screen) const
{
	using namespace RPGUpgradeScreenPrivate;
	FLayout Layout;
	if (Nodes.IsEmpty())
	{
		// Only a small window that says so.
		Layout.Panel = FRPGArtRect::Centered(Screen, 300, 120);
		return Layout;
	}
	Layout.Panel = { Screen.X - PanelWidth - 8, HeaderHeight + 2, PanelWidth, Screen.Y - HeaderHeight - 8 };
	Layout.Tree = { 8, HeaderHeight + 2, Layout.Panel.X - 16, Layout.Panel.H };
	Layout.Unit = Zoom == 0 ? FMath::Clamp((FMath::Min(Layout.Tree.W, Layout.Tree.H) - 52) / (2 * Extent), 16, 28)
		: Zoom == 1 ? CloseUnit : ClosestUnit;
	Layout.Scale = Zoom < 2 ? 1 : 2;
	const FVector2f Shift = Zoom == 0 ? FVector2f(0.f, 0.f) : Pan * static_cast<float>(Layout.Unit);
	Layout.Origin = FIntPoint(Layout.Tree.CenterX() - FMath::RoundToInt32(Shift.X),
		Layout.Tree.Y + Layout.Tree.H / 2 - FMath::RoundToInt32(Shift.Y));
	return Layout;
}

FIntPoint SRPGUpgradeScreen::GetPoint(const FLayout& Layout, const FNode& Node)
{
	return Layout.Origin + Node.Place * Layout.Unit;
}

int32 SRPGUpgradeScreen::FindNodeAt(const FLayout& Layout, const FIntPoint& Point) const
{
	if (!Layout.Tree.Contains(Point))
	{
		return INDEX_NONE;
	}
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const FIntPoint Center = GetPoint(Layout, Nodes[Index]);
		const int32 Half = RPGTreeArt::GetNodeSize(Nodes[Index].Kind) * Layout.Scale / 2 + 1;
		if (FMath::Abs(Point.X - Center.X) <= Half && FMath::Abs(Point.Y - Center.Y) <= Half)
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

int32 SRPGUpgradeScreen::FindNeighbour(int32 From, const FVector2f& Direction) const
{
	if (!Nodes.IsValidIndex(From))
	{
		return INDEX_NONE;
	}
	int32 Best = INDEX_NONE;
	float BestScore = TNumericLimits<float>::Max();
	// The nearer and the straighter the better, and only within the cone.
	const auto Consider = [this, From, &Direction, &Best, &BestScore](int32 Index, float Cone)
	{
		if (Index == From)
		{
			return;
		}
		const FIntPoint Step = Nodes[Index].Place - Nodes[From].Place;
		const FVector2f Way(static_cast<float>(Step.X), static_cast<float>(Step.Y));
		const float Length = Way.Size();
		const float Along = FVector2f::DotProduct(Way, Direction) / FMath::Max(Length, 0.01f);
		const float Score = Length * (2.5f - 1.5f * Along);
		if (Along > Cone && Score < BestScore - 0.001f)
		{
			Best = Index;
			BestScore = Score;
		}
	};
	// Along a link if one leads that way, otherwise to the nearest node that way.
	for (const int32 Index : Nodes[From].Links)
	{
		Consider(Index, 0.35f);
	}
	if (Best == INDEX_NONE)
	{
		for (int32 Index = 0; Index < Nodes.Num(); ++Index)
		{
			Consider(Index, 0.6f);
		}
	}
	return Best;
}

FRPGArtRect SRPGUpgradeScreen::GetResetButton(const FLayout& Layout)
{
	using namespace RPGUpgradeScreenPrivate;
	return { Layout.Panel.X + 10, Layout.Panel.Bottom() - ButtonHeight - 10, ButtonWidth, ButtonHeight };
}

FRPGArtRect SRPGUpgradeScreen::GetCloseButton(const FLayout& Layout)
{
	using namespace RPGUpgradeScreenPrivate;
	// Without a tree there is no reset, and the button stands in the middle.
	const int32 X = Layout.Tree.W == 0 ? Layout.Panel.CenterX() - ButtonWidth / 2 : Layout.Panel.Right() - ButtonWidth - 10;
	return { X, Layout.Panel.Bottom() - ButtonHeight - 10, ButtonWidth, ButtonHeight };
}

FRPGArtRect SRPGUpgradeScreen::GetGoalRow(const FLayout& Layout, int32 Index)
{
	using namespace RPGUpgradeScreenPrivate;
	const int32 Bottom = GetResetButton(Layout).Y - 8;
	return { Layout.Panel.X + 8, Bottom - (MaxGoals - Index) * GoalHeight, Layout.Panel.W - 16, GoalHeight };
}

void SRPGUpgradeScreen::ClampPan()
{
	const float Limit = Zoom == 0 ? 0.f : static_cast<float>(Extent);
	Pan = FVector2f(FMath::Clamp(Pan.X, -Limit, Limit), FMath::Clamp(Pan.Y, -Limit, Limit));
}

void SRPGUpgradeScreen::ZoomBy(int32 Step, const FIntPoint& Screen, const FIntPoint& Anchor)
{
	const int32 Next = FMath::Clamp(Zoom + Step, 0, RPGUpgradeScreenPrivate::ZoomLevels - 1);
	if (Next == Zoom || Nodes.IsEmpty())
	{
		return;
	}
	const FLayout Before = GetLayout(Screen);
	const FVector2f Under = FVector2f(Anchor - Before.Origin) / static_cast<float>(Before.Unit);
	Zoom = Next;
	const FLayout After = GetLayout(Screen);
	const FIntPoint Middle(After.Tree.CenterX(), After.Tree.Y + After.Tree.H / 2);
	Pan = Under - FVector2f(Anchor - Middle) / static_cast<float>(After.Unit);
	ClampPan();
	PlayCue(TEXT("Hover"));
}

void SRPGUpgradeScreen::Follow(const FIntPoint& Screen)
{
	if (Zoom == 0 || !Nodes.IsValidIndex(Chosen))
	{
		return;
	}
	const FLayout Layout = GetLayout(Screen);
	const FIntPoint Point = GetPoint(Layout, Nodes[Chosen]);
	constexpr int32 Margin = 48;
	const int32 OverX = FMath::Max(0, Point.X - (Layout.Tree.Right() - Margin)) + FMath::Min(0, Point.X - (Layout.Tree.X + Margin));
	const int32 OverY = FMath::Max(0, Point.Y - (Layout.Tree.Bottom() - Margin)) + FMath::Min(0, Point.Y - (Layout.Tree.Y + Margin));
	Pan += FVector2f(static_cast<float>(OverX), static_cast<float>(OverY)) / static_cast<float>(Layout.Unit);
	ClampPan();
}

// --- Input -----------------------------------------------------------------------------------------------------------

FReply SRPGUpgradeScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
	LastScreen = RPGTreeArt::GetCanvasSize(MyGeometry);
	if (bHeld)
	{
		const FIntPoint Moved = Mouse - DownAt;
		bDragged = bDragged || FMath::Max(FMath::Abs(Moved.X), FMath::Abs(Moved.Y)) > RPGUpgradeScreenPrivate::DragThreshold;
		if (bDragged && Zoom > 0)
		{
			Pan = PanAtDown - FVector2f(Moved) / static_cast<float>(GetLayout(LastScreen).Unit);
			ClampPan();
		}
	}
	else if (!IsCovered())
	{
		SetChosen(FindNodeAt(GetLayout(LastScreen), Mouse));
	}
	return FReply::Handled();
}

FReply SRPGUpgradeScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// The screen covers the game, so nothing goes through. A click gives it the keyboard back.
	FReply Reply = FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
		LastScreen = RPGTreeArt::GetCanvasSize(MyGeometry);
		DownAt = Mouse;
		PanAtDown = Pan;
		bHeld = true;
		bDragged = false;
		Reply.CaptureMouse(AsShared());
	}
	return Reply;
}

FReply SRPGUpgradeScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || !bHeld)
	{
		return FReply::Handled();
	}
	bHeld = false;
	const FReply Reply = FReply::Handled().ReleaseMouseCapture();
	Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
	LastScreen = RPGTreeArt::GetCanvasSize(MyGeometry);
	if (bDragged)
	{
		return Reply;
	}

	const FLayout Layout = GetLayout(LastScreen);
	const auto Clicked = [this](const FRPGArtRect& Area) { return Area.Contains(DownAt) && Area.Contains(Mouse); };
	if (Clicked(GetCloseButton(Layout)))
	{
		Close();
	}
	else if (Nodes.IsEmpty())
	{
		return Reply;
	}
	else if (Layout.Panel.Contains(Mouse))
	{
		if (Clicked(GetResetButton(Layout)))
		{
			AskReset();
			return Reply;
		}
		const TArray<int32> Goals = GetGoals(GetReach());
		for (int32 Index = 0; Index < Goals.Num(); ++Index)
		{
			if (Clicked(GetGoalRow(Layout, Index)))
			{
				SetChosen(Goals[Index]);
				Follow(LastScreen);
			}
		}
	}
	else
	{
		const int32 Index = FindNodeAt(Layout, Mouse);
		if (Index != INDEX_NONE && Index == FindNodeAt(Layout, DownAt))
		{
			SetChosen(Index);
			Buy(Index);
		}
	}
	return Reply;
}

FReply SRPGUpgradeScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGUpgradeScreen::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	LastScreen = RPGTreeArt::GetCanvasSize(MyGeometry);
	if (MouseEvent.GetWheelDelta() != 0.f)
	{
		ZoomBy(MouseEvent.GetWheelDelta() > 0.f ? 1 : -1, LastScreen, RPGTreeArt::GetMouse(MyGeometry, MouseEvent));
	}
	return FReply::Handled();
}

void SRPGUpgradeScreen::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	bHeld = false;
}

void SRPGUpgradeScreen::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SRPGMenuScreen::OnMouseLeave(MouseEvent);
	Mouse = FIntPoint(-1, -1);
}

FReply SRPGUpgradeScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	LastScreen = RPGTreeArt::GetCanvasSize(MyGeometry);
	const FLayout Layout = GetLayout(LastScreen);
	const FIntPoint Middle(Layout.Tree.CenterX(), Layout.Tree.Y + Layout.Tree.H / 2);
	// Keys zoom around the chosen node.
	const FIntPoint Anchor = Nodes.IsValidIndex(Chosen) && Zoom > 0 ? GetPoint(Layout, Nodes[Chosen]) : Middle;

	if (RPGKeys::Matches(ERPGAction::Upgrades, Key) && !RPGKeys::IsMenuKey(Key))
	{
		if (!InKeyEvent.IsRepeat())
		{
			Close();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::R || Key == EKeys::Gamepad_FaceButton_Top)
	{
		if (!InKeyEvent.IsRepeat())
		{
			AskReset();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::Equals || Key == EKeys::Add || Key == EKeys::PageUp || Key == EKeys::Gamepad_RightShoulder)
	{
		ZoomBy(1, LastScreen, Anchor);
		Follow(LastScreen);
		return FReply::Handled();
	}
	if (Key == EKeys::Hyphen || Key == EKeys::Subtract || Key == EKeys::PageDown || Key == EKeys::Gamepad_LeftShoulder)
	{
		ZoomBy(-1, LastScreen, Anchor);
		Follow(LastScreen);
		return FReply::Handled();
	}

	FVector2f Direction(0.f, 0.f);
	switch (GetNavigation(Key))
	{
	case ENavigation::Up: Direction.Y = -1.f; break;
	case ENavigation::Down: Direction.Y = 1.f; break;
	case ENavigation::Left: Direction.X = -1.f; break;
	case ENavigation::Right: Direction.X = 1.f; break;
	case ENavigation::Accept:
		if (!InKeyEvent.IsRepeat())
		{
			if (Nodes.IsEmpty())
			{
				Close();
			}
			else
			{
				Buy(Chosen);
			}
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
	SetChosen(FindNeighbour(Chosen, Direction));
	Follow(LastScreen);
	return FReply::Handled();
}

// --- Picture ---------------------------------------------------------------------------------------------------------

void SRPGUpgradeScreen::DrawLinks(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;

	// The cheapest way to the chosen node.
	TArray<bool> OnWay;
	OnWay.Init(false, Nodes.Num());
	for (int32 Index = Chosen; Nodes.IsValidIndex(Index) && !Reach.Owned[Index]; Index = Reach.From[Index])
	{
		OnWay[Index] = true;
	}

	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		for (const int32 Other : Nodes[Index].Links)
		{
			if (Other < Index)
			{
				continue;
			}
			const bool bBoth = Reach.Owned[Index] && Reach.Owned[Other];
			const bool bOne = Reach.Owned[Index] != Reach.Owned[Other];
			const bool bWay = (OnWay[Index] && Reach.From[Index] == Other) || (OnWay[Other] && Reach.From[Other] == Index);
			const FIntPoint From = GetPoint(Layout, Nodes[Index]);
			const FIntPoint To = GetPoint(Layout, Nodes[Other]);
			const FIntPoint Half = From + FIntPoint((To.X - From.X) / 2, (To.Y - From.Y) / 2);
			const int32 Width = (bBoth || bWay ? 3 : 2) * Layout.Scale;
			const auto GetColor = [&](int32 End)
			{
				const FLinearColor Branch = GetBranchColor(Nodes[End].Branch, ClassColor);
				return bWay ? RPGArtColor::Cream : bBoth ? Branch : bOne ? Shade(Branch, 0.3f) : FLinearColor(FColor(56, 54, 72));
			};
			DrawLine(Canvas, From, Half, Width, GetColor(Index));
			DrawLine(Canvas, Half, To, Width, GetColor(Other));
		}
	}
}

void SRPGUpgradeScreen::DrawNodes(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FLayout& Layout,
	const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;
	const FRPGUIPicture* const Atlas = GetPicture(0);
	const float Pulse = 0.5f + 0.5f * FMath::Sin(GetAge() * 4.f);

	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const FNode& Node = Nodes[Index];
		const FIntPoint Center = GetPoint(Layout, Node);
		const bool bOwned = Reach.Owned[Index];
		const bool bNext = !bOwned && Reach.Cost[Index] == 1;
		const bool bBig = Node.Kind == ERPGUpgradeKind::Notable || Node.Kind == ERPGUpgradeKind::Keystone;
		const FLinearColor Branch = Node.Kind == ERPGUpgradeKind::Start ? ClassColor : GetBranchColor(Node.Branch, ClassColor);
		const auto Part = [&](RPGTreeArt::EPart Which, const FLinearColor& Tint)
		{
			RPGTreeArt::DrawNodePart(Elements, Allotted, Layer, Atlas, Node.Kind, Which, Center, Layout.Scale, Tint);
		};

		if (bOwned)
		{
			Part(RPGTreeArt::EPart::Glow, Branch.CopyWithNewOpacity(0.45f));
		}
		else if (bNext && Reach.Points > 0)
		{
			// What can be bought right now breathes.
			Part(RPGTreeArt::EPart::Glow, RPGArtColor::Cream.CopyWithNewOpacity(0.35f + 0.65f * Pulse));
		}
		Part(RPGTreeArt::EPart::Plate, FLinearColor::White);
		if (bOwned)
		{
			Part(RPGTreeArt::EPart::Fill, Shade(Branch, 0.55f));
		}
		Part(RPGTreeArt::EPart::Rim, bOwned || bNext ? Branch : bBig ? Shade(Branch, 0.3f) : FLinearColor(FColor(92, 88, 108)));

		int32 Icon = RPGTreeArt::StarIcon;
		for (const TPair<ERPGStat, float>& Stat : Node.Stats)
		{
			if (Stat.Value > 0.f)
			{
				Icon = static_cast<int32>(Stat.Key);
				break;
			}
		}
		RPGTreeArt::DrawStatIcon(Elements, Allotted, Layer, Atlas, Icon, Center, Layout.Scale,
			bOwned || bNext ? RPGArtColor::Cream : FLinearColor(FColor(132, 126, 146)));

		if (Index == Chosen)
		{
			Part(RPGTreeArt::EPart::Cursor, RPGArtColor::Gold);
		}
	}
}

void SRPGUpgradeScreen::DrawNames(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;

	// The branches, each beyond its last node, with the points that are in it.
	for (int32 Branch = 0; Branch < UE_ARRAY_COUNT(BranchNames); ++Branch)
	{
		int32 Spent = 0;
		for (int32 Index = 0; Index < Nodes.Num(); ++Index)
		{
			Spent += Reach.Owned[Index] && Nodes[Index].Branch == Branch && Nodes[Index].Kind != ERPGUpgradeKind::Start ? 1 : 0;
		}
		const FIntPoint Tip = Layout.Origin + Outward[Branch] * (Extent * Layout.Unit);
		const int32 Half = RPGTreeArt::GetNodeSize(ERPGUpgradeKind::Keystone) * Layout.Scale / 2;
		// Beside the upper and lower ends, below the left and right ones.
		const bool bBeside = Outward[Branch].X == 0;
		const int32 X = bBeside ? Tip.X + Half + 8 : Tip.X;
		// Low enough on the sides to pass under the name of the big node next to the last one.
		const int32 Y = bBeside ? Tip.Y - 9 : Tip.Y + Half + 16;
		const ERPGTextAlign Align = bBeside ? ERPGTextAlign::Left : ERPGTextAlign::Center;
		Write(Canvas, BranchNames[Branch], X, Y, RPGPanelSkin::EText::Heading, GetBranchColor(Branch, ClassColor), Align);
		Write(Canvas, FText::Format(LOCTEXT("Spent", "{0} {0}|plural(one=point,other=points)"), Spent).ToString(), X, Y + 12,
			RPGPanelSkin::EText::Small, RPGPanelSkin::GetToneColor(RPGPanelSkin::ETone::Dim), Align);
	}

	// Close up every big node has its name. The whole tree has no room for them.
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const FNode& Node = Nodes[Index];
		const bool bBig = Node.Kind == ERPGUpgradeKind::Notable || Node.Kind == ERPGUpgradeKind::Keystone;
		if (!bBig || Zoom == 0)
		{
			continue;
		}
		const FIntPoint Center = GetPoint(Layout, Node);
		const int32 Half = RPGTreeArt::GetNodeSize(Node.Kind) * Layout.Scale / 2;
		// The last two of a branch are neighbours, so their names go to opposite sides.
		const bool bAbove = Node.Branch == 2 ? Node.Kind == ERPGUpgradeKind::Notable && Node.Place.X == 0 : Node.Kind == ERPGUpgradeKind::Keystone;
		const int32 Y = bAbove ? Center.Y - Half - 11 : Center.Y + Half + 3;
		const int32 Width = Measure(Node.Name, RPGPanelSkin::EText::Small);
		Canvas.Rect(Center.X - Width / 2 - 3, Y - 2, Width + 6, 11, FLinearColor(FColor(10, 9, 15)).CopyWithNewOpacity(0.9f));
		Write(Canvas, Node.Name, Center.X - Width / 2, Y, RPGPanelSkin::EText::Small,
			Reach.Owned[Index] ? GetBranchColor(Node.Branch, ClassColor) : RPGArtColor::Cream);
	}

	const TArray<int32> Goals = GetGoals(Reach);
	for (int32 Index = 0; Index < Goals.Num(); ++Index)
	{
		const FIntPoint Center = GetPoint(Layout, Nodes[Goals[Index]]);
		const int32 Half = RPGTreeArt::GetNodeSize(Nodes[Goals[Index]].Kind) * Layout.Scale / 2;
		DrawBadge(Canvas, Center.X + Half - 5, Center.Y - Half - 5, Index + 1);
	}
}

void SRPGUpgradeScreen::DrawHeader(FRPGPanelCanvas& Canvas, int32 Width) const
{
	using namespace RPGUpgradeScreenPrivate;
	Canvas.Rect(0, 0, Width, HeaderHeight, FLinearColor(FColor(20, 19, 28)));
	Canvas.Rect(0, HeaderHeight - 1, Width, 1, FLinearColor(FColor(52, 52, 68)));
	const FString Title = LOCTEXT("Title", "Upgrades").ToString();
	Write(Canvas, Title, 14, 11, RPGPanelSkin::EText::Title, RPGArtColor::Cream);
	Write(Canvas, ClassName, 14 + Measure(Title, RPGPanelSkin::EText::Title) + 12, 15, RPGPanelSkin::EText::Heading, ClassColor);

	const RPGPanelSkin::FHint Hints[] = { { TEXT("LMB"), TEXT("Buy") }, { TEXT("Drag"), TEXT("Move") }, { TEXT("Wheel"), TEXT("Zoom") },
		{ TEXT("Arrows"), TEXT("Choose") }, { TEXT("R"), TEXT("Reset") },
		{ RPGKeys::GetKeyLabel(ERPGAction::Upgrades), TEXT("Close") } };
	// As wide as Hints makes them, to end at the right edge.
	int32 Total = 0;
	for (const RPGPanelSkin::FHint& Hint : Hints)
	{
		const FString Key(Hint.Key);
		const int32 KeyWidth = Key == TEXT("LMB") || Key == TEXT("RMB") ? 11 : Key.Len() == 1 ? 15 : Measure(Key, RPGPanelSkin::EText::Small);
		Total += KeyWidth + 5 + Measure(Hint.What, RPGPanelSkin::EText::Small) + 16;
	}
	RPGPanelSkin::Hints(Canvas, Hints, static_cast<float>(Width - Total), 12.f);
}

void SRPGUpgradeScreen::DrawPanel(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach,
	TArray<TPair<int32, FIntPoint>>& OutIcons) const
{
	using namespace RPGUpgradeScreenPrivate;
	using RPGPanelSkin::EText;
	using RPGPanelSkin::ETone;
	const FRPGArtRect& Panel = Layout.Panel;
	const FLinearColor Dim = RPGPanelSkin::GetToneColor(ETone::Dim);
	Canvas.NineSlice(TEXT("window"), Panel.X, Panel.Y, Panel.W, Panel.H, 16);
	const int32 X = Panel.X + 12;

	// Points.
	const FString Points = FString::FromInt(Reach.Points);
	Write(Canvas, Points, X, Panel.Y + 12, EText::Title, Reach.Points > 0 ? RPGArtColor::Gold : Dim);
	Write(Canvas, FText::Format(LOCTEXT("Points", "{0}|plural(one=point,other=points) to spend"), Reach.Points).ToString(),
		X + Measure(Points, EText::Title) + 8, Panel.Y + 16, EText::Heading, Reach.Points > 0 ? RPGArtColor::Cream : Dim);
	Write(Canvas, LOCTEXT("Earn", "One for each level and each new boss.").ToString(), X, Panel.Y + 34, EText::Small, Dim);
	Canvas.Rect(X, Panel.Y + 46, Panel.W - 24, 1, FLinearColor(FColor(52, 52, 68)));

	// The chosen node.
	if (Nodes.IsValidIndex(Chosen))
	{
		const FNode& Node = Nodes[Chosen];
		const bool bStart = Node.Kind == ERPGUpgradeKind::Start;
		const bool bOwned = Reach.Owned[Chosen];
		const FLinearColor Branch = bStart ? ClassColor : GetBranchColor(Node.Branch, ClassColor);
		int32 Y = Panel.Y + 56;
		Write(Canvas, Node.Name, X, Y, EText::Heading, Branch);
		const FText Kind = bStart ? LOCTEXT("KindStart", "Where the tree begins")
			: Node.Kind == ERPGUpgradeKind::Small ? LOCTEXT("KindSmall", "Small upgrade, {0}")
			: Node.Kind == ERPGUpgradeKind::Notable ? LOCTEXT("KindNotable", "Big upgrade, {0}")
			: LOCTEXT("KindKeystone", "Keystone, {0}");
		Write(Canvas, FText::Format(Kind, FText::FromString(BranchNames[Node.Branch])).ToString(), X, Y + 15, EText::Small, Dim);
		Y += 30;

		const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
		const URPGStatsComponent* Stats = Player ? URPGStatsComponent::Find(Player->GetPawn()) : nullptr;
		for (const TPair<ERPGStat, float>& Stat : Node.Stats)
		{
			const bool bPercent = RPGTreeArt::IsPercent(Stat.Key);
			const FLinearColor Tone = RPGPanelSkin::GetToneColor(Stat.Value > 0.f ? ETone::Good : ETone::Bad);
			OutIcons.Emplace(static_cast<int32>(Stat.Key), FIntPoint(X + 6, Y + 6));
			Write(Canvas, FString::Printf(TEXT("%s %s"), *RPGStatText::FormatValue(Stat.Value, bPercent, true),
				*RPGClasses::NameResource(RPGTreeArt::GetStatName(Stat.Key), Stats ? Stats->GetResource() : ERPGResource::Mana)), X + 18, Y + 2, EText::Body, Tone);
			if (Stats)
			{
				const float Now = Stats->GetStat(Stat.Key);
				const FString Before = FText::Format(LOCTEXT("Now", "now {0}"),
					FText::FromString(RPGStatText::FormatValue(Now, bPercent, false))).ToString();
				Write(Canvas, Before, X + 18, Y + 16, EText::Small, Dim);
				if (!bOwned)
				{
					const int32 Arrow = X + 18 + Measure(Before, EText::Small) + 4;
					RPGPanelSkin::Sign(Canvas, RPGPanelSkin::ESign::Becomes, static_cast<float>(Arrow), static_cast<float>(Y + 13), ETone::Dim);
					Write(Canvas, RPGStatText::FormatValue(Now + Stat.Value, bPercent, false), Arrow + 18, Y + 16, EText::Small, Tone);
				}
			}
			Y += 28;
		}

		if (bStart)
		{
			for (const FString& Line : RPGPanelSkin::Wrap(LOCTEXT("StartText", "Buy a node next to one you own. The tree makes you stronger, your weapons stay your skills.").ToString(),
				EText::Body, static_cast<float>(Panel.W - 24)))
			{
				Write(Canvas, Line, X, Y, EText::Body, RPGArtColor::Cream);
				Y += 13;
			}
		}
		else
		{
			const FText Status = bOwned ? LOCTEXT("Owned", "Yours.")
				: Reach.Cost[Chosen] > 1 ? FText::Format(LOCTEXT("Far", "{0} points to get here."), Reach.Cost[Chosen])
				: Reach.Points > 0 ? LOCTEXT("CanBuy", "Click or press Enter to buy.")
				: LOCTEXT("NoPoints", "No points left.");
			Write(Canvas, Status.ToString(), X, Y + 4, EText::Heading,
				bOwned ? RPGPanelSkin::GetToneColor(ETone::Good) : Reach.Cost[Chosen] == 1 && Reach.Points > 0 ? RPGArtColor::Gold : Dim);
		}
	}

	// The nearest big upgrades. A click shows one.
	const TArray<int32> Goals = GetGoals(Reach);
	if (Goals.Num() > 0)
	{
		Write(Canvas, LOCTEXT("Goals", "Next big upgrades").ToString(), X, GetGoalRow(Layout, 0).Y - 12, EText::Small, Dim);
	}
	for (int32 Index = 0; Index < Goals.Num(); ++Index)
	{
		const FRPGArtRect Row = GetGoalRow(Layout, Index);
		const FNode& Node = Nodes[Goals[Index]];
		if (Row.Contains(Mouse))
		{
			Canvas.Rect(Row.X, Row.Y, Row.W, Row.H, FLinearColor(FColor(30, 29, 41)));
		}
		DrawBadge(Canvas, X, Row.Y + 2, Index + 1);
		Write(Canvas, Node.Name, X + 15, Row.Y + 4, EText::Body, GetBranchColor(Node.Branch, ClassColor));
		Write(Canvas, FText::Format(LOCTEXT("Cost", "{0} {0}|plural(one=point,other=points)"), Reach.Cost[Goals[Index]]).ToString(),
			Panel.Right() - 12, Row.Y + 4, EText::Small, Dim, ERPGTextAlign::Right);
	}

	DrawButton(Canvas, GetResetButton(Layout), LOCTEXT("Reset", "Reset"), CanReset(Reach), Mouse);
	DrawButton(Canvas, GetCloseButton(Layout), LOCTEXT("Close", "Close"), true, Mouse);
}

int32 SRPGUpgradeScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGUpgradeScreenPrivate;
	FRPGPanelCanvas Canvas(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Screen = RPGTreeArt::GetCanvasSize(AllottedGeometry);
	LastScreen = Screen;
	const FLayout Layout = GetLayout(Screen);
	const float Appear = FMath::Clamp(GetAge() * 7.f, 0.f, 1.f);

	// One more than the screen, so that no edge shows where the size is not a whole number.
	Canvas.Rect(0, 0, Screen.X + 1, Screen.Y + 1, FLinearColor(FColor(12, 11, 18)).CopyWithNewOpacity(0.96f * Appear));
	if (Nodes.IsEmpty())
	{
		RPGPanelSkin::Window(Canvas, static_cast<float>(Layout.Panel.X), static_cast<float>(Layout.Panel.Y), static_cast<float>(Layout.Panel.W),
			static_cast<float>(Layout.Panel.H), LOCTEXT("NoClassTitle", "No class yet").ToString());
		Write(Canvas, LOCTEXT("NoClass", "Start a new game and choose your class.").ToString(), Layout.Panel.CenterX(), Layout.Panel.Y + 52,
			RPGPanelSkin::EText::Body, RPGArtColor::Cream, ERPGTextAlign::Center);
		DrawButton(Canvas, GetCloseButton(Layout), LOCTEXT("Close", "Close"), true, Mouse);
		return Canvas.GetLayer();
	}

	// Each picture of its own needs a layer of its own: links, nodes, names, frame and panel, panel icons.
	const FReach Reach = GetReach();
	DrawLinks(Canvas, Layout, Reach);

	Canvas.Raise();
	DrawNodes(OutDrawElements, AllottedGeometry, Canvas.GetLayer(), Layout, Reach);

	Canvas.Raise();
	DrawNames(Canvas, Layout, Reach);

	Canvas.Raise();
	TArray<TPair<int32, FIntPoint>> Icons;
	DrawHeader(Canvas, Screen.X);
	DrawPanel(Canvas, Layout, Reach, Icons);

	Canvas.Raise();
	for (const TPair<int32, FIntPoint>& Icon : Icons)
	{
		RPGTreeArt::DrawStatIcon(OutDrawElements, AllottedGeometry, Canvas.GetLayer(), GetPicture(0), Icon.Key, Icon.Value, 1, RPGArtColor::Cream);
	}
	return Canvas.GetLayer();
}

#undef LOCTEXT_NAMESPACE
