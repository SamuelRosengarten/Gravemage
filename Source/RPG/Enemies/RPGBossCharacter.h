#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "RPGBossCharacter.generated.h"

class ARPGEnemyHazard;
class UInstancedStaticMeshComponent;
class URPGVisualComponent;
struct FRPGBossMove;
struct FRPGBossProfile;

/**
 * Three-phase boss. Its special moves come from a small table per boss id in the .cpp file, the blows of its body from EnemyAttacks.json like those
 * of everybody else; the row supplies element, colour and damage.
 * Loop: walk into position, telegraph a move, perform it step by step, leave an opening. Every phase begins with a short scene in which nobody can be
 * hurt, and with a move that changes the place.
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
	/** Knows its special moves by the names of their patterns. */
	virtual bool ForceAct(FName Name) override;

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
	virtual void OnActOver(float RecoverSeconds) override;
	virtual int32 GetActPhase() const override { return Phase; }

private:
	/** Starts the next phase when health calls for it. Returns true if it did. */
	bool UpdatePhase();
	/** It rises, speaks, and throws the player off. */
	void BeginScene();
	void EndScene();
	/** One of its blows or special moves. False when there is nothing to do now. With bOnlyAnswers only what the player has asked for. */
	bool StartSomething(bool bOnlyAnswers);
	bool TickForcedMoves();
	void StartMove(int32 Index);
	/** Its attacks are told by its body. The older bosses still mark the ground. */
	bool IsTold() const { return Acts.Num() > 0; }
	/** Takes the mark of a blow off the ground. */
	void Hush(ARPGEnemyHazard* Hazard) const;
	/** Patches of thorns or silk around the middle of the arena, which stay until the fight is over. */
	void StepBeds();
	void ClearBeds();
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

	/** The middle of the arena on the ground, and the radius of the largest circle in it. */
	FVector GetArenaCenter() const;
	float GetArenaRadius() const;
	/** Point, or the closest place to it that is well inside of the arena. */
	FVector KeepInArena(const FVector& Point, float Margin) const;

	/** One needle. The last one tells the threads between all of them when to cut. */
	void StepNeedle(int32 Step);
	/** Threads between the basins at the edge of the arena. */
	void StepStar(int32 Step);
	/** One body comes down from where it hung, and gets up. */
	void StepPuppet(int32 Step);
	void StepFlood();
	/** Shows every thread as soon as both of its needles stand. */
	void TickThreads();
	/** Gets the fallen up, feeds her, draws their threads and looks whether the player cuts one. */
	void TickPuppets();
	/** Lets go of all puppets. The dead stay dead, and the threads are gone. */
	void DropPuppets();
	/** Finds the bodies that hang around the arena as part of the stage. */
	void FindSpools();
	/** Hangs all of them up again. */
	void RestoreSpools();
	FVector GetHandPlace(bool bLeft) const;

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
	/** Per entry: has opened this phase. */
	TArray<bool> MoveOpened;
	TArray<int32> ForcedMoves;
	TArray<TWeakObjectPtr<AActor>> Beds;
	bool bScene = false;
	bool bGlowed = false;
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

	struct FThreadPlan
	{
		FVector From = FVector::ZeroVector;
		FVector To = FVector::ZeroVector;
		/** Both on the enemy clock. */
		float ShowAt = 0.f;
		float TightAt = 0.f;
		TSharedPtr<bool> Contact;
		FRPGEnemyAttack Attack;
		float HalfWidth = 40.f;
	};
	TArray<FThreadPlan> ThreadPlans;
	/** Where the needles of the current throw go, the one for the player first. */
	TArray<FVector> Needles;

	struct FPuppet
	{
		TWeakObjectPtr<ARPGEnemyCharacter> Body;
		TWeakObjectPtr<URPGEnemyRopeComponent> Thread;
		FVector Ground = FVector::ZeroVector;
		/** On the enemy clock. Until then it is in the air. */
		float RisesAt = 0.f;
		float NextDrop = 0.f;
		bool bRisen = false;
		bool bLeft = false;
	};
	TArray<FPuppet> Puppets;
	/** A body of the stage: one instance of a prop, and where it hung. */
	struct FSpool
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Prop;
		int32 Index = 0;
		FTransform Place;
	};
	TArray<FSpool> Spools;
	bool bPuppetsUsed = false;
	/** Of the player in the last frame, to see what a dash went through. */
	FVector LastTargetPlace = FVector::ZeroVector;
	TWeakObjectPtr<ARPGEnemyHazard> Flood;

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
