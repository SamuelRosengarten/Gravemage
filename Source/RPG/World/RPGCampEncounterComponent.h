#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGEventSubsystem.h"
#include "Misc/Optional.h"
#include "World/RPGEncounterComponent.h"
#include "RPGCampEncounterComponent.generated.h"

class URPGBarrierComponent;
class URPGOpenWorldComponent;
class USceneComponent;
struct FRPGPlace;
struct FStreamableHandle;

/** The boss of a place is dead. */
DECLARE_DELEGATE_OneParam(FRPGOnPlaceFreed, FName /*PlaceId*/);
DECLARE_DELEGATE_TwoParams(FRPGOnWandererKilled, FName /*WandererId*/, const FVector& /*Location*/);

/**
 * Life in an open world. Each session draws its own camps from the spots of every place. They stand around, walk their rounds, notice
 * the player, call each other and give up. Who is dead stays dead until the player rests. Bosses sleep in their ring, which closes
 * only while they fight. The door of the big boss opens when all others are dead.
 */
UCLASS()
class RPG_API URPGCampEncounterComponent : public URPGEncounterComponent
{
	GENERATED_BODY()

public:
	/** Freed are the places whose boss is already dead. Adds the barriers to OutComponents, which owns them. The same seed gives the same night. */
	void StartWorld(URPGOpenWorldComponent& InWorld, int32 Seed, const TSet<FName>& Freed, FName InBigBoss, TArray<TObjectPtr<USceneComponent>>& OutComponents, FRPGEncounterSpawn InSpawn);

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Moves the player in front of the boss of this place, or of the nearest one that is alive. */
	virtual void SkipToBoss() override;
	virtual int32 GetWaveNumber() const override { return 0; }
	virtual int32 GetWaveCount() const override { return 0; }
	/** Somebody near the player is awake, or a ring is closed. */
	virtual bool IsFightRunning() const override;
	virtual FVector2D GetGoal() const override { return GetMiddle(); }
	/** Of the ring, the camp that fights, or the player. */
	virtual FVector2D GetMiddle() const override;
	virtual bool GetCheckpoint(FVector2D& OutPoint) const override;
	virtual void HandlePlayerRespawn() override { Rest(false, Checkpoint.Get(FVector2D::ZeroVector)); }

	/** Where the dead wake up. */
	void SetCheckpoint(const FVector2D& Point) { Checkpoint = Point; }
	/** Everybody in the camps is back, those that can be seen from Eye only once the player has gone. Bosses keep their wounds unless bHealBosses. */
	void Rest(bool bHealBosses, const FVector2D& Eye);

	// For the night director

	/** A mini boss that walks alone. It stays dead for the whole session. */
	void AddWanderer(int32 PlaceIndex, const FVector2D& At, const FRPGWandererRow& Row);
	/** Where it is or will be met. False when it is dead or not out tonight. */
	bool FindWanderer(FName WandererId, FVector2D& OutAt) const;
	/** Spots that were not drawn, and are at least this far from every camp and every boss. */
	struct FSpot
	{
		int32 Place = 0;
		FVector2D At = FVector2D::ZeroVector;
	};
	TArray<FSpot> ListFreeSpots(double FromCamps, double FromBosses) const;
	/** Somebody who belongs to no camp. Goes when the player is far away, or with DismissGuests. */
	AActor* SpawnGuest(FName Enemy, const FVector2D& At, const FVector2D& Middle, bool bAlert);
	void DismissGuests();
	/** One of the groups that may be met in a place, at most this many of it. */
	TArray<FName> DrawPack(int32 PlaceIndex, int32 Most, FRandomStream& Random) const;
	/** Everybody alive in the camps and among the guests, no further away than this. */
	TArray<AActor*> ListBodies(const FVector2D& Around, double Radius) const;
	/** False when the closed door of the big boss lies between two points. */
	bool CanReach(const FVector2D& From, const FVector2D& To) const;
	/** In the court of a boss. */
	bool IsInLair(const FVector2D& Point) const;
	/** After every rest, and after every death of the player. */
	FSimpleMulticastDelegate OnRest;
	FRPGOnWandererKilled OnWandererKilled;

	// For the map and for the bot
	int32 CountSeals() const;
	int32 CountBrokenSeals() const;
	bool IsDoorOpen() const;
	/** True while somebody is left in it. */
	struct FTarget
	{
		FName PlaceId;
		FVector2D At = FVector2D::ZeroVector;
		bool bBoss = false;
	};
	/** Camps and bosses that are alive and can be reached. */
	TArray<FTarget> ListTargets() const;

