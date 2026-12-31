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

USTRUCT()
struct FRPGEncounterData
{
	GENERATED_BODY()

	UPROPERTY() TArray<FRPGWave> Waves;
	/** Where attackers appear, as pairs of X and Y. */
	UPROPERTY() TArray<double> Gates;
	/** The fight starts when the player passes this Y. */
	UPROPERTY() double StartY = 0.0;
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
	void SkipToBoss();

	/** Counts from 1. 0 before the first wave. */
	int32 GetWaveNumber() const { return Wave + 1; }
	int32 GetWaveCount() const { return Data.Waves.Num(); }
	/** From the first attacker of a wave to the death of the last. */
	bool IsWaveRunning() const { return Step == EStep::Spawning || Step == EStep::Fighting; }
	bool HasBossRisen() const { return Step == EStep::Done; }
	const FVector2D& GetRitual() const { return Ritual; }

private:
	enum class EStep : uint8 { Waiting, Pause, Spawning, Fighting, Rising, Done };

	void BeginWave();
	void SpawnNext();
	int32 CountAlive() const;
	void Announce(const FText& Text) const;
	/** The next gate that the player does not stand in front of, and a free spot there. */
	FVector2D ChooseGate();
	bool IsSpotFree(const FVector2D& Point) const;
	APawn* FindPlayer() const;
	/** Alive and in the court. The course of the fight stands still for anyone else. */
	bool IsPlayerPresent(const APawn* Player) const;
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
