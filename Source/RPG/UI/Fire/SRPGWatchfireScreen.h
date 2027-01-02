#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "UI/Art/SRPGMenuScreens.h"

class APawn;
class UActorComponent;
class UWorld;

/**
 * At a watchfire: spend blood for a level, spend the point that comes with it, choose the path of the art, rest, travel. A shrine with five doors,
 * shut with bars while there is nothing behind them, and under them what the chosen one does, in few words. URPGShellComponent opens it with Enter while FRPGFireView::bAtFire is true.
 *
 * Resting belongs to the world: whoever stands still by the flames is healed and both flasks are filled (URPGLandmarkComponent). The door
 * says so and lets the player go back to the fire. Tools/UI/mock_altar.py repeats the layout.
 */
class SRPGWatchfireScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGWatchfireScreen) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UWorld>, World)
		SLATE_EVENT(FSimpleDelegate, OnTree)
		SLATE_EVENT(FSimpleDelegate, OnArt)
		SLATE_EVENT(FSimpleDelegate, OnTravel)
		SLATE_EVENT(FSimpleDelegate, OnBack)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

	/** The player stands at a burning fire and nobody fights. */
	static bool IsAtFire(const UWorld* InWorld);

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	enum class ERow : uint8
	{
		Level,
		Tree,
		Art,
		Rest,
		Travel,
		Leave
	};

	/** A number of the player, and what the last level added to it. */
	struct FNumber
	{
		ERPGStat Stat = ERPGStat::MaxHealth;
		float Gained = 0.f;
	};

	const APawn* GetPawn() const;
	IRPGFireSource* GetSource() const;
	FRPGFireView GetView() const;
	/** What Row is good for now. False greys it out, and choosing it only says so. */
	bool CanDo(ERow Row) const;
	void Do(ERow Row);
	int32 GetPoints() const;
	FRPGArtView GetArt() const;
	FString FindFireName() const;

	void DrawDoor(FRPGArtPainter& Painter, ERow Row, const FRPGFireView& View) const;
	/** Under the doors: what lies behind the one that is meant. */
	void DrawDetail(FRPGArtPainter& Painter, const FRPGFireView& View) const;
	void DrawLevel(FRPGArtPainter& Painter, const FRPGFireView& View) const;

	TWeakObjectPtr<UWorld> World;
	FSimpleDelegate OnTree;
	FSimpleDelegate OnArt;
	FSimpleDelegate OnTravel;
	FSimpleDelegate OnBack;
	FString FireName;
	TArray<FNumber> Numbers;
	/** When a level was bought, for the light that follows. */
	double BoughtTime = -1000.0;
	double RefusedTime = -1000.0;
};
