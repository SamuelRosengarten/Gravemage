#include "UI/SRPGInventoryPanel.h"

#include "Core/RPGClasses.h"
#include "Core/RPGKeys.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGStatText.h"
#include "Crafting/RPGWandCraft.h"
#include "Engine/World.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/ICursor.h"
#include "HAL/IConsoleManager.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootStyle.h"
#include "Player/RPGWardrobeComponent.h"
#include "RPG.h"
#include "UI/Art/RPGItemArt.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

// Layout and behaviour only. The look is in Crafting/RPGPanelSkin.cpp. Tools/Blender/bag_mockup.py repeats the layout.

namespace RPGInventoryPanelPrivate
{
	// Everything is relative to the window, in pixels of the art: the screen is 540 high at 1080p.
	constexpr float WindowWidth = 536.f;
	constexpr float WindowHeight = 392.f;
	constexpr float LeftX = 20.f;
	// What is worn: three slots and the hand, side by side, each with its name.
	constexpr float WornTop = 61.f;
	constexpr float WornStep = 126.f;
	constexpr float WornSize = RPGPanelSkin::SlotSize;
	constexpr float WornText = 66.f;
	constexpr int32 BagColumns = 8;
	constexpr float BagTop = 141.f;
	constexpr float BagCell = RPGPanelSkin::CellSize;
	constexpr float BagStep = 40.f;
	constexpr float StatsX = 358.f;
	constexpr float StatsValueX = 466.f;
	constexpr float StatsRight = 516.f;
	constexpr float StatsStep = 19.5f;
	constexpr float HintsTop = 365.f;
	constexpr float TooltipWidth = 212.f;
	constexpr float DragDistance = 4.f;
	/** Of the place that a dragged item came from. */
	constexpr float LiftedOpacity = 0.3f;
	/** Degrees of the figure for one pixel of the mouse, and for one notch of the wheel. */
	constexpr float SpinSpeed = 0.9f;
	constexpr float SpinNotch = 30.f;
	/** Anywhere within this is on the body, for something that is dropped. */
	constexpr float BodyHalfWidth = 130.f;

	const TCHAR* const EquipmentNames[URPGInventoryComponent::EquipmentSlotCount] =
	{
		TEXT("Hat"), TEXT("Robe"), TEXT("Ring")
	};

	/** Of each place on the body, as shares of the height of the screen, and what it is called. */
	struct FBodyPlace
	{
		float HalfWidth;
		float HalfHeight;
		const TCHAR* Name;
	};
	const FBodyPlace BodyPlaces[URPGWardrobeComponent::PlaceCount] =
	{
		{ 0.085f, 0.075f, TEXT("Head") }, { 0.115f, 0.15f, TEXT("Body") }, { 0.035f, 0.035f, TEXT("Finger") }, { 0.05f, 0.05f, TEXT("Hand") }
	};

	FVector2f GetBagCell(int32 Index)
	{
		return FVector2f(LeftX + (Index % BagColumns) * BagStep, BagTop + (Index / BagColumns) * BagStep);
	}

	/** Hat, robe, ring and then the weapon, as on the body. */
	FVector2f GetWornCell(int32 Place)
	{
		return FVector2f(LeftX + Place * WornStep, WornTop);
	}

	bool IsInside(const FVector2f& Point, float X, float Y, float Width, float Height)
	{
		return Point.X >= X && Point.X < X + Width && Point.Y >= Y && Point.Y < Y + Height;
	}

	RPGPanelSkin::FSlotLook MakeSlotLook(const FRPGItemRow* Row, bool bHovered)
	{
		RPGPanelSkin::FSlotLook Look;
		if (Row)
		{
			Look.Rarity = Row->Rarity;
		}
		Look.bHovered = bHovered;
		return Look;
	}

	/** Hears the keys that steer menus while the bag is open. Behind that of the menus, which keep Escape and the back button. */
	class FKeyInput : public IInputProcessor
	{
	public:
		explicit FKeyInput(const TSharedRef<SRPGInventoryPanel>& InPanel) : Panel(InPanel) {}

		virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}

		virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
		{
			const TSharedPtr<SRPGInventoryPanel> Target = Panel.Pin();
			return Target.IsValid() && Target->HandleKey(InKeyEvent.GetKey(), InKeyEvent.IsShiftDown());
		}

		virtual const TCHAR* GetDebugName() const override { return TEXT("RPGBag"); }

	private:
		TWeakPtr<SRPGInventoryPanel> Panel;
	};

#if !UE_BUILD_SHIPPING
	/** For rpg.BagMouse. */
	TWeakPtr<SRPGInventoryPanel> Live;

	/** The widget hears real mouse events. Only the way through the window of the system is left out, which does not exist off screen. */
	FAutoConsoleCommandWithWorldAndArgs BagMouseCommand(TEXT("rpg.BagMouse"),
		TEXT("rpg.BagMouse <move|press|release|right|wheel> <Hat|Robe|Ring|Weapon|Head|Body|Finger|Hand|Away|ItemId|0-39>. Moves the mouse over the bag and presses its buttons"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const TSharedPtr<SRPGInventoryPanel> Panel = Live.Pin();
			FVector2f Point;
			if (!Panel.IsValid() || Args.Num() != 2 || !Panel->FindPoint(Args[1], Point))
			{
				UE_LOG(LogRPG, Warning, TEXT("rpg.BagMouse: nothing like that is there"));
				return;
			}
			const FGeometry& Geometry = Panel->GetTickSpaceGeometry();
			const FVector2f At = FVector2f(Geometry.LocalToAbsolute(Point * RPGPanelSkin::FCanvas::GetDesignScale(Geometry)));
			const bool bRight = Args[0] == TEXT("right");
			const FPointerEvent Event(0u, At, At, TSet<FKey>(), bRight ? EKeys::RightMouseButton : EKeys::LeftMouseButton, 1.f, FModifierKeysState());
			Panel->OnMouseMove(Geometry, Event);
			if (Args[0] == TEXT("press") || bRight)
			{
				Panel->OnMouseButtonDown(Geometry, Event);
			}
			if (Args[0] == TEXT("release") || bRight)
			{
				Panel->OnMouseButtonUp(Geometry, Event);
			}
			if (Args[0] == TEXT("wheel"))
			{
				Panel->OnMouseWheel(Geometry, Event);
			}
		}));
