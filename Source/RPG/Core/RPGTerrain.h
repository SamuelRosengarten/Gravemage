#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGTerrain.generated.h"

/**
 * How high the ground is. Everything that lies, stands, lands or is thrown asks here, and nobody uses 0, the height of another actor or a
 * trace for it. Where one can walk stays a matter of two dimensions (FRPGReach, roads, spots), and ranges between bodies are measured in 2D.
 * The heights of a zone are Content/Data/Terrain_<Zone>.bin, written by Tools/Blender/terrain.py. Without that file, and in areas that are
 * not part of the open land, the ground is as high as the caller thought.
 */
namespace RPGTerrain
{
	/** NearZ is the best guess: the feet of whoever asks. It comes back where there is no terrain, or when it is too far from it (the smithy). */
	RPG_API double GetZ(const UObject* WorldContext, const FVector2D& Point, double NearZ);
	/** The same point on the ground. */
	RPG_API FVector Drop(const UObject* WorldContext, const FVector& Point);
	/** Where a body has to be put to stand at a point. */
	RPG_API FVector Stand(const AActor& Body, const FVector2D& Point);
	/** Puts a body back onto the ground when it got below it. True when it had to. */
	RPG_API bool Rescue(AActor& Body);
	/** End of a flat step, as high above the ground as Start is. For whatever flies or runs along. */
	RPG_API FVector Follow(const UObject* WorldContext, const FVector& Start, const FVector& End);
	/** Up where it is flat. */
	RPG_API FVector GetNormal(const UObject* WorldContext, const FVector& Point, double Reach = 60.0);
	/** Lays something flat on the slope and keeps where it points. Yaw in degrees. */
	RPG_API FQuat LayFlat(const UObject* WorldContext, const FVector& Point, double Yaw = 0.0, double Reach = 60.0);
	/** Where a ray meets the ground. For the cursor. False when it does not. */
	RPG_API bool Hit(const UObject* WorldContext, const FVector& From, const FVector& Direction, double NearZ, FVector& Out);
}

UCLASS()
class RPG_API URPGTerrainSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** False when this zone has no heights, which means flat. At is where its zero lies in that land, for a place that is shown alone. */
	bool Load(FName ZoneId, const FVector2D& At = FVector2D::ZeroVector);
	void Clear() { Heights.Reset(); }
	bool IsThere() const { return Heights.Num() > 0; }
	double GetHeight(const FVector2D& Point) const;

	/** For the ground that carries everyone. Along X, then along Y. */
	FIntPoint GetSize() const { return Size; }
	double GetCell() const { return Cell; }
	FVector GetNode(int32 X, int32 Y) const;

private:
	/** In cm, X running slowest. */
	TArray<int16> Heights;
	FIntPoint Size = FIntPoint(0, 0);
	double Cell = 100.0;
	FVector2D Origin = FVector2D::ZeroVector;
};
