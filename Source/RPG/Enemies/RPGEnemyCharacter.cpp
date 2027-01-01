#include "Enemies/RPGEnemyCharacter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "RPG.h"

namespace RPGEnemyTuning
{
	constexpr float BaseHalfHeight = 55.f;
	constexpr float BaseRadius = 34.f;
	/** Share of the windup during which the aim still follows the player. */
	constexpr float AimLock = 0.5f;
	constexpr float WalkAcceleration = 2600.f;
	constexpr float WanderRadius = 350.f;
	/** In a camp: how far it steps from its place, its speed on a round, and for how long it tries to reach a point of it. */
	constexpr float CampWanderRadius = 110.f;
	constexpr float PatrolSpeed = 0.42f;
	constexpr float PatrolPatience = 45.f;
	constexpr float PatrolArrives = 140.f;
	/** Share of the notice range behind its back. */
	constexpr float BehindBack = 0.55f;
	constexpr float PackAlertRadius = 700.f;
	constexpr float ProjectileHeight = 60.f;
	constexpr float CorpseSeconds = 4.f;
	constexpr float CorpseGravity = 1600.f;
	constexpr float MaxKnockback = 1800.f;
	/** Weaker pushes only shove. Lifting everyone off the ground let the quickest wand juggle an enemy until it died. */
	constexpr float LiftKnockback = 400.f;
	/** Scale squared from which an enemy is too heavy to be staggered again and again. */
	constexpr float EliteWeight = 2.f;
	/** Share of AggroRange within which an enemy notices a player on another floor. Short, so that nobody waits at the bridge. */
	constexpr float OtherFloorAggro = 0.35f;
	/** Share of its health that an enemy gets back when it has given up. Not all of it, so that no captain is ever a dead end. */
	constexpr float EnemyRecovery = 0.15f;
	/** Whoever walks and gets less far than this in a second is stuck. */
	constexpr float ProgressDistance = 45.f;
	constexpr float DetourSeconds = 0.7f;
	/** The drowned: how long their arms stay shut, when they bite meanwhile, and how much of the blow that is. */
	constexpr float HoldSeconds = 0.95f;
	constexpr float HoldBite = 0.6f;
	constexpr float HoldBiteDamage = 0.6f;
	/** And the river that comes out of them: a lane from the chest. */
	constexpr float VomitNear = 130.f;
	constexpr float VomitRange = 400.f;
	constexpr float VomitHalfWidth = 48.f;
	constexpr float VomitDamage = 0.85f;
	constexpr float VomitInterval = 6.5f;
	/** The hangmen: length and half the width of the lane of a noose, compared to AttackRange, and how fast they haul. */
	constexpr float NooseReach = 1.12f;
	constexpr float NooseHalfWidth = 46.f;
	constexpr float NoosePull = 0.95f;
	constexpr float NooseShortest = 0.45f;
	constexpr float NooseLongest = 1.5f;
	/** Of the blow, when it is pulled tight. */
	constexpr float StrangleDamage = 0.7f;
	constexpr float RopeReturns = 0.4f;
	const FName NooseBone(TEXT("loop1"));
	const FName NooseHand(TEXT("palm_r"));
	constexpr float FlockFall = 0.8f;
	const FLinearColor WarningFlash(1.9f, 0.62f, 0.42f);

	/** Ranged enemies feel different per element: a slow fan of spores, a fast arrow, twin sparks. */
	struct FVolley
	{
		int32 Count = 1;
		float Spread = 0.f;
		float Speed = 900.f;
		float Radius = 20.f;
	};

	FVolley GetVolley(ERPGElement Element)
	{
		switch (Element)
		{
		case ERPGElement::Nature: return { 3, 20.f, 650.f, 20.f };
		case ERPGElement::Lightning: return { 2, 12.f, 1050.f, 16.f };
		case ERPGElement::Physical: return { 1, 0.f, 1350.f, 14.f };
		case ERPGElement::Fire: return { 1, 0.f, 850.f, 30.f };
		default: return { 1, 0.f, 950.f, 20.f };
		}
	}
}

ARPGEnemyCharacter::ARPGEnemyCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(RPGEnemyTuning::BaseRadius, RPGEnemyTuning::BaseHalfHeight);
	Capsule->SetGenerateOverlapEvents(true);
	// Nobody should end up standing on a slime.
	Capsule->CanCharacterStepUpOn = ECB_No;

	// The body is drawn by the visual component.
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->PrimaryComponentTick.bStartWithTickEnabled = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->bOrientRotationToMovement = false;
	Movement->bUseControllerDesiredRotation = false;
	Movement->bEnablePhysicsInteraction = false;
	Movement->MaxAcceleration = RPGEnemyTuning::WalkAcceleration;
	Movement->BrakingDecelerationWalking = 1400.f;
	Movement->GroundFriction = 6.f;

	Health = CreateDefaultSubobject<URPGHealthComponent>(TEXT("Health"));
	Health->Team = ERPGTeam::Enemy;

	Visual = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Visual"));
	Visual->SetupAttachment(RootComponent);
	Visual->SetRelativeLocation(FVector(0.f, 0.f, -RPGEnemyTuning::BaseHalfHeight));

	Telegraph = CreateDefaultSubobject<URPGEnemyTelegraphComponent>(TEXT("Telegraph"));
	Telegraph->SetupAttachment(RootComponent);
}

float ARPGEnemyCharacter::GetHalfHeightFor(const FRPGEnemyRow& InRow)
{
	return RPGEnemyTuning::BaseHalfHeight * FMath::Max(0.3f, InRow.Scale);
}

float ARPGEnemyCharacter::GetRadiusFor(const FRPGEnemyRow& InRow)
{
	// Her belly hangs far out behind her. Shots at it have to count.
	static const FName Broodmother(TEXT("Broodmother"));
	return InRow.Id == Broodmother ? 150.f : RPGEnemyTuning::BaseRadius * FMath::Max(0.3f, InRow.Scale);
}

bool ARPGEnemyCharacter::IsGrabber() const
{
	static const FName Drowned(TEXT("Drowned"));
	return Row.GetVisualId() == Drowned;
}

bool ARPGEnemyCharacter::IsRoper() const
{
	static const FName Hangman(TEXT("Hangman"));
	return Row.GetVisualId() == Hangman;
}

bool ARPGEnemyCharacter::IsFlock() const
{
	static const FName CrowSwarm(TEXT("CrowSwarm"));
	return Row.GetVisualId() == CrowSwarm;
}

float ARPGEnemyCharacter::GetDeathSeconds() const
{
	return IsFlock() ? RPGEnemyTuning::FlockFall : 0.45f;
}

void ARPGEnemyCharacter::Configure(const FRPGEnemyRow& InRow)
{
	Row = InRow;
	EnemyId = InRow.Id;

	const float HalfHeight = GetHalfHeightFor(Row);
	GetCapsuleComponent()->SetCapsuleSize(GetRadiusFor(Row), HalfHeight);
	Visual->SetRelativeLocation(FVector(0.f, 0.f, -HalfHeight));
	GetCharacterMovement()->MaxWalkSpeed = Row.MoveSpeed;

	Health->Resistances = Row.Resistances;
	Health->InitHealth(Row.MaxHealth);
}

