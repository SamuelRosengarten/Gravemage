#include "Enemies/RPGHuntsman.h"

#include "Components/SceneComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

namespace RPGHuntTuning
{
	constexpr int32 PackSize = 3;
	constexpr float FirstTraps = 1.2f;
	constexpr float TrapsEvery = 9.f;
	constexpr float TrapsWindup = 0.9f;
	constexpr int32 TrapsAtOnce = 3;
	constexpr int32 MostTraps = 6;
	constexpr double TrapSpacing = 170.0;
	constexpr double TrapFromPlayer = 165.0;

	constexpr float FlySeconds = 0.5f;
	constexpr float FlyHeight = 190.f;
	/** After it has landed, before it bites. */
	constexpr float ArmSeconds = 0.35f;
	constexpr double TrapReach = 46.0;
	constexpr float HoldSeconds = 1.05f;
	constexpr float TrapDamage = 0.7f;
	constexpr float TrapLives = 26.f;

	constexpr float RideWindup = 1.15f;
	constexpr float RideEvery = 4.2f;
	constexpr float RideNearest = 170.f;
	constexpr float RideFarthest = 900.f;
	constexpr float RideShortest = 260.f;
	constexpr float RideLongest = 1050.f;
	/** He rides on past the player. */
	constexpr float RideBeyond = 330.f;
	constexpr float RideSpeed = 1180.f;
	constexpr float WallDaze = 1.1f;

	constexpr float SweepRange = 120.f;
	constexpr float SweepRadius = 235.f;
	constexpr float SweepWindup = 0.95f;

	constexpr float FirstHorn = 6.f;
	constexpr float HornEvery = 10.f;
	constexpr float HornWindup = 1.1f;
	constexpr float PounceEvery = 0.5f;
	constexpr float RecallBelow = 0.5f;

	constexpr float CaughtSeconds = 4.5f;
	constexpr float CaughtShare = 0.04f;
	constexpr float TearShare = 0.08f;
	constexpr float TornDaze = 2.6f;

	constexpr double HerdRadius = 330.0;
	constexpr float HerdSpread = 58.f;
	/** They do not come closer to the player than this on their way. */
	constexpr float HerdClearance = 150.f;
	constexpr float PounceWindup = 0.7f;
	constexpr float PounceSpeed = 1150.f;
	constexpr float PounceLength = 780.f;
	constexpr float PounceShortest = 160.f;
	constexpr float PounceDamage = 1.f;
	constexpr float MournSeconds = 3.2f;

	const FName HoundId(TEXT("HuntHound"));
	const FName HandBone(TEXT("palm_l"));

	ARPGFXField* GetField(const UObject* WorldContext)
	{
		ARPGFXField* Field = ARPGFXField::Get(WorldContext);
		return Field && Field->HasArt() ? Field : nullptr;
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs LureCommand(TEXT("rpg.BehindTrap"), TEXT("Moves the player to the other side of a trap, as seen by the Huntsman"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const FRPGEnemyTarget Player = RPGEnemyCombat::FindTarget(World);
			const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World);
			for (TActorIterator<ARPGHuntsman> Hunter(World); Hunter && Player.Pawn; ++Hunter)
			{
				for (TActorIterator<ARPGJawTrap> Trap(World); Trap; ++Trap)
				{
					const FVector Way = (Trap->GetActorLocation() - Hunter->GetActorLocation()).GetSafeNormal2D();
					const FVector Point = Trap->GetActorLocation() + Way * 170.0;
					FHitResult Hit;
					const FVector Lift(0.f, 0.f, 60.f);
					const FVector From(Hunter->GetActorLocation().X, Hunter->GetActorLocation().Y, Point.Z);
					if (Trap->IsOpen() && (!Events || Events->HasFloor(Point)) && !RPGEnemyCombat::SweepObstacles(World, From + Lift, Point + Lift, 40.f, Hit))
					{
						Player.Pawn->SetActorLocation(RPGTerrain::Stand(*Player.Pawn, FVector2D(Point)), false, nullptr, ETeleportType::TeleportPhysics);
						UE_LOG(LogRPG, Display, TEXT("Trap: the player stands behind one"));
						return;
					}
				}
			}
			UE_LOG(LogRPG, Display, TEXT("Trap: there is none to stand behind"));
		}));
#endif
}

// --- A trap ----------------------------------------------------------------------------------------------------------

ARPGJawTrap::ARPGJawTrap()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Body = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
}

