#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "RPGProgressionComponent.generated.h"

class URPGInventoryComponent;
class URPGSaveGame;
struct FRPGEnemyKilledEvent;

/** Experience, levels and the save file of the player. Gold and wands belong to the inventory. */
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

private:
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void ApplyLevelStats();
	URPGInventoryComponent* FindInventory() const;

	/** Kept from InitializeComponent until BeginPlay hands the items to the inventory. */
	UPROPERTY(Transient) TObjectPtr<URPGSaveGame> PendingLoad;

	FTimerHandle SaveTimer;
	int32 Level = 1;
	int32 XP = 0;
	bool bReadyToSave = false;
};
