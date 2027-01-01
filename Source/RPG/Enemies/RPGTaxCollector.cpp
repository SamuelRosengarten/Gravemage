#include "Enemies/RPGTaxCollector.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "RPG.h"

#define LOCTEXT_NAMESPACE "RPGWanderers"

namespace RPGTaxTuning
{
	/** What is in his purse before he has met anybody. */
	constexpr int32 OwnGold = 40;
	constexpr float GrabShare = 0.33f;
	constexpr int32 LeastGrab = 15;
	/** When he gets away: what he makes of it until the next time. */
	constexpr float Interest = 1.25f;

	constexpr float GrabRange = 170.f;
	constexpr float GrabRadius = 125.f;
	constexpr float GrabWindup = 0.7f;
	constexpr float GrabDamage = 0.3f;
	/** So many times he falls on his face before he tries something else. */
	constexpr int32 MostMisses = 3;
	constexpr float FallSeconds = 1.7f;
	constexpr float BowSeconds = 1.25f;

	// Shares of MoveSpeed. The player walks 550.
	constexpr float HuntPace = 1.2f;
	constexpr float BurstPace = 1.5f;
	constexpr float RunPace = 1.17f;
	constexpr float StumblePace = 0.6f;
	constexpr float FightPace = 0.75f;
	constexpr float BurstSeconds = 1.5f;
	constexpr float StumbleSeconds = 0.4f;

	/** He waits for a player who is this far behind, and goes on when they are as close as the second number. */
	constexpr float WaitsFrom = 1500.f;
	constexpr float GoesOnAt = 950.f;
	/** The chase is over when the player has been further away than this for so long: he has waited, and nobody came. */
	constexpr float LostRange = 1450.f;
	constexpr float LostSeconds = 7.f;
	constexpr float LongestRun = 45.f;
	/** Or when they are close enough to hold him. */
	constexpr float CaughtRange = 70.f;
	constexpr float CaughtSeconds = 0.45f;
	/** Share of his health after which he cannot run any more. */
	constexpr float Winded = 0.25f;
	constexpr float RunsAgainBelow = 0.45f;

	constexpr int32 RoutePoints = 4;
	constexpr double ShortestLeg = 650.0;
	constexpr double LongestLeg = 2100.0;

	constexpr float SwingRadius = 300.f;
	constexpr float SwingWindup = 1.05f;
	constexpr float ThrowLength = 820.f;
	constexpr float ThrowHalfWidth = 62.f;
	constexpr float ThrowWindup = 1.1f;
	/** The box lies where it fell, and shines. */
	constexpr float BoxLies = 1.35f;
	constexpr float BoxFlies = 0.16f;
	constexpr float BoxReturns = 0.3f;
	constexpr float BurstDaze = 3.2f;
	constexpr int32 PageCount = 5;
	constexpr float PageSpread = 15.f;
	constexpr float PageWindup = 0.9f;

	constexpr float SpillEvery = 0.22f;
	constexpr float SpillShare = 0.05f;

	const FName GoldId(TEXT("Gold"));
	const FName BoxBone(TEXT("box"));
	const FLinearColor Gold(1.f, 0.72f, 0.18f);
}

ERPGWandererSign ARPGTaxCollector::GetSign() const
{
	return Move == Throw && !bBoxStruck ? (State == ERPGEnemyState::Attack ? ERPGWandererSign::Strike : ERPGWandererSign::None) : ERPGWandererSign::None;
}

void ARPGTaxCollector::ShowBox(float Alpha)
{
	using namespace RPGTaxTuning;

	if (!Box)
	{
		Box = NewObject<URPGVisualComponent>(this);
		Box->SetupAttachment(RootComponent);
		Box->SetUsingAbsoluteLocation(true);
		Box->SetUsingAbsoluteRotation(true);
		Box->RegisterComponent();
		Box->InitVisual(TEXT("Strongbox"), 34.f, Row.Color);
		RPGEnemyCombat::MarkHostile(Box);
	}
	static const FName HandBone(TEXT("palm_r"));
	const FVector End = BoxFrom + AttackDirection * (ThrowLength * Alpha);
	// Thrown flat, so it hardly leaves the ground.
	const FVector Place = End + FVector(0.f, 0.f, 70.f * FMath::Square(1.f - Alpha));
	Box->SetVisibility(true, true);
	Box->SetWorldLocationAndRotation(Place, FRotator(0.f, AttackDirection.Rotation().Yaw + 180.f + 360.f * Alpha, 0.f));
	GetRope(true).Draw(RPGEnemyCombat::GetBonePlace(Visual, HandBone, GetActorLocation()), Place + FVector(0.f, 0.f, 22.f), 10.f);
}

