#include "UI/SRPGInventoryPanel.h"

#include "Core/RPGClasses.h"
#include "Core/RPGKeys.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGStatText.h"
#include "Crafting/RPGWandCraft.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootStyle.h"
#include "UI/Art/RPGItemArt.h"
#include "UI/RPGHUD.h"

// Layout and behaviour only. The look is in Crafting/RPGPanelSkin.cpp.

namespace RPGInventoryPanelPrivate
{
	// Everything is relative to the window, in pixels of the art: the screen is 540 high at 1080p.
	constexpr float WindowWidth = 548.f;
	constexpr float WindowHeight = 354.f;
	constexpr float LeftX = 20.f;
	constexpr float EquipmentTop = 61.f;
	constexpr float EquipmentStep = 42.f;
	constexpr int32 BeltColumns = 3;
	constexpr float BeltTop = 211.f;
	constexpr float BeltCell = RPGPanelSkin::SlotSize;
	constexpr float BeltStep = 58.f;
	constexpr float BeltRowStep = 62.f;
	constexpr int32 BagColumns = 8;
	constexpr float BagLeft = 212.f;
	constexpr float BagTop = 61.f;
	constexpr float BagCell = RPGPanelSkin::CellSize;
	constexpr float BagStep = 40.f;
	constexpr float StatsTop = 273.f;
	constexpr float TooltipWidth = 212.f;
	constexpr float DragDistance = 4.f;
	/** Of the place that a dragged item came from. */
	constexpr float LiftedOpacity = 0.3f;

	const TCHAR* const EquipmentNames[URPGInventoryComponent::EquipmentSlotCount] =
	{
		TEXT("Hat"), TEXT("Robe"), TEXT("Ring")
	};

	FVector2f GetBagCell(int32 Index)
	{
		return FVector2f(BagLeft + (Index % BagColumns) * BagStep, BagTop + (Index / BagColumns) * BagStep);
	}

