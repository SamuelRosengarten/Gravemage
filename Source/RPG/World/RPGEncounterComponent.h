#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "RPGEncounterComponent.generated.h"

class UMaterialInstanceDynamic;
class UPointLightComponent;

USTRUCT()
struct FRPGWaveGroup
{
	GENERATED_BODY()

	UPROPERTY() FName Enemy;
	UPROPERTY() int32 Count = 1;
};

USTRUCT()
struct FRPGWave
{
	GENERATED_BODY()

	UPROPERTY() TArray<FRPGWaveGroup> Groups;
	/** Shown when the wave begins. */
	UPROPERTY() FString Text;
	/** The rest waits behind the gates while this many are alive. 0 means that they all come. */
	UPROPERTY() int32 AtOnce = 0;
};

/** One fight on a path. Rectangles are the lowest X and Y, then the highest X and Y. */
USTRUCT()
struct FRPGFight
{
	GENERATED_BODY()

	/** Entering it starts the fight. */
	UPROPERTY() TArray<double> Trigger;
	/** Everybody stays inside until the fight is won. */
	UPROPERTY() TArray<double> Court;
	/** Closed during the fight, as groups of four. */
	UPROPERTY() TArray<double> Barriers;
	/** Where attackers appear, as pairs of X and Y. Those outside of the court are moved to its edge. */
	UPROPERTY() TArray<double> Gates;
	UPROPERTY() TArray<FRPGWave> Waves;
};

/** Has no waves. Barriers are optional: without them the player can run, and the boss stays. */
USTRUCT()
struct FRPGBossFight : public FRPGFight
{
	GENERATED_BODY()

	/** BossId of the zone when empty. */
	UPROPERTY() FName Enemy;
	/** Where it stands, X and Y. */
	UPROPERTY() TArray<double> At;
	/** A part of the stage that is gone as soon as the boss is there, because it was the boss all along. */
	UPROPERTY() FString Hides;
};

/** Either waves in one court around a ritual circle, or fights along a path. */
USTRUCT()
struct FRPGEncounterData
{
	GENERATED_BODY()

	// One court
	UPROPERTY() TArray<FRPGWave> Waves;
	/** Where attackers appear, as pairs of X and Y. */
	UPROPERTY() TArray<double> Gates;
	/** The fight starts when the player passes this Y. */
	UPROPERTY() double StartY = 0.0;

	// A path
	/** Where the player arrives, X and Y. */
	UPROPERTY() TArray<double> Start;
	UPROPERTY() TArray<FRPGFight> Fights;
	UPROPERTY() FRPGBossFight Boss;
	/** Leads to the next area. Closed until the boss is dead. */
	UPROPERTY() TArray<double> Exit;

	bool IsPath() const { return Boss.At.Num() == 2; }
	/** The boss comes after the last fight. */
	const FRPGFight& GetFight(int32 Index) const { return Fights.IsValidIndex(Index) ? Fights[Index] : Boss; }

	/** Four numbers from First on. Not valid when they are missing. */
	static FBox2D ToBox(const TArray<double>& Values, int32 First = 0);
	/** Two numbers, or zero when they are missing. */
	static FVector2D ToPoint(const TArray<double>& Values);
};

/** Spawns one enemy or boss and returns it, or null. */
DECLARE_DELEGATE_RetVal_TwoParams(AActor*, FRPGEncounterSpawn, FName, const FVector2D&);

/**
 * The course of a fight in a composed area: waves of attackers feed a ritual circle with their blood, and when it is
 * full the boss rises from it. The circle glows with the progress.
 */
UCLASS()
class RPG_API URPGEncounterComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGEncounterComponent();

	void Start(const FRPGEncounterData& InData, FName InBossId, const FVector2D& InRitual, UMaterialInstanceDynamic* InCircle, UPointLightComponent* InCircleLight, FRPGEncounterSpawn InSpawn);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** For test scripts: skips straight to the boss. */
	virtual void SkipToBoss();

	/** Counts from 1. 0 before the first wave. */
	virtual int32 GetWaveNumber() const { return Wave + 1; }
	virtual int32 GetWaveCount() const { return Data.Waves.Num(); }
	/** From the first attacker of a wave to the death of the last. */
	bool IsWaveRunning() const { return Step == EStep::Spawning || Step == EStep::Fighting; }
	bool HasBossRisen() const { return Step == EStep::Done; }
	/** Nobody leaves for another area now. */
	virtual bool IsFightRunning() const;

	/** Where somebody who plays this area should walk when nobody attacks. */
	virtual FVector2D GetGoal() const { return Ritual - FVector2D(0.0, 650.0); }
	/** The place to fight around. */
	virtual FVector2D GetMiddle() const { return Ritual - FVector2D(0.0, 250.0); }

	/** Where the player comes back to life. False when it is the start of the area. */
	virtual bool GetCheckpoint(FVector2D& OutPoint) const { return false; }
	/** The player died and lives again, but has not been moved yet. */
	virtual void HandlePlayerRespawn() {}
	/** Also when there never was a boss. */
	virtual void HandleBossDefeated() {}

	/** The boss cannot be spawned, for example because it does not exist yet. */
	FSimpleDelegate OnBossMissing;

protected:
	enum class EStep : uint8 { Waiting, Pause, Spawning, Fighting, Rising, Done };

	/** Starts the fight when the player has come far enough. */
	virtual void TickWaiting(const APawn* Player, bool bPresent);
	/** After the last wave. */
	virtual void FinishWaves();
	/** Asks the player to come back between two waves. */
	virtual FText GetCallText() const;
	/** After every failed try to spawn the boss. */
	virtual void HandleBossFailed() {}
	/** No attacker should ever be here. */
	virtual bool IsLost(const FVector& Location) const;

	void BeginWave();
	void SpawnNext();
	int32 CountAlive() const;
	bool IsBossAlive() const;
	void Announce(const FText& Text) const;
	/** The next gate that the player does not stand in front of, and a free spot there. */
	virtual FVector2D ChooseGate();
	bool IsSpotFree(const FVector2D& Point) const;
	APawn* FindPlayer() const;
	/** Alive and in the court. The course of the fight stands still for anyone else. */
	virtual bool IsPlayerPresent(const APawn* Player) const;
	/** Whether the bag or the crafting table is open. */
	static bool IsPlayerBusy(const APawn* Player);
	/** Brings back attackers that left the floor or that nobody has been able to hurt for a long time. */
	void RescueLost(float DeltaTime);
	void ReturnToGate(AActor& Attacker);
	/** Throws the player off the circle, so that the boss does not rise inside them. */
	void ClearCircle(APawn* Player) const;

	FRPGEncounterData Data;
	FRPGEncounterSpawn Spawn;
	FName BossId;
	FVector2D Ritual = FVector2D::ZeroVector;
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Circle;
	TWeakObjectPtr<UPointLightComponent> CircleLight;

	TArray<FName> Queue;
	TArray<TWeakObjectPtr<AActor>> Attackers;
	TWeakObjectPtr<AActor> Boss;
	EStep Step = EStep::Done;
	int32 Wave = INDEX_NONE;
	int32 NextGate = 0;
	float Timer = 0.f;
	float Charge = 0.f;
	/** Seconds since the wave began. */
	float WaveTime = 0.f;
	/** Seconds in which nobody was hurt, and the health of all attackers when that last changed. */
	float QuietTime = 0.f;
	float LastHealth = 0.f;
	float NextLostCheck = 0.f;
	bool bCircleCleared = false;
	bool bCalledPlayer = false;
};