void ARPGTaxCollector::HideBox()
{
	RPGEnemyCombat::ShowBone(Visual, RPGTaxTuning::BoxBone, true);
	if (Box)
	{
		Box->SetVisibility(false, true);
		GetRope(true).HideRope();
	}
}

void ARPGTaxCollector::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>())
	{
		Spawner->Purse = FMath::Max(Spawner->Purse, RPGTaxTuning::OwnGold);
	}
}

void ARPGTaxCollector::SetPace(float Pace)
{
	SpeedScale = Pace;
	GetCharacterMovement()->MaxWalkSpeed = Row.MoveSpeed * Pace;
}

void ARPGTaxCollector::OnFightStarted()
{
	Super::OnFightStarted();
	URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_TaxCollector"));
	Mood = EMood::Hunts;
	Misses = 0;
	bRanAgain = false;
	SetPace(RPGTaxTuning::HuntPace);
}

void ARPGTaxCollector::OnFightEnded()
{
	Super::OnFightEnded();
	Mood = EMood::Hunts;
	SetPace(1.f);
	HideBox();
}

void ARPGTaxCollector::OnKilled()
{
	Super::OnKilled();
	HideBox();
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (!Spawner)
	{
		return;
	}
	// Everything, in a few heaps, and the potion on top.
	constexpr int32 Heaps = 4;
	for (int32 Index = 0; Index < Heaps; ++Index)
	{
		Spill(1.f / (Heaps - Index), 1, FRotator(0.f, 360.f * Index / Heaps, 0.f).Vector());
	}
	if (!Spawner->StolenPotion.IsNone() && Spawner->Thief.Drop)
	{
		Spawner->Thief.Drop(Spawner->StolenPotion, 1, GetGroundLocation(), -GetTargetDirection());
		Spawner->StolenPotion = NAME_None;
	}
}

bool ARPGTaxCollector::ShouldKeepFighting() const
{
	// On the run he ends it himself.
	return Mood == EMood::Runs && !IsQuarrelling() ? Target.IsValidTarget() : Super::ShouldKeepFighting();
}

// --- Course ----------------------------------------------------------------------------------------------------------

void ARPGTaxCollector::TickStalk(float DeltaSeconds)
{
	HideBox();
	switch (Mood)
	{
	case EMood::Hunts: TickHunt(DeltaSeconds); break;
	case EMood::Runs: TickRun(DeltaSeconds); break;
	default: TickCornered(DeltaSeconds); break;
	}
}

void ARPGTaxCollector::TickHunt(float DeltaSeconds)
{
	using namespace RPGTaxTuning;

	TurnTowards(GetTargetDirection(), DeltaSeconds);
	if (GetTargetGap() > GrabRange)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
		return;
	}
	if (Clock < NextAttackTime)
	{
		return;
	}
	BeginMove(Grab, TEXT("Attack"), GrabWindup);
	AimShare = 0.f;
	// Only shows where he reaches. Whether there was a pocket is found out below.
	TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Grab"), 0.f, 0.f), GetGroundLocation(),
		GetGroundLocation() + AttackDirection * (GetBodyRadius() + GrabRadius), GrabRadius, GrabWindup, MakeShared<bool>(false)));
}