ARPGJawTrap* ARPGJawTrap::Throw(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& From, const FVector& Ground)
{
	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGJawTrap* Trap = World->SpawnActor<ARPGJawTrap>(ARPGJawTrap::StaticClass(), From, FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f), Parameters);
	if (Trap)
	{
		Trap->Attack = InAttack;
		Trap->Hand = From;
		Trap->Place = Ground;
		Trap->Body->InitVisual(TEXT("JawTrap"), 18.f, FLinearColor(0.35f, 0.14f, 0.06f));
		RPGEnemyCombat::MarkHostile(Trap->Body);
	}
	return Trap;
}

void ARPGJawTrap::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LetGo();
	DropMark();
	Super::EndPlay(EndPlayReason);
}

void ARPGJawTrap::DropMark()
{
	if (ARPGFXField* Field = RPGHuntTuning::GetField(this))
	{
		Field->Release(Mark, 0.15f);
	}
}

void ARPGJawTrap::Rust(float Seconds)
{
	if (GoneAt < 0.f || Age + Seconds < GoneAt)
	{
		GoneAt = Age + Seconds;
	}
}

void ARPGJawTrap::Snap()
{
	if (Step == EStep::Shut)
	{
		return;
	}
	Step = EStep::Shut;
	DropMark();
	Body->PlayAction(TEXT("Death"), 0.6f);
	URPGEventSubsystem::PlayCue(this, TEXT("TrapSnaps"));
	if (ARPGFXField* Field = RPGHuntTuning::GetField(this))
	{
		const FVector Teeth = Place + FVector(0.f, 0.f, 35.f);
		RPGFX::Debris(*Field, Teeth, 12, 700.f, 13.f, ERPGFXRamp::Blood);
		RPGFX::Sparks(*Field, Teeth, FVector::UpVector, 75.f, 9, 620.f, FRPGFXLook(ERPGElement::Physical));
		Field->Shake(0.4f);
	}
	Rust(5.f);
}

void ARPGJawTrap::LetGo()
{
	if (HoldsUntil >= 0.f)
	{
		HoldsUntil = -1.f;
		const UWorld* World = GetWorld();
		if (URPGEnemySpawnSubsystem* Spawner = World ? World->GetSubsystem<URPGEnemySpawnSubsystem>() : nullptr)
		{
			Spawner->ReportHold(0.f);
		}
	}
}

void ARPGJawTrap::TickPlayer()
{
	using namespace RPGHuntTuning;

	const FRPGEnemyTarget Player = RPGEnemyCombat::FindTarget(this);
	if (HoldsUntil >= 0.f)
	{
		// A dash tears the leg out of it.
		if (Age >= HoldsUntil || !Player.IsValidTarget() || !RPGEnemyCombat::HoldBack(Player, 0.f))
		{
			LetGo();
		}
		return;
	}
	if (!IsOpen() || !Player.IsValidTarget() || RPGEnemyCombat::IsDashing(Player) || FVector::Dist2D(Player.Pawn->GetActorLocation(), Place) > TrapReach)
	{
		return;
	}
	Snap();
	const float Applied = RPGEnemyCombat::HitTarget(Player, Attack, FVector::ZeroVector);
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the player steps into a trap"));
	if (Applied > 0.f && Spawner && Spawner->CanTakeHold())
	{
		HoldsUntil = Age + HoldSeconds;
		Spawner->ReportHold(HoldSeconds);
	}
}

