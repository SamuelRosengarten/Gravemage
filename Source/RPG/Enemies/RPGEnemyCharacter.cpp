#include "Enemies/RPGEnemyCharacter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyAttackTable.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGBladeTrailComponent.h"
#include "FX/RPGFXBlow.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

/** How much posture there is to wear down, see GetPostureOf in RPGSpellCombat.cpp for what blows take. */
namespace RPGEnemyPosture
{
	constexpr float PerScale = 60.f;
	constexpr float Least = 35.f;
	constexpr float Most = 90.f;
	constexpr float Elite = 150.f;
	constexpr float Titled = 190.f;
	constexpr float Boss = 340.f;
	/** A boss learns: each time it takes so much more to break it. */
	constexpr float BossLearns = 1.3f;
	/** Seconds from almost broken to whole, after the pause. */
	constexpr float Recovery = 6.f;
	constexpr float BossRecovery = 14.f;
	constexpr float KneelSeconds = 2.f;
	/** What is left of them after the blow that executes. They get up at once. */
	constexpr float AfterExecution = 0.5f;

	constexpr float ExecutionScale = 2.5f;
	/** Those with a name already take more while they are dazed. */
	constexpr float TitledExecutionScale = 1.8f;
	/** Who has less than this share of life left after it dies of it. */
	constexpr float Kills = 0.35f;
	constexpr float KillsElite = 0.2f;
}

namespace RPGEnemyTuning
{
	constexpr float BaseHalfHeight = 55.f;
	constexpr float BaseRadius = 34.f;
	/** Of a clip: where the weapon is highest. A held blow waits there. */
	constexpr float RaisedShare = 0.42f;
	/** So slow that it stands still. */
	constexpr float FrozenSeconds = 40.f;
	/** The weapon takes this long to fall, or this share of a short wind-up. */
	constexpr float FallSeconds = 0.22f;
	constexpr float FallShare = 0.4f;
	/** So long before the blow the weapon lights up, and from then on nobody aims any more. */
	constexpr float GlintBefore = 0.34f;
	constexpr float CalloutBefore = 0.1f;
	constexpr float AimTurn = 620.f;
	/** A lane longer than this runs through the ground, which cracks along it while the weapon is raised. */
	constexpr float LongLane = 480.f;
	constexpr float CrackInterval = 0.05f;
	/** Of a weapon in the hand of someone of ordinary size, in cm. */
	constexpr float WeaponLength = 92.f;

	/** What the player has to do for so long until somebody answers, and how fast, compared to a walk. */
	constexpr float CircleAfter = 1.3f;
	constexpr float RetreatAfter = 0.7f;
	constexpr float MovesShare = 0.45f;
	/** A way around it counts as behind from here on: the cosine of 115 degrees. */
	constexpr double BehindDot = -0.42;
	constexpr float AnswerPause = 1.2f;
	constexpr float HeavyHarm = 1.5f;

	/** Where those wait who have no turn: gap to the player. */
	constexpr float WaitNear = 190.f;
	constexpr float WaitFar = 380.f;
	constexpr float HurryLeast = 0.1f;
	constexpr float HurryMost = 0.5f;

	constexpr float HopHeight = 170.f;
	/** A shield that stands open: how hard it is pushed back. */
	constexpr float GuardSparks = 9.f;

	/** In a camp: whoever notices no further than this lies among the dead. Mourners notice nothing at all. */
	constexpr float LiesBelow = 330.f;
	constexpr float LiesUntil = 430.f;
	constexpr float RiseSeconds = 0.75f;
	constexpr float UsualNotice = 850.f;
	constexpr float ForcedPatience = 3.f;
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
	/** Arms that hold: how long they stay shut, when they bite meanwhile, and how the harm is divided. */
	constexpr float HoldSeconds = 0.95f;
	constexpr float HoldBite = 0.6f;
	constexpr float GrabShare = 0.4f;
	/** A rope: how fast it hauls compared to a walk, and how the harm is divided. */
	constexpr float NoosePull = 0.95f;
	constexpr float NooseShortest = 0.45f;
	constexpr float NooseLongest = 1.5f;
	constexpr float NooseShare = 0.35f;
	constexpr float RopeReturns = 0.4f;
	const FName NooseBone(TEXT("loop1"));
	const FName NooseHand(TEXT("palm_r"));
	constexpr float FlockFall = 0.8f;
	const FLinearColor WarningFlash(1.9f, 0.62f, 0.42f);

	ARPGFXField* GetField(const UObject* WorldContext)
	{
		ARPGFXField* Field = ARPGFXField::Get(WorldContext);
		return Field && Field->HasArt() ? Field : nullptr;
	}

	float GetFallOf(const FRPGEnemyAttackRow& Attack)
	{
		return FMath::Min(FallSeconds, Attack.Windup * FallShare);
	}

	/** In the air the weapon goes on with its clip. */
	float GetBlowAt(const FRPGEnemyAttackRow& Attack)
	{
		return Attack.Windup + Attack.Hold;
	}

	bool NeedsSight(ERPGEnemyStrike Shape)
	{
		return Shape == ERPGEnemyStrike::Shot || Shape == ERPGEnemyStrike::Charge || Shape == ERPGEnemyStrike::Noose || Shape == ERPGEnemyStrike::Leap
			|| Shape == ERPGEnemyStrike::Drop;
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs AttackCommand(TEXT("rpg.Attack"),
		TEXT("rpg.Attack <EnemyId|All> [Name]. Every living enemy of that kind makes this attack next, or all of its attacks one after the other"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (Args.IsEmpty())
			{
				return;
			}
			int32 Forced = 0;
			for (TActorIterator<ARPGEnemyCharacter> It(World); It; ++It)
			{
				if (It->IsEnemyAlive() && (Args[0] == TEXT("All") || It->GetRow().Id == FName(*Args[0])) && It->ForceAct(Args.Num() > 1 ? FName(*Args[1]) : FName()))
				{
					++Forced;
				}
			}
			UE_LOG(LogRPG, Display, TEXT("Attack: %s %s for %d enemies"), *Args[0], Args.Num() > 1 ? *Args[1] : TEXT("everything"), Forced);
		}));
#endif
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
	Health->OnPostureBroken.AddUObject(this, &ARPGEnemyCharacter::HandlePostureBroken);
	const bool bNamed = !GetTitle().IsEmpty();
	Health->InitPosture(GetPostureForRow(), IsBoss() ? RPGEnemyPosture::BossRecovery : RPGEnemyPosture::Recovery);
	Health->ExecutionScale = bNamed ? RPGEnemyPosture::TitledExecutionScale : RPGEnemyPosture::ExecutionScale;
	Health->ExecutionKills = IsBoss() || bNamed ? 0.f : Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight ? RPGEnemyPosture::KillsElite : RPGEnemyPosture::Kills;
	Health->bSurvivesExecution = IsBoss();

	Acts = RPGEnemyAttackTable::Find(Row.Id);
	if (Acts.IsEmpty() && !IsBoss())
	{
		OwnAct = RPGEnemyAttackTable::MakeFromRow(Row);
		Acts.Add(&OwnAct);
	}
	const auto FindShape = [this](ERPGEnemyStrike Shape) -> const FRPGEnemyAttackRow*
	{
		const FRPGEnemyAttackRow* const* Found = Acts.FindByPredicate([Shape](const FRPGEnemyAttackRow* Entry) { return Entry->Shape == Shape; });
		return Found ? *Found : nullptr;
	};
	GuardAct = FindShape(ERPGEnemyStrike::Guard);
	ThreatAct = FindShape(ERPGEnemyStrike::Threat);
	NextThreatTime = FMath::FRandRange(1.5f, 5.f);
	if (GuardAct)
	{
		Health->OnFilterDamage.AddUObject(this, &ARPGEnemyCharacter::FilterGuard);
	}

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
	const float Warning = Act ? RPGEnemyTuning::GetBlowAt(*Act) : Row.AttackWindup;
	return State == ERPGEnemyState::Windup ? FMath::Clamp(StateTime / FMath::Max(0.05f, Warning), 0.f, 1.f) : (State == ERPGEnemyState::Attack ? 1.f : 0.f);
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
	TickPose(DeltaSeconds);

