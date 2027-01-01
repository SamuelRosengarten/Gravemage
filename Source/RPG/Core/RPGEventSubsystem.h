#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGEventSubsystem.generated.h"

struct FRPGEnemyKilledEvent
{
	FName EnemyId;
	FName LootTableId;
	FVector Location = FVector::ZeroVector;
	int32 XP = 0;
	bool bBoss = false;
	/** The hit that killed it: element, knockback direction and size of the overkill drive the gore. */
	FRPGDamageInfo KillingBlow;
	/** Still valid while the event is broadcast. Enemies keep the corpse for a few seconds; Gore may hide it. */
	TWeakObjectPtr<AActor> Enemy;
};

DECLARE_MULTICAST_DELEGATE_ThreeParams(FRPGOnDamageDealt, AActor* /*Victim*/, const FRPGDamageInfo&, float /*Applied*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnEnemyKilled, const FRPGEnemyKilledEvent&);
DECLARE_MULTICAST_DELEGATE_ThreeParams(FRPGOnBossStateChanged, AActor* /*Boss*/, FName /*EnemyId*/, bool /*bActive*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnZoneEntered, FName /*ZoneId*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnItemPickedUp, FName /*ItemId*/, int32 /*Count*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnLevelUp, int32 /*NewLevel*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnNotification, const FText&);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnSoundCue, FName /*Cue*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnHitStop, float /*RealSeconds*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnTitleScreen, bool /*bShown*/);
DECLARE_DELEGATE_RetVal_TwoParams(AActor*, FRPGSpawnEnemy, FName /*EnemyId*/, const FTransform&);

/** The only link between feature folders. Features broadcast and listen here and never include each other. */
UCLASS()
class RPG_API URPGEventSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	static URPGEventSubsystem* Get(const UObject* WorldContext);

	/** Broadcast by URPGHealthComponent. Heard by UI and Gore. */
	FRPGOnDamageDealt OnDamageDealt;
	/** Broadcast by Enemies. Heard by Loot, Progression, World and Gore. */
	FRPGOnEnemyKilled OnEnemyKilled;
	/** Broadcast by Enemies when a boss fight starts and ends. Heard by UI. */
	FRPGOnBossStateChanged OnBossStateChanged;
	/** Broadcast by World. Heard by UI. */
	FRPGOnZoneEntered OnZoneEntered;
	/** Broadcast by Loot. Heard by UI. */
	FRPGOnItemPickedUp OnItemPickedUp;
	/** Broadcast by Progression. Heard by Magic (unlocks) and UI. */
	FRPGOnLevelUp OnLevelUp;
	/** Anyone may ask for a sound by name: Click, Hover, ItemPlace, MenuOpen, MenuClose, MergeCharge, MergeSuccess. Heard by Audio. */
	FRPGOnSoundCue OnSoundCue;
	static void PlayCue(const UObject* WorldContext, FName Cue);
	/** Broadcast by Magic when a heavy blow lands: the game should freeze for a moment. Heard by Gore, which owns the time. */
	FRPGOnHitStop OnHitStop;
	/** Broadcast by UI. Heard by Audio. */
	FRPGOnTitleScreen OnTitleScreen;
	/** Anyone may broadcast a short on-screen message. */
	FRPGOnNotification OnNotification;

	/** Rectangles with solid ground at Z = 0, set by World for areas with a river or an abyss. Empty means ground everywhere. */
	TArray<FBox2D> Floors;

	bool HasFloor(const FVector& Point) const
	{
		return Floors.IsEmpty() || Floors.ContainsByPredicate([&Point](const FBox2D& Floor) { return Floor.IsInsideOrOn(FVector2D(Point)); });
	}

	/** Bound by Enemies during world subsystem initialization, executed by World. */
	FRPGSpawnEnemy SpawnEnemy;
};