void ARPGTaxCollector::TryGrab()
{
	using namespace RPGTaxTuning;

	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	const FVector Center = GetGroundLocation() + AttackDirection * (GetBodyRadius() + GrabRadius);
	const bool bInside = Target.IsValidTarget() && FVector::Dist2D(Target.Pawn->GetActorLocation(), Center) <= GrabRadius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f;
	// Nothing applied means dodged, or caught on a shield.
	if (!bInside || !Spawner || RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Grab"), GrabDamage, 120.f), AttackDirection) <= 0.f)
	{
		++Misses;
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector falls on his face, %d"), Misses);
		Spill(0.12f, 6, AttackDirection);
		LaunchCharacter(AttackDirection * 520.f + FVector(0.f, 0.f, 160.f), true, true);
		Daze(FallSeconds);
		if (Misses >= MostMisses)
		{
			Mood = EMood::Cornered;
			SpeedScale = FightPace;
		}
		return;
	}

	const int32 Taken = Spawner->Thief.TakeGold ? Spawner->Thief.TakeGold(GrabShare, LeastGrab) : 0;
	Spawner->Purse += Taken;
	if (Spawner->StolenPotion.IsNone() && Spawner->Thief.TakePotion)
	{
		Spawner->StolenPotion = Spawner->Thief.TakePotion();
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector takes %d gold and %s, and has %d"), Taken, *Spawner->StolenPotion.ToString(), Spawner->Purse);
	URPGEventSubsystem::PlayCue(this, TEXT("TaxCollectorSteals"));
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt() && Target.Pawn)
	{
		RPGFX::Sparks(*Field, Target.Pawn->GetActorLocation(), -AttackDirection + FVector(0.f, 0.f, 0.7f), 35.f, 16, 700.f, FRPGFXLook::FromColor(Gold));
	}
	BeginMove(Bow, nullptr, BowSeconds);
	AimShare = 1.f;
	Visual->PlayAction(TEXT("Tear"), BowSeconds);
}

void ARPGTaxCollector::PerformMove()
{
	using namespace RPGTaxTuning;

	switch (Move)
	{
	case Grab:
		TryGrab();
		break;

	case Bow:
		StartRunning();
		break;

	case Swing:
		EndMove(0.9f, FMath::FRandRange(0.6f, 1.2f));
		break;

	case Throw:
		// On its chain, see TickMove.
		bBoxStruck = false;
		BoxFrom = GetGroundLocation() + AttackDirection * GetBodyRadius();
		RPGEnemyCombat::ShowBone(Visual, BoxBone, false);
		break;

	default:
		for (int32 Index = 0; Index < PageCount; ++Index)
		{
			ARPGEnemyProjectile::Fire(GetWorld(), MakeAttack(TEXT("Bill"), 0.6f, 180.f), GetGroundLocation() + AttackDirection * GetBodyRadius() + FVector(0.f, 0.f, 62.f),
				AttackDirection.RotateAngleAxis(PageSpread * (Index - (PageCount - 1) * 0.5f), FVector::UpVector), 720.f, 20.f, 1200.f);
		}
		EndMove(0.5f, FMath::FRandRange(0.7f, 1.2f));
		break;
	}
}

// --- The chase -------------------------------------------------------------------------------------------------------

void ARPGTaxCollector::PlanRoute()
{
	using namespace RPGTaxTuning;

	Route.Reset();
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	// Corners and middles of every floor, well away from the walls.
	TArray<FVector> Places;
	for (const FBox2D& Floor : Events ? Events->Floors : TArray<FBox2D>())
	{
		const FVector2D Half = FVector2D::Max(Floor.GetExtent() - FVector2D(190.0), FVector2D::ZeroVector);
		for (const FVector2D& Corner : { FVector2D(0, 0), FVector2D(1, 1), FVector2D(1, -1), FVector2D(-1, 1), FVector2D(-1, -1) })
		{
			const FVector Place(Floor.GetCenter() + Half * Corner, Home.Z);
			FHitResult Hit;
			if (!RPGEnemyCombat::SweepObstacles(this, Place + FVector(0.f, 0.f, 75.f), Place + FVector(0.f, 0.f, 78.f), 62.f, Hit))
			{
				Places.Add(Place);
			}
		}
	}
	FVector From = GetGroundLocation();
	FVector Behind = Target.Pawn ? Target.Pawn->GetActorLocation() : From - GetActorForwardVector() * 300.f;
	for (int32 Leg = 0; Leg < RoutePoints; ++Leg)
	{
		const FVector Away = (From - Behind).GetSafeNormal2D();
		const FVector* Best = nullptr;
		double BestScore = -TNumericLimits<double>::Max();
		for (const FVector& Place : Places)
		{
			const double Length = FVector::Dist2D(From, Place);
			const double Ahead = FVector::DotProduct((Place - From).GetSafeNormal2D(), Away);
			if (Length < ShortestLeg || Length > LongestLeg || Ahead < -0.35 || Route.Contains(Place))
			{
				continue;
			}
			// A turn is better than a straight line, because it takes him out of sight.
			const double Score = FVector::Dist2D(Behind, Place) - 0.35 * Length - 500.0 * FMath::Max(0.0, Ahead - 0.8) + FMath::FRandRange(0.f, 350.f);
			if (Score > BestScore)
			{
				BestScore = Score;
				Best = &Place;
			}
		}
		if (!Best)
		{
			break;
		}
		Behind = From;
		From = *Best;
		Route.Add(From);
	}
	if (Route.IsEmpty())
	{
		// Without floors, or in a very small room.
		FVector Point;
		if (FindRoom(static_cast<float>((-GetTargetDirection()).Rotation().Yaw), 900.f, Point) || FindRoom(static_cast<float>((-GetTargetDirection()).Rotation().Yaw), 400.f, Point))
		{
			Route.Add(Point);
		}
	}
}

void ARPGTaxCollector::StartRunning()
{
	Move = NoMove;
	Mood = EMood::Runs;
	PlanRoute();
	RunSince = Clock;
	HealthAtRun = Health->GetHealth();
	LostSince = CaughtSince = -1.f;
	StumbleUntil = 0.f;
	// The rest of the bow would be carried along.
	Visual->ResetActions();
	SetPace(RPGTaxTuning::BurstPace);
	SetState(ERPGEnemyState::Chase);
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector runs, %d corners"), Route.Num());
}

void ARPGTaxCollector::TickRun(float DeltaSeconds)
{
	using namespace RPGTaxTuning;

	// Wherever the chase leads, that is where he belongs now.
	Home = GetGroundLocation();
	const float Gap = GetTargetGap();
	const float Seconds = Clock - RunSince;

	LostSince = Gap < LostRange ? -1.f : LostSince < 0.f ? Clock : LostSince;
	if ((LostSince >= 0.f && Clock - LostSince > LostSeconds) || (Seconds > LongestRun && Gap > GoesOnAt))
	{
		Escape();
		return;
	}
	CaughtSince = Gap > CaughtRange || Seconds < BurstSeconds ? -1.f : CaughtSince < 0.f ? Clock : CaughtSince;
	const bool bCaught = CaughtSince >= 0.f && Clock - CaughtSince > CaughtSeconds;
	const bool bWinded = Health->GetHealth() < HealthAtRun - Row.MaxHealth * Winded;
	if (bCaught || bWinded)
	{
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector is %s after %.1f s"), bCaught ? TEXT("caught") : TEXT("out of breath"), Seconds);
		StandAndFight();
		// Over his own feet.
		Spill(0.1f, 8, GetActorForwardVector());
		Daze(FallSeconds);
		return;
	}
	if (Route.Num() > 0 && FVector::Dist2D(Route[0], GetActorLocation()) < 120.f)
	{
		Route.RemoveAt(0);
	}
	if (Route.IsEmpty())
	{
		if (Gap < GoesOnAt)
		{
			UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector is cornered after %.1f s"), Seconds);
			StandAndFight();
			return;
		}
	}

	// Too proud to win by too much.
	if (Route.IsEmpty() || Gap > WaitsFrom || (Gap > GoesOnAt && NextCount > Clock))
	{
		TurnTowards(GetTargetDirection(), DeltaSeconds, 500.f);
		if (Clock >= NextCount)
		{
			NextCount = Clock + 1.9f;
			Visual->PlayAction(TEXT("Tear"), 1.8f);
			URPGEventSubsystem::PlayCue(this, TEXT("TaxCollectorCounts"));
		}
		return;
	}
	if (NextCount > Clock)
	{
		NextCount = Clock;
		Visual->ResetActions();
	}
	SetPace(Clock < StumbleUntil ? StumblePace : Seconds < BurstSeconds ? BurstPace : RunPace);
	WalkTo(Route[0], 1.f);
	TurnTowards(GetVelocity().GetSafeNormal2D(), DeltaSeconds, 720.f);
}

void ARPGTaxCollector::StandAndFight()
{
	Mood = EMood::Cornered;
	Route.Reset();
	NextCount = 0.f;
	Visual->ResetActions();
	SetPace(RPGTaxTuning::FightPace);
	NextAttackTime = Clock + 0.7f;
}

void ARPGTaxCollector::Escape()
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	const int32 Gold = Spawner ? Spawner->Purse : 0;
	if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(FText::Format(LOCTEXT("TaxEscapes", "The Tax Collector got away with {0} gold. He will be back for the rest."), Gold));
	}
	if (Spawner)
	{
		Spawner->Purse = FMath::RoundToInt32(Gold * RPGTaxTuning::Interest) + 20;
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Tax Collector gets away with %d gold"), Gold);
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Smoke(*Field, GetActorLocation(), 90.f, 9, ERPGFXRamp::Smoke, 0.85f);
	}
	// The camps notice that he is gone without having died, and put him somewhere else.
	Destroy();
}