	if (State == ERPGEnemyState::Dead)
	{
		TickCorpse(DeltaSeconds);
		return;
	}
	RPGTerrain::Rescue(*this);

	Target = RPGEnemyCombat::FindTarget(this);
	// Bosses and those with a name came for the player.
	if (IsAwake() && !IsBoss() && GetTitle().IsEmpty())
	{
		RPGEnemyCombat::TurnToServant(*this, IsAttacking(), Servant, Target);
	}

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
		// Nobody begins again over somebody who has just died.
		QuietUntil = Clock + 4.f;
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
	if (Health->IsAboutToBreak() && MayFall())
	{
		FallToKnees();
		return;
	}
	WatchTarget(DeltaSeconds);
	TickFight(DeltaSeconds);
}

void ARPGEnemyCharacter::SetState(ERPGEnemyState NewState)
{
	if (State == ERPGEnemyState::Dead)
	{
		return;
	}

	// Whatever interrupted the previous state, nothing of it may linger.
	EndHop();
	bHolds = false;
	if (NewState != ERPGEnemyState::Windup && NewState != ERPGEnemyState::Attack)
	{
		Act = nullptr;
		PoseGoal = FVector2D::ZeroVector;
	}
	if (bFrozen && (NewState == ERPGEnemyState::Chase || NewState == ERPGEnemyState::Returning))
	{
		Visual->StopAction();
	}
	bFrozen = false;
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
	if (!IsBoss() && !IsRooted() && !IsFlock() && Orders.NoticeRange > 0.f && Orders.NoticeRange < RPGEnemyTuning::LiesBelow && State == ERPGEnemyState::Idle)
	{
		// One of the bodies here is not dead. Nobody stumbles over it.
		bLies = true;
		SetActorRotation(FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f));
		Visual->PlayAction(TEXT("Death"), 0.05f);
		GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	}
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
	if (Clock < QuietUntil && !Target.IsValidTarget())
	{
		return;
	}
	if (Orders.Patrol.Num() > 0)
	{
		// Whoever is on a round comes back to where it left it.
		Home = GetGroundLocation();
	}
	SetState(ERPGEnemyState::Chase);
	NextAttackTime = Clock + FMath::FRandRange(0.2f, 0.7f);
	if (bLies)
	{
		GetUp();
	}
	OnFightStarted();
}