void ARPGJawTrap::Tick(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (GoneAt >= 0.f && Age >= GoneAt)
	{
		if (ARPGFXField* Field = GetField(this))
		{
			RPGFX::Smoke(*Field, GetActorLocation() + FVector(0.f, 0.f, 12.f), 45.f, 3, ERPGFXRamp::Smoke, 0.5f);
		}
		Destroy();
		return;
	}
	if (Step != EStep::Flies)
	{
		TickPlayer();
		return;
	}

	const float Alpha = FMath::Min(1.f, Age / FlySeconds);
	const FVector Point = FMath::Lerp(Hand, Place, Alpha) + FVector(0.f, 0.f, FlyHeight * 4.f * Alpha * (1.f - Alpha));
	SetActorLocation(Point);
	Body->SetRelativeRotation(FRotator(360.f * Alpha, 0.f, 0.f));
	if (Alpha < 1.f)
	{
		return;
	}
	Step = EStep::Open;
	OpenSince = Age + ArmSeconds;
	Rust(TrapLives);
	URPGEventSubsystem::PlayCue(this, TEXT("TrapLands"));
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Debris(*Field, Place, 5, 360.f, 11.f, ERPGFXRamp::Rock);
		// A thin red line for as long as it is open.
		FRPGFXSprite Ring;
		Ring.Sheet = ERPGFXSheet::Telegraph;
		Ring.SetFrames(static_cast<int32>(ERPGFXMark::Circle), 1);
		Ring.SetRamps(ERPGFXRamp::Danger, ERPGFXRamp::Danger);
		Ring.Location = Place + FVector(0.f, 0.f, 3.f);
		Ring.SetSize(116.f);
		Ring.ProgressStart = Ring.ProgressEnd = 0.02f;
		Ring.bFlat = true;
		Ring.Lifetime = 0.f;
		Ring.FadeIn = 0.2f;
		Ring.Opacity = 0.8f;
		Ring.Cover = 0.2f;
		Ring.Importance = ERPGFXImportance::Key;
		Mark = Field->Spawn(Ring);
	}
}

// --- The hounds ------------------------------------------------------------------------------------------------------

void ARPGHuntHound::Join(ARPGHuntsman& InMaster, int32 InPlace)
{
	Master = &InMaster;
	PlaceInPack = InPlace;
}

void ARPGHuntHound::Rouse()
{
	if (IsEnemyAlive() && !IsAwake())
	{
		ForcedAggroUntil = Clock + 6.f;
		StartFight();
	}
}

void ARPGHuntHound::Pounce(float Delay)
{
	PounceAt = Clock + Delay;
}

void ARPGHuntHound::Mourn(const FVector& InGrave)
{
	if (!IsEnemyAlive() || bMourns)
	{
		return;
	}
	bMourns = true;
	Grave = InGrave;
	MournsSince = Clock;
	PounceAt = -1.f;
	SetState(ERPGEnemyState::Chase);
}

void ARPGHuntHound::OnFightStarted()
{
	Super::OnFightStarted();
	PounceAt = -1.f;
	// Whatever wakes one of them wakes him.
	if (Master.IsValid() && Master->IsEnemyAlive() && !Master->IsAwake())
	{
		Master->Alert();
	}
}

bool ARPGHuntHound::ShouldKeepFighting() const
{
	return bMourns || (Target.IsValidTarget() && Master.IsValid() && Master->IsEnemyAlive() && (Master->IsAwake() || Clock < ForcedAggroUntil));
}

bool ARPGHuntHound::TickRest(float DeltaSeconds)
{
	if (!Master.IsValid())
	{
		return false;
	}
	// At heel, each in a place of its own.
	const FVector Side = FRotator(0.0, Master->GetActorRotation().Yaw + 180.0 + 55.0 * (PlaceInPack - 1), 0.0).Vector();
	const FVector Goal = Master->GetActorLocation() + Side * 190.0;
	const FVector Way = (Goal - GetActorLocation()) * FVector(1.0, 1.0, 0.0);
	if (Way.Size2D() > 70.0)
	{
		Steer(GetPathDirection(Goal), static_cast<float>(Way.Size2D()), 0.4f);
		TurnTowards(Way.GetSafeNormal2D(), DeltaSeconds, 240.f);
	}
	return true;
}

void ARPGHuntHound::TickFight(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	if (bMourns)
	{
		TickMourning(DeltaSeconds);
		return;
	}
	switch (State)
	{
	case ERPGEnemyState::Chase:
		TickHerd(DeltaSeconds);
		break;

	case ERPGEnemyState::Windup:
		TurnTowards(AttackDirection, DeltaSeconds, 720.f);
		BlinkTelegraph(StateTime / PounceWindup);
		if (StateTime >= PounceWindup)
		{
			SetState(ERPGEnemyState::Attack);
			LastGround = GetGroundLocation();
			BeginCharge(AttackDirection, PounceSpeed, LaneLength, MakeAttack(TEXT("Pounce"), PounceDamage, 380.f));
		}
		break;

	case ERPGEnemyState::Attack:
		TickPounce(DeltaSeconds);
		break;

	case ERPGEnemyState::Recover:
		if (StateTime >= 0.5f)
		{
			SetState(ERPGEnemyState::Chase);
		}
		break;

	default:
		break;
	}
}

