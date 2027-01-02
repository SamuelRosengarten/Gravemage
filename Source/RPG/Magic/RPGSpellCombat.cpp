#include "Magic/RPGSpellCombat.h"

#include "Core/RPGTerrain.h"
#include "HAL/IConsoleManager.h"

#include "CollisionQueryParams.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGBurnComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/HitResult.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "FX/RPGFXBlades.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellGroundArea.h"
#include "Magic/RPGSpellProjectile.h"
#include "Magic/RPGSpellShield.h"
#include "Player/RPGClassComponent.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGSpellCombat
{
	/** Tall enough that a projectile at chest height hits small and floating enemies alike. */
	constexpr float QueryHalfHeight = 220.f;
	static TAutoConsoleVariable<int32> CVarSteady(TEXT("rpg.Steady"), 0, TEXT("1: no critical hits, every hit is as strong as they are on average. For measuring"));

	constexpr float HeavyHealthThreshold = 400.f;
	constexpr float DefaultSlowDuration = 1.6f;
	constexpr float CriticalKnockbackScale = 1.35f;

	/** Side effects of the elements in a fused spell. Damage is relative to the hit. */
	constexpr float BurnDamage = 0.3f;
	constexpr float PoisonDamage = 0.45f;
	constexpr float BleedDamage = 0.35f;
	constexpr float ArcDamage = 0.35f;
	constexpr float ArcReach = 380.f;
	constexpr float VoidPull = 0.55f;
	constexpr float ThermalShockScale = 1.6f;
	constexpr float HemorrhageScale = 1.5f;
	/** Below this share of their life, the executioner takes the rest. Bosses are only hit harder. */
	constexpr float ExecutionerLife = 0.2f;
	constexpr float ExecutionerScale = 1.6f;
	/** How far behind a victim one has to stand: the cosine between its back and the attacker. */
	constexpr float BehindDot = 0.3f;

	constexpr float ChainFalloff = 0.9f;
	/** Weaker, because one enemy may take every leap. */
	constexpr float ReturningFalloff = 0.75f;
	constexpr float SuperconductGrowth = 1.1f;
	constexpr int32 MaxChainPayloads = 4;

	constexpr float BudgetSize = 40.f;
	constexpr float BudgetPerSecond = 45.f;
	/** Payload projectiles fly at the height of the mage's own. */
	constexpr float ShardHeight = 80.f;
	constexpr float MaxShardRadius = 115.f;
	constexpr float MaxShardRange = 650.f;
	/** Rings of shards share their strength: no single one deals more than about this much. */
	constexpr float ShardDamage = 20.f;
	constexpr float FurrowShardDamage = 36.f;
	constexpr float MaxFurrowRadius = 130.f;
	/** What a stream deals in one flash when it is released by something else, in ticks. */
	constexpr float StreamFlashTicks = 5.f;
	constexpr float PayloadNovaScale = 0.75f;

	bool IsTarget(const AActor* Actor)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Actor);
		return Health && Health->IsAlive() && Health->Team != ERPGTeam::Player;
	}

	bool IsHeavy(const AActor* Actor)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Actor);
		// Straw men live for ever, but everything works on them.
		static const FName Straw(TEXT("Straw"));
		return Health && Health->GetMaxHealth() >= HeavyHealthThreshold && !Actor->ActorHasTag(Straw);
	}

	static FCollisionShape MakeQueryShape(float Radius)
	{
		return FCollisionShape::MakeCapsule(Radius, Radius + QueryHalfHeight);
	}

	FTargets FindTargets(const UWorld* World, const FVector& Center, float Radius)
	{
		FTargets Targets;
		if (!World)
		{
			return Targets;
		}

		TArray<FOverlapResult> Overlaps;
		World->OverlapMultiByObjectType(Overlaps, Center, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), MakeQueryShape(Radius));
		for (const FOverlapResult& Overlap : Overlaps)
		{
			AActor* Actor = Overlap.GetActor();
			if (IsTarget(Actor))
			{
				Targets.AddUnique(Actor);
			}
		}
		return Targets;
	}

	FTargets FindTargetsOnLine(const UWorld* World, const FVector& Start, const FVector& End, float Radius)
	{
		FTargets Targets;
		if (!World)
		{
			return Targets;
		}

		TArray<FHitResult> Hits;
		World->SweepMultiByObjectType(Hits, Start, End, FQuat::Identity, FCollisionObjectQueryParams(ECC_Pawn), MakeQueryShape(Radius));
		Hits.Sort([](const FHitResult& A, const FHitResult& B) { return A.Time < B.Time; });
		for (const FHitResult& HitResult : Hits)
		{
			AActor* Actor = HitResult.GetActor();
			if (IsTarget(Actor))
			{
				Targets.AddUnique(Actor);
			}
		}
		return Targets;
	}

	bool SweepWorld(const UWorld* World, const FVector& Start, const FVector& End, const FCollisionShape& Shape, const AActor* Ignored, FHitResult& OutHit)
	{
		if (!World)
		{
			return false;
		}

		FCollisionResponseParams Response(ECR_Block);
		Response.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		Response.CollisionResponse.SetResponse(ECC_PhysicsBody, ECR_Ignore);
		Response.CollisionResponse.SetResponse(ECC_RPGProjectile, ECR_Ignore);
		Response.CollisionResponse.SetResponse(ECC_RPGPickup, ECR_Ignore);

		const FCollisionQueryParams Params(FName(TEXT("RPGSpellWorld")), false, Ignored);
		return World->SweepSingleByChannel(OutHit, Start, End, FQuat::Identity, ECC_WorldStatic, Shape, Params, Response);
	}

	FVector MakeKnockback(const FVector& Center, const AActor& Victim, float Strength, const FVector& Fallback)
	{
		FVector Away = Victim.GetActorLocation() - Center;
		Away.Z = 0.0;
		// A direct hit has almost no offset, so it is thrown along the spell's direction.
		const FVector Direction = Away.SizeSquared() > FMath::Square(45.0) ? Away.GetSafeNormal() : Fallback.GetSafeNormal2D();
		const float Lift = Strength > 0.f ? 0.32f : 0.f;
		return (Direction + FVector(0.f, 0.f, Lift)) * Strength;
	}

	FVector HitPoint(const FVector& Source, const AActor& Victim)
	{
		const FVector Center = Victim.GetActorLocation();
		return Center + (Source - Center).GetSafeNormal2D() * Victim.GetSimpleCollisionRadius() * 0.8;
	}

	/** What one hit wears off a posture. Ordinary enemies have about 60, bosses several hundred. */
	static float GetPostureOf(ERPGBlowWeight Weight)
	{
		switch (Weight)
		{
		case ERPGBlowWeight::Light: return 9.f;
		case ERPGBlowWeight::Medium: return 18.f;
		case ERPGBlowWeight::Heavy: return 30.f;
		default: return 42.f;
		}
	}

	/** How much more a blow does because of the state that the victim is in, and from where it comes. */
	static float GetOpening(const FRPGSpellCast& Spell, const AActor& Victim, const URPGHealthComponent& Health)
	{
		const float Life = Health.GetHealthFraction();
		float Scale = (1.f + FMath::Max(0.f, Spell.Row.Execute) * (1.f - Life)) * (Life > 0.999f ? Spell.OpeningScale : 1.f);
		if (const AActor* Attacker = Spell.Row.BackStab > 0.f ? Spell.Caster.Get() : nullptr)
		{
			const FVector Way = (Victim.GetActorLocation() - Attacker->GetActorLocation()).GetSafeNormal2D();
			Scale *= FVector::DotProduct(Way, Victim.GetActorForwardVector()) > BehindDot ? 1.f + Spell.Row.BackStab : 1.f;
		}
		switch (Spell.Row.Twist)
		{
		case ERPGSpellTwist::Hemorrhage: return Scale * (URPGBurnComponent::IsAiling(&Victim) ? HemorrhageScale : 1.f);
		case ERPGSpellTwist::Executioner: return Scale * (Life < ExecutionerLife ? ExecutionerScale : 1.f);
		default: return Scale;
		}
	}

	/** For the log of a test: what became of somebody a moment after the blow. */
	static void TraceHit(const FRPGSpellCast& Spell, AActor& Victim, const FRPGDamageInfo& Info, float Applied)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(&Victim);
		const FString Who = FString::Printf(TEXT("%s (%.0f health)"), *Victim.GetName(), Health ? Health->GetMaxHealth() : 0.f);
		UE_LOG(LogRPG, Display, TEXT("Combat: %s %s hits %s for %.0f%s, push %.0f%s"), *RPGCombatTrace::Name(Spell.Weight), *RPGCombatTrace::Name(Spell.Kind), *Who,
			Applied, Info.bCritical ? TEXT(", critical") : TEXT(""), Info.Knockback.Size2D(), Health && Health->IsAlive() ? TEXT("") : TEXT(", dead"));
		if (!Health || !Health->IsAlive())
		{
			return;
		}
		FTimerHandle Handle;
		Victim.GetWorldTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakVictim = TWeakObjectPtr<AActor>(&Victim), Who, Ground = Victim.GetActorLocation()]()
		{
			if (const AActor* Living = WeakVictim.Get())
			{
				UE_LOG(LogRPG, Display, TEXT("Combat: %s was moved %.0f cm, %.0f cm off the ground"), *Who, FVector::Dist2D(Living->GetActorLocation(), Ground),
					FMath::Max(0.0, Living->GetActorLocation().Z - Ground.Z));
			}
		}), 0.16f, false);
	}

	float Hit(const FRPGSpellCast& Spell, AActor* Victim, const FVector& HitLocation, const FVector& Knockback, float DamageScale)
	{
		if (!IsTarget(Victim))
		{
			return 0.f;
		}

		// A measurement takes what critical hits are worth on average.
		const bool bSteady = CVarSteady.GetValueOnGameThread() > 0;
		const bool bCritical = !bSteady && FMath::FRand() < Spell.CritChance;
		const bool bShocked = Spell.Row.Twist == ERPGSpellTwist::ThermalShock && URPGFrostSlowComponent::IsSlowed(Victim);

		const float Opening = GetOpening(Spell, *Victim, *URPGHealthComponent::Find(Victim));

		FRPGDamageInfo Info;
		Info.Amount = Spell.Row.Damage * Spell.SpellPower * DamageScale * Opening * (bCritical ? Spell.CritDamage : bSteady ? 1.f + FMath::Clamp(Spell.CritChance, 0.f, 1.f) * (Spell.CritDamage - 1.f) : 1.f) * (bShocked ? ThermalShockScale : 1.f);
		Info.Element = Spell.Row.Element;
		Info.SourceTeam = ERPGTeam::Player;
		Info.bCritical = bCritical;
		Info.SourceId = Spell.WandId;
		Info.Blow = Spell.BlowIndex;
		if (Spell.Kind != ERPGBlowKind::None)
		{
			// Not what pieces and payloads do by themselves.
			Info.Posture = GetPostureOf(Spell.Weight) * Spell.PostureScale * FMath::Clamp(DamageScale, 0.3f, 1.5f);
			Info.bHeavy = Spell.Weight == ERPGBlowWeight::Heavy || Spell.Weight == ERPGBlowWeight::Finisher;
		}
		Info.HitLocation = HitLocation;
		Info.Knockback = Knockback * (bCritical ? CriticalKnockbackScale : 1.f);
		Info.Instigator = Spell.Caster;

		// Listeners may kill, hide or destroy the victim during this call.
		const TWeakObjectPtr<AActor> WeakVictim(Victim);
		const UWorld* World = Victim->GetWorld();
		const FVector VictimLocation = Victim->GetActorLocation();
		FRPGBlowLook Blow;
		Blow.Kind = Spell.Kind;
		Blow.Weight = Spell.Weight;
		Blow.Death = Spell.Death;
		Blow.Way = (Spell.Row.Knockback < 0.f ? -Knockback : Knockback).GetSafeNormal2D();
		ARPGFXField* Field = ARPGFXField::Get(World);
		const FRPGBlowLook Outer = Field ? Field->Blow : FRPGBlowLook();
		if (Field)
		{
			// Gore and the enemy look at it while they hear of the damage. One blow can set off another inside.
			Field->Blow = Blow;
		}
		const float Applied = URPGHealthComponent::Find(Victim)->ApplyDamage(Info);
		if (Field)
		{
			Field->Blow = Outer;
		}
		if (Applied <= 0.f)
		{
			return 0.f;
		}
		if (RPGCombatTrace::IsOn() && WeakVictim.IsValid())
		{
			TraceHit(Spell, *WeakVictim.Get(), Info, Applied);
		}

		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Spell.Caster.IsValid() ? Spell.Caster.Get() : WeakVictim.Get());
		if (FX)
		{
			if (Field && Field->HasArt() && Spell.Kind != ERPGBlowKind::None && Spell.Kind != ERPGBlowKind::Bolt)
			{
				RPGFX::Struck(*Field, HitLocation, Blow, Spell.Look, bCritical);
			}
			else
			{
				FX->HitBurst(HitLocation, Knockback, Spell.Row.Color, bCritical);
			}
			if (bShocked)
			{
				FX->Explosion(HitLocation, 90.f, FRPGFXLook(ERPGElement::Frost, ERPGElement::Fire), 1.f);
			}
		}
		if (Spell.Row.LifeSteal > 0.f)
		{
			AActor* Thief = Spell.Caster.Get();
			if (URPGClassComponent::StealLife(Thief, Applied, Spell.Row.LifeSteal) > 0.f)
			{
				if (SpendBudget(World, 0.5f))
				{
					RPGWandFX::LifeDrain(Thief->GetWorld(), VictimLocation, Thief->GetActorLocation());
				}
			}
		}
		if (bCritical && Spell.CritMana > 0.f)
		{
			if (URPGStatsComponent* Stats = URPGStatsComponent::Find(Spell.Caster.Get()))
			{
				Stats->RestoreMana(Spell.CritMana);
			}
		}

		if (Spell.Row.Twist == ERPGSpellTwist::Executioner && IsTarget(WeakVictim.Get()) && !IsHeavy(WeakVictim.Get()))
		{
			URPGHealthComponent* Condemned = URPGHealthComponent::Find(WeakVictim.Get());
			if (Condemned->GetHealthFraction() < ExecutionerLife)
			{
				// Exactly what is left, through armor and resistance.
				const float Passes = (1.f - FMath::Clamp(Condemned->Resistances.FindRef(Info.Element), -1.f, 0.95f)) * 100.f / (100.f + FMath::Max(0.f, Condemned->Armor));
				FRPGDamageInfo Rest = Info;
				Rest.Amount = Condemned->GetHealth() / Passes + 1.f;
				Condemned->ApplyDamage(Rest);
			}
		}

		const float Affliction = FMath::Max(0.f, 1.f + Spell.AfflictionPower);
		AActor* Survivor = WeakVictim.Get();
		if (IsTarget(Survivor))
		{
			if (Spell.Row.Element == ERPGElement::Frost || Spell.HasInfusion(ERPGElement::Frost))
			{
				// Novas have no other use for Duration, so it is how long they slow.
				const bool bOwnDuration = Spell.Row.Shape == ERPGSpellShape::Nova && Spell.Row.Duration > 0.f;
				URPGFrostSlowComponent::Apply(Survivor, bOwnDuration ? Spell.Row.Duration : DefaultSlowDuration, Spell.Row.Color);
			}
			if (Spell.HasInfusion(ERPGElement::Fire))
			{
				URPGBurnComponent::Apply(Survivor, Info, ERPGElement::Fire, Info.Amount * BurnDamage * Affliction);
			}
			if (Spell.HasInfusion(ERPGElement::Nature))
			{
				URPGBurnComponent::Apply(Survivor, Info, ERPGElement::Nature, Info.Amount * PoisonDamage * Affliction);
			}
			if (Spell.HasInfusion(ERPGElement::Physical))
			{
				URPGBurnComponent::Apply(Survivor, Info, ERPGElement::Physical, Info.Amount * BleedDamage * Affliction);
			}
		}

		// Chains already leap, everything else that holds lightning jumps once. Dealt directly, so an arc never arcs again.
		if (Spell.HasInfusion(ERPGElement::Lightning) && Spell.Row.Shape != ERPGSpellShape::Chain)
		{
			const TArray<const AActor*> Ignored = { Survivor };
			AActor* Second = FindNearest(World, VictimLocation, ArcReach, Ignored);
			if (Second && SpendBudget(World, 1.f))
			{
				const FVector SecondLocation = Second->GetActorLocation();
				if (FX)
				{
					FX->Lightning(VictimLocation, SecondLocation, FRPGFXLook(ERPGElement::Lightning), 5.f);
				}
				FRPGDamageInfo Arc = Info;
				Arc.Amount = Info.Amount * ArcDamage;
				Arc.Element = ERPGElement::Lightning;
				Arc.bCritical = false;
				Arc.HitLocation = HitPoint(VictimLocation, *Second);
				Arc.Knockback = FVector::ZeroVector;
				URPGHealthComponent::Find(Second)->ApplyDamage(Arc);
			}
		}
		return Applied;
	}

	float GetForce(const FRPGSpellCast& Spell, float Radius)
	{
		constexpr float ByWeight[] = { 1.f, 1.6f, 2.3f, 3.f };
		constexpr float RadiusPerForce = 95.f;
		constexpr float ForcePerCopy = 1.2f;
		const float Blade = ByWeight[FMath::Clamp(static_cast<int32>(Spell.Weight), 0, 3)];
		return Radius <= 0.f ? Blade : FMath::Min(6.f, FMath::Max(Blade, Radius / RadiusPerForce) + ForcePerCopy * (RPGCombo::CountCopies(Spell.Row) - 1));
	}

	void StrikeWorld(const FRPGSpellCast& Spell, const UWorld* World, const FVector& Location, const FVector& Direction, float Radius, float Arc, float Force,
		const FHitResult* Direct)
	{
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the world is struck by %s, %s, radius %.0f, arc %.0f, force %.1f"), *Spell.Row.Id.ToString(),
			Direct ? TEXT("direct") : TEXT("around"), Radius, Arc, Force);
		URPGEventSubsystem::StrikeWorld(World, Location, Direction, Radius, Arc, Spell.Row.Element, Spell.Row.Infusions, Force, Spell.Caster.Get(), Direct);
	}

	int32 HitArea(const FRPGSpellCast& Spell, const UWorld* World, const FVector& Center, float Radius, const FVector& Fallback,
		AActor* First, float DamageScale, float KnockbackScale)
	{
		// A field that only bites says so by hardly pushing.
		constexpr float BiteKnockback = 0.5f;
		constexpr float BiteForce = 0.5f;
		StrikeWorld(Spell, World, Center, FVector::ZeroVector, Radius, 360.f, KnockbackScale < BiteKnockback ? BiteForce : GetForce(Spell, Radius));

		FTargets Targets = FindTargets(World, Center, Radius);
		if (First)
		{
			Targets.AddUnique(First);
		}

		// Void mixed into another element drags enemies towards the hit. Void spells themselves say so in their own row.
		const bool bPulls = Spell.Row.Knockback > 0.f && Spell.Row.Element != ERPGElement::Void && Spell.HasInfusion(ERPGElement::Void);
		const float Strength = Spell.Row.Knockback * KnockbackScale * (bPulls ? -VoidPull : 1.f);

		int32 Hits = 0;
		for (const TWeakObjectPtr<AActor>& Target : Targets)
		{
			AActor* Victim = Target.Get();
			if (!Victim)
			{
				continue;
			}
			const FVector Knockback = MakeKnockback(Center, *Victim, Strength, Fallback);
			if (Hit(Spell, Victim, HitPoint(Center, *Victim), Knockback, DamageScale) > 0.f)
			{
				++Hits;
			}
		}
		return Hits;
	}

	AActor* FindNearest(const UWorld* World, const FVector& Center, float Radius, const TArray<const AActor*>& Ignored)
	{
		AActor* Nearest = nullptr;
		double BestDistance = UE_BIG_NUMBER;
		for (const TWeakObjectPtr<AActor>& Target : FindTargets(World, Center, Radius))
		{
			AActor* Candidate = Target.Get();
			if (!Candidate || Ignored.Contains(Candidate))
			{
				continue;
			}
			const double Distance = FVector::DistSquared2D(Candidate->GetActorLocation(), Center);
			if (Distance < BestDistance)
			{
				BestDistance = Distance;
				Nearest = Candidate;
			}
		}
		return Nearest;
	}

	// -----------------------------------------------------------------------------------------------------------------
	// Shapes

	void Nova(const FRPGSpellCast& Spell, UWorld* World, const FVector& Center, const FVector& Direction)
	{
		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);
		if (FX && Spell.Row.Knockback < 0.f)
		{
			// It draws everything to the middle before it lets go.
			FX->Implosion(Center, Spell.Row.Radius, Spell.Row.Color, 18, 0.26f);
			for (const TWeakObjectPtr<AActor>& Target : FindTargets(World, Center, Spell.Row.Radius))
			{
				if (const AActor* Caught = Spell.Row.Element == ERPGElement::Physical ? Target.Get() : nullptr)
				{
					RPGMeleeFX::Thread(World, Center, Caught->GetActorLocation(), Spell.Look, false);
				}
			}
		}
		if (FX && Spell.Row.Element == ERPGElement::Frost)
		{
			FX->FrostNova(Center, Spell.Row.Radius, Spell.Look);
			FX->SpawnNiagara(Spell.Row.ImpactFX, Center, FRotator::ZeroRotator);
		}
		else
		{
			ShowBlast(Spell, World, Center, Spell.Row.Radius, 1.2f);
		}
		HitArea(Spell, World, Center, Spell.Row.Radius, Direction);
	}

	void Chain(const FRPGSpellCast& Spell, UWorld* World, const FVector& Start, AActor* First, const FVector& Direction)
	{
		if (!First)
		{
			return;
		}

		const bool bReturns = Spell.Row.Twist == ERPGSpellTwist::ChainReturns;
		const float Falloff = Spell.Row.Twist == ERPGSpellTwist::Superconduct ? SuperconductGrowth : bReturns ? ReturningFalloff : ChainFalloff;
		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);

		TArray<const AActor*> AlreadyHit;
		FVector From = Start;
		float DamageScale = 1.f;
		AActor* Next = First;
		int32 Struck = 0;
		for (int32 Jump = 0; Next && Jump <= Spell.Row.Count; ++Jump)
		{
			const TWeakObjectPtr<AActor> Current(Next);
			const FVector HitLocation = Next->GetActorLocation();
			if (bReturns)
			{
				AlreadyHit.Reset();
			}
			AlreadyHit.Add(Next);
			++Struck;
			StrikeWorld(Spell, World, HitLocation, FVector::ZeroVector, 75.f, 360.f, GetForce(Spell, 0.f));
			if (FX)
			{
				if (Spell.Row.Element == ERPGElement::Physical)
				{
					RPGMeleeFX::Thread(World, From, HitLocation, Spell.Look, false);
				}
				else
				{
					FX->Lightning(From, HitLocation, Spell.Look, (Spell.Row.IsFused() ? 14.f : 11.f) * FMath::Clamp(DamageScale, 0.5f, 1.6f));
				}
				FX->FlashLight(HitLocation + FVector(0.f, 0.f, 60.f), Spell.Look.LightColor(), 420.f, 900.f, 0.28f);
				FX->SpawnNiagara(Spell.Row.ImpactFX, HitLocation, FRotator::ZeroRotator);
			}
			Hit(Spell, Next, HitPoint(From, *Next), MakeKnockback(From, *Next, Spell.Row.Knockback, Direction), DamageScale);
			if (Jump < MaxChainPayloads)
			{
				for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
				{
					CastPayload(Spell, Index, World, HitLocation, Direction, 0.55f, Current.Get(), 3);
				}
			}
			DamageScale *= Falloff;
			From = HitLocation;

			Next = FindNearest(World, HitLocation, Spell.Row.Radius, AlreadyHit);
			if (!Next && bReturns && IsTarget(Current.Get()))
			{
				// Alone with the lightning: it comes back down on the same head.
				Next = Current.Get();
				From = HitLocation + FVector(FMath::FRandRange(-160.f, 160.f), FMath::FRandRange(-160.f, 160.f), 320.f);
			}
		}
		if (FX)
		{
			FX->Shake(0.4f + 0.12f * FMath::Min(Struck, 6));
		}
	}

	FBeamHit BeamLine(const FRPGSpellCast& Spell, UWorld* World, const FVector& Start, const FVector& Muzzle, const FVector& Direction,
		const AActor* Ignored, float Lifetime)
	{
		FVector End = Start + Direction * Spell.Row.Range;
		FHitResult Wall;
		const bool bStream = Spell.Row.Duration > 0.f;
		const float Force = bStream ? 0.5f : GetForce(Spell, 0.f);
		if (SweepWorld(World, Start, End, FCollisionShape::MakeSphere(14.f), Ignored, Wall))
		{
			End = Wall.Location;
			StrikeWorld(Spell, World, End, Direction, 40.f, 90.f, Force, &Wall);
		}
		// A few places along the line stand for all of it.
		const int32 Places = FMath::Clamp(FMath::CeilToInt32(FVector::Dist2D(Start, End) / 220.0), 1, 7);
		for (int32 Index = 0; Index < Places; ++Index)
		{
			StrikeWorld(Spell, World, FMath::Lerp(Start, End, (Index + 0.5) / Places), Direction, Spell.Row.Radius + 30.f, 360.f, Force);
		}

		if (Spell.Row.Body == ERPGSpellBody::Blood)
		{
			RPGWandFX::BloodStream(World, Muzzle, End, Spell.Row.Radius, Lifetime);
		}
		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);
		if (FX)
		{
			if (Spell.Row.Element == ERPGElement::Physical && Spell.Row.Knockback < 0.f && Spell.Row.Body != ERPGSpellBody::Blood)
			{
				RPGMeleeFX::Thread(World, Muzzle, End, Spell.Look, true);
			}
			else if (Spell.Row.Body != ERPGSpellBody::Blood)
			{
				FX->Beam(Muzzle, End, Spell.Look, FMath::Max(12.f, Spell.Row.Radius), Lifetime);
			}
			else if (Spell.Look.IsFused())
			{
				// The second element runs through the blood like a wire.
				FX->Beam(Muzzle, End, FRPGFXLook(Spell.Look.Second), Spell.Row.Radius * 0.35f, Lifetime);
			}
			FX->SpawnNiagara(Spell.Row.ImpactFX, End, Direction.Rotation());
			FX->Shake(bStream ? 0.12f : 0.6f);
		}

		FBeamHit Result;
		Result.End = End;
		for (const TWeakObjectPtr<AActor>& Target : FindTargetsOnLine(World, Start, End, Spell.Row.Radius))
		{
			AActor* Victim = Target.Get();
			if (!Victim)
			{
				continue;
			}
			if (!Result.First.IsValid())
			{
				Result.First = Victim;
			}
			Hit(Spell, Victim, HitPoint(Start, *Victim), MakeKnockback(Start, *Victim, Spell.Row.Knockback, Direction));
		}
		return Result;
	}

	void ShowBlast(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, float Radius, float Power)
	{
		if (Spell.Row.Body == ERPGSpellBody::Blood)
		{
			RPGWandFX::BloodBurst(World, Location, Radius);
		}
		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);
		if (!FX)
		{
			return;
		}
		FX->Explosion(Location, Radius, Spell.Look, Power);
		if (Spell.GetPayloadCount() > 0 && Radius >= 100.f)
		{
			// A second front in the other element, so that a merged wand is seen and felt to be more.
			FX->Shockwave(Location, Radius * 1.45f, FRPGFXLook::ElementColor(Spell.Look.Second), Radius * 0.14f, 0.45f, 0.06f);
			FX->Shake(FMath::Clamp(Radius / 220.f, 0.6f, 1.5f));
		}
		FX->SpawnNiagara(Spell.Row.ImpactFX, Location, FRotator::ZeroRotator);
	}

	void RememberLook(const FRPGSpellCast& Spell, UWorld* World)
	{
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
		{
			FX->RememberLook(Spell.Row.Color, Spell.Look.Element, Spell.Look.Second);
		}
	}

	// -----------------------------------------------------------------------------------------------------------------
	// Payloads

	bool SpendBudget(const UWorld* World, float Cost)
	{
		static TWeakObjectPtr<const UWorld> BudgetWorld;
		static double LastTime = 0.0;
		static float Budget = BudgetSize;
		if (!World)
		{
			return false;
		}

		const double Now = World->GetTimeSeconds();
		if (BudgetWorld.Get() != World)
		{
			BudgetWorld = World;
			Budget = BudgetSize;
		}
		else
		{
			Budget = FMath::Min(BudgetSize, Budget + static_cast<float>(FMath::Max(0.0, Now - LastTime)) * BudgetPerSecond);
		}
		LastTime = Now;
		if (Budget < Cost)
		{
			return false;
		}
		Budget -= Cost;
		return true;
	}

	FRPGSpellCast MakePayload(const FRPGSpellCast& Spell, int32 Index, float DamageScale)
	{
		FRPGSpellCast Payload;
		Payload.Row = (*Spell.Payloads)[Index];
		Payload.Row.Infusions = Spell.Row.Infusions;
		Payload.Row.Twist = Spell.Row.Twist;
		// Its own element first, with a streak of the carrier's.
		Payload.Look = RPGWandFX::MakeLook(Payload.Row);
		if (Payload.Row.Element != Spell.Row.Element)
		{
			Payload.Look.Second = Spell.Row.Element;
		}
		Payload.WandId = Spell.WandId;
		Payload.Caster = Spell.Caster;
		if (Spell.Row.Shape != ERPGSpellShape::Projectile && Payload.Row.Shape == ERPGSpellShape::Projectile)
		{
			// Traits for projectiles find something to do inside other attacks too.
			Payload.Pierces = Spell.Pierces;
			Payload.bSplits = Spell.bSplits;
		}
		Payload.SpellPower = Spell.SpellPower * DamageScale;
		Payload.CritChance = Spell.CritChance;
		Payload.CritDamage = Spell.CritDamage;
		Payload.CritMana = Spell.CritMana;
		Payload.AfflictionPower = Spell.AfflictionPower;
		RPGCombo::Dress(Payload);
		return Payload;
	}

	void CastPayload(const FRPGSpellCast& Spell, int32 Index, UWorld* World, const FVector& Location, const FVector& Direction,
		float DamageScale, AActor* Ignored, int32 Shards)
	{
		if (Index < Spell.GetPayloadCount())
		{
			CastAt(MakePayload(Spell, Index, DamageScale), World, Location, Direction, Ignored, Shards);
		}
	}

	void CastAt(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, AActor* Ignored, int32 Shards)
	{
		if (!World)
		{
			return;
		}

		RememberLook(Spell, World);
		FRPGSpellCast Child = Spell;
		switch (Child.Row.Shape)
		{
		case ERPGSpellShape::Projectile:
		{
			const bool bFurrow = Child.Row.Path == ERPGSpellPath::Furrow;
			Child.Row.Radius = FMath::Min(Child.Row.Radius, bFurrow ? MaxFurrowRadius : MaxShardRadius);
			Child.Row.Range = FMath::Min(Child.Row.Range, MaxShardRange);
			Child.SpellPower *= FMath::Min(1.f, (bFurrow ? FurrowShardDamage : ShardDamage) / FMath::Max(1.f, Child.Row.Damage));
			// Furrows are wide, three of them already fill the circle.
			const int32 Number = bFurrow ? FMath::Clamp(Shards / 2, 1, 3) : FMath::Clamp(FMath::Max(Shards, Child.Row.Count), 1, 10);
			const FVector Start(Location.X, Location.Y, ShardHeight);
			const FVector Forward = Direction.IsNearlyZero() ? FVector::ForwardVector : Direction.GetSafeNormal2D();
			// Shards leave a small enemy alone and look for others. A boss is big enough to catch half of them.
			const bool bHeavy = IsHeavy(Ignored);
			for (int32 Index = 0; Index < Number; ++Index)
			{
				if (!SpendBudget(World, bFurrow ? 3.f : 1.f))
				{
					break;
				}
				ARPGSpellProjectile::Launch(World, Child, Start, Forward.RotateAngleAxis(360.f * (Index + 0.5f) / Number, FVector::UpVector),
					bHeavy && Index % 2 == 0 ? nullptr : Ignored, true);
			}
			break;
		}
		case ERPGSpellShape::Nova:
			if (SpendBudget(World, 3.f))
			{
				Child.Row.Radius *= PayloadNovaScale;
				Nova(Child, World, Location, Direction);
			}
			break;
		case ERPGSpellShape::Chain:
			if (SpendBudget(World, 3.f))
			{
				const TArray<const AActor*> AlreadyHit = { Ignored };
				AActor* First = FindNearest(World, Location, Child.Row.Radius, AlreadyHit);
				if (!First && IsTarget(Ignored))
				{
					First = Ignored;
				}
				Chain(Child, World, Location, First, Direction);
			}
			break;
		case ERPGSpellShape::Beam:
		{
			if (Child.Row.Duration > 0.f)
			{
				Child.SpellPower *= StreamFlashTicks;
				Child.Row.Duration = 0.f;
			}
			Child.Row.Range *= 0.6f;
			const FVector Forward = Direction.IsNearlyZero() ? FVector::ForwardVector : Direction.GetSafeNormal2D();
			for (int32 Index = 0; Index < 4 && SpendBudget(World, 2.f); ++Index)
			{
				BeamLine(Child, World, Location, Location, Forward.RotateAngleAxis(90.f * Index, FVector::UpVector), Spell.Caster.Get(), 0.25f);
			}
			break;
		}
		case ERPGSpellShape::GroundArea:
			Child.Row.Duration *= 0.75f;
			if (Child.Row.Count > 1)
			{
				Child.Row.Count = FMath::Max(3, FMath::RoundToInt(Child.Row.Count * 0.6f));
			}
			ARPGSpellGroundArea::Open(World, Child, RPGTerrain::Drop(World, FVector(Location.X, Location.Y, 0.0)), true);
			break;
		case ERPGSpellShape::Shield:
			ARPGSpellShield::Raise(Spell.Caster.Get(), Child, Child.Row.Damage * Child.SpellPower);
			break;
		case ERPGSpellShape::Blink:
			// Always the carrier, never a payload.
			break;
		default:
			RPGMeleeCombat::CastAt(Child, World, Location, Direction, Ignored);
			break;
		}
	}

	void ShootPayload(const FRPGSpellCast& Spell, int32 Index, UWorld* World, const FVector& Location, float Reach, float DamageScale)
	{
		if (Index >= Spell.GetPayloadCount() || !SpendBudget(World, 1.f))
		{
			return;
		}
		FRPGSpellCast Shot = MakePayload(Spell, Index, DamageScale);
		Shot.Row.Range = FMath::Min(Shot.Row.Range, Reach * 1.3f);
		RememberLook(Shot, World);
		const AActor* Target = FindNearest(World, Location, Reach, TArray<const AActor*>());
		FVector Direction = Target ? (Target->GetActorLocation() - Location).GetSafeNormal2D() : FVector::ZeroVector;
		if (Direction.IsNearlyZero())
		{
			Direction = FVector::ForwardVector.RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
		}

		const FVector Start(Location.X, Location.Y, ShardHeight);
		if (Shot.Row.Shape == ERPGSpellShape::Beam)
		{
			if (Shot.Row.Duration > 0.f)
			{
				Shot.SpellPower *= StreamFlashTicks;
				Shot.Row.Duration = 0.f;
			}
			BeamLine(Shot, World, Start, Start, Direction, Spell.Caster.Get(), 0.25f);
			return;
		}
		// Fans stay fans, only narrower.
		const int32 Number = FMath::Clamp(Shot.Row.Count, 1, 3);
		for (int32 Shard = 0; Shard < Number; ++Shard)
		{
			const float Yaw = (Shard - (Number - 1) * 0.5f) * Shot.Row.FanDegrees;
			ARPGSpellProjectile::Launch(World, Shot, Start, Direction.RotateAngleAxis(Yaw, FVector::UpVector), nullptr, true);
		}
	}

	float GetPayloadInterval(const FRPGSpellRow& Payload)
	{
		switch (Payload.Shape)
		{
		case ERPGSpellShape::Projectile: return FMath::Clamp(Payload.Cooldown * 0.4f, 0.25f, 1.2f);
		case ERPGSpellShape::Nova: return 1.1f;
		default: return 0.9f;
		}
	}
}