void ARPGEnemyCharacter::GetUp()
{
	bLies = false;
	StirAt = -1.f;
	// From now on it is like all others.
	Orders.NoticeRange = RPGEnemyTuning::UsualNotice;
	Visual->ResetActions();
	Visual->PlayAction(TEXT("Hit"), RPGEnemyTuning::RiseSeconds);
	RecoverDuration = RPGEnemyTuning::RiseSeconds;
	NextAttackTime = Clock + RPGEnemyTuning::RiseSeconds + 0.1f;
	SetState(ERPGEnemyState::Recover);
	if (ARPGFXField* Field = RPGEnemyTuning::GetField(this))
	{
		RPGFX::Debris(*Field, GetGroundLocation(), 9, 520.f, 14.f, ERPGFXRamp::Blood);
		RPGFX::Smoke(*Field, GetGroundLocation() + FVector(0.f, 0.f, 20.f), 70.f, 4, ERPGFXRamp::Smoke, 0.55f);
	}
	URPGEventSubsystem::PlayCueAt(this, FName(*(Row.GetVisualId().ToString() + TEXT("Voice"))), GetActorLocation());
	UE_LOG(LogRPG, Log, TEXT("World: a %s gets up from among the dead"), *Row.Id.ToString());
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
	if (bLies && Target.Pawn && GetTargetGap() > RPGEnemyTuning::LiesUntil)
	{
		// It has heard the call, and waits a little longer than the player expects.
		StirAt = StirAt < 0.f ? Clock + FMath::FRandRange(0.6f, 2.f) : StirAt;
		return;
	}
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
	if (bLies)
	{
		if (StirAt >= 0.f && Clock >= StirAt)
		{
			StartFight();
		}
		else if (IsTargetNear(Row.AggroRange))
		{
			StartFight();
			if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
			{
				Spawner->AlertNearby(this, RPGEnemyTuning::PackAlertRadius);
			}
		}
		return;
	}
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
		TickActWindup(DeltaSeconds);
		break;

	case ERPGEnemyState::Attack:
		TickActStrike(DeltaSeconds);
		break;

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

// --- Attacks ---------------------------------------------------------------------------------------------------------

bool FRPGEnemyThreat::Covers(const FVector& Point, float BodyRadius) const
{
	const FVector Away = (Point - From) * FVector(1.0, 1.0, 0.0);
	const double Distance = Away.Size2D();
	switch (Shape)
	{
	case ERPGEnemyStrike::Lane:
	case ERPGEnemyStrike::Noose:
	case ERPGEnemyStrike::Charge:
		return RPGEnemyCombat::DistanceToSegment2D(Point, From, From + Direction * Reach) <= Width + BodyRadius * 0.35f;
	case ERPGEnemyStrike::Leap:
		return Distance <= Width + BodyRadius * 0.35f;
	case ERPGEnemyStrike::Ring:
		return Distance <= Reach + BodyRadius * 0.5f;
	default:
		// Somebody who stands inside of the weapon arm is hit whatever the angle.
		return Distance <= Reach + BodyRadius * 0.5f
			&& (Distance < 1.0 || FVector::DotProduct(Away / Distance, Direction) >= FMath::Cos(FMath::DegreesToRadians(FMath::Min(360.f, Angle) * 0.5f)));
	}
}

bool ARPGEnemyCharacter::TakesTurn() const
{
	return IsAttacking() && (!Act || RPGEnemyAttackTable::IsBlow(*Act) || Act->Shape == ERPGEnemyStrike::Feint);
}

bool ARPGEnemyCharacter::GetThreat(FRPGEnemyThreat& OutThreat) const
{
	if (!Act || !IsAttacking() || Act->Shape == ERPGEnemyStrike::Step || Act->Shape == ERPGEnemyStrike::Call)
	{
		return false;
	}
	const bool bRuns = State == ERPGEnemyState::Attack;
	// Once it has struck, only what runs and leaps is still a danger. Ropes and arms have already caught somebody.
	if (bRuns && Act->Shape != ERPGEnemyStrike::Charge && !bHops)
	{
		return false;
	}
	if (Act->Shape == ERPGEnemyStrike::Shot || Act->Shape == ERPGEnemyStrike::Drop)
	{
		// What flies and falls is seen by itself.
		return false;
	}
	OutThreat.Serial = ActSerial;
	OutThreat.Shape = Act->Shape;
	OutThreat.From = bHops ? HopTo : GetGroundLocation();
	if (!bHops && Act->Shape == ERPGEnemyStrike::Leap)
	{
		// Where it would come down if it left now.
		OutThreat.From += AttackDirection * (GetBodyRadius() + FMath::Min(Act->Reach, GetTargetGap()));
	}
	OutThreat.Direction = AttackDirection;
	// The step that comes with the blow belongs to it.
	OutThreat.Reach = GetBodyRadius() + Act->Reach + (bRuns ? 0.f : Act->Lunge);
	OutThreat.Angle = Act->Angle;
	OutThreat.Width = Act->Shape == ERPGEnemyStrike::Charge ? GetBodyRadius() * 1.1f : Act->Width;
	OutThreat.bHeavy = Act->Harm >= RPGEnemyTuning::HeavyHarm;
	const float InAir = Act->Shape == ERPGEnemyStrike::Leap ? Act->Interval : 0.f;
	OutThreat.Falls = bHops ? FMath::Max(0.f, Act->Interval - StateTime) : bRuns ? 0.f : FMath::Max(0.f, RPGEnemyTuning::GetBlowAt(*Act) - StateTime) + InAir;
	OutThreat.Expected = ActStage == EActStage::Fall || bRuns ? OutThreat.Falls : FMath::Max(0.f, Act->Windup - StateTime) + InAir;
	return true;
}

bool ARPGEnemyCharacter::IsTraced() const
{
	return RPGCombatTrace::IsOn() || ForcedActs.Num() > 0;
}

const FRPGEnemyAttackRow* ARPGEnemyCharacter::FindAct(FName Name) const
{
	const FRPGEnemyAttackRow* const* Found = Acts.FindByPredicate([Name](const FRPGEnemyAttackRow* Entry) { return Entry->Name == Name; });
	return Found ? *Found : nullptr;
}

bool ARPGEnemyCharacter::ForceAct(FName Name)
{
	const int32 Before = ForcedActs.Num();
	for (const FRPGEnemyAttackRow* Entry : Acts)
	{
		const bool bAlone = Entry->Shape != ERPGEnemyStrike::Guard && Entry->Shape != ERPGEnemyStrike::Threat;
		// Of a chain only the first one. The others follow it.
		if (bAlone && (Name.IsNone() ? Entry->Weight > 0.f : Entry->Name == Name))
		{
			ForcedActs.Add(Entry);
		}
	}
	ForcedSince = Clock;
	const bool bAny = ForcedActs.Num() > Before;
	if (bAny && State == ERPGEnemyState::Idle)
	{
		Alert();
	}
	return bAny;
}

void ARPGEnemyCharacter::Hurry()
{
	NextAttackTime = FMath::Min(NextAttackTime, Clock + FMath::FRandRange(RPGEnemyTuning::HurryLeast, RPGEnemyTuning::HurryMost));
}

void ARPGEnemyCharacter::WatchTarget(float DeltaSeconds)
{
	const ACharacter* Player = Cast<ACharacter>(Target.Pawn);
	if (!Player)
	{
		CircleSeconds = RetreatSeconds = 0.f;
		return;
	}
	const FVector Way = GetTargetDirection();
	const double Enough = Player->GetCharacterMovement()->MaxWalkSpeed * RPGEnemyTuning::MovesShare;
	const double Away = FVector::DotProduct(Player->GetVelocity(), Way);
	const double Around = FMath::Abs(FVector::DotProduct(Player->GetVelocity(), FVector(-Way.Y, Way.X, 0.0)));
	CircleSeconds = Around > Enough && Around > Away ? CircleSeconds + DeltaSeconds : FMath::Max(0.f, CircleSeconds - 2.f * DeltaSeconds);
	RetreatSeconds = Away > Enough && Away > Around ? RetreatSeconds + DeltaSeconds : FMath::Max(0.f, RetreatSeconds - 2.f * DeltaSeconds);
}

bool ARPGEnemyCharacter::IsMoment(ERPGEnemyMoment Moment) const
{
	switch (Moment)
	{
	case ERPGEnemyMoment::Drinks:
		if (Target.Pawn)
		{
			for (const UActorComponent* Component : Target.Pawn->GetComponents())
			{
				if (const IRPGFlaskSource* Flask = Cast<IRPGFlaskSource>(Component))
				{
					return Flask->GetFlask(true).Drinking > 0.f || Flask->GetFlask(false).Drinking > 0.f;
				}
			}
		}
		return false;
	case ERPGEnemyMoment::Circles:
		return CircleSeconds >= RPGEnemyTuning::CircleAfter;
	case ERPGEnemyMoment::Retreats:
		return RetreatSeconds >= RPGEnemyTuning::RetreatAfter;
	case ERPGEnemyMoment::Exhausted:
	{
		const URPGStatsComponent* Stats = URPGStatsComponent::Find(Target.Pawn);
		return Stats && Stats->IsExhausted();
	}
	case ERPGEnemyMoment::Behind:
		return FVector::DotProduct(GetActorForwardVector(), GetTargetDirection()) < RPGEnemyTuning::BehindDot;
	default:
		return true;
	}
}

void ARPGEnemyCharacter::ListActs(float Gap, bool bOnlyAnswers, TArray<const FRPGEnemyAttackRow*>& OutActs) const
{
	OutActs.Reset();
	TArray<const FRPGEnemyAttackRow*> Answers;
	const int32 Phase = GetActPhase();
	for (const FRPGEnemyAttackRow* Entry : Acts)
	{
		const bool bAnswer = Entry->When != ERPGEnemyMoment::Any;
		if (Entry->Weight <= 0.f || Entry->Shape == ERPGEnemyStrike::Guard || Entry->Shape == ERPGEnemyStrike::Threat || Gap < Entry->Near || Gap > Entry->Far
			|| Clock < ActReadyAt.FindRef(Entry) || (bOnlyAnswers && !bAnswer) || (Entry->Phases.Num() > 0 && !Entry->Phases.Contains(Phase)))
		{
			continue;
		}
		if (bAnswer && (Clock < NextAnswerTime || !IsMoment(Entry->When)))
		{
			continue;
		}
		if (Entry->Shape == ERPGEnemyStrike::Step && !HasClearPath(GetTargetDirection().RotateAngleAxis(Entry->Spread * PreferredSide, FVector::UpVector), Entry->Reach * 0.8f))
		{
			continue;
		}
		(bAnswer ? Answers : OutActs).Add(Entry);
	}
	if (Answers.Num() > 0)
	{
		OutActs = MoveTemp(Answers);
	}
}

const FRPGEnemyAttackRow* ARPGEnemyCharacter::PickAct(const TArray<const FRPGEnemyAttackRow*>& From)
{
	float Total = 0.f;
	for (const FRPGEnemyAttackRow* Entry : From)
	{
		Total += Entry->Weight;
	}
	float Roll = FMath::FRand() * Total;
	for (const FRPGEnemyAttackRow* Entry : From)
	{
		Roll -= Entry->Weight;
		if (Roll <= 0.f)
		{
			return Entry;
		}
	}
	return From.Num() > 0 ? From.Last() : nullptr;
}

bool ARPGEnemyCharacter::TickForced(float Gap)
{
	if (ForcedActs.IsEmpty())
	{
		return false;
	}
	const FRPGEnemyAttackRow* Next = ForcedActs[0];
	if ((Gap <= Next->Far && Clock >= NextAttackTime) || Clock > ForcedSince + RPGEnemyTuning::ForcedPatience)
	{
		// First begun, then crossed out, so that the last one is still traced.
		BeginAct(*Next);
		ForcedActs.RemoveAt(0);
		ForcedSince = Clock;
		bForcedChain = true;
		return true;
	}
	TurnTowards(GetTargetDirection(), GetWorld()->GetDeltaSeconds());
	if (Gap > Next->Far * 0.8f)
	{
		Steer(GetTargetDirection(), Gap, 1.f);
	}
	return true;
}

bool ARPGEnemyCharacter::TryStartAct(float Gap)
{
	const bool bReady = Clock >= NextAttackTime;
	TArray<const FRPGEnemyAttackRow*> Usable;
	ListActs(Gap, !bReady, Usable);
	const FRPGEnemyAttackRow* Next = PickAct(Usable);
	if (!Next)
	{
		return false;
	}
	if (RPGEnemyTuning::NeedsSight(Next->Shape))
	{
		if (Clock < NextSightTime)
		{
			return false;
		}
		if (!HasLineOfSight())
		{
			NextSightTime = Clock + 0.25f;
			BlockedSightUntil = Clock + 0.6f;
			return false;
		}
	}
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	const bool bTurn = RPGEnemyAttackTable::IsBlow(*Next) || Next->Shape == ERPGEnemyStrike::Feint;
	if (bTurn && Spawner && !Spawner->MayStrike(*this, RPGEnemyAttackTable::IsShot(*Next)))
	{
		return false;
	}
	BeginAct(*Next);
	return true;
}

void ARPGEnemyCharacter::TickChase(float DeltaSeconds)
{
	const float Gap = GetTargetGap();
	if (TickForced(Gap))
	{
		return;
	}
	if (TryStartAct(Gap))
	{
		return;
	}
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	TickPosition(DeltaSeconds, Gap, Clock >= NextAttackTime && (!Spawner || Spawner->MayStrike(*this, Row.Behavior == ERPGEnemyBehavior::Ranged)));
}

void ARPGEnemyCharacter::TickPosition(float DeltaSeconds, float Gap, bool bMayStrike)
{
	const FVector ToTarget = GetTargetDirection();
	TurnTowards(ToTarget, DeltaSeconds);
	if (Clock < ThreatUntil)
	{
		return;
	}

	float Near = 0.f;
	float Far = Row.AttackRange * 0.6f;
	if (Row.Behavior == ERPGEnemyBehavior::Ranged)
	{
		Near = Row.AttackRange * 0.45f;
		Far = Row.AttackRange * 0.85f;
	}
	else if (Row.Behavior == ERPGEnemyBehavior::Charger)
	{
		Near = bMayStrike ? 0.f : Row.AttackRange * 0.5f;
		Far = Row.AttackRange * 0.8f;
	}
	else if (!bMayStrike)
	{
		// Just out of reach, where it still has to be watched.
		Near = RPGEnemyTuning::WaitNear;
		Far = RPGEnemyTuning::WaitFar;
	}
	if (Clock < BlockedSightUntil)
	{
		Near = 0.f;
		Far = 0.f;
	}

	if (!bMayStrike && ThreatAct && Clock >= NextThreatTime && Gap < Far + 120.f)
	{
		NextThreatTime = Clock + FMath::FRandRange(3.5f, 7.5f);
		ThreatUntil = Clock + ThreatAct->Recovery;
		Visual->PlayAction(ThreatAct->Clip, ThreatAct->Recovery);
		URPGEventSubsystem::PlayCueAt(this, FName(*(Row.GetVisualId().ToString() + TEXT("Voice"))), GetActorLocation());
		return;
	}

	if (Gap > Far)
	{
		Steer(Target.Pawn ? GetPathDirection(Target.Pawn->GetActorLocation()) : ToTarget, Gap, 1.f);
		return;
	}
	if (Gap < Near)
	{
		Steer(-ToTarget, 400.f, 0.8f);
		return;
	}
	// Around the player: away from the next of its own, and then into the way out.
	const URPGEnemySpawnSubsystem* Spawner = GetSpawner();
	const float Way = Spawner && Target.Pawn ? Spawner->GetWayAround(*this, *Target.Pawn) : 0.f;
	const bool bRestless = IsFlock() || Row.Behavior == ERPGEnemyBehavior::Charger;
	const FVector Around(-ToTarget.Y, ToTarget.X, 0.0);
	if (Way != 0.f)
	{
		Steer(Around * -Way, 300.f, bRestless ? 1.f : 0.75f);
	}
	else
	{
		Steer(Around * PreferredSide, 300.f, IsFlock() ? 1.f : bRestless ? 0.75f : 0.35f);
	}
}

void ARPGEnemyCharacter::BeginAct(const FRPGEnemyAttackRow& Attack)
{
	using namespace RPGEnemyTuning;

	if (Attack.Shape == ERPGEnemyStrike::Step)
	{
		const FVector Way = GetTargetDirection().RotateAngleAxis(Attack.Spread * PreferredSide, FVector::UpVector);
		SetState(ERPGEnemyState::Attack);
		Act = &Attack;
		++ActSerial;
		BeginCharge(Way, FMath::Max(100.f, Attack.Speed), Attack.Reach, FRPGEnemyAttack());
		// It only wants to be somewhere else.
		bChargeContactUsed = true;
		UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s makes the step %s"), *Row.Id.ToString(), *Attack.Name.ToString());
		return;
	}

	SetState(ERPGEnemyState::Windup);
	Act = &Attack;
	++ActSerial;
	ActStage = EActStage::Raise;
	bGlinted = bCalledOut = bTrailed = false;
	GetCharacterMovement()->StopMovementImmediately();
	AttackDirection = GetTargetDirection();
	if (Attack.When != ERPGEnemyMoment::Any)
	{
		NextAnswerTime = Clock + AnswerPause;
		CircleSeconds = RetreatSeconds = 0.f;
	}
	static const FName Usual(TEXT("Attack"));
	Visual->PlayAction(Visual->HasAction(Attack.Clip) ? Attack.Clip : Usual, (Attack.Windup - GetFallOf(Attack)) / RaisedShare);
	PoseGoal = FVector2D(Attack.Lean, Attack.Twist * PreferredSide);
	if (IsBoss())
	{
		// Nothing on the ground, but the sound listens to it.
		Telegraph->ShowNothing(GetBlowAt(Attack));
	}
	CallOutAct(TEXT("Windup"));
	UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s begins %s, %.2f s and %.2f s held, gap %.0f"), *Row.Id.ToString(), *Attack.Name.ToString(), Attack.Windup, Attack.Hold,
		GetTargetGap());
}

