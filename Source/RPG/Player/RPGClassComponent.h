#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "RPGClassComponent.generated.h"

struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * The class of the player and its upgrade tree, see docs/CLASSES.md. Puts the numbers of both into URPGStatsComponent.
 * URPGProgressionComponent loads and saves it. Works without Content/Data/Upgrades.json: then there is nothing to buy.
 *
 * There is one point for each level gained, one for the first death of each boss and one for each shrine. Points are never stored, only counted:
 * everything earned minus everything bought.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGClassComponent : public UActorComponent, public IRPGClassSource
{
	GENERATED_BODY()

public:
	URPGClassComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	// IRPGClassSource
	virtual FName GetClassId() const override { return ClassId; }
	virtual int32 GetUpgradePoints() const override;
	virtual bool OwnsUpgrade(FName UpgradeId) const override;
	virtual bool CanBuyUpgrade(FName UpgradeId) const override;
	virtual bool BuyUpgrade(FName UpgradeId) override;
	virtual void ResetUpgrades() override;
	virtual FSimpleMulticastDelegate& OnUpgradesChanged() override { return UpgradesChanged; }

	/** Takes over what a save says. Upgrades that no longer exist, or that nothing leads to, are dropped and give their point back. */
	void Restore(FName InClassId, const TArray<FName>& SavedUpgrades, const TArray<FName>& SavedBosses);
	/** Without the start of the tree, which everyone has. */
	const TArray<FName>& GetOwnedUpgrades() const { return Owned; }
	const TArray<FName>& GetKilledBosses() const { return Bosses; }

	/** How many shrines the character has used. */
	void SetShrines(int32 Count);

	/** The whole tree at once, whatever it costs. For test scripts. */
	void BuyEverything();

	/** After another class was loaded. The player changes its looks. */
	FSimpleMulticastDelegate OnClassChanged;

private:
	void HandleLevelUp(int32 NewLevel);
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);

	/** The row, if it is one of this class. */
	const FRPGUpgradeRow* FindOwnRow(FName UpgradeId) const;
	/** Whether something owned leads to it. */
	bool IsReached(const FRPGUpgradeRow& Row) const;
	int32 GetEarnedPoints() const;
	void ApplyStats();

	FName ClassId;
	TArray<FName> Owned;
	TArray<FName> Bosses;
	int32 Shrines = 0;
	FSimpleMulticastDelegate UpgradesChanged;
};
