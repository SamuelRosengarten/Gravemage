#include "Classes/RPGArtAssassin.h"

#include "Classes/RPGArtTools.h"
#include "Classes/RPGClassArtComponent.h"
#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGBurnComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellGroundArea.h"
#include "Magic/RPGSpellShelter.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

const FName URPGArtAssassin::Unseen(TEXT("Unseen"));

namespace RPGArtAssassinTuning
{
	/** From skin to skin, behind somebody. */
	constexpr float BehindGap = 58.f;
	constexpr float AwayDistance = 430.f;
	constexpr float LeastStep = 120.f;
	/** Cosine: walking this much against the way to the enemy is walking away. */
	constexpr double AwayDot = -0.25;
	constexpr double StepSeconds = 0.3;
	constexpr float ShadowSpeed = 90.f;
	constexpr float ShadowHarm = 1.25f;
	/** Whoever was stepped behind needs this long to turn around. */
	constexpr float Dazed = 0.55f;
	constexpr double PuffInterval = 0.22;
	constexpr float ShadeRadius = 190.f;
	constexpr double ShadeSeconds = 4.0;
	constexpr double StabCounts = 0.6;
	constexpr double CutInterval = 0.25;
	constexpr float Killing = 60.f;
	const FName Modifier(TEXT("Art"));
	const FLinearColor Dusk(1.1f, 0.5f, 2.4f);
}

double URPGArtAssassin::Now() const
{
	return GetPlayer()->GetWorld()->GetTimeSeconds();
}

void URPGArtAssassin::End()
{
	LeaveShadow();
	ShadeEnds = -1000.0;
}

void URPGArtAssassin::BeginPath(FName PathId)
{
	End();
}

void URPGArtAssassin::OnRest()
{
	End();
}

// ---------------------------------------------------------------------------------------------------------------------
// Steps

bool URPGArtAssassin::GoesOn() const
{
	if (!GetPlayer())
	{
		return false;
	}
	return Has(TEXT("Double")) ? Now() < ShadeEnds : bShadow && StepsLeft > 0;
}

bool URPGArtAssassin::Press()
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (Has(TEXT("Double")) && Now() < ShadeEnds)
	{
		return StepBack();
	}
	const bool bFurther = bShadow && StepsLeft > 0;
	const FVector Start = RPGArt::GetFeet(*Player);
	const FVector Walking = Player->GetLastMovementInputVector().GetSafeNormal2D();
	AActor* Prey = RPGMeleeCombat::FindAimed(*Player, Number(TEXT("StepReach"), 620.f));
	const FVector ToPrey = Prey ? (Prey->GetActorLocation() - Player->GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
	const bool bAway = !Prey || (Walking | ToPrey) < AwayDot;
	if (bAway && Number(TEXT("Throat"), 0.f) > 0.f)
	{
		return false;
	}
	if (bAway ? !StepAway(Walking.IsNearlyZero() ? -Player->GetAimDirection() : Walking) : !StepBehind(*Prey))
	{
		return false;
	}
	LeaveSmoke(Start);
	if (Has(TEXT("Double")))
	{
		Shade = Start;
		ShadeEnds = Now() + ShadeSeconds;
		ShadesLeft = FMath::Max(0, FMath::RoundToInt32(Number(TEXT("Steps"), 1.f)) - 1);
	}
	StepsLeft = bFurther ? StepsLeft - 1 : FMath::Max(0, FMath::RoundToInt32(Number(TEXT("Steps"), 1.f)));
	EnterShadow(bFurther ? 0.6f : 1.f);
	return true;
}

bool URPGArtAssassin::StepTo(const FVector& Spot)
{
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Start = Player->GetActorLocation();
	const double Half = Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Landing = RPGTerrain::Drop(Player, FVector(Spot.X, Spot.Y, Start.Z - Half)) + FVector(0.0, 0.0, Half);
	Player->EndRoll();
	if (!RPGMeleeCombat::Land(*Player, Start, Landing))
	{
		return false;
	}
	StepEnds = Now() + RPGArtAssassinTuning::StepSeconds;
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
	{
		FX->Blink(Start, Player->GetActorLocation(), 120.f, FRPGFXLook(ERPGElement::Void));
	}
	RPGArt::Cue(*Player, TEXT("Blink"));
	return true;
}