void ARPGEnemyCharacter::CallOutAct(const TCHAR* Moment) const
{
	const FString Look = Row.GetVisualId().ToString();
	const bool bWindup = FCString::Strcmp(Moment, TEXT("Windup")) == 0;
	FName Cue(*(Look + Moment));
	if (IsBoss())
	{
		// The sound hears the quiet warning of a boss by itself.
		return;
	}
	if (Look.Contains(TEXT("Archer")) && Act && RPGEnemyAttackTable::IsShot(*Act))
	{
		// An arrow sounds by itself.
		Cue = bWindup ? FName(TEXT("BowDraw")) : FName();
	}
	else if (Look.Contains(TEXT("Archer")) || Look == TEXT("CursedKnight") || Look == TEXT("OathKnightVeteran"))
	{
		Cue = bWindup ? FName(TEXT("KnightWindup")) : FName(TEXT("KnightSwing"));
	}
	if (!Cue.IsNone())
	{
		URPGEventSubsystem::PlayCueAt(this, Cue, GetActorLocation());
	}
}

void ARPGEnemyCharacter::Glint() const
{
	Visual->Flash(RPGEnemyTuning::WarningFlash, 0.07f);
	ARPGFXField* Field = RPGEnemyTuning::GetField(this);
	if (!Field)
	{
		return;
	}
	const float Size = FMath::Clamp(Row.Scale, 0.6f, 2.4f);
	FVector Hilt = GetActorLocation() + AttackDirection * GetBodyRadius() + FVector(0.f, 0.f, GetHalfHeightFor(Row) * 0.6f);
	FVector Tip = Hilt;
	// Claws and teeth shine where they are.
	Visual->GetWeaponLine(false, RPGEnemyTuning::WeaponLength, Hilt, Tip);
	FRPGFXSprite Light;
	Light.Sheet = ERPGFXSheet::Glow;
	Light.SetRamps(ERPGFXRamp::Bone, ERPGFXRamp::Bone);
	Light.Location = Hilt;
	Light.Travel = Tip - Hilt;
	Light.SetSize(95.f * Size, 30.f * Size);
	Light.Lifetime = 0.2f;
	Light.FadeIn = 0.02f;
	Light.FadeOut = 0.1f;
	Light.Glow = 2.4f;
	Light.Cover = 0.f;
	Light.Pull = 60.f;
	Light.Importance = ERPGFXImportance::Key;
	Field->Spawn(Light);
	RPGFX::Glitter(*Field, Tip, FVector(10.f, 10.f, 10.f) * Size, 2, FRPGFXLook(ERPGElement::Lightning), 0.18f);
}