void ARPGEnemyCharacter::BeginPlay()
{
	Super::BeginPlay();

	if (Row.Id.IsNone())
	{
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
		const FRPGEnemyRow* FoundRow = Data ? Data->FindEnemy(EnemyId) : nullptr;
		if (!FoundRow)
		{
			UE_LOG(LogRPG, Error, TEXT("Enemy %s has no row for id '%s'"), *GetName(), *EnemyId.ToString());
			Destroy();
			return;
		}
		Configure(*FoundRow);
	}

	const float HalfHeight = GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	Home = GetActorLocation() - FVector(0.f, 0.f, HalfHeight);
	WanderTarget = Home;
	PreferredSide = FMath::RandBool() ? 1.f : -1.f;
	// Spreads the steering sweeps of a pack over several frames.
	NextSteerTime = FMath::FRandRange(0.f, 0.15f);
	NextWanderTime = FMath::FRandRange(0.5f, 4.f);

	Visual->InitVisual(Row.GetVisualId(), HalfHeight * 2.f, Row.Color);
	// A model is as large as the enemy it was made for. Variants of another size are scaled.
	const URPGDataSubsystem* Rows = URPGDataSubsystem::Get(this);
	const FRPGEnemyRow* Original = Rows && !Row.VisualId.IsNone() ? Rows->FindEnemy(Row.VisualId) : nullptr;
	if (Original && Original->Scale > 0.f && !FMath::IsNearlyEqual(Original->Scale, Row.Scale))
	{
		Visual->SetRelativeScale3D(FVector(Row.Scale / Original->Scale));
	}
	Health->OnDamaged.AddUObject(this, &ARPGEnemyCharacter::HandleDamaged);
	Health->OnDeath.AddUObject(this, &ARPGEnemyCharacter::HandleDeath);

	if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
	{
		Spawner->RegisterEnemy(this);
	}
}

void ARPGEnemyCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
	{
		Spawner->UnregisterEnemy(this);
	}
	Super::EndPlay(EndPlayReason);
}

URPGEnemySpawnSubsystem* ARPGEnemyCharacter::GetSpawner() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetSubsystem<URPGEnemySpawnSubsystem>() : nullptr;
}

bool ARPGEnemyCharacter::IsEnemyAlive() const
{
	return !bDeathHandled && Health->IsAlive();
}

float ARPGEnemyCharacter::GetAttackProgress() const
{
	return State == ERPGEnemyState::Windup ? FMath::Clamp(StateTime / FMath::Max(0.05f, Row.AttackWindup), 0.f, 1.f) : (State == ERPGEnemyState::Attack ? 1.f : 0.f);
}

const TCHAR* ARPGEnemyCharacter::GetStateText() const
{
	switch (State)
	{
	case ERPGEnemyState::Idle: return TEXT("idle");
	case ERPGEnemyState::Chase: return TEXT("chasing");
	case ERPGEnemyState::Windup: return TEXT("winding up");
	case ERPGEnemyState::Attack: return TEXT("attacking");
	case ERPGEnemyState::Recover: return TEXT("recovering");
	case ERPGEnemyState::Staggered: return TEXT("staggered");
	case ERPGEnemyState::Returning: return TEXT("returning");
	default: return TEXT("dead");
	}
}

// --- State machine ---------------------------------------------------------------------------------------------------

void ARPGEnemyCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Clock += DeltaSeconds;
	StateTime += DeltaSeconds;
	TickRope();

	if (State == ERPGEnemyState::Dead)
	{
		TickCorpse(DeltaSeconds);
		return;
	}

	Target = RPGEnemyCombat::FindTarget(this);

	if (State == ERPGEnemyState::Idle)
	{
		TickIdle(DeltaSeconds);
		return;
	}
	if (State == ERPGEnemyState::Returning)
	{
		TickReturning(DeltaSeconds);
		return;
	}

	if (!ShouldKeepFighting())
	{
		SetState(ERPGEnemyState::Returning);
		OnFightEnded();
		return;
	}
	if (State == ERPGEnemyState::Staggered)
	{
		if (StateTime >= StaggerDuration)
		{
			SetState(ERPGEnemyState::Chase);
		}
		return;
	}
	TickFight(DeltaSeconds);
}

void ARPGEnemyCharacter::SetState(ERPGEnemyState NewState)
{
	if (State == ERPGEnemyState::Dead)
	{
		return;
	}

	// Whatever interrupted the previous state, nothing of it may linger.
	bHolds = false;
	bVomits = false;
	if (bKneels)
	{
		bKneels = false;
		Visual->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()), FRotator::ZeroRotator);
	}
	DropRope();
	Telegraph->HideTelegraph();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, IsFlock() ? ECR_Ignore : ECR_Block);
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = Row.MoveSpeed * SpeedScale;
	Movement->MaxAcceleration = RPGEnemyTuning::WalkAcceleration;

	State = NewState;
	StateTime = 0.f;
	NextBlinkTime = 0.f;
}

void ARPGEnemyCharacter::SetCampOrders(const FRPGCampOrders& InOrders)
{
	Orders = InOrders;
	PatrolPoint = 0;
	PatrolStep = 1;
	PatrolSince = Clock;
}

void ARPGEnemyCharacter::Strengthen(float HealthScale, float DamageScale, float XPScale)
{
	if (IsEnemyAlive())
	{
		Row.MaxHealth *= HealthScale;
		Row.Damage *= DamageScale;
		Row.XP = FMath::RoundToInt32(Row.XP * XPScale);
		Health->SetMaxHealth(Row.MaxHealth);
	}
}

void ARPGEnemyCharacter::StartFight()
{
	if (Orders.Patrol.Num() > 0)
	{
		// Whoever is on a round comes back to where it left it.
		Home = GetGroundLocation();
	}
	SetState(ERPGEnemyState::Chase);
	NextAttackTime = Clock + FMath::FRandRange(0.2f, 0.7f);
	OnFightStarted();
}

void ARPGEnemyCharacter::Stir(float Seconds)
{
	// The clip of a hatching egg bursts at the usual moment of a blow.
	Visual->PlayAction(TEXT("Cast"), Seconds / URPGVisualComponent::BlowFraction);
	Visual->Flash(RPGEnemyTuning::WarningFlash, 0.15f);
}

void ARPGEnemyCharacter::Alert()
{
	if (!IsBoss() && !IsAwake() && GetSpawner() && !GetSpawner()->MayWake())
	{
		return;
	}
	ForcedAggroUntil = Clock + 6.f;
	if (IsEnemyAlive() && State == ERPGEnemyState::Idle)
	{
		StartFight();
	}
}

bool ARPGEnemyCharacter::IsTargetNear(float Range) const
{
	if (!Target.IsValidTarget())
	{
		return false;
	}
	const FVector TargetLocation = Target.Pawn->GetActorLocation();
	if (LivesInCamp())
	{
		const FVector Away = TargetLocation - GetActorLocation();
		// Of the range in the row, which the caller may have shortened.
		const double Reach = Orders.NoticeRange * Range / FMath::Max(1.f, Row.AggroRange)
			* (!IsBoss() && FVector::DotProduct(Away, GetActorForwardVector()) < 0.0 ? RPGEnemyTuning::BehindBack : 1.f);
		return Away.Size2D() < Reach && HasLineOfSight();
	}
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	if (Spawner && Spawner->HasFloors())
	{
		if (Spawner->SharesFloor(GetActorLocation(), TargetLocation))
		{
			return true;
		}
		Range *= RPGEnemyTuning::OtherFloorAggro;
	}
	return FVector::Dist2D(TargetLocation, GetActorLocation()) < Range;
}

