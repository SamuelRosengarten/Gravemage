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
#include "UI/Tree/RPGTreeArt.h"

// Tools/UI/mock_altar.py repeats the layout.

namespace RPGInventoryPanelPrivate
{
	/** Right of it is the bag, left of it the niche. */
	constexpr float PageLeft = 404.f;
	/** Where the figure stands, in the middle of the niche. */
	constexpr float FigureX = 208.f;
	constexpr float NicheX = 24.f;
	constexpr float NicheY = 50.f;
	constexpr float NicheMiddle = 216.f;
	constexpr float WornSize = 56.f;
	constexpr int32 WornText = 76;
	constexpr int32 BagColumns = 10;
	constexpr float BagX = 420.f;
	constexpr float BagY = 90.f;
	constexpr float BagCell = 46.f;
	constexpr float BagStepX = 51.f;
	constexpr float BagStepY = 50.f;
	constexpr float BagRight = 926.f;
	constexpr float SlipX = 416.f;
	constexpr float SlipWidth = 322.f;
	/** It grows upwards when there is much to say. */
	constexpr float SlipBottom = 508.f;
	constexpr float SlipHeight = 216.f;
	constexpr float StatsX = 746.f;
	constexpr float StatsY = 296.f;
	constexpr float StatsWidth = 180.f;
	constexpr float StatsHeight = 208.f;
	constexpr float StatsStep = 16.4f;
	constexpr float DragDistance = 4.f;
	/** What is being dragged stays behind as a shadow. */
	constexpr float LiftedOpacity = 0.3f;
	/** Degrees for each unit and for each notch of the wheel. */
	constexpr float SpinSpeed = 0.9f;
	constexpr float SpinNotch = 30.f;
	/** Of the figure, for letting go of something without aiming. */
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

	/** The numbers of the hero in three groups: what keeps them alive, what strikes, and what moves. */
	struct FNumber
	{
		ERPGStat Stat;
		const TCHAR* Name;
		/** A new group begins here. */
		bool bFirst;
	};
	const FNumber Numbers[] =
	{
		{ ERPGStat::MaxHealth, TEXT("Health"), false }, { ERPGStat::MaxMana, TEXT("Mana"), false }, { ERPGStat::ManaRegen, TEXT("Regeneration"), false },
		{ ERPGStat::Armor, TEXT("Armor"), false },
		{ ERPGStat::SpellPower, TEXT("Power"), true }, { ERPGStat::CritChance, TEXT("Critical"), false }, { ERPGStat::CritDamage, TEXT("Critical harm"), false },
		{ ERPGStat::CooldownReduction, TEXT("Haste"), false },
		{ ERPGStat::MoveSpeed, TEXT("Speed"), true }, { ERPGStat::Luck, TEXT("Luck"), false }
	};

	FVector2f GetBagCell(int32 Index)
	{
		return FVector2f(BagX + (Index % BagColumns) * BagStepX, BagY + (Index / BagColumns) * BagStepY);
	}

	/** Hat, robe, ring and then the weapon, around the body where they are worn. */
	FVector2f GetWornCell(int32 Place)
	{
		static const FVector2f Cells[URPGWardrobeComponent::PlaceCount] = { FVector2f(318.f, 126.f), FVector2f(318.f, 224.f), FVector2f(318.f, 322.f), FVector2f(48.f, 300.f) };
		return Cells[FMath::Clamp(Place, 0, URPGWardrobeComponent::PlaceCount - 1)];
	}

	bool IsInside(const FVector2f& Point, const FVector2f& Corner, float Size)
	{
		return Point.X >= Corner.X && Point.X < Corner.X + Size && Point.Y >= Corner.Y && Point.Y < Corner.Y + Size;
	}