#endif
}

SRPGInventoryPanel::~SRPGInventoryPanel()
{
	if (KeyInput.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(KeyInput);
	}
}

void SRPGInventoryPanel::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
	SetCanTick(true);
	KeyInput = MakeShared<RPGInventoryPanelPrivate::FKeyInput>(SharedThis(this));
	FSlateApplication::Get().RegisterInputPreProcessor(KeyInput);
#if !UE_BUILD_SHIPPING
	RPGInventoryPanelPrivate::Live = SharedThis(this);
#endif
}

FVector2D SRPGInventoryPanel::ComputeDesiredSize(float LayoutScaleMultiplier) const
{
	return FVector2D::ZeroVector;
}

const FRPGItemRow* SRPGInventoryPanel::FindItem(FName ItemId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(HudPtr.Get());
	return Data && !ItemId.IsNone() ? Data->FindItem(ItemId) : nullptr;
}

// ---------------------------------------------------------------------------------------------------------------------
// The figure

const URPGWardrobeComponent* SRPGInventoryPanel::GetFigure() const
{
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGWardrobeComponent* Figure = Hud ? URPGWardrobeComponent::Find(Hud->GetOwningPawn()) : nullptr;
	return Figure && Figure->IsShown() ? Figure : nullptr;
}

int32 SRPGInventoryPanel::GetBodyPlace(const FRPGItemRow& Row)
{
	const int32 Index = URPGInventoryComponent::GetEquipmentIndex(Row.Type);
	static_assert(URPGInventoryComponent::WandEquipmentIndex == URPGWardrobeComponent::Weapon, "The places of the body follow the slots");
	return Index;
}

bool SRPGInventoryPanel::GetBodyArea(int32 Place, const FVector2f& ScreenSize, FVector2f& OutMiddle, FVector2f& OutHalf) const
{
	const URPGWardrobeComponent* Figure = GetFigure();
	FVector2f Share;
	if (!Figure || Place < 0 || Place >= URPGWardrobeComponent::PlaceCount || !Figure->GetPlace(Place, Share))
	{
		return false;
	}
	OutMiddle = Share * ScreenSize;
	OutHalf = FVector2f(RPGInventoryPanelPrivate::BodyPlaces[Place].HalfWidth, RPGInventoryPanelPrivate::BodyPlaces[Place].HalfHeight) * ScreenSize.Y;
	return true;
}

