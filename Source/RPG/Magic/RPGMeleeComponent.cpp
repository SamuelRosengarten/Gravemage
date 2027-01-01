#include "Magic/RPGMeleeComponent.h"

#include "Components/CapsuleComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGMarkComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellShelter.h"
#include "Player/RPGMageCharacter.h"
#include "TimerManager.h"

namespace RPGMeleeTuning
{
	// Swings
	constexpr double ComboPause = 1.3;
	constexpr int32 ComboLength = 3;
	constexpr float HeavyDamage = 1.35f;
	constexpr float HeavyReach = 1.12f;
	constexpr float HeavyArc = 40.f;
	constexpr float SwingMove = 0.6f;
	constexpr float SwingSlow = 0.22f;
	constexpr float WindUpMove = 0.45f;
	constexpr float PayloadDamage = 0.85f;
	/** Longest step into a blow, and how fast it is. */
	constexpr float StepLength = 120.f;
	constexpr float StepSpeed = 1300.f;

	constexpr float SpinMove = 0.85f;
	constexpr float SpinDegreesPerSecond = 1080.f;
	constexpr float SpinHitStop = 0.012f;

	// Motions
	constexpr float DefaultLungeSpeed = 2800.f;
	constexpr float MinLeap = 140.f;
	constexpr float LeapTime = 0.34f;
	constexpr float LeapSpeed = 2900.f;
	constexpr float LeapHeight = 190.f;
	/** Still safe for a moment after it. */
	constexpr float MotionMercy = 0.12f;

	// Guard
	constexpr float GuardMove = 0.5f;
	/** A tap raises the shield for this long. */
	constexpr double MinGuard = 0.4;
	constexpr double GuardRelease = 0.1;
	constexpr double ParryWindow = 0.25;
	constexpr float ParryShare = 2.f;
	constexpr float ParryMana = 12.f;
	constexpr float ParryDamage = 0.5f;
	constexpr float ParryKnockback = 900.f;
	/** Share of the stored damage that goes back: enemies have several times the life of the player. And the most that fits in, in its own damage. */
	constexpr float ReturnShare = 2.5f;
	constexpr float VengeanceShare = 4.5f;
	constexpr float MaxStored = 5.f;
	constexpr float AnswerDamage = 0.9f;
	/** A shield that took a lot answers louder. */
	constexpr float FullAnswerDamage = 1.35f;
	constexpr float FreezeRadius = 460.f;
	constexpr float FreezeSeconds = 2.f;
}

URPGMeleeComponent::URPGMeleeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGMeleeComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnFilterDamage.AddUObject(this, &URPGMeleeComponent::HandleFilter);
		Health->OnDeath.AddUObject(this, &URPGMeleeComponent::HandleDeath);
	}
}

void URPGMeleeComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnFilterDamage.RemoveAll(this);
		Health->OnDeath.RemoveAll(this);
	}
	Super::EndPlay(EndPlayReason);
}

ARPGMageCharacter* URPGMeleeComponent::GetPlayer() const
{
	return Cast<ARPGMageCharacter>(GetOwner());
}

void URPGMeleeComponent::HandleDeath(const FRPGDamageInfo& Info)
{
	StopEverything();
}

void URPGMeleeComponent::StopEverything()
{
	Flurries.Reset();
	StepLeft = 0.f;
	EndSpin(false);
	EndMotion(false);
	if (Guard.bUp)
	{
		Guard.bUp = false;
		RPGMeleeFX::EndGuard(GetWorld(), Guard.Arc);
	}
	SlowUntil = 0.0;
	AmbushUntil = 0.0;
	if (ARPGMageCharacter* Player = GetPlayer())
	{
		Player->SetMoveScale(1.f);
	}
}

void URPGMeleeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player || !Player->GetHealth()->IsAlive())
	{
		return;
	}
	TickFlurries(DeltaTime);
	TickSpin(DeltaTime);
	TickMotion(DeltaTime);
	TickGuard(DeltaTime);
	TickStep(DeltaTime);
	if (SlowUntil > 0.0 && GetWorld()->GetTimeSeconds() >= SlowUntil && !Guard.bUp && !SpinState.bActive)
	{
		SlowUntil = 0.0;
		Player->SetMoveScale(1.f);
	}
}

void URPGMeleeComponent::SlowDown(float Scale, float Seconds)
{
	SlowUntil = FMath::Max(SlowUntil, GetWorld()->GetTimeSeconds() + Seconds);
	GetPlayer()->SetMoveScale(Scale);
}

void URPGMeleeComponent::GrantAmbush(float Seconds)
{
	AmbushUntil = GetWorld()->GetTimeSeconds() + Seconds;
}

bool URPGMeleeComponent::TakeAmbush()
{
	const bool bReady = GetWorld()->GetTimeSeconds() < AmbushUntil;
	AmbushUntil = 0.0;
	return bReady;
}

void URPGMeleeComponent::WindUp(const FRPGSpellRow& Row, float Seconds)
{
	ARPGMageCharacter* Player = GetPlayer();
	const bool bStrikes = Row.Shape != ERPGSpellShape::Guard && Row.Shape != ERPGSpellShape::Shelter && Row.Shape != ERPGSpellShape::Mark;
	// The blow of the animation lands together with the attack. What happens at once skips most of the way there.
	Player->GetVisual()->PlayAction(bStrikes ? TEXT("Attack") : TEXT("Cast"), FMath::Max(0.28f, Seconds / URPGVisualComponent::BlowFraction));
	if (Seconds > 0.05f && bStrikes)
	{
		SlowDown(RPGMeleeTuning::WindUpMove, Seconds + 0.02f);
	}
}

void URPGMeleeComponent::Release(const FRPGSpellCast& Spell)
{
	if (!GetPlayer())
	{
		return;
	}
	switch (Spell.Row.Shape)
	{
	case ERPGSpellShape::Swing: Swing(Spell); break;
	case ERPGSpellShape::Slam: SlamAhead(Spell); break;
	case ERPGSpellShape::Whirl: Spin(Spell); break;
	case ERPGSpellShape::Lunge: Lunge(Spell); break;
	case ERPGSpellShape::Leap: Leap(Spell); break;
	case ERPGSpellShape::Shelter: PlaceShelter(Spell); break;
	case ERPGSpellShape::Mark: PlaceMark(Spell); break;
	default: break;
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Swings

void URPGMeleeComponent::Swing(const FRPGSpellCast& Spell)
{
	const double Now = GetWorld()->GetTimeSeconds();
	Combo = Now - LastSwing < RPGMeleeTuning::ComboPause ? Combo + 1 : 1;
	LastSwing = Now;

	FFlurry Flurry;
	Flurry.Spell = Spell;
	Flurry.CutsLeft = FMath::Clamp(Spell.Row.Count, 1, 6);
	Flurry.bHeavy = Combo % RPGMeleeTuning::ComboLength == 0;
	URPGEventSubsystem::PlayCue(this, TEXT("KnightSwing"));
	Cut(Flurry);
	if (Flurry.CutsLeft > 0)
	{
		Flurries.Add(MoveTemp(Flurry));
	}
}

void URPGMeleeComponent::Cut(FFlurry& Flurry)
{
	using namespace RPGMeleeTuning;

	ARPGMageCharacter* Player = GetPlayer();
	FRPGSpellCast Blow = Flurry.Spell;
	--Flurry.CutsLeft;
	Flurry.NextCut = FMath::Max(0.05f, Blow.Row.TickInterval);
	const bool bLast = Flurry.CutsLeft == 0;
	// Only the last cut of a heavy flurry is the heavy one.
	const bool bHeavy = Flurry.bHeavy && bLast;
	Blow.Row.Range *= bHeavy ? HeavyReach : 1.f;

	const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Blow.Row.Range);
	Player->FaceTowards(Direction, 0.24f);
	StepIn(Direction, Blow.Row.Range);
	SlowDown(SwingMove, SwingSlow);

	const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Blow, GetWorld(), Player->GetActorLocation(), Direction,
		Blow.Row.Arc + (bHeavy ? HeavyArc : 0.f), bBackhand, bHeavy ? HeavyDamage : 1.f);
	bBackhand = !bBackhand;
	if (Result.Hits > 0)
	{
		const bool bWeighty = bHeavy || Blow.Row.CastTime > 0.12f || Blow.GetPayloadCount() > 0;
		RPGMeleeCombat::HitStop(GetWorld(), bWeighty ? 0.045f : 0.022f);
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Shake(bWeighty ? 0.45f : 0.2f);
		}
	}
	if (bLast)
	{
		RPGMeleeCombat::ReleasePayloads(Blow, GetWorld(), Result.Point, Direction, PayloadDamage, Result.First.Get());
	}
}

