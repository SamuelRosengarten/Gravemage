#include "Forge/SRPGForgePanel.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGKeys.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGWandCraft.h"
#include "Forge/RPGForge.h"
#include "Forge/RPGForgeParts.h"
#include "Forge/RPGForgeScene.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "UI/Art/RPGItemArt.h"
#include "UI/Art/RPGLetters.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

namespace RPGForgePanelPrivate
{
	using namespace RPGForgeModel;
	using RPGAltar::EClaws;

	constexpr int32 Socket = 48;
	constexpr int32 ButtonHeight = 25;
	constexpr float DragDistance = 5.f;
	/** The ring of a blow when it begins. The carved one is RingOwn large and the goal is made for a quarter of this. */
	constexpr float LargestRing = 104.f;
	constexpr float RingOwn = 44.f;

	const FLinearColor Ember(FColor(255, 138, 52));
	/** Something burns under the parchment. */
	const FLinearColor EmberInk(FColor(190, 70, 8));
	const FLinearColor Night(FColor(4, 3, 8));

	const TCHAR* GetPlaceName(int32 Place)
	{
		static const TCHAR* const Names[PlaceCount] = { TEXT("Head"), TEXT("Grip"), TEXT("Heart"), TEXT("First blow"), TEXT("Second blow"), TEXT("Third blow") };
		return Names[FMath::Clamp(Place, 0, PlaceCount - 1)];
	}

	ERPGPartSlot GetSlot(int32 Place)
	{
		return Place == Grip ? ERPGPartSlot::Grip : Place == Heart ? ERPGPartSlot::Heart : ERPGPartSlot::Blow;
	}

	FName GetPart(const FRPGWandProps& Weapon, int32 Place)
	{
		return Place == Grip ? Weapon.Grip : Place == Heart ? Weapon.Heart : Weapon.GetPiece(Place - FirstBlow + 1);
	}

	void SetPart(FRPGWandProps& Weapon, int32 Place, FName Id)
	{
		if (Place == Grip)
		{
			Weapon.Grip = Id;
		}
		else if (Place == Heart)
		{
			Weapon.Heart = Id;
		}
		else if (Place >= FirstBlow)
		{
			Weapon.Pieces.SetNum(RPGForge::Blows);
			Weapon.Pieces[Place - FirstBlow] = Id;
		}
	}

	const FName& GetFinish(int32 Index)
	{
		static const FName Finishes[] = { RPGBond::Water, RPGBond::Blood, RPGBond::Oil };
		return Finishes[FMath::Clamp(Index, 0, 2)];
	}

	/** A point of the field as a share of the screen, as the camera of the smithy wants it. */
	FVector2f FieldToShare(const FVector2f& Point, const FIntPoint& Screen)
	{
		const float Fit = RPGAltar::GetFit(Screen);
		const FVector2f Whole(static_cast<float>(FMath::Max(1, Screen.X)), static_cast<float>(FMath::Max(1, Screen.Y)));
		return (Whole * 0.5f + (Point - FVector2f(RPGAltar::Width * 0.5f, RPGAltar::Height * 0.5f)) * Fit) / Whole;
	}

	/** Below the words about merging. */
	FRPGArtRect GetApartButton(const FRPGArtRect& Board) { return { Board.X + 24, Board.Bottom() - 48, Board.W - 48, ButtonHeight }; }

	FIntPoint ToPoint(const FVector2f& Point) { return FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y)); }

	/** The one window there is, for scripts. */
	TWeakPtr<SRPGForgePanel> Live;
	/** The book was asked for before the window was there. */
	bool bBookNext = false;
}

