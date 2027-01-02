#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "Enemies/RPGEnemyCombat.h"
#include "GameFramework/Character.h"
#include "RPGEnemyCharacter.generated.h"

class URPGEnemyRopeComponent;
class URPGEnemySpawnSubsystem;
class URPGEnemyTelegraphComponent;
class URPGHealthComponent;
class URPGVisualComponent;

enum class ERPGEnemyState : uint8
{
	/** Wanders around its home. */
	Idle,
	/** Moves into position and waits for its next attack. */
	Chase,
	/** Telegraphs. The aim locks halfway through. */
	Windup,
	/** The attack itself, when it takes time (charges, boss patterns). */
	Attack,
	Recover,
	Staggered,
	/** Gave up. Walks home, then heals. */
	Returning,
	Dead
};

/** An attack that is on its way, for whoever has to get away from it. */
struct FRPGEnemyThreat
{
	/** Another number for every attack, also for those of one chain. */
	int32 Serial = 0;
	ERPGEnemyStrike Shape = ERPGEnemyStrike::Arc;
	FVector From = FVector::ZeroVector;
	FVector Direction = FVector::ForwardVector;
	/** From the middle of the body. */
	float Reach = 0.f;
	float Angle = 360.f;
	float Width = 0.f;
	/** Seconds until the blow, and until it would fall if nobody held it back. */
	float Falls = 0.f;
	float Expected = 0.f;
	/** Harm of 1.5 and more. */
	bool bHeavy = false;

	/** Whether the blow finds a body of this radius there. */
	bool Covers(const FVector& Point, float BodyRadius) const;
};

/**
 * Any regular enemy, configured by a row of Content/Data/Enemies.json and its attacks in EnemyAttacks.json.
 * An attack is raised, held, falls, and leaves the enemy open or leads into the next one. The body tells of it: the pose, a light on the
 * weapon shortly before it falls, and a sound. Two strike at once and one may shoot, the others close the ways around the player.
 * Runs without a controller, a nav mesh or timers: one small state machine driven by Tick, so hit-stop slows it down too.
 */
UCLASS()
class RPG_API ARPGEnemyCharacter : public ACharacter, public IRPGCampMember
{
	GENERATED_BODY()

public:
	ARPGEnemyCharacter();

	/** Half the body height for a row. The spawner raises the actor by this much above the ground. */
	static float GetHalfHeightFor(const FRPGEnemyRow& InRow);
	static float GetRadiusFor(const FRPGEnemyRow& InRow);

	/** Call between SpawnActorDeferred and FinishSpawning. */
	void Configure(const FRPGEnemyRow& InRow);

	/** Of an egg: something in it wants to get out. */
	void Stir(float Seconds);

	/** Starts the fight now, wherever the player is. */
	virtual void Alert() override;

	/** Down on its knees for so long, unless it is a boss or has none. Only a much heavier blow ends it sooner. */
	void Kneel(float Seconds);

	bool IsEnemyAlive() const;
	/** From now on it lives in a camp of an open world: it notices, calls and gives up by distance, not by the floor it is on. */
	virtual void SetCampOrders(const FRPGCampOrders& InOrders) override;
	virtual void Strengthen(float HealthScale, float DamageScale, float XPScale) override;
	int32 GetCamp() const { return Orders.Camp; }
	/** Has seen the player and fights. */
	virtual bool IsAwake() const override { return State != ERPGEnemyState::Idle && State != ERPGEnemyState::Returning && State != ERPGEnemyState::Dead; }
	/** True while it telegraphs or attacks. */
	bool IsAttacking() const { return State == ERPGEnemyState::Windup || State == ERPGEnemyState::Attack; }
	/** The attack of EnemyAttacks.json that it is making. Null for the special ones of bosses and Wanderers. */
	const FRPGEnemyAttackRow* GetAct() const { return Act; }
	/** False for a step or a call, during which others may strike. */
	bool TakesTurn() const;
	/** What is about to strike. False while nothing is, and for what hazards and shots do by themselves. */
	bool GetThreat(FRPGEnemyThreat& OutThreat) const;
	/** Lies among the dead until somebody comes close. */
	bool IsLying() const { return bLies; }
	/** Somebody called: it may strike again at once. */
	void Hurry();
	/** For test scripts: makes this attack next, or all of them one after the other when Name is None. False when it has none of that name. */
	virtual bool ForceAct(FName Name);
	/** Eggs: they neither walk nor fight, and nothing moves them. */
	bool IsRooted() const { return Row.MoveSpeed <= 0.f; }
	bool IsBoss() const { return Row.Behavior == ERPGEnemyBehavior::Boss; }
	/** For logs. */
	const TCHAR* GetStateText() const;
	/** From 0 to 1 while it telegraphs, 1 while it attacks. */
	float GetAttackProgress() const;
	const FVector& GetAttackDirection() const { return AttackDirection; }
	const FRPGEnemyRow& GetRow() const { return Row; }
	URPGHealthComponent* GetHealth() const { return Health; }

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	enum class EChargeResult : uint8 { Running, Finished, HitWall };