void SRPGInventoryPanel::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	using namespace RPGInventoryPanelPrivate;
	SLeafWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	LastScreen = FVector2f(AllottedGeometry.GetLocalSize()) / RPGPanelSkin::FCanvas::GetDesignScale(AllottedGeometry);
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	URPGWardrobeComponent* Figure = Hud ? URPGWardrobeComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (!Inventory || !Figure)
	{
		return;
	}
	URPGWardrobeComponent::Arrange(Hud->GetOwningPawn(), RPGPanelSkin::GetWindowOrigin(LastScreen, WindowWidth, WindowHeight).X, LastScreen, MousePoint);

	const FHit Hover = HitTest(MousePoint, LastScreen);
	if (const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr)
	{
		// The place shines as soon as the thing is in the air, and brighter when it can be let go.
		const int32 Place = GetBodyPlace(*Dragged);
		if (Place != URPGWardrobeComponent::Weapon || Inventory->CanUse(*Dragged))
		{
			Figure->SetTarget(Place, Hover.bOnBody ? 1.f : 0.4f);
		}
	}
	else if (Hover.EquipmentIndex != INDEX_NONE)
	{
		Figure->SetTarget(Hover.EquipmentIndex, 0.22f);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// What is where

SRPGInventoryPanel::FHit SRPGInventoryPanel::HitTest(const FVector2f& Point, const FVector2f& ScreenSize) const
{
	using namespace RPGInventoryPanelPrivate;

	FHit Hit;
	const FVector2f Origin = RPGPanelSkin::GetWindowOrigin(ScreenSize, WindowWidth, WindowHeight);
	const FVector2f Local = Point - Origin;
	Hit.bInWindow = IsInside(Local, 0.f, 0.f, WindowWidth, WindowHeight);
	const auto SetPlace = [&Hit](int32 Place)
	{
		(Place == URPGWardrobeComponent::Weapon ? Hit.BeltIndex : Hit.EquipmentIndex) = Place == URPGWardrobeComponent::Weapon ? 0 : Place;
	};
	if (!Hit.bInWindow)
	{
		// Small places first, because they lie in front of the large ones.
		FVector2f Middle, Half;
		for (const int32 Place : { URPGWardrobeComponent::Ring, URPGWardrobeComponent::Weapon, URPGWardrobeComponent::Hat, URPGWardrobeComponent::Robe })
		{
			if (GetBodyArea(Place, ScreenSize, Middle, Half) && FMath::Abs(Point.X - Middle.X) < Half.X && FMath::Abs(Point.Y - Middle.Y) < Half.Y)
			{
				Hit.bOnBody = true;
				SetPlace(Place);
				return Hit;
			}
		}
		Hit.bOnBody = GetFigure() && Point.X > 0.f && FMath::Abs(Point.X - Origin.X * 0.5f) < BodyHalfWidth;
		return Hit;
	}
	for (int32 Index = 0; Index < URPGInventoryComponent::SlotCount; ++Index)
	{
		const FVector2f Cell = GetBagCell(Index);
		if (IsInside(Local, Cell.X, Cell.Y, BagCell, BagCell))
		{
			Hit.BagIndex = Index;
			return Hit;
		}
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		const FVector2f Cell = GetWornCell(Place);
		if (IsInside(Local, Cell.X, Cell.Y, WornSize, WornSize))
		{
			SetPlace(Place);
			return Hit;
		}
	}
	return Hit;
}

FName SRPGInventoryPanel::GetItemAt(const URPGInventoryComponent& Inventory, const FHit& Hit)
{
	if (Hit.BeltIndex != INDEX_NONE)
	{
		return Inventory.GetBeltWandId(Hit.BeltIndex);
	}
	if (Hit.EquipmentIndex != INDEX_NONE)
	{
		return Inventory.GetEquipped(Hit.EquipmentIndex);
	}
	const TArray<FRPGItemStack>& Slots = Inventory.GetSlots();
	return Slots.IsValidIndex(Hit.BagIndex) && !Slots[Hit.BagIndex].IsEmpty() ? Slots[Hit.BagIndex].ItemId : FName();
}

bool SRPGInventoryPanel::IsDragging() const
{
	return !PressedItem.IsNone() && (MousePoint - PressPoint).Size() > RPGInventoryPanelPrivate::DragDistance;
}

bool SRPGInventoryPanel::FindPoint(const FString& Name, FVector2f& OutPoint) const
{
	using namespace RPGInventoryPanelPrivate;
	const FVector2f Origin = RPGPanelSkin::GetWindowOrigin(LastScreen, WindowWidth, WindowHeight);
	if (Name == TEXT("Away"))
	{
		OutPoint = Origin + FVector2f(WindowWidth * 0.5f, WornTop - 12.f);
		return true;
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		const TCHAR* Slot = Place < URPGInventoryComponent::EquipmentSlotCount ? EquipmentNames[Place] : TEXT("Weapon");
		FVector2f Half;
		if (Name == BodyPlaces[Place].Name)
		{
			return GetBodyArea(Place, LastScreen, OutPoint, Half);
		}
		if (Name == Slot)
		{
			OutPoint = Origin + GetWornCell(Place) + FVector2f(WornSize * 0.5f);
			return true;
		}
	}
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	const int32 Index = Name.IsNumeric() ? FCString::Atoi(*Name) : Inventory ? Inventory->GetSlots().IndexOfByPredicate([&Name](const FRPGItemStack& Stack)
	{
		return !Stack.IsEmpty() && Stack.ItemId.ToString() == Name;
	}) : INDEX_NONE;
	OutPoint = Origin + GetBagCell(FMath::Max(0, Index)) + FVector2f(BagCell * 0.5f);
	return Index >= 0 && Index < URPGInventoryComponent::SlotCount;
}

// ---------------------------------------------------------------------------------------------------------------------
// Behaviour

void SRPGInventoryPanel::Use(URPGInventoryComponent& Inventory, const FHit& Hit) const
{
	const FRPGItemRow* Row = FindItem(GetItemAt(Inventory, Hit));
	if (!Row)
	{
		return;
	}
	bool bDone = false;
	if (Hit.BagIndex != INDEX_NONE)
	{
		// There is one hand, and what it holds goes into the bag. Weapons of others only get the answer why not.
		bDone = RPGWandCraft::IsWand(*Row) && Inventory.CanUse(*Row) ? Inventory.PlaceOnBelt(Row->Id, 0) : Inventory.UseSlot(Hit.BagIndex);
	}
	else if (Hit.EquipmentIndex != INDEX_NONE)
	{
		bDone = Inventory.Unequip(Hit.EquipmentIndex);
	}
	else if (Hit.BeltIndex != INDEX_NONE)
	{
		Inventory.TakeOffBelt(Hit.BeltIndex);
	}
	if (!bDone || !GetFigure())
	{
		// Otherwise the act has sounds of its own.
		URPGEventSubsystem::PlayCue(&Inventory, TEXT("Click"));
	}
}

void SRPGInventoryPanel::Sell(URPGInventoryComponent& Inventory, const FHit& Hit, bool bWholeStack)
{
	if (Hit.BagIndex != INDEX_NONE)
	{
		Inventory.SellSlot(Hit.BagIndex, bWholeStack);
	}
}

void SRPGInventoryPanel::Drop(URPGInventoryComponent& Inventory, const FHit& Target) const
{
	const FRPGItemRow* Row = FindItem(PressedItem);
	const bool bOnSlot = Target.EquipmentIndex != INDEX_NONE || Target.BeltIndex != INDEX_NONE;
	if (!Row)
	{
		return;
	}
	if (PressedHit.BagIndex != INDEX_NONE && (Target.bOnBody || bOnSlot))
	{
		// Whoever lets go over the knee meant the hat as well.
		Use(Inventory, PressedHit);
	}
	else if (PressedHit.BagIndex == INDEX_NONE && Target.bInWindow && !bOnSlot)
	{
		Use(Inventory, PressedHit);
	}
}

SRPGInventoryPanel::FHit SRPGInventoryPanel::HitTestEvent(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent, FVector2f& OutPoint)
{
	const float Scale = RPGPanelSkin::FCanvas::GetDesignScale(MyGeometry);
	OutPoint = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition())) / Scale;
	bKeys = false;
	return HitTest(OutPoint, FVector2f(MyGeometry.GetLocalSize()) / Scale);
}

FReply SRPGInventoryPanel::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FHit Hit = HitTestEvent(MyGeometry, MouseEvent, MousePoint);
	if (!Hit.bInWindow && !GetFigure())
	{
		// Nobody strikes with the bag open.
		return FReply::Handled();
	}

	const ARPGHUD* Hud = HudPtr.Get();
	URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	const bool bLeftButton = MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton;
	if (!Inventory || (!bLeftButton && MouseEvent.GetEffectingButton() != EKeys::RightMouseButton))
	{
		return FReply::Handled();
	}
	const FName Item = GetItemAt(*Inventory, Hit);
	if (bLeftButton && !Item.IsNone())
	{
		// A click or the start of a drag. Which one is decided when the button comes up.
		PressedItem = Item;
		PressedHit = Hit;
		PressPoint = MousePoint;
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	if (!bLeftButton && !Item.IsNone())
	{
		if (MouseEvent.IsShiftDown())
		{
			Sell(*Inventory, Hit, true);
		}
		else
		{
			Use(*Inventory, Hit);
		}
		return FReply::Handled();
	}
	if (!Hit.bInWindow)
	{
		bSpinning = true;
		PressPoint = MousePoint;
		return FReply::Handled().CaptureMouse(SharedThis(this));
	}
	return FReply::Handled();
}

