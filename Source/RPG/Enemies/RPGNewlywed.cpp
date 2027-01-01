#include "Enemies/RPGNewlywed.h"

#include "Components/CapsuleComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "RPG.h"

namespace RPGNewlywedTuning
{
	/** Seconds in which the second one has to follow the first. */
	constexpr float FollowSeconds = 6.f;
	constexpr float InheritedHealth = 0.45f;
	constexpr float InheritedDamage = 1.35f;
	constexpr float InheritedPace = 1.25f;
	constexpr float InheritedSize = 1.16f;

	/** From one to the other while they dance, with the player in the middle. */
	constexpr float DanceRadius = 270.f;
	constexpr float DanceTurn = 34.f;
	constexpr float RopeLength = 640.f;

	constexpr float CutWindup = 1.f;
	constexpr float CutHalfWidth = 42.f;
	constexpr float CutShortest = 260.f;
	constexpr float CutLongest = 950.f;

	constexpr float ThrowWindup = 1.45f;
	/** Of the wind-up: until the one who will fly is at the side of the other. */
	constexpr float ReelShare = 0.3f;
	constexpr float OrbitRadius = 105.f;
	constexpr float OrbitTurns = 2.f;
	constexpr float ThrowLength = 900.f;
	constexpr float ThrowHalfWidth = 72.f;
	constexpr float FlySeconds = 0.85f;
	constexpr float FlyHeight = 55.f;
	constexpr float StretchSeconds = 0.4f;
	constexpr float WrapSeconds = 0.9f;
	constexpr float WindUpSeconds = 0.75f;
	constexpr float WindUpTurns = 3.f;
	constexpr float TiedSeconds = 4.5f;
	constexpr float PillarSeconds = 3.5f;

	constexpr float WaltzWindup = 1.f;
	constexpr float WaltzSeconds = 2.4f;
	constexpr float WaltzTurns = 1.5f;
	constexpr float WaltzRadius = 290.f;
	constexpr float WaltzTouch = 38.f;

	constexpr float LashLength = 620.f;
	constexpr float LashWindup = 0.9f;
	constexpr float EmbraceRadius = 140.f;
	constexpr float EmbraceWindup = 0.85f;

	const FName BrideId(TEXT("Newlyweds"));
	const FName GroomId(TEXT("NewlywedGroom"));
}

bool ARPGNewlywed::IsBride() const
{
	return Row.Id == RPGNewlywedTuning::BrideId;
}

bool ARPGNewlywed::IsAlone() const
{
	return !Partner.IsValid() || Partner->bDown || !Partner->IsEnemyAlive();
}

ERPGWandererSign ARPGNewlywed::GetSign() const
{
	const ARPGNewlywed* Leader = GetLeader();
	if (bDown || Leader->Thrown.Get() != this || Leader->Move != Throw || Leader->bStruckInFlight)
	{
		return ERPGWandererSign::None;
	}
	return Leader->State == ERPGEnemyState::Windup ? ERPGWandererSign::Wait
		: Leader->Flight == EFlight::Flies || Leader->Flight == EFlight::Stretched ? ERPGWandererSign::Strike : ERPGWandererSign::None;
}

float ARPGNewlywed::GetSecondsToStrike() const
{
	const ARPGNewlywed* Leader = GetLeader();
	return FMath::Max(0.f, Leader->WindupSeconds - Leader->StateTime);
}

// --- A couple --------------------------------------------------------------------------------------------------------

void ARPGNewlywed::BeginPlay()
{
	Super::BeginPlay();
	bCallsOut = false;
	bLeads = IsBride();
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (!IsBride() || !Spawner)
	{
		return;
	}
	FVector Side = GetGroundLocation();
	FindRoom(90.f, 150.f, Side);
	ARPGNewlywed* Groom = Cast<ARPGNewlywed>(Spawner->SpawnEnemy(RPGNewlywedTuning::GroomId, FTransform(GetActorRotation(), Side)));
	if (Groom)
	{
		Groom->Partner = this;
		Partner = Groom;
	}
}

