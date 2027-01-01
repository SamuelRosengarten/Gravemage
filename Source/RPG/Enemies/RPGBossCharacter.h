#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "RPGBossCharacter.generated.h"

struct FRPGBossMove;
struct FRPGBossProfile;

/**
 * Three-phase boss. Its moves come from a small table per boss id in the .cpp file; the row supplies element, colour and damage.
 * Loop: walk into position, telegraph a move, perform it step by step, leave an opening.
 */
UCLASS()
class RPG_API ARPGBossCharacter : public ARPGEnemyCharacter
{
	GENERATED_BODY()

public:
	/** 1, 2 or 3. */
	int32 GetPhase() const { return Phase; }

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnReturnedHome() override;
	/** Nothing: OnFightEnded already gave back what the boss gets back. */
	virtual void RecoverHealth() override {}
	virtual void OnKilled() override;
	virtual void TickFight(float DeltaSeconds) override;
	virtual void TickCorpse(float DeltaSeconds) override;
	virtual bool ShouldKeepFighting() const override;
	virtual void ReactToHit(const FRPGDamageInfo& Info, float Applied) override;
	virtual bool TickRest(float DeltaSeconds) override;
	virtual float GetDeathSeconds() const override;

private:
	/** Starts the next phase when health calls for it. Returns true if it did. */
	bool UpdatePhase();
	void SetFightActive(bool bActive);
	/** Share of the health at which the current phase began. */
	float GetPhaseStart() const;
	/** Whether the boss may stand there. True everywhere in areas without floors. */
	bool IsInArena(const FVector& Point) const;
	/** Walks towards the player, but never out of the arena. */
	void Approach(float SpeedFraction);
	void WatchPlayerLeaving();

	void TickApproach(float DeltaSeconds);
	int32 PickMove() const;
	bool IsMoveUsable(int32 Index, float Gap) const;
	void BeginMove(const FRPGBossMove& Move, float WindupSeconds);
	void PlaceMoveTelegraph();
	/** Marks the crescent that the arm will pass over. Its circles strike on their own. */
	void PlaceSweep();
	void TickMoveWindup(float DeltaSeconds);
	void StartSteps();
	void TickSteps(float DeltaSeconds);
	void TickBossCharge(float DeltaSeconds);
	void PerformStep(int32 Step);
	void EndMove();

	void StepSlam(int32 Step);
	void StepRadial(int32 Step);
	void StepVolley();
	void StepHazard(int32 Step);
	void StepEruption(int32 Step);
	void StepRootLines(int32 Step);
	void StepSummon();
	void StepBomb(int32 Step);
	void StepThorns();
	/** A dead tree topples and shakes the ground. */
	void TickFallingTree();

	FRPGEnemyAttack MakeMoveAttack(const TCHAR* AttackName, float Scale, float Knockback) const;
	void TrackEffect(AActor* Effect);
	void ClearEffects();
	int32 CountMinions() const;

	/** Points into static tables. */
	const FRPGBossProfile* Profile = nullptr;
	const FRPGBossMove* CurrentMove = nullptr;
	/** Per entry of the profile's move list, on the enemy clock. */
	TArray<float> MoveReadyAt;
	int32 CurrentMoveIndex = INDEX_NONE;
	int32 LastMoveIndex = INDEX_NONE;

	/** Projectiles and hazards in flight, removed when the fight ends. */
	TArray<TWeakObjectPtr<AActor>> Effects;
	TArray<TWeakObjectPtr<ARPGEnemyCharacter>> Minions;
	/** The ring that closes the arena, while it stands. */
	TWeakObjectPtr<AActor> Thorns;

	int32 Phase = 1;
	int32 NextStep = 0;
	int32 StepCount = 0;
	int32 ChargesLeft = 0;
	float NextStepTime = 0.f;
	float WindupDuration = 1.f;
	float RecoverTime = 0.5f;
	float NextRagePulse = 0.f;
	float NextMinionDeath = 0.f;
	float NextSleepTime = 0.f;
	float AwakeAt = 0.f;
	bool bTreeLanded = false;
	/** The floor of a composed area that it rose on. */
	FBox2D Arena = FBox2D(ForceInit);
	/** On the enemy clock. Negative while the player is in the arena. */
	float PlayerLeftAt = -1.f;
	bool bFightActive = false;
};