void RPGForgeParts::Paint(FRPGArtPainter& Painter, const FRPGTrophyRow& Part, float X, float Y, float Size, float Opacity)
{
	const FString Id = Part.Id.ToString();
	const FString Name = Part.Slot == ERPGPartSlot::Grip ? Id.Replace(TEXT("Grip"), TEXT("grip_")) : Part.Slot == ERPGPartSlot::Heart ? Id.Replace(TEXT("Heart"), TEXT("heart_")) : TEXT("piece_") + Id;
	const FLinearColor Tint(Opacity, Opacity, Opacity, FMath::Min(1.f, Opacity + 0.15f));
	const float Inset = RPGAltar::GetSlotInset(Size);
	const float Picture = Size - 2.f * Inset;
	const float Left = X + Inset;
	const float Top = Y + Inset;
	if (Painter.Painted(FName(*Name), Left, Top, Picture, Picture, Tint))
	{
		return;
	}
	if (Part.IsMixed())
	{
		// The two that it is made of, one over the other
		const float Half = Picture * 0.68f;
		const FName First(*Part.MadeOf[0].ToString().Replace(TEXT("Heart"), TEXT("heart_")));
		const FName Second(*Part.MadeOf[1].ToString().Replace(TEXT("Heart"), TEXT("heart_")));
		if (Painter.Painted(First, Left, Top, Half, Half, Tint) && Painter.Painted(Second, Left + Picture - Half, Top + Picture - Half, Half, Half, Tint))
		{
			return;
		}
	}
	// Until it is painted
	Painter.Rect(Left + Picture * 0.25f, Top + Picture * 0.25f, Picture * 0.5f, Picture * 0.5f, (Part.Color * 0.5f * Opacity).CopyWithNewOpacity(1.f));
	Painter.Text(Part.Name.Left(1), Left + Picture * 0.5f, Top + Picture * 0.5f - 4.f, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void RPGForgeParts::PaintWeapon(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, const FRPGSpellRow* Attack, float X, float Y, float Size, float Opacity)
{
	const float Inset = RPGAltar::GetSlotInset(Size) * 0.8f;
	RPGItemArt::DrawWand(Painter, RPGItemArt::GetWandLook(Data, Weapon, Attack), X + Inset, Y + Inset, Size - 2.f * Inset, FLinearColor(Opacity, Opacity, Opacity, FMath::Min(1.f, Opacity + 0.15f)));
}

ERPGRarity RPGForgeParts::GetRarity(const FRPGTrophyRow& Part)
{
	return Part.IsMixed() ? ERPGRarity::Epic : Part.bGreat ? ERPGRarity::Legendary : ERPGRarity::Uncommon;
}

void RPGForgeParts::Say(FRPGArtPainter& Painter, const FString& Words, float CenterX, float Y, ERPGPixelFont Font, const FLinearColor& Color)
{
	if (!Words.IsEmpty())
	{
		RPGAltar::Soot(Painter, CenterX, Font == ERPGPixelFont::Title ? Y + 4.f : Y, FRPGArtPainter::MeasureText(Words, Font) * 1.5f + 40.f, Color.A);
		Painter.Text(Words, CenterX, Y, Font, Color, ERPGTextAlign::Center);
	}
}

void SRPGForgePanel::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
	SetCanTick(true);
	RPGForgePanelPrivate::Live = StaticCastSharedRef<SRPGForgePanel>(AsShared());
}

// --- What there is ---------------------------------------------------------------------------------------------------

bool SRPGForgePanel::BuildModel(FModel& Out) const
{
	using namespace RPGForgePanelPrivate;
	const ARPGHUD* Hud = HudPtr.Get();
	Out.Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	Out.Data = URPGDataSubsystem::Get(Hud);
	Out.View = Hud ? URPGForgeViewComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (!Out.Inventory || !Out.Data || !Out.View)
	{
		return false;
	}
	const TArray<FName> Owned = Out.Inventory->GetWands();
	Out.Weapon = Out.Inventory->GetSwornWeapon();
	const ERPGWeaponFamily Family = RPGClasses::GetFamily(Out.Inventory->GetOwner());
	const auto IsOurs = [&Out, Family](FName Id)
	{
		const FRPGItemRow* Row = Out.Data->FindItem(Id);
		return Row && Row->Wand.Family == Family;
	};
	if (!Out.Weapon)
	{
		return true;
	}
	if (Page == EPage::Merge)
	{
		for (const FName& Id : Owned)
		{
			if (Id != Out.Weapon->Id && IsOurs(Id))
			{
				Out.Tray.Add(Id);
			}
		}
	}
	else if (Page == EPage::Parts && Chosen == Head)
	{
		for (const FName& Id : Owned)
		{
			if (IsOurs(Id))
			{
				Out.Tray.Add(Id);
			}
		}
	}
	else if (Page == EPage::Parts)
	{
		if (Chosen != Grip && !GetPart(Out.Weapon->Wand, Chosen).IsNone())
		{
			Out.Tray.Add(NAME_None);
		}
		// In the order of the files, so that everything keeps its place. What is there is the whole wall: missing parts are seen as shadows.
		for (const FName& Id : Out.Data->GetTrophyIds())
		{
			const FRPGTrophyRow* Part = Out.Data->FindTrophy(Id);
			// Two hearts in one are for weapons that were merged.
			if (Part && Part->Slot == GetSlot(Chosen) && Out.Inventory->GetPartRank(Id) > 0 && (!Part->IsMixed() || Out.Weapon->Wand.IsMerged()))
			{
				Out.Tray.Add(Id);
			}
		}
		for (const FName& Id : Out.Data->GetTrophyIds())
		{
			const FRPGTrophyRow* Part = Out.Data->FindTrophy(Id);
			if (Part && Part->Slot == GetSlot(Chosen) && Out.Inventory->GetPartRank(Id) == 0 && !Part->IsMixed())
			{
				Out.Tray.Add(Id);
			}
		}
	}
	return true;
}

FName SRPGForgePanel::GetTrayId(const FModel& Model, const FHit& Hit) const
{
	return Hit.Area == EArea::Cell && Model.Tray.IsValidIndex(Hit.Index) ? Model.Tray[Hit.Index] : FName();
}

FRPGItemRow SRPGForgePanel::GetPreview(const FModel& Model) const
{
	using namespace RPGForgePanelPrivate;
	FRPGItemRow Preview = *Model.Weapon;
	if (Page != EPage::Parts)
	{
		return Preview;
	}
	const bool bCell = Hovered.Area == EArea::Cell && Model.Tray.IsValidIndex(Hovered.Index);
	const FName Id = !Dragged.IsNone() ? Dragged : !ForcedHover.IsNone() ? ForcedHover : bCell ? Model.Tray[Hovered.Index] : FName();
	if (Id.IsNone() && !bCell)
	{
		return Preview;
	}
	if (Chosen == Head)
	{
		const FRPGItemRow* Weapon = Model.Data->FindItem(Id);
		return Weapon ? *Weapon : Preview;
	}
	// A dragged piece is tried where it is held.
	const int32 Place = !Dragged.IsNone() && Hovered.Area == EArea::Socket && GetSlot(Hovered.Index) == GetSlot(Chosen) && Hovered.Index != Head ? Hovered.Index : Chosen;
	if (Id.IsNone() || Model.Inventory->GetPartRank(Id) > 0)
	{
		SetPart(Preview.Wand, Place, Id);
		RPGBond::WorkOut(*Model.Data, Preview);
	}
	return Preview;
}

// --- Where it is -----------------------------------------------------------------------------------------------------

FVector2f SRPGForgePanel::GetMiddle() const
{
	return IsWorking() ? FVector2f(480.f, 236.f) : Page == EPage::Merge ? FVector2f(608.f, 204.f) : FVector2f(356.f, 226.f);
}

SRPGForgePanel::FLayout SRPGForgePanel::MakeLayout(const FModel& Model) const
{
	using namespace RPGForgePanelPrivate;
	FLayout Layout;
	const bool bMerge = Page == EPage::Merge;
	Layout.Words = { 704, 58, 228, 386 };
	Layout.Board = { 28, 56, 248, 454 };
	Layout.Compared = { 284, 276, 648, 156 };
	if (bMerge)
	{
		Layout.Tray = { 284, 436, 412, 74 };
		Layout.Cells = FIntPoint(Layout.Tray.X + 16, Layout.Tray.Y + 25);
		Layout.CellSize = 40;
		Layout.CellStep = 47;
		Layout.BeginButton = { 704, 438, 228, 30 };
		Layout.TryButton = { 704, 480, 111, ButtonHeight };
		Layout.MergeButton = { 821, 480, 111, ButtonHeight };
	}
	else
	{
		Layout.Tray = { 28, 408, 664, 102 };
		Layout.Cells = FIntPoint(Layout.Tray.X + 18, Layout.Tray.Y + 37);
		Layout.CellSize = Socket;
		Layout.CellStep = 56;
		Layout.TryButton = { 704, 451, 228, ButtonHeight };
		Layout.MergeButton = { 704, 482, 228, ButtonHeight };
	}
	Layout.Columns = FMath::Max(1, (Layout.Tray.Right() - 14 - Layout.Cells.X + Layout.CellStep - Layout.CellSize) / Layout.CellStep);
	// In the head of the tray, beside the words about the weapon under the mouse.
	Layout.RankButton = { Layout.Tray.Right() - 206, Layout.Tray.Y + 8, 190, 24 };
	for (int32 Index = 0; Index < 3; ++Index)
	{
		Layout.Finishes[Index] = { 396 + (Index - 1) * 190, 392, 168, 92 };
	}

	Layout.bPoints = true;
	for (int32 Place = 0; Place < PlaceCount; ++Place)
	{
		FVector2f Share;
		if (Model.View && Model.View->GetPlace(Place, Share))
		{
			Layout.Points[Place] = RPGAltar::ShareToField(Share, ScreenSize);
		}
		else
		{
			Layout.bPoints = false;
			Layout.Points[Place] = GetMiddle();
		}
	}
	// The blows above the weapon, in the order in which they fall, and what it is made of below. Each as near to its place as the others let it.
	const auto Spread = [&Layout](std::initializer_list<int32> Order, float Y)
	{
		constexpr float Step = Socket + 28.f;
		const float Right = Layout.Words.X - 16.f - Socket;
		float Least = 44.f;
		int32 Left = static_cast<int32>(Order.size());
		for (const int32 Place : Order)
		{
			--Left;
			const float X = FMath::Clamp(Layout.Points[Place].X - Socket * 0.5f, Least, Right - Left * Step);
			Layout.Sockets[Place] = FVector2f(FMath::RoundToFloat(X), FMath::RoundToFloat(Y));
			Least = X + Step;
		}
	};
	Spread({ FirstBlow, FirstBlow + 1, FirstBlow + 2 }, 79.f);
	Spread({ Grip, Heart, Head }, 337.f);
	return Layout;
}

SRPGForgePanel::FHit SRPGForgePanel::HitTest(const FModel& Model, const FLayout& Layout, const FVector2f& Point) const
{
	using namespace RPGForgePanelPrivate;
	const FIntPoint At = ToPoint(Point);
	if (Page == EPage::Book)
	{
		return {};
	}
	const FHit Picture = At.Y > RPGAltar::Top && At.Y < RPGAltar::Foot ? FHit{ EArea::Weapon, 0 } : FHit();
	if (Layout.MergeButton.Contains(At))
	{
		return { EArea::Merge, 0 };
	}
	if (Page == EPage::Merge && IsWorking())
	{
		// Nothing else can be touched while it is in the fire.
		for (int32 Index = 0; Index < 3 && Anvil.GetStep() == FRPGForgeAnvil::EStep::Quench; ++Index)
		{
			if (Layout.Finishes[Index].Contains(At))
			{
				return { EArea::Finish, Index };
			}
		}
		return Picture;
	}
	if (Layout.TryButton.Contains(At))
	{
		return { EArea::Try, 0 };
	}
	if (Page == EPage::Merge && Board.IsOpen())
	{
		if (Layout.Board.Contains(At))
		{
			return { EArea::Board, 0 };
		}
		if (Layout.BeginButton.Contains(At))
		{
			return { EArea::Begin, 0 };
		}
		if (Layout.Compared.Contains(At))
		{
			return {};
		}
	}
	if (Page == EPage::Merge && !Board.IsOpen())
	{
		if (Model.Weapon && Model.Weapon->Wand.IsMerged() && GetApartButton(Layout.Board).Contains(At))
		{
			return { EArea::Apart, 0 };
		}
		if (Layout.Board.Contains(At))
		{
			return {};
		}
	}
	if (Page == EPage::Parts && Chosen == Head && Layout.RankButton.Contains(At))
	{
		return { EArea::Rank, 0 };
	}
	if (Page == EPage::Parts)
	{
		for (int32 Place = 0; Place < PlaceCount; ++Place)
		{
			const FRPGArtRect Area = { static_cast<int32>(Layout.Sockets[Place].X) - 5, static_cast<int32>(Layout.Sockets[Place].Y) - (Place >= FirstBlow ? 19 : 5), Socket + 10, Socket + 24 };
			if (Area.Contains(At))
			{
				return { EArea::Socket, Place };
			}
		}
		if (Layout.Words.Contains(At))
		{
			return {};
		}
	}
	if (Layout.Tray.Contains(At))
	{
		const FIntPoint In = At - Layout.Cells;
		const int32 Column = In.X / Layout.CellStep;
		const bool bInCell = In.X >= 0 && In.X % Layout.CellStep < Layout.CellSize && Column < Layout.Columns && In.Y >= 0 && In.Y < Layout.CellSize;
		const int32 Index = Column + Scroll;
		return bInCell && Model.Tray.IsValidIndex(Index) ? FHit{ EArea::Cell, Index } : FHit();
	}
	return Picture;
}

void SRPGForgePanel::Track(const FGeometry& Geometry, const FPointerEvent& Event)
{
	Mouse = RPGAltar::ToField(Geometry, FVector2f(Event.GetScreenSpacePosition()));
	ScreenSize = FRPGArtPainter::GetArtSize(Geometry);
}

// --- What happens ----------------------------------------------------------------------------------------------------

void SRPGForgePanel::OpenPage(EPage Wanted)
{
	Page = Wanted;
	Scroll = 0;
	Board.Close();
	Anvil.Stop();
	bHeating = false;
	MeltAsked = NAME_None;
	Hovered = FHit();
}

void SRPGForgePanel::Press(const FModel& Model, int32 Socket, FName Id)
{
	using namespace RPGForgePanelPrivate;
	if (!Model.Weapon || Socket <= Head || GetPart(Model.Weapon->Wand, Socket) == Id || (!Id.IsNone() && Model.Inventory->GetPartRank(Id) == 0))
	{
		return;
	}
	if (Model.Inventory->SetPart(Model.Weapon->Id, GetSlot(Socket), Socket - FirstBlow + 1, Id))
	{
		Chosen = Socket;
		if (ARPGForgeScene* Scene = Model.View->GetScene())
		{
			Scene->Strike(Socket, false);
		}
		URPGEventSubsystem::PlayCue(Model.Inventory, Id.IsNone() ? TEXT("WandApart") : TEXT("ForgeQuench"));
	}
}

void SRPGForgePanel::ClickCell(const FModel& Model, FName Id)
{
	using namespace RPGForgePanelPrivate;
	if (Page == EPage::Merge)
	{
		MeltAsked = NAME_None;
		if (Board.GetSecond() == Id || Id.IsNone())
		{
			Board.Close();
		}
		else
		{
			Board.Open(*Model.Data, *Model.Inventory, Model.Weapon->Id, Id);
		}
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("SlotSet"));
	}
	else if (Chosen == Head)
	{
		if (Model.Weapon && Model.Weapon->Id != Id && Model.Inventory->PlaceOnBelt(Id, 0))
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ItemPlace"));
		}
	}
	else
	{
		Press(Model, Chosen, Id);
	}
}