	// Hooks for bosses.
	virtual void OnFightStarted() {}
	/** The player died or got away. */
	virtual void OnFightEnded() {}
	virtual void OnReturnedHome() {}
	/** Back home after a fight that nobody won. */
	virtual void RecoverHealth();
	virtual void OnKilled() {}
	/** While nobody is near. Returns true when it does something else than wander around. */
	virtual bool TickRest(float DeltaSeconds) { return false; }
	virtual float GetDeathSeconds() const;
	virtual void TickFight(float DeltaSeconds);
	virtual void TickCorpse(float DeltaSeconds);
	virtual bool ShouldKeepFighting() const;
	/** Whether whoever is near hears it when it is struck. */
	virtual bool CallsOthers() const { return true; }
	/** Knockback and stagger. */
	virtual void ReactToHit(const FRPGDamageInfo& Info, float Applied);
	/** An attack of the table is over, with everything that followed it. */
	virtual void OnActOver(float RecoverSeconds) { FinishAttack(RecoverSeconds); }
	/** Of a boss: 1 to 3. */
	virtual int32 GetActPhase() const { return 0; }

	void SetState(ERPGEnemyState NewState);
	void StartFight();
	void Stagger(float Duration);

	FRPGEnemyAttack MakeAttack(const TCHAR* AttackName, float DamageScale, float Knockback) const;
	/** Horizontal unit vector to the player, or forward without one. */
	FVector GetTargetDirection() const;
	/** Horizontal unit vector along the way to Point, which may lead through the passages between floors. */
	FVector GetPathDirection(const FVector& Point) const;
	/** Whether the player is close enough to start a fight. In composed areas everyone on the same floor joins in. */
	bool IsTargetNear(float Range) const;
	/** Horizontal gap between the two bodies. */
	float GetTargetGap() const;
	float GetBodyRadius() const;
	/** The actor's position on the ground. */
	FVector GetGroundLocation() const;
	bool HasClearPath(const FVector& Direction, float Distance) const;
	bool HasLineOfSight() const;

	void TurnTowards(const FVector& Direction, float DeltaSeconds, float DegreesPerSecond = 540.f);
	/** Walks along Direction around other enemies and obstacles. Distance is how far there is left to go. */
	void Steer(const FVector& Direction, float Distance, float SpeedFraction);
	/** Blinks faster and faster as Alpha goes from 0 to 1. */
	void BlinkTelegraph(float Alpha);

	/** Its rope or chain, made when it is needed for the first time. */
	URPGEnemyRopeComponent& GetRope(bool bChain);
	/** Where a rope around the player ends. */
	FVector GetCaughtPlace() const;

	void BeginCharge(const FVector& Direction, float Speed, float Length, const FRPGEnemyAttack& InAttack);
	EChargeResult TickCharge(float DeltaSeconds);

	// The attacks of the table

