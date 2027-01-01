#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "RPGBossCharacter.generated.h"

class URPGVisualComponent;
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
	void StepWeb(int32 Step);
	void StepEggs();
	void StepScream(int32 Step);
	void StepGallows(int32 Step);

	/** Marks the lanes of an axe that comes down when the windup ends. */
	void PlaceCleave();
	/** The same for chains. HookCaught says later whether one of them found the player. */
	void PlaceHooks();
	/** After the chains flew: drags whoever was caught under the axe, which is already on its way. */
	void TickHooks();
	void EndDrag();

	/** A body on a chain goes round and round. Every place it passes is marked before. */
	void BeginWhirl();
	void PlaceWhirlRound(int32 Round);
	void TickWhirl(float DeltaSeconds);
	void EndWhirl();
	/** Distance from the boss at which the body flies in that round. */
	float GetWhirlRadius(int32 Round) const;

	/** Marks where the leap will end, as soon as the aim is fixed. */
	void PlaceLeap();
	void BeginLeap();
	void TickLeap();
	/** Back on the ground, wherever it is. */
	void EndLeap();
	/** A free place for its body near Wanted, inside of the arena. */
	FVector FindLanding(const FVector& Wanted) const;

	void TickEggs();
	void Hatch(const FVector& Ground);
	/** The sacs on its back that belong to phases up to UpTo are open wounds from now on, the others whole again. */
	void ShowSacs(int32 UpTo, bool bBurst);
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
	struct FEgg
	{
		TWeakObjectPtr<ARPGEnemyCharacter> Shell;
		FVector Ground = FVector::ZeroVector;
		float HatchAt = 0.f;
		int32 Brood = 2;
		bool bStirs = false;
	};
	TArray<FEgg> Eggs;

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
	bool bAirborne = false;
	bool bLeapMarked = false;
	FVector LeapFrom = FVector::ZeroVector;
	FVector LeapTo = FVector::ZeroVector;
	TSharedPtr<bool> HookCaught;
	bool bDragging = false;
	/** In seconds of the attack: until when it hauls, and when the axe is down. */
	float DragUntil = 0.f;
	float DragEnds = 0.f;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Whirler;
	UPROPERTY(Transient) TObjectPtr<URPGVisualComponent> WhirledBody;
	FVector WhirlCenter = FVector::ZeroVector;
	/** In degrees. Where the body is when the first mark is struck. */
	float WhirlYaw = 0.f;
	int32 WhirlRounds = 0;

	/** Direction of the hole in a scream, in degrees from the aim. */
	float ScreamGap = 0.f;
};
