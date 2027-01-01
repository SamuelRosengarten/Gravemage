#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "RPGProgressionComponent.generated.h"

class URPGClassComponent;
class URPGInventoryComponent;
class URPGSaveGame;
struct FRPGEnemyKilledEvent;

/** The way through the world, as it is saved. URPGWorldProgressComponent gives it its meaning. */
struct FRPGWorldRecord
{
	/** Areas whose boss is dead. */
	TArray<FName> Cleared;
	/** The area to go on in. None for a new character. */
	FName LastZone;

	// Of an open world
	TArray<FName> Watchfires;
	FName LastWatchfire;
	/** Opened chests and used shrines. */
	TArray<FName> Found;
	TArray<uint8> SeenMap;
	FRPGGrave Grave;
};

/** Experience, levels and the save file of the player. Gold and wands belong to the inventory, the class and its upgrades to URPGClassComponent. */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGProgressionComponent : public UActorComponent, public IRPGProgressSource
{
	GENERATED_BODY()

public:
	static constexpr int32 MaxLevel = 30;

	URPGProgressionComponent();

	virtual void InitializeComponent() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	/** At the maximum level XP equals XPToNext. */
	virtual FRPGProgressView GetProgress() const override;

	/** Experience needed to go from Level to the next one. */
	static int32 GetXPToNext(int32 Level);

	void AddXP(int32 Amount);

	/** Saves shortly after the last request, so that a series of changes writes the file once. */
	void RequestSave();
	void SaveNow();

	/** Saves the character and goes on as that of another class, or as a new one when it has none. In place, for the console. */
	void SwitchClass(FName ClassId);

	/** Known before any BeginPlay, like the level. */
	const FRPGWorldRecord& GetWorldRecord() const { return WorldRecord; }
	/** Also asks for a save, unless it can wait for the next one. */
	void SetWorldRecord(const FRPGWorldRecord& InRecord, bool bSave = true);

private:
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void ApplyLevelStats();
	/** The level, the way through the world and the class. The items wait in PendingLoad. */
	void ReadSave(FName ClassId);
	void HandOverItems();
	/** Every shrine gives a point for the tree. */
	int32 CountShrines() const;
	void FillUp();
	URPGClassComponent* FindClassComponent() const;
	URPGInventoryComponent* FindInventory() const;

	/** Kept from InitializeComponent until BeginPlay hands the items to the inventory. Empty for a new character. */
	UPROPERTY(Transient) TObjectPtr<URPGSaveGame> PendingLoad;

	FRPGWorldRecord WorldRecord;
	FTimerHandle SaveTimer;
	int32 Level = 1;
	int32 XP = 0;
	bool bReadyToSave = false;
};