	/** Raises the weapon. */
	void BeginAct(const FRPGEnemyAttackRow& Attack);
	void TickActWindup(float DeltaSeconds);
	/** What takes time after the weapon has fallen: runs, leaps, and holding on. */
	void TickActStrike(float DeltaSeconds);
	/** Those that fit the distance, the phase and the moment. Answers leave no room for anything else. */
	void ListActs(float Gap, bool bOnlyAnswers, TArray<const FRPGEnemyAttackRow*>& OutActs) const;
	static const FRPGEnemyAttackRow* PickAct(const TArray<const FRPGEnemyAttackRow*>& From);
	const FRPGEnemyAttackRow* FindAct(FName Name) const;
	/** Watches what the player does: drinks, walks around it, runs away. */
	void WatchTarget(float DeltaSeconds);
	bool IsMoment(ERPGEnemyMoment Moment) const;
	FRPGEnemyAttack MakeActAttack(const FRPGEnemyAttackRow& Attack, float HarmShare) const;
	/** A light runs along the weapon: it falls now. */
	void Glint() const;
	/** Its own sound for this moment, Windup or Attack. */
	void CallOutAct(const TCHAR* Moment) const;
	bool IsTraced() const;
	/** The next one of a test script, as soon as it is close enough. */
	bool TickForced(float Gap);
	void FinishAttack(float RecoverSeconds);
	/** What its posture takes, from its row or by its size. */
	float GetPostureForRow() const;
	URPGEnemySpawnSubsystem* GetSpawner() const;

	TArray<const FRPGEnemyAttackRow*> Acts;
	const FRPGEnemyAttackRow* Act = nullptr;
	/** When each of them may be chosen again, on the clock. */
	TMap<const FRPGEnemyAttackRow*, float> ActReadyAt;
	/** Of a test script, in this order. */
	TArray<const FRPGEnemyAttackRow*> ForcedActs;
	float ForcedSince = 0.f;
	/** The attack that runs was asked for by one, and so are all that follow it. */
	bool bForcedChain = false;
	/** On the clock. Answers need a breath in between. */
	float NextAnswerTime = 0.f;

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGHealthComponent> Health;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Visual;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGEnemyTelegraphComponent> Telegraph;

	/** Only needed for enemies placed by hand in a map. The spawner calls Configure instead. */
	UPROPERTY(EditAnywhere, Category = "Enemy") FName EnemyId;

	UPROPERTY(Transient) FRPGEnemyRow Row;