bool URPGArtAssassin::StepBehind(AActor& Prey)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Center = Prey.GetActorLocation();
	const double Gap = Prey.GetSimpleCollisionRadius() + Player->GetSimpleCollisionRadius() + BehindGap;
	const FVector Behind = -Prey.GetActorForwardVector().GetSafeNormal2D();
	// The back may be at a wall, and no shadow goes through one.
	const auto IsFree = [Player, &Prey](const FVector& To)
	{
		FHitResult Wall;
		const FVector From = Player->GetActorLocation() + FVector(0.0, 0.0, 30.0);
		return !RPGSpellCombat::SweepWorld(Player->GetWorld(), From, FVector(To.X, To.Y, From.Z), FCollisionShape::MakeSphere(20.f), &Prey, Wall);
	};
	for (const double Angle : { 0.0, 35.0, -35.0, 65.0, -65.0 })
	{
		const FVector Spot = Center + Behind.RotateAngleAxis(Angle, FVector::UpVector) * Gap;
		if (IsFree(Spot) && StepTo(Spot))
		{
			URPGFrostSlowComponent::Apply(&Prey, Dazed, Dusk);
			Player->FaceTowards(Prey.GetActorLocation() - Player->GetActorLocation(), 0.5f);
			return true;
		}
	}
	return false;
}

bool URPGArtAssassin::StepAway(const FVector& Wanted)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	for (const double Angle : { 0.0, 40.0, -40.0, 80.0, -80.0 })
	{
		const FVector Direction = Wanted.RotateAngleAxis(Angle, FVector::UpVector);
		const float Distance = RPGMeleeCombat::FindClearWay(*Player, Direction, AwayDistance, true);
		if (Distance >= LeastStep && StepTo(Player->GetActorLocation() + Direction * Distance))
		{
			return true;
		}
	}
	return false;
}

bool URPGArtAssassin::StepBack()
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Left = RPGArt::GetFeet(*Player);
	if (!StepTo(Shade))
	{
		return false;
	}
	ShadeEnds = -1000.0;
	if (ShadesLeft > 0)
	{
		--ShadesLeft;
		Shade = Left;
		ShadeEnds = Now() + ShadeSeconds;
	}
	// Whoever followed stands where the knives are.
	FRPGSpellRow Burst = RPGArt::MakeRow(*this, ERPGSpellShape::Nova, ERPGElement::Void);
	Burst.Radius = ShadeRadius;
	Burst.Knockback = 260.f;
	const FRPGSpellCast Attack = RPGArt::MakeCast(*this, Burst, Number(TEXT("DoubleBlows"), 1.4f), ERPGBlowKind::Stab, ERPGBlowWeight::Medium);
	RPGSpellCombat::Nova(Attack, Player->GetWorld(), Left + FVector(0.0, 0.0, 80.0), Player->GetActorForwardVector());
	EnterShadow(0.4f);
	return true;
}

// ---------------------------------------------------------------------------------------------------------------------
// The shadow

void URPGArtAssassin::EnterShadow(float Share)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!bShadow)
	{
		RPGArt::Cue(*Player, TEXT("ShadowIn"));
	}
	ShadowEnds = FMath::Max(bShadow ? ShadowEnds : 0.0, Now() + Number(TEXT("ShadowSeconds"), 2.2f) * Share);
	NextPuff = 0.0;
	if (bShadow)
	{
		return;
	}
	bShadow = true;
	Player->Tags.AddUnique(Unseen);
	TMap<ERPGStat, float> Bonus;
	Bonus.Add(ERPGStat::MoveSpeed, ShadowSpeed);
	Player->GetStats()->SetModifiers(Modifier, Bonus);
	for (int32 Index = 0; Index < 3; ++Index)
	{
		Wisps.Add(RPGArt::Circle(*Player, ERPGFXSheet::Wisp, FRPGFXLook(ERPGElement::Void), 64.f, 34.f, 0.f, Index, 3));
	}
}

void URPGArtAssassin::LeaveShadow()
{
	ARPGMageCharacter* Player = GetPlayer();
	if (!bShadow || !Player)
	{
		return;
	}
	RPGArt::Cue(*Player, TEXT("ShadowOut"));
	bShadow = false;
	StepsLeft = 0;
	Player->Tags.Remove(Unseen);
	Player->GetStats()->SetModifiers(RPGArtAssassinTuning::Modifier, TMap<ERPGStat, float>());
	for (FRPGFXHandle& Wisp : Wisps)
	{
		RPGArt::EndCircle(*Player, Wisp);
	}
	Wisps.Reset();
}