bool ARPGEnemyCharacter::ShouldKeepFighting() const
{
	if (!Target.IsValidTarget())
	{
		return false;
	}
	if (Clock < ForcedAggroUntil)
	{
		return true;
	}
	if (LivesInCamp())
	{
		return FVector::Dist2D(Target.Pawn->GetActorLocation(), Home) < Orders.Leash;
	}
	// A court may be longer than the leash.
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	if (Spawner && Spawner->HasFloors() && Spawner->SharesFloor(GetActorLocation(), Target.Pawn->GetActorLocation()))
	{
		return true;
	}
	const float LeashDistance = FMath::Max(Row.AggroRange * 1.8f, Row.AggroRange + 600.f);
	return FVector::Dist2D(Target.Pawn->GetActorLocation(), GetActorLocation()) < LeashDistance
		&& FVector::Dist2D(Home, GetActorLocation()) < LeashDistance * 2.f;
}

void ARPGEnemyCharacter::TickIdle(float DeltaSeconds)
{
	if (IsTargetNear(Row.AggroRange) && (IsBoss() || !GetSpawner() || GetSpawner()->MayWake()))
	{
		StartFight();
		if (URPGEnemySpawnSubsystem* Spawner = CallsOthers() ? GetSpawner() : nullptr)
		{
			Spawner->AlertNearby(this, RPGEnemyTuning::PackAlertRadius);
		}
		return;
	}

	if (IsRooted() || TickRest(DeltaSeconds))
	{
		return;
	}
	if (LivesInCamp())
	{
		TickCamp(DeltaSeconds);
		return;
	}
	if (Clock >= NextWanderTime)
	{
		NextWanderTime = Clock + FMath::FRandRange(2.5f, 6.f);
		WanderTarget = Home + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(80.f, RPGEnemyTuning::WanderRadius);
	}
	const FVector ToGoal = WanderTarget - GetActorLocation();
	const float Distance = static_cast<float>(ToGoal.Size2D());
	if (Distance > 40.f)
	{
		Steer(ToGoal.GetSafeNormal2D(), Distance, 0.35f);
		TurnTowards(SteerDirection, DeltaSeconds, 240.f);
	}
}

void ARPGEnemyCharacter::TickCamp(float DeltaSeconds)
{
	if (Orders.Patrol.IsValidIndex(PatrolPoint))
	{
		const FVector Goal = Orders.Patrol[PatrolPoint];
		const float Distance = static_cast<float>(FVector::Dist2D(Goal, GetActorLocation()));
		if (Distance < RPGEnemyTuning::PatrolArrives || Clock > PatrolSince + RPGEnemyTuning::PatrolPatience)
		{
			if (!Orders.Patrol.IsValidIndex(PatrolPoint + PatrolStep))
			{
				PatrolStep = -PatrolStep;
			}
			PatrolPoint = FMath::Clamp(PatrolPoint + PatrolStep, 0, Orders.Patrol.Num() - 1);
			PatrolSince = Clock;
			return;
		}
		Steer(GetPathDirection(Goal), Distance, RPGEnemyTuning::PatrolSpeed);
		TurnTowards(SteerDirection, DeltaSeconds, 240.f);
		return;
	}

	if (Clock >= NextWanderTime)
	{
		NextWanderTime = Clock + FMath::FRandRange(5.f, 12.f);
		WanderTarget = Home + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(0.f, RPGEnemyTuning::CampWanderRadius);
	}
	const FVector ToGoal = WanderTarget - GetActorLocation();
	const float Distance = static_cast<float>(ToGoal.Size2D());
	if (Distance > 40.f)
	{
		Steer(ToGoal.GetSafeNormal2D(), Distance, 0.3f);
		TurnTowards(SteerDirection, DeltaSeconds, 200.f);
	}
	else
	{
		TurnTowards((Orders.Middle - GetActorLocation()).GetSafeNormal2D(), DeltaSeconds, 90.f);
	}
}

void ARPGEnemyCharacter::TickReturning(float DeltaSeconds)
{
	// A player who comes back early does not get free hits. Bosses finish their walk first.
	if (!IsBoss() && StateTime > 1.5f && IsTargetNear(Row.AggroRange * 0.7f))
	{
		StartFight();
		return;
	}

	const FVector ToHome = Home - GetActorLocation();
	const float Distance = static_cast<float>(ToHome.Size2D());
	const bool bTooLong = StateTime > 12.f;
	if (bTooLong)
	{
		TeleportTo(Home + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f), GetActorRotation());
	}
	if (bTooLong || Distance < 90.f)
	{
		RecoverHealth();
		SetState(ERPGEnemyState::Idle);
		OnReturnedHome();
		return;
	}
	Steer(GetPathDirection(Home), Distance, 1.f);
	TurnTowards(SteerDirection, DeltaSeconds);
}

void ARPGEnemyCharacter::RecoverHealth()
{
	Health->Heal(Row.MaxHealth * RPGEnemyTuning::EnemyRecovery);
}

void ARPGEnemyCharacter::TickFight(float DeltaSeconds)
{
	if (IsRooted())
	{
		return;
	}
	switch (State)
	{
	case ERPGEnemyState::Chase:
		TickChase(DeltaSeconds);
		break;

	case ERPGEnemyState::Windup:
		TickWindup(DeltaSeconds);
		break;

	case ERPGEnemyState::Attack:
	{
		if (bHolds)
		{
			TickHold();
			break;
		}
		if (bRoped)
		{
			TickNoose();
			break;
		}
		const EChargeResult Result = TickCharge(DeltaSeconds);
		if (Result != EChargeResult::Running && IsFlock())
		{
			// Birds do not run into walls. They turn.
			FinishAttack(0.2f);
		}
		else if (Result == EChargeResult::HitWall)
		{
			// Baiting a charge into a rock is rewarded.
			Visual->HitFlash(1.f);
			NextAttackTime = Clock + Row.AttackInterval;
			Stagger(1.1f);
		}
		else if (Result == EChargeResult::Finished)
		{
			FinishAttack(0.6f);
		}
		break;
	}

	case ERPGEnemyState::Recover:
		if (StateTime >= RecoverDuration)
		{
			SetState(ERPGEnemyState::Chase);
		}
		break;

	default:
		break;
	}
}

void ARPGEnemyCharacter::TickChase(float DeltaSeconds)
{
	const FVector ToTarget = GetTargetDirection();
	const float Gap = GetTargetGap();

	if (Clock >= NextAttackTime && TryStartAttack(Gap))
	{
		return;
	}

	// Distance band to hold until the next attack is ready.
	const bool bReady = Clock >= NextAttackTime;
	float Near = 0.f;
	float Far = Row.AttackRange * 0.6f;
	switch (Row.Behavior)
	{
	case ERPGEnemyBehavior::Ranged:
		Near = Row.AttackRange * 0.45f;
		Far = Row.AttackRange * 0.85f;
		break;
	case ERPGEnemyBehavior::Charger:
		Near = bReady ? 0.f : Row.AttackRange * 0.35f;
		Far = Row.AttackRange * 0.8f;
		break;
	default:
		// A pack that waits its turn circles just out of reach.
		Near = bReady ? 0.f : Row.AttackRange * 0.4f;
		Far = bReady ? Row.AttackRange * 0.6f : Row.AttackRange * 1.2f;
		break;
	}
	if (Clock < BlockedSightUntil)
	{
		Near = 0.f;
		Far = 0.f;
	}

	TurnTowards(ToTarget, DeltaSeconds);
	if (Gap > Far)
	{
		Steer(Target.Pawn ? GetPathDirection(Target.Pawn->GetActorLocation()) : ToTarget, Gap, 1.f);
	}
	else if (Gap < Near)
	{
		Steer(-ToTarget, 400.f, 0.8f);
	}
	else
	{
		Steer(FVector(-ToTarget.Y, ToTarget.X, 0.f) * PreferredSide, 300.f, IsFlock() ? 1.f : 0.4f);
	}
}