	TOptional<ERPGRarity> GetWorth(const FRPGItemRow* Row)
	{
		return Row ? TOptional<ERPGRarity>(Row->Rarity) : TOptional<ERPGRarity>();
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
			const FVector2f At = RPGAltar::FromField(Geometry, Point);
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

bool SRPGInventoryPanel::GetBodyArea(int32 Place, FVector2f& OutMiddle, FVector2f& OutHalf) const
{
	const URPGWardrobeComponent* Figure = GetFigure();
	FVector2f Share;
	if (!Figure || Place < 0 || Place >= URPGWardrobeComponent::PlaceCount || !Figure->GetPlace(Place, Share))
	{
		return false;
	}
	OutMiddle = RPGAltar::ShareToField(Share, LastScreen);
	OutHalf = FVector2f(RPGInventoryPanelPrivate::BodyPlaces[Place].HalfWidth, RPGInventoryPanelPrivate::BodyPlaces[Place].HalfHeight) * static_cast<float>(RPGAltar::Height);
	return true;
}

void SRPGInventoryPanel::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	using namespace RPGInventoryPanelPrivate;
	SLeafWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	LastScreen = FRPGArtPainter::GetArtSize(AllottedGeometry);
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	URPGWardrobeComponent* Figure = Hud ? URPGWardrobeComponent::Find(Hud->GetOwningPawn()) : nullptr;
	if (!Inventory || !Figure)
	{
		return;
	}
	// The figure stands in the middle between the left edge and the number it is given.
	const float Fit = RPGAltar::GetFit(LastScreen);
	const FVector2f Screen(LastScreen);
	const FVector2f Corner = (Screen - FVector2f(static_cast<float>(RPGAltar::Width), static_cast<float>(RPGAltar::Height)) * Fit) * 0.5f;
	URPGWardrobeComponent::Arrange(Hud->GetOwningPawn(), 2.f * (Corner.X + FigureX * Fit), Screen, MousePoint.X > -500.f ? Corner + MousePoint * Fit : MousePoint);

	const FHit Hover = HitTest(MousePoint);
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

SRPGInventoryPanel::FHit SRPGInventoryPanel::HitTest(const FVector2f& Point) const
{
	using namespace RPGInventoryPanelPrivate;

	FHit Hit;
	const auto SetPlace = [&Hit](int32 Place)
	{
		(Place == URPGWardrobeComponent::Weapon ? Hit.BeltIndex : Hit.EquipmentIndex) = Place == URPGWardrobeComponent::Weapon ? 0 : Place;
	};
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		if (IsInside(Point, GetWornCell(Place), WornSize))
		{
			Hit.bInWindow = true;
			SetPlace(Place);
			return Hit;
		}
	}
	Hit.bInWindow = Point.X >= PageLeft || (Point.X > -500.f && Point.Y < RPGAltar::Top);
	if (!Hit.bInWindow)
	{
		// Small places first, because they lie in front of the large ones.
		FVector2f Middle, Half;
		for (const int32 Place : { URPGWardrobeComponent::Ring, URPGWardrobeComponent::Weapon, URPGWardrobeComponent::Hat, URPGWardrobeComponent::Robe })
		{
			if (GetBodyArea(Place, Middle, Half) && FMath::Abs(Point.X - Middle.X) < Half.X && FMath::Abs(Point.Y - Middle.Y) < Half.Y)
			{
				Hit.bOnBody = true;
				SetPlace(Place);
				return Hit;
			}
		}
		Hit.bOnBody = GetFigure() && Point.X > 0.f && FMath::Abs(Point.X - FigureX) < BodyHalfWidth;
		return Hit;
	}
	for (int32 Index = 0; Index < URPGInventoryComponent::SlotCount; ++Index)
	{
		if (IsInside(Point, GetBagCell(Index), BagCell))
		{
			Hit.BagIndex = Index;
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
	if (Name == TEXT("Away"))
	{
		OutPoint = FVector2f(0.5f * (PageLeft + BagRight), BagY - 12.f);
		return true;
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		const TCHAR* Slot = Place < URPGInventoryComponent::EquipmentSlotCount ? EquipmentNames[Place] : TEXT("Weapon");
		FVector2f Half;
		if (Name == BodyPlaces[Place].Name)
		{
			return GetBodyArea(Place, OutPoint, Half);
		}
		if (Name == Slot)
		{
			OutPoint = GetWornCell(Place) + FVector2f(WornSize * 0.5f);
			return true;
		}
	}
	const ARPGHUD* Hud = HudPtr.Get();
	const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	const int32 Index = Name.IsNumeric() ? FCString::Atoi(*Name) : Inventory ? Inventory->GetSlots().IndexOfByPredicate([&Name](const FRPGItemStack& Stack)
	{
		return !Stack.IsEmpty() && Stack.ItemId.ToString() == Name;
	}) : INDEX_NONE;
	OutPoint = GetBagCell(FMath::Max(0, Index)) + FVector2f(BagCell * 0.5f);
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
	OutPoint = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	LastScreen = FRPGArtPainter::GetArtSize(MyGeometry);
	bKeys = false;
	return HitTest(OutPoint);
}

FReply SRPGInventoryPanel::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FHit Hit = HitTestEvent(MyGeometry, MouseEvent, MousePoint);
	if (const TOptional<ERPGWing> Wing = RPGAltar::FindGable(MousePoint); Wing.IsSet())
	{
		URPGShellComponent::Turn(HudPtr.Get(), Wing.GetValue());
		return FReply::Handled();
	}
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
	if (!bKeys)
	{
		// From the slot under the mouse, or else the first one of the bag.
		const FHit Hit = HitTest(MousePoint);
		bKeys = true;
		if (!Hit.bInWindow || !Hit.IsPlace())
		{
			MousePoint = GetBagCell(0) + FVector2f(BagCell * 0.5f);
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
		Try(GetBagCell(Index) + FVector2f(BagCell * 0.5f));
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		Try(GetWornCell(Place) + FVector2f(WornSize * 0.5f));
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
	const FHit Hit = HitTest(MousePoint);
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

	RPGLetters::FKeepScale KeepScale;
	RPGAltar::FView View;
	View.Wing = ERPGWing::Character;
	View.Age = RPGAltar::Touch();
	View.bPad = Hud->GetShell() && Hud->GetShell()->IsUsingGamepad();
	View.Hints = GetHints();
	if (const TOptional<ERPGWing> Wing = RPGAltar::FindGable(MousePoint); Wing.IsSet())
	{
		View.Hovered = static_cast<int32>(Wing.GetValue());
	}
	const float Open = RPGAltar::GetOpening(View.Age);
	const FHit Hover = HitTest(MousePoint);

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	Painter.SetResource(RPGClasses::GetResource(Hud->GetOwningPawn()));
	Painter.SetOpacity(Open);
	// The world goes on behind the niche, and nowhere else.
	const FIntPoint Screen = Painter.GetSize();
	const float Fit = RPGAltar::GetFit(Screen);
	const float Left = (Screen.X - RPGAltar::Width * Fit) * 0.5f;
	Painter.Rect(0.f, 0.f, Left, static_cast<float>(Screen.Y), RPGArtColor::Shadow);
	Painter.Rect(Left + PageLeft * Fit, 0.f, Screen.X - Left - PageLeft * Fit, static_cast<float>(Screen.Y), RPGArtColor::Shadow);
	Painter.Center(RPGAltar::Width, RPGAltar::Height);

	RPGAltar::Shade(Painter, PageLeft - 16.f, 30.f, 34.f, 500.f, 0.9f);
	RPGAltar::Boards(Painter, PageLeft, static_cast<float>(RPGAltar::Top), RPGAltar::Width - RPGAltar::Side - PageLeft, static_cast<float>(RPGAltar::Foot - RPGAltar::Top));
	RPGAltar::Arch(Painter, NicheX, NicheY, View.Age);
	DrawWorn(Painter, *Hud, *Inventory, Hover, View.Age);

	Painter.Text(TEXT("Bag of Regrettable Things"), BagX, 65.f, ERPGPixelFont::Title, RPGArtColor::Title);
	const FString Gold = FString::FormatAsNumber(Inventory->GetGold());
	Painter.Text(Gold, BagRight, 71.f, ERPGPixelFont::Name, RPGArtColor::Gold, ERPGTextAlign::Right);
	Painter.Text(TEXT("gold"), BagRight - 6.f - FRPGArtPainter::MeasureText(Gold, ERPGPixelFont::Name), 72.f, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Right);
	DrawBag(Painter, *Inventory, Hover);
	DrawStats(Painter, *Hud, *Inventory, Hover);
	DrawSlip(Painter, *Inventory, Hover);

	Painter.SetOpacity(1.f);
	RPGAltar::Frame(Painter, View);

	if (const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr)
	{
		DrawTarget(Painter, Hover);
		DrawItem(Painter, *Dragged, MousePoint.X - BagCell * 0.5f, MousePoint.Y - BagCell * 0.5f, BagCell);
	}
	return Painter.GetLayer();
}

TArray<RPGAltar::FHint> SRPGInventoryPanel::GetHints() const
{
	const ARPGHUD* Hud = HudPtr.Get();
	// Made anew each time, because the keys can change.
	if (Hud && Hud->GetShell() && Hud->GetShell()->IsUsingGamepad())
	{
		return { { TEXT("PadA"), TEXT("Wear or drink") }, { TEXT("PadX"), TEXT("Sell") }, { TEXT("PadB"), TEXT("Close") } };
	}
	return
	{
		{ TEXT("LMB"), TEXT("Wear, or drag onto yourself") }, { TEXT("Del"), TEXT("Sell") }, { RPGKeys::GetCapLabel(ERPGAction::Anvil), TEXT("Forge") },
		{ RPGKeys::GetCapLabel(ERPGAction::Bag), TEXT("Close") }
	};
}

void SRPGInventoryPanel::DrawItem(FRPGArtPainter& Painter, const FRPGItemRow& Row, float X, float Y, float Size, float Opacity) const
{
	const FLinearColor Tint(1.f, 1.f, 1.f, Opacity);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(HudPtr.Get());
	const float Inset = RPGAltar::GetSlotInset(Size);
	if (!Data || !RPGWandCraft::IsWand(Row))
	{
		Painter.ItemIcon(Row, X + Inset, Y + Inset, Size - 2.f * Inset, Tint);
		return;
	}
	const FRPGSpellRow* Attack = Data->FindSpell(Row.Wand.SpellId);
	RPGItemArt::DrawWand(Painter, RPGItemArt::GetWandLook(*Data, Row, Attack), X + Inset * 0.8f, Y + Inset * 0.8f, Size - 1.6f * Inset, Tint);
	if (Attack)
	{
		Painter.SpellIcon(*Attack, X + 2.f, Y + 2.f, FMath::Clamp(Size * 0.27f, 13.f, 20.f), Tint);
	}
}

void SRPGInventoryPanel::DrawWorn(FRPGArtPainter& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FHit& Hover, float Time) const
{
	using namespace RPGInventoryPanelPrivate;
	static const TCHAR* const Ghosts[URPGWardrobeComponent::PlaceCount] = { TEXT("ghost_Hat"), TEXT("ghost_Robe"), TEXT("ghost_Ring"), TEXT("ghost_Wand") };

	const ERPGResource Resource = RPGClasses::GetResource(Hud.GetOwningPawn());
	const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr;
	const FRPGItemRow* Rows[URPGWardrobeComponent::PlaceCount];
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		Rows[Place] = FindItem(Place == URPGWardrobeComponent::Weapon ? Inventory.GetBeltWandId(0) : Inventory.GetEquipped(Place));
		// Threads first, so that every slot lies over them. Each ends at the near side of what it points to.
		FVector2f Middle, Half;
		if (GetBodyArea(Place, Middle, Half))
		{
			const FVector2f Cell = GetWornCell(Place);
			const bool bRight = Cell.X > FigureX;
			const FVector2f From(bRight ? Cell.X : Cell.X + WornSize, Cell.Y + WornSize * 0.5f);
			const float Reach = FMath::Min(Half.X * 0.6f, FMath::Abs(From.X - Middle.X) - 8.f);
			RPGAltar::Tie(Painter, From, Middle + FVector2f(bRight ? Reach : -Reach, 0.f), Rows[Place] ? 0.75f : 0.35f);
		}
	}
	for (int32 Place = 0; Place < URPGWardrobeComponent::PlaceCount; ++Place)
	{
		const bool bHand = Place == URPGWardrobeComponent::Weapon;
		const FVector2f Cell = GetWornCell(Place);
		const FRPGItemRow* Row = Rows[Place];
		const bool bHovered = bHand ? Hover.BeltIndex == 0 : Hover.EquipmentIndex == Place;
		const bool bTarget = Dragged && PressedHit.BagIndex != INDEX_NONE && GetBodyPlace(*Dragged) == Place && (!bHand || Inventory.CanUse(*Dragged));
		RPGAltar::Slot(Painter, Cell.X, Cell.Y, WornSize, GetWorth(Row), bTarget ? RPGAltar::EClaws::Chosen : bHovered ? RPGAltar::EClaws::Hover : RPGAltar::EClaws::None);
		if (Row)
		{
			DrawItem(Painter, *Row, Cell.X, Cell.Y, WornSize, Row == Dragged ? LiftedOpacity : 1.f);
		}
		else
		{
			Painter.CarvedCentered(Ghosts[Place], Cell.X + WornSize * 0.5f, Cell.Y + WornSize * 0.5f, 1.f, FLinearColor(1.f, 1.f, 1.f, 0.8f));
		}

		const FString Name = Row ? RPGClasses::NameResource(Row->DisplayName, Resource)
			: bHand ? FString(TEXT("Bare hands")) : FString::Printf(TEXT("No %s"), *FString(EquipmentNames[Place]).ToLower());
		const TArray<FString> Lines = FRPGArtPainter::WrapText(Name, WornText);
		for (int32 Line = 0; Line < FMath::Min(Lines.Num(), 3); ++Line)
		{
			Painter.Text(Lines[Line], Cell.X + WornSize * 0.5f, Cell.Y + WornSize + 6.f + Line * 12.f, ERPGPixelFont::Text,
				Row ? RPGArtColor::Rarity(Row->Rarity) : RPGArtColor::Disabled, ERPGTextAlign::Center);
		}
	}

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	const IRPGProgressSource* Progress = Hud.GetProgressSource();
	const IRPGClassSource* Source = Cast<IRPGClassSource>(RPGTreeArt::FindClassSource(Hud.GetWorld()));
	const FRPGClassRow* Class = Data && Source ? Data->FindClass(Source->GetClassId()) : nullptr;
	RPGAltar::Soot(Painter, NicheMiddle, 482.f, 250.f);
	if (Class)
	{
		Painter.Text(Class->DisplayName, NicheMiddle, 474.f, ERPGPixelFont::Title, RPGArtColor::Cream, ERPGTextAlign::Center);
	}
	if (Progress)
	{
		Painter.Text(FString::Printf(TEXT("Level %d"), Progress->GetProgress().Level), NicheMiddle, 497.f, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
	}
}

void SRPGInventoryPanel::DrawBag(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const TArray<FRPGItemStack>& Slots = Inventory.GetSlots();
	for (int32 Index = 0; Index < Slots.Num(); ++Index)
	{
		const FVector2f Cell = GetBagCell(Index);
		const FRPGItemRow* Row = Slots[Index].IsEmpty() ? nullptr : FindItem(Slots[Index].ItemId);
		RPGAltar::Slot(Painter, Cell.X, Cell.Y, BagCell, GetWorth(Row), Hover.BagIndex == Index ? RPGAltar::EClaws::Hover : RPGAltar::EClaws::None);
		if (!Row)
		{
			continue;
		}
		const bool bLifted = IsDragging() && PressedHit.BagIndex == Index;
		DrawItem(Painter, *Row, Cell.X, Cell.Y, BagCell, bLifted ? LiftedOpacity : 1.f);
		if (Slots[Index].Count > 1)
		{
			Painter.Text(FString::FromInt(Slots[Index].Count), Cell.X + BagCell - 7.f, Cell.Y + BagCell - 16.f, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Right);
		}
	}
}

void SRPGInventoryPanel::DrawStats(FRPGArtPainter& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const URPGStatsComponent* Stats = Hud.GetPlayerStats();
	if (!Stats)
	{
		return;
	}
	// What would change with the thing under the hand, or in it. For something worn: what is lost without it.
	const FRPGItemRow* Row = FindItem(IsDragging() ? PressedItem : GetItemAt(Inventory, Hover));
	const int32 Place = Row ? URPGInventoryComponent::GetEquipmentIndex(Row->Type) : INDEX_NONE;
	const bool bClothes = Place >= 0 && Place < URPGInventoryComponent::EquipmentSlotCount;
	const FRPGItemRow* Worn = bClothes ? FindItem(Inventory.GetEquipped(Place)) : nullptr;
	const bool bOwn = Row && Row == Worn;

	RPGAltar::Page(Painter, StatsX, StatsY, StatsWidth, StatsHeight);
	float Y = StatsY + 15.f;
	for (const FNumber& Number : Numbers)
	{
		const RPGStatText::FLabel* Label = RPGStatText::Find(Number.Stat);
		if (!Label)
		{
			continue;
		}
		if (Number.bFirst)
		{
			RPGAltar::Divide(Painter, StatsX + StatsWidth * 0.5f, Y + 1.f, 140.f);
			Y += 11.f;
		}
		const float Change = !bClothes ? 0.f : bOwn ? -Row->Stats.FindRef(Number.Stat) : Row->Stats.FindRef(Number.Stat) - (Worn ? Worn->Stats.FindRef(Number.Stat) : 0.f);
		Painter.Text(RPGClasses::NameResource(Number.Name, Stats->GetResource()), StatsX + 16.f, Y, ERPGPixelFont::Text, RPGArtColor::Muted);
		Painter.Text(RPGStatText::FormatValue(Stats->GetStat(Number.Stat), Label->bPercent, false), StatsX + 126.f, Y, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Right);
		if (!FMath::IsNearlyZero(Change, 0.0005f))
		{
			Painter.Text(RPGStatText::FormatValue(Change, Label->bPercent, true), StatsX + StatsWidth - 16.f, Y, ERPGPixelFont::Bold,
				Change > 0.f ? RPGArtColor::Green : RPGArtColor::Red, ERPGTextAlign::Right);
		}
		Y += StatsStep;
	}
}

void SRPGInventoryPanel::DrawTarget(FRPGArtPainter& Painter, const FHit& Hover) const
{
	const FRPGItemRow* Dragged = FindItem(PressedItem);
	const int32 Place = Dragged && PressedHit.BagIndex != INDEX_NONE ? GetBodyPlace(*Dragged) : INDEX_NONE;
	FVector2f Middle, Half;
	if (!GetBodyArea(Place, Middle, Half))
	{
		return;
	}
	// The claws close in when it can be let go.
	const bool bReady = Hover.bOnBody;
	RPGAltar::Claws(Painter, Middle.X, Middle.Y, FMath::Max(Half.X, Half.Y) + (bReady ? 0.f : 5.f), bReady ? RPGAltar::EClaws::Chosen : RPGAltar::EClaws::Hover, bReady ? 1.f : 0.6f);
	Painter.Text(RPGInventoryPanelPrivate::BodyPlaces[Place].Name, Middle.X, Middle.Y + FMath::Max(Half.X, Half.Y) + 9.f, ERPGPixelFont::Bold,
		bReady ? RPGArtColor::Gold : RPGArtColor::Cream, ERPGTextAlign::Center);
}

void SRPGInventoryPanel::DrawSlip(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	// With nothing under the hand it tells about what is in it.
	const FName Under = IsDragging() ? PressedItem : GetItemAt(Inventory, Hover);
	const FName InHand = Inventory.GetBeltWandId(0);
	const FRPGItemRow* Row = FindItem(Under.IsNone() ? InHand : Under);
	if (!Row)
	{
		RPGAltar::Slip(Painter, SlipX, SlipBottom - SlipHeight, SlipWidth, SlipHeight);
		Painter.Ink(TEXT("Nothing lies under your hand."), SlipX + SlipWidth * 0.5f, SlipBottom - SlipHeight * 0.5f - 4.f, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Center);
		return;
	}

	struct FWords
	{
		FString Text;
		ERPGPixelFont Font = ERPGPixelFont::Text;
		FLinearColor Color = RPGInk::Black;
		/** Room above, where something new begins. */
		float Gap = 0.f;
	};
	/** One number: of what is worn, of this, and the difference. */
	struct FFact
	{
		FString Name;
		FString Now;
		FString This;
		FString Change;
		/** Above 0 is better, below is worse. */
		int32 Better = 0;
	};
	TArray<FWords> Beside;
	TArray<FFact> Facts;
	TArray<FWords> Below;

	const ERPGResource Resource = RPGClasses::GetResource(HudPtr.IsValid() ? HudPtr->GetOwningPawn() : nullptr);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(HudPtr.Get());
	const bool bWand = RPGWandCraft::IsWand(*Row);
	const int32 EquipmentIndex = bWand ? INDEX_NONE : URPGInventoryComponent::GetEquipmentIndex(Row->Type);
	const TCHAR* TypeName = bWand ? RPGClasses::GetWeaponNoun(Row->Wand.Family) : EquipmentIndex >= 0 && EquipmentIndex < URPGInventoryComponent::EquipmentSlotCount ? EquipmentNames[EquipmentIndex]
		: Row->Type == ERPGItemType::Potion ? TEXT("Potion") : TEXT("Material");
	Beside.Add({ RPGClasses::NameResource(Row->Description, Resource) });

	const FRPGSpellRow* Attack = Data && bWand ? Data->FindSpell(Row->Wand.SpellId) : nullptr;
	FString NowName = TEXT("worn");
	if (Attack)
	{
		NowName = TEXT("in hand");
		Beside.Add({ Attack->DisplayName, ERPGPixelFont::Bold, RPGInk::Black, 5.f });
		Beside.Add({ Attack->Description });
		if (!Attack->TwistText.IsEmpty())
		{
			Beside.Add({ Attack->TwistText, ERPGPixelFont::Text, RPGInk::Gold });
		}
		const FRPGItemRow* Held = Row->Id != InHand && Inventory.CanUse(*Row) ? FindItem(InHand) : nullptr;
		const FRPGSpellRow* HeldAttack = Held ? Data->FindSpell(Held->Wand.SpellId) : nullptr;
		const TArray<RPGWandCraft::FWandLine> HeldNumbers = HeldAttack ? RPGWandCraft::ListNumbers(*Held, *HeldAttack) : TArray<RPGWandCraft::FWandLine>();
		const TArray<RPGWandCraft::FWandLine> Own = RPGWandCraft::ListNumbers(*Row, *Attack);
		for (int32 Index = 0; Index < Own.Num(); ++Index)
		{
			const RPGWandCraft::FWandLine& Number = Own[Index];
			const bool bBoth = HeldNumbers.IsValidIndex(Index);
			if (Number.Value <= 0.f && (!bBoth || HeldNumbers[Index].Value <= 0.f))
			{
				continue;
			}
			const float Change = bBoth ? Number.Value - HeldNumbers[Index].Value : 0.f;
			FFact& Fact = Facts.AddDefaulted_GetRef();
			Fact.Name = RPGClasses::NameResource(Number.Label, Resource);
			Fact.Now = bBoth ? HeldNumbers[Index].Text : FString();
			Fact.This = Number.Text;
			Fact.Better = FMath::IsNearlyZero(Change, 0.005f) ? 0 : (Change > 0.f) == Number.bLessIsBetter ? -1 : 1;
		}
		for (const ERPGWandTrait Trait : Row->Wand.Traits)
		{
			Below.Add({ FString::Printf(TEXT("%s: %s"), RPGWandCraft::GetTraitName(Trait), *RPGClasses::NameResource(RPGWandCraft::GetTraitText(Trait), Resource)), ERPGPixelFont::Text, RPGInk::Gold, 2.f });
		}
		// What the forge has put into it
		for (const FName& Id : { Row->Wand.Grip, Row->Wand.Heart, Row->Wand.GetPiece(1), Row->Wand.GetPiece(2), Row->Wand.GetPiece(3) })
		{
			if (const FRPGTrophyRow* Part = Row->Wand.bInstance ? Data->FindTrophy(Id) : nullptr)
			{
				Below.Add({ FString::Printf(TEXT("%s: %s"), *Part->Name, *Part->Text), ERPGPixelFont::Text, RPGInk::Black, 2.f });
			}
		}
	}
	if (EquipmentIndex >= 0 && EquipmentIndex < URPGInventoryComponent::EquipmentSlotCount)
	{
		const FRPGItemRow* Worn = FindItem(Inventory.GetEquipped(EquipmentIndex));
		const bool bOwn = Worn == Row;
		for (const RPGStatText::FLabel& Label : RPGStatText::GetLabels())
		{
			const float Value = Row->Stats.FindRef(Label.Stat);
			const float WornValue = Worn && !bOwn ? Worn->Stats.FindRef(Label.Stat) : 0.f;
			if (FMath::IsNearlyZero(Value) && FMath::IsNearlyZero(WornValue))
			{
				continue;
			}
			const float Change = bOwn ? 0.f : Value - WornValue;
			const bool bSame = FMath::IsNearlyZero(Change, 0.0005f);
			FFact& Fact = Facts.AddDefaulted_GetRef();
			Fact.Name = RPGClasses::NameResource(Label.Name, Resource);
			Fact.Now = bOwn ? FString() : RPGStatText::FormatValue(WornValue, Label.bPercent, false);
			Fact.This = RPGStatText::FormatValue(Value, Label.bPercent, false);
			Fact.Change = bSame ? FString() : RPGStatText::FormatValue(Change, Label.bPercent, true);
			Fact.Better = bSame ? 0 : Change > 0.f ? 1 : -1;
		}
	}
	if (Row->HealAmount > 0.f)
	{
		Below.Add({ FString::Printf(TEXT("Restores %d health"), FMath::RoundToInt(Row->HealAmount)), ERPGPixelFont::Bold });
	}
	if (Row->ManaAmount > 0.f)
	{
		Below.Add({ FString::Printf(TEXT("Restores %d %s"), FMath::RoundToInt(Row->ManaAmount), *FString(RPGClasses::GetResourceName(Resource)).ToLower()), ERPGPixelFont::Bold });
	}

	// Once to measure, once to draw.
	const float Left = SlipX + 24.f;
	const float Right = SlipX + SlipWidth - 26.f;
	const float NowX = SlipX + 190.f;
	const float ThisX = SlipX + 240.f;
	// A weapon has more to say than to show.
	const float Picture = bWand ? 56.f : 78.f;
	const float WordsX = SlipX + 20.f + Picture + 14.f;
	const int32 WordsWidth = FMath::FloorToInt32(Right - WordsX);
	const FString Name = RPGClasses::NameResource(Row->DisplayName, Resource);
	// Long names in the smaller letters, so that they stay on one line.
	const bool bLong = FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Title) > WordsWidth - 22;
	const auto Lay = [&](float Top, bool bDraw) -> float
	{
		float Y = Top + 24.f;
		const auto Write = [&](const FWords& Words, float X, int32 Width)
		{
			Y += Words.Gap;
			if (bDraw)
			{
				Painter.InkParagraph(Words.Text, X, Y, Width, Words.Font, Words.Color);
			}
			Y += FRPGArtPainter::WrapText(Words.Text, Width, Words.Font).Num() * FRPGArtPainter::GetLineHeight(Words.Font);
		};
		if (bDraw)
		{
			RPGAltar::Slot(Painter, SlipX + 20.f, Y, Picture, Row->Rarity);
			DrawItem(Painter, *Row, SlipX + 20.f, Y, Picture);
		}
		const float PictureEnd = Y + Picture + 8.f;
		Write({ Name, bLong ? ERPGPixelFont::Name : ERPGPixelFont::Title, RPGInk::Rarity(Row->Rarity) }, WordsX, WordsWidth - 20);
		Y -= bLong ? 2.f : 4.f;
		Write({ FString::Printf(TEXT("%s %s"), RPGLootStyle::RarityName(Row->Rarity), *FString(TypeName).ToLower()), ERPGPixelFont::Text, RPGInk::Pale }, WordsX, WordsWidth);
		for (const FWords& Words : Beside)
		{
			Write(Words, WordsX, WordsWidth);
		}
		Y = FMath::Max(Y + 4.f, PictureEnd);
		if (Facts.Num() > 0)
		{
			if (bDraw)
			{
				if (Facts.ContainsByPredicate([](const FFact& Fact) { return !Fact.Now.IsEmpty(); }))
				{
					Painter.Ink(NowName, NowX, Y, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Right);
					Painter.Ink(TEXT("this"), ThisX, Y, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Right);
				}
				RPGAltar::InkLine(Painter, Left, Y + 12.f, Right - Left);
			}
			Y += 17.f;
			for (const FFact& Fact : Facts)
			{
				if (bDraw)
				{
					const FLinearColor Judged = Fact.Better > 0 ? RPGInk::Good : Fact.Better < 0 ? RPGInk::Bad : RPGInk::Black;
					Painter.Ink(Fact.Name, Left, Y, ERPGPixelFont::Text, RPGInk::Black);
					Painter.Ink(Fact.Now, NowX, Y, ERPGPixelFont::Bold, RPGInk::Pale, ERPGTextAlign::Right);
					Painter.Ink(Fact.This, ThisX, Y, ERPGPixelFont::Bold, Fact.Change.IsEmpty() ? Judged : RPGInk::Black, ERPGTextAlign::Right);
					Painter.Ink(Fact.Change, Right, Y, ERPGPixelFont::Bold, Judged, ERPGTextAlign::Right);
					if (Fact.Better != 0)
					{
						// Told by the shape as well, for whoever cannot tell the colours apart.
						const float SignX = Fact.Change.IsEmpty() ? ThisX + 6.f : Right - FRPGArtPainter::MeasureText(Fact.Change, ERPGPixelFont::Bold) - 13.f;
						Painter.Carved(Fact.Better > 0 ? TEXT("up") : TEXT("down"), SignX, Y + 1.5f, 1.f, Judged);
					}
				}
				Y += 15.f;
			}
		}
		for (const FWords& Words : Below)
		{
			Write(Words, Left, FMath::FloorToInt32(Right - Left));
		}
		return Y + 26.f;
	};
	const float Needed = FMath::Clamp(Lay(0.f, false), SlipHeight, SlipBottom - RPGAltar::Top - 8.f);
	const float Top = SlipBottom - Needed;
	RPGAltar::Slip(Painter, SlipX, Top, SlipWidth, Needed);
	Lay(Top, true);
	if (Row->GoldValue > 0)
	{
		Painter.Ink(FString::Printf(TEXT("Sells for %d gold"), Row->GoldValue), Left, SlipBottom - 25.f, ERPGPixelFont::Text, RPGInk::Pale);
	}
	RPGAltar::Seal(Painter, SlipX + SlipWidth - 18.f, Top + 14.f, Row->Rarity);
}