	FRPGEnemyTarget Target;
	ERPGEnemyState State = ERPGEnemyState::Idle;
	/** Seconds since the state began. */
	float StateTime = 0.f;
	/** Seconds this enemy has lived. All cooldowns are absolute times on this clock. */
	float Clock = 0.f;
	float NextAttackTime = 0.f;
	/** Keeps fighting until then even if the player is out of range. */
	float ForcedAggroUntil = 0.f;
	float QuietUntil = 0.f;
	float SpeedScale = 1.f;
	/** Ground position it was spawned at. */
	FVector Home = FVector::ZeroVector;
	FVector AttackDirection = FVector::ForwardVector;

private:
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);
	void HandlePostureBroken();
	/** Bosses and those with a name finish what they do before they fall, because their attacks leave things behind that have to be cleared away. */
	bool MayFall() const;
	void FallToKnees();

	bool LivesInCamp() const { return Orders.Camp != INDEX_NONE; }
	/** Walks its round, or stands at the fire. */
	void TickCamp(float DeltaSeconds);
	void TickIdle(float DeltaSeconds);
	void TickReturning(float DeltaSeconds);
	void TickChase(float DeltaSeconds);
	/** Where it goes while it waits for its turn, or until an attack reaches. */
	void TickPosition(float DeltaSeconds, float Gap, bool bMayStrike);
	bool TryStartAct(float Gap);
	void StrikeAct();
	/** Goes on with the follow-up, or is over. */
	void EndAct();
	/** Hurts the player with a share of the harm of this attack. Returns what was applied: 0 when it was dodged or blocked. */
	float StrikeTarget(const FRPGEnemyAttackRow& Attack, float HarmShare, float Push);
	/** Whoever else stands in the blow: the servants of the player, and the player while it goes for one of them. */
	void StrikeOthers(const FRPGEnemyAttackRow& Attack, const FRPGEnemyThreat& Area);
	/** It fights somebody who serves the player. Nobody takes hold of those. */
	bool IsOnServant() const { return Target.Pawn && Target.Pawn == Servant.Get(); }
	void ShowStrike(const FRPGEnemyAttackRow& Attack) const;
	void TraceStrike(const FRPGEnemyAttackRow& Attack, bool bInside, float Applied) const;
	void ShootAct();
	void TickDrop();
	/** Keeps the player in its arms until time is up, until the player rolls, or until something hurts. */
	void TickHold();
	void LetGo();
	void BeginHop();
	void TickHop();
	void EndHop();
	/** The body leans into its blows. */
	void TickPose(float DeltaSeconds);
	/** The shield is up, and this comes from the front. */
	bool IsGuardedAgainst(const FRPGDamageInfo& Info) const;
	void FilterGuard(const FRPGDamageInfo& Info, float& Amount);
	void GetUp();

	/** Throws nooses and has a rope in its hand. */
	bool IsRoper() const;
	/** Many small ones that fly as one: bodies do not stop it, and it is never still. */
	bool IsFlock() const;
	void ExecuteNoose();
	/** Hauls the player in until they arrive, roll, or the hangman is stopped. Then the noose is pulled tight. */
	void TickNoose();
	/** Draws the empty rope back after a miss. */
	void TickRope();
	/** Lets go of whoever hangs in it. */
	void DropRope();
	/** Feathers and blood, and a few that got away. */
	void BurstFlock();
	FVector ComputeSteering(const FVector& Direction, float Distance);
	/** Walks sideways for a moment after pushing against something without getting anywhere. */
	void WatchProgress(const FVector& Direction);

	UPROPERTY(Transient) TObjectPtr<URPGEnemyRopeComponent> Rope;

	FRPGCampOrders Orders;
	/** The point of its round that it walks to, and the direction in which it goes on from there. */
	int32 PatrolPoint = 0;
	int32 PatrolStep = 1;
	float PatrolSince = 0.f;

	FRPGEnemyAttack ChargeAttack;
	FVector SteerDirection = FVector::ZeroVector;
	FVector WanderTarget = FVector::ZeroVector;
	FVector CorpseVelocity = FVector::ZeroVector;
	FVector ProgressLocation = FVector::ZeroVector;
	FVector DetourDirection = FVector::ZeroVector;
	float DetourUntil = 0.f;
	float NextProgressCheck = 0.f;
	float NextSteerTime = 0.f;
	float NextWanderTime = 0.f;
	float NextStaggerTime = 0.f;
	float NextBlinkTime = 0.f;
	float NextSightTime = 0.f;
	float StaggerDuration = 0.25f;
	float RecoverDuration = 0.3f;
	float ChargeSpeed = 0.f;
	float ChargeRemaining = 0.f;
	/** 1 or -1: the side it circles and goes around obstacles on. */
	float PreferredSide = 1.f;
	/** The player was in range but behind something: walk closer instead of keeping the distance. */
	float BlockedSightUntil = 0.f;
	bool bChargeContactUsed = false;
	/** Besides the target. */
	TArray<TWeakObjectPtr<APawn>> ChargeTouched;
	/** Whom it goes for instead of the player. */
	TWeakObjectPtr<APawn> Servant;
	bool bHolds = false;
	bool bHoldBitten = false;
	bool bRoped = false;
	/** When the noose is pulled tight, in seconds of the attack. */
	float HaulSeconds = 1.f;
	/** On the clock. The empty rope is seen until then, and RopeEnd is where it lay. */
	float RopeUntil = 0.f;
	FVector RopeEnd = FVector::ZeroVector;

	enum class EActStage : uint8 { Raise, Hold, Fall };
	EActStage ActStage = EActStage::Raise;
	/** For those without a row in the table. */
	FRPGEnemyAttackRow OwnAct;
	/** The shield, while it waits. */
	const FRPGEnemyAttackRow* GuardAct = nullptr;
	const FRPGEnemyAttackRow* ThreatAct = nullptr;
	int32 ActSerial = 0;
	int32 DropsLeft = 0;
	float NextDropTime = 0.f;
	float NextCrack = 0.f;
	bool bGlinted = false;
	bool bCalledOut = false;
	bool bTrailed = false;
	/** The raised weapon stands still, which the model would go on with. */
	bool bFrozen = false;
	bool bBlocked = false;
	float ThreatUntil = 0.f;
	float NextThreatTime = 0.f;
	float CircleSeconds = 0.f;
	float RetreatSeconds = 0.f;
	/** Lean and twist in degrees, and what they are on their way to. */
	FVector2D Pose = FVector2D::ZeroVector;
	FVector2D PoseGoal = FVector2D::ZeroVector;
	bool bHops = false;
	FVector HopFrom = FVector::ZeroVector;
	FVector HopTo = FVector::ZeroVector;
	bool bLies = false;
	/** On the clock. Negative while nobody has called it. */
	float StirAt = -1.f;
	bool bDeathHandled = false;
	bool bCorpseMoving = false;
	bool bKneels = false;
};