bool ARPGEnemyCharacter::TryStartAttack(float Gap)
{
	const bool bVomit = IsGrabber() && Gap > RPGEnemyTuning::VomitNear && Gap < RPGEnemyTuning::VomitRange * 0.9f && Clock >= NextVomitTime;
	const float StartRange = Row.Behavior == ERPGEnemyBehavior::Melee ? Row.AttackRange * 0.75f : Row.AttackRange * 0.9f;
	if (Gap > StartRange && !bVomit)
	{
		return false;
	}

	if (Row.Behavior != ERPGEnemyBehavior::Melee)
	{
		if (Clock < NextSightTime)
		{
			return false;
		}
		NextSightTime = Clock + 0.25f;
		if (!HasLineOfSight())
		{
			BlockedSightUntil = Clock + 0.6f;
			return false;
		}
	}

	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	if (Spawner && !Spawner->HasFreeAttackSlot())
	{
		NextAttackTime = Clock + FMath::FRandRange(0.2f, 0.5f);
		return false;
	}
	BeginWindup();
	if (bVomit)
	{
		bVomits = true;
		NextVomitTime = Clock + RPGEnemyTuning::VomitInterval;
		Visual->PlayAction(TEXT("Cast"), Row.AttackWindup / URPGVisualComponent::BlowFraction);
		Telegraph->ShowLane(GetGroundLocation(), AttackDirection, RPGEnemyTuning::VomitRange + GetBodyRadius(), RPGEnemyTuning::VomitHalfWidth, Row.AttackWindup, Row.Color);
	}
	return true;
}

void ARPGEnemyCharacter::BeginWindup()
{
	SetState(ERPGEnemyState::Windup);
	AttackDirection = GetTargetDirection();
	// Who has a second blow does not always strike the same way.
	static const FName OtherBlow(TEXT("Attack2"));
	const FName Blow = Visual->HasAction(OtherBlow) && FMath::RandBool() ? OtherBlow : FName(TEXT("Attack"));
	Visual->PlayAction(Row.Behavior == ERPGEnemyBehavior::Ranged ? FName(TEXT("Cast")) : Blow, Row.AttackWindup / URPGVisualComponent::BlowFraction);
	PlaceTelegraph();
}

void ARPGEnemyCharacter::PlaceTelegraph()
{
	const FVector Ground = GetGroundLocation();
	const float BodyRadius = GetBodyRadius();
	switch (Row.Behavior)
	{
	case ERPGEnemyBehavior::Ranged:
		if (IsRoper())
		{
			Telegraph->ShowLane(Ground + AttackDirection * BodyRadius, AttackDirection, GetNooseLength(), RPGEnemyTuning::NooseHalfWidth, Row.AttackWindup, Row.Color);
			break;
		}
		Telegraph->ShowLane(Ground + AttackDirection * BodyRadius, AttackDirection, FMath::Min(Row.AttackRange, 450.f), 16.f, Row.AttackWindup, Row.Color);
		break;
	case ERPGEnemyBehavior::Charger:
		Telegraph->ShowLane(Ground, AttackDirection, Row.AttackRange * 1.35f + BodyRadius, BodyRadius + 12.f, Row.AttackWindup, Row.Color);
		break;
	default:
		Telegraph->ShowCircle(Ground + AttackDirection * (BodyRadius + Row.AttackRange * 0.5f), Row.AttackRange * 0.5f + 20.f, Row.AttackWindup, Row.Color);
		break;
	}
}

void ARPGEnemyCharacter::TickWindup(float DeltaSeconds)
{
	const float Alpha = StateTime / FMath::Max(0.05f, Row.AttackWindup);
	if (Alpha < RPGEnemyTuning::AimLock)
	{
		AttackDirection = GetTargetDirection();
	}
	TurnTowards(AttackDirection, DeltaSeconds, 900.f);
	BlinkTelegraph(Alpha);

	const float BodyRadius = GetBodyRadius();
	float Offset = 0.f;
	if (Row.Behavior == ERPGEnemyBehavior::Ranged)
	{
		Offset = BodyRadius;
	}
	else if (Row.Behavior == ERPGEnemyBehavior::Melee && !bVomits)
	{
		Offset = BodyRadius + Row.AttackRange * 0.5f;
	}
	Telegraph->Place(GetGroundLocation() + AttackDirection * Offset, AttackDirection);

	if (Alpha >= 1.f)
	{
		ExecuteAttack();
	}
}

void ARPGEnemyCharacter::ExecuteAttack()
{
	if (bVomits)
	{
		ExecuteVomit();
		return;
	}
	if (IsRoper())
	{
		ExecuteNoose();
		return;
	}
	switch (Row.Behavior)
	{
	case ERPGEnemyBehavior::Ranged:
		ExecuteRanged();
		break;
	case ERPGEnemyBehavior::Charger:
		SetState(ERPGEnemyState::Attack);
		BeginCharge(AttackDirection, 1400.f, Row.AttackRange * 1.35f, MakeAttack(TEXT("Charge"), 1.f, 650.f));
		break;
	default:
		ExecuteMelee();
		break;
	}
}

void ARPGEnemyCharacter::ExecuteMelee()
{
	const float HitRadius = Row.AttackRange * 0.5f + 20.f;
	const FVector HitCenter = GetGroundLocation() + AttackDirection * (GetBodyRadius() + Row.AttackRange * 0.5f);
	if (Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight)
	{
		// Captains and everyone larger
		RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), GetBodyRadius() + Row.AttackRange, Row.Element, 2.f, AttackDirection, 120.f);
	}
	if (Target.IsValidTarget()
		&& FVector::Dist2D(Target.Pawn->GetActorLocation(), HitCenter) <= HitRadius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.5f)
	{
		URPGEnemySpawnSubsystem* Spawner = GetSpawner();
		const bool bGrab = IsGrabber() && Spawner && Spawner->CanTakeHold();
		const float Applied = RPGEnemyCombat::HitTarget(Target, MakeAttack(bGrab ? TEXT("Grab") : TEXT("Lunge"), 1.f, bGrab ? 0.f : 380.f + 120.f * Row.Scale), AttackDirection);
		// Nothing applied means dodged, or caught on a shield.
		if (bGrab && Applied > 0.f && Target.IsValidTarget())
		{
			Spawner->ReportHold(RPGEnemyTuning::HoldSeconds);
			SetState(ERPGEnemyState::Attack);
			bHolds = true;
			bHoldBitten = false;
			GetCharacterMovement()->StopMovementImmediately();
			return;
		}
	}

	// The body follows the blow, hit or miss.
	LaunchCharacter(AttackDirection * FMath::Clamp(Row.AttackRange * 4.5f, 450.f, 900.f) + FVector(0.f, 0.f, 130.f), true, true);
	FinishAttack(0.4f);
}

