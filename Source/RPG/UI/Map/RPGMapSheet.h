#pragma once

#include "CoreMinimal.h"
#include "Templates/Function.h"
#include "Templates/UniquePtr.h"
#include "UI/Art/RPGArtPainter.h"

struct FRPGWorldMapView;

/**
 * The painted panel of an open world, as Tools/UI/make_world_map.py makes it: four pictures with four pixels for each unit, and the bare wood
 * with a faint drawing for what nobody has seen yet. Places on it are shares from 0 to 1, as FRPGMapGrid::ToMap gives them.
 */
class FRPGMapSheet
{
public:
	explicit FRPGMapSheet(FName ZoneId);

	bool IsReady() const { return Tiles.Num() > 0; }

	/** How much of a place was seen, from 0 to 1, softly between the cells of the grid. */
	static float GetSeen(const FRPGWorldMapView& View, const FVector2f& Share);
	/** The face of whoever holds a place, for RPGAltar::Medal. None when nobody does. */
	static FName FindFace(const UObject* WorldContext, FName ZoneId, const FString& PlaceName);

	/** The whole panel in a rectangle. Paint says how much of it is painted at a place: the rest is bare wood. */
	void Draw(FRPGArtPainter& Painter, const FVector2f& Corner, const FVector2f& Size, TFunctionRef<float(const FVector2f&)> Paint) const;
	/** A round part of it. Reach is how much of the panel lies between the middle and the rim, across and down. */
	void DrawRound(FRPGArtPainter& Painter, const FVector2f& Middle, float Radius, const FVector2f& Share, const FVector2f& Reach, TFunctionRef<float(const FVector2f&)> Paint) const;

private:
	struct FTile
	{
		TUniquePtr<FRPGUIPicture> Picture;
		/** What it covers. Neighbours overlap a little. */
		FBox2f Covers = FBox2f(ForceInit);
	};

	/** Gives every triangle to the picture in which it lies. */
	void Spread(FRPGArtPainter& Painter, TConstArrayView<FVector2f> Places, TConstArrayView<FVector2f> Shares, TConstArrayView<FLinearColor> Colors, TConstArrayView<uint32> Order) const;

	TArray<FTile> Tiles;
	TUniquePtr<FRPGUIPicture> Wood;
};
