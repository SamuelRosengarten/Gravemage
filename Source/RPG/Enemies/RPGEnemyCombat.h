#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

class APawn;
class UMaterialInterface;
class URPGHealthComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
struct FHitResult;

/** Everything an enemy attack needs to hurt the player, copied so that it outlives the attacker. */
struct FRPGEnemyAttack
{
	float Damage = 0.f;
	ERPGElement Element = ERPGElement::Physical;
	FName SourceId;
	/** Horizontal launch speed given to the player. */
	float Knockback = 300.f;
	/** What it wears off the player's posture, besides what the harm does. */
	float Posture = 0.f;
	FLinearColor Color = FLinearColor::White;
	TWeakObjectPtr<AActor> Source;
};

/** The player's pawn, looked up again every time it is needed because enemies may spawn before it does. */
struct FRPGEnemyTarget
{
	APawn* Pawn = nullptr;
	URPGHealthComponent* Health = nullptr;

	/** True when there is a living player. */
	bool IsValidTarget() const;
};

enum class ERPGEnemyShape : uint8
{
	Cube,
	Sphere,
	Cylinder,
	Cone
};

/** Helpers shared by enemies, bosses, projectiles and hazards. */
namespace RPGEnemyCombat
{
	/** Fallback when the player has no collision radius. */
	constexpr float DefaultPlayerRadius = 38.f;

	UStaticMesh* LoadShape(ERPGEnemyShape Shape);
	UMaterialInterface* LoadShapeMaterial();

	/** Adds a coloured engine shape without collision or shadow to Actor, attached to Parent. */
	UStaticMeshComponent* AddShape(AActor* Actor, USceneComponent* Parent, ERPGEnemyShape Shape, const FLinearColor& Color);
	void SetShapeColor(UStaticMeshComponent* Shape, const FLinearColor& Color);

	FRPGEnemyTarget FindTarget(const UObject* WorldContext);
	/**
	 * Lets Who go for somebody who serves the player instead, when that one is closer. Held is whom it went for before, and it does not change its
	 * mind for a few steps, nor in the middle of a blow. InOutTarget is the player and stays the player when there is nobody.
	 */
	void TurnToServant(const AActor& Who, bool bCommitted, TWeakObjectPtr<APawn>& Held, FRPGEnemyTarget& InOutTarget);
	/** The player and everybody who serves them, without Except. Empty for a player alone. */
	TArray<FRPGEnemyTarget, TInlineAllocator<8>> FindOthers(const UObject* WorldContext, const APawn* Except);
	float GetRadius(const AActor* Actor);

	/** Sweeps a sphere against props and walls. Pawns, projectiles and pickups are ignored. */
	bool SweepObstacles(const UObject* WorldContext, const FVector& Start, const FVector& End, float Radius, FHitResult& OutHit);

	/** Horizontal distance from Point to the segment Start-End. */
	float DistanceToSegment2D(const FVector& Point, const FVector& Start, const FVector& End);

	/**
	 * Hurts the target and pushes it along Direction. Returns the damage applied, which is 0 when it dashed through.
	 * Callers must treat the contact as used either way, so that a dodge stays a dodge.
	 */
	float HitTarget(const FRPGEnemyTarget& Target, const FRPGEnemyAttack& Attack, const FVector& Direction);

	/**
	 * Keeps the target from walking faster than Fraction of its own speed. Call it every frame: nothing has to be given back afterwards.
	 * A dash or a knockback is far faster than any walk and gets through. Returns false then.
	 */
	bool HoldBack(const FRPGEnemyTarget& Target, float Fraction);

	/**
	 * Pulls the target along Direction with Fraction of its own speed, instead of letting it walk. Call it every frame.
	 * A dash or a knockback tears it free. Returns false then.
	 */
	bool DragTarget(const FRPGEnemyTarget& Target, const FVector& Direction, float Fraction);

	/** Place of a bone of the model that hangs on Body. Fallback while there is no such model. */
	FVector GetBonePlace(const USceneComponent* Body, FName Bone, const FVector& Fallback);
	/** Hides a bone with everything that hangs on it, or brings it back. */
	void ShowBone(const USceneComponent* Body, FName Bone, bool bShow);

	/** Whether the target is faster than it can walk: it dashes, or something threw it. */
	bool IsDashing(const FRPGEnemyTarget& Target);

	/** Outlines everything that hangs on Body like an enemy, even when its owner is none and has no health. */
	void MarkHostile(const USceneComponent* Body);

	/** Tells the scenery about a heavy blow: URPGEventSubsystem::StrikeWorld. All around Place when Direction is zero. */
	void StrikeWorld(AActor& Source, const FVector& Place, float Radius, ERPGElement Element, float Force, const FVector& Direction = FVector::ZeroVector,
		float Arc = 360.f, const FHitResult* Direct = nullptr);

	/** Art of a stage, or null while it has not been imported. */
	UMaterialInterface* LoadStageMaterial(const TCHAR* Name);
}