void ARPGNewlywed::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// Neither goes anywhere without the other. The dead lie where they fell.
	if (EndPlayReason == EEndPlayReason::Destroyed && Partner.IsValid() && Partner->IsEnemyAlive())
	{
		ARPGNewlywed* Other = Partner.Get();
		Partner.Reset();
		Other->Partner.Reset();
		Other->Destroy();
	}
	Super::EndPlay(EndPlayReason);
}

void ARPGNewlywed::SetCampOrders(const FRPGCampOrders& InOrders)
{
	Super::SetCampOrders(InOrders);
	if (IsBride() && Partner.IsValid())
	{
		Partner->SetCampOrders(InOrders);
	}
}

void ARPGNewlywed::Alert()
{
	Super::Alert();
	if (IsBride() && Partner.IsValid())
	{
		Partner->Alert();
	}
}

void ARPGNewlywed::Strengthen(float HealthScale, float DamageScale, float XPScale)
{
	Super::Strengthen(HealthScale, DamageScale, XPScale);
	if (IsBride() && Partner.IsValid())
	{
		Partner->Strengthen(HealthScale, DamageScale, XPScale);
	}
}

void ARPGNewlywed::OnFightStarted()
{
	Super::OnFightStarted();
	if (IsBride())
	{
		URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_Newlyweds"));
	}
	Flight = EFlight::None;
	DanceYaw = static_cast<float>(GetTargetDirection().Rotation().Yaw) + 90.f;
	if (Partner.IsValid() && Partner->IsEnemyAlive() && !Partner->IsAwake())
	{
		Partner->ForcedAggroUntil = Partner->Clock + 6.f;
		Partner->StartFight();
	}
}

void ARPGNewlywed::OnFightEnded()
{
	Super::OnFightEnded();
	Flight = EFlight::None;
	Thrown.Reset();
	Land();
	if (bDown)
	{
		GetUp();
	}
	if (bInherited)
	{
		// What was taken is given back. They begin anew together.
		bInherited = false;
		Row.Damage /= RPGNewlywedTuning::InheritedDamage;
		SpeedScale = 1.f;
		Visual->SetRelativeScale3D(Visual->GetRelativeScale3D() / RPGNewlywedTuning::InheritedSize);
	}
}

bool ARPGNewlywed::ShouldKeepFighting() const
{
	// Both see what the bride sees.
	return IsBride() || !Partner.IsValid() || !Partner->IsEnemyAlive() ? Super::ShouldKeepFighting() : Partner->Super::ShouldKeepFighting();
}

bool ARPGNewlywed::TickRest(float DeltaSeconds)
{
	if (IsBride() || !Partner.IsValid())
	{
		return false;
	}
	// Wherever she wants to go.
	const FVector Way = Partner->GetActorLocation() - GetActorLocation();
	if (Way.Size2D() > 190.0)
	{
		WalkTo(Partner->GetActorLocation(), 0.4f);
	}
	TurnTowards(Way.GetSafeNormal2D(), DeltaSeconds, 200.f);
	return true;
}

void ARPGNewlywed::Tick(float DeltaSeconds)
{
	if (bFalls)
	{
		bFalls = false;
		Fall();
	}
	Super::Tick(DeltaSeconds);
	if (IsBride())
	{
		DrawRope();
	}
}

void ARPGNewlywed::DrawRope()
{
	using namespace RPGNewlywedTuning;

	if (!Partner.IsValid())
	{
		GetRope(false).HideRope();
		return;
	}
	// From neck to neck.
	const FVector Hers = GetHeadPlace() - FVector(0.f, 0.f, 16.f);
	const FVector His = Partner->GetHeadPlace() - FVector(0.f, 0.f, 16.f);
	const float Length = static_cast<float>(FVector::Dist(Hers, His));
	const ARPGNewlywed* Leader = GetLeader();
	const bool bTight = Leader->Move == Throw || Leader->Move == Waltz || (Leader->Move == Cut && Leader->GetWindupShare() > 0.5f);
	// It lies on the ground between them while there is enough of it.
	const float Lowest = FMath::Max(0.f, static_cast<float>(FMath::Min(Hers.Z, His.Z) - Home.Z) - 6.f);
	const float Sag = bTight ? 0.f : FMath::Min(Lowest, 0.42f * FMath::Max(0.f, RopeLength - Length));
	GetRope(false).Draw(Hers, His, Sag, Clock < TiedUntil ? 46.f : 0.f);
}