void ARPGEnemyCharacter::TickActWindup(float DeltaSeconds)
{
	using namespace RPGEnemyTuning;

	if (!Act)
	{
		// Nobody knows what it was about to do.
		SetState(ERPGEnemyState::Chase);
		return;
	}
	const float BlowAt = GetBlowAt(*Act);
	const float Fall = GetFallOf(*Act);
	const float Left = BlowAt - StateTime;
	if (Left > GlintBefore)
	{
		AttackDirection = GetTargetDirection();
	}
	TurnTowards(AttackDirection, DeltaSeconds, AimTurn);

	if (Act->Shape == ERPGEnemyStrike::Lane && Act->Reach > LongLane && Clock >= NextCrack)
	{
		NextCrack = Clock + CrackInterval;
		if (ARPGFXField* Field = GetField(this))
		{
			const float Along = GetBodyRadius() + Act->Reach * FMath::FRand();
			const FVector Across = FVector(-AttackDirection.Y, AttackDirection.X, 0.0) * FMath::FRandRange(-Act->Width, Act->Width);
			RPGFX::Debris(*Field, GetGroundLocation() + AttackDirection * Along + Across, 3, 300.f, 13.f, ERPGFXRamp::Rock);
		}
	}

	static const FName Usual(TEXT("Attack"));
	if (ActStage == EActStage::Raise && Act->Hold > 0.f && StateTime >= Act->Windup - Fall)
	{
		ActStage = EActStage::Hold;
		bFrozen = true;
		Visual->PlayBlow(Act->Clip, Usual, FrozenSeconds, (URPGVisualComponent::BlowFraction - RaisedShare) * FrozenSeconds);
	}
	if (Act->Shape == ERPGEnemyStrike::Feint && Left <= GlintBefore)
	{
		// No light, and that is the difference.
		StrikeAct();
		return;
	}
	if (!bGlinted && Left <= GlintBefore && RPGEnemyAttackTable::IsBlow(*Act))
	{
		bGlinted = true;
		Glint();
	}
	if (!bCalledOut && Left <= CalloutBefore)
	{
		bCalledOut = true;
		CallOutAct(TEXT("Attack"));
	}
	if (ActStage != EActStage::Fall && Left <= Fall)
	{
		ActStage = EActStage::Fall;
		bFrozen = false;
		const float Falls = FMath::Max(0.03f, Left);
		Visual->PlayBlow(Act->Clip, Usual, Falls / (URPGVisualComponent::BlowFraction - RaisedShare), Falls);
		// Into the blow with the whole body
		PoseGoal = FVector2D(-0.6f * Act->Lean, -0.5f * PoseGoal.Y);
		if (Act->Shape == ERPGEnemyStrike::Arc || Act->Shape == ERPGEnemyStrike::Lane || Act->Shape == ERPGEnemyStrike::Ring || Act->Shape == ERPGEnemyStrike::Grab)
		{
			if (GetField(this) && !IsFlock())
			{
				FRPGTrailPlan Plan;
				Plan.Style = RPGFX::MakeHostileStyle(Row.Element);
				Plan.Length = WeaponLength * FMath::Max(0.5f, Row.Scale);
				Plan.Seconds = Falls + 0.12f;
				bTrailed = URPGBladeTrailComponent::FindOrAdd(*this)->Begin(Plan);
			}
		}
	}
	if (ActStage == EActStage::Fall && Act->Lunge > 0.f && GetTargetGap() > 12.f && HasClearPath(AttackDirection, 60.f))
	{
		// Like a charge, or the legs would not be fast enough. SetState gives both back.
		const float Speed = Act->Lunge / Fall;
		GetCharacterMovement()->MaxWalkSpeed = Speed;
		GetCharacterMovement()->MaxAcceleration = 20000.f;
		GetCharacterMovement()->Velocity = AttackDirection * Speed;
		AddMovementInput(AttackDirection, 1.f);
	}
	if (Left <= 0.f)
	{
		StrikeAct();
	}
}

void ARPGEnemyCharacter::TraceStrike(const FRPGEnemyAttackRow& Attack, bool bInside, float Applied) const
{
	UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s strikes with %s for %.0f and %s, %.0f applied"), *Row.Id.ToString(), *Attack.Name.ToString(), Row.Damage * Attack.Harm,
		!bInside ? TEXT("misses") : Applied > 0.f ? TEXT("hits") : TEXT("is dodged or blocked"), Applied);
}

float ARPGEnemyCharacter::StrikeTarget(const FRPGEnemyAttackRow& Attack, float HarmShare, float Push)
{
	FRPGEnemyAttack Blow = MakeActAttack(Attack, HarmShare);
	Blow.Knockback = Push;
	return RPGEnemyCombat::HitTarget(Target, Blow, Attack.Shape == ERPGEnemyStrike::Ring || Attack.Shape == ERPGEnemyStrike::Leap ? GetTargetDirection() : AttackDirection);
}

void ARPGEnemyCharacter::StrikeOthers(const FRPGEnemyAttackRow& Attack, const FRPGEnemyThreat& Area)
{
	for (const FRPGEnemyTarget& Other : RPGEnemyCombat::FindOthers(this, Target.Pawn))
	{
		const FVector There = Other.Pawn->GetActorLocation();
		if (Area.Covers(There, RPGEnemyCombat::GetRadius(Other.Pawn)))
		{
			RPGEnemyCombat::HitTarget(Other, MakeActAttack(Attack, 1.f), There - GetActorLocation());
		}
	}
}

void ARPGEnemyCharacter::ShowStrike(const FRPGEnemyAttackRow& Attack) const
{
	ARPGFXField* Field = RPGEnemyTuning::GetField(this);
	if (!Field)
	{
		return;
	}
	const FVector Ground = GetGroundLocation();
	const float Reach = GetBodyRadius() + Attack.Reach;
	const bool bLarge = Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight;
	switch (Attack.Shape)
	{
	case ERPGEnemyStrike::Ring:
		if (bLarge)
		{
			RPGFX::Slam(*Field, Ground, Reach * 0.85f, Row.Element);
		}
		else
		{
			RPGFX::Shockwave(*Field, Ground, Reach, FRPGFXLook(Row.Element), 0.3f);
			RPGFX::Debris(*Field, Ground, 7, 650.f, 13.f, ERPGFXRamp::Blood);
		}
		break;
	case ERPGEnemyStrike::Leap:
		RPGFX::Slam(*Field, Ground, FMath::Max(90.f, Attack.Width), Row.Element);
		break;
	case ERPGEnemyStrike::Lane:
		if (Attack.Reach > RPGEnemyTuning::LongLane)
		{
			// Further than any arm: it runs through the ground.
			const int32 Places = FMath::Max(2, FMath::RoundToInt32(Attack.Reach / 150.f));
			for (int32 Index = 0; Index < Places; ++Index)
			{
				RPGFX::Eruption(*Field, Ground + AttackDirection * (GetBodyRadius() + Attack.Reach * (Index + 0.5f) / Places), Attack.Width, Row.Element, 0.35f);
			}
			Field->Shake(0.35f);
			break;
		}
		if (Attack.Clip == FName(TEXT("Cast")) && !IsBoss())
		{
			// A river out of its mouth
			const FVector Mouth = Ground + AttackDirection * (GetBodyRadius() + 10.f) + FVector(0.f, 0.f, GetCapsuleComponent()->GetScaledCapsuleHalfHeight() * 1.5f);
			RPGFX::Sparks(*Field, Mouth, (AttackDirection + FVector(0.f, 0.f, 0.12f)).GetSafeNormal(), 11.f, 26, 1000.f, FRPGFXLook(ERPGElement::Physical));
			for (int32 Index = 1; Index <= 4; ++Index)
			{
				const FVector Spot = Ground + AttackDirection * (GetBodyRadius() + Attack.Reach * Index / 4.3f);
				RPGFX::Smoke(*Field, Spot + FVector(0.f, 0.f, 28.f), Attack.Width, 3, ERPGFXRamp::Blood, 0.8f);
				RPGFX::Debris(*Field, Spot, 5, 420.f, 13.f, ERPGFXRamp::Blood);
			}
			break;
		}
		RPGFX::Cut(*Field, Ground, Ground + AttackDirection * (GetBodyRadius() + Attack.Reach * 0.6f), FMath::Max(60.f, Attack.Reach * 0.45f), Row.Element, bTrailed);
		if (Attack.Harm >= RPGEnemyTuning::HeavyHarm)
		{
			// Something that heavy leaves a mark at its end.
			RPGFX::Debris(*Field, Ground + AttackDirection * (GetBodyRadius() + Attack.Reach * 0.8f), 9, 820.f, 16.f, ERPGFXRamp::Rock);
			Field->Shake(0.3f);
		}
		break;
	default:
		RPGFX::Cut(*Field, Ground, Ground + AttackDirection * (GetBodyRadius() + Attack.Reach * 0.5f), Attack.Reach * 0.5f + 20.f, Row.Element, bTrailed);
		break;
	}
}

