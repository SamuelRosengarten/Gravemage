#include "Forge/SRPGForgePanel.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGKeys.h"
#include "Crafting/RPGWandCraft.h"
#include "Forge/RPGForge.h"
#include "Forge/RPGForgeScene.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "UI/Art/RPGItemArt.h"
#include "UI/RPGHUD.h"

namespace RPGForgePanelPrivate
{
	using RPGPanelSkin::EButton;
	using RPGPanelSkin::EText;
	using RPGPanelSkin::ETone;
	using namespace RPGForgeModel;

	constexpr int32 Margin = 14;
	constexpr int32 WordsWidth = 226;
	constexpr int32 TrayHeight = 86;
	constexpr int32 ButtonHeight = 28;
	constexpr float Socket = RPGPanelSkin::SlotSize;
	constexpr int32 CellStep = 56;
	constexpr float DragDistance = 5.f;
	constexpr int32 StrikesNeeded = 3;
	constexpr double StrikePause = 0.32;

	const FLinearColor Plate(0.008f, 0.005f, 0.010f, 0.80f);
	const FLinearColor PlateEdge(0.30f, 0.19f, 0.09f, 0.75f);
	const FLinearColor Gold(FColor(255, 205, 92));
	const FLinearColor Ember(FColor(255, 138, 52));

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

	void DrawPlate(RPGPanelSkin::FCanvas& Painter, const FRPGArtRect& Area)
	{
		Painter.Rect(Area.X, Area.Y, Area.W, Area.H, Plate);
		Painter.Rect(Area.X, Area.Y, Area.W, 1, PlateEdge);
		Painter.Rect(Area.X, Area.Bottom() - 1, Area.W, 1, PlateEdge);
		Painter.Rect(Area.X, Area.Y, 1, Area.H, PlateEdge);
		Painter.Rect(Area.Right() - 1, Area.Y, 1, Area.H, PlateEdge);
	}

	void PaintPart(RPGPanelSkin::FCanvas& Painter, const FRPGTrophyRow& Part, float X, float Y, float Size, float Opacity = 1.f)
	{
		const FString Id = Part.Id.ToString();
		const FString Name = Part.Slot == ERPGPartSlot::Grip ? Id.Replace(TEXT("Grip"), TEXT("grip_")) : Part.Slot == ERPGPartSlot::Heart ? Id.Replace(TEXT("Heart"), TEXT("heart_")) : TEXT("piece_") + Id;
		const FLinearColor Tint(Opacity, Opacity, Opacity, FMath::Min(1.f, Opacity + 0.15f));
		const int32 Inset = Size >= RPGPanelSkin::SlotSize ? 5 : 1;
		const int32 Picture = FMath::RoundToInt32(Size) - 2 * Inset;
		const int32 Left = FMath::RoundToInt32(X) + Inset;
		const int32 Top = FMath::RoundToInt32(Y) + Inset;
		if (Painter.Picture(FName(*Name), Left, Top, Picture, Picture, Tint) || Painter.Picture(FName(*(TEXT("trophy_") + Id)), Left, Top, Picture, Picture, Tint))
		{
			return;
		}
		// Until it is painted
		Painter.Rect(Left + Picture / 4, Top + Picture / 4, Picture / 2, Picture / 2, (Part.Color * 0.5f * Opacity).CopyWithNewOpacity(1.f));
		RPGPanelSkin::Text(Painter, Part.Name.Left(1), Left + Picture * 0.5f, Top + Picture * 0.5f - 4.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Normal, ERPGTextAlign::Center);
	}

	FIntPoint ToPoint(const FVector2f& Point) { return FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y)); }

	/** The one window there is, for scripts. */
	TWeakPtr<SRPGForgePanel> Live;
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
			if (Part && Part->Slot == GetSlot(Chosen) && Out.Inventory->GetPartRank(Id) > 0)
			{
				Out.Tray.Add(Id);
			}
		}
		for (const FName& Id : Out.Data->GetTrophyIds())
		{
			const FRPGTrophyRow* Part = Out.Data->FindTrophy(Id);
			if (Part && Part->Slot == GetSlot(Chosen) && Out.Inventory->GetPartRank(Id) == 0)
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
	}
	return Preview;
}

bool SRPGForgePanel::PreviewMerge(const FModel& Model, FName With, FRPGItemRow& OutWeapon, FRPGSpellRow& OutAttack, FString& OutProblem) const
{
	const FRPGItemRow* Other = Model.Data->FindItem(With);
	if (!Model.Weapon || !Other)
	{
		return false;
	}
	if (RPGWandCraft::HasOaths(*Model.Data, Model.Weapon->Wand.Family))
	{
		RPGWandCraft::FHeir Heir;
		return RPGWandCraft::MakeHeir(*Model.Data, *Model.Weapon, *Other, RPGWandCraft::FHeirPlan(), false, OutWeapon, OutAttack, Heir, &OutProblem);
	}
	return RPGWandCraft::Merge(*Model.Data, *Model.Weapon, *Other, OutWeapon, OutAttack, &OutProblem);
}