// --- The dance -------------------------------------------------------------------------------------------------------

void ARPGNewlywed::TickFight(float DeltaSeconds)
{
	if (bDown)
	{
		TickDown();
		return;
	}
	if (!IsAlone() && !bLeads)
	{
		// The other one moves both.
		return;
	}
	Super::TickFight(DeltaSeconds);
}

void ARPGNewlywed::TickStalk(float DeltaSeconds)
{
	if (IsAlone())
	{
		TickAlone(DeltaSeconds);
	}
	else if (Partner->State != ERPGEnemyState::Staggered)
	{
		TickDance(DeltaSeconds);
	}
	else
	{
		TurnTowards(GetTargetDirection(), DeltaSeconds, 300.f);
	}
}

void ARPGNewlywed::TickDance(float DeltaSeconds)
{
	using namespace RPGNewlywedTuning;

	ARPGNewlywed& Other = *Partner;
	const FVector Player = Target.Pawn->GetActorLocation();
	DanceYaw += DanceTurn * DanceWay * DeltaSeconds;
	const FVector Side = FRotator(0.f, DanceYaw, 0.f).Vector();
	// Whoever is closer to a side takes it.
	const float Swap = FVector::DotProduct(GetActorLocation() - Other.GetActorLocation(), Side) < 0.0 ? -1.f : 1.f;
	const FVector Here = Player + Side * (DanceRadius * Swap);
	const FVector There = Player - Side * (DanceRadius * Swap);
	const auto Step = [DeltaSeconds, &Player](ARPGNewlywed& Who, const FVector& Goal)
	{
		if (FVector::Dist2D(Who.GetActorLocation(), Goal) > 45.0)
		{
			Who.WalkTo(Goal, 1.f);
		}
		Who.TurnTowards((Player - Who.GetActorLocation()).GetSafeNormal2D(), DeltaSeconds);
	};
	Step(*this, Here);
	Step(Other, There);
	if (Clock < NextAttackTime)
	{
		return;
	}

	const FVector Between = Other.GetActorLocation() - GetActorLocation();
	const float Length = static_cast<float>(Between.Size2D());
	const float Aside = RPGEnemyCombat::DistanceToSegment2D(Player, GetActorLocation(), Other.GetActorLocation());
	const float Gap = GetTargetGap();
	// One after the other, and the throw every second time: it is the one that can be turned around.
	const int32 Next = Dances % 4;
	if (Next == 0 && Aside < 190.f && Length > CutShortest && Length < CutLongest)
	{
		++Dances;
		BeginMove(Cut, TEXT("Attack"), CutWindup);
		AimShare = 0.f;
		AttackDirection = Between.GetSafeNormal2D();
		Other.GetCharacterMovement()->StopMovementImmediately();
		Other.Visual->PlayAction(TEXT("Attack"), CutWindup / URPGVisualComponent::BlowFraction);
		ARPGEnemyHazard* Thread = ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, MakeAttack(TEXT("Rope"), 1.1f, 380.f), GetGroundLocation(),
			AttackDirection, Length, CutHalfWidth, CutWindup, MakeShared<bool>(false));
		if (Thread)
		{
			Thread->MakeThread(85.f);
		}
		TrackEffect(Thread);
	}
	else if (Next % 2 == 1 && Gap < ThrowLength * 0.8f && Other.GetTargetGap() < ThrowLength * 0.9f)
	{
		++Dances;
		BeginThrow();
	}
	else if (Next == 2 && Gap < 520.f)
	{
		++Dances;
		BeginMove(Waltz, TEXT("Cast"), WaltzWindup);
		Middle = FVector(Player.X, Player.Y, Home.Z);
		DanceYaw = static_cast<float>((GetActorLocation() - Middle).Rotation().Yaw);
		Other.Visual->PlayAction(TEXT("Cast"), WaltzWindup / URPGVisualComponent::BlowFraction);
		// Shows the floor that they want. The rope hurts, not the circle.
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Waltz"), 0.f, 0.f), Middle, Middle, WaltzRadius + 20.f, WaltzWindup, MakeShared<bool>(false)));
	}
}

