#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGLootSubsystem.generated.h"

class ARPGPickup;
struct FRPGEnemyKilledEvent;

/** Rolls the loot table of killed enemies and throws the result on the ground. */
UCLASS()
class RPG_API URPGLootSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Above this, the least interesting pickup goes straight to the bag to make room. */
	static constexpr int32 MaxLivePickups = 60;
	/** Lights without shadows that all loot shares. */
	static constexpr int32 MaxLights = 6;

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

	void SpawnItem(FName ItemId, int32 Count, const FVector& Origin, const FVector& ThrowDirection);

	/** True where an item can lie: solid ground with a margin around it, and nothing standing there. */
	bool CanLandAt(const FVector& Point) const;

	/** Gives the lights to the best items on the ground. Called whenever there is an item more or less. */
	void ShareLights();

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	float GetPlayerLuck() const;
	/** A wand of the table, chosen by its chances. Never the same as last time while there is another one. */
	FName PickWand(const FRPGLootTableRow& Table) const;
	bool TryMergeGold(int32 Count, const FVector& Origin);
	void MakeRoom();
	FVector ChooseLandingPoint(const FVector& Origin, const FVector& ThrowDirection) const;
	/** The furthest point towards the corpse that can be reached from the player in a straight line. */
	FVector PullTowardsPlayer(const FVector& Origin) const;
	/** Another item lies there already, or is about to. */
	bool IsTaken(const FVector& Point) const;

	/** In the order in which they dropped. */
	TArray<TWeakObjectPtr<ARPGPickup>> Pickups;
	/** Keeps the models in memory between drops. */
	UPROPERTY() TArray<TObjectPtr<UObject>> LoadedArt;
	/** Not zero at first, so that a new player finds the first wand within the first few kills. */
	int32 KillsWithoutWand = 3;
	FName LastWandId;
};