// --- Where it is -----------------------------------------------------------------------------------------------------

SRPGForgePanel::FLayout SRPGForgePanel::MakeLayout(const FModel& Model, const FVector2f& Screen) const
{
	using namespace RPGForgePanelPrivate;
	FLayout Layout;
	Layout.Screen = Screen;
	const int32 W = FMath::FloorToInt32(Screen.X);
	const int32 H = FMath::FloorToInt32(Screen.Y);
	const int32 TrayY = H - Margin - TrayHeight;
	Layout.Words = { W - Margin - WordsWidth, Margin, WordsWidth, H - 2 * Margin - 2 * ButtonHeight - 14 };
	Layout.TryButton = { Layout.Words.X, Layout.Words.Bottom() + 7, WordsWidth, ButtonHeight };
	Layout.MergeButton = { Layout.Words.X, Layout.TryButton.Bottom() + 7, WordsWidth / 2 - 3, ButtonHeight };
	Layout.BookButton = { Layout.MergeButton.Right() + 6, Layout.MergeButton.Y, WordsWidth / 2 - 3, ButtonHeight };
	Layout.Tray = { Margin, TrayY, Layout.Words.X - 2 * Margin, TrayHeight };
	Layout.Columns = FMath::Max(1, (Layout.Tray.W - 16) / CellStep);

	Layout.bPoints = true;
	for (int32 Place = 0; Place < PlaceCount; ++Place)
	{
		FVector2f Share;
		if (Model.View && Model.View->GetPlace(Place, Share))
		{
			Layout.Points[Place] = Share * Screen;
		}
		else
		{
			Layout.bPoints = false;
			Layout.Points[Place] = Screen * 0.4f;
		}
	}
	// The blows above the weapon, in the order in which they fall, and what it is made of below. Each as near to its place as the others let it.
	const auto Spread = [&Layout](std::initializer_list<int32> Order, float Y)
	{
		const float Step = Socket + 22.f;
		const float Right = Layout.Words.X - Margin - Socket;
		float Least = Margin;
		int32 Left = static_cast<int32>(Order.size());
		for (const int32 Place : Order)
		{
			--Left;
			const float X = FMath::Clamp(Layout.Points[Place].X - Socket * 0.5f, Least, Right - Left * Step);
			Layout.Sockets[Place] = FVector2f(FMath::RoundToFloat(X), FMath::RoundToFloat(Y));
			Least = X + Step;
		}
	};
	Spread({ FirstBlow, FirstBlow + 1, FirstBlow + 2 }, FMath::Max(46.f, Screen.Y * 0.13f));
	Spread({ Grip, Heart, Head }, TrayY - Socket - 34.f);
	return Layout;
}

SRPGForgePanel::FHit SRPGForgePanel::HitTest(const FModel& Model, const FLayout& Layout, const FVector2f& Point) const
{
	using namespace RPGForgePanelPrivate;
	const FIntPoint At = ToPoint(Point);
	if (Layout.TryButton.Contains(At))
	{
		return { EArea::Try, 0 };
	}
	if (Layout.MergeButton.Contains(At))
	{
		return { EArea::Merge, 0 };
	}
	if (Layout.BookButton.Contains(At))
	{
		return { EArea::Book, 0 };
	}
	if (Page == EPage::Book)
	{
		return {};
	}
	if (Page == EPage::Parts)
	{
		for (int32 Place = 0; Place < PlaceCount; ++Place)
		{
			const FRPGArtRect Area = { static_cast<int32>(Layout.Sockets[Place].X) - 4, static_cast<int32>(Layout.Sockets[Place].Y) - 4, static_cast<int32>(Socket) + 8, static_cast<int32>(Socket) + 18 };
			if (Area.Contains(At))
			{
				return { EArea::Socket, Place };
			}
		}
	}
	if (Layout.Tray.Contains(At))
	{
		const int32 Column = (At.X - Layout.Tray.X - 8) / CellStep;
		const bool bInCell = At.X >= Layout.Tray.X + 8 && (At.X - Layout.Tray.X - 8) % CellStep < static_cast<int32>(Socket) && Column < Layout.Columns
			&& At.Y >= Layout.Tray.Y + 28 && At.Y < Layout.Tray.Y + 28 + static_cast<int32>(Socket);
		const int32 Index = Column + Scroll;
		return bInCell && Model.Tray.IsValidIndex(Index) ? FHit{ EArea::Cell, Index } : FHit();
	}
	if (Page == EPage::Merge && Model.Weapon && Model.Weapon->Wand.IsMerged() && Second.IsNone()
		&& FRPGArtRect{ Layout.Tray.Right() - 120, Layout.Tray.Y - ButtonHeight - 8, 120, ButtonHeight }.Contains(At))
	{
		return { EArea::Apart, 0 };
	}
	return At.X < Layout.Words.X ? FHit{ EArea::Weapon, 0 } : FHit();
}

