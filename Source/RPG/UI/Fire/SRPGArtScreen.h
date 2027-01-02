#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGInterfaces.h"
#include "UI/Art/SRPGMenuScreens.h"

class UWorld;

/**
 * The art of the class and its three paths, one card for each, opened from the window of the watchfire. Before the first boss is dead the cards can
 * be read but not chosen. Choosing is free and can be undone at any fire. Works for every class through IRPGArtSource and ClassArts.json.
 */
class SRPGArtScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGArtScreen) : _UsesPad(false) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UWorld>, World)
		/** For the picture of the key. */
		SLATE_ARGUMENT(bool, UsesPad)
		SLATE_EVENT(FSimpleDelegate, OnBack)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

	/** The art of the player's class. Null when it has none. */
	static IRPGArtSource* FindSource(const UWorld* InWorld);

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	void Take(int32 Index);
	void DrawCard(FRPGArtPainter& Painter, const FRPGArtRect& Area, int32 Index, const FRPGArtView& View) const;

	TWeakObjectPtr<UWorld> World;
	FSimpleDelegate OnBack;
	FRPGArtRow Art;
	TArray<FRPGArtRow> Ways;
	bool bPad = false;
	double TakenTime = -1000.0;
	double RefusedTime = -1000.0;
};