void ARPGEnemyCharacter::TickHold()
{
	const bool bClose = Target.IsValidTarget() && GetTargetGap() < Row.AttackRange + 40.f;
	const bool bCaught = bClose && RPGEnemyCombat::HoldBack(Target, 0.f);
	if (!bCaught || StateTime >= RPGEnemyTuning::HoldSeconds)
	{
		if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
		{
			// Torn free: the others may move again at once.
			Spawner->ReportHold(0.f);
		}
		FinishAttack(0.8f);
		return;
	}
	if (!bHoldBitten && StateTime >= RPGEnemyTuning::HoldBite)
	{
		bHoldBitten = true;
		RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Bite"), RPGEnemyTuning::HoldBiteDamage, 0.f), AttackDirection);
	}
}

void ARPGEnemyCharacter::ExecuteVomit()
{
	const FVector Ground = GetGroundLocation();
	const FVector End = Ground + AttackDirection * (GetBodyRadius() + RPGEnemyTuning::VomitRange);
	if (Target.IsValidTarget()
		&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Ground, End) <= RPGEnemyTuning::VomitHalfWidth + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f)
	{
		RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Vomit"), RPGEnemyTuning::VomitDamage, 320.f), AttackDirection);
	}
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		const FRPGFXLook Look(ERPGElement::Physical);
		const FVector Mouth = Ground + AttackDirection * (GetBodyRadius() + 10.f) + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 1.5f);
		RPGFX::Sparks(*Field, Mouth, (AttackDirection + FVector(0.f, 0.f, 0.12f)).GetSafeNormal(), 11.f, 26, 1000.f, Look);
		for (int32 Index = 1; Index <= 4; ++Index)
		{
			const FVector Spot = Ground + AttackDirection * (GetBodyRadius() + RPGEnemyTuning::VomitRange * Index / 4.3f);
			RPGFX::Smoke(*Field, Spot + FVector(0.f, 0.f, 28.f), RPGEnemyTuning::VomitHalfWidth, 3, ERPGFXRamp::Blood, 0.8f);
			RPGFX::Debris(*Field, Spot, 5, 420.f, 13.f, ERPGFXRamp::Blood);
		}
	}
	FinishAttack(0.7f);
}

void ARPGEnemyCharacter::ExecuteRanged()
{
	const RPGEnemyTuning::FVolley Volley = RPGEnemyTuning::GetVolley(Row.Element);
	const FRPGEnemyAttack Shot = MakeAttack(TEXT("Shot"), 1.f, 220.f);
	const FVector Muzzle = GetGroundLocation() + AttackDirection * GetBodyRadius() + FVector(0.f, 0.f, RPGEnemyTuning::ProjectileHeight);
	for (int32 Index = 0; Index < Volley.Count; ++Index)
	{
		const float Angle = Volley.Spread * (Index - (Volley.Count - 1) * 0.5f);
		ARPGEnemyProjectile::Fire(GetWorld(), Shot, Muzzle, AttackDirection.RotateAngleAxis(Angle, FVector::UpVector),
			Volley.Speed, Volley.Radius, Row.AttackRange * 1.6f);
	}
	FinishAttack(0.35f);
}

// --- Rope ------------------------------------------------------------------------------------------------------------

URPGEnemyRopeComponent& ARPGEnemyCharacter::GetRope(bool bChain)
{
	if (!Rope)
	{
		Rope = NewObject<URPGEnemyRopeComponent>(this);
		Rope->SetupAttachment(RootComponent);
		Rope->RegisterComponent();
		Rope->SetChain(bChain);
	}
	return *Rope;
}

FVector ARPGEnemyCharacter::GetCaughtPlace() const
{
	// Looked up again, because this is also asked between two frames, when somebody died.
	const FRPGEnemyTarget Now = RPGEnemyCombat::FindTarget(this);
	return Now.Pawn ? Now.Pawn->GetActorLocation() + FVector(0.f, 0.f, 22.f) : GetActorLocation();
}

float ARPGEnemyCharacter::GetNooseLength() const
{
	return Row.AttackRange * RPGEnemyTuning::NooseReach;
}

void ARPGEnemyCharacter::ExecuteNoose()
{
	namespace Tuning = RPGEnemyTuning;

	const FVector Start = GetGroundLocation() + AttackDirection * GetBodyRadius();
	const FVector End = Start + AttackDirection * GetNooseLength();
	RopeEnd = End + FVector(0.f, 0.f, 12.f);
	RopeUntil = Clock + Tuning::RopeReturns;
	RPGEnemyCombat::ShowBone(Visual, Tuning::NooseBone, false);

	const bool bInLane = Target.IsValidTarget() && HasLineOfSight()
		&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Start, End) <= Tuning::NooseHalfWidth + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f;
	if (bInLane)
	{
		URPGEnemySpawnSubsystem* Spawner = GetSpawner();
		const bool bCatch = Spawner && Spawner->CanTakeHold();
		const float Applied = RPGEnemyCombat::HitTarget(Target, MakeAttack(bCatch ? TEXT("Noose") : TEXT("Lash"), 1.f, bCatch ? 0.f : 260.f), AttackDirection);
		if (bCatch && Applied > 0.f && Target.IsValidTarget())
		{
			const ACharacter* Caught = Cast<ACharacter>(Target.Pawn);
			const float Speed = Caught ? Caught->GetCharacterMovement()->MaxWalkSpeed * Tuning::NoosePull : 500.f;
			HaulSeconds = FMath::Clamp(GetTargetGap() / FMath::Max(1.f, Speed) + 0.15f, Tuning::NooseShortest, Tuning::NooseLongest);
			Spawner->ReportHold(HaulSeconds);
			SetState(ERPGEnemyState::Attack);
			bRoped = true;
			RPGEnemyCombat::ShowBone(Visual, Tuning::NooseBone, false);
			GetCharacterMovement()->StopMovementImmediately();
			// Hand over hand. The blow of this clip is the moment in which the noose closes.
			Visual->PlayAction(TEXT("Attack"), HaulSeconds / URPGVisualComponent::BlowFraction);
			return;
		}
	}
	FinishAttack(0.6f);
}

void ARPGEnemyCharacter::TickNoose()
{
	namespace Tuning = RPGEnemyTuning;

	const FVector Towards = -GetTargetDirection();
	const bool bArrived = GetTargetGap() < 25.f;
	if (!Target.IsValidTarget() || !RPGEnemyCombat::DragTarget(Target, Towards, bArrived ? 0.f : Tuning::NoosePull))
	{
		// The rope goes slack all at once, and he was leaning into it.
		Stagger(0.7f);
		return;
	}
	TurnTowards(-Towards, GetWorld()->GetDeltaSeconds(), 360.f);
	if (StateTime < HaulSeconds)
	{
		return;
	}
	// Whoever got stuck behind something on the way is not strangled.
	if (GetTargetGap() < 120.f)
	{
		RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Strangle"), Tuning::StrangleDamage, 420.f), -Towards);
	}
	FinishAttack(0.9f);
}