FReply SRPGInventoryPanel::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FHit Hit = HitTestEvent(MyGeometry, MouseEvent, MousePoint);
	if (bSpinning)
	{
		bSpinning = false;
		return FReply::Handled().ReleaseMouseCapture();
	}
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || PressedItem.IsNone())
	{
		return FReply::Handled();
	}

	const ARPGHUD* Hud = HudPtr.Get();
	URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	// The bag may have changed while the button was held.
	if (Inventory && GetItemAt(*Inventory, PressedHit) == PressedItem)
	{
		if (IsDragging())
		{
			Drop(*Inventory, Hit);
		}
		// A click on the body is no wish to undress. Things are dragged off it, or taken off in the window.
		else if (!PressedHit.bOnBody)
		{
			Use(*Inventory, PressedHit);
		}
	}
	PressedItem = FName();
	return FReply::Handled().ReleaseMouseCapture();
}

void SRPGInventoryPanel::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	SLeafWidget::OnMouseCaptureLost(CaptureLostEvent);
	PressedItem = FName();
	bSpinning = false;
}

FReply SRPGInventoryPanel::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Slate sends this instead of the second mouse-down. Unhandled, it would reach the game and fire a wand.
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		// Acting again would swap the item that the first click just put on straight back into the bag.
		return FReply::Handled();
	}
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGInventoryPanel::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Slate also sends moves of zero length when widgets change, and those must not take the choice away from the keys.
	if (bKeys && MouseEvent.GetCursorDelta().IsNearlyZero())
	{
		return FReply::Handled();
	}
	const bool bInWindow = HitTestEvent(MyGeometry, MouseEvent, MousePoint).bInWindow;
	if (bSpinning)
	{
		const ARPGHUD* Hud = HudPtr.Get();
		if (URPGWardrobeComponent* Figure = Hud ? URPGWardrobeComponent::Find(Hud->GetOwningPawn()) : nullptr)
		{
			// What is in front goes with the mouse.
			Figure->Spin((PressPoint.X - MousePoint.X) * RPGInventoryPanelPrivate::SpinSpeed);
		}
		PressPoint = MousePoint;
	}
	return bInWindow || !PressedItem.IsNone() || GetFigure() ? FReply::Handled() : FReply::Unhandled();
}

FReply SRPGInventoryPanel::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const bool bInWindow = HitTestEvent(MyGeometry, MouseEvent, MousePoint).bInWindow;
	if (!GetFigure())
	{
		return bInWindow ? FReply::Handled() : FReply::Unhandled();
	}
	const ARPGHUD* Hud = HudPtr.Get();
	URPGWardrobeComponent* Figure = Hud ? URPGWardrobeComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (Figure && !bInWindow)
	{
		Figure->Spin(MouseEvent.GetWheelDelta() * RPGInventoryPanelPrivate::SpinNotch);
	}
	return FReply::Handled();
}

void SRPGInventoryPanel::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	if (PressedItem.IsNone() && !bKeys)
	{
		MousePoint = FVector2f(-1000.f, -1000.f);
	}
}

void SRPGInventoryPanel::MoveFocus(const FVector2f& Way)
{
	using namespace RPGInventoryPanelPrivate;
	const FVector2f Origin = RPGPanelSkin::GetWindowOrigin(LastScreen, WindowWidth, WindowHeight);
	if (!bKeys)
	{
		// From the slot under the mouse, or else the first one of the bag.
		const FHit Hit = HitTest(MousePoint, LastScreen);
		bKeys = true;
		if (!Hit.bInWindow || !Hit.IsPlace())
		{
			MousePoint = Origin + GetBagCell(0) + FVector2f(BagCell * 0.5f);
			return;
		}
	}
	FVector2f Best = MousePoint;
	float BestCost = MAX_flt;
	const auto Try = [&](const FVector2f& Middle)
	{
		const FVector2f Step = Middle - MousePoint;
		const float Along = Step | Way;
		const float Cost = Along + 2.5f * (Step - Way * Along).Size();
		if (Along > 8.f && Cost < BestCost)
		{
			Best = Middle;
			BestCost = Cost;
		}
	};
	for (int32 Index = 0; Index < URPGInventoryComponent::SlotCount; ++Index)
	{
		Try(Origin + GetBagCell(Index) + FVector2f(BagCell * 0.5f));
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		Try(Origin + GetWornCell(Place) + FVector2f(WornSize * 0.5f));
	}
	if (BestCost < MAX_flt)
	{
		MousePoint = Best;
		URPGEventSubsystem::PlayCue(HudPtr.Get(), TEXT("Hover"));
	}
}