// --- The fight -------------------------------------------------------------------------------------------------------

void ARPGTaxCollector::TickCornered(float DeltaSeconds)
{
	using namespace RPGTaxTuning;

	if (!bRanAgain && Health->GetHealthFraction() < RunsAgainBelow)
	{
		// He has thought of something else that needs to be done.
		bRanAgain = true;
		StartRunning();
		return;
	}
	const float Gap = GetTargetGap();
	TurnTowards(GetTargetDirection(), DeltaSeconds, 400.f);
	if (Clock >= NextAttackTime)
	{
		if (Gap < SwingRadius - 90.f)
		{
			BeginMove(Swing, TEXT("Cast"), SwingWindup);
			TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Swing"), 1.f, 560.f), GetGroundLocation(), GetGroundLocation(),
				SwingRadius, SwingWindup, MakeShared<bool>(false)));
			return;
		}
		if (HasLineOfSight() && Gap < ThrowLength * 0.9f)
		{
			if (FMath::FRand() < 0.62f)
			{
				BeginMove(Throw, TEXT("Attack"), ThrowWindup);
				AimShare = 0.f;
				TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, MakeAttack(TEXT("Strongbox"), 1.2f, 520.f), GetGroundLocation(),
					AttackDirection, ThrowLength, ThrowHalfWidth, ThrowWindup, MakeShared<bool>(false)));
			}
			else
			{
				BeginMove(Pages, TEXT("Attack"), PageWindup);
			}
			return;
		}
	}
	if (Gap > SwingRadius * 0.6f && Target.Pawn)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