void SRPGForgePanel::StrikeMerge(const FModel& Model)
{
	using namespace RPGForgePanelPrivate;
	const int32 Blow = Anvil.GetBlow();
	if (!Anvil.Hit())
	{
		return;
	}
	if (ARPGForgeScene* Scene = Model.View->GetScene())
	{
		Scene->Strike(FirstBlow + Blow, Anvil.GetLastScore() > 0.85f);
	}
	static const TCHAR* const Cues[] = { TEXT("ForgeStrikeOne"), TEXT("ForgeStrikeTwo"), TEXT("ForgeStrikeThree") };
	static const TCHAR* const PerfectCues[] = { TEXT("ForgeStrikeOnePerfect"), TEXT("ForgeStrikeTwoPerfect"), TEXT("ForgeStrikeThreePerfect") };
	const int32 Heard = FMath::Clamp(Blow, 0, 2);
	const float Score = Anvil.GetLastScore();
	URPGEventSubsystem::PlayCue(Model.Inventory, Score > 0.85f ? PerfectCues[Heard] : Score < 0.35f ? TEXT("ForgeMiss") : Cues[Heard]);
}

void SRPGForgePanel::QuenchMerge(const FModel& Model, FName Finish)
{
	if (!Board.IsGood() || Anvil.GetStep() != FRPGForgeAnvil::EStep::Quench)
	{
		return;
	}
	RPGMerge::FPlan Plan = Board.GetPlan();
	Plan.Finish = Finish;
	Plan.Skill = Anvil.GetSkill();
	if (ARPGForgeScene* Scene = Model.View->GetScene())
	{
		Scene->SetHeat(0.f);
		Scene->Strike(INDEX_NONE, true);
	}
	URPGEventSubsystem::PlayCue(Model.Inventory, FName(*(TEXT("ForgeQuench_") + Finish.ToString())));
	const bool bCursed = !Board.GetResult().Weapon.Wand.Curse.IsNone();
	const FName Result = Model.Inventory->MergeWands(Model.Weapon->Id, Board.GetSecond(), &Plan);
	if (!Result.IsNone())
	{
		Model.Inventory->PlaceOnBelt(Result, 0);
		URPGEventSubsystem::PlayCue(Model.Inventory, bCursed ? TEXT("ForgeCurse") : TEXT("HeirForged"));
	}
	OpenPage(EPage::Parts);
	Chosen = RPGForgeModel::Head;
}

void SRPGForgePanel::RaiseRank(const FModel& Model)
{
	if (Model.Inventory->RaiseRank(Model.Weapon->Id))
	{
		if (ARPGForgeScene* Scene = Model.View->GetScene())
		{
			Scene->Strike(INDEX_NONE, true);
		}
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ForgeRank"));
	}
}

void SRPGForgePanel::Melt(const FModel& Model, FName Id)
{
	const FRPGItemRow* Row = Id.IsNone() || Id == Model.Weapon->Id ? nullptr : Model.Data->FindItem(Id);
	if (!Row)
	{
		return;
	}
	if (MeltAsked != Id)
	{
		MeltAsked = Id;
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click"));
		return;
	}
	MeltAsked = NAME_None;
	Board.Close();
	if (Model.Inventory->MeltWand(Id))
	{
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("WandApart"));
	}
}

void SRPGForgePanel::TakeApart(const FModel& Model)
{
	if (Model.Weapon && Model.Weapon->Wand.IsMerged())
	{
		const TArray<FName> Parents = Model.Weapon->Wand.Parents;
		if (Model.Inventory->TakeApart(Model.Weapon->Id))
		{
			Model.Inventory->PlaceOnBelt(Parents[0], 0);
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("WandApart"));
			OpenPage(EPage::Parts);
		}
	}
}

void SRPGForgePanel::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SLeafWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	using namespace RPGForgePanelPrivate;
	// It does not tick while it is closed. Counted in frames: a picture that stands still for a second is no reason to lose the work.
	if (GFrameCounter > LastFrame + 2)
	{
		OpenPage(bBookNext ? EPage::Book : EPage::Parts);
		bBookNext = false;
		Middle = GetMiddle();
		Dragged = NAME_None;
		PressedOn = FHit();
		bTurning = false;
	}
	LastPaint = InCurrentTime;
	LastFrame = GFrameCounter;

	FModel Model;
	if (!BuildModel(Model) || !Model.Weapon)
	{
		return;
	}
	ScreenSize = FRPGArtPainter::GetArtSize(AllottedGeometry);
	// Each page has room for it in another place.
	Middle += (GetMiddle() - Middle) * FMath::Min(1.f, InDeltaTime * 9.f);
	Model.View->SetMiddle(FieldToShare(Middle, ScreenSize));
	ARPGForgeScene* Scene = Model.View->GetScene();
	if (!Scene)
	{
		return;
	}
	if (Board.IsOpen() && !Board.IsStillTrue(*Model.Inventory, Model.Weapon->Id))
	{
		Board.Close();
		Anvil.Stop();
	}
	Anvil.Tick(InDeltaTime, bHeating);
	const FHit Now = HitTest(Model, MakeLayout(Model), Mouse);
	if (!(Now == Hovered))
	{
		Hovered = Now;
		if (Now.Area == EArea::Cell || Now.Area == EArea::Socket)
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Hover"));
		}
	}
	if (Page == EPage::Merge && Board.IsOpen() && !IsWorking() && Board.IsGood())
	{
		// What it is going to be
		Scene->Show(Board.GetResult().Weapon, nullptr);
	}
	else
	{
		Scene->Show(GetPreview(Model), Page == EPage::Merge && Board.IsOpen() ? Model.Data->FindItem(Board.GetSecond()) : nullptr);
	}
	Scene->SetHeat(IsWorking() ? Anvil.GetHeat() : 0.f);
	Scene->SetHot(Page != EPage::Parts ? INDEX_NONE : Hovered.Area == EArea::Socket ? Hovered.Index : Chosen);
}

FReply SRPGForgePanel::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGForgePanelPrivate;
	Track(MyGeometry, MouseEvent);
	FModel Model;
	if (!BuildModel(Model) || !Model.Weapon)
	{
		return FReply::Handled();
	}
	const FHit Hit = HitTest(Model, MakeLayout(Model), Mouse);
	if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		if (Hit.Area == EArea::Socket && Hit.Index >= Heart)
		{
			Press(Model, Hit.Index, NAME_None);
		}
		else if (Hit.Area == EArea::Cell && (Page == EPage::Merge || Chosen == Head))
		{
			Melt(Model, GetTrayId(Model, Hit));
		}
		return FReply::Handled();
	}
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	if (const TOptional<ERPGWing> Wing = RPGAltar::FindGable(Mouse); Wing.IsSet())
	{
		URPGShellComponent::Turn(HudPtr.Get(), Wing.GetValue());
		return FReply::Handled();
	}
	PressedOn = Hit;
	PressedAt = Mouse;
	bTurning = Hit.Area == EArea::Weapon && !IsWorking();
	bHeating = Hit.Area == EArea::Weapon && Anvil.GetStep() == FRPGForgeAnvil::EStep::Heat;
	if (Hit.Area == EArea::Weapon && Anvil.GetStep() == FRPGForgeAnvil::EStep::Strike)
	{
		StrikeMerge(Model);
	}
	return FReply::Handled().CaptureMouse(AsShared());
}