void URPGMeleeComponent::TickFlurries(float DeltaTime)
{
	for (int32 Index = Flurries.Num() - 1; Index >= 0; --Index)
	{
		Flurries[Index].NextCut -= DeltaTime;
		if (Flurries[Index].NextCut > 0.f)
		{
			continue;
		}
		// Taken out first: a hit can end everything, the player's life included.
		FFlurry Flurry = Flurries[Index];
		Flurries.RemoveAt(Index);
		Cut(Flurry);
		if (Flurry.CutsLeft > 0 && GetPlayer()->GetHealth()->IsAlive())
		{
			Flurries.Add(Flurry);
		}
	}
}

void URPGMeleeComponent::StepIn(const FVector& Direction, float Reach)
{
	const ARPGMageCharacter* Player = GetPlayer();
	const AActor* Prey = nullptr;
	double Gap = Reach + RPGMeleeTuning::StepLength;
	for (const TWeakObjectPtr<AActor>& Target : RPGMeleeCombat::FindTargetsInArc(GetWorld(), Player->GetActorLocation(), Direction, static_cast<float>(Gap), 50.f))
	{
		Prey = Target.Get();
		if (Prey)
		{
			Gap = FVector::Dist2D(Prey->GetActorLocation(), Player->GetActorLocation()) - Prey->GetSimpleCollisionRadius();
			break;
		}
	}
	// Close enough to hit them with the better half of the blade.
	const float Missing = Prey ? static_cast<float>(Gap) - Reach * 0.6f : 0.f;
	if (Missing > 8.f)
	{
		StepDirection = Direction;
		StepLeft = FMath::Min(Missing, RPGMeleeTuning::StepLength);
	}
}

void URPGMeleeComponent::TickStep(float DeltaTime)
{
	if (StepLeft <= 0.f || Motion.bActive)
	{
		StepLeft = 0.f;
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	const float Length = FMath::Min(StepLeft, RPGMeleeTuning::StepSpeed * DeltaTime);
	StepLeft -= Length;
	const FVector Move = StepDirection * Length;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && !Events->HasFloor(Player->GetActorLocation() + Move))
	{
		StepLeft = 0.f;
		return;
	}
	FHitResult Blocker;
	Player->AddActorWorldOffset(Move, true, &Blocker);
	if (Blocker.bBlockingHit)
	{
		StepLeft = 0.f;
	}
}

void URPGMeleeComponent::SlamAhead(const FRPGSpellCast& Spell)
{
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Spell.Row.Range + Spell.Row.Radius);
	Player->FaceTowards(Direction, 0.35f);
	SlowDown(RPGMeleeTuning::WindUpMove, 0.18f);
	const FVector Ground = Player->GetActorLocation() + Direction * RPGMeleeCombat::FindClearWay(*Player, Direction, Spell.Row.Range, false);
	URPGEventSubsystem::PlayCue(this, TEXT("BossSlam"));
	RPGMeleeCombat::Slam(Spell, GetWorld(), Ground, Direction);
	RPGMeleeCombat::ReleasePayloads(Spell, GetWorld(), Ground, Direction, RPGMeleeTuning::PayloadDamage, nullptr);
}

