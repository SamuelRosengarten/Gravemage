#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "GameFramework/Actor.h"
#include "RPGGoreField.generated.h"

class UInstancedStaticMeshComponent;
class USkeletalMeshComponent;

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

	// What a finisher leaves of somebody of ordinary size. The corpse stays where it is. False when the model has no such parts, and then nothing has happened.

	/** The upper half falls off along Way, the legs give way under it. */
	bool CutInTwo(AActor& Victim, const FVector& Way);
	bool Behead(AActor& Victim, const FVector& Way);
	/** Flat on the ground. */
	bool Crush(AActor& Victim, const FVector& Way);

	/** Pulsing arterial spray. */
	void AddFountain(const FVector& Location, const FVector& Direction, float Duration);

	/** A pool that spreads slowly to Radius. */
	void AddPool(const FVector& Location, float Radius);

	/** Nearly freezes the game for a moment of real time. Rate limited, so area kills do not stutter, but a much heavier blow always gets its own. */
	void HitStop(float RealSeconds);
	/** Slow motion for a moment of real time. Comes back to full speed softly. A hit stop inside of it still stops. */
	void SlowDown(float RealSeconds, float Speed);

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

	/** The upper half of somebody on its way down. */
	struct FHalf
	{
		/** The body as it stood, and the waist that it turns around. */
		FTransform Rest;
		FVector Waist = FVector::ZeroVector;
		FVector Position = FVector::ZeroVector;
		FVector Velocity = FVector::ZeroVector;
		FVector Axis = FVector::RightVector;
		float Degrees = 0.f;
		float Life = 0.f;
		float NextDrip = 0.f;
		bool bFlying = false;
	};

	static USkeletalMeshComponent* FindBody(const AActor& Victim, FName Bone);
	void TickHalves(float DeltaSeconds);
	/** The one place that changes the speed of the game. */
	void UpdateTime();

	UInstancedStaticMeshComponent* AddLayer(const TCHAR* MeshPath, const TCHAR* MaterialName, const FLinearColor& Color, int32 Capacity);
	FPiece& AddPiece(ERPGGoreChunk Kind);
	void AddStain(const FVector& Position, float Radius, float GrowSpeed, const FVector& Direction);
	void TickPieces(ERPGGoreChunk Kind, float DeltaSeconds);
	void TickStains(float DeltaSeconds);
	void TickFountains(float DeltaSeconds);

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> LayerMeshes;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> StainMesh;
	/** One for each of Halves, made in advance. */
	UPROPERTY(Transient) TArray<TObjectPtr<USkeletalMeshComponent>> HalfBodies;

	TArray<FLayer> Layers;
	TArray<FStain> Stains;
	TArray<FTransform> StainTransforms;
	TArray<FFountain> Fountains;
	TArray<FHalf> Halves;
	int32 NextHalf = 0;
	int32 NextStain = 0;
	bool bStainsActive = false;

	double HitStopEnd = 0.0;
	double NextHitStop = 0.0;
	float LastHitStop = 0.f;
	double SlowStart = 0.0;
	double SlowEnd = 0.0;
	float SlowSpeed = 1.f;
	/** What this field has set last. */
	float TimeSpeed = 1.f;
};
