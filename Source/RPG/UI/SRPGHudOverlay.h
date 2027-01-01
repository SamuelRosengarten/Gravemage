#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class FRPGArtPainter;
struct FRPGWandSlotView;

/**
 * The whole in-game HUD in one widget: level and bars at the top left, boss at the top, the sworn weapon, the others and the potions at the
 * bottom. Draws only: it must never receive the mouse. Tools/UI/hud_mockup.py shows the same layout without the engine.
 */
class SRPGHudOverlay : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGHudOverlay) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override;

private:
	/** What the toolbar shows in one slot. The only place that knows where the data comes from. */
	static FRPGWandSlotView GetWandSlot(const ARPGHUD& Hud, int32 Index);

	void DrawVignette(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** The bars over enemies that were hurt a moment ago. */
	void DrawFoes(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawNumbers(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** Health, the resource of the class, level and gold. */
	void DrawPlayer(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawWands(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawPotions(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawBoss(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawFeed(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawHint(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawAnnouncements(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawDeathScreen(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
};
