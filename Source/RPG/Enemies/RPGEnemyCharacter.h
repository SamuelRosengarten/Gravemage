#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGTypes.h"
#include "Enemies/RPGEnemyCombat.h"
#include "GameFramework/Character.h"
#include "RPGEnemyCharacter.generated.h"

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

/**
 * Any regular enemy, configured by a row of Content/Data/Enemies.json.
 * Runs without a controller, a nav mesh or timers: one small state machine driven by Tick, so hit-stop slows it down too.
 */
UCLASS()
class RPG_API ARPGEnemyCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ARPGEnemyCharacter();

	/** Half the body height for a row. The spawner raises the actor by this much above the ground. */
	static float GetHalfHeightFor(const FRPGEnemyRow& InRow);

	/** Call between SpawnActorDeferred and FinishSpawning. */
	void Configure(const FRPGEnemyRow& InRow);

	/** Starts the fight now, wherever the player is. */
	void Alert();

	bool IsEnemyAlive() const;
	/** True while it telegraphs or attacks. */
	bool IsAttacking() const { return State == ERPGEnemyState::Windup || State == ERPGEnemyState::Attack; }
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
	virtual float GetDeathSeconds() const { return 0.45f; }
	virtual void TickFight(float DeltaSeconds);
	virtual void TickCorpse(float DeltaSeconds);
	virtual bool ShouldKeepFighting() const;
	/** Knockback and stagger. */
	virtual void ReactToHit(const FRPGDamageInfo& Info, float Applied);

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

	void BeginCharge(const FVector& Direction, float Speed, float Length, const FRPGEnemyAttack& InAttack);
	EChargeResult TickCharge(float DeltaSeconds);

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
	float SpeedScale = 1.f;
	/** Ground position it was spawned at. */
	FVector Home = FVector::ZeroVector;
	FVector AttackDirection = FVector::ForwardVector;

private:
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);

	void TickIdle(float DeltaSeconds);
	void TickReturning(float DeltaSeconds);
	void TickChase(float DeltaSeconds);
	void TickWindup(float DeltaSeconds);
	void BeginWindup();
	void PlaceTelegraph();
	void ExecuteAttack();
	void ExecuteMelee();
	void ExecuteRanged();
	void FinishAttack(float RecoverSeconds);
	bool TryStartAttack(float Gap);
	FVector ComputeSteering(const FVector& Direction, float Distance);
	/** Walks sideways for a moment after pushing against something without getting anywhere. */
	void WatchProgress(const FVector& Direction);
	URPGEnemySpawnSubsystem* GetSpawner() const;

	void ShowHealthBar();
	void UpdateHealthBar();

	UPROPERTY(Transient) TObjectPtr<USceneComponent> HealthBar;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HealthBarFill;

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
	float HealthBarUntil = 0.f;
	float ChargeSpeed = 0.f;
	float ChargeRemaining = 0.f;
	/** 1 or -1: the side it circles and goes around obstacles on. */
	float PreferredSide = 1.f;
	/** The player was in range but behind something: walk closer instead of keeping the distance. */
	float BlockedSightUntil = 0.f;
	bool bChargeContactUsed = false;
	bool bDeathHandled = false;
	bool bCorpseMoving = false;
};