FReply SRPGForgePanel::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGForgePanelPrivate;
	const FVector2f Before = Mouse;
	Track(MyGeometry, MouseEvent);
	FModel Model;
	if (!BuildModel(Model) || !Model.Weapon)
	{
		return FReply::Handled();
	}
	if (bTurning)
	{
		if (ARPGForgeScene* Scene = Model.View->GetScene())
		{
			const FVector2f Moved = Mouse - Before;
			Scene->Turn(FVector2f(-Moved.X * 0.3f, Moved.Y * 0.9f));
		}
	}
	else if (Page == EPage::Parts && Chosen != Head && PressedOn.Area == EArea::Cell && Dragged.IsNone() && (Mouse - PressedAt).Size() > DragDistance)
	{
		const FName Id = GetTrayId(Model, PressedOn);
		if (!Id.IsNone() && Model.Inventory->GetPartRank(Id) > 0)
		{
			Dragged = Id;
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ItemPlace"));
		}
	}
	return FReply::Handled();
}

FReply SRPGForgePanel::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGForgePanelPrivate;
	Track(MyGeometry, MouseEvent);
	FModel Model;
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || !BuildModel(Model) || !Model.Weapon)
	{
		return FReply::Handled().ReleaseMouseCapture();
	}
	const FLayout Layout = MakeLayout(Model);
	const FHit Hit = HitTest(Model, Layout, Mouse);
	if (bHeating)
	{
		// Out of the coals
		bHeating = false;
		if (Anvil.TakeOut())
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("MergeCharge"));
		}
	}
	const FName Held = Dragged;
	const FHit From = PressedOn;
	Dragged = NAME_None;
	PressedOn = FHit();
	bTurning = false;
	if (!Held.IsNone())
	{
		if (Hit.Area == EArea::Socket && Hit.Index != Head && GetSlot(Hit.Index) == GetSlot(Chosen))
		{
			Press(Model, Hit.Index, Held);
		}
		else if (Hit.Area == EArea::Weapon)
		{
			// Onto the weapon itself: it goes where it was meant to go.
			Press(Model, Chosen, Held);
		}
		return FReply::Handled().ReleaseMouseCapture();
	}
	if (Hit == From)
	{
		switch (Hit.Area)
		{
		case EArea::Socket:
			Chosen = Hit.Index;
			Scroll = 0;
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click"));
			break;
		case EArea::Cell: ClickCell(Model, GetTrayId(Model, Hit)); break;
		case EArea::Try: Model.View->TryIt(); break;
		case EArea::Merge: OpenPage(Page == EPage::Merge ? EPage::Parts : EPage::Merge); URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click")); break;
		case EArea::Apart: TakeApart(Model); break;
		case EArea::Rank: RaiseRank(Model); break;
		case EArea::Board:
			if (Board.Click(*Model.Data, *Model.Inventory, Layout.Board, ToPoint(Mouse)))
			{
				URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click"));
			}
			break;
		case EArea::Begin:
			if (Board.IsGood() && Model.Inventory->CanChangeWands(true))
			{
				Anvil.Begin();
				URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ForgeHeat"));
			}
			break;
		case EArea::Finish: QuenchMerge(Model, GetFinish(Hit.Index)); break;
		default: break;
		}
	}
	return FReply::Handled().ReleaseMouseCapture();
}

FReply SRPGForgePanel::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	Track(MyGeometry, MouseEvent);
	FModel Model;
	if (BuildModel(Model))
	{
		const int32 Most = FMath::Max(0, Model.Tray.Num() - MakeLayout(Model).Columns);
		Scroll = FMath::Clamp(Scroll - FMath::RoundToInt32(MouseEvent.GetWheelDelta()), 0, Most);
	}
	return FReply::Handled();
}

void SRPGForgePanel::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	Mouse = FVector2f(-1000.f, -1000.f);
}

void SRPGForgePanel::ShowBook(bool bBook)
{
	using namespace RPGForgePanelPrivate;
	const TSharedPtr<SRPGForgePanel> Panel = Live.Pin();
	if (Panel.IsValid() && GFrameCounter <= Panel->LastFrame + 2)
	{
		bBookNext = false;
		if ((Panel->Page == EPage::Book) != bBook)
		{
			Panel->OpenPage(bBook ? EPage::Book : EPage::Parts);
		}
		return;
	}
	bBookNext = bBook;
}

bool SRPGForgePanel::IsBookShown()
{
	using namespace RPGForgePanelPrivate;
	const TSharedPtr<SRPGForgePanel> Panel = Live.Pin();
	return Panel.IsValid() && GFrameCounter <= Panel->LastFrame + 2 ? Panel->Page == EPage::Book : bBookNext;
}

void SRPGForgePanel::Script(const TArray<FString>& Words)
{
	using namespace RPGForgePanelPrivate;
	const TSharedPtr<SRPGForgePanel> Panel = Live.Pin();
	FModel Model;
	if (!Panel.IsValid() || Words.IsEmpty() || !Panel->BuildModel(Model) || !Model.Weapon)
	{
		return;
	}
	const FName Id(Words.Num() > 1 ? *Words[1] : TEXT("None"));
	const int32 Number = Words.Num() > 1 ? FCString::Atoi(*Words[1]) : 0;
	if (Words[0] == TEXT("socket"))
	{
		Panel->OpenPage(EPage::Parts);
		Panel->Chosen = FMath::Clamp(Number, 0, PlaceCount - 1);
	}
	else if (Words[0] == TEXT("hover"))
	{
		Panel->ForcedHover = Id;
	}
	else if (Words[0] == TEXT("press"))
	{
		Panel->ForcedHover = NAME_None;
		Panel->Press(Model, Panel->Chosen, Id);
	}
	else if (Words[0] == TEXT("merge"))
	{
		Panel->OpenPage(EPage::Merge);
	}
	else if (Words[0] == TEXT("pick") && Model.Tray.IsValidIndex(Number))
	{
		Panel->ClickCell(Model, Model.Tray[Number]);
	}
	else if (Words[0] == TEXT("heat") || Words[0] == TEXT("strike"))
	{
		if (!Panel->IsWorking() && Panel->Board.IsGood() && Panel->Board.IsOpen())
		{
			Panel->Anvil.Begin();
		}
		if (Words[0] == TEXT("heat"))
		{
			// Seconds in the coals, and it stays there for a picture. The first blow takes it out.
			for (float Left = Words.Num() > 1 ? FCString::Atof(*Words[1]) : 1.9f; Left > 0.f; Left -= 0.05f)
			{
				Panel->Anvil.Tick(0.05f, true);
			}
			return;
		}
		if (Panel->Anvil.GetStep() == FRPGForgeAnvil::EStep::Heat)
		{
			Panel->Anvil.TakeOutWell();
		}
		const int32 Blow = Panel->Anvil.GetBlow();
		Panel->Anvil.HitWell();
		if (ARPGForgeScene* Scene = Model.View->GetScene(); Scene && Panel->IsWorking())
		{
			Scene->Strike(FirstBlow + FMath::Clamp(Blow, 0, 2), true);
		}
		if (Panel->Anvil.GetStep() == FRPGForgeAnvil::EStep::Quench && !(Words.Num() > 1 && Words[1] == TEXT("hold")))
		{
			Panel->QuenchMerge(Model, RPGBond::Water);
		}
	}
	else if (Words[0] == TEXT("quench"))
	{
		Panel->QuenchMerge(Model, Id);
	}
	else if (Words[0] == TEXT("rank"))
	{
		Panel->RaiseRank(Model);
	}
	else if (Words[0] == TEXT("melt") && Model.Tray.IsValidIndex(Number))
	{
		Panel->MeltAsked = Model.Tray[Number];
		Panel->Melt(Model, Model.Tray[Number]);
	}
	else if (Words[0] == TEXT("apart"))
	{
		Panel->TakeApart(Model);
	}
	else if (Words[0] == TEXT("book"))
	{
		Panel->OpenPage(EPage::Book);
	}
	else if (Words[0] == TEXT("try"))
	{
		Model.View->TryIt();
	}
	else
	{
		Panel->Board.Script(*Model.Data, *Model.Inventory, Words);
	}
}

// --- What it looks like ----------------------------------------------------------------------------------------------

ERPGButtonState SRPGForgePanel::GetState(EArea Area, bool bEnabled) const
{
	return !bEnabled ? ERPGButtonState::Disabled : Hovered.Area != Area ? ERPGButtonState::Normal : PressedOn.Area == Area ? ERPGButtonState::Pressed : ERPGButtonState::Hover;
}

TArray<RPGAltar::FHint> SRPGForgePanel::GetHints() const
{
	using namespace RPGForgePanelPrivate;
	const FString Close = RPGKeys::GetCapLabel(ERPGAction::Anvil);
	if (Page == EPage::Book)
	{
		return { RPGAltar::FHint{ Close, TEXT("Close") } };
	}
	if (IsWorking())
	{
		const TCHAR* const What = Anvil.GetStep() == FRPGForgeAnvil::EStep::Heat ? TEXT("Hold") : Anvil.GetStep() == FRPGForgeAnvil::EStep::Strike ? TEXT("Strike") : TEXT("Choose");
		return { { TEXT("LMB"), What }, { Close, TEXT("Close") } };
	}
	if (Page == EPage::Merge || Chosen == Head)
	{
		return { { TEXT("LMB"), TEXT("Choose, or turn the weapon") }, { TEXT("RMB"), TEXT("Melt") }, { Close, TEXT("Close") } };
	}
	return { { TEXT("LMB"), TEXT("Press it in, or turn the weapon") }, { TEXT("RMB"), TEXT("Take it out") }, { Close, TEXT("Close") } };
}

