// The part of URPGOathComponent that changes blows and adds new ones.

#include "Oaths/RPGOathComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Crafting/RPGWandFX.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellProjectile.h"
#include "Oaths/RPGOathBlade.h"
#include "Player/RPGMageCharacter.h"

namespace RPGOathBlows
{
	/** A blow comes after a pause when nothing was struck for its cooldown and this many seconds. */
	constexpr double PauseSeconds = 1.5;

	// Fervour
	constexpr float FirstStepSize = 1.2f;
	constexpr float FirstStepArc = 30.f;
	constexpr float SecondBlowDelay = 0.2f;
	constexpr float SecondBlowPower = 0.5f;

	// Powers of the third step
	constexpr float GroundDelay = 0.1f;
	constexpr float GroundAhead = 190.f;
	constexpr float GroundRadius = 165.f;
	constexpr float GroundPower = 0.55f;
	constexpr double FallInterval = 0.9;
	constexpr double FallRange = 1300.0;
	constexpr float FallRadius = 150.f;
	constexpr float FallPower = 0.9f;
	/** Wider for each wound whose blood came back. */
	constexpr float SizePerBlood = 0.045f;
	constexpr float BleedPower = 0.6f;
	constexpr int32 GhostBladeCount = 3;
	constexpr float GhostBladePower = 0.22f;
	constexpr float AcrossReach = 1150.f;
	constexpr float AcrossArc = 210.f;
	constexpr float AcrossPower = 1.2f;
	constexpr float AcrossDelay = 0.08f;
	constexpr double SafeSeconds = 4.0;

	// Honours
	constexpr float GhostDelay = 0.34f;
	constexpr float GhostPower = 0.6f;
	constexpr int32 GhostEvery = 3;
	constexpr int32 TwiceEvery = 4;
	constexpr float TwiceDelay = 0.13f;
	constexpr float HuntDelay = 0.22f;
	constexpr float HuntPower = 0.8f;
	constexpr int32 RingEvery = 3;
	constexpr float RingRadius = 130.f;
	constexpr float RingWave = 2.8f;
	constexpr float RingPower = 0.6f;
	constexpr float ThickBloodSize = 1.3f;
	constexpr float StreakSize = 0.08f;
	constexpr int32 MaxStreak = 7;
	constexpr double AncestorInterval = 8.0;
	constexpr float AncestorDelay = 0.3f;
	constexpr float AncestorRange = 520.f;

	// Shames
	constexpr float HeavyArms = 0.8f;
	constexpr float Sulking = 0.8f;
	constexpr double SulkSeconds = 3.0;

	/** All of it together. */
	constexpr float MaxSize = 2.2f;
	/** Share of the turns of a whirl that count as one blow. */
	constexpr float WhirlShare = 0.35f;

	float CountTurns(const FRPGSpellRow& Row)
	{
		return Row.Shape == ERPGSpellShape::Whirl ? FMath::Max(1.f, Row.Duration / FMath::Max(0.05f, Row.TickInterval)) : 1.f;
	}