void ARPGHuntHound::TickHerd(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	if (!Master.IsValid())
	{
		return;
	}
	if (PounceAt >= 0.f && Clock >= PounceAt)
	{
		PounceAt = -1.f;
		// No further than the ground goes.
		const float Reach = FMath::Min(PounceLength, GetTargetGap() + 420.f);
		LaneLength = ARPGWandererCharacter::MeasureGround(this, GetGroundLocation(), GetTargetDirection(), Reach, GetBodyRadius());
		if (LaneLength < PounceShortest)
		{
			return;
		}
		SetState(ERPGEnemyState::Windup);
		GetCharacterMovement()->StopMovementImmediately();
		AttackDirection = GetTargetDirection();
		Visual->PlayAction(TEXT("Attack"), PounceWindup / URPGVisualComponent::BlowFraction);
		Telegraph->ShowLane(GetGroundLocation(), AttackDirection, LaneLength, GetBodyRadius() + 14.f, PounceWindup, Row.Color);
		return;
	}
	FVector Goal = Master->GetHerdPlace(PlaceInPack);
	if (Target.Pawn && RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), GetActorLocation(), Goal) < HerdClearance)
	{
		// The place is on the other side of the player: around, by the shorter way.
		const FVector Player = Target.Pawn->GetActorLocation();
		const FVector Out = (GetActorLocation() - Player).GetSafeNormal2D();
		const float Side = FVector::CrossProduct(Out, Goal - Player).Z >= 0.0 ? 1.f : -1.f;
		Goal = Player + Out.RotateAngleAxis(50.f * Side, FVector::UpVector) * HerdRadius;
	}
	const float Distance = static_cast<float>(FVector::Dist2D(Goal, GetActorLocation()));
	if (Distance > 60.f)
	{
		Steer(GetPathDirection(Goal), Distance, Distance > 220.f ? 1.f : 0.6f);
	}
	TurnTowards(Distance > 220.f ? GetVelocity().GetSafeNormal2D() : GetTargetDirection(), DeltaSeconds, 480.f);
}

void ARPGHuntHound::TickPounce(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	const EChargeResult Result = TickCharge(DeltaSeconds);
	ARPGJawTrap* Trap = Master.IsValid() ? Master->FindTrapOn(LastGround, GetGroundLocation(), 40.f) : nullptr;
	LastGround = GetGroundLocation();
	if (Trap)
	{
		// Nobody has ever taught it what they are for.
		UE_LOG(LogRPG, Log, TEXT("Wanderer: a hound runs into a trap"));
		Trap->Snap();
		FRPGDamageInfo Info;
		Info.Amount = Row.MaxHealth * 10.f;
		Info.SourceTeam = ERPGTeam::Player;
		Info.SourceId = TEXT("Huntsman_Trap");
		Info.HitLocation = Trap->GetActorLocation();
		Info.Knockback = AttackDirection * 300.f;
		Info.Instigator = Target.Pawn;
		Health->ApplyDamage(Info);
		return;
	}
	if (Result == EChargeResult::HitWall)
	{
		Stagger(0.9f);
	}
	else if (Result == EChargeResult::Finished)
	{
		SetState(ERPGEnemyState::Recover);
	}
}

void ARPGHuntHound::TickMourning(float DeltaSeconds)
{
	const FVector Way = (Grave - GetActorLocation()) * FVector(1.0, 1.0, 0.0);
	if (Way.Size2D() > 110.0)
	{
		Steer(GetPathDirection(Grave), static_cast<float>(Way.Size2D()), 0.7f);
	}
	TurnTowards(Way.GetSafeNormal2D(), DeltaSeconds, 360.f);
	if (Clock - MournsSince < RPGHuntTuning::MournSeconds + 0.35f * PlaceInPack)
	{
		return;
	}
	if (ARPGFXField* Field = RPGHuntTuning::GetField(this))
	{
		RPGFX::Smoke(*Field, GetActorLocation(), 70.f, 7, ERPGFXRamp::Smoke, 0.85f);
	}
	Destroy();
}

// --- He and his pack -------------------------------------------------------------------------------------------------

ERPGWandererSign ARPGHuntsman::GetSign() const
{
	return bCaught && !bTears && State == ERPGEnemyState::Staggered ? ERPGWandererSign::Strike : ERPGWandererSign::None;
}

void ARPGHuntsman::BeginPlay()
{
	Super::BeginPlay();
	CallPack();
}

