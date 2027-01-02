#include "Magic/RPGMeleeComponent.h"

#include "Components/CapsuleComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGBladeTrailComponent.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGMarkComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellShelter.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGMeleeTuning
{
	// Swings
	constexpr float SwingMove = 0.6f;
	constexpr float HeavySwingMove = 0.35f;
	constexpr float SwingSlow = 0.22f;
	constexpr float WindUpMove = 0.45f;
	constexpr float PayloadDamage = 0.85f;
	/** How fast a step into a blow is. */
	constexpr float StepSpeed = 1300.f;
	/** The clip of a blow fills most of the time until the next one, within these limits. */
	constexpr float ClipShare = 0.95f;
	constexpr float ShortestClip = 0.26f;
	constexpr float LongestClip = 0.85f;
	/** The part of a clip before and after the blow in which the weapon swings. */
	constexpr float SwingBefore = 0.2f;
	constexpr float SwingAfter = 0.22f;
	/** Of the weapons in the hand, in cm, and where the hand is from the middle of the body. */
	constexpr float GreatswordLength = 118.f;
	constexpr float SwordLength = 62.f;
	constexpr float DaggerLength = 45.f;
	constexpr float ScytheLength = 132.f;
	constexpr float HandReach = 38.f;
	/** A cut reaches a little further than the steel, and the trail shows it up to this. */
	constexpr float LongestStretch = 1.6f;
	constexpr float TurnSpeed = 1500.f;
	/** How far behind somebody a finisher ends, from skin to skin, and how far it goes without anybody. */
	constexpr float BehindGap = 62.f;
	constexpr float EmptySlip = 0.6f;

	// Thrown back by an attack of their own
	constexpr float RollFrom = 180.f;
	constexpr float RollSeconds = 0.6f;
	/** The feet are on the ground again after this part of it, and the rest is getting up. */
	constexpr float RollTurned = 0.8f;
	constexpr float RollMove = 0.05f;
	/** What the body turns around, over the feet. */
	constexpr float RollPivot = 55.f;

	constexpr float SpinMove = 0.85f;
	constexpr float SpinDegreesPerSecond = 1080.f;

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
	constexpr float ParryDamage = 0.5f;
	constexpr float ParryKnockback = 900.f;
	/** Share of the stored damage that goes back: enemies have several times the life of the player. And the most that fits in, in its own damage. */
	constexpr float ReturnShare = 2.5f;
	constexpr float VengeanceShare = 4.5f;
	constexpr float MaxStored = 5.f;
	constexpr float AnswerDamage = 0.9f;
	/** A shield that took a lot answers louder. */
	constexpr float FullAnswerDamage = 1.35f;
	/** Stamina and posture that a blow against the shield takes: always so much, and more by the share of all life that it would have cost. */
	constexpr float BlockStamina = 6.f;
	constexpr float BlockStaminaPerLife = 110.f;
	constexpr float BlockPosture = 8.f;
	constexpr float BlockPosturePerLife = 130.f;
	constexpr float ParryCost = 0.3f;
	constexpr float StoneArmCost = 0.5f;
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
		Health->OnPostureBroken.AddUObject(this, &URPGMeleeComponent::StopEverything);
	}
}

void URPGMeleeComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnFilterDamage.RemoveAll(this);
		Health->OnDeath.RemoveAll(this);
		Health->OnPostureBroken.RemoveAll(this);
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
	BreakOff();
	DropGuard();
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
	TickTurn(DeltaTime);
	TickRoll(DeltaTime);
	if (SlowUntil > 0.0 && GetWorld()->GetTimeSeconds() >= SlowUntil && !Guard.bUp && !SpinState.bActive && !Roll.bActive)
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