void SRPGForgePanel::PaintWeapon(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float X, float Y, float Size, float Opacity) const
{
	RPGForgeParts::PaintWeapon(Painter, Data, Weapon, Data.FindSpell(Weapon.Wand.SpellId), X, Y, Size, Opacity);
}

void SRPGForgePanel::PaintSocket(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview, int32 Socket) const
{
	using namespace RPGForgePanelPrivate;
	constexpr float Side = RPGForgePanelPrivate::Socket;
	const FVector2f Corner = Layout.Sockets[Socket];
	const bool bHovered = Hovered.Area == EArea::Socket && Hovered.Index == Socket;
	const bool bChosen = Chosen == Socket;
	const bool bBlow = Socket >= FirstBlow;
	if (!Dragged.IsNone() && Socket != Head && GetSlot(Socket) == GetSlot(Chosen))
	{
		// Here it may be dropped.
		Painter.Light(Corner.X + Side * 0.5f, Corner.Y + Side * 0.5f, Side, RPGArtColor::Gold, 0.45f);
	}
	const EClaws Hand = bChosen ? EClaws::Chosen : bHovered ? EClaws::Hover : EClaws::None;
	if (Socket == Head)
	{
		RPGAltar::Slot(Painter, Corner.X, Corner.Y, Side, Preview.Rarity, Hand);
		PaintWeapon(Painter, *Model.Data, Preview, Corner.X, Corner.Y, Side);
	}
	else
	{
		const FRPGTrophyRow* Part = Model.Data->FindTrophy(GetPart(Preview.Wand, Socket));
		RPGAltar::Slot(Painter, Corner.X, Corner.Y, Side, Part ? TOptional<ERPGRarity>(RPGForgeParts::GetRarity(*Part)) : TOptional<ERPGRarity>(), Hand);
		if (Part)
		{
			RPGForgeParts::Paint(Painter, *Part, Corner.X, Corner.Y, Side);
		}
		else
		{
			Painter.CarvedCentered(TEXT("plus"), Corner.X + Side * 0.5f, Corner.Y + Side * 0.5f, 1.f, RPGArtColor::Muted);
		}
	}
	RPGForgeParts::Say(Painter, GetPlaceName(Socket), Corner.X + Side * 0.5f, bBlow ? Corner.Y - 17.f : Corner.Y + Side + 6.f, ERPGPixelFont::Text,
		bChosen ? RPGArtColor::Gold : RPGArtColor::Cream);
}

void SRPGForgePanel::PaintTray(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	const FRPGArtRect& Tray = Layout.Tray;
	RPGAltar::Page(Painter, Tray.X, Tray.Y, Tray.W, Tray.H);
	const float X = static_cast<float>(Layout.Cells.X);
	const float Y = static_cast<float>(Layout.Cells.Y);
	const bool bRank = Page == EPage::Parts && Chosen == Head;
	const int32 Most = FMath::Max(0, Model.Tray.Num() - Layout.Columns);
	const int32 First = FMath::Clamp(Scroll, 0, Most);

	// One line above the cells: what the mouse is on, or what can be done.
	float End = bRank ? Layout.RankButton.X - 12.f : Tray.Right() - 16.f;
	const float TextY = Tray.Y + (Page == EPage::Merge ? 10.f : 15.f);
	if (Most > 0)
	{
		const FString Count = FString::Printf(TEXT("%d of %d"), FMath::Min(First + Layout.Columns, Model.Tray.Num()), Model.Tray.Num());
		Painter.Text(Count, End, TextY + 0.5f, ERPGPixelFont::Small, RPGArtColor::Muted, ERPGTextAlign::Right);
		End -= FRPGArtPainter::MeasureText(Count, ERPGPixelFont::Small) + 12.f;
	}
	/** A name, and behind it what there is room for. */
	const auto Tell = [&](const FString& Name, const FLinearColor& Color, const FString& Words, const FLinearColor& WordColor)
	{
		Painter.Text(Name, X, TextY - 1.5f, ERPGPixelFont::Name, Color);
		const float Left = X + FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Name) + 10.f;
		const bool bWhole = FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Text) <= End - Left;
		if (bWhole || FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Small) <= End - Left)
		{
			Painter.Text(Words, Left, bWhole ? TextY : TextY + 0.5f, bWhole ? ERPGPixelFont::Text : ERPGPixelFont::Small, WordColor);
		}
	};
	const FName Id = !Dragged.IsNone() ? Dragged : !ForcedHover.IsNone() ? ForcedHover : GetTrayId(Model, Hovered);
	const FRPGTrophyRow* Part = Id.IsNone() ? nullptr : Model.Data->FindTrophy(Id);
	const FRPGItemRow* Weapon = Id.IsNone() || Part ? nullptr : Model.Data->FindItem(Id);
	if (Part && Model.Inventory->GetPartRank(Id) > 0)
	{
		const int32 Rank = Model.Inventory->GetPartRank(Id);
		Tell(Rank > 1 ? FString::Printf(TEXT("%s %s"), *Part->Name, *RPGWandCraft::ToRoman(Rank)) : Part->Name, RPGArtColor::Gold, Part->Text, RPGArtColor::Cream);
	}
	else if (Part)
	{
		Painter.Text(FString::Printf(TEXT("Not found yet. Taken from %s."), *Part->From), X, TextY, ERPGPixelFont::Text, RPGArtColor::Muted);
	}
	else if (Weapon)
	{
		if (Weapon->Id != Model.Weapon->Id)
		{
			const FString Melts = FString::Printf(TEXT("Melts into %d marrow"), RPGBond::GetMeltWorth(*Model.Data, *Weapon));
			Painter.Text(Melts, End, TextY + 0.5f, ERPGPixelFont::Small, RPGArtColor::Muted, ERPGTextAlign::Right);
			End -= FRPGArtPainter::MeasureText(Melts, ERPGPixelFont::Small) + 12.f;
		}
		const FRPGSpellRow* Attack = Model.Data->FindSpell(Weapon->Wand.SpellId);
		Tell(FString::Printf(TEXT("%s %s"), *Weapon->DisplayName, *RPGWandCraft::ToRoman(Weapon->Wand.Rank)), RPGArtColor::Rarity(Weapon->Rarity), Attack ? Attack->DisplayName : FString(), RPGArtColor::Muted);
	}
	else if (Hovered.Area == EArea::Cell)
	{
		Painter.Text(TEXT("Take it out"), X, TextY - 1.5f, ERPGPixelFont::Name, RPGArtColor::Cream);
	}
	else
	{
		const TCHAR* const Hint = Page == EPage::Merge ? TEXT("Which one goes into it?") : Chosen == Head ? TEXT("Another weapon on the anvil?")
			: Chosen == Grip ? TEXT("How it lies in the hand") : Chosen == Heart ? TEXT("What burns in it") : TEXT("What lives in this blow");
		Painter.Text(Hint, X, TextY, ERPGPixelFont::Text, RPGArtColor::Muted);
	}

	if (Model.Tray.IsEmpty())
	{
		Painter.Text(TEXT("You have no second one."), X, Y + Layout.CellSize * 0.5f - 4.f, ERPGPixelFont::Text, RPGArtColor::Disabled);
	}
	const float Side = static_cast<float>(Layout.CellSize);
	for (int32 Column = 0; Column < Layout.Columns; ++Column)
	{
		const int32 Index = First + Column;
		if (!Model.Tray.IsValidIndex(Index))
		{
			break;
		}
		const float CellX = X + Column * Layout.CellStep;
		const FName Cell = Model.Tray[Index];
		const bool bHovered = (Hovered.Area == EArea::Cell && Hovered.Index == Index) || (!ForcedHover.IsNone() && ForcedHover == Cell);
		const EClaws Hand = bHovered ? EClaws::Hover : EClaws::None;
		const FRPGTrophyRow* Piece = Model.Data->FindTrophy(Cell);
		const FRPGItemRow* Row = Piece || Cell.IsNone() ? nullptr : Model.Data->FindItem(Cell);
		if (Piece)
		{
			const int32 Rank = Model.Inventory->GetPartRank(Cell);
			const bool bIn = GetPart(Model.Weapon->Wand, Chosen) == Cell;
			RPGAltar::Slot(Painter, CellX, Y, Side, Rank > 0 ? TOptional<ERPGRarity>(RPGForgeParts::GetRarity(*Piece)) : TOptional<ERPGRarity>(), bIn ? EClaws::Chosen : Hand);
			RPGForgeParts::Paint(Painter, *Piece, CellX, Y, Side, Rank == 0 ? 0.16f : Dragged == Cell ? 0.3f : 1.f);
			if (Rank > 1)
			{
				Painter.Text(RPGWandCraft::ToRoman(Rank), CellX + Side - 7.f, Y + Side - 15.f, ERPGPixelFont::Bold, RPGArtColor::Gold, ERPGTextAlign::Right);
			}
		}
		else if (Row)
		{
			const bool bIn = Page == EPage::Merge ? Board.GetSecond() == Cell : Model.Weapon->Id == Cell;
			RPGAltar::Slot(Painter, CellX, Y, Side, Row->Rarity, bIn ? EClaws::Chosen : Hand);
			PaintWeapon(Painter, *Model.Data, *Row, CellX, Y, Side);
		}
		else
		{
			RPGAltar::Slot(Painter, CellX, Y, Side, TOptional<ERPGRarity>(), Hand);
			const FLinearColor& Color = bHovered ? RPGArtColor::Cream : RPGArtColor::Muted;
			Painter.Line(FVector2f(CellX + Side * 0.34f, Y + Side * 0.34f), FVector2f(CellX + Side * 0.66f, Y + Side * 0.66f), Color, 1.5f);
			Painter.Line(FVector2f(CellX + Side * 0.66f, Y + Side * 0.34f), FVector2f(CellX + Side * 0.34f, Y + Side * 0.66f), Color, 1.5f);
		}
	}
	if (bRank)
	{
		const int32 Next = Model.Weapon->Wand.Rank + 1;
		const int32 Price = RPGBond::GetRankPrice(Next);
		const bool bSealed = Next > Model.Inventory->GetHighestRank();
		RPGAltar::Button(Painter, Layout.RankButton, Price <= 0 ? FString(TEXT("As good as it gets")) : bSealed ? FString::Printf(TEXT("Rank %s: break a seal"), *RPGWandCraft::ToRoman(Next))
			: FString::Printf(TEXT("Rank %s: %d marrow"), *RPGWandCraft::ToRoman(Next), Price), GetState(EArea::Rank, Price > 0 && !bSealed && Price <= Model.Inventory->GetMarrow()));
	}
}

