#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "UI/Art/SRPGMenuScreens.h"

class UActorComponent;
class UWorld;

/**
 * The map of an open world: one painted sheet under a veil that lifts where the player has been, with the watchfires, the strongholds
 * and their seals, whatever happens in the night, and the player. What is on it comes from IRPGWorldProgress::GetWorldMap.
 * Mouse: click chooses a burning watchfire, double click travels there. Keys and gamepad: directions choose, Enter travels.
 * The sheet is Content/UI/map_<zone>.png, or map_biome1.png until there is one. It shows MapArea of the zone in Zones.json, with world
 * X up and world Y to the right, so that everything lies where the picture shows it.
 */
class SRPGWorldMapScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGWorldMapScreen) : _World(nullptr) {}
		SLATE_ARGUMENT(UWorld*, World)
		SLATE_EVENT(FSimpleDelegate, OnBack)
		/** The way to another fire has begun, so every menu has to go. */
		SLATE_EVENT(FSimpleDelegate, OnTravelled)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	/** Whether there is an open world to show. */
	static bool HasMap(const UWorld* InWorld);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	static UActorComponent* FindProgress(const UWorld* InWorld);
	IRPGWorldProgress* GetProgress() const;
	bool CanTravelToChosen() const;
	void Travel();
	void SetChosen(int32 Index);
	/** To the burning fire that lies best in a direction on the sheet. */
	void Step(const FVector2D& Direction);

	/** Top left of the sheet on the screen. A small window shows the part around the chosen fire. */
	FIntPoint GetSheet(const FIntPoint& Screen) const;
	FIntPoint ToSheet(const FIntPoint& Sheet, const FVector2D& Point) const;
	bool IsSeen(const FVector2D& Point) const;
	int32 FindFireAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const;

	void DrawLand(FRPGArtPainter& Painter, const FIntPoint& Sheet) const;
	void DrawVeil(FRPGArtPainter& Painter, const FIntPoint& Sheet) const;
	/** Works out the torn edge of the veil. */
	void TearVeil();
	void DrawFires(FRPGArtPainter& Painter, const FIntPoint& Sheet) const;
	void DrawEvent(FRPGArtPainter& Painter, const FIntPoint& Sheet) const;
	void DrawPanel(FRPGArtPainter& Painter, const FIntPoint& Screen) const;
	FRPGArtRect GetPanel(const FIntPoint& Screen) const;

	TWeakObjectPtr<UWorld> World;
	TWeakObjectPtr<UActorComponent> Progress;
	FSimpleDelegate OnBack;
	FSimpleDelegate OnTravelled;
	/** As it was when the map was opened. The game stands still meanwhile. */
	FRPGWorldMapView View;
	/** Of View.Fires. */
	int32 Chosen = INDEX_NONE;
	int32 Hovered = INDEX_NONE;
	bool bRefused = false;

	struct FVeilRun
	{
		int32 X = 0;
		int32 Y = 0;
		int32 Width = 0;
		int32 Height = 1;
		/** 1 is the thin edge of the veil, 3 covers the land. */
		int32 Depth = 0;
	};
	/** In art pixels of the sheet. */
	TArray<FVeilRun> VeilRuns;
};
