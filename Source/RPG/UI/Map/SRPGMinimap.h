#pragma once

#include "Core/RPGInterfaces.h"
#include "CoreMinimal.h"
#include "UI/Map/RPGMapSheet.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;

/**
 * The small round map at the top right, for the open world only: a window of carved silver in a wreath of briar, and in it the painted panel
 * of the big map around the player, bare wood where nobody has been, with every boss, burning watchfire, the grave and what happens in the night. What lies outside is shown on its rim, in the
 * direction of it. North is up, as on the big map and on the screen. It took the place of the red thread on the ground.
 */
class SRPGMinimap : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGMinimap) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual ~SRPGMinimap() override;

	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override { return FVector2D::ZeroVector; }

private:
	TWeakObjectPtr<ARPGHUD> HudPtr;
	FRPGWorldMapView View;
	FRPGGoalView Goal;
	bool bThere = false;
	double LookedAt = -1000.0;
	FName SheetOf;
	TUniquePtr<FRPGMapSheet> Sheet;
	/** Of View.Strongholds: whose face each of them shows. */
	TArray<FName> Faces;
};