void SRPGForgePanel::PaintQuestion(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	const FRPGItemRow* Weapon = MeltAsked.IsNone() || GetTrayId(Model, Hovered) != MeltAsked ? nullptr : Model.Data->FindItem(MeltAsked);
	if (!Weapon)
	{
		return;
	}
	const FString Words = FString::Printf(TEXT("Melt the %s for %d marrow? It is gone for good. Right click again."), *Weapon->DisplayName, RPGBond::GetMeltWorth(*Model.Data, *Weapon));
	const float Width = FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Text) + 32.f;
	const float Left = FMath::Clamp(Mouse.X - Width * 0.5f, RPGAltar::Side + 8.f, RPGAltar::Width - RPGAltar::Side - 8.f - Width);
	const float Top = Layout.Tray.Y - 30.f;
	RPGAltar::Card(Painter, Left, Top, Width, 32.f);
	Painter.Text(Words, Left + 16.f, Top + 12.f, ERPGPixelFont::Text, RPGArtColor::Red);
}

void SRPGForgePanel::PaintWords(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview) const
{
	using namespace RPGForgePanelPrivate;
	const FRPGArtRect& Slip = Layout.Words;
	RPGAltar::Slip(Painter, Slip.X, Slip.Y, Slip.W, Slip.H);
	const float X = Slip.X + 20.f;
	const int32 Width = Slip.W - 40;
	const float Middle_ = static_cast<float>(Slip.CenterX());
	float Y = Painter.InkParagraph(Preview.DisplayName, Middle_, Slip.Y + 16.f, Width, ERPGPixelFont::Name, RPGInk::Rarity(Preview.Rarity), ERPGTextAlign::Center);
	if (const FRPGSpellRow* Attack = Model.Data->FindSpell(Preview.Wand.SpellId))
	{
		Painter.Ink(Attack->DisplayName.Left(40), Middle_, Y, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);
	}
	Y += 17.f;
	const int32 Strain = RPGBond::GetStrain(*Model.Data, Preview.Wand);
	const int32 Bears = RPGBond::GetBearing(Preview.Wand.Rank);
	Painter.Ink(FString::Printf(TEXT("Rank %s of %s"), *RPGWandCraft::ToRoman(Preview.Wand.Rank), *RPGWandCraft::ToRoman(Model.Inventory->GetHighestRank())), X, Y, ERPGPixelFont::Small, RPGInk::Pale);
	Painter.Ink(FString::Printf(TEXT("Strain %d of %d"), Strain, Bears), X + Width, Y, ERPGPixelFont::Small, Strain > Bears ? RPGInk::Bad : RPGInk::Pale, ERPGTextAlign::Right);
	Y += 12.f;
	if (const FRPGCurseRow* Curse = RPGBond::FindCurse(Preview.Wand.Curse))
	{
		Y = Painter.InkParagraph(Preview.Wand.CurseDepth > 1 ? Curse->DeepText : Curse->Text, X, Y, Width, ERPGPixelFont::Small, RPGInk::Bad);
	}
	RPGAltar::Divide(Painter, Middle_, Y + 5.f, 180.f);
	Y += 16.f;

	// Every line has the same height, so that nothing jumps when another part is tried.
	constexpr float Link = 13.f;
	const float Row = FMath::Floor((Slip.Bottom() - 16.f - Y - 2.f * Link) / 5.f);
	const auto DrawLine = [&](int32 Place, float Top)
	{
		const FName Id = GetPart(Preview.Wand, Place);
		const FRPGTrophyRow* Part = Model.Data->FindTrophy(Id);
		const bool bNew = Id != GetPart(Model.Weapon->Wand, Place);
		if (Chosen == Place)
		{
			Painter.Rect(Slip.X + 11.f, Top - 3.f, Slip.W - 22.f, Row - 2.f, FLinearColor(FColor(150, 92, 30)).CopyWithNewOpacity(0.20f));
		}
		const float Left = X + 42.f;
		if (!Part)
		{
			Painter.Ink(GetPlaceName(Place), Left, Top, ERPGPixelFont::Bold, RPGInk::Pale.CopyWithNewOpacity(0.75f));
			Painter.Ink(Place == Heart ? TEXT("Nothing burns in it") : TEXT("Nothing lives in it"), Left, Top + 14.f, ERPGPixelFont::Small, RPGInk::Pale.CopyWithNewOpacity(0.75f));
			return;
		}
		RPGForgeParts::Paint(Painter, *Part, X - 7.f, Top - 2.f, 46.f);
		Painter.Ink(bNew ? FString::Printf(TEXT("%s, to try"), *Part->Name) : Part->Name, Left, Top, ERPGPixelFont::Bold, bNew ? RPGInk::Good : RPGInk::Rarity(RPGForgeParts::GetRarity(*Part)));
		float LineY = Top + 14.f;
		for (const FString& Words : FRPGArtPainter::WrapText(Part->Text, Width - 42, ERPGPixelFont::Small))
		{
			if (LineY + 7.f > Top + Row)
			{
				break;
			}
			Painter.Ink(Words, Left, LineY, ERPGPixelFont::Small, RPGInk::Black);
			LineY += 11.f;
		}
	};
	DrawLine(Grip, Y);
	Y += Row;
	DrawLine(Heart, Y);
	Y += Row;
	const double Time = FSlateApplication::Get().GetCurrentTime();
	for (int32 Blow = 1; Blow <= RPGForge::Blows; ++Blow)
	{
		DrawLine(FirstBlow + Blow - 1, Y);
		Y += Row;
		if (Blow == RPGForge::Blows)
		{
			break;
		}
		const FName Reaction = RPGForge::FindReaction(*Model.Data, Preview.Wand, Blow, Blow + 1);
		if (const RPGForge::FReaction* Found = RPGForge::FindReactionRow(Reaction))
		{
			// Two blows that answer each other. What happens is only told to who has seen it.
			const bool bKnown = Model.Inventory->GetReactions().Contains(Reaction);
			const float Glow = 0.65f + 0.35f * FMath::Sin(static_cast<float>(Time) * 5.f + Blow);
			Painter.Light(Middle_, Y + 1.f, 62.f, FLinearColor(FColor(255, 120, 20)), 0.34f * Glow);
			Painter.Ink(bKnown ? FString(Found->Name) : FString(TEXT("Something stirs. Try it")), Middle_, Y - 3.f, ERPGPixelFont::Bold, EmberInk, ERPGTextAlign::Center);
		}
		Y += Link;
	}
}