void ARPGNewlywed::BeginThrow()
{
	using namespace RPGNewlywedTuning;

	// In turns. Who throws stands still, so it is the other one who has to come.
	const bool bLeaderFlies = Dances % 4 == 0;
	Thrown = bLeaderFlies ? this : Partner.Get();
	ARPGNewlywed* Thrower = bLeaderFlies ? Partner.Get() : this;
	BeginMove(Throw, nullptr, ThrowWindup);
	bStruckInFlight = false;
	bTouched = false;
	Flight = EFlight::None;
	FlightFrom = Thrown->GetGroundLocation();
	Middle = Thrower->GetGroundLocation();
	AttackDirection = Thrower->GetTargetDirection();
	Thrower->GetCharacterMovement()->StopMovementImmediately();
	Thrower->Visual->PlayAction(TEXT("Cast"), ThrowWindup / URPGVisualComponent::BlowFraction);
	Thrown->Visual->PlayAction(TEXT("Tear"), ThrowWindup + FlySeconds + StretchSeconds);
}

void ARPGNewlywed::TickWarning(float DeltaSeconds)
{
	using namespace RPGNewlywedTuning;

	if (IsAlone() || (Move != Throw && Move != Waltz))
	{
		if (Move != Cut)
		{
			Super::TickWarning(DeltaSeconds);
			return;
		}
		TurnTowards(AttackDirection, DeltaSeconds, 500.f);
		Partner->TurnTowards(-AttackDirection, DeltaSeconds, 500.f);
		return;
	}
	const float Share = GetWindupShare();
	if (Move == Waltz)
	{
		// To their places, face to face.
		for (ARPGNewlywed* Who : { this, Partner.Get() })
		{
			const float Yaw = DanceYaw + (Who == this ? 0.f : 180.f);
			const FVector Place = Middle + FRotator(0.f, Yaw, 0.f).Vector() * WaltzRadius;
			Who->Carry(FMath::Lerp(Who->GetGroundLocation(), Place, FMath::Min(1.f, Share * 0.4f)), 0.f);
			Who->TurnTowards((Middle - Who->GetActorLocation()).GetSafeNormal2D(), DeltaSeconds, 700.f);
		}
		return;
	}

	if (!Thrown.IsValid())
	{
		EndDance(0.3f, 0.5f);
		return;
	}
	ARPGNewlywed& Thrower = Thrown.Get() == this ? *Partner : *this;
	const bool bLane = bTouched;
	if (Share < 0.55f)
	{
		AttackDirection = Thrower.GetTargetDirection();
	}
	else if (!bLane)
	{
		// The aim is fixed from now on. The lane only warns, the body hurts.
		bTouched = true;
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, MakeAttack(TEXT("Throw"), 0.f, 0.f), Middle, AttackDirection,
			ThrowLength, ThrowHalfWidth, ThrowWindup * (1.f - Share) + 0.05f, MakeShared<bool>(false)));
	}
	// Reeled in, and then round and round, so that the last turn ends in the direction of the throw.
	const float Orbit = FMath::Clamp((Share - ReelShare) / (1.f - ReelShare), 0.f, 1.f);
	const float Yaw = static_cast<float>(AttackDirection.Rotation().Yaw) - 360.f * OrbitTurns * (1.f - Orbit * Orbit);
	const FVector Ring = Middle + FRotator(0.f, Yaw, 0.f).Vector() * OrbitRadius;
	Thrown->Carry(Share < ReelShare ? FMath::Lerp(FlightFrom, Ring, FMath::SmoothStep(0.f, 1.f, Share / ReelShare)) : Ring, 25.f * Orbit);
	Thrown->TurnTowards((Middle - Thrown->GetActorLocation()).GetSafeNormal2D(), DeltaSeconds, 2000.f);
	Thrower.TurnTowards((Thrown->GetActorLocation() - Middle).GetSafeNormal2D(), DeltaSeconds, 2000.f);
	Thrown->Shine(Thrown->GetActorLocation(), 0.85f * Orbit);
}

