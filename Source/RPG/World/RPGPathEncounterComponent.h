#pragma once

#include "CoreMinimal.h"
#include "World/RPGEncounterComponent.h"
#include "RPGPathEncounterComponent.generated.h"

class APawn;
class URPGBarrierComponent;

/**
 * Fights along the path of a composed area, and a boss at the end. Entering a trigger closes the barriers and calls the waves,
 * winning opens the way again. Whoever dies comes back to where the fight began, and the fight starts over. Only the boss keeps
 * most of its wounds, so that nobody is ever stuck.
 */
UCLASS()
class RPG_API URPGPathEncounterComponent : public URPGEncounterComponent
{
	GENERATED_BODY()

public:
	/** Barriers carry the number of their fight. The one after the last fight is the boss. */
	void StartPath(const FRPGEncounterData& InPath, FName InBossId, const TArray<TObjectPtr<URPGBarrierComponent>>& InBarriers, FRPGEncounterSpawn InSpawn);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Moves the player to the boss as well. */
	virtual void SkipToBoss() override;
	/** Of all fights together. */
	virtual int32 GetWaveNumber() const override { return WavesBefore + Wave + 1; }
	virtual int32 GetWaveCount() const override;
	/** Also between two waves, while the barriers are closed. */
	virtual bool IsFightRunning() const override { return bLocked || Super::IsFightRunning(); }
	virtual FVector2D GetGoal() const override;
	virtual FVector2D GetMiddle() const override;
	virtual bool GetCheckpoint(FVector2D& OutPoint) const override;
	virtual void HandlePlayerRespawn() override;
	virtual void HandleBossDefeated() override;

protected:
	virtual void TickWaiting(const APawn* Player, bool bPresent) override;
	virtual void FinishWaves() override;
	/** The barriers keep the player here, so there is nobody to call. */
	virtual FText GetCallText() const override { return FText::GetEmpty(); }
	virtual void HandleBossFailed() override;
	virtual bool IsLost(const FVector& Location) const override;
	virtual FVector2D ChooseGate() override;
	virtual bool IsPlayerPresent(const APawn* Player) const override;

private:
	int32 GetBossIndex() const { return Path.Fights.Num(); }
	void Begin(int32 Fight, const FVector2D& PlayerPoint);
	/** Closes or opens the barriers of a fight. */
	void Lock(int32 Fight, bool bClose);
	/** Whether the barriers of a fight can close without catching the player. */
	bool IsClearOfBarriers(int32 Fight, const FVector2D& Point) const;
	bool HasBarriers(int32 Fight) const;
	/** The court without its edge, where a body has room. */
	FBox2D GetInnerCourt() const;
	/** The free spot in the court that is closest to a point, on the way to the middle. */
	FVector2D FindSpot(const FVector2D& Point) const;
	/** Brings the player back who got past a closed barrier. */
	void KeepInside(APawn& Player, float DeltaTime);
	static void MovePlayer(APawn& Player, const FVector2D& Point);
	void DismissAttackers();
	/** In a stage without floors of its own, the court is one while it is fought over: enemies on the same floor see the player. */
	void SetCourtFloor(bool bOn);

	FRPGEncounterData Path;
	UPROPERTY(Transient) TArray<TObjectPtr<URPGBarrierComponent>> Barriers;
	TArray<bool> Won;
	/** The fight that is on, or was the last one. */
	int32 Current = INDEX_NONE;
	/** Its trigger was entered, but the player still stands in the way of the barriers. */
	int32 Armed = INDEX_NONE;
	FBox2D Court = FBox2D(ForceInit);
	FVector2D Checkpoint = FVector2D::ZeroVector;
	int32 WavesBefore = 0;
	int32 BossFailures = 0;
	float OutsideTime = 0.f;
	/** Until the floor of the boss's court is taken away. The loot still lands on it. */
	float FloorTime = -1.f;
	bool bLocked = false;
	bool bStageHasFloors = false;
	bool bCourtFloor = false;
};