	FVector2f GetBeltCell(int32 Index)
	{
		return FVector2f(LeftX + (Index % BeltColumns) * BeltStep, BeltTop + (Index / BeltColumns) * BeltRowStep);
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
}

void SRPGInventoryPanel::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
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

SRPGInventoryPanel::FHit SRPGInventoryPanel::HitTest(const FVector2f& Point, const FVector2f& ScreenSize)
{
	using namespace RPGInventoryPanelPrivate;

	FHit Hit;
	const FVector2f Local = Point - RPGPanelSkin::GetWindowOrigin(ScreenSize, WindowWidth, WindowHeight);
	Hit.bInWindow = IsInside(Local, 0.f, 0.f, WindowWidth, WindowHeight);
	if (!Hit.bInWindow)
	{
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
	for (int32 Index = 0; Index < URPGInventoryComponent::EquipmentSlotCount; ++Index)
	{
		if (IsInside(Local, LeftX, EquipmentTop + Index * EquipmentStep, BagCell, BagCell))
		{
			Hit.EquipmentIndex = Index;
			return Hit;
		}
	}
	for (int32 Index = 0; Index < RPGWandBelt::SlotCount; ++Index)
	{
		const FVector2f Cell = GetBeltCell(Index);
		if (IsInside(Local, Cell.X, Cell.Y, BeltCell, BeltCell))
		{
			Hit.BeltIndex = Index;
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

void SRPGInventoryPanel::Click(URPGInventoryComponent& Inventory, const FHit& Hit)
{
	if (Hit.BagIndex != INDEX_NONE)
	{
		Inventory.UseSlot(Hit.BagIndex);
	}
	else if (Hit.EquipmentIndex != INDEX_NONE)
	{
		Inventory.Unequip(Hit.EquipmentIndex);
	}
	else if (Hit.BeltIndex != INDEX_NONE)
	{
		Inventory.TakeOffBelt(Hit.BeltIndex);
	}
	URPGEventSubsystem::PlayCue(&Inventory, TEXT("Click"));
}

SRPGInventoryPanel::FHit SRPGInventoryPanel::HitTestEvent(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent, FVector2f& OutPoint)
{
	const float Scale = RPGPanelSkin::FCanvas::GetDesignScale(MyGeometry);
	OutPoint = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition())) / Scale;
	return HitTest(OutPoint, FVector2f(MyGeometry.GetLocalSize()) / Scale);
}

FReply SRPGInventoryPanel::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FHit Hit = HitTestEvent(MyGeometry, MouseEvent, MousePoint);
	if (!Hit.bInWindow)
	{
		return FReply::Unhandled();
	}

	const ARPGHUD* Hud = HudPtr.Get();
	URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	if (Inventory)
	{
		if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
		{
			PressedItem = GetItemAt(*Inventory, Hit);
			if (!PressedItem.IsNone())
			{
				// A click or the start of a drag. Which one is decided when the button comes up.
				PressedHit = Hit;
				PressPoint = MousePoint;
				return FReply::Handled().CaptureMouse(SharedThis(this));
			}
		}
		else if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton && Hit.BagIndex != INDEX_NONE)
		{
			Inventory->SellSlot(Hit.BagIndex, MouseEvent.IsShiftDown());
		}
	}
	return FReply::Handled();
}

FReply SRPGInventoryPanel::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FHit Hit = HitTestEvent(MyGeometry, MouseEvent, MousePoint);
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || PressedItem.IsNone())
	{
		return Hit.bInWindow ? FReply::Handled() : FReply::Unhandled();
	}

	const ARPGHUD* Hud = HudPtr.Get();
	URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	// The bag may have changed while the button was held.
	if (Inventory && GetItemAt(*Inventory, PressedHit) == PressedItem)
	{
		if (!IsDragging())
		{
			Click(*Inventory, PressedHit);
		}
		else if (Hit.BeltIndex != INDEX_NONE && Inventory->PlaceOnBelt(PressedItem, Hit.BeltIndex))
		{
			URPGEventSubsystem::PlayCue(Inventory, TEXT("ItemPlace"));
		}
		else if (Hit.BeltIndex == INDEX_NONE && PressedHit.BeltIndex != INDEX_NONE && Inventory->TakeOffBelt(PressedHit.BeltIndex))
		{
			URPGEventSubsystem::PlayCue(Inventory, TEXT("ItemPlace"));
		}
	}
	PressedItem = FName();
	return FReply::Handled().ReleaseMouseCapture();
}

void SRPGInventoryPanel::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	SLeafWidget::OnMouseCaptureLost(CaptureLostEvent);
	PressedItem = FName();
}

FReply SRPGInventoryPanel::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Slate sends this instead of the second mouse-down. Unhandled, it would reach the game and fire a wand.
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		// Acting again would swap the item that the first click just put on straight back into the bag.
		return HitTestEvent(MyGeometry, MouseEvent, MousePoint).bInWindow ? FReply::Handled() : FReply::Unhandled();
	}
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGInventoryPanel::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const bool bInWindow = HitTestEvent(MyGeometry, MouseEvent, MousePoint).bInWindow;
	return bInWindow || !PressedItem.IsNone() ? FReply::Handled() : FReply::Unhandled();
}

FReply SRPGInventoryPanel::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return HitTestEvent(MyGeometry, MouseEvent, MousePoint).bInWindow ? FReply::Handled() : FReply::Unhandled();
}