void ARPGNewlywed::PerformMove()
{
	using namespace RPGNewlywedTuning;

	switch (Move)
	{
	case Cut:
		EndDance(0.7f, FMath::FRandRange(0.7f, 1.2f));
		break;

	case Throw:
		if (!Thrown.IsValid())
		{
			EndDance(0.3f, 0.5f);
			break;
		}
		Flight = EFlight::Flies;
		FlightSince = Clock;
		FlightFrom = Thrown->GetGroundLocation();
		bTouched = false;
		break;

	case Waltz:
		bTouched = false;
		NextTouch = 0.f;
		for (ARPGNewlywed* Who : { this, Partner.Get() })
		{
			Who->Visual->PlayAction(TEXT("Sleep"), WaltzSeconds);
		}
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Waltz"), 0.f, 0.f), Middle, Middle, WaltzRadius + 20.f, WaltzSeconds, MakeShared<bool>(false)));
		break;

	default:
		EndMove(0.6f, FMath::FRandRange(0.6f, 1.1f));
		break;
	}
}

void ARPGNewlywed::TickMove(float DeltaSeconds)
{
	if (IsAlone() || (Move != Throw && Move != Waltz))
	{
		EndDance(0.4f, 0.8f);
	}
	else if (Move == Throw)
	{
		TickThrow(DeltaSeconds);
	}
	else
	{
		TickWaltz(DeltaSeconds);
	}
}

void ARPGNewlywed::TickThrow(float DeltaSeconds)
{
	using namespace RPGNewlywedTuning;

	ARPGNewlywed* Flying = Thrown.Get();
	if (!Flying)
	{
		EndDance(0.4f, 0.8f);
		return;
	}
	const float Seconds = Clock - FlightSince;
	const FVector End = Middle + AttackDirection * ThrowLength;

	if (bStruckInFlight && (Flight == EFlight::Flies || Flight == EFlight::Stretched))
	{
		// Batted away. The rope does not get longer, so there is only one way to go.
		Flight = EFlight::WindsUp;
		FlightSince = Clock;
		FlightFrom = Flying->GetGroundLocation();
		Celebrate(Flying->GetActorLocation(), 380.f);
		UE_LOG(LogRPG, Log, TEXT("Wanderer: one of the Newlyweds was struck in the air and winds around the other"));
		return;
	}

	switch (Flight)
	{
	case EFlight::Flies:
	{
		const float Alpha = FMath::Min(1.f, Seconds / FlySeconds);
		const FVector Before = Flying->GetGroundLocation();
		const FVector Next = FMath::Lerp(FlightFrom, End, Alpha);
		Flying->Shine(Flying->GetActorLocation(), 1.f);
		const FVector Way = Next - Before;
		if (Way.Size2D() > 1.0 && !Flying->HasClearPath(Way.GetSafeNormal2D(), static_cast<float>(Way.Size2D()) + 20.f))
		{
			UE_LOG(LogRPG, Log, TEXT("Wanderer: the rope of the Newlyweds winds around a pillar"));
			Celebrate(Flying->GetActorLocation(), 260.f);
			TieUp(PillarSeconds, Flying->GetActorLocation());
			return;
		}
		Flying->Carry(Next, FlyHeight * 4.f * Alpha * (1.f - Alpha));
		if (!bTouched && Target.IsValidTarget()
			&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Before, Next) < Flying->GetBodyRadius() + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.6f)
		{
			bTouched = true;
			URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
			const bool bHold = Spawner && Spawner->CanTakeHold();
			const float Applied = RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Throw"), 1.f, bHold ? 0.f : 420.f), AttackDirection);
			if (bHold && Applied > 0.f && Target.IsValidTarget())
			{
				// Around the player, once or twice.
				Spawner->ReportHold(WrapSeconds);
				Flight = EFlight::Wraps;
				FlightSince = Clock;
				FlightFrom = Flying->GetGroundLocation();
				return;
			}
		}
		if (Alpha >= 1.f)
		{
			Flight = EFlight::Stretched;
			FlightSince = Clock;
			Flying->Carry(End, 0.f);
		}
		break;
	}

	case EFlight::Stretched:
		Flying->Shine(Flying->GetActorLocation(), 1.f);
		if (Seconds > StretchSeconds)
		{
			EndDance(0.5f, FMath::FRandRange(0.7f, 1.2f));
		}
		break;

	case EFlight::Wraps:
	{
		URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
		const bool bCaught = Target.IsValidTarget() && RPGEnemyCombat::HoldBack(Target, 0.1f);
		if (!bCaught || Seconds >= WrapSeconds)
		{
			if (Spawner)
			{
				Spawner->ReportHold(0.f);
			}
			if (bCaught)
			{
				// One for each cheek.
				RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Kiss"), 0.7f, 460.f), AttackDirection);
				EndDance(0.8f, 1.f);
				return;
			}
			// A dash tears the rope out of their hands.
			TieUp(1.4f, Flying->GetActorLocation());
			return;
		}
		const FVector Center = FVector(Target.Pawn->GetActorLocation().X, Target.Pawn->GetActorLocation().Y, Home.Z);
		const float Yaw = static_cast<float>((FlightFrom - Center).Rotation().Yaw) + 540.f * Seconds / WrapSeconds;
		Flying->Carry(Center + FRotator(0.f, Yaw, 0.f).Vector() * 95.f, 0.f);
		Flying->TurnTowards((Center - Flying->GetActorLocation()).GetSafeNormal2D(), DeltaSeconds, 2000.f);
		break;
	}

	case EFlight::WindsUp:
	{
		const float Alpha = FMath::Min(1.f, Seconds / WindUpSeconds);
		const FVector Out = FlightFrom - Middle;
		const float Radius = FMath::Lerp(static_cast<float>(Out.Size2D()), 75.f, FMath::Sqrt(Alpha));
		const float Yaw = static_cast<float>(Out.Rotation().Yaw) + 360.f * WindUpTurns * Alpha * Alpha;
		Flying->Carry(Middle + FRotator(0.f, Yaw, 0.f).Vector() * Radius, 30.f * (1.f - Alpha));
		if (Alpha >= 1.f)
		{
			TieUp(TiedSeconds, Middle);
		}
		break;
	}

	default:
		EndDance(0.4f, 0.8f);
		break;
	}
}

