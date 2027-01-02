#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class FRPGArtPainter;
struct FRPGPlayerView;

/**
 * The whole in-game HUD in one widget: everything about the player in one block at the top left, the boss at the top, pickups at the lower
 * right. The bottom stays empty, because the player stands near the middle. Draws only: it must never receive the mouse. Tools/UI/hud_mockup.py shows the same layout without the engine.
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
	/** Parts of the player's block. The only places that know where the data comes from. */
	static void FillAttack(FRPGPlayerView& View, const ARPGHUD& Hud);
	/** The seal: the class, and the charge of its art. */
	static void FillArt(FRPGPlayerView& View, const ARPGHUD& Hud);
	static void FillBody(FRPGPlayerView& View, const ARPGHUD& Hud);

	void DrawVignette(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** The bars over enemies that were hurt a moment ago. */
	void DrawFoes(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawNumbers(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** Health, the resource of the class, the weapon's own attack, level, gold, flasks and the oath. */
	void DrawPlayer(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawBoss(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawFeed(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawHint(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** What opens the window of the watchfire, while the player stands at one. */
	void DrawFire(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** The clock of a night event, and the sign at the edge of the screen that points to its place. */
	void DrawNight(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	/** Cards below each other in the upper part of the screen, and the lines of messages. */
	void DrawAnnouncements(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;
	void DrawDeathScreen(FRPGArtPainter& Painter, const ARPGHUD& Hud) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
};