void SRPGInventoryPanel::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	if (PressedItem.IsNone())
	{
		MousePoint = FVector2f(-1000.f, -1000.f);
	}
}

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
	DrawEquipment(Painter, *Inventory, Origin, Hover);
	DrawBelt(Painter, *Inventory, Origin, Hover);
	DrawBag(Painter, *Inventory, Origin, Hover);
	DrawStats(Painter, *Hud, Origin);

	// Made anew each time, because the keys can change.
	const RPGPanelSkin::FHint Hints[] =
	{
		{ TEXT("LMB"), TEXT("Wear, drink or equip") }, { TEXT("Drag"), TEXT("Onto your hand") }, { TEXT("RMB"), TEXT("Sell") },
		{ TEXT("Shift + RMB"), TEXT("Sell all") }, { RPGKeys::GetKeyLabel(ERPGAction::Anvil), TEXT("Merge") },
		{ RPGKeys::GetKeyLabel(ERPGAction::Bag), TEXT("Close") }
	};
	RPGPanelSkin::Hints(Painter, Hints, Origin.X + LeftX, Origin.Y + WindowHeight - 20.f);

	const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr;
	if (Dragged)
	{
		Painter.Raise();
		DrawItem(Painter, *Dragged, MousePoint.X - BagCell * 0.5f, MousePoint.Y - BagCell * 0.5f, BagCell);
	}
	else
	{
		DrawTooltip(Painter, *Inventory, Hover);
	}
	return Painter.GetLayer();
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

