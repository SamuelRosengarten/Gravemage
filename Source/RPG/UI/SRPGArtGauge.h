#pragma once

#include "CoreMinimal.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class FRPGArtPainter;
struct FRPGArtView;

/**
 * The art of the class, right under the block of the player: its key, what it would do now, what has been gathered, and how far it is from being
 * ready. Knows nothing of any class: everything comes from IRPGArtSource. Draws only, and must never receive the mouse.
 */
class SRPGArtGauge : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGArtGauge) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override { return FVector2D::ZeroVector; }

private:
	static void DrawGathered(FRPGArtPainter& Painter, const FRPGArtView& View, const FLinearColor& Color, float X, float Y, float Time);
	static void DrawCharge(FRPGArtPainter& Painter, const FRPGArtView& View, const FLinearColor& Color, float X, float Y, float Time);

	TWeakObjectPtr<ARPGHUD> HudPtr;
};