void URPGMeleeComponent::WindUp(const FRPGSpellRow& Row, float Seconds, const FRPGBlowRow* Blow)
{
	using namespace RPGMeleeTuning;

	static const FName Strikes(TEXT("Attack"));
	static const FName Casts(TEXT("Cast"));
	ARPGMageCharacter* Player = GetPlayer();
	URPGVisualComponent* Visual = Player->GetVisual();
	const bool bGuard = Row.Shape == ERPGSpellShape::Guard;
	const bool bStrikes = !bGuard && Row.Shape != ERPGSpellShape::Shelter && Row.Shape != ERPGSpellShape::Mark;

	// Who strikes faster has shorter clips as well.
	const float Haste = Blow && Blow->WindUp > 0.f ? Seconds / Blow->WindUp : 1.f;
	const float Duration = Blow ? FMath::Clamp(Blow->Time * Haste * ClipShare, ShortestClip, LongestClip) : FMath::Max(0.34f, Seconds / URPGVisualComponent::BlowFraction);
	const FName Action = Blow ? Blow->Action : bGuard ? FName(TEXT("Guard")) : bStrikes ? FName(TEXT("Heavy")) : Casts;
	Visual->PlayBlow(Action, bStrikes ? Strikes : Casts, Duration, Seconds);

	bHandSeen = false;
	bFlurrySeen = Visual->HasAction(Action);
	if (!bStrikes)
	{
		return;
	}
	FRPGSpellCast Coming;
	Coming.Row = Row;
	Coming.Look = RPGWandFX::MakeLook(Row);
	RPGCombo::Dress(Coming);
	if (Blow)
	{
		RPGCombo::Dress(Coming, *Blow);
	}
	if (Row.Shape == ERPGSpellShape::Swing && Row.Arc >= 359.f)
	{
		TurnLeft = 360.f;
	}
	if (Coming.Kind == ERPGBlowKind::Cut || Coming.Kind == ERPGBlowKind::Spin || Coming.Kind == ERPGBlowKind::Slam)
	{
		const float Begin = FMath::Max(0.f, Seconds - SwingBefore * Duration);
		const float Cuts = Row.Shape == ERPGSpellShape::Swing ? (FMath::Max(1, Row.Count) - 1) * Row.TickInterval : 0.f;
		FollowWeapon(Coming, Begin, Seconds - Begin + SwingAfter * Duration + Cuts);
	}
	if (Seconds > 0.05f)
	{
		SlowDown(WindUpMove, Seconds + 0.02f);
	}
	if (Blow && Blow->Action == FName(TEXT("DashStrike")))
	{
		URPGEventSubsystem::PlayCue(this, TEXT("DashStrike"));
	}
	if (Blow && (Row.Shape == ERPGSpellShape::Swing || Row.Shape == ERPGSpellShape::Slam))
	{
		// The feet move while the arms do, so that the blow finds its distance.
		const float Reach = Row.Shape == ERPGSpellShape::Slam ? Row.Range + Row.Radius * 0.5f : Row.Range;
		const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Reach);
		Player->FaceTowards(Direction, Seconds + 0.1f);
		StepIn(Direction, Reach, Blow->Step);
	}
}

void URPGMeleeComponent::FollowWeapon(const FRPGSpellCast& Spell, float Delay, float Seconds)
{
	using namespace RPGMeleeTuning;

	const ERPGWeaponFamily Family = Spell.Row.Family;
	FRPGTrailPlan Plan;
	Plan.Style = RPGMeleeFX::MakeStyle(Spell.Look, Family, Spell.Weight);
	if (Spell.Kind != ERPGBlowKind::Slam)
	{
		// The crescent carries these blows. The steel itself leaves only a thin sheet, or there would be two rims.
		Plan.Style.Life *= 0.55f;
		Plan.Style.Width *= 0.6f;
	}
	Plan.Length = Family == ERPGWeaponFamily::Dagger ? DaggerLength : Family == ERPGWeaponFamily::SwordShield ? SwordLength
		: Family == ERPGWeaponFamily::Scythe ? ScytheLength : GreatswordLength;
	const float Reach = Spell.Row.Shape == ERPGSpellShape::Whirl ? Spell.Row.Radius : Spell.Row.Range;
	Plan.Stretch = FMath::Clamp((Reach * 0.85f - HandReach) / Plan.Length, 1.f, LongestStretch);
	Plan.Delay = Delay;
	Plan.Seconds = Seconds;
	Plan.bLeft = Family == ERPGWeaponFamily::Dagger;
	bHandSeen = URPGBladeTrailComponent::FindOrAdd(*GetOwner())->Begin(Plan);
}

void URPGMeleeComponent::BreakOff()
{
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	StepLeft = 0.f;
	bHandSeen = false;
	EndRoll();
	if (URPGBladeTrailComponent* Trail = SpinState.bActive ? nullptr : Player->FindComponentByClass<URPGBladeTrailComponent>())
	{
		Trail->Stop();
	}
	if (TurnLeft > 0.f)
	{
		TurnLeft = 0.f;
		Player->GetVisual()->SetRelativeRotation(FRotator::ZeroRotator);
	}
	if (SlowUntil > 0.0 && !Guard.bUp && !SpinState.bActive)
	{
		SlowUntil = 0.0;
		Player->SetMoveScale(1.f);
	}
}