	FRPGOnPlaceFreed OnPlaceFreed;

private:
	/** Some camps are traps. Who is in one sees less far, which is also how enemies know that they have to lie down. */
	enum class EAmbush : uint8
	{
		None,
		/** All of them lie among the dead, until somebody steps between them. */
		Dead,
		/** They stand behind whatever there is. */
		Hidden,
		/** One stands there alone. The others lie around it or stand behind something, and come when it calls. */
		Bait
	};
	struct FMember
	{
		FName Enemy;
		FVector2D Spot = FVector2D::ZeroVector;
		/** How far it sees. */
		float Notice = 850.f;
		TWeakObjectPtr<AActor> Body;
		bool bDead = false;
	};
	struct FCamp
	{
		int32 Place = 0;
		FVector2D At = FVector2D::ZeroVector;
		TArray<FMember> Members;
		TArray<FVector> Patrol;
		FString Text;
		/** Not None: a single mini boss, with these numbers on top of its row. */
		FName Wanderer;
		FRPGEnemyStrength Extra;
		bool bNoticed = false;
		/** Until the player is out of sight, nobody of it appears. */
		bool bWaits = false;
		/** The player has been paid for it. */
		bool bCleared = false;

		bool IsDead() const;
		double GetDistance(const FVector2D& Point) const;
	};
	struct FLair
	{
		int32 Place = 0;
		FName Enemy;
		FVector2D At = FVector2D::ZeroVector;
		FBox2D Court = FBox2D(ForceInit);
		/** The part of the stage that it was until it woke up. */
		FString Hides;
		TWeakObjectPtr<AActor> Body;
		TArray<TWeakObjectPtr<URPGBarrierComponent>> Ring;
		/** Comes out of a ritual circle, once every camp around it is dead. */
		bool bRises = false;
		bool bDead = false;
		bool bBig = false;
		bool bClosed = false;
		/** Seconds until it is out. Negative while nobody has called it. */
		float Rising = -1.f;
		/** How much the circle has drunk, 0 to 1. */
		float Charge = 0.f;
	};

	/** The camps of this session, and a patrol that walks between them. */
	void DrawCamps(int32 PlaceIndex, FRandomStream& Random);
	/** Those who stand around a ritual circle belong to their boss: their court is always full. */
	void MakeGuards(int32 PlaceIndex, FRandomStream& Random);
	/** What the player reads when a group notices them. */
	static FString ChooseText(const FRPGPlace& Place, const TArray<FName>& Pack);
	/** What the kills in a place are worth, so that they teach as much as the waves of its stage would have. */
	float WeighPlace(int32 PlaceIndex) const;
	FCamp& AddCamp(int32 PlaceIndex, const FVector2D& At, double Radius, const TArray<FName>& Enemies, const TArray<FVector2D>& Round, const FString& Text, FRandomStream& Random);
	/** Makes a trap of a camp, if its kind can lie still and the land around it can hide somebody. */
	void MakeAmbush(FCamp& Camp, FRandomStream& Random) const;
	/** Open ground near a camp from which its middle cannot be seen. */
	static bool FindCover(const FRPGPlace& Place, const FVector2D& Middle, FRandomStream& Random, FVector2D& OutSpot);
	void MakeLair(int32 PlaceIndex, FName BigBoss, TArray<TObjectPtr<USceneComponent>>& OutComponents);
	/** Closes every stretch of the edge of a court that somebody could walk through. ring() in Tools/Data/world.py does the same. */
	TArray<FBox2D> MakeRing(const FRPGPlace& Place, const FBox2D& Court) const;
	void MakeDoor(int32 PlaceIndex, TArray<TObjectPtr<USceneComponent>>& OutComponents);
	/** Takes Wanted of what the groups hold, in the same mixture, and leaves the rest in them. */
	static TArray<FName> TakeFrom(TArray<FRPGWaveGroup>& Groups, int32 Wanted);

	void TickCamps(const APawn* Player);
	/** A Wanderer has got away. It will be met somewhere else. */
	void MoveWanderer(FCamp& Camp, const FVector2D& Eye);
	void TickLair(FLair& Lair, APawn* Player, float DeltaTime);
	void SpawnBoss(FLair& Lair);
	void CloseRing(FLair& Lair, bool bClose);
	/** Everything that lives in a place is on the disk or in memory. */
	bool AreKindsLoaded(int32 PlaceIndex);
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void UpdateSeals();
	FRPGEnemyStrength GetStrength(const FVector& Location) const;
	static bool IsAwake(const AActor* Body);
	static void Dismiss(TWeakObjectPtr<AActor>& Body);

	UPROPERTY(Transient) TObjectPtr<URPGOpenWorldComponent> World;
	TArray<FCamp> Camps;
	TArray<FLair> Lairs;
	/** By place. */
	TArray<float> XPScales;
	TArray<TWeakObjectPtr<AActor>> Guests;
	/** By place: the models and movements of everybody who lives there. */
	TArray<TSharedPtr<FStreamableHandle>> Kinds;

	TWeakObjectPtr<URPGBarrierComponent> Door;
	/** One burns over the door for every seal that holds. */
	TArray<TWeakObjectPtr<UPointLightComponent>> SealLights;

	TOptional<FVector2D> Checkpoint;
	FDelegateHandle KilledHandle;
	float NextSpawn = 0.f;
	bool bSpawnsBoss = false;
	/** Something has died, and the event is still on its way around. */
	bool bCountSeals = false;
};