FVector2f SRPGForgePanel::Track(const FGeometry& Geometry, const FPointerEvent& Event)
{
	const float Scale = RPGPanelSkin::FCanvas::GetDesignScale(Geometry);
	Mouse = FVector2f(Geometry.AbsoluteToLocal(Event.GetScreenSpacePosition())) / Scale;
	ScreenSize = FVector2f(Geometry.GetLocalSize()) / Scale;
	return Mouse;
}

// --- What happens ----------------------------------------------------------------------------------------------------

void SRPGForgePanel::OpenPage(EPage Wanted)
{
	Page = Wanted;
	Scroll = 0;
	Second = NAME_None;
	Strikes = 0;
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
		FRPGItemRow Weapon;
		FRPGSpellRow Attack;
		FString Problem;
		Second = Second == Id || !PreviewMerge(Model, Id, Weapon, Attack, Problem) ? FName() : Id;
		Strikes = 0;
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ItemPlace"));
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
	const double Now = FSlateApplication::Get().GetCurrentTime();
	if (Page != EPage::Merge || Second.IsNone() || !Model.Weapon || Now - StruckAt < StrikePause || !Model.Inventory->CanChangeWands(true))
	{
		return;
	}
	StruckAt = Now;
	++Strikes;
	if (ARPGForgeScene* Scene = Model.View->GetScene())
	{
		Scene->Strike(INDEX_NONE, Strikes >= StrikesNeeded);
	}
	URPGEventSubsystem::PlayCue(Model.Inventory, Strikes >= StrikesNeeded ? TEXT("HeirForged") : Strikes == 1 ? TEXT("ForgeStrikeOne") : TEXT("ForgeStrikeTwo"));
	if (Strikes < StrikesNeeded)
	{
		return;
	}
	RPGWandCraft::FHeirPlan Plan;
	// Every strike has sat.
	Plan.Temper = (1 << RPGWandCraft::TemperCount) - 1;
	const FName Result = Model.Inventory->MergeWands(Model.Weapon->Id, Second, &Plan);
	if (!Result.IsNone())
	{
		Model.Inventory->PlaceOnBelt(Result, 0);
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("MergeSuccess"));
	}
	OpenPage(EPage::Parts);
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
	// It does not tick while it is closed.
	if (InCurrentTime - LastPaint > 0.5)
	{
		OpenPage(EPage::Parts);
		Dragged = NAME_None;
		PressedOn = FHit();
		bTurning = false;
	}
	LastPaint = InCurrentTime;

	FModel Model;
	if (!BuildModel(Model) || !Model.Weapon)
	{
		return;
	}
	ScreenSize = FVector2f(AllottedGeometry.GetLocalSize()) / RPGPanelSkin::FCanvas::GetDesignScale(AllottedGeometry);
	Model.View->SetMiddle(FVector2f((ScreenSize.X - WordsWidth - 2 * Margin) * 0.5f / ScreenSize.X, 0.41f));
	ARPGForgeScene* Scene = Model.View->GetScene();
	if (!Scene)
	{
		return;
	}
	const FHit Now = HitTest(Model, MakeLayout(Model, ScreenSize), Mouse);
	if (!(Now == Hovered))
	{
		Hovered = Now;
		if (Now.Area == EArea::Cell || Now.Area == EArea::Socket)
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Hover"));
		}
	}
	Scene->Show(GetPreview(Model), Page == EPage::Merge && !Second.IsNone() ? Model.Data->FindItem(Second) : nullptr);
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
	const FHit Hit = HitTest(Model, MakeLayout(Model, ScreenSize), Mouse);
	if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		if (Hit.Area == EArea::Socket && Hit.Index >= Heart)
		{
			Press(Model, Hit.Index, NAME_None);
		}
		return FReply::Handled();
	}
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	PressedOn = Hit;
	PressedAt = Mouse;
	bTurning = Hit.Area == EArea::Weapon && Second.IsNone();
	if (Hit.Area == EArea::Weapon && !Second.IsNone())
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
	const FHit Hit = HitTest(Model, MakeLayout(Model, ScreenSize), Mouse);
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
		case EArea::Book: OpenPage(Page == EPage::Book ? EPage::Parts : EPage::Book); URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click")); break;
		case EArea::Apart: TakeApart(Model); break;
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
		const int32 Most = FMath::Max(0, Model.Tray.Num() - MakeLayout(Model, ScreenSize).Columns);
		Scroll = FMath::Clamp(Scroll - FMath::RoundToInt32(MouseEvent.GetWheelDelta()), 0, Most);
	}
	return FReply::Handled();
}

void SRPGForgePanel::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	Mouse = FVector2f(-1000.f, -1000.f);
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
	else if (Words[0] == TEXT("strike"))
	{
		Panel->StrikeMerge(Model);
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
}

// --- What it looks like ----------------------------------------------------------------------------------------------

void SRPGForgePanel::PaintWeapon(RPGPanelSkin::FCanvas& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float X, float Y, float Size, float Opacity) const
{
	const FRPGSpellRow* Attack = Data.FindSpell(Weapon.Wand.SpellId);
	RPGPanelSkin::WandIcon(Painter, X, Y, Size, RPGItemArt::GetWandLook(Data, Weapon, Attack), nullptr, Opacity);
}

