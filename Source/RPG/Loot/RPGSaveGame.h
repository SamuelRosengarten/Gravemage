#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "GameFramework/SaveGame.h"
#include "RPGSaveGame.generated.h"

/** A pile of one item. An empty stack is a free inventory slot. */
USTRUCT()
struct RPG_API FRPGItemStack
{
	GENERATED_BODY()

	UPROPERTY() FName ItemId;
	UPROPERTY() int32 Count = 0;

	bool IsEmpty() const { return Count <= 0 || ItemId.IsNone(); }
};

/** What is true for all characters together. */
UCLASS()
class RPG_API URPGSaveProfile : public USaveGame
{
	GENERATED_BODY()

public:
	/** The class that Continue goes on with. */
	UPROPERTY() FName LastClass;
	/** The save from before there were classes was given to the Mage. It is still on the disk, but nobody reads it again. */
	UPROPERTY() bool bOldSaveCopied = false;
};

/**
 * Saved character. Every class has one of its own, in the slots RPG_<ClassId>_Main and RPG_<ClassId>_Backup.
 * The bytes on disk carry a checksum, because the engine's own loader can crash on damaged files.
 * Readers must still clamp every value and ignore unknown item ids: data files change between versions.
 */
UCLASS()
class RPG_API URPGSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/**
	 * 2 added owned wands. 3 put the attacks into the wands and the wands onto the toolbar. 4 added the way through the world.
	 * 5 added the class, its upgrades and the bosses it has killed. 6 added the open world. 7 turned experience into blood, and the tree is a new one.
	 */
	static constexpr int32 CurrentVersion = 7;
	/**
	 * Of the land, not of the file: raise it when places move. What a save says in numbers of the world is forgotten then, and what it says
	 * in Ids stays: fires, chests, seals. 1 was the row of areas, 2 is the round land with heights.
	 */
	static constexpr int32 CurrentWorld = 2;

	/** Returns null when there is no usable save of this class. Falls back to the backup when the main file is damaged. */
	static URPGSaveGame* LoadFromDisk(FName ClassId);
	bool SaveToDisk();

	/** For the title and the choice of a class. */
	static bool Exists(FName ClassId);
	/** Buries the character of this class for good. Those of the other classes stay. */
	static void DeleteFromDisk(FName ClassId);
	/** Deletes the character of the class and makes the next world begin with a new one. Call it when no world is left that could save. */
	static void BeginNewGame(FName ClassId);

	/** The class to continue with. None when nobody has played yet. */
	static FName GetLastClass();
	static void SetLastClass(FName ClassId);

	/** 0 means that the file did not contain a version. */
	UPROPERTY() int32 SaveVersion = 0;
	/** 0 in saves from before the land had versions. It must stay 0 here: only what differs from it is written. */
	UPROPERTY() int32 WorldVersion = 0;
	UPROPERTY() FName ClassId;
	UPROPERTY() int32 Level = 1;
	/** Towards the next level, until version 7. */
	UPROPERTY() int32 XP = 0;
	UPROPERTY() int32 Blood = 0;
	UPROPERTY() int32 Gold = 0;
	/** Left in the two flasks. Negative for full, as in saves from before there were any. */
	UPROPERTY() int32 LifeSips = -1;
	UPROPERTY() int32 PoolSips = -1;
	/** By slot index. Empty slots are kept so that items do not move. */
	UPROPERTY() TArray<FRPGItemStack> Items;
	/** Any order. The slot comes from the item type. */
	UPROPERTY() TArray<FName> Equipment;

	/** Every owned wand in full, and the originals inside merged ones. Items, Belt and other wands name them by Id. */
	UPROPERTY() TArray<FRPGItemRow> Wands;
	/** On the wall of the anvil. */
	UPROPERTY() TArray<FName> Trophies;
	/** Of the book of the forge. */
	UPROPERTY() TArray<FName> Reactions;
	/** What pays for the ranks of weapons. -1 in saves that kept it in FRPGWandProps::Marrow of their first weapon, or had none yet. */
	UPROPERTY() int32 Marrow = -1;
	/** By toolbar slot. Empty in saves from before version 3. */
	UPROPERTY() TArray<FName> Belt;

	/** Areas and places whose boss is dead, in any order. Each of them is a broken seal. */
	UPROPERTY() TArray<FName> ClearedZones;
	/** The area the character was in. None for a new one, who begins in the first area. */
	UPROPERTY() FName LastZone;

	/** Watchfires that burn, in the order in which they were lit, and the one to go on from. */
	UPROPERTY() TArray<FName> Watchfires;
	UPROPERTY() FName LastWatchfire;
	/** Opened chests, used shrines and Wanderers that were killed once. */
	UPROPERTY() TArray<FName> Found;
	/** What the map shows: one bit for each cell of FRPGMapGrid. */
	UPROPERTY() TArray<uint8> SeenMap;
	/** Where the character died last, and what was left there. */
	UPROPERTY() bool bGrave = false;
	UPROPERTY() FVector2D GraveAt = FVector2D::ZeroVector;
	UPROPERTY() FName GraveWeapon;
	UPROPERTY() int32 GraveGold = 0;
	UPROPERTY() int32 GraveBlood = 0;

	/** Bought nodes of the upgrade tree. */
	UPROPERTY() TArray<FName> Upgrades;
	/** Enemy ids. The first death of each gave a point for the tree. */
	UPROPERTY() TArray<FName> KilledBosses;
	/** The path of the class's art, a row of ClassArts.json, and whether the choice is open. None and false in saves from before there were any. */
	UPROPERTY() FName ArtPath;
	UPROPERTY() bool bArtPathsOpen = false;
};
