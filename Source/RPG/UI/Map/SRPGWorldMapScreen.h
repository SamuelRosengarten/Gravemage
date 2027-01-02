#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "UI/Art/SRPGMenuScreens.h"
#include "UI/Map/RPGMapSheet.h"

class UActorComponent;
class UWorld;

/**
 * The wing of the altarpiece with the map of an open world: the painted panel, bare wood with a faint drawing where nobody has been, with
 * the watchfires, the faces of those who hold the strongholds, whatever happens in the night, and the player. What is on it comes from IRPGWorldProgress::GetWorldMap.
 * Mouse: click chooses a burning watchfire, double click travels there. Keys and gamepad: directions choose, Enter travels.
 * The pictures are those of FRPGMapSheet. They show MapArea of the zone in Zones.json, with world X up and world Y to the right, so that
 * everything lies where it lies in the land. Layout: units of RPGAltar.h, repeated in Tools/UI/mock_altar.py.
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

	/** From the world to the field of the altarpiece. */
	FVector2f ToSheet(const FVector2D& Point) const;
	bool IsSeen(const FVector2D& Point) const;
	int32 FindFireAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const;
	int32 FindHoldAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const;
	IRPGGoalSource* GetGoals() const;
	/** Makes it the goal, which the small map shows. */
	void Follow(const FVector2D& At, const FString& Name);

	void DrawFires(FRPGArtPainter& Painter) const;
	void DrawHolds(FRPGArtPainter& Painter) const;
	void DrawEvent(FRPGArtPainter& Painter) const;
	/** What is known about the chosen fire, and the seals. */
	void DrawSlip(FRPGArtPainter& Painter) const;
	/** What the signs mean. */
	void DrawLegend(FRPGArtPainter& Painter) const;
	/** The slip lies in a lower corner, on the other side of what was chosen. */
	FRPGArtRect GetSlip() const;

	TWeakObjectPtr<UWorld> World;
	TWeakObjectPtr<UActorComponent> Progress;
	FSimpleDelegate OnBack;
	FSimpleDelegate OnTravelled;
	/** As it was when the map was opened. The game stands still meanwhile. */
	FRPGWorldMapView View;
	FVector2D Followed = FVector2D(1.0e9, 1.0e9);
	/** Of View.Fires. */
	int32 Chosen = INDEX_NONE;
	int32 Hovered = INDEX_NONE;
	bool bRefused = false;

	/** Of View.Strongholds, or none. */
	int32 HoveredHold = INDEX_NONE;
	int32 HoveredGable = INDEX_NONE;
	/** Of View.Strongholds: whose face each of them shows. */
	TArray<FName> Faces;
	/** How much of the land was seen, from 0 to 1. */
	float Known = 0.f;
	TUniquePtr<FRPGMapSheet> Sheet;
};
