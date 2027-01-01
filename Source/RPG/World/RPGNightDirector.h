#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGEventSubsystem.h"
#include "World/RPGStage.h"
#include "RPGNightDirector.generated.h"

class ARPGCoffin;
class ARPGCompanion;
class ARPGWandererCharacter;
class APawn;
class URPGCampEncounterComponent;
class URPGOpenWorldComponent;
class URPGWorldProgressComponent;

/** 0 is the usual moon, 1 a red one. */
DECLARE_DELEGATE_OneParam(FRPGSetRedMoon, float);

/**
 * Makes every night another one. Places the Wanderers of the session, keeps the land from getting crowded, and lets things happen by
 * surprise: one at a time, never near a boss fight. What an event needs to be drawn and to run is in Begin, Tick and End below.
 * A new one is a row in Events.json and a case in each of them.
 */
UCLASS()
class RPG_API URPGNightDirector : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGNightDirector();

	/** The same from the start of the game to its end. rpg.Seed changes it. */
	static int32 GetSessionSeed();
	static void SetSessionSeed(int32 Seed);

	void StartWorld(URPGOpenWorldComponent& InWorld, URPGCampEncounterComponent& InCamps, FRPGSetRedMoon InSetRedMoon);
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** For test scripts: now, whatever the clock says. False when it is unknown, or when something it needs is missing. */
	bool Force(FName EventId);
	/** For test scripts: where this Wanderer is. Puts it somewhere when it is not out tonight. */
	bool Meet(FName WandererId, FVector2D& OutAt);

private:
	// Course of every event
	/** False when it cannot happen here and now. Then nothing has changed. */
	bool Begin(const FRPGNightEventRow& Row);
	void TickEvent(float DeltaTime, APawn& Player);
	void End(ERPGNightEventStep Result, const FText& Words);
	void Publish(ERPGNightEventStep Step);
	void PlanNext();
	/** One of those that may be drawn. */
	void DrawEvent();

	// The events
	bool BeginGrave();
	void TickGrave(APawn& Player);
	bool BeginGallows();
	void TickGallows(float DeltaTime, APawn& Player);
	bool BeginWager();
	void TickWager(float DeltaTime, APawn& Player);
	/** Three things to choose from stand around the skull. */
	void ShowRewards();
	void TakeReward(int32 Index, APawn& Player);
	void LoseWager();
	void TickMoon(float DeltaTime);
	bool BeginQuarrel();
	void TickQuarrel();
	bool BeginProcession();
	void TickProcession(APawn& Player);
	/** Who was in the coffin. */
	void RaiseBuried();

	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleBoss(AActor* Boss, FName EnemyId, bool bActive);
	/** One that belongs to an event and not to the night. Killing it counts like any other. */
	ARPGWandererCharacter* SpawnWanderer(const FRPGWandererRow& Row, const FVector2D& At, const FVector2D& Middle, bool bAlert);
	/** All that have a body of their own, in any order. */
	TArray<FRPGWandererRow> ListMadeWanderers(bool bForQuarrel) const;
	void HandleWanderer(FName WandererId, const FVector& Location);
	void HandleRest();

	/** Lets the Tax Collector reach into the player's bag. */
	void ServeThieves();
	void PlaceWanderers();
	/** Those with a body of their own are as strong as the place they walk in. Their rows are right for the level RPGNight::WandererLevel. */
	FRPGWandererRow FitWanderer(const FRPGWandererRow& Row, int32 PlaceIndex) const;
	/** Open ground between two distances from the player, in a place that is there. False when there is none. */
	bool FindStage(double Near, double Far, double Room, FVector2D& OutPoint) const;
	/** Models of the art of the courtyard, with a light. They go with the event. */
	void AddProp(const TCHAR* Mesh, const FVector2D& At, double Scale, const FLinearColor& Light, bool bMark);
	void ClearProps();
	void Announce(const FText& Text) const;
	APawn* FindPlayer() const;
	URPGWorldProgressComponent* FindProgress() const;
	bool IsRunning(const TCHAR* EventId) const { return bRunning && View.Id == FName(EventId); }

	UPROPERTY(Transient) TObjectPtr<URPGOpenWorldComponent> World;
	UPROPERTY(Transient) TObjectPtr<URPGCampEncounterComponent> Camps;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Props;
	/** The few models that events are made of stay in memory. */
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> Kept;
	TArray<FRPGStageBuilder> Builders;
	FRPGSetRedMoon SetRedMoon;
	FRandomStream Random;

	FRPGNightEventView View;
	bool bRunning = false;
	/** What an event does first, second and third. */
	int32 Phase = 0;
	float PhaseTime = 0.f;
	FName LastEvent;
	/** Seconds until the next one. */
	float Wait = 0.f;
	/** Seconds since the last boss fight. */
	float SinceBoss = 1000.f;
	bool bBossFights = false;
	float Moon = 0.f;

	/** The corpse of YourGrave. */
	TWeakObjectPtr<AActor> Double;
	TWeakObjectPtr<ARPGCompanion> Companion;
	/** Where the three rewards stand. */
	TArray<FVector2D> Rewards;

	/** Under a red moon: who gets up again, where and when. */
	struct FRiser
	{
		FName Enemy;
		FVector2D At = FVector2D::ZeroVector;
		float In = 0.f;
	};
	TArray<FRiser> Risers;

	/** Of a quarrel: both of them. */
	struct FQuarreller
	{
		TWeakObjectPtr<ARPGWandererCharacter> Body;
		FRPGWandererRow Row;
		/** What the player has done to it, as a share of its health. Kept here, because the dead are soon gone. */
		float Share = 0.f;
		bool bDead = false;
		FVector2D At = FVector2D::ZeroVector;
	};
	TArray<FQuarreller> Quarrellers;
	TWeakObjectPtr<ARPGCoffin> Coffin;
	/** Wanderers that came with an event and are out for the player. */
	TMap<TWeakObjectPtr<const AActor>, FName> Strays;

	/** They have got up once. That was it. */
	TSet<TWeakObjectPtr<const AActor>> Risen;
};