void ARPGHuntsman::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		DropTraps(0.f);
		const TArray<TWeakObjectPtr<ARPGHuntHound>> Left = MoveTemp(Pack);
		Pack.Reset();
		for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Left)
		{
			// Those who mourn go by themselves, and the dead lie where they fell.
			if (Hound.IsValid() && Hound->IsEnemyAlive() && IsEnemyAlive())
			{
				Hound->Destroy();
			}
		}
	}
	Super::EndPlay(EndPlayReason);
}

void ARPGHuntsman::CallPack()
{
	using namespace RPGHuntTuning;

	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	Pack.SetNum(PackSize);
	for (int32 Index = 0; Spawner && Index < PackSize; ++Index)
	{
		if (Pack[Index].IsValid() && Pack[Index]->IsEnemyAlive())
		{
			continue;
		}
		FVector Place;
		if (!FindRoom(static_cast<float>(GetActorRotation().Yaw) + 180.f + HerdSpread * (Index - 1), 190.f, Place))
		{
			Place = GetGroundLocation();
		}
		ARPGHuntHound* Hound = Cast<ARPGHuntHound>(Spawner->SpawnEnemy(HoundId, FTransform(GetActorRotation(), Place)));
		if (!Hound)
		{
			continue;
		}
		Hound->Join(*this, Index);
		if (bPackOrders)
		{
			Hound->SetCampOrders(PackOrders);
		}
		if (PackHealth != 1.f || PackDamage != 1.f)
		{
			Hound->Strengthen(PackHealth, PackDamage, 1.f);
		}
		if (IsAwake())
		{
			if (ARPGFXField* Field = GetField(this))
			{
				RPGFX::Smoke(*Field, Place + FVector(0.f, 0.f, 40.f), 70.f, 6, ERPGFXRamp::Smoke, 0.8f);
			}
			Hound->Rouse();
		}
		Pack[Index] = Hound;
	}
}

int32 ARPGHuntsman::CountPack() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		Count += Hound.IsValid() && Hound->IsEnemyAlive() ? 1 : 0;
	}
	return Count;
}

void ARPGHuntsman::SetCampOrders(const FRPGCampOrders& InOrders)
{
	Super::SetCampOrders(InOrders);
	PackOrders = InOrders;
	// They follow him, not his round.
	PackOrders.Patrol.Reset();
	bPackOrders = true;
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		if (Hound.IsValid())
		{
			Hound->SetCampOrders(PackOrders);
		}
	}
}

void ARPGHuntsman::Alert()
{
	Super::Alert();
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		if (IsAwake() && Hound.IsValid())
		{
			Hound->Rouse();
		}
	}
}

void ARPGHuntsman::Strengthen(float HealthScale, float DamageScale, float XPScale)
{
	Super::Strengthen(HealthScale, DamageScale, XPScale);
	PackHealth *= HealthScale;
	PackDamage *= DamageScale;
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		if (Hound.IsValid())
		{
			Hound->Strengthen(HealthScale, DamageScale, 1.f);
		}
	}
}

FVector ARPGHuntsman::GetHerdPlace(int32 Place) const
{
	using namespace RPGHuntTuning;

	if (!Target.Pawn)
	{
		return GetGroundLocation();
	}
	const FVector Player(Target.Pawn->GetActorLocation().X, Target.Pawn->GetActorLocation().Y, RPGTerrain::GetZ(this, FVector2D(Target.Pawn->GetActorLocation()), Home.Z));
	// Away from the closest trap. Without one, behind the back of whoever looks at him.
	FVector Away = GetTargetDirection();
	double Closest = TNumericLimits<double>::Max();
	for (const TWeakObjectPtr<ARPGJawTrap>& Trap : Thrown)
	{
		const double Distance = Trap.IsValid() && Trap->IsOpen() ? FVector::Dist2D(Trap->GetActorLocation(), Player) : Closest;
		if (Distance < Closest && Distance > 1.0)
		{
			Closest = Distance;
			Away = (Player - Trap->GetActorLocation()).GetSafeNormal2D();
		}
	}
	const FVector Direction = Away.RotateAngleAxis(HerdSpread * (Place - 1), FVector::UpVector);
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	for (const double Distance : { HerdRadius, HerdRadius * 0.6 })
	{
		const FVector Point = Player + Direction * Distance;
		if (!Events || Events->HasFloor(Point))
		{
			return Point;
		}
	}
	return Player - Direction * HerdRadius;
}

