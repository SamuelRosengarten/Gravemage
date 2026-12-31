#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Crafting/RPGPanelSkin.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class URPGInventoryComponent;

/**
 * The bag: worn items, the toolbar of wands and everything carried. Wands are dragged onto the key that should use them.
 * The widget covers the screen, but only the window itself handles the mouse:
 * other events stay unhandled and bubble up to the game viewport.
 */
class SRPGInventoryPanel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGInventoryPanel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override;

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;

private:
	/** What is under a point. At most one index is set. */
	struct FHit
	{
		bool bInWindow = false;
		int32 BagIndex = INDEX_NONE;
		int32 EquipmentIndex = INDEX_NONE;
		int32 BeltIndex = INDEX_NONE;
	};

	/** Point and ScreenSize are in units of the canvas. */
	static FHit HitTest(const FVector2f& Point, const FVector2f& ScreenSize);
	static FHit HitTestEvent(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent, FVector2f& OutPoint);

	/** The item there, or NAME_None. */
	static FName GetItemAt(const URPGInventoryComponent& Inventory, const FHit& Hit);
	/** What a click on this place does. */
	static void Click(URPGInventoryComponent& Inventory, const FHit& Hit);
	bool IsDragging() const;
	/** Any item, in a slot of Size. Wands show their attack as well. */
	void DrawItem(RPGPanelSkin::FCanvas& Painter, const FRPGItemRow& Row, float X, float Y, float Size, float Opacity = 1.f) const;

	void DrawEquipment(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	void DrawBelt(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	void DrawBag(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FVector2f& Origin, const FHit& Hover) const;
	void DrawStats(RPGPanelSkin::FCanvas& Painter, const ARPGHUD& Hud, const FVector2f& Origin) const;
	void DrawTooltip(RPGPanelSkin::FCanvas& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const;
	const FRPGItemRow* FindItem(FName ItemId) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	/** In units of the canvas. Far outside while the mouse is elsewhere. */
	FVector2f MousePoint = FVector2f(-1000.f, -1000.f);
	/** Item under the left button while it is held. */
	FName PressedItem;
	FHit PressedHit;
	FVector2f PressPoint = FVector2f::ZeroVector;
};