void SRPGForgePanel::PaintSocket(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview, int32 Socket) const
{
	using namespace RPGForgePanelPrivate;
	const FVector2f Corner = Layout.Sockets[Socket];
	const bool bHovered = Hovered.Area == EArea::Socket && Hovered.Index == Socket;
	const bool bChosen = Chosen == Socket;
	const bool bBlow = Socket >= FirstBlow;
	if (Layout.bPoints)
	{
		const FVector2f Start(Corner.X + RPGForgePanelPrivate::Socket * 0.5f, bBlow ? Corner.Y + RPGForgePanelPrivate::Socket + 2.f : Corner.Y - 2.f);
		const FVector2f End = Layout.Points[Socket];
		const FLinearColor Color = bChosen || bHovered ? Gold : FLinearColor(0.42f, 0.30f, 0.17f, 0.75f);
		Painter.Line(Start, FVector2f(Start.X, (Start.Y + End.Y) * 0.5f), Color, bChosen ? 1.5f : 1.f);
		Painter.Line(FVector2f(Start.X, (Start.Y + End.Y) * 0.5f), End, Color, bChosen ? 1.5f : 1.f);
		Painter.Rect(FMath::RoundToInt32(End.X) - 2, FMath::RoundToInt32(End.Y) - 2, 4, 4, Color);
	}

	RPGPanelSkin::FSlotLook Look;
	Look.bHovered = bHovered;
	Look.bMarked = bChosen;
	Look.bTarget = !Dragged.IsNone() && Socket != Head && GetSlot(Socket) == GetSlot(Chosen);
	if (Socket == Head)
	{
		Look.Rarity = Preview.Rarity;
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, RPGForgePanelPrivate::Socket, Look);
		PaintWeapon(Painter, *Model.Data, Preview, Corner.X, Corner.Y, RPGForgePanelPrivate::Socket);
	}
	else
	{
		const FRPGTrophyRow* Part = Model.Data->FindTrophy(GetPart(Preview.Wand, Socket));
		if (Part)
		{
			Look.Rarity = Part->bGreat ? ERPGRarity::Legendary : ERPGRarity::Uncommon;
		}
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, RPGForgePanelPrivate::Socket, Look);
		if (Part)
		{
			PaintPart(Painter, *Part, Corner.X, Corner.Y, RPGForgePanelPrivate::Socket);
		}
		else
		{
			RPGPanelSkin::Sign(Painter, RPGPanelSkin::ESign::Plus, Corner.X + 19.f, Corner.Y + 19.f, ETone::Dim);
		}
	}
	RPGPanelSkin::Text(Painter, GetPlaceName(Socket), Corner.X + RPGForgePanelPrivate::Socket * 0.5f, bBlow ? Corner.Y - 14.f : Corner.Y + RPGForgePanelPrivate::Socket + 6.f,
		EText::Small, bChosen ? ETone::Accent : ETone::Dim, ERPGTextAlign::Center);
}

