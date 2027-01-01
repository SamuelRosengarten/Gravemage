#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGEnemySpawnSubsystem.generated.h"

class ARPGEnemyCharacter;

/** Spawns enemies for the World feature and lets living enemies coordinate: spacing, pack alerts and attack turns. */
UCLASS()
class RPG_API URPGEnemySpawnSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** GroundTransform is on the ground: the enemy is raised by its own half height. Null for an unknown id. */
	AActor* SpawnEnemy(FName EnemyId, const FTransform& GroundTransform);

	void RegisterEnemy(ARPGEnemyCharacter* Enemy);
	void UnregisterEnemy(ARPGEnemyCharacter* Enemy);

	/** Points away from close neighbours. Longer the closer they are. */
	FVector GetSeparation(const ARPGEnemyCharacter* Enemy) const;

	/** Wakes up idle regular enemies around Source. */
	void AlertNearby(const ARPGEnemyCharacter* Source, float Radius);

	/** True in composed areas, whose ground is a set of floors joined at their edges. */
	bool HasFloors() const;
	/** Whether both points are on the same floor. Always true where there are none. */
	bool SharesFloor(const FVector& A, const FVector& B) const;
	/** Where to walk in a straight line to get from one point to the other: the way through to the next floor, or To itself. */
	FVector GetWaypoint(const FVector& From, const FVector& To) const;

	/** Only a few regular enemies attack at the same time, so that a crowd stays readable. */
	bool HasFreeAttackSlot() const;

	/** Whoever holds the player reports it. Nobody else begins an attack meanwhile, and nobody takes hold again for a while. */
	void ReportHold(float Seconds);
	bool CanTakeHold() const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	/** Living enemies only. */
	UPROPERTY(Transient) TArray<TObjectPtr<ARPGEnemyCharacter>> Enemies;

	/** World time. */
	double HeldUntil = 0.0;

	/** Keeps the engine shapes in memory so that the first telegraph does not hitch. */
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> PreloadedShapes;
};
