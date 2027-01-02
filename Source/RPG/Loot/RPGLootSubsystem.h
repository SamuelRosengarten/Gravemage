#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGLootSubsystem.generated.h"

class ARPGPickup;
class URPGInventoryComponent;
struct FRPGEnemyKilledEvent;

/**
 * Decides what killed enemies leave behind. A corpse gives one thing at most, things to wear are never ones that the player has, and the more
 * there is to kill, the less each of them gives. Weapons come from URPGWandDropSubsystem.
 */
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
	void HandleChestOpened(FName LootTableId, const FVector& Location);
	/** bFull: a boss or a chest, which always leave something to wear. Worth: how often the death counts. */
	void DropTable(const FRPGLootTableRow& Table, const FVector& Location, const FVector& Throw, bool bFull, int32 Worth);
	float GetPlayerLuck() const;
	const URPGInventoryComponent* FindBag() const;
	static bool Owns(const URPGInventoryComponent& Bag, FName ItemId);

	static FName PickWeighted(const TArray<TPair<FName, float>>& From);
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
	/** Not zero at first, so that a new player soon finds the first thing to wear. */
	int32 KillsSinceWorn = 12;
	int32 NextWorn = 22;

	/** Something rare that can go into a merge. Seldom, one at a time, and soon enough to find the first before the first soul of a boss. */
	int32 KillsSinceCatalyst = 0;
	int32 NextCatalyst = 24;

	/** Until it is enough for a pile. */
	int32 GoldOwed = 0;
};