// --- Course ----------------------------------------------------------------------------------------------------------

void ARPGHuntsman::OnFightStarted()
{
	using namespace RPGHuntTuning;

	Super::OnFightStarted();
	URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_Huntsman"));
	NextTraps = Clock + FirstTraps;
	NextHorn = Clock + FirstHorn;
	NextRide = Clock + 2.5f;
	bCaught = bTears = bRecalled = false;
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		if (Hound.IsValid())
		{
			Hound->Rouse();
		}
	}
}

void ARPGHuntsman::OnFightEnded()
{
	Super::OnFightEnded();
	bCaught = bTears = false;
	DropTraps(0.3f);
}

void ARPGHuntsman::OnKilled()
{
	Super::OnKilled();
	bCaught = bTears = false;
	DropTraps(1.f);
	for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
	{
		if (Hound.IsValid())
		{
			Hound->Mourn(GetGroundLocation());
		}
	}
}

void ARPGHuntsman::TickStalk(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	const float Gap = GetTargetGap();
	if (Clock >= NextAttackTime)
	{
		if (Clock >= NextTraps && Gap < RideFarthest && HasLineOfSight())
		{
			BeginMove(Traps, TEXT("Heft"), TrapsWindup);
			return;
		}
		const bool bRecall = !bRecalled && CountPack() < PackSize && Health->GetHealthFraction() < RecallBelow;
		if (Clock >= NextHorn && (bRecall || CountPack() > 0))
		{
			BeginMove(Horn, TEXT("Cast"), HornWindup);
			return;
		}
		if (Gap < SweepRange)
		{
			BeginMove(Sweep, TEXT("Sleep"), SweepWindup);
			TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Sweep"), 1.f, 560.f), GetGroundLocation(), GetGroundLocation(),
				SweepRadius, SweepWindup, MakeShared<bool>(false)));
			return;
		}
		if (Clock >= NextRide && Gap > RideNearest && Gap < RideFarthest && HasLineOfSight())
		{
			const FVector Direction = GetTargetDirection();
			RideLength = GetGroundAhead(Direction, FMath::Min(RideLongest, Gap + GetBodyRadius() + RideBeyond));
			if (RideLength >= RideShortest)
			{
				BeginMove(Ride, TEXT("Attack"), RideWindup);
				AimShare = 0.f;
				AttackDirection = Direction;
				// The lane only warns, the spear hurts.
				TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Cleave, MakeAttack(TEXT("Ride"), 0.f, 0.f), GetGroundLocation(),
					Direction, RideLength + GetBodyRadius(), GetBodyRadius() + 22.f, RideWindup, MakeShared<bool>(false)));
				return;
			}
			NextRide = Clock + 1.f;
		}
	}
	TurnTowards(GetTargetDirection(), DeltaSeconds, 360.f);
	if (!Target.Pawn)
	{
		return;
	}
	// A rider wants room in front of him.
	const bool bWantsRoom = Clock + 1.5f >= NextRide && Gap < 330.f;
	if (bWantsRoom && Gap > SweepRange * 0.8f && GetGroundAhead(-GetTargetDirection(), 120.f) >= 120.f && HasClearPath(-GetTargetDirection(), 120.f))
	{
		Steer(-GetTargetDirection(), 200.f, 0.75f);
	}
	else if (Gap > (bWantsRoom ? 420.f : SweepRange * 0.7f))
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

void ARPGHuntsman::PerformMove()
{
	using namespace RPGHuntTuning;

	switch (Move)
	{
	case Ride:
		// From here on in TickMove.
		LastGround = GetGroundLocation();
		BeginCharge(AttackDirection, RideSpeed, RideLength, MakeAttack(TEXT("Charge"), 1.35f, 720.f));
		break;

	case Horn:
	{
		URPGEventSubsystem::PlayCue(this, TEXT("HuntsmanHorn"));
		NextHorn = Clock + HornEvery;
		if (!bRecalled && CountPack() < PackSize && Health->GetHealthFraction() < RecallBelow)
		{
			bRecalled = true;
			CallPack();
			UE_LOG(LogRPG, Log, TEXT("Wanderer: the horn brings back the hounds"));
		}
		if (ARPGFXField* Field = GetField(this))
		{
			RPGFX::Shockwave(*Field, GetGroundLocation(), 380.f, FRPGFXLook(ERPGElement::Nature), 0.5f);
		}
		int32 Turn = 0;
		for (const TWeakObjectPtr<ARPGHuntHound>& Hound : Pack)
		{
			if (Hound.IsValid() && Hound->IsEnemyAlive())
			{
				Hound->Pounce(0.15f + PounceEvery * Turn++);
			}
		}
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the Huntsman blows his horn, %d hounds run"), Turn);
		EndMove(0.6f, PounceEvery * Turn + 0.3f);
		break;
	}

	case Traps:
		ThrowTraps();
		EndMove(0.4f, 0.5f);
		break;

	default:
		if (ARPGFXField* Field = GetField(this))
		{
			RPGFX::Cut(*Field, GetGroundLocation(), GetGroundLocation() + AttackDirection * (SweepRadius * 0.5f), SweepRadius, Row.Element);
		}
		EndMove(0.7f, FMath::FRandRange(0.5f, 1.f));
		break;
	}
}