void ARPGNewlywed::TickWaltz(float DeltaSeconds)
{
	using namespace RPGNewlywedTuning;

	ARPGNewlywed& Other = *Partner;
	const float Alpha = FMath::Min(1.f, StateTime / WaltzSeconds);
	const float Yaw = DanceYaw + 360.f * WaltzTurns * DanceWay * FMath::SmoothStep(0.f, 1.f, Alpha);
	const FVector Side = FRotator(0.f, Yaw, 0.f).Vector();
	Carry(Middle + Side * WaltzRadius, 0.f);
	Other.Carry(Middle - Side * WaltzRadius, 0.f);
	TurnTowards(-Side, DeltaSeconds, 2000.f);
	Other.TurnTowards(Side, DeltaSeconds, 2000.f);

	// Whatever stands between them stops the dance.
	const FVector Lift(0.f, 0.f, 80.f);
	FHitResult Hit;
	if (RPGEnemyCombat::SweepObstacles(this, GetGroundLocation() + Lift, Other.GetGroundLocation() + Lift, 8.f, Hit))
	{
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the waltz of the Newlyweds ends at a pillar"));
		Celebrate(Hit.ImpactPoint, 320.f);
		TieUp(PillarSeconds, Hit.ImpactPoint);
		return;
	}
	if (Clock >= NextTouch && Target.IsValidTarget()
		&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), GetActorLocation(), Other.GetActorLocation()) < WaltzTouch)
	{
		// The same way as the rope goes at that place.
		NextTouch = Clock + 0.7f;
		const FVector Offset = Target.Pawn->GetActorLocation() - Middle;
		const float Sign = FVector::DotProduct(Offset, Side) >= 0.0 ? 1.f : -1.f;
		RPGEnemyCombat::HitTarget(Target, MakeAttack(TEXT("Waltz"), 0.85f, 430.f), FVector(-Side.Y, Side.X, 0.f) * Sign * DanceWay);
	}
	if (Alpha >= 1.f)
	{
		DanceWay = -DanceWay;
		DanceYaw = Yaw;
		EndDance(0.8f, FMath::FRandRange(0.6f, 1.f));
	}
}