bool SRPGInventoryPanel::HandleKey(const FKey& Key, bool bShift)
{
	const ARPGHUD* Hud = HudPtr.Get();
	URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	// The visibility is that of the whole game: none under the title or a menu.
	if (!Inventory || !GetVisibility().IsVisible() || !Inventory->IsInventoryOpen() || !Hud->GetShell() || !Hud->GetShell()->WantsInput())
	{
		return false;
	}
	const TPair<FKey, FVector2f> Ways[] =
	{
		{ EKeys::Up, FVector2f(0.f, -1.f) }, { EKeys::Down, FVector2f(0.f, 1.f) }, { EKeys::Left, FVector2f(-1.f, 0.f) }, { EKeys::Right, FVector2f(1.f, 0.f) },
		{ EKeys::Gamepad_DPad_Up, FVector2f(0.f, -1.f) }, { EKeys::Gamepad_DPad_Down, FVector2f(0.f, 1.f) },
		{ EKeys::Gamepad_DPad_Left, FVector2f(-1.f, 0.f) }, { EKeys::Gamepad_DPad_Right, FVector2f(1.f, 0.f) },
	};
	for (const TPair<FKey, FVector2f>& Way : Ways)
	{
		if (Key == Way.Key)
		{
			MoveFocus(Way.Value);
			return true;
		}
	}
	const bool bUse = Key == EKeys::Enter || Key == EKeys::Gamepad_FaceButton_Bottom;
	const bool bSell = Key == EKeys::Delete || Key == EKeys::Gamepad_FaceButton_Left;
	if (!bUse && !bSell)
	{
		return false;
	}
	const FHit Hit = HitTest(MousePoint, LastScreen);
	if (bUse)
	{
		Use(*Inventory, Hit);
	}
	else
	{
		Sell(*Inventory, Hit, bShift);
	}
	return true;
}

// ---------------------------------------------------------------------------------------------------------------------
// Painting

int32 SRPGInventoryPanel::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGInventoryPanelPrivate;

	const ARPGHUD* Hud = HudPtr.Get();
	const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	if (!Inventory)
	{
		return LayerId;
	}

	RPGPanelSkin::FCanvas Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FVector2f Origin = RPGPanelSkin::GetWindowOrigin(Painter.GetSize(), WindowWidth, WindowHeight);
	const FHit Hover = HitTest(MousePoint, Painter.GetSize());

	RPGPanelSkin::Window(Painter, Origin.X, Origin.Y, WindowWidth, WindowHeight, TEXT("Bag of Regrettable Things"));
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%s gold"), *FString::FormatAsNumber(Inventory->GetGold())), Origin.X + StatsRight, Origin.Y + 20.f,
		RPGPanelSkin::EText::Body, RPGPanelSkin::ETone::Accent, ERPGTextAlign::Right);
	DrawWorn(Painter, *Inventory, Origin, Hover);
	DrawBag(Painter, *Inventory, Origin, Hover);
	DrawStats(Painter, *Hud, *Inventory, Origin, Hover);
	DrawHints(Painter, Origin);

	const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr;
	if (Dragged)
	{
		Painter.Raise();
		DrawTarget(Painter, Hover);
		DrawItem(Painter, *Dragged, MousePoint.X - BagCell * 0.5f, MousePoint.Y - BagCell * 0.5f, BagCell);
	}
	else if (!bSpinning)
	{
		DrawTooltip(Painter, *Inventory, Hover);
	}
	return Painter.GetLayer();
}

void SRPGInventoryPanel::DrawHints(RPGPanelSkin::FCanvas& Painter, const FVector2f& Origin) const
{
	using namespace RPGInventoryPanelPrivate;
	const ARPGHUD* Hud = HudPtr.Get();
	// Made anew each time, because the keys can change.
	if (Hud && Hud->GetShell() && Hud->GetShell()->IsUsingGamepad())
	{
		const RPGPanelSkin::FHint Pad[] = { { TEXT("A"), TEXT("Wear or drink") }, { TEXT("X"), TEXT("Sell") }, { TEXT("B"), TEXT("Close") } };
		RPGPanelSkin::Hints(Painter, Pad, Origin.X + LeftX, Origin.Y + HintsTop);
		return;
	}
	const RPGPanelSkin::FHint Keys[] =
	{
		{ TEXT("LMB"), TEXT("Wear or drink") }, { TEXT("Drag"), TEXT("Onto yourself") }, { TEXT("Shift + RMB"), TEXT("Sell") },
		{ RPGKeys::GetKeyLabel(ERPGAction::Anvil), TEXT("Forge") }, { RPGKeys::GetKeyLabel(ERPGAction::Bag), TEXT("Close") }
	};
	RPGPanelSkin::Hints(Painter, Keys, Origin.X + LeftX, Origin.Y + HintsTop);
}

void SRPGInventoryPanel::DrawItem(RPGPanelSkin::FCanvas& Painter, const FRPGItemRow& Row, float X, float Y, float Size, float Opacity) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(HudPtr.Get());
	if (Data && RPGWandCraft::IsWand(Row))
	{
		const FRPGSpellRow* Attack = Data->FindSpell(Row.Wand.SpellId);
		RPGPanelSkin::WandIcon(Painter, X, Y, Size, RPGItemArt::GetWandLook(*Data, Row, Attack), Attack, Opacity);
	}
	else
	{
		RPGPanelSkin::ItemIcon(Painter, X, Y, Row, Opacity);
	}
}

void SRPGInventoryPanel::DrawTarget(RPGPanelSkin::FCanvas& Painter, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;
	const FRPGItemRow* Dragged = FindItem(PressedItem);
	const int32 Place = Dragged && PressedHit.BagIndex != INDEX_NONE ? GetBodyPlace(*Dragged) : INDEX_NONE;
	FVector2f Middle, Half;
	if (!GetBodyArea(Place, Painter.GetSize(), Middle, Half))
	{
		return;
	}
	const bool bReady = Hover.bOnBody;
	const FLinearColor Color = RPGPanelSkin::GetToneColor(bReady ? RPGPanelSkin::ETone::Accent : RPGPanelSkin::ETone::Normal).CopyWithNewOpacity(bReady ? 1.f : 0.45f);
	// The corners close in when it can be let go.
	const int32 Gap = bReady ? 0 : 4;
	const int32 Left = FMath::RoundToInt32(Middle.X - Half.X) - Gap;
	const int32 Top = FMath::RoundToInt32(Middle.Y - Half.Y) - Gap;
	const int32 Right = FMath::RoundToInt32(Middle.X + Half.X) + Gap;
	const int32 Bottom = FMath::RoundToInt32(Middle.Y + Half.Y) + Gap;
	const int32 Arm = FMath::Clamp((Right - Left) / 5, 5, 14);
	for (const int32 X : { Left, Right - Arm })
	{
		Painter.Rect(X, Top, Arm, 1, Color);
		Painter.Rect(X, Bottom - 1, Arm, 1, Color);
	}
	for (const int32 Y : { Top, Bottom - Arm })
	{
		Painter.Rect(Left, Y, 1, Arm, Color);
		Painter.Rect(Right - 1, Y, 1, Arm, Color);
	}
	RPGPanelSkin::Text(Painter, BodyPlaces[Place].Name, static_cast<float>((Left + Right) / 2), static_cast<float>(Bottom + 5), RPGPanelSkin::EText::Small, Color, ERPGTextAlign::Center);
}