void ARPGEnemyCharacter::StrikeAct()
{
	const FRPGEnemyAttackRow& Attack = *Act;
	switch (Attack.Shape)
	{
	case ERPGEnemyStrike::Arc:
	case ERPGEnemyStrike::Lane:
	case ERPGEnemyStrike::Ring:
	case ERPGEnemyStrike::Grab:
	{
		if (Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight)
		{
			// Captains and everyone larger
			RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), GetBodyRadius() + Attack.Reach, Row.Element, IsBoss() ? 4.f : 2.f,
				Attack.Shape == ERPGEnemyStrike::Ring ? FVector::ZeroVector : AttackDirection, Attack.Shape == ERPGEnemyStrike::Ring ? 360.f : 120.f);
		}
		ShowStrike(Attack);
		FRPGEnemyThreat Blow;
		Blow.Shape = Attack.Shape;
		Blow.From = GetGroundLocation();
		Blow.Direction = AttackDirection;
		Blow.Reach = GetBodyRadius() + Attack.Reach;
		Blow.Angle = Attack.Angle;
		Blow.Width = Attack.Width;
		const bool bInside = Target.IsValidTarget() && Blow.Covers(Target.Pawn->GetActorLocation(), RPGEnemyCombat::GetRadius(Target.Pawn));
		URPGEnemySpawnSubsystem* Spawner = GetSpawner();
		const bool bGrab = bInside && Attack.Shape == ERPGEnemyStrike::Grab && !IsOnServant() && Spawner && Spawner->CanTakeHold();
		const float Applied = bInside ? StrikeTarget(Attack, Attack.Shape == ERPGEnemyStrike::Grab ? RPGEnemyTuning::GrabShare : 1.f, bGrab ? 0.f : Attack.Push) : 0.f;
		TraceStrike(Attack, bInside, Applied);
		if (Attack.Shape != ERPGEnemyStrike::Grab)
		{
			StrikeOthers(Attack, Blow);
		}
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
		EndAct();
		break;
	}
	case ERPGEnemyStrike::Charge:
	{
		const FRPGEnemyAttack Blow = MakeActAttack(Attack, 1.f);
		SetState(ERPGEnemyState::Attack);
		BeginCharge(AttackDirection, FMath::Max(300.f, Attack.Speed), Attack.Reach, Blow);
		if (ARPGFXField* Field = RPGEnemyTuning::GetField(this); Field && !IsFlock())
		{
			Field->Attach(GetRootComponent(), ERPGFXBody::Rush, FRPGFXLook(Row.Element), GetBodyRadius() * 1.7f);
		}
		break;
	}
	case ERPGEnemyStrike::Leap:
		SetState(ERPGEnemyState::Attack);
		BeginHop();
		break;
	case ERPGEnemyStrike::Noose:
		ExecuteNoose();
		break;
	case ERPGEnemyStrike::Shot:
		ShootAct();
		EndAct();
		break;
	case ERPGEnemyStrike::Drop:
		SetState(ERPGEnemyState::Attack);
		DropsLeft = FMath::Max(1, Attack.Count);
		NextDropTime = 0.f;
		TraceStrike(Attack, false, 0.f);
		break;
	case ERPGEnemyStrike::Call:
		if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
		{
			Spawner->Rally(*this, Attack.Reach);
		}
		if (ARPGFXField* Field = RPGEnemyTuning::GetField(this))
		{
			RPGFX::Shockwave(*Field, GetGroundLocation(), 260.f, FRPGFXLook(Row.Element), 0.45f);
		}
		UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s calls the others with %s"), *Row.Id.ToString(), *Attack.Name.ToString());
		EndAct();
		break;
	case ERPGEnemyStrike::Feint:
		UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s only meant to frighten with %s"), *Row.Id.ToString(), *Attack.Name.ToString());
		Visual->StopAction();
		EndAct();
		break;
	default:
		EndAct();
		break;
	}
}

void ARPGEnemyCharacter::EndAct()
{
	if (!Act)
	{
		OnActOver(0.5f);
		return;
	}
	const FRPGEnemyAttackRow& Done = *Act;
	ActReadyAt.Add(&Done, Clock + Done.Cooldown);
	// A chain goes on whether it hit or not, but nobody beats the air where the player was long ago.
	const bool bFollows = !Done.Follow.IsNone() && Target.IsValidTarget() && (bForcedChain || FMath::FRand() <= Done.FollowChance);
	const FRPGEnemyAttackRow* Next = bFollows ? FindAct(Done.Follow) : nullptr;
	const bool bFits = Next && GetTargetGap() <= Next->Far + 140.f && (Next->Phases.IsEmpty() || Next->Phases.Contains(GetActPhase()));
	if (Next && (bFits || bForcedChain))
	{
		BeginAct(*Next);
		return;
	}
	bForcedChain = false;
	// A test script does not want to wait.
	OnActOver(ForcedActs.Num() > 0 ? FMath::Min(0.35f, Done.Recovery) : Done.Recovery);
	if (!RPGEnemyAttackTable::IsBlow(Done))
	{
		// That was no attack, so it does not have to wait for the next one.
		NextAttackTime = Clock + Done.Recovery + 0.15f;
	}
}

void ARPGEnemyCharacter::TickActStrike(float DeltaSeconds)
{
	if (bHolds)
	{
		TickHold();
		return;
	}
	if (bRoped)
	{
		TickNoose();
		return;
	}
	if (bHops)
	{
		TickHop();
		return;
	}
	if (!Act)
	{
		OnActOver(0.5f);
		return;
	}
	if (Act->Shape == ERPGEnemyStrike::Drop)
	{
		TickDrop();
		return;
	}
	const EChargeResult Result = TickCharge(DeltaSeconds);
	if (Result == EChargeResult::Running)
	{
		return;
	}
	const bool bStep = Act->Shape == ERPGEnemyStrike::Step;
	if (!bStep)
	{
		TraceStrike(*Act, bChargeContactUsed, 0.f);
	}
	if (Result == EChargeResult::HitWall && !bStep && !IsFlock())
	{
		// Baiting a charge into a rock is rewarded.
		Visual->HitFlash(1.f);
		NextAttackTime = Clock + Row.AttackInterval;
		Stagger(IsBoss() ? 1.6f : 1.1f);
		return;
	}
	// Birds do not run into walls. They turn.
	EndAct();
}