void SRPGForgePanel::PaintTray(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	DrawPlate(Painter, Layout.Tray);
	const float X = Layout.Tray.X + 8.f;
	const float Y = Layout.Tray.Y + 28.f;

	// One line above the cells: what the mouse is on, or what can be done.
	const FName Id = !Dragged.IsNone() ? Dragged : !ForcedHover.IsNone() ? ForcedHover : GetTrayId(Model, Hovered);
	const FRPGTrophyRow* Part = Id.IsNone() ? nullptr : Model.Data->FindTrophy(Id);
	const FRPGItemRow* Weapon = Id.IsNone() || Part ? nullptr : Model.Data->FindItem(Id);
	const float TextY = Layout.Tray.Y + 10.f;
	if (Part && Model.Inventory->GetPartRank(Id) > 0)
	{
		const int32 Rank = Model.Inventory->GetPartRank(Id);
		const FString Name = Rank > 1 ? FString::Printf(TEXT("%s %s"), *Part->Name, *RPGWandCraft::ToRoman(Rank)) : Part->Name;
		RPGPanelSkin::Text(Painter, Name, X, TextY, EText::Heading, ETone::Accent);
		RPGPanelSkin::Text(Painter, Part->Text, X + RPGPanelSkin::MeasureText(Name, EText::Heading) + 10.f, TextY, EText::Body);
	}
	else if (Part)
	{
		RPGPanelSkin::Text(Painter, FString::Printf(TEXT("Not found yet. Taken from %s."), *Part->From), X, TextY, EText::Body, ETone::Dim);
	}
	else if (Weapon)
	{
		RPGPanelSkin::Text(Painter, Weapon->DisplayName, X, TextY, EText::Heading, RPGPanelSkin::GetRarityColor(Weapon->Rarity));
		if (const FRPGSpellRow* Attack = Model.Data->FindSpell(Weapon->Wand.SpellId))
		{
			RPGPanelSkin::Text(Painter, Attack->DisplayName, X + RPGPanelSkin::MeasureText(Weapon->DisplayName, EText::Heading) + 10.f, TextY, EText::Body, ETone::Dim);
		}
	}
	else if (Hovered.Area == EArea::Cell)
	{
		RPGPanelSkin::Text(Painter, TEXT("Take it out"), X, TextY, EText::Heading);
	}
	else
	{
		const TCHAR* const Hint = Page == EPage::Merge ? TEXT("Which one goes into it?") : Chosen == Head ? TEXT("Another weapon on the anvil?")
			: Chosen == Grip ? TEXT("How it lies in the hand") : Chosen == Heart ? TEXT("What burns in it") : TEXT("What lives in this blow");
		RPGPanelSkin::Text(Painter, Hint, X, TextY, EText::Body, ETone::Dim);
	}

	const int32 Most = FMath::Max(0, Model.Tray.Num() - Layout.Columns);
	const int32 First = FMath::Clamp(Scroll, 0, Most);
	if (Model.Tray.IsEmpty())
	{
		RPGPanelSkin::Text(Painter, TEXT("You have no second one."), X, Y + 20.f, EText::Body, ETone::Off);
	}
	for (int32 Column = 0; Column < Layout.Columns; ++Column)
	{
		const int32 Index = First + Column;
		if (!Model.Tray.IsValidIndex(Index))
		{
			break;
		}
		const float CellX = X + Column * CellStep;
		const FName Cell = Model.Tray[Index];
		RPGPanelSkin::FSlotLook Look;
		Look.bHovered = (Hovered.Area == EArea::Cell && Hovered.Index == Index) || (!ForcedHover.IsNone() && ForcedHover == Cell);
		const FRPGTrophyRow* Piece = Model.Data->FindTrophy(Cell);
		const FRPGItemRow* Row = Piece || Cell.IsNone() ? nullptr : Model.Data->FindItem(Cell);
		if (Piece)
		{
			const int32 Rank = Model.Inventory->GetPartRank(Cell);
			Look.bMarked = GetPart(Model.Weapon->Wand, Chosen) == Cell;
			if (Rank > 0)
			{
				Look.Rarity = Piece->bGreat ? ERPGRarity::Legendary : ERPGRarity::Uncommon;
			}
			RPGPanelSkin::Slot(Painter, CellX, Y, RPGPanelSkin::SlotSize, Look);
			PaintPart(Painter, *Piece, CellX, Y, RPGPanelSkin::SlotSize, Rank == 0 ? 0.16f : Dragged == Cell ? 0.3f : 1.f);
			if (Rank > 1)
			{
				RPGPanelSkin::Text(Painter, RPGWandCraft::ToRoman(Rank), CellX + 45.f, Y + 38.f, EText::Small, ETone::Accent, ERPGTextAlign::Right);
			}
		}
		else if (Row)
		{
			Look.Rarity = Row->Rarity;
			Look.bMarked = Page == EPage::Merge ? Second == Cell : Model.Weapon->Id == Cell;
			RPGPanelSkin::Slot(Painter, CellX, Y, RPGPanelSkin::SlotSize, Look);
			PaintWeapon(Painter, *Model.Data, *Row, CellX, Y, RPGPanelSkin::SlotSize);
		}
		else
		{
			RPGPanelSkin::Slot(Painter, CellX, Y, RPGPanelSkin::SlotSize, Look);
			Painter.Line(FVector2f(CellX + 15.f, Y + 15.f), FVector2f(CellX + 35.f, Y + 35.f), RPGPanelSkin::GetToneColor(ETone::Dim), 2.f);
			Painter.Line(FVector2f(CellX + 35.f, Y + 15.f), FVector2f(CellX + 15.f, Y + 35.f), RPGPanelSkin::GetToneColor(ETone::Dim), 2.f);
		}
	}
	if (Most > 0)
	{
		RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%d of %d"), FMath::Min(First + Layout.Columns, Model.Tray.Num()), Model.Tray.Num()), Layout.Tray.Right() - 8.f, TextY, EText::Small, ETone::Off, ERPGTextAlign::Right);
	}
}

