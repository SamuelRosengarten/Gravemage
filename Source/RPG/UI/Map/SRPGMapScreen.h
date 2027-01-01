#pragma once

#include "CoreMinimal.h"
#include "UI/Art/SRPGMenuScreens.h"

class IRPGWorldProgress;
class UActorComponent;
class UWorld;

/**
 * The map of a biome: an old sheet with a seal for each area, the roads between them and a panel about the chosen one.
 * The areas are the rows of Zones.json that share the Biome of the current one, placed by MapX and MapY. What is cleared and
 * open comes from IRPGWorldProgress on the player. Without it everything but the current area is locked.
 * Mouse: click chooses, double click travels. Keys, WASD and gamepad: directions choose, Enter travels, the map key closes.
 * Pictures: Content/UI/map_<biome>.png, or map_biome1.png, and map_markers.png, both drawn by Tools/UI/make_map.py.
 */
class SRPGMapScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGMapScreen) : _World(nullptr) {}
		SLATE_ARGUMENT(UWorld*, World)
		/** The area the player is in, for as long as nothing implements IRPGWorldProgress. */
		SLATE_ARGUMENT(FName, CurrentZone)
		/** Close button and M. */
		SLATE_EVENT(FSimpleDelegate, OnBack)
		/** The way to another area has begun, so every menu has to go. OnBack when not bound. */
		SLATE_EVENT(FSimpleDelegate, OnTravelled)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	enum class EState : uint8
	{
		Locked,
		Open,
		Cleared
	};

	/** An area of this biome. */
	struct FZone
	{
		FName Id;
		FString Name;
		FString Description;
		FString Levels;
		TArray<FName> OpensAfter;
		/** The names behind OpensAfter, ready to read. */
		FString Needs;
		/** 0 to 1 on the sheet. */
		FVector2f Place = FVector2f(0.5f, 0.5f);
		int32 LevelMin = 1;
	};

	/** Where the sheet and the panel are, in art pixels. The panel is measured from its foot. */
	struct FLayout
	{
		FIntPoint Sheet = FIntPoint(0, 0);
		int32 PanelX = 0;
		int32 PanelBottom = 0;
	};

	struct FPanelText
	{
		TArray<FString> Body;
		TArray<FString> Opens;
		FString Status;
	};

	/** Returns the biome. */
	FName ReadZones();
	/** The component of the player that implements IRPGWorldProgress. */
	UActorComponent* FindProgress() const;
	IRPGWorldProgress* GetProgress() const;
	FName GetCurrentZone() const;
	EState GetState(const FZone& Zone) const;
	bool CanTravelToChosen() const;
	void Travel();
	void SetChosen(int32 Index);

	FLayout GetLayout(const FIntPoint& Screen) const;
	static FIntPoint GetNode(const FLayout& Layout, const FZone& Zone);
	static FRPGArtRect GetLabel(const FIntPoint& Node, const FZone& Zone);
	FPanelText GetPanelText() const;
	static FRPGArtRect GetPanel(const FLayout& Layout, const FPanelText& Words);
	/** The area under the mouse, on its seal or its name. */
	int32 FindZoneAt(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const;

	void DrawRoads(FRPGArtPainter& Painter, const FLayout& Layout) const;
	void DrawLabels(FRPGArtPainter& Painter, const FLayout& Layout) const;
	void DrawPanel(FRPGArtPainter& Painter, const FLayout& Layout) const;

	TWeakObjectPtr<UWorld> World;
	/** Looked up once, when the map is opened. */
	TWeakObjectPtr<UActorComponent> ProgressComponent;
	FName FallbackZone;
	FSimpleDelegate OnBack;
	FSimpleDelegate OnTravelled;
	/** In the order of the journey. */
	TArray<FZone> Zones;
	/** Shown in the panel. None only when there are no areas. */
	int32 Chosen = INDEX_NONE;
	/** Under the mouse. */
	int32 Hovered = INDEX_NONE;
	/** The last try to travel there did not work. */
	bool bRefused = false;
};