void ARPGEnemyCharacter::DropRope()
{
	if (bRoped)
	{
		bRoped = false;
		RopeEnd = GetCaughtPlace();
		RopeUntil = Clock + RPGEnemyTuning::RopeReturns;
		if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
		{
			Spawner->ReportHold(0.f);
		}
	}
}

void ARPGEnemyCharacter::TickRope()
{
	if (!IsRoper() || (!bRoped && RopeUntil <= 0.f))
	{
		return;
	}
	const FVector Hand = RPGEnemyCombat::GetBonePlace(Visual, RPGEnemyTuning::NooseHand, GetActorLocation() + AttackDirection * GetBodyRadius());
	if (bRoped)
	{
		GetRope(false).Draw(Hand, GetCaughtPlace(), 6.f, 27.f);
		return;
	}
	const float Left = (RopeUntil - Clock) / RPGEnemyTuning::RopeReturns;
	if (Left <= 0.f || State == ERPGEnemyState::Dead)
	{
		RopeUntil = 0.f;
		GetRope(false).HideRope();
		RPGEnemyCombat::ShowBone(Visual, RPGEnemyTuning::NooseBone, true);
		return;
	}
	GetRope(false).Draw(Hand, FMath::Lerp(Hand, RopeEnd, FMath::Min(1.f, Left * 1.4f)), 40.f * (1.f - Left), 30.f);
}

// --- Flock -----------------------------------------------------------------------------------------------------------

void ARPGEnemyCharacter::BurstFlock()
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (!Field || !Field->HasArt())
	{
		return;
	}
	const FVector Middle = GetActorLocation() + FVector(0.f, 0.f, 40.f);
	RPGFX::Debris(*Field, Middle, 16, 900.f, 15.f, ERPGFXRamp::Blood);
	RPGFX::Smoke(*Field, Middle, 90.f, 5, ERPGFXRamp::Blood, 0.85f);
	RPGFX::Sparks(*Field, Middle, FVector::UpVector, 85.f, 14, 850.f, FRPGFXLook(ERPGElement::Physical));
	// The sheet of small living things is the only one that may be missing.
	if (!ARPGFXField::LoadArt(TEXT("T_FX_Nature")))
	{
		return;
	}
	constexpr int32 Feathers = 22;
	for (int32 Index = 0; Index < Feathers; ++Index)
	{
		const FVector Out = FRotator(0.f, 360.f * Index / Feathers + FMath::FRandRange(-12.f, 12.f), 0.f).Vector();
		FRPGFXSprite Feather;
		Feather.Importance = ERPGFXImportance::Dust;
		Feather.Sheet = ERPGFXSheet::Nature;
		Feather.SetFrames(0, 4, FMath::FRandRange(5.f, 9.f));
		Feather.FramePhase = FMath::RandHelper(4);
		Feather.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
		Feather.Location = Middle + Out * FMath::FRandRange(10.f, 50.f) + FVector(0.f, 0.f, FMath::FRandRange(-20.f, 50.f));
		Feather.SetSize(FMath::FRandRange(15.f, 25.f));
		Feather.Travel = Out * FMath::FRandRange(70.f, 230.f);
		Feather.Ease = 3.f;
		Feather.Velocity = FVector(0.f, 0.f, FMath::FRandRange(-62.f, -36.f));
		Feather.bLands = true;
		Feather.Sway = FVector(0.f, FMath::FRandRange(10.f, 26.f), 5.f);
		Feather.SwayRate = FMath::FRandRange(2.f, 3.4f);
		Feather.Lifetime = FMath::FRandRange(2.8f, 4.6f);
		Feather.FadeOut = 1.f;
		Feather.Glow = 0.6f;
		Feather.Cover = 1.f;
		Field->Spawn(Feather);
	}
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const float Side = Index % 2 == 0 ? 1.f : -1.f;
		FRPGFXSprite Bird;
		Bird.Sheet = ERPGFXSheet::Nature;
		Bird.SetFrames(8, 4, FMath::FRandRange(11.f, 15.f));
		Bird.FramePhase = FMath::RandHelper(4);
		Bird.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
		Bird.Location = Middle;
		Bird.SetSize(60.f, 74.f);
		Bird.Velocity = FVector(FMath::FRandRange(40.f, 240.f), Side * FMath::FRandRange(260.f, 430.f), FMath::FRandRange(190.f, 320.f));
		Bird.Sway = FVector(0.f, 0.f, 9.f);
		Bird.SwayRate = 9.f;
		if (Side < 0.f)
		{
			Bird.Roll = 180.f;
			Bird.bFlipped = true;
		}
		Bird.Lifetime = FMath::FRandRange(2.f, 2.8f);
		Bird.FadeOut = 0.6f;
		Bird.Glow = 0.75f;
		Bird.Cover = 1.f;
		Field->Spawn(Bird);
	}
}

void ARPGEnemyCharacter::FinishAttack(float RecoverSeconds)
{
	NextAttackTime = Clock + Row.AttackInterval * FMath::FRandRange(0.85f, 1.2f);
	RecoverDuration = RecoverSeconds;
	if (FMath::RandBool())
	{
		PreferredSide = -PreferredSide;
	}
	SetState(ERPGEnemyState::Recover);
}

// --- Charge ----------------------------------------------------------------------------------------------------------

void ARPGEnemyCharacter::BeginCharge(const FVector& Direction, float Speed, float Length, const FRPGEnemyAttack& InAttack)
{
	AttackDirection = Direction;
	ChargeSpeed = Speed;
	ChargeRemaining = Length;
	ChargeAttack = InAttack;
	bChargeContactUsed = false;

	// Runs through bodies instead of stopping on them. SetState restores both.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCharacterMovement()->MaxWalkSpeed = Speed;
	GetCharacterMovement()->MaxAcceleration = 20000.f;
}

ARPGEnemyCharacter::EChargeResult ARPGEnemyCharacter::TickCharge(float DeltaSeconds)
{
	const float Step = FMath::Min(ChargeSpeed * DeltaSeconds, ChargeRemaining);
	const FVector Start = GetActorLocation();

	// Covers the path about to be travelled this frame.
	if (!bChargeContactUsed && Target.IsValidTarget())
	{
		const FVector TargetLocation = Target.Pawn->GetActorLocation();
		const float Reach = GetBodyRadius() + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.7f;
		if (RPGEnemyCombat::DistanceToSegment2D(TargetLocation, Start, Start + AttackDirection * Step) <= Reach)
		{
			bChargeContactUsed = true;
			// Thrown forward and out of the way.
			const FVector Aside = (TargetLocation - Start).GetSafeNormal2D();
			RPGEnemyCombat::HitTarget(Target, ChargeAttack, AttackDirection + Aside);
		}
	}

	// Once for each stretch of the way, flocks of birds excepted
	constexpr float Stretch = 150.f;
	if (!IsFlock() && FMath::FloorToInt32(ChargeRemaining / Stretch) != FMath::FloorToInt32((ChargeRemaining - Step) / Stretch))
	{
		RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), GetBodyRadius() + 30.f, Row.Element, IsBoss() ? 3.5f : 1.8f, AttackDirection, 180.f);
	}

	if (!HasClearPath(AttackDirection, Step + 25.f))
	{
		const float Body = GetBodyRadius() * 0.85f;
		const FVector Chest = GetGroundLocation() + FVector(0.f, 0.f, Body + 12.f);
		FHitResult Wall;
		if (!IsFlock() && RPGEnemyCombat::SweepObstacles(this, Chest, Chest + AttackDirection * (Step + 25.f), Body, Wall))
		{
			RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), GetBodyRadius() + 60.f, Row.Element, IsBoss() ? 5.f : 2.5f, AttackDirection, 180.f, &Wall);
		}
		GetCharacterMovement()->StopMovementImmediately();
		return EChargeResult::HitWall;
	}

	ChargeRemaining -= Step;
	if (ChargeRemaining <= 0.f)
	{
		GetCharacterMovement()->Velocity = AttackDirection * Row.MoveSpeed;
		return EChargeResult::Finished;
	}
	GetCharacterMovement()->Velocity = AttackDirection * ChargeSpeed;
	AddMovementInput(AttackDirection, 1.f);
	return EChargeResult::Running;
}