void SRPGForgePanel::PaintWords(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview) const
{
	using namespace RPGForgePanelPrivate;
	DrawPlate(Painter, Layout.Words);
	const float X = Layout.Words.X + 10.f;
	const float Width = Layout.Words.W - 20.f;
	float Y = Layout.Words.Y + 11.f;
	for (const FString& Line : RPGPanelSkin::Wrap(Preview.DisplayName, EText::Heading, Width))
	{
		RPGPanelSkin::Text(Painter, Line, X, Y, EText::Heading, RPGPanelSkin::GetRarityColor(Preview.Rarity));
		Y += 14.f;
	}
	if (const FRPGSpellRow* Attack = Model.Data->FindSpell(Preview.Wand.SpellId))
	{
		RPGPanelSkin::Text(Painter, Attack->DisplayName, X, Y, EText::Small, ETone::Dim);
	}
	Y += 15.f;
	RPGPanelSkin::Rule(Painter, X, Y, Width, 1.f);
	Y += 6.f;

	// Every line has the same height, so that nothing jumps when another part is tried.
	const float Room = Layout.Words.Bottom() - 6.f - Y;
	const float Row = FMath::Floor((Room - 2 * 15.f) / 5.f);
	const auto DrawLine = [&](int32 Place, float Top)
	{
		const FName Id = GetPart(Preview.Wand, Place);
		const FRPGTrophyRow* Part = Model.Data->FindTrophy(Id);
		const bool bNew = Id != GetPart(Model.Weapon->Wand, Place);
		if (Chosen == Place)
		{
			Painter.Rect(FMath::RoundToInt32(X) - 6, FMath::RoundToInt32(Top) - 2, FMath::RoundToInt32(Width) + 12, FMath::RoundToInt32(Row), FLinearColor(0.35f, 0.20f, 0.06f, 0.28f));
		}
		if (Part)
		{
			PaintPart(Painter, *Part, X - 2.f, Top, 34.f);
			RPGPanelSkin::Text(Painter, Part->Name, X + 38.f, Top + 3.f, EText::Heading, bNew ? ETone::Good : ETone::Accent);
			float LineY = Top + 17.f;
			for (const FString& Line : RPGPanelSkin::Wrap(Part->Text, EText::Small, Width - 38.f))
			{
				if (LineY > Top + Row - 9.f)
				{
					break;
				}
				RPGPanelSkin::Text(Painter, Line, X + 38.f, LineY, EText::Small, ETone::Normal);
				LineY += 11.f;
			}
		}
		else
		{
			RPGPanelSkin::Text(Painter, GetPlaceName(Place), X + 38.f, Top + 3.f, EText::Heading, ETone::Off);
			RPGPanelSkin::Text(Painter, Place == Heart ? TEXT("Nothing burns in it") : TEXT("Nothing lives in it"), X + 38.f, Top + 17.f, EText::Small, ETone::Off);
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
			Painter.Rect(FMath::RoundToInt32(X) + 14, FMath::RoundToInt32(Y) - 6, 2, 24, Ember * Glow);
			Painter.Rect(FMath::RoundToInt32(X) + 34, FMath::RoundToInt32(Y) + 1, FMath::RoundToInt32(Width) - 34, 11, (Ember * 0.16f * Glow).CopyWithNewOpacity(0.8f));
			RPGPanelSkin::Text(Painter, bKnown ? FString(Found->Name).ToUpper() : FString(TEXT("SOMETHING STIRS. TRY IT")), X + 38.f, Y + 3.f, EText::Small, Ember * (0.7f + 0.3f * Glow));
		}
		Y += 15.f;
	}
}

void SRPGForgePanel::PaintMerge(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	DrawPlate(Painter, Layout.Words);
	const float X = Layout.Words.X + 10.f;
	const float Width = Layout.Words.W - 20.f;
	float Y = Layout.Words.Y + 11.f;
	const auto Write = [&](const FString& String, EText Style, const FLinearColor& Color)
	{
		for (const FString& Line : RPGPanelSkin::Wrap(String, Style, Width))
		{
			RPGPanelSkin::Text(Painter, Line, X, Y, Style, Color);
			Y += RPGPanelSkin::GetLineHeight(Style);
		}
	};
	const FName With = !Second.IsNone() ? Second : GetTrayId(Model, Hovered);
	FRPGItemRow Result;
	FRPGSpellRow Attack;
	FString Problem;
	if (With.IsNone())
	{
		Write(TEXT("Two become one"), EText::Heading, RPGPanelSkin::GetToneColor(ETone::Accent));
		Y += 4.f;
		Write(TEXT("The new one strikes with the attacks of both and keeps the parts of both. You can take it apart again."), EText::Body, RPGPanelSkin::GetToneColor(ETone::Normal));
	}
	else if (!PreviewMerge(Model, With, Result, Attack, Problem))
	{
		Write(Problem.IsEmpty() ? TEXT("These two do not fit.") : Problem, EText::Body, RPGPanelSkin::GetToneColor(ETone::Bad));
	}
	else
	{
		Write(Result.DisplayName, EText::Heading, RPGPanelSkin::GetRarityColor(Result.Rarity));
		Y += 4.f;
		Write(Attack.DisplayName, EText::Heading, RPGPanelSkin::GetToneColor(ETone::Accent));
		Write(Attack.Description, EText::Body, RPGPanelSkin::GetToneColor(ETone::Normal));
		Y += 8.f;
		for (int32 Place = Grip; Place < PlaceCount; ++Place)
		{
			const FRPGTrophyRow* Part = Model.Data->FindTrophy(GetPart(Result.Wand, Place));
			if (Part && Y + 36.f < Layout.Words.Bottom())
			{
				PaintPart(Painter, *Part, X - 2.f, Y, 32.f);
				RPGPanelSkin::Text(Painter, Part->Name, X + 38.f, Y + 12.f, EText::Body);
				Y += 34.f;
			}
		}
	}

	const float Middle = Layout.Tray.X + Layout.Tray.W * 0.5f;
	const float LineY = Layout.Tray.Y - 26.f;
	if (!Second.IsNone())
	{
		const float Glow = 0.75f + 0.25f * FMath::Sin(static_cast<float>(FSlateApplication::Get().GetCurrentTime()) * 6.f);
		static const TCHAR* const Left[] = { TEXT("Strike three times"), TEXT("Twice more"), TEXT("Once more") };
		RPGPanelSkin::Text(Painter, Left[FMath::Clamp(Strikes, 0, 2)], Middle, LineY, EText::Title, (Ember * Glow).CopyWithNewOpacity(1.f), ERPGTextAlign::Center);
	}
	else if (Model.Weapon->Wand.IsMerged())
	{
		RPGPanelSkin::Button(Painter, Layout.Tray.Right() - 120.f, Layout.Tray.Y - ButtonHeight - 8.f, 120.f, ButtonHeight, TEXT("Take apart"), Hovered.Area == EArea::Apart ? EButton::Hovered : EButton::Ready);
	}
}

