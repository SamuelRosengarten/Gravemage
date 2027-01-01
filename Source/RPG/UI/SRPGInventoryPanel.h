#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Crafting/RPGPanelSkin.h"
#include "InputCoreTypes.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class IInputProcessor;
class URPGInventoryComponent;
class URPGWardrobeComponent;

/**
 * The bag: what is worn, everything carried and the numbers of the player. It stands on the right. On the left is the player, as
 * URPGWardrobeComponent shows them, and things are dragged onto the body and off it.
 *
 * While the figure is there, the whole screen belongs to the bag. Otherwise, as in a fight, only the window itself handles the mouse:
 * other events stay unhandled and bubble up to the game viewport. Arrows, Enter and Delete do the same as the mouse, and so does a gamepad.
 */
class SRPGInventoryPanel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGInventoryPanel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	virtual ~SRPGInventoryPanel() override;

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override;
	/** Tells the figure where to stand, where to look and what lights up. */
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;

	/** Arrows, Enter, Delete and the buttons of a gamepad, before the game hears them. True when used. */
	bool HandleKey(const FKey& Key, bool bShift);
	/** For test scripts: the middle of a slot or of a place on the body, in units of the screen. Names as in rpg.BagMouse. */
	bool FindPoint(const FString& Name, FVector2f& OutPoint) const;

private:
	/** What is under a point. At most one index is set. */
	struct FHit
	{
		bool bInWindow = false;
		/** On the figure, and not in the window. The indices then name what is worn there. */
		bool bOnBody = false;
		int32 BagIndex = INDEX_NONE;
		int32 EquipmentIndex = INDEX_NONE;
		int32 BeltIndex = INDEX_NONE;

		bool IsPlace() const { return BagIndex != INDEX_NONE || EquipmentIndex != INDEX_NONE || BeltIndex != INDEX_NONE; }
	};

	const URPGWardrobeComponent* GetFigure() const;
	/** Point and ScreenSize are in units of the canvas. */
	FHit HitTest(const FVector2f& Point, const FVector2f& ScreenSize) const;
	FHit HitTestEvent(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent, FVector2f& OutPoint);
	/** The frame of a place on the body, around its middle. False while the figure is not there. */
	bool GetBodyArea(int32 Place, const FVector2f& ScreenSize, FVector2f& OutMiddle, FVector2f& OutHalf) const;
	/** Where an item goes on the body, or INDEX_NONE. */
	static int32 GetBodyPlace(const FRPGItemRow& Row);

	/** The item there, or NAME_None. */
	static FName GetItemAt(const URPGInventoryComponent& Inventory, const FHit& Hit);
	/** Wears, drinks, takes into the hand, or takes off. */
	void Use(URPGInventoryComponent& Inventory, const FHit& Hit) const;
	static void Sell(URPGInventoryComponent& Inventory, const FHit& Hit, bool bWholeStack);
	void Drop(URPGInventoryComponent& Inventory, const FHit& Target) const;
	bool IsDragging() const;
	/** To the nearest slot that way. */
	void MoveFocus(const FVector2f& Way);
	/** Any item, in a slot of Size. Wands show their attack as well. */
	void DrawItem(RPGPanelSkin::FCanvas& Painter, const FRPGItemRow& Row, float X, float Y, float Size, float Opacity = 1.f) const;

	void DrawWorn(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	void DrawBag(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	/** With what the item under the mouse would change. */
	void DrawStats(RPGPanelSkin::FCanvas& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	/** The corners around the place on the body where the dragged item goes. */
	void DrawTarget(RPGPanelSkin::FCanvas& Painter, const FHit& Hover) const;
	void DrawHints(RPGPanelSkin::FCanvas& Painter, const FVector2f& Origin) const;
	void DrawTooltip(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const;
	const FRPGItemRow* FindItem(FName ItemId) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	TSharedPtr<IInputProcessor> KeyInput;
	/** In units of the canvas. Far outside while the mouse is elsewhere. With the keys it is the middle of the chosen slot. */
	FVector2f MousePoint = FVector2f(-1000.f, -1000.f);
	FVector2f LastScreen = FVector2f(960.f, 540.f);
	bool bKeys = false;
	/** Item under the left button while it is held. */
	FName PressedItem;
	FHit PressedHit;
	FVector2f PressPoint = FVector2f::ZeroVector;
	/** The figure is being turned by a held button. */
	bool bSpinning = false;
};