void ARPGEnemyCharacter::TickHold()
{
	const bool bClose = Target.IsValidTarget() && GetTargetGap() < 190.f;
	const bool bCaught = bClose && RPGEnemyCombat::HoldBack(Target, 0.f);
	if (!bCaught || StateTime >= RPGEnemyTuning::HoldSeconds || !Act)
	{
		UE_CLOG(IsTraced() && !bCaught, LogRPG, Display, TEXT("Combat: the player tears free of %s"), *Row.Id.ToString());
		LetGo();
		bHolds = false;
		EndAct();
		return;
	}
	if (!bHoldBitten && StateTime >= RPGEnemyTuning::HoldBite)
	{
		bHoldBitten = true;
		const float Applied = StrikeTarget(*Act, 1.f - RPGEnemyTuning::GrabShare, 0.f);
		UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s bites, %.0f applied"), *Row.Id.ToString(), Applied);
	}
}

void ARPGEnemyCharacter::LetGo()
{
	if (URPGEnemySpawnSubsystem* Spawner = GetSpawner())
	{
		// The others may move again at once.
		Spawner->ReportHold(0.f);
	}
}

void ARPGEnemyCharacter::ShootAct()
{
	const FRPGEnemyAttack Shot = MakeActAttack(*Act, 1.f);
	const FVector Muzzle = GetGroundLocation() + AttackDirection * GetBodyRadius() + FVector(0.f, 0.f, RPGEnemyTuning::ProjectileHeight);
	const int32 Count = FMath::Max(1, Act->Count);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Angle = Count > 1 ? Act->Spread * (static_cast<float>(Index) / (Count - 1) - 0.5f) : 0.f;
		ARPGEnemyProjectile::Fire(GetWorld(), Shot, Muzzle, AttackDirection.RotateAngleAxis(Angle, FVector::UpVector), FMath::Max(200.f, Act->Speed), Act->Width,
			FMath::Max(900.f, Act->Reach * 1.3f));
	}
	UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s shoots with %s, %d shots for %.0f"), *Row.Id.ToString(), *Act->Name.ToString(), Count, Shot.Damage);
}

void ARPGEnemyCharacter::TickDrop()
{
	if (StateTime < NextDropTime)
	{
		return;
	}
	if (DropsLeft <= 0 || !Target.Pawn)
	{
		EndAct();
		return;
	}
	// The first one is aimed, the others fall where the player would like to go.
	FVector Place = Target.Pawn->GetActorLocation();
	Place.Z = RPGTerrain::GetZ(this, FVector2D(Place), Home.Z);
	if (DropsLeft < Act->Count)
	{
		Place += FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(Act->Width * 1.3f, Act->Width * 2.6f);
	}
	ARPGEnemyHazard::SpawnCircle(GetWorld(), ERPGEnemyHazardStyle::Falling, MakeActAttack(*Act, 1.f), Place, Act->Width, FMath::Max(0.6f, Act->Delay));
	--DropsLeft;
	NextDropTime = StateTime + Act->Interval;
}

// --- Leaps -----------------------------------------------------------------------------------------------------------

void ARPGEnemyCharacter::BeginHop()
{
	HopFrom = GetGroundLocation();
	const float Most = GetBodyRadius() + Act->Reach;
	// Onto the player, but not into them.
	float Length = FMath::Min(Most, GetTargetGap() + GetBodyRadius());
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	while (Length > 20.f && (!HasClearPath(AttackDirection, Length) || (Events && !Events->HasFloor(HopFrom + AttackDirection * Length))))
	{
		Length *= 0.75f;
	}
	HopTo = HopFrom + AttackDirection * FMath::Max(0.f, Length);
	bHops = true;
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
}

void ARPGEnemyCharacter::TickHop()
{
	const float Alpha = FMath::Clamp(StateTime / FMath::Max(0.1f, Act ? Act->Interval : 0.4f), 0.f, 1.f);
	FVector Location = FMath::Lerp(HopFrom, HopTo, Alpha);
	Location.Z = RPGTerrain::GetZ(this, FVector2D(Location), Home.Z) + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f * RPGEnemyTuning::HopHeight * FMath::Max(0.7f, Row.Scale) * Alpha * (1.f - Alpha);
	SetActorLocation(Location);
	if (Alpha < 1.f)
	{
		return;
	}
	EndHop();
	if (!Act)
	{
		OnActOver(0.5f);
		return;
	}
	ShowStrike(*Act);
	RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), Act->Width + 30.f, Row.Element, IsBoss() ? 5.f : 1.6f);
	FRPGEnemyThreat Landing;
	Landing.Shape = ERPGEnemyStrike::Leap;
	Landing.From = GetGroundLocation();
	Landing.Width = FMath::Max(Act->Width, GetBodyRadius());
	const bool bInside = Target.IsValidTarget() && Landing.Covers(Target.Pawn->GetActorLocation(), RPGEnemyCombat::GetRadius(Target.Pawn));
	const float Applied = bInside ? StrikeTarget(*Act, 1.f, Act->Push) : 0.f;
	TraceStrike(*Act, bInside, Applied);
	StrikeOthers(*Act, Landing);
	EndAct();
}