// --- Movement --------------------------------------------------------------------------------------------------------

FVector ARPGEnemyCharacter::GetTargetDirection() const
{
	const FVector Direction = Target.Pawn ? (Target.Pawn->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
	return Direction.IsNearlyZero() ? GetActorForwardVector() : Direction;
}

FVector ARPGEnemyCharacter::GetPathDirection(const FVector& Point) const
{
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	const FVector Waypoint = Spawner ? Spawner->GetWaypoint(GetActorLocation(), Point) : Point;
	const FVector Direction = (Waypoint - GetActorLocation()).GetSafeNormal2D();
	return Direction.IsNearlyZero() ? GetActorForwardVector() : Direction;
}

float ARPGEnemyCharacter::GetTargetGap() const
{
	if (!Target.Pawn)
	{
		return UE_BIG_NUMBER;
	}
	const float Distance = static_cast<float>(FVector::Dist2D(Target.Pawn->GetActorLocation(), GetActorLocation()));
	return FMath::Max(0.f, Distance - GetBodyRadius() - RPGEnemyCombat::GetRadius(Target.Pawn));
}

float ARPGEnemyCharacter::GetBodyRadius() const
{
	return GetCapsuleComponent()->GetScaledCapsuleRadius();
}

FVector ARPGEnemyCharacter::GetGroundLocation() const
{
	// The playable ground is flat, so the height at which it was spawned is right even while it is airborne.
	const FVector Location = GetActorLocation();
	return FVector(Location.X, Location.Y, Home.Z);
}

bool ARPGEnemyCharacter::HasClearPath(const FVector& Direction, float Distance) const
{
	const float Radius = GetBodyRadius() * 0.85f;
	const FVector Start = GetGroundLocation() + FVector(0.f, 0.f, Radius + 12.f);
	FHitResult Hit;
	return !RPGEnemyCombat::SweepObstacles(this, Start, Start + Direction * Distance, Radius, Hit);
}

bool ARPGEnemyCharacter::HasLineOfSight() const
{
	if (!Target.Pawn)
	{
		return false;
	}
	const FVector Lift(0.f, 0.f, RPGEnemyTuning::ProjectileHeight);
	const FVector TargetLocation = Target.Pawn->GetActorLocation();
	FHitResult Hit;
	return !RPGEnemyCombat::SweepObstacles(this, GetGroundLocation() + Lift, FVector(TargetLocation.X, TargetLocation.Y, Home.Z) + Lift, 14.f, Hit);
}

void ARPGEnemyCharacter::TurnTowards(const FVector& Direction, float DeltaSeconds, float DegreesPerSecond)
{
	if (Direction.IsNearlyZero())
	{
		return;
	}
	const float CurrentYaw = static_cast<float>(GetActorRotation().Yaw);
	const float WantedYaw = static_cast<float>(Direction.Rotation().Yaw);
	SetActorRotation(FRotator(0.f, FMath::FixedTurn(CurrentYaw, WantedYaw, DegreesPerSecond * DeltaSeconds), 0.f));
}

void ARPGEnemyCharacter::Steer(const FVector& Direction, float Distance, float SpeedFraction)
{
	if (Clock >= NextSteerTime)
	{
		NextSteerTime = Clock + FMath::FRandRange(0.1f, 0.15f);
		SteerDirection = ComputeSteering(Direction, Distance);
	}
	if (SpeedFraction >= 1.f)
	{
		WatchProgress(Direction);
	}
	// Input is consumed every frame, the direction is only refreshed now and then.
	AddMovementInput(Clock < DetourUntil ? DetourDirection : SteerDirection, SpeedFraction);
}

void ARPGEnemyCharacter::WatchProgress(const FVector& Direction)
{
	if (Clock < NextProgressCheck)
	{
		return;
	}
	// Only while it kept walking since the last look. Attacks and staggers in between start a new measurement.
	const bool bWalkedOn = Clock < NextProgressCheck + 0.2f && StateTime > 1.f;
	const FVector Location = GetActorLocation();
	if (bWalkedOn && FVector::Dist2D(Location, ProgressLocation) < RPGEnemyTuning::ProgressDistance)
	{
		PreferredSide = -PreferredSide;
		DetourUntil = Clock + RPGEnemyTuning::DetourSeconds;
		DetourDirection = Direction.RotateAngleAxis(FMath::FRandRange(80.f, 140.f) * PreferredSide, FVector::UpVector);
	}
	ProgressLocation = Location;
	NextProgressCheck = Clock + 1.f;
}

FVector ARPGEnemyCharacter::ComputeSteering(const FVector& Direction, float Distance)
{
	FVector Wanted = Direction;
	if (const URPGEnemySpawnSubsystem* Spawner = GetSpawner())
	{
		const FVector Combined = (Direction + Spawner->GetSeparation(this) * 1.2f).GetSafeNormal2D();
		if (!Combined.IsNearlyZero())
		{
			Wanted = Combined;
		}
	}

	const float LookAhead = FMath::Clamp(Distance, 30.f, 180.f + GetBodyRadius());
	if (HasClearPath(Wanted, LookAhead))
	{
		return Wanted;
	}
	// Goes around, trying first the side that worked last time so that it does not jitter in front of a rock.
	for (const float Angle : { 35.f, 70.f, 110.f })
	{
		for (const float Side : { PreferredSide, -PreferredSide })
		{
			const FVector Candidate = Wanted.RotateAngleAxis(Angle * Side, FVector::UpVector);
			if (HasClearPath(Candidate, LookAhead))
			{
				PreferredSide = Side;
				return Candidate;
			}
		}
	}
	return Wanted;
}

// --- Damage and death ------------------------------------------------------------------------------------------------

FRPGEnemyAttack ARPGEnemyCharacter::MakeAttack(const TCHAR* AttackName, float DamageScale, float Knockback) const
{
	FRPGEnemyAttack Result;
	Result.Damage = Row.Damage * DamageScale;
	Result.Element = Row.Element;
	Result.SourceId = FName(*FString::Printf(TEXT("%s_%s"), *Row.Id.ToString(), AttackName));
	Result.Knockback = Knockback;
	Result.Color = Row.Color;
	Result.Source = const_cast<ARPGEnemyCharacter*>(this);
	return Result;
}

void ARPGEnemyCharacter::BlinkTelegraph(float Alpha)
{
	if (Clock >= NextBlinkTime)
	{
		NextBlinkTime = Clock + FMath::Lerp(0.22f, 0.09f, FMath::Clamp(Alpha, 0.f, 1.f));
		Visual->Flash(RPGEnemyTuning::WarningFlash, 0.05f);
	}
}

void ARPGEnemyCharacter::HandleDamaged(const FRPGDamageInfo& Info, float Applied)
{
	// The killing blow arrives here first, with no health left. HandleDeath follows.
	if (!IsEnemyAlive())
	{
		return;
	}

	const ARPGFXField* Field = ARPGFXField::Get(this);
	Visual->HitFlash(Field ? 0.4f + 0.2f * static_cast<int32>(Field->Blow.Weight) : 0.6f);
	ForcedAggroUntil = Clock + 6.f;
	if (State == ERPGEnemyState::Idle || State == ERPGEnemyState::Returning)
	{
		StartFight();
		if (URPGEnemySpawnSubsystem* Spawner = CallsOthers() ? GetSpawner() : nullptr)
		{
			Spawner->AlertNearby(this, RPGEnemyTuning::PackAlertRadius);
		}
	}
	ReactToHit(Info, Applied);
}

void ARPGEnemyCharacter::ReactToHit(const FRPGDamageInfo& Info, float Applied)
{
	if (IsRooted())
	{
		Visual->PlayAction(TEXT("Hit"), 0.3f);
		return;
	}
	if (bHolds && Applied > 0.f && Info.Knockback.Size2D() > 50.0)
	{
		// A good blow opens its arms.
		if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
		{
			Spawner->ReportHold(0.f);
		}
		Stagger(0.45f);
		return;
	}
	const double Force = Info.Knockback.Size2D();
	const bool bPushed = Force > 50.0;
	// A captain takes one heavy hit after the other, or it would never get to strike.
	const bool bElite = Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight;
	const bool bHeavy = (Info.bCritical || Applied >= Row.MaxHealth * 0.2f) && (!bElite || Clock >= NextStaggerTime);
	// A charge under way only stops for a heavy hit.
	if (State == ERPGEnemyState::Attack && !bHeavy)
	{
		return;
	}

	if (bPushed)
	{
		const float Weight = FMath::Max(0.6f, Row.Scale * Row.Scale);
		FVector Push = FVector(Info.Knockback.X, Info.Knockback.Y, 0.0) / Weight;
		Push = Push.GetClampedToMaxSize(RPGEnemyTuning::MaxKnockback);
		// A little lift turns a strong shove into a tumble.
		Push.Z = Force >= RPGEnemyTuning::LiftKnockback ? FMath::Max(Info.Knockback.Z, 170.0) / Weight : 0.0;
		LaunchCharacter(Push, true, true);
	}

	// Ticking damage must not lock an enemy in place, and light hits do not stop a blow that is already coming.
	const bool bLight = State != ERPGEnemyState::Windup && Clock >= NextStaggerTime && (bPushed || Applied >= Row.MaxHealth * 0.08f);
	const bool bStagger = bHeavy || bLight;
	if (bStagger)
	{
		Stagger(bHeavy ? 0.45f : 0.25f);
	}
}

void ARPGEnemyCharacter::Kneel(float Seconds)
{
	if (!IsEnemyAlive() || IsBoss() || IsRooted() || IsFlock() || !GetTitle().IsEmpty())
	{
		return;
	}
	Stagger(Seconds);
	// The legs disappear in the ground, which is what kneeling looks like from above.
	const float HalfHeight = GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
	Visual->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -HalfHeight * 1.5f), FRotator(-16.f, 0.f, 0.f));
	bKneels = true;
}

