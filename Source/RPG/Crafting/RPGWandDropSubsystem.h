#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGWandDropSubsystem.generated.h"

struct FRPGEnemyKilledEvent;

/**
 * Lets enemies leave wands behind, or whatever weapon the player's class uses, by Content/Data/WandDrops.json. Wands are what the whole game is about, so they do not depend
 * on luck: every few kills one drops for certain, and none is repeated until every other one has been seen.
 * Each wand is rolled when it falls. What lies on the ground is exactly what is picked up.
 */
UCLASS()
class RPG_API URPGWandDropSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** Rolls a wand of this base and throws it on the ground. */
	void DropWand(FName BaseId, ERPGRarity Rarity, const FVector& Location, const FVector& Direction) const;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	/** Every chest holds a weapon. */
	void HandleChestOpened(FName LootTableId, const FVector& Location);
	/** The next base that has not been seen for the longest time. NAME_None when the row has none for this level. */
	FName PickBase(const FRPGWandDropRow& Row);
	static ERPGRarity PickRarity(const FRPGWandDropRow& Row);
	int32 GetPlayerLevel() const;

	/** By row of WandDrops.json. */
	TMap<FName, int32> KillsLeft;
	/** Bases that have dropped since the last time all of them had. */
	TSet<FName> Seen;
	FName LastBase;
};