	/** Wider, but not further away: the way of a leap and of a thrown sword stays as it is. */
	void Widen(FRPGSpellRow& Row, float Scale)
	{
		Row.Radius *= Scale;
		if (Row.Shape == ERPGSpellShape::Swing || Row.Shape == ERPGSpellShape::Guard)
		{
			Row.Range *= Scale;
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// The attack itself

void URPGOathComponent::ShapeBlow(FRPGSpellCast& Spell)
{
	using namespace RPGOathBlows;
	Blow = FBlow();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = Data ? Data->FindItem(Spell.WandId) : nullptr;
	if (!Weapon || !RPGWandCraft::HasOaths(*Data, Weapon->Wand.Family))
	{
		return;
	}

	const double Time = Now();
	FBlade& Blade = Blades.FindOrAdd(Weapon->Id);
	const bool bPaused = Time > Blade.PauseAt;
	Blade.Streak = bPaused ? 0 : Blade.Streak + 1;
	Blade.LastBlow = Time;
	Blade.PauseAt = Time + Spell.Row.Cooldown + PauseSeconds;
	++Blade.Blows;

	const FRPGItemRow* Sworn = GetSworn();
	const FRPGOathRow* Oath = GetSwornOath();
	Blow.bSworn = Sworn && Sworn->Id == Weapon->Id;
	const int32 Step = Blow.bSworn && IsKeeping() ? GetStep() : 0;
	const bool bPower = Step == 3;
	const auto HasPower = [bPower, Oath](ERPGOathRule Rule) { return bPower && Oath->Rule == Rule; };
	const URPGHealthComponent* Health = GetPlayer()->GetHealth();

	// Size
	float Size = Step > 0 ? FirstStepSize : 1.f;
	Spell.Row.Arc = Step > 0 ? FMath::Min(360.f, Spell.Row.Arc + FirstStepArc) : Spell.Row.Arc;
	const bool bThickBlood = HasHonour(Weapon, ERPGOathRule::NoHealing) && Health->GetHealthFraction() < 0.5f;
	Size *= bThickBlood ? ThickBloodSize : 1.f;
	Size *= HasRedeemed(Weapon, ERPGOathRule::NoRest) ? 1.f + StreakSize * FMath::Min(Blade.Streak, MaxStreak) : 1.f;
	if (HasPower(ERPGOathRule::NoHealing))
	{
		Size *= 1.f + SizePerBlood * Blood;
		Blood = 0;
	}
	Widen(Spell.Row, FMath::Min(Size, MaxSize));

	// Wounds that bleed
	if (bThickBlood || HasPower(ERPGOathRule::NoHealing))
	{
		Spell.Row.Infusions.AddUnique(ERPGElement::Physical);
		Spell.AfflictionPower += BleedPower;
	}

	// Flaws
	if (bPaused && HasShame(Weapon, ERPGOathRule::NoRest))
	{
		Spell.SpellPower *= HeavyArms;
	}
	if (HasShame(Weapon, ERPGOathRule::TrueAim))
	{
		// Until something has been hit again
		if (Time - LastHit > SulkSeconds)
		{
			Spell.SpellPower *= Sulking;
		}
	}
	if (HasShame(Weapon, ERPGOathRule::NoHealing))
	{
		Spell.Row.LifeSteal *= GetHealingScale();
	}

	// The blow after a while without a wound
	const bool bSafe = Time - SafeSince >= SafeSeconds;
	const bool bUntouched = bSafe && HasHonour(Weapon, ERPGOathRule::ThreeWounds);
	Blow.bAcross = bSafe && HasPower(ERPGOathRule::ThreeWounds);
	if (bUntouched)
	{
		Spell.CritChance = 1.f;
	}
	if (bUntouched || Blow.bAcross)
	{
		SafeSince = Time;
		bSafeShown = false;
	}

	// What comes on top of it
	const ARPGEnemyCharacter* Prey = Strongest.Get();
	const double PreyDistance = Prey && Prey->IsEnemyAlive()
		? FVector::Dist2D(Prey->GetActorLocation(), GetOwner()->GetActorLocation()) - Prey->GetSimpleCollisionRadius() : UE_BIG_NUMBER;
	const bool bTravels = Spell.Row.Shape == ERPGSpellShape::Projectile || Spell.Row.Shape == ERPGSpellShape::Leap;
	const double HuntReach = bTravels ? Spell.Row.Range : FMath::Max(Spell.Row.Range, Spell.Row.Radius) + 130.0;
	Blow.bSecond = Step >= 2;
	Blow.bTwice = HasHonour(Weapon, ERPGOathRule::NoRest) && Blade.Blows % TwiceEvery == 0;
	Blow.bHunts = HasHonour(Weapon, ERPGOathRule::StrongestFirst) && PreyDistance < HuntReach;
	Blow.bGhost = HasPower(ERPGOathRule::TrueAim) || (HasHonour(Weapon, ERPGOathRule::TrueAim) && Blade.Blows % GhostEvery == 0);
	Blow.bRing = HasHonour(Weapon, ERPGOathRule::NoRetreat) && Blade.Blows % RingEvery == 0;
	Blow.bGround = HasPower(ERPGOathRule::NoRetreat);
	Blow.bFallingBlade = HasPower(ERPGOathRule::StrongestFirst) && Time >= FallReady && PreyDistance < FallRange;
	Blow.bGhostBlades = HasPower(ERPGOathRule::NoRest);
	Blow.bAncestor = HasRedeemed(Weapon, ERPGOathRule::TrueAim) && Time >= AncestorReady && Weapon->Wand.IsMerged();

	// The second colour of the blade is that of the oath.
	if (Step > 0)
	{
		const FRPGFXLook Look = MakeLook(*Oath);
		if (Look.Element != Spell.Look.Element)
		{
			Spell.Look.Second = Look.Element;
		}
		else
		{
			Spell.Look.Tint = Look.Tint;
		}
	}
	else if (bThickBlood && !Spell.Look.IsFused())
	{
		Spell.Look.Second = ERPGElement::Physical;
	}
}

void URPGOathComponent::FollowBlow(const FRPGSpellCast& Spell)
{
	using namespace RPGOathBlows;
	// One blow sets these off, and the next one decides anew.
	const FBlow Extra = Blow;
	Blow = FBlow();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = Data ? Data->FindItem(Spell.WandId) : nullptr;
	if (!Weapon)
	{
		return;
	}
	const FRPGSpellCast Plain = Strip(Spell);
	const float Weight = GetWeight(Spell.Row);
	const auto MakeOwn = [this, &Spell, Weapon](const FRPGOathRow& Oath, float Damage, float Radius, float Knockback)
	{
		FRPGSpellCast Own = MakeBlow(Oath, Weapon->Id, Damage, Knockback);
		Own.SpellPower = Spell.SpellPower;
		Own.CritChance = Spell.CritChance;
		Own.Row.Radius = Radius;
		return Own;
	};
	const auto MakeGhost = [](FEcho& Echo, FName LookId, const FRPGOathRow& Oath)
	{
		Echo.GhostLook = LookId;
		Echo.GhostColor = Oath.Color;
		Echo.Spell.Look = MakeLook(Oath);
		Echo.Spell.Row.Color = Oath.Color * 4.f;
	};

	if (Extra.bSecond)
	{
		AddEcho(Plain, EEcho::Same, SecondBlowDelay, SecondBlowPower);
	}
	if (Extra.bTwice)
	{
		AddEcho(Plain, EEcho::Same, TwiceDelay, 1.f);
	}
	if (const FRPGOathRow* Oath = Extra.bHunts ? FindOath(ERPGOathRule::StrongestFirst) : nullptr)
	{
		FEcho& Echo = AddEcho(Plain, EEcho::Same, HuntDelay, HuntPower);
		Echo.Target = Strongest.Get();
		Echo.Spell.Look = MakeLook(*Oath);
		Echo.Spell.Row.Color = Oath->Color * 4.f;
	}
	if (const FRPGOathRow* Oath = Extra.bGhost ? FindOath(ERPGOathRule::TrueAim) : nullptr)
	{
		MakeGhost(AddEcho(Plain, EEcho::Same, GhostDelay, GhostPower), Weapon->GetLookId(), *Oath);
	}
	if (const FRPGOathRow* Oath = FindOath(ERPGOathRule::NoRetreat))
	{
		if (Extra.bRing)
		{
			FRPGSpellCast Ring = MakeOwn(*Oath, Weight * RingPower, RingRadius, 900.f);
			Ring.Row.Wave = RingWave;
			AddEcho(Ring, EEcho::Ring, 0.05f, 1.f);
		}
		if (Extra.bGround)
		{
			FRPGSpellCast Ground = MakeOwn(*Oath, Weight * GroundPower, GroundRadius, 600.f);
			Ground.Row.Wave = 1.5f;
			AddEcho(Ground, EEcho::Ground, GroundDelay, 1.f);
		}
	}
	const ARPGEnemyCharacter* Prey = Strongest.Get();
	if (const FRPGOathRow* Oath = Extra.bFallingBlade && Prey ? FindOath(ERPGOathRule::StrongestFirst) : nullptr)
	{
		FallReady = Now() + FallInterval;
		ARPGOathBlade::Fall(GetWorld(), MakeOwn(*Oath, Weight * FallPower, FallRadius, 350.f), { Weapon->GetLookId(), Oath->Color }, *Prey);
	}
	if (const FRPGOathRow* Oath = Extra.bAcross ? FindOath(ERPGOathRule::ThreeWounds) : nullptr)
	{
		FRPGSpellCast Across = MakeOwn(*Oath, Weight * AcrossPower, AcrossReach, 700.f);
		Across.Row.Range = AcrossReach;
		Across.Row.Arc = AcrossArc;
		MakeGhost(AddEcho(Across, EEcho::Across, AcrossDelay, 1.f), Weapon->GetLookId(), *Oath);
	}
	if (const FRPGOathRow* Oath = Extra.bGhostBlades ? FindOath(ERPGOathRule::NoRest) : nullptr)
	{
		KeepGhostBlades(MakeOwn(*Oath, Weight * GhostBladePower, 60.f, 240.f), FMath::Clamp(Spell.Row.Cooldown + 1.f, 1.7f, 4.5f));
	}
	if (const FRPGOathRow* Oath = Extra.bAncestor ? FindOath(ERPGOathRule::TrueAim) : nullptr)
	{
		// Both parents in turns, with the attack that leads their own.
		const FRPGItemRow* Parent = Data->FindItem(Weapon->Wand.Parents[NextAncestor++ % 2]);
		const TArray<FName> Attacks = Parent ? RPGSpellFusion::RankIngredients(*Data, Parent->Wand.SpellId) : TArray<FName>();
		const FRPGSpellRow* Attack = Attacks.IsEmpty() ? nullptr : Data->FindSpell(Attacks[0]);
		if (Attack)
		{
			AncestorReady = Now() + AncestorInterval;
			FRPGSpellCast Gift = Plain;
			Gift.Row = *Attack;
			MakeGhost(AddEcho(Gift, EEcho::Loose, AncestorDelay, 1.f), Parent->GetLookId(), *Oath);
			Echoes.Last().Spell.Look = RPGWandFX::MakeLook(*Attack);
			Echoes.Last().Spell.Row.Color = Attack->Color;
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// What comes on top of it

float URPGOathComponent::GetWeight(const FRPGSpellRow& Row)
{
	const float Turns = RPGOathBlows::CountTurns(Row);
	return Row.Damage * (Turns > 1.f ? FMath::Max(1.f, Turns * RPGOathBlows::WhirlShare) : 1.f);
}

float URPGOathComponent::GetSwornWeight() const
{
	const FRPGItemRow* Sworn = GetSworn();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGSpellRow* Attack = Sworn && Data ? Data->FindSpell(Sworn->Wand.SpellId) : nullptr;
	return Attack ? GetWeight(*Attack) : 30.f;
}

FRPGSpellCast URPGOathComponent::Strip(const FRPGSpellCast& Spell) const
{
	FRPGSpellCast Plain = Spell;
	Plain.Payloads.Reset();
	Plain.Row.Payloads.Reset();
	// Echoes and aftershocks belong to the attack itself.
	Plain.Row.Twist = ERPGSpellTwist::None;
	Plain.bSplits = false;
	return Plain;
}

FRPGSpellCast URPGOathComponent::MakeBlow(const FRPGOathRow& Oath, FName WeaponId, float Damage, float Knockback) const
{
	const URPGStatsComponent* Stats = GetPlayer()->GetStats();
	FRPGSpellCast Spell;
	Spell.Row.Shape = ERPGSpellShape::Slam;
	Spell.Row.Element = ERPGElement::Physical;
	Spell.Row.Damage = Damage;
	Spell.Row.Knockback = Knockback;
	Spell.Row.Radius = 150.f;
	Spell.Row.Color = Oath.Color * 4.f;
	Spell.Look = MakeLook(Oath);
	Spell.WandId = WeaponId;
	Spell.Caster = GetOwner();
	Spell.SpellPower = FMath::Max(0.f, Stats->GetStat(ERPGStat::SpellPower));
	Spell.CritChance = FMath::Clamp(Stats->GetStat(ERPGStat::CritChance), 0.f, 1.f);
	Spell.CritDamage = FMath::Max(1.f, Stats->GetStat(ERPGStat::CritDamage));
	Spell.AfflictionPower = Stats->GetStat(ERPGStat::AfflictionPower);
	return Spell;
}

URPGOathComponent::FEcho& URPGOathComponent::AddEcho(const FRPGSpellCast& Spell, EEcho Kind, float Delay, float Power)
{
	FEcho& Echo = Echoes.AddDefaulted_GetRef();
	Echo.Spell = Spell;
	Echo.Kind = Kind;
	Echo.Delay = Delay;
	Echo.Power = Power;
	return Echo;
}

void URPGOathComponent::TickEchoes(float DeltaTime)
{
	// In the air the body has other things to do. Everything that was added to a leap waits for the ground.
	if (Echoes.IsEmpty() || GetPlayer()->GetCharacterMovement()->MovementMode == MOVE_None)
	{
		return;
	}
	TArray<FEcho> Due;
	for (int32 Index = 0; Index < Echoes.Num();)
	{
		Echoes[Index].Delay -= DeltaTime;
		if (Echoes[Index].Delay <= 0.f)
		{
			Due.Add(Echoes[Index]);
			Echoes.RemoveAt(Index);
		}
		else
		{
			++Index;
		}
	}
	// Taken out first: a blow can end everything, the player's life included.
	for (const FEcho& Echo : Due)
	{
		if (GetPlayer()->GetHealth()->IsAlive())
		{
			Strike(Echo);
		}
	}
}

void URPGOathComponent::Strike(const FEcho& Echo)
{
	using namespace RPGOathBlows;
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = GetWorld();
	FRPGSpellCast Spell = Echo.Spell;
	FRPGSpellRow& Row = Spell.Row;
	const FVector Center = Player->GetActorLocation();
	const bool bSwing = Row.Shape == ERPGSpellShape::Swing;
	const bool bWhirl = Row.Shape == ERPGSpellShape::Whirl;

	AActor* Prey = Echo.Target.Get();
	FVector Direction = RPGMeleeCombat::AssistAim(*Player, FMath::Max(Row.Range, Row.Radius));
	if (RPGSpellCombat::IsTarget(Prey))
	{
		const FVector Towards = (Prey->GetActorLocation() - Center).GetSafeNormal2D();
		Direction = Towards.IsNearlyZero() ? Direction : Towards;
	}
	RPGSpellCombat::RememberLook(Spell, World);
	const FRPGGhostLook Ghost = { Echo.GhostLook, Echo.GhostColor };
	bBackhand = !bBackhand;

	switch (Echo.Kind)
	{
	case EEcho::Ring:
		RPGMeleeCombat::Slam(Spell, World, Center, Direction, Echo.Power);
		return;
	case EEcho::Ground:
		RPGMeleeCombat::Slam(Spell, World, Center + Direction * RPGMeleeCombat::FindClearWay(*Player, Direction, GroundAhead, false), Direction, Echo.Power);
		return;
	case EEcho::Across:
	{
		ARPGOathBlade::Sweep(World, Center, Direction, Row.Range * 0.45f, Row.Arc, bBackhand, Ghost);
		// Two edges, one far out and one close by, so that the picture fills the whole way.
		FRPGSpellCast Inner = Spell;
		Inner.Row.Range *= 0.5f;
		Inner.Row.Damage = 0.f;
		RPGMeleeCombat::Cut(Inner, World, Center, Direction, Row.Arc, bBackhand, 1.f);
		const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Spell, World, Center, Direction, Row.Arc, bBackhand, Echo.Power);
		URPGEventSubsystem::PlayCue(this, TEXT("KnightSwing"));
		if (Result.Hits > 0)
		{
			RPGMeleeCombat::HitStop(World, 0.08f);
		}
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Shake(0.8f);
			FX->FlashLight(Center + FVector(0.f, 0.f, 120.f), Row.Color, 220.f, 1400.f, 0.3f);
		}
		return;
	}
	case EEcho::Loose:
	{
		const AActor* Aimed = RPGMeleeCombat::FindAimed(*Player, AncestorRange);
		const FVector Place = Aimed ? Aimed->GetActorLocation() : Center + Direction * 180.f;
		ARPGOathBlade::Sweep(World, Place - Direction * 70.f, Direction, 210.f, 300.f, bBackhand, Ghost);
		RPGSpellCombat::CastAt(Spell, World, Place, Direction, nullptr, 6);
		return;
	}
	default:
		break;
	}

	// The same attack again, by the hand or by a ghost that stands where the player is.
	if (!Echo.GhostLook.IsNone())
	{
		ARPGOathBlade::Sweep(World, Center, Direction, bSwing ? Row.Range : FMath::Max(200.f, Row.Radius), bWhirl ? 340.f : bSwing ? Row.Arc : 150.f, bBackhand, Ghost);
	}
	switch (Row.Shape)
	{
	case ERPGSpellShape::Swing:
	case ERPGSpellShape::Whirl:
	{
		// A whole whirl again would never end. One turn with the weight of several says the same.
		Row.Range = bWhirl ? Row.Radius : Row.Range;
		const float Power = Echo.Power * (bWhirl ? FMath::Max(1.f, CountTurns(Row) * WhirlShare) : 1.f);
		URPGEventSubsystem::PlayCue(this, TEXT("KnightSwing"));
		const RPGMeleeCombat::FCut Result = RPGMeleeCombat::Cut(Spell, World, Center, Direction, bWhirl ? 360.f : Row.Arc, bBackhand, Power);
		if (Result.Hits > 0)
		{
			RPGMeleeCombat::HitStop(World, 0.02f);
		}
		break;
	}
	case ERPGSpellShape::Slam:
		RPGMeleeCombat::Slam(Spell, World, Center + Direction * RPGMeleeCombat::FindClearWay(*Player, Direction, Row.Range, false), Direction, Echo.Power);
		break;
	case ERPGSpellShape::Leap:
		// Already there.
		RPGMeleeCombat::Slam(Spell, World, Center, Direction, Echo.Power);
		break;
	case ERPGSpellShape::Projectile:
		Row.Damage *= Echo.Power;
		ARPGSpellProjectile::Launch(World, Spell, Center + FVector(0.f, 0.f, 10.f), Direction, nullptr, true);
		break;
	default:
		Row.Damage *= Echo.Power;
		RPGSpellCombat::CastAt(Spell, World, Center + Direction * 100.f, Direction, nullptr, 6);
		break;
	}
}

void URPGOathComponent::KeepGhostBlades(const FRPGSpellCast& Spell, float Seconds)
{
	using namespace RPGOathBlows;
	const FRPGItemRow* Sworn = GetSworn();
	const FRPGOathRow* Oath = FindOath(ERPGOathRule::NoRest);
	if (!Sworn || !Oath)
	{
		return;
	}
	GhostBlades.RemoveAll([](const TWeakObjectPtr<ARPGOathBlade>& Blade) { return !Blade.IsValid(); });
	if (GhostBlades.IsEmpty())
	{
		for (int32 Index = 0; Index < GhostBladeCount; ++Index)
		{
			GhostBlades.Add(ARPGOathBlade::Orbit(Spell, { Sworn->GetLookId(), Oath->Color }, *GetOwner(), Index, GhostBladeCount));
		}
	}
	for (const TWeakObjectPtr<ARPGOathBlade>& Blade : GhostBlades)
	{
		if (ARPGOathBlade* Living = Blade.Get())
		{
			Living->Keep(Spell, Seconds);
		}
	}
}
