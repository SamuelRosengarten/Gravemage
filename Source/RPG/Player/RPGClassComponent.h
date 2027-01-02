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

	// The art of the class, see Classes/RPGClassArtComponent.h, which follows what is kept here

	/** From the save, after Restore. Saves from before there were paths say None and false. */
	void RestoreArt(FName PathId, bool bOpen);
	FName GetArtPath() const { return ArtPath; }
	void SetArtPath(FName PathId);
	/** The choice of a path is open from the first death of a boss on. */
	bool AreArtPathsOpen() const { return bArtPathsOpen; }
	void OpenArtPaths();
	/** What the nodes that are owned add to the numbers of the art. */
	const TMap<FName, float>& GetArtNumbers() const { return ArtNumbers; }

	/**
	 * Life from harm that the player has dealt: the only way to take any. All sources together are capped at 3% of that harm and at 2% of
	 * the full life in a second (docs/POWER.md, rule 6). Share is what the source gives on its own. Returns the life that came back.
	 */
	float StealLife(float Applied, float Share);
	/** The same for whoever only knows an actor. Does nothing for anybody who is not the player. */
	static float StealLife(AActor* Thief, float Applied, float Share);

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
	/** What the tree gives for a blow that landed. */
	void RewardBlow(const FRPGDamageInfo& Info);
	/** The last stand. */
	bool HandleDeathsDoor(const FRPGDamageInfo& Info);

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
	/** Its one chance until the next fire is used up. */
	bool bStood = false;
	double NextThief = 0.0;
	double NextBreath = 0.0;
	FName ArtPath;
	bool bArtPathsOpen = false;
	TMap<FName, float> ArtNumbers;
	/** Life that may still be stolen now, as a share of all life, and when that was worked out. */
	float Thirst = 0.f;
	double ThirstAt = -1000.0;
	FSimpleMulticastDelegate UpgradesChanged;
};