void SRPGInventoryPanel::DrawWorn(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	RPGPanelSkin::Text(Painter, TEXT("Worn"), Origin.X + LeftX, Origin.Y + WornTop - 16.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr;
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		const bool bHand = Place == URPGWardrobeComponent::Weapon;
		const FVector2f Cell = Origin + GetWornCell(Place);
		const FRPGItemRow* Row = FindItem(bHand ? Inventory.GetBeltWandId(0) : Inventory.GetEquipped(Place));
		RPGPanelSkin::FSlotLook Look = MakeSlotLook(Row, bHand ? Hover.BeltIndex == 0 : Hover.EquipmentIndex == Place);
		Look.bTarget = Dragged && PressedHit.BagIndex != INDEX_NONE && GetBodyPlace(*Dragged) == Place && (!bHand || Inventory.CanUse(*Dragged));
		RPGPanelSkin::Slot(Painter, Cell.X, Cell.Y, WornSize, Look);
		if (Row)
		{
			// Clothes have pictures for the cells of the bag, and sit in the middle of the larger slot.
			const float Inset = bHand ? 0.f : (WornSize - BagCell) * 0.5f;
			DrawItem(Painter, *Row, Cell.X + Inset, Cell.Y + Inset, WornSize - 2.f * Inset, Row == Dragged ? LiftedOpacity : 1.f);
		}
		else
		{
			RPGPanelSkin::EmptyIcon(Painter, Cell.X, Cell.Y, WornSize, static_cast<RPGPanelSkin::EEmpty>(Place));
		}

		const FString Name = Row ? RPGClasses::NameResource(Row->DisplayName, RPGClasses::GetResource(HudPtr.IsValid() ? HudPtr->GetOwningPawn() : nullptr))
			: bHand ? FString(TEXT("Bare hands")) : FString::Printf(TEXT("No %s"), *FString(EquipmentNames[Place]).ToLower());
		const TArray<FString> Lines = RPGPanelSkin::Wrap(Name, RPGPanelSkin::EText::Small, WornText);
		const int32 Shown = FMath::Min(Lines.Num(), 4);
		const float Step = RPGPanelSkin::GetLineHeight(RPGPanelSkin::EText::Small);
		for (int32 Line = 0; Line < Shown; ++Line)
		{
			RPGPanelSkin::Text(Painter, Lines[Line], Cell.X + WornSize + 7.f, FMath::FloorToFloat(Cell.Y + (WornSize - Shown * Step) * 0.5f + Line * Step + 2.f),
				RPGPanelSkin::EText::Small, Row ? RPGPanelSkin::GetRarityColor(Row->Rarity) : RPGPanelSkin::GetToneColor(RPGPanelSkin::ETone::Off));
		}
	}
}

void SRPGInventoryPanel::DrawBag(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const TArray<FRPGItemStack>& Slots = Inventory.GetSlots();
	int32 Filled = 0;
	for (int32 Index = 0; Index < Slots.Num(); ++Index)
	{
		const FVector2f Cell = Origin + GetBagCell(Index);
		const FRPGItemRow* Row = Slots[Index].IsEmpty() ? nullptr : FindItem(Slots[Index].ItemId);
		RPGPanelSkin::Slot(Painter, Cell.X, Cell.Y, BagCell, MakeSlotLook(Row, Hover.BagIndex == Index));
		if (Row)
		{
			const bool bLifted = IsDragging() && PressedHit.BagIndex == Index;
			DrawItem(Painter, *Row, Cell.X, Cell.Y, BagCell, bLifted ? LiftedOpacity : 1.f);
			RPGPanelSkin::Count(Painter, Cell.X, Cell.Y, Slots[Index].Count);
			++Filled;
		}
	}
	RPGPanelSkin::Text(Painter, TEXT("Carried"), Origin.X + LeftX, Origin.Y + BagTop - 16.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%d of %d"), Filled, Slots.Num()), Origin.X + LeftX + BagColumns * BagStep - 4.f, Origin.Y + BagTop - 16.f,
		RPGPanelSkin::EText::Body, RPGPanelSkin::ETone::Dim, ERPGTextAlign::Right);
}