void SRPGForgePanel::PaintParts(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	const FRPGItemRow Preview = GetPreview(Model);
	if (Layout.bPoints)
	{
		// All threads first, so that none of them lies over a slot.
		for (int32 Place = 0; Place < PlaceCount; ++Place)
		{
			const FVector2f Start = Layout.Sockets[Place] + FVector2f(Socket * 0.5f, Place >= FirstBlow ? Socket + 3.f : -3.f);
			const bool bHot = Chosen == Place || (Hovered.Area == EArea::Socket && Hovered.Index == Place);
			RPGAltar::Tie(Painter, Start, Layout.Points[Place], bHot ? 1.f : 0.5f);
		}
	}
	for (int32 Place = 0; Place < PlaceCount; ++Place)
	{
		PaintSocket(Painter, Model, Layout, Preview, Place);
	}
	PaintWords(Painter, Model, Layout, Preview);
	PaintTray(Painter, Model, Layout);
	RPGAltar::Button(Painter, Layout.TryButton, TEXT("Try it   T"), GetState(EArea::Try));
	RPGAltar::Button(Painter, Layout.MergeButton, TEXT("Merge"), GetState(EArea::Merge));
	RPGForgeParts::Say(Painter, FString::Printf(TEXT("%d marrow"), Model.Inventory->GetMarrow()), 84.f, 62.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	PaintQuestion(Painter, Model, Layout);
}

void SRPGForgePanel::PaintMerge(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	if (Board.IsOpen())
	{
		Board.PaintName(Painter, *Model.Inventory, GetMiddle().X, 60.f, 420);
		Board.PaintChoices(Painter, *Model.Data, *Model.Inventory, Layout.Board, Mouse);
		Board.PaintResult(Painter, *Model.Data, *Model.Inventory, Layout.Compared);
		RPGAltar::Button(Painter, Layout.BeginButton, TEXT("Into the fire"), GetState(EArea::Begin, Board.IsGood()));
	}
	else
	{
		RPGAltar::Page(Painter, Layout.Board.X, Layout.Board.Y, Layout.Board.W, Layout.Board.H);
		const float X = Layout.Board.X + 20.f;
		const int32 Width = Layout.Board.W - 40;
		const float Center = static_cast<float>(Layout.Board.CenterX());
		float Y = Layout.Board.Y + 16.f;
		Painter.Text(TEXT("Two become one"), Center, Y, ERPGPixelFont::Title, RPGArtColor::Title, ERPGTextAlign::Center);
		RPGAltar::Divide(Painter, Center, Y + 34.f, 190.f);
		Y += 52.f;
		const auto Write = [&](const TCHAR* Words, const FLinearColor& Color) { Y += Painter.Paragraph(Words, X, Y, Width, Color) + 10.f; };
		Write(TEXT("Choose the second weapon below. Then decide how the two are bound, which head leads, and what comes along."), RPGArtColor::Cream);
		Write(TEXT("It does more, but it does not hit much harder: only its rank does that. What is left over melts into marrow, and marrow pays for ranks."), RPGArtColor::Cream);
		Write(TEXT("You see what you gain and lose before the first blow. Later you can take it apart again."), RPGArtColor::Muted);
		if (Model.Weapon->Wand.IsMerged())
		{
			RPGAltar::Button(Painter, GetApartButton(Layout.Board), TEXT("Take apart"), GetState(EArea::Apart));
		}
	}
	PaintTray(Painter, Model, Layout);
	RPGAltar::Button(Painter, Layout.TryButton, TEXT("Try it   T"), GetState(EArea::Try));
	RPGAltar::Button(Painter, Layout.MergeButton, TEXT("Back"), GetState(EArea::Merge));
	RPGForgeParts::Say(Painter, FString::Printf(TEXT("%d marrow"), Model.Inventory->GetMarrow()), 888.f, 62.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	if (Board.IsOpen())
	{
		Board.PaintTip(Painter, *Model.Data, *Model.Inventory, Layout.Board, Mouse);
	}
	PaintQuestion(Painter, Model, Layout);
}

void SRPGForgePanel::PaintWork(FRPGArtPainter& Painter, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	constexpr float Center = RPGAltar::Width * 0.5f;
	if (Anvil.GetSinceScore() < 0.9f)
	{
		const float Last = Anvil.GetLastScore();
		const float Fade = 1.f - Anvil.GetSinceScore() / 0.9f;
		RPGForgeParts::Say(Painter, Last > 0.97f ? TEXT("Perfect") : Last > 0.75f ? TEXT("Good") : Last > 0.4f ? TEXT("Well enough") : TEXT("Clumsy"), Center, 74.f - 12.f * (1.f - Fade),
			ERPGPixelFont::Title, (Last > 0.75f ? RPGArtColor::Gold : Ember).CopyWithNewOpacity(Fade));
	}
	switch (Anvil.GetStep())
	{
	case FRPGForgeAnvil::EStep::Heat:
	{
		// A trough of coals. Its two golden claws hold the heat that is right; the whole length is 1.1.
		constexpr float Scale = 1.5f;
		constexpr float Left = Center - 160.f * Scale;
		constexpr float Top = 418.f;
		const float Hot = Anvil.GetHeat();
		const float Long = 280.f * FMath::Clamp(Hot / 1.1f, 0.f, 1.f);
		const bool bRight = Hot >= FRPGForgeAnvil::LeastHeat && Hot <= FRPGForgeAnvil::MostHeat;
		RPGForgeParts::Say(Painter, TEXT("Hold it in the coals, and let go when it glows"), Center, 388.f, ERPGPixelFont::Title, RPGArtColor::Cream);
		Painter.Carved(TEXT("heat_trough"), Left, Top, Scale);
		Painter.CarvedPart(TEXT("heat_coals"), FBox2f(FVector2f(0.f, 0.f), FVector2f(Long, 14.f)), Left + 20.f * Scale, Top + 16.f * Scale, Long * Scale, 14.f * Scale);
		Painter.Light(Left + (20.f + Long) * Scale, Top + 23.f * Scale, bRight ? 58.f : 34.f, FLinearColor(FColor(255, 170, 70)), 0.25f + 0.5f * FMath::Clamp(Hot, 0.f, 1.f));
		break;
	}
	case FRPGForgeAnvil::EStep::Strike:
	{
		// A ring closes around the place that is struck.
		const FVector2f Place = Layout.Points[FirstBlow + FMath::Clamp(Anvil.GetBlow(), 0, 2)];
		const bool bNow = FMath::Abs(Anvil.GetRing() - FRPGForgeAnvil::GetRingGoal()) < 0.06f;
		constexpr float Goal = LargestRing * FRPGForgeAnvil::GetRingGoal();
		Painter.Light(Place.X, Place.Y, 110.f, Ember, bNow ? 0.55f : 0.25f);
		Painter.CarvedCentered(TEXT("ring_goal"), Place.X, Place.Y, Goal / 26.f);
		Painter.CarvedCentered(TEXT("ring_hot"), Place.X, Place.Y, FMath::Max(2.f, LargestRing * Anvil.GetRing()) / RingOwn, bNow ? FLinearColor::White : FLinearColor(1.f, 0.72f, 0.5f, 0.95f));
		RPGForgeParts::Say(Painter, TEXT("Strike when the rings meet"), Center, 400.f, ERPGPixelFont::Title, RPGArtColor::Cream);
		// A stone for each blow: done, this one, to come
		for (int32 Blow = 0; Blow < FRPGForgeAnvil::Strikes; ++Blow)
		{
			const TCHAR* const Stone = Blow < Anvil.GetBlow() ? TEXT("node_Small_own") : Blow == Anvil.GetBlow() ? TEXT("node_Small_near") : TEXT("node_Small_far");
			Painter.CarvedCentered(Stone, Center + (Blow - 1) * 44.f, 448.f, 0.75f);
		}
		break;
	}
	case FRPGForgeAnvil::EStep::Quench:
		RPGForgeParts::Say(Painter, TEXT("What does it hiss in?"), Center, 360.f, ERPGPixelFont::Title, RPGArtColor::Cream);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const FRPGArtRect& Area = Layout.Finishes[Index];
			const FName Finish = GetFinish(Index);
			const bool bHovered = Hovered.Area == EArea::Finish && Hovered.Index == Index;
			const float X = static_cast<float>(Area.CenterX());
			RPGAltar::Page(Painter, Area.X, Area.Y, Area.W, Area.H);
			Painter.Light(X, Area.Y + 20.f, 64.f, RPGBond::GetFinishColor(Finish), bHovered ? 0.5f : 0.2f);
			RPGAltar::Button(Painter, { Area.X + 14, Area.Y + 13, Area.W - 28, 28 }, Finish.ToString(), bHovered ? ERPGButtonState::Hover : ERPGButtonState::Normal);
			// "Water: ready sooner"
			FString Told = RPGBond::GetFinishText(Finish);
			Told.Split(TEXT(": "), nullptr, &Told);
			Painter.Text(Told.Left(1).ToUpper() + Told.Mid(1), X, Area.Y + 52.f, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
			Painter.Text(FString::Printf(TEXT("by %.1f%%"), Anvil.GetSkill() * RPGBond::Rule(TEXT("SkillShare")) * 100.f), X, Area.Y + 67.f, ERPGPixelFont::Name,
				bHovered ? RPGArtColor::Gold : RPGArtColor::Muted, ERPGTextAlign::Center);
		}
		break;
	default:
		break;
	}
	RPGAltar::Button(Painter, Layout.MergeButton, TEXT("Back"), GetState(EArea::Merge));
}

void SRPGForgePanel::PaintBook(FRPGArtPainter& Painter, const FModel& Model) const
{
	constexpr int32 Lines = 5;
	constexpr float Step = 448.f;
	constexpr float Side = 58.f;
	RPGAltar::Boards(Painter, RPGAltar::Side, RPGAltar::Top, RPGAltar::Width - 2 * RPGAltar::Side, RPGAltar::Foot - RPGAltar::Top);
	const TConstArrayView<RPGForge::FReaction> All = RPGForge::GetReactions();
	const TArray<FName>& Known = Model.Inventory->GetReactions();
	for (int32 Leaf = 0; Leaf < 2; ++Leaf)
	{
		const float X = 34.f + Leaf * Step;
		RPGAltar::Slip(Painter, X, 58.f, 444.f, 450.f);
		Painter.Ink(Leaf == 0 ? TEXT("What blows say") : TEXT("to each other"), X + 222.f, 72.f, ERPGPixelFont::Title, RPGInk::Black, ERPGTextAlign::Center);
		RPGAltar::Divide(Painter, X + 222.f, 104.f, 200.f);
	}
	// The fold between the two
	RPGAltar::Shade(Painter, 462.f, 62.f, 36.f, 440.f, 0.75f);
	for (int32 Index = 0; Index < FMath::Min(2 * Lines, All.Num()); ++Index)
	{
		const RPGForge::FReaction& Row = All[Index];
		const float X = 56.f + (Index / Lines) * Step;
		const float Y = 114.f + (Index % Lines) * 76.f;
		const float Left = X + Side + 16.f;
		const bool bKnown = Known.Contains(Row.Id);
		RPGAltar::Slot(Painter, X, Y, Side, bKnown ? TOptional<ERPGRarity>(ERPGRarity::Epic) : TOptional<ERPGRarity>());
		if (!bKnown)
		{
			Painter.Text(TEXT("?"), X + Side * 0.5f, Y + 18.f, ERPGPixelFont::Title, RPGArtColor::Disabled, ERPGTextAlign::Center);
			Painter.Ink(TEXT("Not seen yet"), Left, Y + 24.f, ERPGPixelFont::Text, RPGInk::Pale.CopyWithNewOpacity(0.7f));
			continue;
		}
		const float Inset = RPGAltar::GetSlotInset(Side);
		// The picture of the harvest has its whole name.
		const FString Picture = TEXT("reaction_") + (Row.Id == TEXT("Harvest") ? FString(TEXT("GatheredHarvest")) : Row.Id.ToString());
		Painter.Painted(FName(*Picture), X + Inset, Y + Inset, Side - 2.f * Inset, Side - 2.f * Inset);
		Painter.Ink(Row.Name, Left, Y + 2.f, ERPGPixelFont::Name, RPGInk::Rarity(ERPGRarity::Epic));
		const float LineY = Painter.InkParagraph(Row.Text, Left, Y + 20.f, 318, ERPGPixelFont::Text, RPGInk::Black);
		if (Row.First.Num() > 0)
		{
			const auto Join = [](const TArray<FName>& Names) { return FString::JoinBy(Names, TEXT(" or "), [](const FName& Name) { return Name.ToString(); }); };
			Painter.Ink(FString::Printf(TEXT("%s, then %s"), *Join(Row.First), Row.Then.IsEmpty() ? TEXT("the third blow") : *Join(Row.Then).ToLower()), Left, LineY + 1.f, ERPGPixelFont::Text, FLinearColor(FColor(120, 50, 20)));
		}
	}
	Painter.Ink(FString::Printf(TEXT("%d of %d seen"), Known.Num(), All.Num()), 896.f, 484.f, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Right);
}

int32 SRPGForgePanel::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGForgePanelPrivate;
	FModel Model;
	if (!BuildModel(Model) || !Model.View->GetScene())
	{
		return LayerId;
	}
	RPGLetters::FKeepScale KeepScale;
	RPGAltar::FView View;
	View.Wing = Page == EPage::Book ? ERPGWing::Book : ERPGWing::Forge;
	View.Age = RPGAltar::Touch();
	View.bPad = URPGShellComponent::UsesPad(HudPtr.Get());
	View.Hints = GetHints();
	if (const TOptional<ERPGWing> Wing = RPGAltar::FindGable(Mouse); Wing.IsSet())
	{
		View.Hovered = static_cast<int32>(Wing.GetValue());
	}

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	Painter.SetOpacity(RPGAltar::GetOpening(View.Age));
	if (Page == EPage::Book)
	{
		RPGAltar::Back(Painter, 1.f);
	}
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	if (Page == EPage::Book)
	{
		PaintBook(Painter, Model);
	}
	else
	{
		// The smithy is lit in the middle, and words stand in its dark corners.
		const float Dark = GetMiddle().X;
		for (const FVector2f& Place : { FVector2f(Dark - 470.f, 280.f), FVector2f(Dark + 470.f, 280.f), FVector2f(Dark, 590.f) })
		{
			Painter.Light(Place.X, Place.Y, 330.f, Night, 0.8f);
		}
		if (!Model.Weapon)
		{
			RPGForgeParts::Say(Painter, TEXT("You have nothing to put on the anvil."), RPGAltar::Width * 0.5f, RPGAltar::Height * 0.5f, ERPGPixelFont::Title, RPGArtColor::Cream);
		}
		else
		{
			const FLayout Layout = MakeLayout(Model);
			if (Page == EPage::Parts)
			{
				PaintParts(Painter, Model, Layout);
			}
			else if (IsWorking())
			{
				PaintWork(Painter, Layout);
			}
			else
			{
				PaintMerge(Painter, Model, Layout);
			}
		}
	}
	Painter.SetOpacity(1.f);
	RPGAltar::Frame(Painter, View);
	if (const FRPGTrophyRow* Held = Dragged.IsNone() ? nullptr : Model.Data->FindTrophy(Dragged))
	{
		RPGForgeParts::Paint(Painter, *Held, Mouse.X - 30.f, Mouse.Y - 30.f, 60.f);
	}
	return Painter.GetLayer();
}

// --- Trying ----------------------------------------------------------------------------------------------------------

void SRPGTryPanel::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
}