void ARPGHuntsman::TickMove(float DeltaSeconds)
{
	using namespace RPGHuntTuning;

	if (Move != Ride)
	{
		Super::TickMove(DeltaSeconds);
		return;
	}
	const EChargeResult Result = TickCharge(DeltaSeconds);
	ARPGJawTrap* Trap = FindTrapOn(LastGround, GetGroundLocation(), GetBodyRadius() * 0.8f);
	LastGround = GetGroundLocation();
	if (Trap)
	{
		StepIntoTrap(*Trap);
	}
	else if (Result == EChargeResult::HitWall)
	{
		NextRide = Clock + RideEvery;
		if (ARPGFXField* Field = GetField(this))
		{
			RPGFX::Debris(*Field, GetActorLocation() + AttackDirection * GetBodyRadius(), 9, 620.f, 15.f, ERPGFXRamp::Rock);
			Field->Shake(0.7f);
		}
		Move = NoMove;
		Stagger(WallDaze);
	}
	else if (Result == EChargeResult::Finished)
	{
		NextRide = Clock + RideEvery;
		EndMove(0.9f, FMath::FRandRange(0.4f, 0.9f));
	}
}

void ARPGHuntsman::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bCaught)
	{
		return;
	}
	if (State != ERPGEnemyState::Staggered)
	{
		// He has got the leg out, and the trap is done for.
		bCaught = bTears = false;
		if (Holder.IsValid())
		{
			Holder->Rust(0.3f);
		}
		return;
	}
	if (bTears)
	{
		TearLoose();
		return;
	}
	Shine(GetActorLocation() - FVector(0.f, 0.f, 35.f), 1.f);
}

// --- Traps -----------------------------------------------------------------------------------------------------------

int32 ARPGHuntsman::CountTraps() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ARPGJawTrap>& Trap : Thrown)
	{
		Count += Trap.IsValid() && !Trap->IsUsed() ? 1 : 0;
	}
	return Count;
}

ARPGJawTrap* ARPGHuntsman::FindTrapOn(const FVector& From, const FVector& To, float Reach) const
{
	for (const TWeakObjectPtr<ARPGJawTrap>& Trap : Thrown)
	{
		if (Trap.IsValid() && Trap->IsOpen() && RPGEnemyCombat::DistanceToSegment2D(Trap->GetActorLocation(), From, To) <= Reach)
		{
			return Trap.Get();
		}
	}
	return nullptr;
}