void SRPGForgePanel::PaintBook(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	const FRPGArtRect Area = { Margin, 40, Layout.Words.X - 2 * Margin, Layout.Screen.Y > 0.f ? FMath::FloorToInt32(Layout.Screen.Y) - 40 - Margin : 400 };
	DrawPlate(Painter, Area);
	const TConstArrayView<RPGForge::FReaction> All = RPGForge::GetReactions();
	const TArray<FName>& Known = Model.Inventory->GetReactions();
	RPGPanelSkin::Text(Painter, TEXT("What blows say to each other"), Area.X + 12.f, Area.Y + 11.f, EText::Heading, ETone::Accent);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%d of %d"), Known.Num(), All.Num()), Area.Right() - 12.f, Area.Y + 11.f, EText::Body, ETone::Dim, ERPGTextAlign::Right);
	const float Row = FMath::Floor((Area.H - 32.f) / 5.f);
	const float Column = FMath::Floor((Area.W - 24.f) / 2.f);
	for (int32 Index = 0; Index < All.Num(); ++Index)
	{
		const RPGForge::FReaction& Page_ = All[Index];
		const float X = Area.X + 12.f + (Index % 2) * Column;
		const float Y = Area.Y + 30.f + (Index / 2) * Row;
		const bool bKnown = Known.Contains(Page_.Id);
		RPGPanelSkin::FSlotLook Look;
		if (bKnown)
		{
			Look.Rarity = ERPGRarity::Epic;
		}
		RPGPanelSkin::Slot(Painter, X, Y, RPGPanelSkin::SlotSize, Look);
		if (!bKnown)
		{
			RPGPanelSkin::Text(Painter, TEXT("?"), X + 25.f, Y + 19.f, EText::Title, ETone::Off, ERPGTextAlign::Center);
			RPGPanelSkin::Text(Painter, TEXT("Not seen yet"), X + 58.f, Y + 20.f, EText::Body, ETone::Off);
			continue;
		}
		Painter.Picture(FName(*(TEXT("reaction_") + Page_.Id.ToString())), FMath::RoundToInt32(X) + 5, FMath::RoundToInt32(Y) + 5, 40, 40);
		RPGPanelSkin::Text(Painter, Page_.Name, X + 58.f, Y + 2.f, EText::Heading, ETone::Accent);
		float LineY = Y + 16.f;
		for (const FString& Line : RPGPanelSkin::Wrap(Page_.Text, EText::Small, Column - 70.f))
		{
			RPGPanelSkin::Text(Painter, Line, X + 58.f, LineY, EText::Small);
			LineY += 11.f;
		}
		if (Page_.First.Num() > 0)
		{
			const auto Join = [](const TArray<FName>& Names) { return FString::JoinBy(Names, TEXT(" or "), [](const FName& Name) { return Name.ToString(); }); };
			RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%s, then %s"), *Join(Page_.First), Page_.Then.IsEmpty() ? TEXT("the third blow") : *Join(Page_.Then).ToLower()), X + 58.f, LineY + 2.f, EText::Small, ETone::Dim);
		}
	}
}

