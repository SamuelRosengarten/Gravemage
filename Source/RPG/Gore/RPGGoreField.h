#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "GameFramework/Actor.h"
#include "RPGGoreField.generated.h"

class UInstancedStaticMeshComponent;

/** Each kind is one instanced mesh, so all the gore in the world costs a handful of draw calls. */
enum class ERPGGoreChunk : uint8
{
	Blood,
	Meat,
	Bone,
	/** An arm, or a plain lump while the sculpted pieces are not imported. */
	Arm,
	Skull,
	Ribs,
	Guts,
	Char,
	Ice,
	Count
};

/**
 * Simulates every droplet, chunk and stain in one actor, on the flat ground at Z = 0.
 * Fixed-size ring buffers: when full, the oldest piece is recycled.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGGoreField : public AActor
{
	GENERATED_BODY()

public:
	ARPGGoreField();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Blood droplets that leave stains where they land. A zero Direction sprays all around. */
	void Spray(const FVector& Location, const FVector& Direction, int32 Count, float Force);

	/** Pieces that bounce, bleed while flying and stay on the ground for a while. */
	void ThrowChunks(const FVector& Location, const FVector& Direction, int32 Count, ERPGGoreChunk Kind, float Force, float Size = 1.f);

	/** Bursts a whole body at ground Location into head, limbs, ribs and guts. */
	void Dismember(const FVector& Location, const FVector& Direction, ERPGElement Element, float Size, bool bHuman = true);

	/** Pulsing arterial spray. */
	void AddFountain(const FVector& Location, const FVector& Direction, float Duration);

	/** A pool that spreads slowly to Radius. */
	void AddPool(const FVector& Location, float Radius);

	/** Nearly freezes the game for a moment of real time. Rate limited, so area kills do not stutter. */
	void HitStop(float RealSeconds);

	void Clear();

private:
	struct FPiece
	{
		FVector Position = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		FRotator Rotation = FRotator::ZeroRotator;
		FRotator Spin = FRotator::ZeroRotator;
		FVector Scale = FVector::ZeroVector;
		float Life = 0.f;
		float NextDrip = 0.f;
		bool bFlying = false;
	};

	struct FStain
	{
		FVector Position = FVector::ZeroVector;
		float Yaw = 0.f;
		float Stretch = 1.f;
		float Radius = 0.f;
		float TargetRadius = 0.f;
		float GrowSpeed = 0.f;
	};

	struct FFountain
	{
		FVector Location;
		FVector Direction;
		float Remaining = 0.f;
		float Accumulator = 0.f;
	};

	struct FLayer
	{
		TArray<FPiece> Pieces;
		TArray<FTransform> Transforms;
		int32 Next = 0;
		bool bActive = false;
		/** Uses a model from /Game/Gore in its real size, instead of a stretched engine shape. */
		bool bSculpted = false;
	};

	UInstancedStaticMeshComponent* AddLayer(const TCHAR* MeshPath, const TCHAR* MaterialName, const FLinearColor& Color, int32 Capacity);
	FPiece& AddPiece(ERPGGoreChunk Kind);
	void AddStain(const FVector& Position, float Radius, float GrowSpeed, const FVector& Direction);
	void TickPieces(ERPGGoreChunk Kind, float DeltaSeconds);
	void TickStains(float DeltaSeconds);
	void TickFountains(float DeltaSeconds);

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> LayerMeshes;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> StainMesh;

	TArray<FLayer> Layers;
	TArray<FStain> Stains;
	TArray<FTransform> StainTransforms;
	TArray<FFountain> Fountains;
	int32 NextStain = 0;
	bool bStainsActive = false;

	double HitStopEnd = 0.0;
	double NextHitStop = 0.0;
	bool bInHitStop = false;
};