void ARPGHuntsman::ThrowTraps()
{
	using namespace RPGHuntTuning;

	NextTraps = Clock + TrapsEvery;
	Thrown.RemoveAll([](const TWeakObjectPtr<ARPGJawTrap>& Trap) { return !Trap.IsValid() || Trap->IsUsed(); });
	if (!Target.Pawn)
	{
		return;
	}
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const FVector Player(Target.Pawn->GetActorLocation().X, Target.Pawn->GetActorLocation().Y, RPGTerrain::GetZ(this, FVector2D(Target.Pawn->GetActorLocation()), Home.Z));
	const FVector Hand = RPGEnemyCombat::GetBonePlace(Visual, HandBone, GetActorLocation() + FVector(0.f, 0.f, 40.f));
	const FVector Lift(0.f, 0.f, 45.f);
	// One between the two of them, and the others where the player would like to go.
	const float Facing = static_cast<float>((-GetTargetDirection()).Rotation().Yaw);
	const float Side = FMath::RandBool() ? 1.f : -1.f;
	int32 Count = 0;
	for (const float Angle : { 0.f, 115.f, -115.f, 180.f, 65.f, -65.f })
	{
		for (const float Distance : { 250.f, 185.f })
		{
			const FVector Place = Player + FRotator(0.f, Facing + Angle * Side + FMath::FRandRange(-14.f, 14.f), 0.f).Vector() * Distance;
			FHitResult Hit;
			const bool bTaken = Thrown.ContainsByPredicate([&Place](const TWeakObjectPtr<ARPGJawTrap>& Trap)
			{
				return Trap.IsValid() && FVector::Dist2D(Trap->GetLandingPlace(), Place) < TrapSpacing;
			});
			if (Count >= TrapsAtOnce || bTaken || FVector::Dist2D(Place, Player) < TrapFromPlayer || FVector::Dist2D(Place, GetActorLocation()) < GetBodyRadius() + 50.0
				|| (Events && !Events->HasFloor(Place)) || RPGEnemyCombat::SweepObstacles(this, Player + Lift, Place + Lift, 34.f, Hit))
			{
				continue;
			}
			if (ARPGJawTrap* Trap = ARPGJawTrap::Throw(GetWorld(), MakeAttack(TEXT("Trap"), TrapDamage, 0.f), Hand, Place))
			{
				Thrown.Add(Trap);
				++Count;
			}
			break;
		}
	}
	// The oldest ones are forgotten.
	for (int32 Index = 0; Index < Thrown.Num() - MostTraps; ++Index)
	{
		if (Thrown[Index].IsValid())
		{
			Thrown[Index]->Rust(0.2f);
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Huntsman throws %d traps, %d lie there"), Count, CountTraps());
}

void ARPGHuntsman::DropTraps(float Seconds)
{
	for (const TWeakObjectPtr<ARPGJawTrap>& Trap : Thrown)
	{
		if (Trap.IsValid())
		{
			Trap->Rust(Seconds);
		}
	}
	Thrown.Reset();
}

void ARPGHuntsman::StepIntoTrap(ARPGJawTrap& Trap)
{
	using namespace RPGHuntTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Huntsman rides into his own trap"));
	Trap.Snap();
	Holder = &Trap;
	bCaught = true;
	bTears = false;
	NextRide = Clock + CaughtSeconds + RideEvery * 0.5f;
	NextTraps = FMath::Max(NextTraps, Clock + CaughtSeconds + 1.f);
	URPGEventSubsystem::PlayCue(this, TEXT("HuntsmanCaught"));
	const FVector Place = Trap.GetActorLocation();
	SetActorLocation(RPGTerrain::Stand(*this, FVector2D(Place)), true);
	Celebrate(Place + FVector(0.f, 0.f, 40.f), 420.f);
	Daze(CaughtSeconds);
	Wound(CaughtShare, TEXT("Huntsman_Trap"));
}

void ARPGHuntsman::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	// On his next step, because this blow is still on its way through everyone who hears of it.
	bTears |= GetSign() == ERPGWandererSign::Strike;
}

void ARPGHuntsman::TearLoose()
{
	using namespace RPGHuntTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Huntsman is torn out of the trap, and not all of him"));
	bCaught = bTears = false;
	URPGEventSubsystem::PlayCue(this, TEXT("HuntsmanTorn"));
	Celebrate(GetActorLocation(), 300.f);
	if (ARPGFXField* Field = GetField(this))
	{
		const FVector Leg = GetGroundLocation() + FVector(0.f, 0.f, 30.f);
		RPGFX::Debris(*Field, Leg, 24, 980.f, 17.f, ERPGFXRamp::Blood);
		RPGFX::Debris(*Field, Leg, 6, 640.f, 14.f, ERPGFXRamp::Bone);
		RPGFX::Smoke(*Field, Leg, 70.f, 5, ERPGFXRamp::Blood, 0.85f);
	}
	if (Holder.IsValid())
	{
		Holder->Rust(0.2f);
	}
	Daze(TornDaze);
	Wound(TearShare, TEXT("Huntsman_Torn"));
}

void ARPGHuntsman::Wound(float Share, FName SourceId)
{
	FRPGDamageInfo Info;
	Info.Amount = Row.MaxHealth * Share;
	Info.SourceTeam = ERPGTeam::Player;
	Info.SourceId = SourceId;
	Info.HitLocation = GetGroundLocation() + FVector(0.f, 0.f, 30.f);
	Info.Instigator = Target.Pawn;
	Health->ApplyDamage(Info);
}