// ---------------------------------------------------------------------------------------------------------------------
// Whirl

void URPGMeleeComponent::Spin(const FRPGSpellCast& Spell)
{
	EndSpin(false);
	SpinState.Spell = Spell;
	SpinState.Remaining = FMath::Max(0.2f, Spell.Row.Duration);
	SpinState.NextTick = 0.f;
	SpinState.NextPayload = 0.35f;
	SpinState.bActive = true;
	GetPlayer()->SetMoveScale(RPGMeleeTuning::SpinMove);
}

void URPGMeleeComponent::EndSpin(bool bFinished)
{
	if (!SpinState.bActive)
	{
		return;
	}
	SpinState.bActive = false;
	ARPGMageCharacter* Player = GetPlayer();
	Player->GetVisual()->SetRelativeRotation(FRotator::ZeroRotator);
	Player->SetMoveScale(1.f);
	if (!bFinished)
	{
		return;
	}
	// What flies was thrown on the way. The rest is how it ends.
	const FRPGSpellCast Spell = SpinState.Spell;
	const FVector Center = Player->GetActorLocation();
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		if ((*Spell.Payloads)[Index].Shape != ERPGSpellShape::Projectile)
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, Player->GetAimDirection(), 1.f);
		}
	}
}

void URPGMeleeComponent::TickSpin(float DeltaTime)
{
	if (!SpinState.bActive)
	{
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	SpinState.Degrees = FMath::Fmod(SpinState.Degrees + RPGMeleeTuning::SpinDegreesPerSecond * DeltaTime, 360.f);
	Player->GetVisual()->SetRelativeRotation(FRotator(0.f, SpinState.Degrees, 0.f));

	SpinState.Remaining -= DeltaTime;
	SpinState.NextTick -= DeltaTime;
	SpinState.NextPayload -= DeltaTime;
	if (SpinState.NextTick <= 0.f)
	{
		SpinState.NextTick += FMath::Max(0.08f, SpinState.Spell.Row.TickInterval);
		// The blade of a whirl reaches as far as its radius.
		FRPGSpellCast Blow = SpinState.Spell;
		Blow.Row.Range = Blow.Row.Radius;
		URPGEventSubsystem::PlayCue(this, TEXT("KnightSwing"));
		Player->GetVisual()->PlayAction(TEXT("Attack"), 0.5f);
		const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Blow, GetWorld(), Player->GetActorLocation(), Player->GetActorForwardVector(), 360.f, false, 1.f);
		if (Result.Hits > 0)
		{
			RPGMeleeCombat::HitStop(GetWorld(), RPGMeleeTuning::SpinHitStop);
			if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
			{
				FX->Shake(0.18f);
			}
		}
	}
	// A hit can end the player as well, by what the enemy leaves behind.
	if (SpinState.bActive && SpinState.NextPayload <= 0.f)
	{
		SpinState.NextPayload = 0.45f;
		for (int32 Index = 0; Index < SpinState.Spell.GetPayloadCount(); ++Index)
		{
			if ((*SpinState.Spell.Payloads)[Index].Shape == ERPGSpellShape::Projectile)
			{
				RPGSpellCombat::ShootPayload(SpinState.Spell, Index, GetWorld(), Player->GetActorLocation(), 800.f, 0.6f);
			}
		}
	}
	if (SpinState.bActive && SpinState.Remaining <= 0.f)
	{
		EndSpin(true);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Lunge and leap

void URPGMeleeComponent::Lunge(const FRPGSpellCast& Spell)
{
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Spell.Row.Range);
	const float Distance = RPGMeleeCombat::FindClearWay(*Player, Direction, Spell.Row.Range, true);
	const float Speed = Spell.Row.Speed > 0.f ? Spell.Row.Speed : RPGMeleeTuning::DefaultLungeSpeed;
	Player->FaceTowards(Direction, 0.4f);
	URPGEventSubsystem::PlayCue(this, TEXT("KnightSwing"));
	BeginMotion(Spell, Player->GetActorLocation() + Direction * Distance, FMath::Max(0.08f, Distance / Speed), false);
}

void URPGMeleeComponent::Leap(const FRPGSpellCast& Spell)
{
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Origin = Player->GetActorLocation();
	// Onto the enemy that is meant, or to the cursor. When that is out of reach, as it always is with a stick, someone on the way will do.
	const AActor* Prey = RPGMeleeCombat::FindAimed(*Player, Spell.Row.Range);
	const bool bMeant = Prey && (FVector::Dist2D(Prey->GetActorLocation(), Player->GetAimPoint()) < Spell.Row.Radius
		|| FVector::Dist2D(Player->GetAimPoint(), Origin) > Spell.Row.Range);
	const FVector Goal = bMeant ? Prey->GetActorLocation() : Player->GetAimPoint();
	FVector Direction = (Goal - Origin).GetSafeNormal2D();
	Direction = Direction.IsNearlyZero() ? Player->GetAimDirection() : Direction;
	const float Wanted = FMath::Clamp(static_cast<float>(FVector::Dist2D(Goal, Origin)), FMath::Min(RPGMeleeTuning::MinLeap, Spell.Row.Range), Spell.Row.Range);
	const float Distance = RPGMeleeCombat::FindClearWay(*Player, Direction, Wanted, false);
	const float Duration = RPGMeleeTuning::LeapTime + Distance / RPGMeleeTuning::LeapSpeed;
	Player->FaceTowards(Direction, Duration + 0.2f);
	Player->GetVisual()->PlayAction(TEXT("Attack"), Duration / URPGVisualComponent::BlowFraction);
	BeginMotion(Spell, Origin + Direction * Distance, Duration, true);
}

void URPGMeleeComponent::BeginMotion(const FRPGSpellCast& Spell, const FVector& End, float Duration, bool bLeap)
{
	EndMotion(false);
	ARPGMageCharacter* Player = GetPlayer();
	Motion = FMotion();
	Motion.Spell = Spell;
	Motion.Start = Player->GetActorLocation();
	Motion.End = End;
	Motion.Duration = Duration;
	Motion.bLeap = bLeap;
	Motion.bActive = true;
	Player->SetCarried(true);
	Player->GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	Player->Protect(Duration + RPGMeleeTuning::MotionMercy);
	if (!bLeap)
	{
		RPGMeleeFX::Streak(GetWorld(), Motion.Start, Motion.End, Spell.Row.Radius, Spell.Look);
	}
}

void URPGMeleeComponent::TickMotion(float DeltaTime)
{
	if (!Motion.bActive)
	{
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	Motion.Elapsed += DeltaTime;
	const float Alpha = FMath::Clamp(Motion.Elapsed / Motion.Duration, 0.f, 1.f);
	const FVector Before = Player->GetActorLocation();
	const FVector Now = FMath::Lerp(Motion.Start, Motion.End, static_cast<double>(Alpha));
	Player->SetActorLocation(Now);

	if (Motion.bLeap)
	{
		// Only the picture leaves the ground, so that whatever looks for the player still finds them.
		const float Rest = -Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
		Player->GetVisual()->SetRelativeLocation(FVector(0.f, 0.f, Rest + RPGMeleeTuning::LeapHeight * 4.f * Alpha * (1.f - Alpha)));
	}
	else
	{
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargetsOnLine(GetWorld(), Before, Now, Motion.Spell.Row.Radius))
		{
			AActor* Victim = Target.Get();
			if (!Victim || Motion.Hit.Contains(Target))
			{
				continue;
			}
			if (Motion.Hit.IsEmpty())
			{
				RPGMeleeCombat::HitStop(GetWorld(), 0.04f);
				if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
				{
					FX->Shake(0.5f);
				}
			}
			Motion.Hit.Add(Target);
			Motion.LastHit = Target;
			const FVector Way = (Motion.End - Motion.Start).GetSafeNormal2D();
			// Thrown forwards and out of the way.
			const FVector Side = Victim->GetActorLocation() - FMath::ClosestPointOnSegment(Victim->GetActorLocation(), Motion.Start, Motion.End);
			const FVector Push = (Way + Side.GetSafeNormal2D() * 0.6f).GetSafeNormal2D() * Motion.Spell.Row.Knockback;
			RPGSpellCombat::Hit(Motion.Spell, Victim, RPGSpellCombat::HitPoint(Before, *Victim), Push + FVector(0.f, 0.f, FMath::Max(0.f, Motion.Spell.Row.Knockback) * 0.25f));
			if (!Motion.bActive)
			{
				return;
			}
		}
	}
	if (Alpha >= 1.f)
	{
		EndMotion(true);
	}
}

void URPGMeleeComponent::EndMotion(bool bArrived)
{
	if (!Motion.bActive)
	{
		return;
	}
	Motion.bActive = false;
	ARPGMageCharacter* Player = GetPlayer();
	UCapsuleComponent* Capsule = Player->GetCapsuleComponent();
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	Player->GetVisual()->SetRelativeLocation(FVector(0.f, 0.f, -Capsule->GetUnscaledCapsuleHalfHeight()));
	RPGMeleeCombat::Land(*Player, Motion.Start, Player->GetActorLocation());
	Player->SetCarried(false);
	if (!bArrived)
	{
		return;
	}

	// From a copy: a blow can set off the next motion.
	const FMotion Done = Motion;
	const FVector Center = Player->GetActorLocation();
	const FVector Direction = (Done.End - Done.Start).GetSafeNormal2D();
	const FVector Forward = Direction.IsNearlyZero() ? Player->GetActorForwardVector() : Direction;
	if (Done.bLeap)
	{
		URPGEventSubsystem::PlayCue(this, TEXT("BossSlam"));
		RPGMeleeCombat::Slam(Done.Spell, GetWorld(), Center, Forward);
	}
	RPGMeleeCombat::ReleasePayloads(Done.Spell, GetWorld(), Center, Forward, RPGMeleeTuning::PayloadDamage, Done.LastHit.Get());
}

// ---------------------------------------------------------------------------------------------------------------------
// Guard

void URPGMeleeComponent::RaiseGuard(const FRPGSpellCast& Spell, int32 SlotIndex)
{
	LowerGuard();
	const double Now = GetWorld()->GetTimeSeconds();
	Guard = FGuard();
	Guard.Spell = Spell;
	Guard.Slot = SlotIndex;
	Guard.RaisedAt = Now;
	Guard.HeldAt = Now;
	Guard.Pulse = 1.f;
	Guard.bUp = true;
	GetPlayer()->SetMoveScale(RPGMeleeTuning::GuardMove);
	URPGEventSubsystem::PlayCue(this, TEXT("ShieldUp"));
}

void URPGMeleeComponent::HoldGuard(int32 SlotIndex)
{
	if (Guard.bUp && Guard.Slot == SlotIndex)
	{
		Guard.HeldAt = GetWorld()->GetTimeSeconds();
	}
}

void URPGMeleeComponent::TickGuard(float DeltaTime)
{
	if (!Guard.bUp)
	{
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	const double Now = GetWorld()->GetTimeSeconds();
	const double Age = Now - Guard.RaisedAt;
	if (Age >= Guard.Spell.Row.Duration || (Age >= RPGMeleeTuning::MinGuard && Now - Guard.HeldAt > RPGMeleeTuning::GuardRelease))
	{
		LowerGuard();
		return;
	}
	Player->FaceAim(0.1f);
	Guard.Pulse = FMath::Max(0.f, Guard.Pulse - 4.f * DeltaTime);
	const float Full = Guard.Stored / FMath::Max(1.f, Guard.Spell.Row.Damage * Guard.Spell.SpellPower * RPGMeleeTuning::MaxStored);
	RPGMeleeFX::HoldGuard(GetWorld(), Guard.Arc, Player->GetActorLocation(), Player->GetAimDirection(), Guard.Spell.Look, FMath::Max(Guard.Pulse, Full));
}

void URPGMeleeComponent::HandleFilter(const FRPGDamageInfo& Info, float& Amount)
{
	if (!Guard.bUp || Amount <= 0.f || Info.SourceTeam != ERPGTeam::Enemy)
	{
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Center = Player->GetActorLocation();
	// Enemies name the point of the body that they hit. What comes from above or from inside is judged by where it pushes.
	FVector From = (Info.HitLocation - Center).GetSafeNormal2D();
	if (Info.HitLocation.IsNearlyZero() || From.IsNearlyZero())
	{
		From = -Info.Knockback.GetSafeNormal2D();
	}
	const FVector Facing = Player->GetAimDirection();
	if (!From.IsNearlyZero() && FVector::DotProduct(From, Facing) < FMath::Cos(FMath::DegreesToRadians(Guard.Spell.Row.Arc * 0.5f)))
	{
		return;
	}

	const bool bParry = GetWorld()->GetTimeSeconds() - Guard.RaisedAt <= RPGMeleeTuning::ParryWindow;
	Guard.Stored = FMath::Min(Guard.Stored + Amount * (bParry ? RPGMeleeTuning::ParryShare : 1.f),
		Guard.Spell.Row.Damage * Guard.Spell.SpellPower * RPGMeleeTuning::MaxStored);
	Guard.Pulse = 1.f;
	Amount = 0.f;

	const FVector Edge = Center + (From.IsNearlyZero() ? Facing : From) * 60.f + FVector(0.f, 0.f, 20.f);
	RPGMeleeFX::Block(GetWorld(), Edge, From, Guard.Spell.Look, bParry);
	URPGEventSubsystem::PlayCue(this, bParry ? TEXT("ArmorHit") : TEXT("ShieldHit"));
	if (Guard.Spell.Row.LifeSteal > 0.f)
	{
		Player->GetHealth()->Heal(Info.Amount * Guard.Spell.Row.LifeSteal);
	}
	if (!bParry)
	{
		return;
	}
	RPGMeleeCombat::HitStop(GetWorld(), 0.06f);
	Player->GetStats()->RestoreMana(RPGMeleeTuning::ParryMana);
	// The attacker is still in the middle of its blow, so it is thrown back in the next frame.
	FRPGSpellCast Answer = Guard.Spell;
	Answer.Payloads.Reset();
	GetWorld()->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [Answer, Attacker = Info.Instigator, Center, Facing]()
	{
		AActor* Victim = Attacker.Get();
		// Archers are out of reach.
		if (RPGSpellCombat::IsTarget(Victim) && FVector::Dist2D(Victim->GetActorLocation(), Center) < Answer.Row.Range * 1.6f)
		{
			RPGSpellCombat::Hit(Answer, Victim, RPGSpellCombat::HitPoint(Center, *Victim),
				RPGSpellCombat::MakeKnockback(Center, *Victim, RPGMeleeTuning::ParryKnockback, Facing), RPGMeleeTuning::ParryDamage);
		}
	}));
}

void URPGMeleeComponent::LowerGuard()
{
	using namespace RPGMeleeTuning;

	if (!Guard.bUp)
	{
		return;
	}
	Guard.bUp = false;
	RPGMeleeFX::EndGuard(GetWorld(), Guard.Arc);
	ARPGMageCharacter* Player = GetPlayer();
	Player->SetMoveScale(1.f);

	// Everything that it took goes back at once, on top of what the shield itself weighs.
	const FRPGSpellCast Spell = Guard.Spell;
	const float Power = FMath::Max(0.01f, Spell.SpellPower);
	const float Full = FMath::Clamp(Guard.Stored / (Spell.Row.Damage * Power * MaxStored), 0.f, 1.f);
	FRPGSpellCast Blow = Spell;
	Blow.Row.Damage += Guard.Stored / Power * (Spell.Row.Twist == ERPGSpellTwist::Vengeance ? VengeanceShare : ReturnShare);
	const FVector Center = Player->GetActorLocation();
	const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Spell.Row.Range);
	Player->FaceTowards(Direction, 0.25f);
	Player->GetVisual()->PlayAction(TEXT("Attack"), 0.3f);
	const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Blow, GetWorld(), Center, Direction, Spell.Row.Arc, bBackhand, 1.f);
	bBackhand = !bBackhand;
	if (Result.Hits > 0)
	{
		RPGMeleeCombat::HitStop(GetWorld(), 0.03f + 0.05f * Full);
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		FX->Shake(0.3f + 0.6f * Full);
		if (Full > 0.05f)
		{
			FX->Shockwave(Center + Direction * 60.f, Spell.Row.Range * (0.7f + 0.5f * Full), Spell.Look.LightColor(), 34.f, 0.3f);
		}
	}
	if (Spell.Row.Twist == ERPGSpellTwist::DeepFreeze)
	{
		const FLinearColor Ice(0.7f, 2.6f, 5.f);
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(GetWorld(), Center, FreezeRadius))
		{
			URPGFrostSlowComponent::Freeze(Target.Get(), FreezeSeconds, Ice);
		}
	}
	RPGMeleeCombat::ReleasePayloads(Spell, GetWorld(), Result.Point, Direction, FMath::Lerp(AnswerDamage, FullAnswerDamage, Full), Result.First.Get());
}