void SRPGInventoryPanel::DrawBelt(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	RPGPanelSkin::Text(Painter, TEXT("In your hand"), Origin.X + LeftX, Origin.Y + BeltTop - 16.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	const FRPGItemRow* Dragged = IsDragging() ? FindItem(PressedItem) : nullptr;
	const bool bWandInHand = Dragged && RPGWandCraft::IsWand(*Dragged);
	for (int32 Index = 0; Index < RPGWandBelt::SlotCount; ++Index)
	{
		const FVector2f Cell = Origin + GetBeltCell(Index);
		const FRPGItemRow* Row = FindItem(Inventory.GetBeltWandId(Index));
		const bool bOpen = Inventory.IsBeltSlotOpen(Index);
		RPGPanelSkin::FSlotLook Look = MakeSlotLook(Row, bOpen && Hover.BeltIndex == Index);
		Look.bLocked = !bOpen;
		Look.bTarget = bOpen && bWandInHand;
		RPGPanelSkin::Slot(Painter, Cell.X, Cell.Y, BeltCell, Look);
		if (!bOpen)
		{
			RPGPanelSkin::Text(Painter, FString::Printf(TEXT("Level %d"), RPGWandBelt::GetUnlockLevel(Index)), Cell.X + BeltCell * 0.5f, Cell.Y + 33.f,
				RPGPanelSkin::EText::Small, RPGPanelSkin::ETone::Dim, ERPGTextAlign::Center);
		}
		else if (Row)
		{
			DrawItem(Painter, *Row, Cell.X, Cell.Y, BeltCell, Row == Dragged ? LiftedOpacity : 1.f);
		}
		else
		{
			RPGPanelSkin::EmptyIcon(Painter, Cell.X, Cell.Y, BeltCell, RPGPanelSkin::EEmpty::Wand);
		}
		RPGPanelSkin::KeyPlate(Painter, RPGKeys::GetCapLabel(RPGKeys::GetWeapon(Index)), Cell.X + BeltCell * 0.5f, Cell.Y + BeltCell - 8.f);
	}
}

void SRPGInventoryPanel::DrawEquipment(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGInventoryPanelPrivate;

	const float X = Origin.X + LeftX;
	RPGPanelSkin::Text(Painter, TEXT("Worn"), X, Origin.Y + EquipmentTop - 16.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	for (int32 Index = 0; Index < URPGInventoryComponent::EquipmentSlotCount; ++Index)
	{
		const float Y = Origin.Y + EquipmentTop + Index * EquipmentStep;
		const FRPGItemRow* Row = FindItem(Inventory.GetEquipped(Index));
		RPGPanelSkin::Slot(Painter, X, Y, BagCell, MakeSlotLook(Row, Hover.EquipmentIndex == Index));
		if (Row)
		{
			DrawItem(Painter, *Row, X, Y, BagCell);
		}
		else
		{
			RPGPanelSkin::EmptyIcon(Painter, X, Y, BagCell, static_cast<RPGPanelSkin::EEmpty>(Index));
		}

		// One or two lines beside the middle of the slot.
		const TArray<FString> Lines = RPGPanelSkin::Wrap(Row ? Row->DisplayName : FString::Printf(TEXT("No %s"), *FString(EquipmentNames[Index]).ToLower()),
			RPGPanelSkin::EText::Body, 122.f);
		const int32 Shown = FMath::Min(Lines.Num(), 2);
		for (int32 Line = 0; Line < Shown; ++Line)
		{
			RPGPanelSkin::Text(Painter, Lines[Line], X + BagCell + 9.f, Y + (Shown == 1 ? 14.f : 8.f) + Line * RPGPanelSkin::GetLineHeight(RPGPanelSkin::EText::Body),
				RPGPanelSkin::EText::Body, Row ? RPGPanelSkin::GetRarityColor(Row->Rarity) : RPGPanelSkin::GetToneColor(RPGPanelSkin::ETone::Off));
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
	RPGPanelSkin::Text(Painter, TEXT("Carried"), Origin.X + BagLeft, Origin.Y + BagTop - 16.f, RPGPanelSkin::EText::Heading, RPGPanelSkin::ETone::Dim);
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("%d of %d"), Filled, Slots.Num()), Origin.X + BagLeft + BagColumns * BagStep - 4.f, Origin.Y + BagTop - 16.f,
		RPGPanelSkin::EText::Body, RPGPanelSkin::ETone::Dim, ERPGTextAlign::Right);
}

void SRPGInventoryPanel::DrawStats(RPGPanelSkin::FCanvas& Painter, const ARPGHUD& Hud, const FVector2f& Origin) const
{
	using namespace RPGInventoryPanelPrivate;

	const URPGStatsComponent* Stats = Hud.GetPlayerStats();
	if (!Stats)
	{
		return;
	}
	constexpr int32 PerRow = 5;
	const TArray<RPGStatText::FLabel>& Labels = RPGStatText::GetLabels();
	for (int32 Index = 0; Index < Labels.Num(); ++Index)
	{
		const RPGStatText::FLabel& Label = Labels[Index];
		const float X = Origin.X + BagLeft + (Index % PerRow) * 66.f;
		const float Y = Origin.Y + StatsTop + (Index / PerRow) * 30.f;
		RPGPanelSkin::Text(Painter, RPGStatText::FormatValue(Stats->GetStat(Label.Stat), Label.bPercent, false), X, Y, RPGPanelSkin::EText::Value);
		RPGPanelSkin::Text(Painter, RPGClasses::NameResource(Label.ShortName, Stats->GetResource()), X, Y + 12.f, RPGPanelSkin::EText::Small, RPGPanelSkin::ETone::Dim);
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
		for (const RPGWandCraft::FWandLine& Number : RPGWandCraft::ListNumbers(*Row, *Attack))
		{
			if (Number.Value > 0.f)
			{
				AddLine(RPGClasses::NameResource(Number.Label, Resource), EText::Body, ETone::Dim, Number.Text);
			}
		}
		NextGap = Gap;
		for (const ERPGWandTrait Trait : Row->Wand.Traits)
		{
			AddWrapped(FString::Printf(TEXT("%s: %s"), RPGWandCraft::GetTraitName(Trait), *RPGClasses::NameResource(RPGWandCraft::GetTraitText(Trait), Resource)), EText::Body, ETone::Accent);
		}
	}

	const FRPGItemRow* Worn = bWorn || EquipmentIndex == INDEX_NONE ? nullptr : FindItem(Inventory.GetEquipped(EquipmentIndex));
	if (EquipmentIndex != INDEX_NONE)
	{
		for (const RPGStatText::FLabel& Label : RPGStatText::GetLabels())
		{
			const float Value = Row->Stats.FindRef(Label.Stat);
			const float WornValue = Worn ? Worn->Stats.FindRef(Label.Stat) : 0.f;
			if (FMath::IsNearlyZero(Value) && FMath::IsNearlyZero(WornValue))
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
