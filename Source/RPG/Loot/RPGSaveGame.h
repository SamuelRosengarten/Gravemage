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

/**
 * Saved character. The bytes on disk carry a checksum, because the engine's own loader can crash on damaged files.
 * Readers must still clamp every value and ignore unknown item ids: data files change between versions.
 */
UCLASS()
class RPG_API URPGSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	/** 2 added owned wands. 3 put the attacks into the wands and the wands onto the toolbar. */
	static constexpr int32 CurrentVersion = 3;

	/** Returns null when there is no usable save. Falls back to the backup when the main file is damaged. */
	static URPGSaveGame* LoadFromDisk();

	bool SaveToDisk();

	/** 0 means that the file did not contain a version. */
	UPROPERTY() int32 SaveVersion = 0;
	UPROPERTY() int32 Level = 1;
	UPROPERTY() int32 XP = 0;
	UPROPERTY() int32 Gold = 0;
	/** By slot index. Empty slots are kept so that items do not move. */
	UPROPERTY() TArray<FRPGItemStack> Items;
	/** Any order. The slot comes from the item type. */
	UPROPERTY() TArray<FName> Equipment;

	/** Every owned wand in full, and the originals inside merged ones. Items, Belt and other wands name them by Id. */
	UPROPERTY() TArray<FRPGItemRow> Wands;
	/** By toolbar slot. Empty in saves from before version 3. */
	UPROPERTY() TArray<FName> Belt;
};