// ---------------------------------------------------------------------------------------------------------------------
// Things that stay where they are put

void URPGMeleeComponent::PlaceShelter(const FRPGSpellCast& Spell)
{
	const ARPGMageCharacter* Player = GetPlayer();
	const FVector Offset = ((Player->GetAimPoint() - Player->GetActorLocation()) * FVector(1.0, 1.0, 0.0)).GetClampedToMaxSize(Spell.Row.Range);
	URPGEventSubsystem::PlayCue(this, Spell.Row.Ward >= 1.f ? TEXT("Blink") : TEXT("ShieldUp"));
	ARPGSpellShelter::Open(GetWorld(), Spell, Player->GetActorLocation() + Offset);
}

void URPGMeleeComponent::PlaceMark(const FRPGSpellCast& Spell)
{
	ARPGMageCharacter* Player = GetPlayer();
	if (AActor* Prey = RPGMeleeCombat::FindAimed(*Player, Spell.Row.Range))
	{
		Player->FaceTowards(Prey->GetActorLocation() - Player->GetActorLocation(), 0.3f);
		RPGMeleeFX::Streak(GetWorld(), Player->GetActorLocation(), Prey->GetActorLocation(), 24.f, Spell.Look);
		URPGMarkComponent::Apply(Prey, Spell);
		return;
	}
	// Nobody to read it: it goes off where it falls.
	const FVector Offset = ((Player->GetAimPoint() - Player->GetActorLocation()) * FVector(1.0, 1.0, 0.0)).GetClampedToMaxSize(Spell.Row.Range);
	URPGMarkComponent::Burst(Spell, GetWorld(), Player->GetActorLocation() + Offset, 0.f);
}