void URPGMeleeComponent::ThrowBack(const FRPGSpellCast& Spell, const FVector* Blast)
{
	using namespace RPGMeleeTuning;

	static const FName RollAction(TEXT("Roll"));
	static const FName DodgeAction(TEXT("Dodge"));
	ARPGMageCharacter* Player = GetPlayer();
	const float Distance = RPGCombo::GetRecoil(Spell.Row);
	if (!Player || !Player->GetHealth()->IsAlive() || Distance <= 0.f || Roll.bActive || Motion.bActive || SpinState.bActive || Guard.bUp)
	{
		return;
	}
	const bool bRolls = Distance >= RollFrom;
	FVector Way = Blast ? (Player->GetActorLocation() - *Blast).GetSafeNormal2D() : FVector::ZeroVector;
	Way = Way.IsNearlyZero() ? -Player->GetAimDirection() : Way;
	if (!bRolls)
	{
		// The far end of a small blast is not felt.
		if (!Blast)
		{
			StepDirection = Way;
			StepLeft = Distance;
			SlowDown(HeavySwingMove, 0.2f);
		}
		UE_CLOG(RPGCombatTrace::IsOn() && !Blast, LogRPG, Display, TEXT("Combat: %s pushes its caster back, a step of %.0f cm"), *Spell.Row.Id.ToString(), Distance);
		return;
	}

	BreakOff();
	URPGEventSubsystem::PlayCue(this, TEXT("RecoilRoll"));
	Roll = FRoll();
	Roll.Way = Way;
	// Looks for walls and for the edge of the ground.
	Roll.Distance = RPGMeleeCombat::FindClearWay(*Player, Way, Distance, true);
	Roll.bActive = true;
	URPGVisualComponent* Visual = Player->GetVisual();
	const FName Clip = Visual->HasAction(RollAction) ? RollAction : DodgeAction;
	Roll.bClip = Visual->HasAction(Clip);
	Player->SetMoveScale(RollMove);
	// The roll falls backwards and goes on looking at the blast. The dodge, which stands in for it, rolls the way it looks.
	Player->FaceTowards(Roll.bClip && Clip != RollAction ? Way : -Way, RollSeconds);
	if (Roll.bClip)
	{
		Visual->PlayAction(Clip, RollSeconds);
	}
	RPGMeleeFX::SmokePuff(GetWorld(), Player->GetActorLocation(), 70.f, FRPGFXLook(ERPGElement::Physical), 3);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s throws its caster back, a roll of %.0f cm, %.0f of them free"), *Spell.Row.Id.ToString(), Distance, Roll.Distance);
}

void URPGMeleeComponent::TickRoll(float DeltaTime)
{
	using namespace RPGMeleeTuning;

	if (!Roll.bActive)
	{
		return;
	}
	ARPGMageCharacter* Player = GetPlayer();
	Roll.Elapsed += DeltaTime;
	const float Share = FMath::Clamp(Roll.Elapsed / RollSeconds, 0.f, 1.f);
	const float Gone = Roll.Distance * (1.f - FMath::Square(1.f - Share));
	const FVector Move = Roll.Way * FMath::Max(0.f, Gone - Roll.Done);
	Roll.Done = Gone;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	FHitResult Blocker;
	if (Events && !Events->HasFloor(Player->GetActorLocation() + Move))
	{
		Roll.Distance = 0.f;
	}
	else if (!Move.IsNearlyZero())
	{
		Player->AddActorWorldOffset(Move, true, &Blocker);
	}
	if (Blocker.bBlockingHit)
	{
		// Against somebody: the rest of it is done on the spot.
		Roll.Distance = 0.f;
	}
	if (!Roll.bClip)
	{
		const float Turned = FMath::SmoothStep(0.f, 1.f, FMath::Min(1.f, Share / RollTurned));
		const FQuat Over(FVector::RightVector, -UE_TWO_PI * Turned);
		const FVector Middle(0.0, 0.0, RollPivot);
		const FVector Feet(0.0, 0.0, -Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight());
		Player->GetVisual()->SetRelativeLocationAndRotation(Feet + Middle - Over.RotateVector(Middle), Over);
	}
	if (Share >= 1.f)
	{
		EndRoll();
	}
}

void URPGMeleeComponent::EndRoll()
{
	if (!Roll.bActive)
	{
		return;
	}
	Roll.bActive = false;
	ARPGMageCharacter* Player = GetPlayer();
	if (!Roll.bClip)
	{
		Player->GetVisual()->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()), FRotator::ZeroRotator);
	}
	SlowUntil = 0.0;
	Player->SetMoveScale(1.f);
}