void SRPGInventoryPanel::DrawStats(RPGPanelSkin::FCanvas& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const URPGStatsComponent* Stats = Hud.GetPlayerStats();
	if (!Stats)
	{
		return;
	}
	// What would change with the thing under the mouse, or in it. For something worn: what is lost without it.
	const FRPGItemRow* Row = FindItem(IsDragging() ? PressedItem : GetItemAt(Inventory, Hover));
	const int32 Place = Row ? URPGInventoryComponent::GetEquipmentIndex(Row->Type) : INDEX_NONE;
	const bool bClothes = Place >= 0 && Place < URPGInventoryComponent::EquipmentSlotCount;
	const FRPGItemRow* Worn = bClothes ? FindItem(Inventory.GetEquipped(Place)) : nullptr;
	const bool bOwn = Row && Row == Worn;

	RPGPanelSkin::Text(Painter, !bClothes ? TEXT("You") : bOwn ? TEXT("Without it") : TEXT("With it"), Origin.X + StatsX, Origin.Y + BagTop - 16.f,
		RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	const TArray<RPGStatText::FLabel>& Labels = RPGStatText::GetLabels();
	for (int32 Index = 0; Index < Labels.Num(); ++Index)
	{
		const RPGStatText::FLabel& Label = Labels[Index];
		const float Y = FMath::FloorToFloat(Origin.Y + BagTop + 5.f + Index * StatsStep);
		const float Change = !bClothes ? 0.f : bOwn ? -Row->Stats.FindRef(Label.Stat) : Row->Stats.FindRef(Label.Stat) - (Worn ? Worn->Stats.FindRef(Label.Stat) : 0.f);
		RPGPanelSkin::Text(Painter, RPGClasses::NameResource(Label.ShortName, Stats->GetResource()), Origin.X + StatsX, Y, RPGPanelSkin::EText::Small, RPGPanelSkin::ETone::Dim);
		RPGPanelSkin::Text(Painter, RPGStatText::FormatValue(Stats->GetStat(Label.Stat), Label.bPercent, false), Origin.X + StatsValueX, Y, RPGPanelSkin::EText::Value,
			RPGPanelSkin::ETone::Normal, ERPGTextAlign::Right);
		if (!FMath::IsNearlyZero(Change, 0.0005f))
		{
			const RPGPanelSkin::ETone Tone = Change > 0.f ? RPGPanelSkin::ETone::Good : RPGPanelSkin::ETone::Bad;
			RPGPanelSkin::Text(Painter, RPGStatText::FormatValue(Change, Label.bPercent, true), Origin.X + StatsRight - 11.f, Y, RPGPanelSkin::EText::Value, Tone, ERPGTextAlign::Right);
			RPGPanelSkin::Sign(Painter, Change > 0.f ? RPGPanelSkin::ESign::Up : RPGPanelSkin::ESign::Down, Origin.X + StatsRight - 8.f, Y + 1.f, Tone);
		}
	}
}

void SRPGInventoryPanel::DrawTooltip(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const bool bWorn = Hover.EquipmentIndex != INDEX_NONE;
	const FRPGItemRow* Row = FindItem(GetItemAt(Inventory, Hover));
	if (!Row)
	{
		return;
	}

	using RPGPanelSkin::EText;
	using RPGPanelSkin::ETone;
	struct FLine
	{
		FString Text;
		EText Style = EText::Body;
		FLinearColor Color = FLinearColor::White;
		/** Drawn against the right edge. */
		FString RightText;
		ETone RightTone = ETone::Normal;
		/** The right text is the difference to what is worn, with an arrow up or down. */
		bool bDifference = false;
		/** Room above, where something new begins. */
		float Gap = 0.f;
	};
	constexpr float Padding = 10.f;
	constexpr float TextWidth = TooltipWidth - 2.f * Padding;
	TArray<FLine> Lines;
	float NextGap = 0.f;
	const auto AddColored = [&Lines, &NextGap](const FString& Text, EText Style, const FLinearColor& Color, const FString& RightText = FString(), ETone RightTone = ETone::Normal)
	{
		FLine& Line = Lines.AddDefaulted_GetRef();
		Line.Text = Text;
		Line.Style = Style;
		Line.Color = Color;
		Line.RightText = RightText;
		Line.RightTone = RightTone;
		Line.Gap = NextGap;
		NextGap = 0.f;
	};
	const auto AddLine = [&AddColored](const FString& Text, EText Style, ETone Tone, const FString& RightText = FString(), ETone RightTone = ETone::Normal)
	{
		AddColored(Text, Style, RPGPanelSkin::GetToneColor(Tone), RightText, RightTone);
	};
	const auto AddWrapped = [&AddLine](const FString& Text, EText Style, ETone Tone)
	{
		for (const FString& Part : RPGPanelSkin::Wrap(Text, Style, TextWidth))
		{
			AddLine(Part, Style, Tone);
		}
	};

	const FLinearColor RarityText = RPGPanelSkin::GetRarityColor(Row->Rarity);
	const ERPGResource Resource = RPGClasses::GetResource(HudPtr.IsValid() ? HudPtr->GetOwningPawn() : nullptr);
	for (const FString& Text : RPGPanelSkin::Wrap(RPGClasses::NameResource(Row->DisplayName, Resource), EText::Heading, TextWidth))
	{
		AddColored(Text, EText::Heading, RarityText);
	}

	const bool bWand = RPGWandCraft::IsWand(*Row);
	const int32 EquipmentIndex = bWand ? INDEX_NONE : URPGInventoryComponent::GetEquipmentIndex(Row->Type);
	const TCHAR* TypeName = bWand ? RPGClasses::GetWeaponNoun(Row->Wand.Family) : EquipmentIndex != INDEX_NONE ? EquipmentNames[EquipmentIndex]
		: Row->Type == ERPGItemType::Potion ? TEXT("Potion") : TEXT("Material");
	AddLine(FString::Printf(TEXT("%s %s"), RPGLootStyle::RarityName(Row->Rarity), *FString(TypeName).ToLower()), EText::Small, ETone::Dim);
	constexpr float Gap = 5.f;
	NextGap = Gap;
	AddWrapped(RPGClasses::NameResource(Row->Description, Resource), EText::Body, ETone::Dim);
	NextGap = Gap;

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(HudPtr.Get());
	const FRPGSpellRow* Attack = Data && bWand ? Data->FindSpell(Row->Wand.SpellId) : nullptr;
	if (Attack)
	{
		AddWrapped(Attack->DisplayName, EText::Heading, ETone::Normal);
		AddWrapped(Attack->Description, EText::Body, ETone::Normal);
		if (!Attack->TwistText.IsEmpty())
		{
			AddWrapped(Attack->TwistText, EText::Body, ETone::Accent);
		}
		NextGap = Gap;
		// Green is better than what is in the hand, red is worse.
		const FRPGItemRow* Held = Hover.BeltIndex == INDEX_NONE && Inventory.CanUse(*Row) ? FindItem(Inventory.GetBeltWandId(0)) : nullptr;
		const FRPGSpellRow* HeldAttack = Held ? Data->FindSpell(Held->Wand.SpellId) : nullptr;
		const TArray<RPGWandCraft::FWandLine> HeldNumbers = HeldAttack ? RPGWandCraft::ListNumbers(*Held, *HeldAttack) : TArray<RPGWandCraft::FWandLine>();
		const TArray<RPGWandCraft::FWandLine> Numbers = RPGWandCraft::ListNumbers(*Row, *Attack);
		for (int32 Index = 0; Index < Numbers.Num(); ++Index)
		{
			const RPGWandCraft::FWandLine& Number = Numbers[Index];
			if (Number.Value > 0.f)
			{
				const float Change = HeldNumbers.IsValidIndex(Index) ? Number.Value - HeldNumbers[Index].Value : 0.f;
				const ETone Tone = FMath::IsNearlyZero(Change, 0.005f) ? ETone::Normal : (Change > 0.f) == Number.bLessIsBetter ? ETone::Bad : ETone::Good;
				AddLine(RPGClasses::NameResource(Number.Label, Resource), EText::Body, ETone::Dim, Number.Text, Tone);
			}
		}
		NextGap = Gap;
		for (const ERPGWandTrait Trait : Row->Wand.Traits)
		{
			AddWrapped(FString::Printf(TEXT("%s: %s"), RPGWandCraft::GetTraitName(Trait), *RPGClasses::NameResource(RPGWandCraft::GetTraitText(Trait), Resource)), EText::Body, ETone::Accent);
		}
		// What the forge has put into it
		NextGap = Gap;
		for (const FName& Id : { Row->Wand.Grip, Row->Wand.Heart, Row->Wand.GetPiece(1), Row->Wand.GetPiece(2), Row->Wand.GetPiece(3) })
		{
			if (const FRPGTrophyRow* Part = Row->Wand.bInstance ? Data->FindTrophy(Id) : nullptr)
			{
				AddWrapped(FString::Printf(TEXT("%s: %s"), *Part->Name, *Part->Text), EText::Small, ETone::Normal);
			}
		}
	}

	const FRPGItemRow* Worn = bWorn || EquipmentIndex == INDEX_NONE ? nullptr : FindItem(Inventory.GetEquipped(EquipmentIndex));
	if (EquipmentIndex != INDEX_NONE)
	{
		for (const RPGStatText::FLabel& Label : RPGStatText::GetLabels())
		{
			const float Value = Row->Stats.FindRef(Label.Stat);
			const float WornValue = Worn ? Worn->Stats.FindRef(Label.Stat) : 0.f;
			// What is only lost with it stands in the numbers of the window.
			if (FMath::IsNearlyZero(Value))
			{
				continue;
			}
			const float Difference = Value - WornValue;
			const bool bCompare = !bWorn && !FMath::IsNearlyZero(Difference, 0.0005f);
			AddLine(FString::Printf(TEXT("%s %s"), *RPGStatText::FormatValue(Value, Label.bPercent, true), *RPGClasses::NameResource(Label.Name, Resource)), EText::Body, ETone::Normal,
				bCompare ? RPGStatText::FormatValue(Difference, Label.bPercent, true) : FString(), Difference > 0.f ? ETone::Good : ETone::Bad);
			Lines.Last().bDifference = bCompare;
		}
		NextGap = Gap;
		if (Worn)
		{
			AddWrapped(FString::Printf(TEXT("Compared with %s"), *Worn->DisplayName), EText::Small, ETone::Dim);
		}
	}
	if (bWand && Hover.BeltIndex == INDEX_NONE && Inventory.CanUse(*Row))
	{
		if (const FRPGItemRow* Held = FindItem(Inventory.GetBeltWandId(0)))
		{
			NextGap = Gap;
			AddWrapped(FString::Printf(TEXT("Compared with %s"), *RPGClasses::NameResource(Held->DisplayName, Resource)), EText::Small, ETone::Dim);
		}
	}
	if (Row->HealAmount > 0.f)
	{
		AddLine(FString::Printf(TEXT("Restores %d health"), FMath::RoundToInt(Row->HealAmount)), EText::Body, ETone::Normal);
	}
	if (Row->ManaAmount > 0.f)
	{
		AddLine(FString::Printf(TEXT("Restores %d %s"), FMath::RoundToInt(Row->ManaAmount), *FString(RPGClasses::GetResourceName(Resource)).ToLower()), EText::Body, ETone::Normal);
	}
	AddLine(FString::Printf(TEXT("Sells for %d gold"), Row->GoldValue), EText::Small, ETone::Accent);

	float Height = 2.f * Padding - 1.f;
	for (const FLine& Line : Lines)
	{
		Height += Line.Gap + RPGPanelSkin::GetLineHeight(Line.Style);
	}

	const FVector2f Size = Painter.GetSize();
	float X = FMath::FloorToFloat(MousePoint.X + 12.f);
	if (X + TooltipWidth > Size.X - 4.f)
	{
		X = FMath::FloorToFloat(MousePoint.X - TooltipWidth - 8.f);
	}
	const float Y = FMath::FloorToFloat(FMath::Clamp(MousePoint.Y + 6.f, 4.f, FMath::Max(4.f, Size.Y - Height - 4.f)));

	RPGPanelSkin::Tooltip(Painter, X, Y, TooltipWidth, Height, Row->Rarity);
	const float Right = X + TooltipWidth - Padding;
	float LineY = Y + Padding + 1.f;
	for (const FLine& Line : Lines)
	{
		LineY += Line.Gap;
		RPGPanelSkin::Text(Painter, Line.Text, X + Padding, LineY, Line.Style, Line.Color);
		RPGPanelSkin::Text(Painter, Line.RightText, Line.bDifference ? Right - 11.f : Right, LineY, EText::Value, Line.RightTone, ERPGTextAlign::Right);
		if (Line.bDifference)
		{
			RPGPanelSkin::Sign(Painter, Line.RightText.StartsWith(TEXT("-")) ? RPGPanelSkin::ESign::Down : RPGPanelSkin::ESign::Up, Right - 8.f, LineY + 1.f, Line.RightTone);
		}
		LineY += RPGPanelSkin::GetLineHeight(Line.Style);
	}
}