void URPGArtAssassin::LeaveSmoke(const FVector& Ground)
{
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = Player->GetWorld();
	RPGMeleeFX::SmokePuff(World, Ground, 110.f, FRPGFXLook(ERPGElement::Void), 6);
	if (Has(TEXT("Plague")))
	{
		// At both ends of the way.
		FRPGSpellRow Cloud = RPGArt::MakeRow(*this, ERPGSpellShape::GroundArea, ERPGElement::Nature);
		Cloud.Radius = 165.f;
		Cloud.Duration = 2.5f;
		Cloud.TickInterval = 0.5f;
		Cloud.Count = 1;
		const FRPGSpellCast Attack = RPGArt::MakeCast(*this, Cloud, Number(TEXT("CloudBlows"), 0.07f), ERPGBlowKind::None, ERPGBlowWeight::Light);
		ARPGSpellGroundArea::Open(World, Attack, Ground, true);
		ARPGSpellGroundArea::Open(World, Attack, RPGArt::GetFeet(*Player), true);
	}
	if (Has(TEXT("Smoke")))
	{
		FRPGSpellRow Screen = RPGArt::MakeRow(*this, ERPGSpellShape::Shelter, ERPGElement::Void);
		Screen.Radius = 170.f;
		Screen.Duration = 2.f;
		Screen.TickInterval = 0.5f;
		Screen.Ward = 0.6f;
		ARPGSpellShelter::Open(World, RPGArt::MakeCast(*this, Screen, 0.f, ERPGBlowKind::None, ERPGBlowWeight::Light), Ground, true);
	}
}

void URPGArtAssassin::OnFilterHurt(const FRPGDamageInfo& Info, float& Amount)
{
	if (Info.SourceTeam != ERPGTeam::Enemy || Amount <= 0.f || !GetPlayer())
	{
		return;
	}
	if (Now() < StepEnds)
	{
		Amount = 0.f;
	}
	else if (bShadow)
	{
		Amount *= RPGArtAssassinTuning::ShadowHarm;
	}
}

void URPGArtAssassin::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Enemy)
	{
		LeaveShadow();
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Blows

void URPGArtAssassin::OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!bShadow || !Player || !RPGArt::IsRealBlow(*this, Info))
	{
		return;
	}
	if (Has(TEXT("Plague")))
	{
		FRPGDamageInfo Poison = Info;
		Poison.SourceId = GetRow().Id;
		Poison.Posture = 0.f;
		Poison.Blow = 0;
		URPGBurnComponent::Apply(&Victim, Poison, ERPGElement::Nature, RPGArt::GetBlow(*Player) * (Number(TEXT("PoisonBlows"), 0.8f) + 0.4f * Number(TEXT("Bleed"), 0.f)) * (1.f + Player->GetStats()->GetStat(ERPGStat::AfflictionPower)));
		if (Now() >= NextCut)
		{
			NextCut = Now() + CutInterval;
			ShadowEnds -= Number(TEXT("CutSeconds"), 0.45f);
		}
		return;
	}
	StabbedAt = Now();
	LeaveShadow();
	const bool bBehind = RPGArt::IsBehind(Victim, Player->GetActorLocation());
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, out of the shadow into the %s of %s"), bBehind ? TEXT("back") : TEXT("front"), *Victim.GetName());
	if (!bBehind || !RPGSpellCombat::IsTarget(&Victim))
	{
		return;
	}
	// After the blow itself has been dealt with.
	Player->GetWorld()->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, Weak = TWeakObjectPtr<AActor>(&Victim)]()
	{
		if (RPGSpellCombat::IsTarget(Weak.Get()) && GetPlayer() && GetPlayer()->GetHealth()->IsAlive())
		{
			Stab(*Weak.Get());
		}
	}));
}

