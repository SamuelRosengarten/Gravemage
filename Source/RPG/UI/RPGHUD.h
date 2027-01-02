#pragma once

#include "CoreMinimal.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "GameFramework/HUD.h"
#include "UI/Art/RPGNightPaint.h"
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
	/** How long the words of the oath hang under the block after each change. */
	static constexpr double WordsLife = 5.0;
	static constexpr double WordsUnroll = 0.3;
	static constexpr double WordsRollUp = 0.5;
	static constexpr double ZoneCardLife = 4.5;
	static constexpr double PlaceCardLife = 3.2;
	/** Whoever walks to and fro between two places is not told each time. */
	static constexpr double PlaceRest = 60.0;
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
	/** The visual of its row, for its face. */
	FName BossFace;
	double BossTime = 0.0;
	float BossTrail = 1.f;

	/** An area, or a place of an open world. */
	FString ZoneName;
	double ZoneTime = -1000.0;
	double ZoneLife = ZoneCardLife;
	int32 LevelReached = 0;
	double LevelUpTime = -1000.0;

	/** When the weapon's own attack could be used again, for the flare. */
	double AttackReadyTime = -1000.0;
	bool bAttackCooling = false;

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

	/** Smoothed, as health is. The trail waits a moment. */
	float Stamina = 1.f;
	float StaminaTrail = 1.f;
	double StaminaTime = -1000.0;
	/** Counts up to what is carried. Negative before the first frame. */
	float BloodShown = -1.f;
	int32 Blood = 0;
	double BloodTime = -1000.0;

	/** The last time a key was pressed without the mana for its wand. */
	double ManaRefusedTime = -1000.0;
	/** The last time an attack was paid for, and that a fight gave fury or resolve. */
	double ManaSpentTime = -1000.0;
	double ManaGainedTime = -1000.0;

	/** The event of the night, or the last one. Its clock is read every frame. */
	FRPGNightEventView Night;
	bool bNightRuns = false;
	double NightBeginTime = -1000.0;
	double NightCountTime = -1000.0;
	/** Only for an end that was won or lost. */
	double NightEndTime = -1000.0;
	bool bNightWon = false;
	FString NightWords;
	/** How far the clock of the event has come down, 0 to 1. */
	float NightShown = 0.f;

	/** A watchfire, a rest or a seal. */
	FRPGSignView Sign;
	double SignTime = -1000.0;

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
	const IRPGBodySource* GetBodySource() const;
	const IRPGFlaskSource* GetFlaskSource() const;
	const IRPGFireSource* GetFireSource() const;
	/** How far the posture of somebody is worn down: 0 stands firm, 1 is broken. */
	static float GetStrain(const AActor* Who);
	/** Title, pause, settings, hints and the end of the demo. */
	const URPGShellComponent* GetShell() const { return Shell; }
	/** Celebrates the current level once more, for tests. The game's own level does not change. */
	void ReplayLevelUp();

private:
	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleBossState(AActor* Boss, FName EnemyId, bool bActive);
	void HandleZoneEntered(FName ZoneId);
	void HandlePlaceEntered(FName PlaceId);
	void HandleNightEvent(const FRPGNightEventView& Event, ERPGNightEventStep Step);
	void HandleItemPickedUp(FName ItemId, int32 Count);
	void HandleLevelUp(int32 NewLevel);
	void HandleNotification(const FText& Message);

	/** Watchfires, rests and seals have a sign instead of a line. False for any other message. */
	bool ShowSign(const FText& Message);
	/** The message of this frame, which then does not appear as a line of its own. */
	FString TakeNotice();
	void AddNumber(const FVector& Location, const FString& Text, ERPGNumberStyle Style);
	/** Compares health or mana with the last frame and shows a number for potions and the like. Nobody announces those. */
	void ShowRestored(float Value, float MaxValue, float& LastValue, float& LastMax, ERPGNumberStyle Style);
	void TrackAttack();
	void TrackRefusal();
	void TrackBody(float RealDelta);
	void TrackFoes(float RealDelta);
	void TrackExperience(float RealDelta);
	void TrackNight(float RealDelta);
	/** Aiming mark in the size of the interface pixels. */
	void UpdateCursor();

	/** The HUD and its windows, unless something hides them. */
	bool IsHudVisible() const;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGShellComponent> Shell;

	FRPGHudState State;
	int32 NextDamageNumber = 0;
	FString LastNotice;
	double LastNoticeTime = -1000.0;
	TMap<FName, double> PlaceTimes;
	double LastTickTime = 0.0;
	float LastHealth = 0.f;
	float LastMana = 0.f;
	/** 0 means that the last value says nothing, as after a death. */
	float LastMaxHealth = 0.f;
	float LastMaxMana = 0.f;
	int32 CursorScale = 0;
	TSharedPtr<SWidget> Overlay;
	TSharedPtr<SWidget> Minimap;
	TSharedPtr<SWidget> ArtGauge;
	TSharedPtr<SWidget> InventoryPanel;
	TSharedPtr<SWidget> CraftingPanel;
	TSharedPtr<SWidget> TryPanel;
};