void ARPGTaxCollector::TickMove(float DeltaSeconds)
{
	using namespace RPGTaxTuning;

	if (Move != Throw)
	{
		Super::TickMove(DeltaSeconds);
		return;
	}
	if (bBoxStruck)
	{
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the strongbox springs open"));
		Celebrate(BoxFrom + AttackDirection * ThrowLength, 420.f);
		HideBox();
		for (int32 Index = 0; Index < 5; ++Index)
		{
			Spill(0.08f, 6, FRotator(0.f, 72.f * Index, 0.f).Vector());
		}
		Daze(BurstDaze);
		return;
	}
	const float Alpha = FMath::Min(StateTime / BoxFlies, (BoxLies - StateTime) / BoxReturns);
	ShowBox(FMath::Clamp(Alpha, 0.f, 1.f));
	Shine(GetActorLocation() + FVector(0.f, 0.f, 30.f), 1.f);
	if (StateTime >= BoxLies)
	{
		HideBox();
		EndMove(0.3f, FMath::FRandRange(0.6f, 1.1f));
	}
}

void ARPGTaxCollector::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGTaxTuning;

	if (GetSign() == ERPGWandererSign::Strike)
	{
		bBoxStruck = true;
	}
	if (Mood == EMood::Runs)
	{
		StumbleUntil = Clock + StumbleSeconds;
	}
	if (Clock >= NextSpill)
	{
		NextSpill = Clock + SpillEvery;
		Spill(SpillShare, 3, Info.Knockback);
	}
}

void ARPGTaxCollector::Spill(float Share, int32 Least, const FVector& Way)
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	const int32 Count = Spawner ? FMath::Min(Spawner->Purse, FMath::Max(Least, FMath::RoundToInt32(Spawner->Purse * Share))) : 0;
	if (Count <= 0 || !Spawner->Thief.Drop)
	{
		return;
	}
	Spawner->Purse -= Count;
	Spawner->Thief.Drop(RPGTaxTuning::GoldId, Count, GetGroundLocation(), Way);
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Sparks(*Field, GetActorLocation() + FVector(0.f, 0.f, 25.f), FVector::UpVector, 60.f, 7, 560.f, FRPGFXLook::FromColor(RPGTaxTuning::Gold));
	}
}

#undef LOCTEXT_NAMESPACE