int32 SRPGTryPanel::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGForgeViewComponent* View = Hud ? URPGForgeViewComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (!View)
	{
		return LayerId;
	}
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FVector2f Screen(Painter.GetSize());
	const FString Key = RPGKeys::GetCapLabel(ERPGAction::Anvil);
	const float KeyWidth = static_cast<float>(FRPGArtPainter::MeasureKey(Key));
	float Age = 0.f;
	int32 Rank = 0;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Hud);
	if (const FRPGTrophyRow* Part = Data ? Data->FindTrophy(View->GetFound(Age, Rank)) : nullptr)
	{
		// It comes in from the right, stays long enough to be read, and goes again.
		const float Away = FMath::Max(1.f - Age / 0.25f, (Age - URPGForgeViewComponent::FoundSeconds + 0.3f) / 0.3f);
		constexpr float Width = 270.f;
		const TArray<FString> Lines = FRPGArtPainter::WrapText(Rank > 1 ? FString(TEXT("Stronger than before.")) : Part->Text, 166, ERPGPixelFont::Text);
		const float Height = FMath::Max(92.f, 62.f + 14.f * Lines.Num());
		const float Left = Screen.X - (Width + 12.f) * (1.f - FMath::Square(FMath::Clamp(Away, 0.f, 1.f)));
		const float Top = FMath::RoundToFloat(Screen.Y * 0.30f);
		RPGAltar::Card(Painter, Left, Top, Width, Height);
		Painter.Light(Left + 46.f, Top + Height * 0.5f, 62.f, Part->Color, 0.35f + 0.15f * FMath::Sin(Age * 6.f));
		RPGAltar::Slot(Painter, Left + 14.f, Top + Height * 0.5f - 32.f, 64.f, RPGForgeParts::GetRarity(*Part));
		RPGForgeParts::Paint(Painter, *Part, Left + 14.f, Top + Height * 0.5f - 32.f, 64.f);
		const float X = Left + 90.f;
		Painter.Text(Rank > 1 ? FString::Printf(TEXT("%s %s"), *Part->Name, *RPGWandCraft::ToRoman(Rank)) : Part->Name, X, Top + 15.f, ERPGPixelFont::Name, RPGArtColor::Gold);
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			Painter.Text(Lines[Index], X, Top + 32.f + 14.f * Index);
		}
		Painter.KeyPlate(Key, X + KeyWidth * 0.5f, Top + Height - 26.f);
		Painter.Text(TEXT("Put it in your weapon"), X + KeyWidth + 6.f, Top + Height - 23.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	}
	if (!View->IsTrying())
	{
		return Painter.GetLayer();
	}
	constexpr float Width = 340.f;
	const float Left = FMath::RoundToFloat((Screen.X - Width) * 0.5f);
	const float Top = Screen.Y - 52.f;
	RPGAltar::Card(Painter, Left, Top, Width, 38.f);
	Painter.Text(FString::Printf(TEXT("Chain %d"), FMath::RoundToInt32(View->GetChain())), Left + 16.f, Top + 14.f, ERPGPixelFont::Name, RPGArtColor::Gold);
	Painter.Text(FString::Printf(TEXT("Best %d"), FMath::RoundToInt32(View->GetBestChain())), Left + 108.f, Top + 14.f, ERPGPixelFont::Name, RPGArtColor::Cream);
	const FString Back = TEXT("Back to the forge");
	const float TextX = Left + Width - 16.f - FRPGArtPainter::MeasureText(Back, ERPGPixelFont::Text);
	Painter.Text(Back, TextX, Top + 15.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	Painter.KeyPlate(Key, TextX - 6.f - KeyWidth * 0.5f, Top + 12.f);
	return Painter.GetLayer();
}