void URPGArtAssassin::Stab(AActor& Victim)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = Player->GetWorld();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Victim);
	const bool bThroat = Number(TEXT("Throat"), 0.f) > 0.f && !RPGSpellCombat::IsHeavy(&Victim) && Health->GetHealthFraction() < Number(TEXT("Throat"), 0.f);
	FRPGSpellRow Knife = RPGArt::MakeRow(*this, ERPGSpellShape::Lunge, ERPGElement::Physical);
	Knife.Knockback = 160.f;
	FRPGSpellCast Attack = RPGArt::MakeCast(*this, Knife, bThroat ? Killing : Number(TEXT("Stab"), 3.f), ERPGBlowKind::Stab, ERPGBlowWeight::Finisher);
	Attack.Death = ERPGBlowDeath::Head;
	Attack.PostureScale *= Number(TEXT("Posture"), 1.5f);
	const FVector Center = Player->GetActorLocation();
	const FVector Place = Victim.GetActorLocation();
	const FVector Way = (Place - Center).GetSafeNormal2D();
	RPGArt::Cue(*Player, TEXT("FinisherDagger"));
	RPGMeleeFX::Cross(World, Place + FVector(0.0, 0.0, 30.0), Way, Attack.Look);
	RPGMeleeFX::Streak(World, Center, Place + Way * 90.f, 30.f, Attack.Look, ERPGBlowWeight::Finisher);
	if (const float Bleeds = Number(TEXT("Bleed"), 0.f); Bleeds > 0.f)
	{
		FRPGDamageInfo Wound;
		Wound.SourceTeam = ERPGTeam::Player;
		Wound.SourceId = GetRow().Id;
		Wound.Instigator = Player;
		Wound.HitLocation = Place;
		URPGBurnComponent::Apply(&Victim, Wound, ERPGElement::Physical, RPGArt::GetBlow(*Player) * Bleeds * (1.f + Attack.AfflictionPower));
	}
	StabbedAt = Now();
	RPGSpellCombat::Hit(Attack, &Victim, RPGSpellCombat::HitPoint(Center, Victim), RPGSpellCombat::MakeKnockback(Center, Victim, Knife.Knockback, Way));
	RPGMeleeCombat::Feel(World, ERPGBlowWeight::Finisher);
}

void URPGArtAssassin::OnKill(const FRPGEnemyKilledEvent& Event)
{
	using namespace RPGArtAssassinTuning;
	if (!GetPlayer() || Event.KillingBlow.Instigator.Get() != GetPlayer() || (!bShadow && Now() - StabbedAt > StabCounts))
	{
		return;
	}
	StabbedAt = -1000.0;
	GetPlayer()->GetStats()->RestoreMana(GetPlayer()->GetStats()->GetMaxMana() * Number(TEXT("KillPool"), 0.f));
	if (Number(TEXT("Throat"), 0.f) > 0.f)
	{
		GetHost()->Hasten(GetCooldown());
		StepsLeft = 0;
		EnterShadow(0.8f);
		return;
	}
	GetHost()->Hasten(Number(TEXT("KillSeconds"), 2.5f));
}

void URPGArtAssassin::Tick(float DeltaTime)
{
	using namespace RPGArtAssassinTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const double Time = Now();
	if (bShadow && (Time >= ShadowEnds || RPGArt::IsFallen(*Player)))
	{
		LeaveShadow();
	}
	if (RPGArt::IsFallen(*Player))
	{
		ShadeEnds = -1000.0;
	}
	if (Time >= NextPuff && (bShadow || Time < ShadeEnds))
	{
		NextPuff = Time + PuffInterval;
		if (bShadow)
		{
			RPGMeleeFX::SmokePuff(Player->GetWorld(), RPGArt::GetFeet(*Player), 55.f, FRPGFXLook(ERPGElement::Void), 2);
		}
		if (Time < ShadeEnds)
		{
			RPGMeleeFX::SmokePuff(Player->GetWorld(), Shade, 60.f, FRPGFXLook(ERPGElement::Void), 2);
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// For others

void URPGArtAssassin::Describe(FRPGArtView& View) const
{
	if (!GetPlayer())
	{
		return;
	}
	const bool bShade = Has(TEXT("Double")) && Now() < ShadeEnds;
	View.Charge = bShadow ? FMath::Clamp(static_cast<float>(ShadowEnds - Now()) / FMath::Max(0.1f, Number(TEXT("ShadowSeconds"), 2.2f)), 0.f, 1.f) : -1.f;
	View.bPrimed = bShadow;
	View.Words = bShade ? FString(TEXT("Back to the shade")) : bShadow && Has(TEXT("Plague")) ? FString(TEXT("Cut them")) : bShadow ? FString(TEXT("Find the back")) : FString();
}

float URPGArtAssassin::GetBotHold(const FRPGArtMoment& Moment) const
{
	if (Has(TEXT("Double")) && Now() < ShadeEnds)
	{
		// Out again when something comes.
		return !bShadow && Moment.BlowFalls < 0.4f ? 0.05f : -1.f;
	}
	return !bShadow && Moment.Prey && Moment.Distance < 560.f && (Moment.BlowFalls < 0.35f || Moment.bBroken || Moment.BlowFalls > 100.f) ? 0.05f : -1.f;
}