void ARPGEnemyCharacter::EndHop()
{
	if (!bHops)
	{
		return;
	}
	bHops = false;
	FVector Location = GetActorLocation();
	Location.Z = RPGTerrain::GetZ(this, FVector2D(Location), Home.Z) + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f;
	SetActorLocation(Location);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

// --- Body ------------------------------------------------------------------------------------------------------------

void ARPGEnemyCharacter::TickPose(float DeltaSeconds)
{
	if (bKneels || State == ERPGEnemyState::Dead)
	{
		// Kneeling and dying have poses of their own.
		Pose = FVector2D::ZeroVector;
		return;
	}
	if (Pose.IsNearlyZero(0.05) && PoseGoal.IsNearlyZero())
	{
		return;
	}
	// Slowly up, and down with the weapon.
	const float Speed = ActStage == EActStage::Fall && State == ERPGEnemyState::Windup ? 16.f : 6.f;
	Pose = FMath::Vector2DInterpTo(Pose, PoseGoal, DeltaSeconds, Speed);
	if (PoseGoal.IsNearlyZero() && Pose.IsNearlyZero(0.1))
	{
		Pose = FVector2D::ZeroVector;
	}
	Visual->SetRelativeRotation(FRotator(Pose.X, Pose.Y, 0.0));
}

// --- Shield ----------------------------------------------------------------------------------------------------------

bool ARPGEnemyCharacter::IsGuardedAgainst(const FRPGDamageInfo& Info) const
{
	if (!GuardAct || State != ERPGEnemyState::Chase || Health->IsAboutToBreak() || Info.SourceTeam != ERPGTeam::Player || Info.Posture <= 0.f)
	{
		return false;
	}
	const AActor* Attacker = Info.Instigator.Get();
	const FVector From = Attacker ? Attacker->GetActorLocation() : Info.HitLocation;
	const FVector Way = (From - GetActorLocation()).GetSafeNormal2D();
	return FVector::DotProduct(Way, GetActorForwardVector()) >= FMath::Cos(FMath::DegreesToRadians(GuardAct->Angle * 0.5f));
}

void ARPGEnemyCharacter::FilterGuard(const FRPGDamageInfo& Info, float& Amount)
{
	bBlocked = IsGuardedAgainst(Info);
	if (!bBlocked)
	{
		return;
	}
	// Never nothing, or its posture would not hear of it.
	Amount *= FMath::Max(0.02f, GuardAct->Harm);
	URPGEventSubsystem::PlayCueAt(this, TEXT("ArmorHit"), GetActorLocation());
	if (ARPGFXField* Field = RPGEnemyTuning::GetField(this))
	{
		const FVector Front = GetActorLocation() + GetActorForwardVector() * (GetBodyRadius() + 12.f);
		RPGFX::Sparks(*Field, Front, GetActorForwardVector(), 60.f, FMath::RoundToInt32(RPGEnemyTuning::GuardSparks), 780.f, FRPGFXLook(ERPGElement::Lightning));
	}
	UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s takes it on the shield, %.0f%% of its posture left"), *Row.Id.ToString(), 100.f * Health->GetPostureShare());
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

void ARPGEnemyCharacter::ExecuteNoose()
{
	namespace Tuning = RPGEnemyTuning;

	const FRPGEnemyAttackRow& Attack = *Act;
	const FVector Start = GetGroundLocation() + AttackDirection * GetBodyRadius();
	const FVector End = Start + AttackDirection * Attack.Reach;
	RopeEnd = End + FVector(0.f, 0.f, 12.f);
	RopeUntil = Clock + Tuning::RopeReturns;
	RPGEnemyCombat::ShowBone(Visual, Tuning::NooseBone, false);

	const bool bInLane = Target.IsValidTarget() && HasLineOfSight()
		&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Start, End) <= Attack.Width + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f;
	float Applied = 0.f;
	if (bInLane)
	{
		URPGEnemySpawnSubsystem* Spawner = GetSpawner();
		const bool bCatch = Spawner && !IsOnServant() && Spawner->CanTakeHold();
		Applied = StrikeTarget(Attack, Tuning::NooseShare, bCatch ? 0.f : 260.f);
		if (bCatch && Applied > 0.f && Target.IsValidTarget())
		{
			TraceStrike(Attack, true, Applied);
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
	TraceStrike(Attack, bInLane, Applied);
	EndAct();
}

void ARPGEnemyCharacter::TickNoose()
{
	namespace Tuning = RPGEnemyTuning;

	const FVector Towards = -GetTargetDirection();
	const bool bArrived = GetTargetGap() < 25.f;
	if (!Target.IsValidTarget() || !RPGEnemyCombat::DragTarget(Target, Towards, bArrived ? 0.f : Tuning::NoosePull))
	{
		// The rope goes slack all at once, and he was leaning into it.
		Stagger(0.9f);
		return;
	}
	TurnTowards(-Towards, GetWorld()->GetDeltaSeconds(), 360.f);
	if (StateTime < HaulSeconds)
	{
		return;
	}
	// Whoever got stuck behind something on the way is not strangled.
	if (Act && GetTargetGap() < 120.f)
	{
		const float Applied = StrikeTarget(*Act, 1.f - Tuning::NooseShare, 420.f);
		UE_CLOG(IsTraced(), LogRPG, Display, TEXT("Combat: %s pulls the noose tight, %.0f applied"), *Row.Id.ToString(), Applied);
	}
	EndAct();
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
	NextAttackTime = Clock + (ForcedActs.Num() > 0 ? RecoverSeconds : Row.AttackInterval * FMath::FRandRange(0.85f, 1.2f));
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
	ChargeTouched.Reset();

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

	for (const FRPGEnemyTarget& Other : RPGEnemyCombat::FindOthers(this, Target.Pawn))
	{
		const FVector There = Other.Pawn->GetActorLocation();
		const float Reach = GetBodyRadius() + RPGEnemyCombat::GetRadius(Other.Pawn) * 0.7f;
		if (!ChargeTouched.Contains(Other.Pawn) && RPGEnemyCombat::DistanceToSegment2D(There, Start, Start + AttackDirection * Step) <= Reach)
		{
			ChargeTouched.Add(Other.Pawn);
			RPGEnemyCombat::HitTarget(Other, ChargeAttack, AttackDirection + (There - Start).GetSafeNormal2D());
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
	const FVector Location = GetActorLocation();
	return FVector(Location.X, Location.Y, RPGTerrain::GetZ(this, FVector2D(Location), Home.Z));
}

bool ARPGEnemyCharacter::HasClearPath(const FVector& Direction, float Distance) const
{
	const float Radius = GetBodyRadius() * 0.85f;
	const FVector Start = GetGroundLocation() + FVector(0.f, 0.f, Radius + 12.f);
	FHitResult Hit;
	return !RPGEnemyCombat::SweepObstacles(this, Start, RPGTerrain::Follow(this, Start, Start + Direction * Distance), Radius, Hit);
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
	return !RPGEnemyCombat::SweepObstacles(this, GetGroundLocation() + Lift, FVector(TargetLocation.X, TargetLocation.Y, RPGTerrain::GetZ(this, FVector2D(TargetLocation), Home.Z)) + Lift, 14.f, Hit);
}

void ARPGEnemyCharacter::TurnTowards(const FVector& Direction, float DeltaSeconds, float DegreesPerSecond)
{
	// Nobody follows with their eyes whoever stepped out of sight.
	static const FName Unseen(TEXT("Unseen"));
	if (Direction.IsNearlyZero() || (Target.Pawn && Target.Pawn->ActorHasTag(Unseen)))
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
	// Whoever has a name hits harder on the shield as well.
	Result.Posture = GetTitle().IsEmpty() ? 0.f : 10.f * DamageScale;
	Result.Color = Row.Color;
	Result.Source = const_cast<ARPGEnemyCharacter*>(this);
	return Result;
}

FRPGEnemyAttack ARPGEnemyCharacter::MakeActAttack(const FRPGEnemyAttackRow& Attack, float HarmShare) const
{
	FRPGEnemyAttack Result = MakeAttack(*Attack.Name.ToString(), Attack.Harm * HarmShare, Attack.Push);
	Result.Posture = Attack.Posture * HarmShare;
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
	if (Info.bExecution)
	{
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s is executed for %.0f and lives, %.0f health left"), *Row.Id.ToString(), Applied, Health->GetHealth());
		StaggerDuration = FMath::Min(StaggerDuration, StateTime + RPGEnemyPosture::AfterExecution);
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
	if (bBlocked)
	{
		// The shield took it. Only its posture feels that.
		bBlocked = false;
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

float ARPGEnemyCharacter::GetPostureForRow() const
{
	using namespace RPGEnemyPosture;

	if (IsRooted() || IsFlock())
	{
		return 0.f;
	}
	if (Row.Posture > 0.f)
	{
		return Row.Posture;
	}
	return IsBoss() ? Boss : !GetTitle().IsEmpty() ? Titled : Row.Scale * Row.Scale >= RPGEnemyTuning::EliteWeight ? Elite : FMath::Clamp(PerScale * Row.Scale, Least, Most);
}

bool ARPGEnemyCharacter::MayFall() const
{
	return (!IsBoss() && GetTitle().IsEmpty()) || State == ERPGEnemyState::Chase || State == ERPGEnemyState::Recover;
}

void ARPGEnemyCharacter::HandlePostureBroken()
{
	// Otherwise Tick waits for the moment.
	if (IsEnemyAlive() && MayFall())
	{
		FallToKnees();
	}
}

void ARPGEnemyCharacter::FallToKnees()
{
	if (IsBoss())
	{
		Health->InitPosture(Health->GetMaxPosture() * RPGEnemyPosture::BossLearns, RPGEnemyPosture::BossRecovery);
	}
	Health->Break(RPGEnemyPosture::KneelSeconds);
	if (IsBoss() || !GetTitle().IsEmpty())
	{
		GetCharacterMovement()->StopMovementImmediately();
		Stagger(RPGEnemyPosture::KneelSeconds);
	}
	else
	{
		Kneel(RPGEnemyPosture::KneelSeconds);
	}
	Visual->Flash(RPGEnemyTuning::WarningFlash, 0.2f);
	URPGEventSubsystem::PlayCueAt(this, TEXT("ArmorHit"), GetActorLocation());
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s is broken and kneels for %.1f s, %.0f health left"), *Row.Id.ToString(), RPGEnemyPosture::KneelSeconds,
		Health->GetHealth());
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
	UE_CLOG(IsTraced() && State == ERPGEnemyState::Windup && Act, LogRPG, Display, TEXT("Combat: the blow of %s is broken off"), *Row.Id.ToString());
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
	ForcedActs.Reset();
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
	const double RestHeight = RPGTerrain::GetZ(this, FVector2D(Location), Home.Z) + GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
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