void ARPGNewlywed::EndDance(float StandSeconds, float PauseSeconds)
{
	Flight = EFlight::None;
	Thrown.Reset();
	Land();
	if (Partner.IsValid() && !Partner->bDown)
	{
		Partner->Land();
	}
	EndMove(StandSeconds, PauseSeconds);
}

void ARPGNewlywed::TieUp(float Seconds, const FVector& Where)
{
	Flight = EFlight::None;
	Thrown.Reset();
	for (ARPGNewlywed* Who : { this, Partner.Get() })
	{
		if (Who && !Who->bDown && Who->IsEnemyAlive())
		{
			Who->Land();
			Who->TiedUntil = Who->Clock + Seconds;
			Who->Daze(Seconds);
		}
	}
	NextAttackTime = FMath::Max(NextAttackTime, Clock + Seconds + 0.8f);
}

void ARPGNewlywed::Carry(const FVector& Ground, float Height)
{
	if (!bCarried)
	{
		bCarried = true;
		GetCharacterMovement()->SetMovementMode(MOVE_Flying);
	}
	GetCharacterMovement()->StopMovementImmediately();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	SetActorLocation(FVector(Ground.X, Ground.Y, Home.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f + Height), true);
}

void ARPGNewlywed::Land()
{
	if (!bCarried)
	{
		return;
	}
	bCarried = false;
	SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, Home.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f));
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	if (IsEnemyAlive())
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
	Visual->ResetActions();
}

void ARPGNewlywed::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	if (GetSign() == ERPGWandererSign::Strike)
	{
		ARPGNewlywed* Leader = bLeads || !Partner.IsValid() ? this : Partner.Get();
		Leader->bStruckInFlight = true;
	}
}

// --- Alone -----------------------------------------------------------------------------------------------------------

void ARPGNewlywed::TickAlone(float DeltaSeconds)
{
	using namespace RPGNewlywedTuning;

	const float Gap = GetTargetGap();
	TurnTowards(GetTargetDirection(), DeltaSeconds);
	if (Clock >= NextAttackTime && Gap < EmbraceRadius)
	{
		BeginMove(Embrace, TEXT("Attack"), EmbraceWindup);
		AimShare = 0.f;
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Embrace"), 1.f, 480.f), GetGroundLocation(),
			GetGroundLocation() + AttackDirection * (GetBodyRadius() + EmbraceRadius * 0.6f), EmbraceRadius, EmbraceWindup, MakeShared<bool>(false)));
	}
	else if (Clock >= NextAttackTime && Gap < LashLength * 0.85f && HasLineOfSight())
	{
		// The end of the rope that nobody holds any more.
		BeginMove(Lash, TEXT("Attack"), LashWindup);
		AimShare = 0.f;
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, MakeAttack(TEXT("Lash"), 0.9f, 300.f), GetGroundLocation(),
			AttackDirection, LashLength, 46.f, LashWindup, MakeShared<bool>(false)));
	}
	else if (Gap > EmbraceRadius * 0.6f && Target.Pawn)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

// --- Until death ------------------------------------------------------------------------------------------------------

void ARPGNewlywed::FilterDamage(const FRPGDamageInfo& Info, float& Amount)
{
	if (bForGood)
	{
		return;
	}
	if (bDown || bFalls)
	{
		Amount = 0.f;
		return;
	}
	Super::FilterDamage(Info, Amount);
	if (!Partner.IsValid() || !Partner->IsEnemyAlive() || Partner->bSpent)
	{
		return;
	}
	// The last point of health stays, and the body lies down on its next step.
	const float Share = FMath::Max(0.01f, 1.f - FMath::Clamp(Health->Resistances.FindRef(Info.Element), -1.f, 1.f));
	const float Left = Health->GetHealth() - 1.f;
	if (Amount * Share >= Left)
	{
		bFalls = true;
		Amount = FMath::Max(0.f, Left / Share);
	}
}

