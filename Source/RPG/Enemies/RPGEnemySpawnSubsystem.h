#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGEnemySpawnSubsystem.generated.h"

class ARPGEnemyCharacter;

/** What a thief does to the player's bag. Feature folders do not know each other, so the night director, which knows both, does it for him. */
struct FRPGThiefLinks
{
	/** Takes this share of the gold, or Least of it, or all there is. Returns how much that was. */
	TFunction<int32(float /*Share*/, int32 /*Least*/)> TakeGold;
	/** Takes one potion and returns what it was, or none. */
	TFunction<FName()> TakePotion;
	TFunction<void(FName /*ItemId*/, int32 /*Count*/, const FVector& /*From*/, const FVector& /*Way*/)> Drop;
};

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

	/** False while as many are awake as the land can bear at a time. Whoever is hurt wakes up all the same. */
	bool MayWake() const;

	/** True in composed areas, whose ground is a set of floors joined at their edges. */
	bool HasFloors() const;
	/** Whether both points are on the same floor. Always true where there are none. */
	bool SharesFloor(const FVector& A, const FVector& B) const;
	/** Where to walk in a straight line to get from one point to the other: the way through to the next floor, or To itself. */
	FVector GetWaypoint(const FVector& From, const FVector& To) const;

	/** Two strike at the same time and one may shoot. All others wait for their turn. Whoever asks does not count. */
	bool MayStrike(const ARPGEnemyCharacter& Who, bool bShot) const;
	/**
	 * Which way to walk around the player while waiting: 1 is counterclockwise seen from above, -1 the other way, 0 as it likes. Away from the next
	 * one of its own, so that they stand on all sides, and otherwise into the way on which the player is going.
	 */
	float GetWayAround(const ARPGEnemyCharacter& Who, const AActor& Player) const;
	/** Everybody within Radius who hears Caller wakes up, and need not wait for the next attack. */
	void Rally(const ARPGEnemyCharacter& Caller, float Radius);

	/** Whoever holds the player reports it. Nobody else begins an attack meanwhile, and nobody takes hold again for a while. */
	void ReportHold(float Seconds);
	bool CanTakeHold() const;

	FRPGThiefLinks Thief;
	/** What the Tax Collector carries. It is here, because he may leave and come back in another place. */
	int32 Purse = 0;
	FName StolenPotion;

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
