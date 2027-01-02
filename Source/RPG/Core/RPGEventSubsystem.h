#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGEventSubsystem.generated.h"

class APawn;
class UPrimitiveComponent;
struct FHitResult;

/** An attack lands or passes somewhere. Said once for each blow, for scenery that shakes, falls, burns and freezes. */
struct FRPGWorldStrike
{
	/** The centre, at the height of a body. */
	FVector Location = FVector::ZeroVector;
	/** Zero when it goes all ways. */
	FVector Direction = FVector::ZeroVector;
	float Radius = 100.f;
	/** Degrees around Direction. */
	float Arc = 360.f;
	ERPGElement Element = ERPGElement::Physical;
	/** Inside of the struct up to four, so that a fight allocates nothing. */
	TArray<ERPGElement, TInlineAllocator<4>> Infusions;
	/** 0.5 is the bite of a field, 1 a light blow, 3 a finisher, 6 a giant blast. */
	float Force = 1.f;
	/** A projectile, a beam or a charging body that hit something solid right there. */
	bool bDirect = false;
	/** Only when bDirect: what was hit, which instance of it, and where its surface looks. */
	TWeakObjectPtr<UPrimitiveComponent> Component;
	int32 Instance = INDEX_NONE;
	FVector Normal = FVector::ZeroVector;
	TWeakObjectPtr<AActor> Instigator;
};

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
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnPlaceEntered, FName /*PlaceId*/);
/** Something that happens in the night and runs against the clock. For the map, the HUD and the sound. */
struct FRPGNightEventView
{
	/** Row of Events.json. */
	FName Id;
	FString Name;
	/** What there is to do now. Changes on the way. */
	FText Task;
	FLinearColor Color = FLinearColor::White;
	/** Where it is, for the sign on the map and at the edge of the screen. It has no place when bEverywhere is set. */
	FVector2D At = FVector2D::ZeroVector;
	bool bEverywhere = false;
	float Seconds = 60.f;
	float SecondsLeft = 60.f;
	/** The clock stands still, for example while the player fights for it. */
	bool bPaused = false;
	/** So many of so many. Goal is 0 when nothing is counted. */
	int32 Count = 0;
	int32 Goal = 0;
};

enum class ERPGNightEventStep : uint8
{
	Begins,
	/** The task, the count or the place is another one. */
	Changes,
	Won,
	Lost,
	/** Nobody came. */
	Ignored
};

DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnNightEvent, const FRPGNightEventView&, ERPGNightEventStep);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnChestOpened, FName /*LootTableId*/, const FVector& /*Location*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnItemPickedUp, FName /*ItemId*/, int32 /*Count*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnLevelUp, int32 /*NewLevel*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnNotification, const FText&);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnSoundCue, FName /*Cue*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnSoundCueAt, FName /*Cue*/, const FVector& /*Location*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnWorldStruck, const FRPGWorldStrike&);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnHitStop, float /*RealSeconds*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnTitleScreen, bool /*bShown*/);

/** What the level of an enemy does to the numbers of its row. */
struct FRPGEnemyStrength
{
	float Health = 1.f;
	float Damage = 1.f;
	float XP = 1.f;
};
DECLARE_DELEGATE_RetVal_OneParam(FRPGEnemyStrength, FRPGGetEnemyStrength, const FVector& /*Location*/);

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
	/** Broadcast by World when the player walks from one place of an open world into the next. Heard by UI and Audio. */
	FRPGOnPlaceEntered OnPlaceEntered;
	/** Broadcast by World. Heard by UI. The clock is only in NightEvent, which is unset when nothing happens. */
	FRPGOnNightEvent OnNightEvent;
	TOptional<FRPGNightEventView> NightEvent;
	/** How often the dead leave something behind. Set by World under a red moon, read by Loot. */
	int32 LootRolls = 1;
	/** How many regular enemies may be awake at the same time. Set by World in an open world, read by Enemies. 0 for no limit. */
	int32 MostAwake = 0;
	/** Broadcast by World. Heard by Loot, which rolls the table, and by Crafting, which adds a weapon. */
	FRPGOnChestOpened OnChestOpened;
	/** Broadcast by Loot. Heard by UI. */
	FRPGOnItemPickedUp OnItemPickedUp;
	/** Broadcast by Progression. Heard by Magic (unlocks) and UI. */
	FRPGOnLevelUp OnLevelUp;
	/** Anyone may ask for a sound by name: Click, Hover, ItemPlace, MenuOpen, MenuClose, MergeCharge, MergeSuccess. Heard by Audio. */
	FRPGOnSoundCue OnSoundCue;
	static void PlayCue(const UObject* WorldContext, FName Cue);
	/** The same for what happens somewhere in the world: it fades with the distance. */
	FRPGOnSoundCueAt OnSoundCueAt;
	static void PlayCueAt(const UObject* WorldContext, FName Cue, const FVector& Location);
	/** Broadcast by Magic when a heavy blow lands: the game should freeze for a moment. Heard by Gore, which owns the time. */
	FRPGOnHitStop OnHitStop;
	/** Broadcast by Magic and Enemies through StrikeWorld. Heard by World. */
	FRPGOnWorldStruck OnWorldStruck;
	/** Fills in a strike and broadcasts it. Does nothing while nobody listens. Direct is what a shot ran into, or null. */
	static void StrikeWorld(const UObject* WorldContext, const FVector& Location, const FVector& Direction, float Radius, float Arc, ERPGElement Element,
		TConstArrayView<ERPGElement> Infusions, float Force, AActor* Instigator, const FHitResult* Direct = nullptr);
	/** Broadcast by UI. Heard by Audio. */
	FRPGOnTitleScreen OnTitleScreen;
	/** Anyone may broadcast a short on-screen message. */
	/** From the window of the watchfire: the player wants to rest now. */
	FSimpleMulticastDelegate OnRestWanted;

	FRPGOnNotification OnNotification;

	/** Rectangles with solid ground at Z = 0, set by World for areas with a river or an abyss. Empty means ground everywhere. */
	TArray<FBox2D> Floors;
	/** What burns and what flows in the places of an open world that are there now, set by World. Heard by Audio. */
	TArray<FVector> Flames;
	TArray<FBox> Waters;

	bool HasFloor(const FVector& Point) const
	{
		return Floors.IsEmpty() || Floors.ContainsByPredicate([&Point](const FBox2D& Floor) { return Floor.IsInsideOrOn(FVector2D(Point)); });
	}

	/** Who stands and fights for the player, such as the raised dead of the Summoner. They join and leave by themselves. Read by Enemies. */
	TArray<TWeakObjectPtr<APawn>> Servants;

	/** Bound by Enemies during world subsystem initialization, executed by World. */
	FRPGSpawnEnemy SpawnEnemy;
	/** Bound by World in an open world, asked by Enemies for everyone who is spawned, minions included. Not bound: as in the row. */
	FRPGGetEnemyStrength GetEnemyStrength;
};