void ARPGNewlywed::Fall()
{
	using namespace RPGNewlywedTuning;

	if (bDown || !IsEnemyAlive() || !Partner.IsValid())
	{
		return;
	}
	ARPGNewlywed& Other = *Partner;
	// Whatever they were doing together is over.
	for (ARPGNewlywed* Who : { this, &Other })
	{
		Who->Flight = EFlight::None;
		Who->Thrown.Reset();
		Who->TiedUntil = 0.f;
		Who->ClearEffects();
		Who->Land();
	}
	if (Other.bDown || Other.bFalls)
	{
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the Newlyweds die together"));
		Other.bFalls = false;
		// The bride last, because she is the one that counts.
		ARPGNewlywed& Groom = IsBride() ? Other : *this;
		ARPGNewlywed& Bride = IsBride() ? *this : Other;
		Groom.DieForGood();
		Bride.DieForGood();
		return;
	}
	bDown = true;
	DownSince = Clock;
	Move = NoMove;
	Health->Team = ERPGTeam::Neutral;
	SetState(ERPGEnemyState::Recover);
	GetCharacterMovement()->StopMovementImmediately();
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Visual->PlayAction(TEXT("Death"), 1.1f);
	// The time that is left fills up around the body.
	Telegraph->ShowCircle(GetGroundLocation(), 150.f, FollowSeconds, Row.Color);
	UE_LOG(LogRPG, Log, TEXT("Wanderer: %s lies down, %.0f seconds"), *Row.Id.ToString(), FollowSeconds);

	bLeads = false;
	Other.bLeads = true;
	Other.Move = NoMove;
	if (Other.State != ERPGEnemyState::Staggered)
	{
		// Does not believe it at first.
		Other.Daze(1.3f);
	}
}

void ARPGNewlywed::TickDown()
{
	if (!bSpent && Clock - DownSince >= RPGNewlywedTuning::FollowSeconds)
	{
		bSpent = true;
		Telegraph->HideTelegraph();
		if (Partner.IsValid())
		{
			Partner->Inherit();
		}
	}
}

void ARPGNewlywed::Inherit()
{
	using namespace RPGNewlywedTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: %s takes over the strength of the other"), *Row.Id.ToString());
	Health->Heal(Row.MaxHealth * InheritedHealth);
	bInherited = true;
	Row.Damage *= InheritedDamage;
	SpeedScale = InheritedPace;
	GetCharacterMovement()->MaxWalkSpeed = Row.MoveSpeed * SpeedScale;
	Visual->SetRelativeScale3D(Visual->GetRelativeScale3D() * InheritedSize);
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt() && Partner.IsValid())
	{
		const FRPGFXLook Look(ERPGElement::Physical);
		RPGFX::Beam(*Field, Partner->GetActorLocation(), GetActorLocation(), Look, 26.f, 0.6f);
		RPGFX::Gather(*Field, GetActorLocation(), Look, 130.f, 18, 0.6f);
		RPGFX::Slam(*Field, GetGroundLocation(), 190.f, Row.Element);
		Field->Shake(0.7f);
	}
}

void ARPGNewlywed::GetUp()
{
	bDown = false;
	bSpent = false;
	Health->Team = ERPGTeam::Enemy;
	Telegraph->HideTelegraph();
	Visual->ResetActions();
	bLeads = IsBride();
	if (Partner.IsValid())
	{
		Partner->bLeads = !bLeads;
	}
}

void ARPGNewlywed::DieForGood()
{
	if (!IsEnemyAlive())
	{
		return;
	}
	bForGood = true;
	bDown = false;
	Health->Team = ERPGTeam::Enemy;
	FRPGDamageInfo Info;
	Info.Amount = Row.MaxHealth * 20.f;
	Info.SourceTeam = ERPGTeam::Player;
	Info.SourceId = TEXT("Newlyweds_Together");
	Info.HitLocation = GetActorLocation();
	Info.Knockback = GetTargetDirection() * -250.f;
	Info.Instigator = Target.Pawn;
	Health->ApplyDamage(Info);
}

void ARPGNewlywed::OnKilled()
{
	Super::OnKilled();
	Land();
	// The one who has been lying there is dead as well now, and was all along.
	if (Partner.IsValid() && Partner->bSpent)
	{
		Partner->DieForGood();
	}
}
