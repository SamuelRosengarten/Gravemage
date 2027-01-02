#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "InputCoreTypes.h"
#include "UI/Art/RPGAltar.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class IInputProcessor;
class URPGInventoryComponent;
class URPGWardrobeComponent;

/**
 * The first wing of the altarpiece: the player in a niche, as URPGWardrobeComponent shows them, with what is worn in slots around the body,
 * and on the right the bag, what is known about the thing under the hand, and the numbers of the player. Things are dragged onto the body
 * and off it. Everything is in units of the field, see RPGAltar.h. Tools/UI/mock_altar.py shows the same without the engine.
 *
 * While the figure is there, the whole screen belongs to the bag. Arrows, Enter and Delete do the same as the mouse, and so does a gamepad.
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
		/** On the right, where the bag is, or on a slot. */
		bool bInWindow = false;
		/** On the figure, and not on a slot. The indices then name what is worn there. */
		bool bOnBody = false;
		int32 BagIndex = INDEX_NONE;
		int32 EquipmentIndex = INDEX_NONE;
		int32 BeltIndex = INDEX_NONE;

		bool IsPlace() const { return BagIndex != INDEX_NONE || EquipmentIndex != INDEX_NONE || BeltIndex != INDEX_NONE; }
	};

	const URPGWardrobeComponent* GetFigure() const;
	FHit HitTest(const FVector2f& Point) const;
	FHit HitTestEvent(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent, FVector2f& OutPoint);
	/** The frame of a place on the body, around its middle. False while the figure is not there. */
	bool GetBodyArea(int32 Place, FVector2f& OutMiddle, FVector2f& OutHalf) const;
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
	/** Any item, in a slot of Size. Weapons show their attack as well. */
	void DrawItem(FRPGArtPainter& Painter, const FRPGItemRow& Row, float X, float Y, float Size, float Opacity = 1.f) const;

	/** The niche, threads from the slots to the body, and the name of the class. */
	void DrawWorn(FRPGArtPainter& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FHit& Hover, float Time) const;
	void DrawBag(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const;
	/** With what the thing under the hand would change. */
	void DrawStats(FRPGArtPainter& Painter, const ARPGHUD& Hud, const URPGInventoryComponent& Inventory, const FHit& Hover) const;
	/** The corners around the place on the body where the dragged item goes. */
	void DrawTarget(FRPGArtPainter& Painter, const FHit& Hover) const;
	/** Everything about one thing, on parchment: beside what is worn, when it can be compared. */
	void DrawSlip(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, const FHit& Hover) const;
	TArray<RPGAltar::FHint> GetHints() const;
	const FRPGItemRow* FindItem(FName ItemId) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	TSharedPtr<IInputProcessor> KeyInput;
	/** In the field. Far outside while the mouse is elsewhere. With the keys it is the middle of the chosen slot. */
	FVector2f MousePoint = FVector2f(-1000.f, -1000.f);
	/** Of the widget, in units. */
	FIntPoint LastScreen = FIntPoint(960, 540);
	bool bKeys = false;
	/** Item under the left button while it is held. */
	FName PressedItem;
	FHit PressedHit;
	FVector2f PressPoint = FVector2f::ZeroVector;
	/** The figure is being turned by a held button. */
	bool bSpinning = false;
};
