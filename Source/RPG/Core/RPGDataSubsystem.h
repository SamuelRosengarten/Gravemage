#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "RPGDataSubsystem.generated.h"

/**
 * Game data, loaded once from Content/Data/*.json, plus the wands and spells that the player has crafted.
 * Returned pointers live as long as the game instance.
 */
UCLASS()
class RPG_API URPGDataSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static const URPGDataSubsystem* Get(const UObject* WorldContext);
	/** Only for registering crafted rows. */
	static URPGDataSubsystem* GetMutable(const UObject* WorldContext);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** Simple and fused spells. */
	const FRPGSpellRow* FindSpell(FName Id) const;
	const FRPGEnemyRow* FindEnemy(FName Id) const { return Enemies.Find(Id); }
	/** Items from the data file and owned wands. */
	const FRPGItemRow* FindItem(FName Id) const;
	const FRPGLootTableRow* FindLootTable(FName Id) const { return LootTables.Find(Id); }
	/** The table that claims the enemy, otherwise the table called FallbackId. */
	const FRPGLootTableRow* FindLootTableForEnemy(FName EnemyId, FName FallbackId) const;
	const FRPGZoneRow* FindZone(FName Id) const { return Zones.Find(Id); }

	const FRPGFusionRow* FindFusion(FName Id) const { return Fusions.Find(Id); }
	/** How this enemy drops wands, or null when it never does. */
	const FRPGWandDropRow* FindWandDrop(FName EnemyId, FName LootTableId) const;

	/** Makes a crafted row findable by its Id. Registering an Id again updates the row in place. */
	const FRPGSpellRow* RegisterSpell(const FRPGSpellRow& Row);
	const FRPGItemRow* RegisterItem(const FRPGItemRow& Row);

	/** Ids in file order. Crafted rows are not listed. */
	const TArray<FName>& GetSpellIds() const { return SpellIds; }
	const TArray<FName>& GetFusionIds() const { return FusionIds; }
	const TArray<FName>& GetZoneIds() const { return ZoneIds; }

private:
	UPROPERTY() TMap<FName, FRPGSpellRow> Spells;
	UPROPERTY() TMap<FName, FRPGEnemyRow> Enemies;
	UPROPERTY() TMap<FName, FRPGItemRow> Items;
	UPROPERTY() TMap<FName, FRPGLootTableRow> LootTables;
	UPROPERTY() TMap<FName, FRPGZoneRow> Zones;
	UPROPERTY() TMap<FName, FRPGFusionRow> Fusions;
	UPROPERTY() TMap<FName, FRPGWandDropRow> WandDrops;

	/** Allocated one by one, because growing a map of rows would move the ones that callers hold. */
	TMap<FName, TSharedPtr<FRPGSpellRow>> CraftedSpells;
	TMap<FName, TSharedPtr<FRPGItemRow>> CraftedItems;

	TArray<FName> SpellIds;
	TArray<FName> ZoneIds;
	TArray<FName> FusionIds;
};