void SRPGForgePanel::PaintButtons(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const
{
	using namespace RPGForgePanelPrivate;
	const auto Draw = [&](const FRPGArtRect& Area, const FString& Label, EArea Which, bool bOn)
	{
		const bool bHovered = Hovered.Area == Which;
		RPGPanelSkin::Button(Painter, Area.X, Area.Y, Area.W, Area.H, Label, bOn || (bHovered && PressedOn.Area == Which) ? EButton::Pressed : bHovered ? EButton::Hovered : EButton::Ready);
	};
	Draw(Layout.TryButton, TEXT("Try it   [T]"), EArea::Try, false);
	Draw(Layout.MergeButton, Page == EPage::Merge ? TEXT("Back") : TEXT("Merge"), EArea::Merge, Page == EPage::Merge);
	Draw(Layout.BookButton, Page == EPage::Book ? TEXT("Back") : TEXT("Book"), EArea::Book, Page == EPage::Book);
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
	RPGPanelSkin::FCanvas Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FLayout Layout = MakeLayout(Model, Painter.GetSize());
	if (!Model.Weapon)
	{
		RPGPanelSkin::Text(Painter, TEXT("You have nothing to put on the anvil."), Painter.GetSize().X * 0.5f, Painter.GetSize().Y * 0.5f, EText::Title, ETone::Normal, ERPGTextAlign::Center);
		return Painter.GetLayer();
	}
	RPGPanelSkin::Text(Painter, TEXT("The Forge"), Margin, Margin, EText::Title);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%s closes"), RPGKeys::GetKeyLabel(ERPGAction::Anvil)), Margin + RPGPanelSkin::MeasureText(TEXT("The Forge"), EText::Title) + 12.f, Margin + 6.f, EText::Small, ETone::Off);

	const FRPGItemRow Preview = GetPreview(Model);
	if (Page == EPage::Book)
	{
		PaintBook(Painter, Model, Layout);
		PaintWords(Painter, Model, Layout, Preview);
	}
	else
	{
		if (Page == EPage::Parts)
		{
			for (int32 Place = 0; Place < PlaceCount; ++Place)
			{
				PaintSocket(Painter, Model, Layout, Preview, Place);
			}
			PaintWords(Painter, Model, Layout, Preview);
		}
		else
		{
			PaintMerge(Painter, Model, Layout);
		}
		PaintTray(Painter, Model, Layout);
	}
	PaintButtons(Painter, Model, Layout);
	if (const FRPGTrophyRow* Held = Dragged.IsNone() ? nullptr : Model.Data->FindTrophy(Dragged))
	{
		Painter.Raise();
		PaintPart(Painter, *Held, Mouse.X - 30.f, Mouse.Y - 30.f, 60.f);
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
	using namespace RPGForgePanelPrivate;
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGForgeViewComponent* View = Hud ? URPGForgeViewComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (!View)
	{
		return LayerId;
	}
	RPGPanelSkin::FCanvas Painter(OutDrawElements, AllottedGeometry, LayerId);
	float Age = 0.f;
	int32 Rank = 0;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Hud);
	if (const FRPGTrophyRow* Part = Data ? Data->FindTrophy(View->GetFound(Age, Rank)) : nullptr)
	{
		// It comes in from the right, stays long enough to be read, and goes again.
		const float Away = FMath::Max(1.f - Age / 0.25f, (Age - URPGForgeViewComponent::FoundSeconds + 0.3f) / 0.3f);
		const int32 Width = 250;
		const int32 Left = FMath::RoundToInt32(Painter.GetSize().X - (Width + 12) * (1.f - FMath::Square(FMath::Clamp(Away, 0.f, 1.f))));
		const int32 Top = FMath::RoundToInt32(Painter.GetSize().Y * 0.30f);
		DrawPlate(Painter, { Left, Top, Width, 84 });
		Painter.Rect(Left, Top, 3, 84, (Part->Color * (0.7f + 0.3f * FMath::Sin(Age * 6.f))).CopyWithNewOpacity(1.f));
		PaintPart(Painter, *Part, Left + 8.f, Top + 6.f, 72.f);
		const FString Name = Rank > 1 ? FString::Printf(TEXT("%s %s"), *Part->Name, *RPGWandCraft::ToRoman(Rank)) : Part->Name;
		RPGPanelSkin::Text(Painter, Name, Left + 86.f, Top + 11.f, EText::Heading, ETone::Accent);
		float LineY = Top + 27.f;
		for (const FString& Line : RPGPanelSkin::Wrap(Rank > 1 ? FString(TEXT("Stronger than before.")) : Part->Text, EText::Body, Width - 96.f))
		{
			RPGPanelSkin::Text(Painter, Line, Left + 86.f, LineY, EText::Body);
			LineY += 13.f;
		}
		RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%s  put it in your weapon"), RPGKeys::GetKeyLabel(ERPGAction::Anvil)), Left + 86.f, Top + 68.f, EText::Small, ETone::Dim);
	}
	if (!View->IsTrying())
	{
		return Painter.GetLayer();
	}
	const FRPGArtRect Area = { FMath::RoundToInt32(Painter.GetSize().X) / 2 - 150, FMath::RoundToInt32(Painter.GetSize().Y) - 46, 300, 32 };
	DrawPlate(Painter, Area);
	const float Y = Area.Y + 12.f;
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("Chain %d"), FMath::RoundToInt32(View->GetChain())), Area.X + 12.f, Y, EText::Heading, ETone::Accent);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("Best %d"), FMath::RoundToInt32(View->GetBestChain())), Area.X + 100.f, Y, EText::Heading);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%s  back to the forge"), RPGKeys::GetKeyLabel(ERPGAction::Anvil)), Area.Right() - 12.f, Y, EText::Body, ETone::Dim, ERPGTextAlign::Right);
	return Painter.GetLayer();
}