void ARPGEnemyCharacter::Stagger(float Duration)
{
	if (bKneels && StaggerDuration - StateTime > Duration)
	{
		return;
	}
	StaggerDuration = Duration;
	NextStaggerTime = Clock + Duration + 0.8f;
	NextAttackTime = FMath::Max(NextAttackTime, Clock + Duration + 0.2f);
	Visual->PlayAction(TEXT("Hit"), Duration);
	SetState(ERPGEnemyState::Staggered);
}

void ARPGEnemyCharacter::HandleDeath(const FRPGDamageInfo& Info)
{
	if (bDeathHandled)
	{
		return;
	}
	bDeathHandled = true;

	FRPGEnemyKilledEvent Event;
	Event.EnemyId = Row.Id;
	Event.LootTableId = Row.LootTableId;
	Event.Location = GetGroundLocation();
	Event.XP = Row.XP;
	Event.bBoss = IsBoss();
	Event.KillingBlow = Info;
	Event.Enemy = this;
	// The gore needs a place and a direction even when the hit had none, such as burning.
	if (Event.KillingBlow.HitLocation.IsNearlyZero())
	{
		Event.KillingBlow.HitLocation = GetActorLocation();
	}
	if (Event.KillingBlow.Knockback.IsNearlyZero())
	{
		const AActor* Killer = Info.Instigator.Get();
		const FVector Away = Killer ? (GetActorLocation() - Killer->GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
		Event.KillingBlow.Knockback = (Away.IsNearlyZero() ? -GetActorForwardVector() : Away) * 300.0;
	}

	const bool bHeld = bHolds;
	SetState(ERPGEnemyState::Dead);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	SetActorEnableCollision(false);
	if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
	{
		Spawner->UnregisterEnemy(this);
	}

	// Without collision or movement the corpse is thrown by TickCorpse.
	const float Weight = FMath::Max(0.6f, Row.Scale);
	CorpseVelocity = (Event.KillingBlow.Knockback * 1.3).GetClampedToMaxSize2D(1500.0) / Weight;
	CorpseVelocity.Z = FMath::FRandRange(320.f, 480.f) / Weight;
	bCorpseMoving = !IsRooted() && !IsFlock();
	if (URPGEnemySpawnSubsystem* Spawner = GetSpawner(); Spawner && bHeld)
	{
		Spawner->ReportHold(0.f);
	}

	Visual->PlayAction(TEXT("Death"), GetDeathSeconds());
	SetLifeSpan(RPGEnemyTuning::CorpseSeconds);
	if (IsFlock())
	{
		BurstFlock();
	}
	OnKilled();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.Broadcast(Event);
	}
}

void ARPGEnemyCharacter::TickCorpse(float DeltaSeconds)
{
	if (IsFlock())
	{
		// The gore hides whoever it tears apart, but dead birds are seen to drop.
		SetActorHiddenInGame(false);
	}
	if (!bCorpseMoving)
	{
		return;
	}

	CorpseVelocity.Z -= RPGEnemyTuning::CorpseGravity * DeltaSeconds;
	const FVector Flat(CorpseVelocity.X, CorpseVelocity.Y, 0.0);
	if (!Flat.IsNearlyZero() && !HasClearPath(Flat.GetSafeNormal(), static_cast<float>(Flat.Size()) * DeltaSeconds + 5.f))
	{
		CorpseVelocity.X *= -0.25;
		CorpseVelocity.Y *= -0.25;
	}

	FVector Location = GetActorLocation() + CorpseVelocity * DeltaSeconds;
	const double RestHeight = Home.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	if (Location.Z <= RestHeight && CorpseVelocity.Z < 0.0)
	{
		Location.Z = RestHeight;
		// One or two bounces, then it lies still.
		if (CorpseVelocity.Z < -260.0)
		{
			CorpseVelocity = FVector(CorpseVelocity.X * 0.5, CorpseVelocity.Y * 0.5, CorpseVelocity.Z * -0.35);
		}
		else
		{
			bCorpseMoving = false;
		}
	}
	SetActorLocation(Location);
}
