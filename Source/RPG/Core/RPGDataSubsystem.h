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
	const FRPGClassRow* FindClass(FName Id) const;
	const FRPGArtRow* FindArtRow(FName Id) const { return Arts.Find(Id); }
	/** The first row of this kind for a class. */
	const FRPGArtRow* FindArt(FName ClassId, ERPGArtKind Kind) const;
	/** In the order of the file. */
	TArray<FName> ListPaths(FName ClassId) const;
	const FRPGUpgradeRow* FindUpgrade(FName Id) const;
	const FRPGOathRow* FindOath(FName Id) const { return Oaths.Find(Id); }
	/** In the order of the file, for all families. */
	const TArray<FName>& GetOathIds() const { return OathIds; }
	const FRPGTrophyRow* FindTrophy(FName Id) const { return Trophies.Find(Id); }
	/** In the order of the file. */
	const TArray<FName>& GetTrophyIds() const { return TrophyIds; }
	/** In the order of the files. Upgrades of all classes: compare ClassId. */
	const TArray<FName>& GetClassIds() const { return ClassIds; }
	const TArray<FName>& GetUpgradeIds() const { return UpgradeIds; }
	const FRPGLootTableRow* FindLootTable(FName Id) const { return LootTables.Find(Id); }
	/** The table that claims the enemy, otherwise the table called FallbackId. */
	const FRPGLootTableRow* FindLootTableForEnemy(FName EnemyId, FName FallbackId) const;
	const FRPGZoneRow* FindZone(FName Id) const { return Zones.Find(Id); }

	const FRPGFusionRow* FindFusion(FName Id) const { return Fusions.Find(Id); }
	/** How this enemy drops wands, or null when it never does. */
	const FRPGWandDropRow* FindWandDrop(FName EnemyId, FName LootTableId) const;
	/** The weapons of this family that the row can leave behind, those of the pools when it has none of its own. */
	TArray<FName> ListWandDrops(const FRPGWandDropRow& Row, ERPGWeaponFamily Family) const;

	/** Makes a crafted row findable by its Id. Registering an Id again updates the row in place. */
	const FRPGSpellRow* RegisterSpell(const FRPGSpellRow& Row);
	const FRPGItemRow* RegisterItem(const FRPGItemRow& Row);

	/** Ids in file order. Crafted rows are not listed. */
	const TArray<FName>& GetSpellIds() const { return SpellIds; }
	const TArray<FName>& GetFusionIds() const { return FusionIds; }
	const TArray<FName>& GetZoneIds() const { return ZoneIds; }

	// The journey. Areas of a biome that have no stage yet are left out of it.
	/** The file of an area that was composed by hand, or empty. */
	static FString FindStageFile(FName ZoneId);
	/** Also true for an open world. */
	bool HasStage(FName ZoneId) const { return Stages.Contains(ZoneId); }
	/** The places of an open world whose stages exist, or null when the zone is not one. */
	const TArray<FRPGPlaceRow>* FindWorld(FName ZoneId) const;
	/** A place of any open world. */
	const FRPGPlaceRow* FindPlace(FName PlaceId) const;
	/** In the order of their files. */
	const TArray<FRPGWandererRow>& GetWanderers() const { return Wanderers; }
	const TArray<FRPGSceneryRow>& GetScenery() const { return Scenery; }
	const TArray<FRPGNightEventRow>& GetNightEvents() const { return NightEvents; }
	/** The open world that a place belongs to, or None. */
	FName FindWorldOf(FName PlaceId) const;
	/** Where a new character begins. */
	FName GetFirstZone() const;
	/** Where the exit of an area leads, or None when the journey ends there. */
	FName GetNextZone(FName ZoneId) const;
	/** The last area of a biome that can be played. After its boss comes the end screen. */
	bool EndsBiome(FName ZoneId) const;

private:
	UPROPERTY() TMap<FName, FRPGSpellRow> Spells;
	UPROPERTY() TMap<FName, FRPGEnemyRow> Enemies;
	UPROPERTY() TMap<FName, FRPGItemRow> Items;
	UPROPERTY() TMap<FName, FRPGLootTableRow> LootTables;
	UPROPERTY() TMap<FName, FRPGZoneRow> Zones;
	UPROPERTY() TMap<FName, FRPGFusionRow> Fusions;
	UPROPERTY() TMap<FName, FRPGWandDropRow> WandDrops;
	UPROPERTY() TMap<FName, FRPGClassRow> Classes;
	UPROPERTY() TMap<FName, FRPGUpgradeRow> Upgrades;
	UPROPERTY() TMap<FName, FRPGOathRow> Oaths;
	UPROPERTY() TMap<FName, FRPGArtRow> Arts;
	UPROPERTY() TMap<FName, FRPGTrophyRow> Trophies;
	UPROPERTY() TMap<FName, FRPGWorldRows> Worlds;
	UPROPERTY() TArray<FRPGWandererRow> Wanderers;
	UPROPERTY() TArray<FRPGSceneryRow> Scenery;
	UPROPERTY() TArray<FRPGNightEventRow> NightEvents;
	TArray<FName> OathIds;
	TArray<FName> TrophyIds;
	TArray<FName> ClassIds;
	TArray<FName> ArtIds;
	TArray<FName> UpgradeIds;

	/** Allocated one by one, because growing a map of rows would move the ones that callers hold. */
	TMap<FName, TSharedPtr<FRPGSpellRow>> CraftedSpells;
	TMap<FName, TSharedPtr<FRPGItemRow>> CraftedItems;

	TArray<FName> SpellIds;
	TArray<FName> ZoneIds;
	/** Areas with a stage file. */
	TSet<FName> Stages;
	TArray<FName> FusionIds;
};
