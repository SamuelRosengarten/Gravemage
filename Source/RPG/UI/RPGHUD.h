#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "GameFramework/HUD.h"
#include "RPGHUD.generated.h"

class URPGShellComponent;
class SWidget;
class URPGHealthComponent;
class URPGInventoryComponent;
class URPGStatsComponent;

/** How a floating number looks. */
enum class ERPGNumberStyle : uint8
{
	Normal,
	Critical,
	/** Damage that the player takes. */
	OnPlayer,
	Healing,
	/** Mana, or whatever the class pays with. */
	Resource
};

/** Everything the overlay draws that is not read directly from the player. Times are real seconds, unaffected by hit-stop. */
struct FRPGHudState
{
	struct FDamageNumber
	{
		FVector Location = FVector::ZeroVector;
		FString Text;
		double StartTime = -1000.0;
		float Drift = 0.f;
		ERPGNumberStyle Style = ERPGNumberStyle::Normal;
	};

	struct FFeedEntry
	{
		FName ItemId;
		int32 Count = 0;
		double Time = 0.0;
	};

	/** The bar over an enemy that was hurt a moment ago. */
	struct FFoeBar
	{
		TWeakObjectPtr<AActor> Actor;
		double Time = 0.0;
		float Trail = 1.f;
	};

	struct FNotice
	{
		FString Text;
		double Time = 0.0;
	};

	static constexpr int32 MaxDamageNumbers = 40;
	static constexpr double DamageNumberLife = 0.9;
	static constexpr int32 MaxFeedEntries = 4;
	static constexpr double FeedLife = 3.5;
	/** Few and short, because they appear during fights. */
	static constexpr int32 MaxNotices = 2;
	static constexpr double NoticeLife = 3.0;
	static constexpr double FoeBarLife = 3.0;
	static constexpr int32 MaxFoeBars = 24;
	/** How long the words of the oath stand beside the seal after each change. */
	static constexpr double WordsLife = 5.0;
	static constexpr double ZoneCardLife = 4.5;
	static constexpr double LevelUpLife = 2.8;

	/** Fixed pool, reused in a ring. */
	TArray<FDamageNumber> DamageNumbers;
	/** Oldest first. */
	TArray<FFeedEntry> Feed;
	TArray<FNotice> Notices;
	TArray<FFoeBar> Foes;
	/** When each message was last shown, so that a standing problem is not announced all the time. */
	TMap<FString, double> NoticeTimes;

	TWeakObjectPtr<AActor> Boss;
	FString BossName;
	double BossTime = 0.0;
	float BossTrail = 1.f;

	FString ZoneName;
	double ZoneTime = -1000.0;
	int32 LevelReached = 0;
	double LevelUpTime = -1000.0;

	/** When each wand finished its cooldown, for the flare. */
	double WandReadyTimes[RPGWandBelt::AttackCount] = { -1000.0, -1000.0 };
	bool bWandCooling[RPGWandBelt::AttackCount] = {};

	bool bDead = false;
	double DeathTime = 0.0;
	double PlayerHitTime = -1000.0;

	/** Smoothed fractions. */
	float Health = 1.f;
	float Mana = 1.f;
	/** Waits a moment after a hit and then follows Health, to show what the last hits took. */
	float HealthTrail = 1.f;
	/** Of the maximum health. */
	float Shield = 0.f;
	double HealTime = -1000.0;

	/** What the wand of the pressed key costs, or else the one of the first key. 0 when there is enough. */
	float ManaNeeded = 0.f;
	/** The last time a key was pressed without the mana for its wand. */
	double ManaRefusedTime = -1000.0;
	/** The last time an attack was paid for, and that a fight gave fury or resolve. */
	double ManaSpentTime = -1000.0;
	double ManaGainedTime = -1000.0;

	/** As it was in the last frame. Everything in it stays empty while nothing implements IRPGOathSource. */
	FRPGOathView Oath;
	/** Smoothed, 0 to 3. */
	float Fervour = 0.f;
	double OathWordsTime = -1000.0;
	double OathStepTime = -1000.0;
	double OathBrokenTime = -1000.0;

	/** The line of experience runs full before the next level appears. 0 before the first frame. */
	int32 LevelShown = 0;
	float XP = 0.f;
	double XPGainTime = -1000.0;
	double LevelFillTime = -1000.0;
};

/** Collects game events and shows the Slate overlay and inventory window. */
UCLASS()
class RPG_API ARPGHUD : public AHUD
{
	GENERATED_BODY()

public:
	ARPGHUD();

	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	const FRPGHudState& GetState() const { return State; }
	double GetRealTime() const;

	/** All of these are null while there is no pawn or the feature is missing. */
	URPGHealthComponent* GetPlayerHealth() const;
	URPGStatsComponent* GetPlayerStats() const;
	URPGInventoryComponent* GetPlayerInventory() const;
	const IRPGSpellSource* GetSpellSource() const;
	const IRPGProgressSource* GetProgressSource() const;
	const IRPGOathSource* GetOathSource() const;
	/** Title, pause, settings, hints and the end of the demo. */
	const URPGShellComponent* GetShell() const { return Shell; }
	/** Celebrates the current level once more, for tests. The game's own level does not change. */
	void ReplayLevelUp();

private:
	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleBossState(AActor* Boss, FName EnemyId, bool bActive);
	void HandleZoneEntered(FName ZoneId);
	void HandleItemPickedUp(FName ItemId, int32 Count);
	void HandleLevelUp(int32 NewLevel);
	void HandleNotification(const FText& Message);

	void AddNumber(const FVector& Location, const FString& Text, ERPGNumberStyle Style);
	/** Compares health or mana with the last frame and shows a number for potions and the like. Nobody announces those. */
	void ShowRestored(float Value, float MaxValue, float& LastValue, float& LastMax, ERPGNumberStyle Style);
	void TrackWandCooldowns();
	void TrackManaNeeded();
	void TrackOath(float RealDelta);
	void TrackFoes(float RealDelta);
	void TrackExperience(float RealDelta);
	/** Aiming mark in the size of the interface pixels. */
	void UpdateCursor();

	/** The HUD and its windows, unless something hides them. */
	bool IsHudVisible() const;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGShellComponent> Shell;

	FRPGHudState State;
	int32 NextDamageNumber = 0;
	double LastTickTime = 0.0;
	float LastHealth = 0.f;
	float LastMana = 0.f;
	/** 0 means that the last value says nothing, as after a death. */
	float LastMaxHealth = 0.f;
	float LastMaxMana = 0.f;
	int32 CursorScale = 0;
	TSharedPtr<SWidget> Overlay;
	TSharedPtr<SWidget> InventoryPanel;
	TSharedPtr<SWidget> CraftingPanel;
};