void URPGMeleeComponent::TickTurn(float DeltaTime)
{
	if (TurnLeft <= 0.f || SpinState.bActive)
	{
		return;
	}
	TurnLeft = FMath::Max(0.f, TurnLeft - RPGMeleeTuning::TurnSpeed * DeltaTime);
	GetPlayer()->GetVisual()->SetRelativeRotation(FRotator(0.f, TurnLeft > 0.f ? 360.f - TurnLeft : 0.f, 0.f));
}

void URPGMeleeComponent::Release(const FRPGSpellCast& Spell)
{
	if (!GetPlayer())
	{
		return;
	}
	if (Spell.Weight == ERPGBlowWeight::Finisher && Spell.Row.Family != ERPGWeaponFamily::Wand)
	{
		URPGEventSubsystem::PlayCue(this, Spell.Row.Family == ERPGWeaponFamily::Dagger ? TEXT("FinisherDagger")
			: Spell.Row.Family == ERPGWeaponFamily::Scythe ? TEXT("ScytheGather") : Spell.Row.Family == ERPGWeaponFamily::SwordShield ? TEXT("FinisherSwordShield") : TEXT("FinisherGreatsword"));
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
	FFlurry Flurry;
	Flurry.Spell = Spell;
	Flurry.CutsLeft = FMath::Clamp(Spell.Row.Count, 1, 6);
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
	Blow.bByHand = bHandSeen && (Flurry.bFirst || bFlurrySeen);
	Flurry.bFirst = false;
	--Flurry.CutsLeft;
	Flurry.NextCut = FMath::Max(0.05f, Blow.Row.TickInterval);
	const bool bHeavy = Blow.Weight == ERPGBlowWeight::Heavy || Blow.Weight == ERPGBlowWeight::Finisher;

	const FVector Direction = RPGMeleeCombat::AssistAim(*Player, Blow.Row.Range);
	Player->FaceTowards(Direction, 0.24f);
	StepIn(Direction, Blow.Row.Range, Blow.Step);
	SlowDown(bHeavy ? HeavySwingMove : SwingMove, SwingSlow);
	// The finisher has a sound of its own, from Release.
	if (Blow.Weight != ERPGBlowWeight::Finisher)
	{
		static const TCHAR* const SwingCues[] = { TEXT("SwingLight"), TEXT("SwingMedium"), TEXT("SwingHeavy") };
		URPGEventSubsystem::PlayCue(this, Blow.Row.Family != ERPGWeaponFamily::Scythe ? SwingCues[FMath::Clamp(static_cast<int32>(Blow.Weight), 0, 2)]
			: Blow.BlowIndex == 2 ? TEXT("ScytheReapBack") : TEXT("ScytheReap"));
	}

	const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Blow, GetWorld(), Player->GetActorLocation(), Direction, Blow.Row.Arc, bBackhand, 1.f);
	bBackhand = !bBackhand;
	if (Result.Hits > 0)
	{
		RPGMeleeCombat::Feel(GetWorld(), Blow.Weight);
		if (Blow.Kind == ERPGBlowKind::Bash)
		{
			URPGEventSubsystem::PlayCue(this, TEXT("ShieldHit"));
		}
	}
	if (Flurry.CutsLeft == 0)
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

void URPGMeleeComponent::StepIn(const FVector& Direction, float Reach, float Longest)
{
	const ARPGMageCharacter* Player = GetPlayer();
	const AActor* Prey = nullptr;
	double Gap = Reach + Longest;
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
		StepLeft = FMath::Min(Missing, Longest);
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
	TurnLeft = 0.f;
	GetPlayer()->SetMoveScale(RPGMeleeTuning::SpinMove);
	// The arms stay stretched out as they are at the moment of a blow, and the body turns under them.
	GetPlayer()->GetVisual()->PlayBlow(TEXT("Heavy"), TEXT("Attack"), SpinState.Remaining * 3.f, 0.f);
	FollowWeapon(Spell, 0.f, SpinState.Remaining);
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
	Player->GetVisual()->StopAction();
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
		Blow.bByHand = bHandSeen;
		URPGEventSubsystem::PlayCue(this, TEXT("SwingMedium"));
		const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Blow, GetWorld(), Player->GetActorLocation(), Player->GetActorForwardVector(), 360.f, false, 1.f);
		if (Result.Hits > 0)
		{
			RPGMeleeCombat::Feel(GetWorld(), Blow.Weight);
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
	FVector Direction = RPGMeleeCombat::AssistAim(*Player, Spell.Row.Range);
	float Wanted = Spell.Row.Range;
	if (Spell.bThrough)
	{
		// Just past whoever is meant, and not further.
		const AActor* Prey = RPGMeleeCombat::FindAimed(*Player, Spell.Row.Range);
		const FVector Way = Prey ? (Prey->GetActorLocation() - Player->GetActorLocation()) * FVector(1.0, 1.0, 0.0) : FVector::ZeroVector;
		Direction = Way.IsNearlyZero() ? Direction : Way.GetSafeNormal();
		Wanted = Prey ? static_cast<float>(Way.Size()) + Prey->GetSimpleCollisionRadius() + RPGMeleeTuning::BehindGap : Spell.Row.Range * RPGMeleeTuning::EmptySlip;
	}
	const float Distance = RPGMeleeCombat::FindClearWay(*Player, Direction, Wanted, true);
	const float Speed = Spell.Row.Speed > 0.f ? Spell.Row.Speed : RPGMeleeTuning::DefaultLungeSpeed;
	Player->FaceTowards(Direction, 0.4f);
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
	Player->GetVisual()->PlayBlow(TEXT("Heavy"), TEXT("Attack"), Duration / URPGVisualComponent::BlowFraction, Duration);
	FollowWeapon(Spell, Duration * 0.55f, Duration * 0.6f);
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
		RPGMeleeFX::Streak(GetWorld(), Motion.Start, Motion.End, Spell.Row.Radius, Spell.Look, Spell.Weight);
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
	const FVector Now = RPGTerrain::Stand(*Player, FVector2D(FMath::Lerp(Motion.Start, Motion.End, static_cast<double>(Alpha))));
	Player->SetActorLocation(Now);

	if (Motion.bLeap)
	{
		// Only the picture leaves the ground, so that whatever looks for the player still finds them.
		const float Rest = -Player->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();
		Player->GetVisual()->SetRelativeLocation(FVector(0.f, 0.f, Rest + RPGMeleeTuning::LeapHeight * 4.f * Alpha * (1.f - Alpha)));
	}
	else
	{
		// Once for each stretch of the way
		constexpr double Stretch = 130.0;
		if (FMath::FloorToInt32(FVector::Dist2D(Motion.Start, Before) / Stretch) != FMath::FloorToInt32(FVector::Dist2D(Motion.Start, Now) / Stretch) || Before.Equals(Motion.Start, 1.0))
		{
			RPGSpellCombat::StrikeWorld(Motion.Spell, GetWorld(), Now, Motion.End - Motion.Start, Motion.Spell.Row.Radius + 30.f, 360.f,
				RPGSpellCombat::GetForce(Motion.Spell, 0.f));
		}
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargetsOnLine(GetWorld(), Before, Now, Motion.Spell.Row.Radius))
		{
			AActor* Victim = Target.Get();
			if (!Victim || Motion.Hit.Contains(Target))
			{
				continue;
			}
			if (Motion.Hit.IsEmpty())
			{
				RPGMeleeCombat::Feel(GetWorld(), Motion.Spell.Weight);
			}
			Motion.Hit.Add(Target);
			Motion.LastHit = Target;
			const FVector Way = (Motion.End - Motion.Start).GetSafeNormal2D();
			// Thrown forwards and out of the way.
			const FVector Side = Victim->GetActorLocation() - FMath::ClosestPointOnSegment(Victim->GetActorLocation(), Motion.Start, Motion.End);
			const FVector Push = (Way + Side.GetSafeNormal2D() * 0.6f).GetSafeNormal2D() * Motion.Spell.Row.Knockback;
			RPGSpellCombat::Hit(Motion.Spell, Victim, RPGSpellCombat::HitPoint(Before, *Victim), Push + FVector(0.f, 0.f, FMath::Max(0.f, Motion.Spell.Row.Knockback) * 0.25f));
			if (Motion.Spell.Row.Body == ERPGSpellBody::Blood)
			{
				RPGMeleeFX::Cross(GetWorld(), RPGSpellCombat::HitPoint(Before, *Victim), Way, Motion.Spell.Look);
			}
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
	if (!Done.bLeap && Done.Spell.Row.Element == ERPGElement::Fire)
	{
		RPGMeleeFX::Wake(GetWorld(), Done.Start, Forward, static_cast<float>(FVector::Dist2D(Done.Start, Center)), 0.f, ERPGElement::Fire);
	}
	if (!Done.bLeap && !Done.Spell.bThrough && Done.Spell.Kind == ERPGBlowKind::Stab && Done.Spell.Row.Body != ERPGSpellBody::Blood)
	{
		RPGMeleeFX::Stitches(GetWorld(), Done.Start, Center, Done.Spell.Look);
	}
	if (Done.Spell.Kind == ERPGBlowKind::Bash)
	{
		RPGMeleeFX::Blow(GetWorld(), ERPGBlowKind::Bash, Center, Forward, 170.f, 90.f, false,
			RPGMeleeFX::MakeStyle(Done.Spell.Look, Done.Spell.Row.Family, Done.Spell.Weight));
		URPGEventSubsystem::PlayCue(this, TEXT("ShieldHit"));
	}
	if (Done.Spell.bThrough)
	{
		// Turned around already, for the next blow into the back.
		const AActor* Passed = Done.LastHit.Get();
		Player->FaceTowards(Passed ? Passed->GetActorLocation() - Center : Forward, 0.3f);
		UE_CLOG(RPGCombatTrace::IsOn() && Passed, LogRPG, Display, TEXT("Combat: slipped through, now %s %s"),
			FVector::DotProduct((Passed->GetActorLocation() - Center).GetSafeNormal2D(), Passed->GetActorForwardVector()) > 0.3 ? TEXT("behind") : TEXT("beside"), *Passed->GetName());
	}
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
	GetPlayer()->GetStats()->SetGuarding(true);
	URPGEventSubsystem::PlayCue(this, TEXT("ShieldUp"));
}

void URPGMeleeComponent::DropGuard()
{
	if (Guard.bUp)
	{
		Guard.bUp = false;
		RPGMeleeFX::EndGuard(GetWorld(), Guard.Arc);
		GetPlayer()->GetStats()->SetGuarding(false);
	}
}

bool URPGMeleeComponent::BearBlock(float Amount, bool bParry)
{
	using namespace RPGMeleeTuning;

	URPGHealthComponent* Health = GetPlayer()->GetHealth();
	URPGStatsComponent* Stats = GetPlayer()->GetStats();
	const float Share = Amount / FMath::Max(1.f, Health->GetMaxHealth());
	const float Cost = (BlockStamina + BlockStaminaPerLife * Share) * (bParry ? ParryCost : 1.f) * (Stats->HasPerk(ERPGPerk::StoneArm) ? StoneArmCost : 1.f);
	const bool bEnough = Stats->DrainStamina(Cost);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s costs %.0f stamina, %.0f left"), bParry ? TEXT("parry") : TEXT("block"), Cost, Stats->GetStamina());
	if (bParry)
	{
		return true;
	}
	// Whoever has no breath left is driven to the knees at once.
	Health->WearPosture(bEnough ? (BlockPosture + BlockPosturePerLife * Share) / FMath::Max(0.2f, 1.f + Stats->GetStat(ERPGStat::Poise)) : Health->GetMaxPosture());
	return Guard.bUp;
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
	const float Borne = Amount;
	Amount = 0.f;
	const FRPGFXLook Look = Guard.Spell.Look;
	if (!BearBlock(Borne, bParry))
	{
		// The shield has taken this one still, and the next will find nobody behind it.
		RPGMeleeFX::Block(GetWorld(), Center + Facing * 60.f, Facing, Look, true);
		URPGEventSubsystem::PlayCue(this, TEXT("ShieldHit"));
		return;
	}

	const FVector Edge = Center + (From.IsNearlyZero() ? Facing : From) * 60.f + FVector(0.f, 0.f, 20.f);
	RPGMeleeFX::Block(GetWorld(), Edge, From, Guard.Spell.Look, bParry);
	URPGEventSubsystem::PlayCue(this, bParry ? TEXT("Parry") : TEXT("ShieldHit"));
	if (Guard.Spell.Row.LifeSteal > 0.f)
	{
		URPGClassComponent::StealLife(Player, Info.Amount, Guard.Spell.Row.LifeSteal);
	}
	Player->GetStats()->Gain(bParry ? ERPGResourceGain::Parry : ERPGResourceGain::Block);
	if (!bParry)
	{
		return;
	}
	RPGMeleeCombat::HitStop(GetWorld(), 0.06f);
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
	DropGuard();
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
	Player->GetVisual()->PlayBlow(TEXT("Swing2"), TEXT("Attack"), 0.36f, 0.04f);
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
