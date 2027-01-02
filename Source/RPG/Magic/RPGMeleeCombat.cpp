#include "Magic/RPGMeleeCombat.h"

#include "CollisionShape.h"
#include "Components/CapsuleComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGMarkComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellProjectile.h"
#include "Magic/RPGSpellShelter.h"
#include "Magic/RPGSpellShield.h"
#include "Player/RPGMageCharacter.h"
#include "TimerManager.h"

namespace RPGMeleeCombat
{
	/** Aim assist: enemies within this angle of the cursor, and this much out of reach, still attract the blow. */
	constexpr float AssistDot = 0.8f;
	constexpr float AssistReach = 1.45f;
	constexpr float AimRadius = 350.f;
	constexpr float AimDot = 0.55f;

	constexpr float FloorStep = 45.f;
	constexpr int32 LandingAttempts = 6;

	/** The share of the damage that the shock wave deals, and when it gets there. */
	constexpr float WaveDamage = 0.45f;
	constexpr float WaveDelay = 0.16f;
	constexpr float AftershockDelay = 0.45f;
	constexpr float AftershockDamage = 0.6f;
	constexpr int32 Echoes = 2;
	constexpr float EchoInterval = 0.4f;
	constexpr float EchoDamage = 0.5f;

	/** Attacks that nobody's hand leads are smaller. */
	constexpr float LooseReach = 0.85f;
	constexpr int32 LooseWhirlCuts = 3;
	constexpr float LooseWhirlInterval = 0.22f;
	constexpr float LooseLeapDelay = 0.28f;
	constexpr float LooseHunt = 520.f;
	constexpr float LooseGuardSeconds = 3.f;

	constexpr int32 MaxFan = 6;
	constexpr float FanHeight = 80.f;

	/** Blood, fire, ice and roots come out of the ground. Plain stone and steel only break it. */
	static bool Erupts(const FRPGSpellRow& Row)
	{
		return Row.Element != ERPGElement::Physical || Row.Body == ERPGSpellBody::Blood;
	}

	/** Runs later, unless the world is gone by then. */
	template <typename ActionType>
	static void After(UWorld* World, float Seconds, ActionType&& Action)
	{
		const TWeakObjectPtr<UWorld> WeakWorld(World);
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakWorld, Action]()
		{
			if (UWorld* Living = WeakWorld.Get())
			{
				Action(Living);
			}
		}), Seconds, false);
	}

	void HitStop(const UWorld* World, float RealSeconds)
	{
		if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World))
		{
			Events->OnHitStop.Broadcast(RealSeconds);
		}
	}

	void Feel(UWorld* World, ERPGBlowWeight Weight)
	{
		constexpr float Stops[] = { 0.018f, 0.032f, 0.06f, 0.1f };
		constexpr float Shakes[] = { 0.14f, 0.28f, 0.55f, 0.95f };
		const int32 Heaviness = FMath::Clamp(static_cast<int32>(Weight), 0, 3);
		HitStop(World, Stops[Heaviness]);
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
		{
			FX->Shake(Shakes[Heaviness]);
		}
		if (Weight == ERPGBlowWeight::Heavy || Weight == ERPGBlowWeight::Finisher)
		{
			// On top of the sound that the weapon and the flesh make by themselves.
			URPGEventSubsystem::PlayCue(World, Weight == ERPGBlowWeight::Finisher ? TEXT("BoneCrack") : TEXT("BlowHeavy"));
		}
	}

	RPGSpellCombat::FTargets FindTargetsInArc(const UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc)
	{
		RPGSpellCombat::FTargets Targets = RPGSpellCombat::FindTargets(World, Center, Reach);
		if (Arc < 359.f)
		{
			Targets.RemoveAll([&Center, &Direction, Arc](const TWeakObjectPtr<AActor>& Target)
			{
				const AActor* Victim = Target.Get();
				if (!Victim)
				{
					return true;
				}
				const FVector Offset = (Victim->GetActorLocation() - Center) * FVector(1.0, 1.0, 0.0);
				const double Distance = Offset.Size();
				const double Body = Victim->GetSimpleCollisionRadius();
				// Whoever stands on the player's toes is always hit.
				if (Distance <= Body + 45.0)
				{
					return false;
				}
				// The edge of a body is enough, and big ones are wide.
				const double Slack = FMath::RadiansToDegrees(FMath::Asin(FMath::Min(1.0, Body / Distance)));
				const double Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Offset / Distance, Direction), -1.0, 1.0)));
				return Angle > Arc * 0.5 + Slack;
			});
		}
		Targets.Sort([&Center](const TWeakObjectPtr<AActor>& A, const TWeakObjectPtr<AActor>& B)
		{
			return A.IsValid() && B.IsValid() && FVector::DistSquared2D(A->GetActorLocation(), Center) < FVector::DistSquared2D(B->GetActorLocation(), Center);
		});
		return Targets;
	}

	AActor* FindAimed(const ARPGMageCharacter& Player, float Range)
	{
		const FVector Origin = Player.GetActorLocation();
		const FVector AimPoint = Player.GetAimPoint();
		const FVector AimDirection = Player.GetAimDirection();
		AActor* Best = nullptr;
		double BestDistance = UE_BIG_NUMBER;
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(Player.GetWorld(), Origin, Range))
		{
			AActor* Candidate = Target.Get();
			if (!Candidate)
			{
				continue;
			}
			const FVector Location = Candidate->GetActorLocation();
			const double Distance = FVector::Dist2D(Location, AimPoint);
			const bool bInCone = FVector::DotProduct((Location - Origin).GetSafeNormal2D(), AimDirection) > AimDot;
			if ((bInCone || Distance < AimRadius) && Distance < BestDistance)
			{
				BestDistance = Distance;
				Best = Candidate;
			}
		}
		return Best;
	}

	FVector AssistAim(const ARPGMageCharacter& Player, float Reach)
	{
		const FVector Origin = Player.GetActorLocation();
		const FVector Aim = Player.GetAimDirection();
		FVector Best = Aim;
		double BestScore = AssistDot;
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(Player.GetWorld(), Origin, Reach * AssistReach))
		{
			if (const AActor* Candidate = Target.Get())
			{
				const FVector Direction = (Candidate->GetActorLocation() - Origin).GetSafeNormal2D();
				const double Score = FVector::DotProduct(Direction, Aim);
				if (Score > BestScore)
				{
					BestScore = Score;
					Best = Direction;
				}
			}
		}
		return Best;
	}

	float FindClearWay(const ARPGMageCharacter& Player, const FVector& Direction, float Distance, bool bStayOnFloor)
	{
		// Slightly smaller than the body and lifted, so the sweep does not catch on the floor. Enemies do not block it, walls do.
		float BodyRadius = 0.f;
		float BodyHalfHeight = 0.f;
		Player.GetCapsuleComponent()->GetScaledCapsuleSize(BodyRadius, BodyHalfHeight);
		const FCollisionShape Shape = FCollisionShape::MakeCapsule(BodyRadius * 0.9f, BodyHalfHeight * 0.85f);
		const FVector Start = Player.GetActorLocation() + FVector(0.f, 0.f, BodyHalfHeight * 0.2f);

		FHitResult Wall;
		if (RPGSpellCombat::SweepWorld(Player.GetWorld(), Start, Start + Direction * Distance, Shape, &Player, Wall))
		{
			Distance = Wall.bStartPenetrating ? 0.f : FMath::Max(0.f, Wall.Distance - 12.f);
		}

		const URPGEventSubsystem* Events = URPGEventSubsystem::Get(&Player);
		for (float Step = FloorStep; bStayOnFloor && Events && Step < Distance + FloorStep; Step += FloorStep)
		{
			if (!Events->HasFloor(Player.GetActorLocation() + Direction * FMath::Min(Step, Distance)))
			{
				return FMath::Max(0.f, Step - FloorStep);
			}
		}
		return Distance;
	}

	bool Land(ARPGMageCharacter& Player, const FVector& Start, const FVector& Landing)
	{
		// Another body may stand at the destination. TeleportTo looks for room around it, otherwise come up a little shorter.
		const URPGEventSubsystem* Events = URPGEventSubsystem::Get(&Player);
		const FRotator Rotation = Player.GetActorRotation();
		for (int32 Attempt = 0; Attempt < LandingAttempts; ++Attempt)
		{
			const FVector Spot = RPGTerrain::Stand(Player, FVector2D(FMath::Lerp(Landing, Start, static_cast<double>(Attempt) / LandingAttempts)));
			// Never into the river or the abyss.
			if ((!Events || Events->HasFloor(Spot)) && Player.TeleportTo(Spot, Rotation))
			{
				return true;
			}
		}
		return false;
	}

	FCut Cut(const FRPGSpellCast& Spell, UWorld* World, const FVector& Center, const FVector& Direction, float Arc, bool bBackhand, float DamageScale)
	{
		const float Reach = Spell.Row.Range;
		const bool bFront = Spell.Kind == ERPGBlowKind::Stab || Spell.Kind == ERPGBlowKind::Bash;
		const ERPGBlowKind Kind = Arc >= 300.f ? ERPGBlowKind::Spin : bFront ? Spell.Kind : ERPGBlowKind::Cut;
		if (!Spell.bByHand || bFront)
		{
			RPGMeleeFX::Blow(World, Kind, Center, Direction, Reach, Arc, bBackhand, RPGMeleeFX::MakeStyle(Spell.Look, Spell.Row.Family, Spell.Weight));
		}
		else
		{
			RPGMeleeFX::Crescent(World, Center, Direction, Reach, Arc, bBackhand, RPGMeleeFX::MakeStyle(Spell.Look, Spell.Row.Family, Spell.Weight));
		}
		if (Spell.Row.Shape == ERPGSpellShape::Swing && Spell.Row.Element != ERPGElement::Physical)
		{
			RPGMeleeFX::Wake(World, Center, Direction, Reach, FMath::Min(Arc, 340.f), Spell.Row.Element);
		}

		if (Spell.Row.Damage > 0.f)
		{
			RPGSpellCombat::StrikeWorld(Spell, World, Center, Direction, Reach, FMath::Min(Arc, 360.f), RPGSpellCombat::GetForce(Spell, 0.f));
		}

		FCut Result;
		Result.Point = Center + Direction * Reach * 0.7f;
		// The blade takes them along to the side it swings to.
		const FVector Sweep = Direction.RotateAngleAxis(bBackhand ? -35.f : 35.f, FVector::UpVector);
		for (const TWeakObjectPtr<AActor>& Target : FindTargetsInArc(World, Center, Direction, Reach, Arc))
		{
			AActor* Victim = Target.Get();
			if (!Victim)
			{
				continue;
			}
			const FVector Location = Victim->GetActorLocation();
			FVector Push = RPGSpellCombat::MakeKnockback(Center, *Victim, Spell.Row.Knockback, Direction);
			if (Kind == ERPGBlowKind::Cut && Spell.Row.Knockback > 0.f)
			{
				Push = (Push + Sweep * Spell.Row.Knockback * 0.5f) * 0.8f;
			}
			if (RPGSpellCombat::Hit(Spell, Victim, RPGSpellCombat::HitPoint(Center, *Victim), Push, DamageScale) > 0.f)
			{
				if (Result.Hits++ == 0)
				{
					Result.First = Target;
					Result.Point = Location;
				}
			}
		}
		return Result;
	}

	static void Shockwave(const FRPGSpellCast& Spell, UWorld* World, const FVector& Ground, const FVector& Direction, float DamageScale,
		const RPGSpellCombat::FTargets& AlreadyHit)
	{
		const float Radius = Spell.Row.Radius * Spell.Row.Wave;
		RPGSpellCombat::StrikeWorld(Spell, World, Ground, FVector::ZeroVector, Radius, 360.f, 1.2f);
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(World, Ground, Radius))
		{
			AActor* Victim = Target.Get();
			if (Victim && !AlreadyHit.Contains(Target))
			{
				RPGSpellCombat::Hit(Spell, Victim, RPGSpellCombat::HitPoint(Ground, *Victim),
					RPGSpellCombat::MakeKnockback(Ground, *Victim, Spell.Row.Knockback * 0.7f, Direction), DamageScale * WaveDamage);
			}
		}
	}

	/** One blow on the ground and its wave. */
	static void Strike(const FRPGSpellCast& Spell, UWorld* World, const FVector& Ground, const FVector& Direction, float DamageScale)
	{
		const FVector Foot = RPGTerrain::Drop(World, FVector(Ground.X, Ground.Y, 0.0));
		RPGSpellCombat::RememberLook(Spell, World);
		if (Spell.Row.Execute > 0.f)
		{
			// One neck, and not the whole ground.
			RPGMeleeFX::Impact(World, Foot, Spell.Row.Radius * 0.5f, Spell.Look, 0.5f, false);
			RPGWandFX::BloodBurst(World, Foot + FVector(0.f, 0.f, 50.f), Spell.Row.Radius * 0.7f);
		}
		else if (Spell.Kind == ERPGBlowKind::Stab)
		{
			// Two points and hardly any weight.
			RPGMeleeFX::Cross(World, Foot + FVector(0.f, 0.f, 60.f), Direction, Spell.Look);
			RPGMeleeFX::Wake(World, Foot, Direction, Spell.Row.Radius * 0.8f, 340.f, Spell.Row.Element);
		}
		else
		{
			RPGMeleeFX::Impact(World, Foot, Spell.Row.Radius, Spell.Look, FMath::Clamp(DamageScale, 0.6f, 1.4f), Erupts(Spell.Row));
		}
		const RPGSpellCombat::FTargets Inside = RPGSpellCombat::FindTargets(World, Foot, Spell.Row.Radius);
		const int32 Hits = RPGSpellCombat::HitArea(Spell, World, Foot, Spell.Row.Radius, Direction, nullptr, DamageScale);

		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);
		if (FX)
		{
			FX->FlashLight(Foot + FVector(0.f, 0.f, 80.f), Spell.Look.LightColor(), 300.f, Spell.Row.Radius * 4.f, 0.25f);
			FX->Shake(Hits > 0 ? 0.9f : 0.55f);
		}
		if (Hits > 0)
		{
			HitStop(World, Spell.Weight == ERPGBlowWeight::Finisher ? 0.11f : 0.07f);
		}
		if (Spell.Row.Wave > 1.f)
		{
			if (FX)
			{
				FX->Shockwave(Foot + FVector(0.f, 0.f, 12.f), Spell.Row.Radius * Spell.Row.Wave, Spell.Look.LightColor(), 42.f, WaveDelay * 2.4f);
			}
			After(World, WaveDelay, [Spell, Foot, Direction, DamageScale, Inside](UWorld* Living)
			{
				Shockwave(Spell, Living, Foot, Direction, DamageScale, Inside);
			});
		}
	}

	/** The ground opens ahead. Whoever was under the blow itself has had their share. */
	static void SplitGround(const FRPGSpellCast& Spell, UWorld* World, const FVector& Ground, const FVector& Direction, float DamageScale,
		const RPGSpellCombat::FTargets& AlreadyHit)
	{
		constexpr float HalfWidth = 60.f;
		const FVector Start = FVector(Ground.X, Ground.Y, 60.0) + Direction * Spell.Row.Radius * 0.6f;
		float Length = Spell.Split;
		FHitResult Wall;
		if (RPGSpellCombat::SweepWorld(World, Start, Start + Direction * Length, FCollisionShape::MakeSphere(20.f), nullptr, Wall))
		{
			Length = Wall.Distance;
		}
		if (Length < 40.f)
		{
			return;
		}
		RPGMeleeFX::Split(World, Start, Direction, Length, HalfWidth * 2.f, Spell.Look);
		FRPGSpellCast Crack = Spell;
		Crack.Weight = ERPGBlowWeight::Heavy;
		Crack.Split = 0.f;
		After(World, 0.07f, [Crack, Start, Direction, Length, DamageScale, AlreadyHit](UWorld* Living)
		{
			const int32 Places = FMath::Max(1, FMath::RoundToInt32(Length / 140.f));
			for (int32 Index = 0; Index < Places; ++Index)
			{
				RPGSpellCombat::StrikeWorld(Crack, Living, Start + Direction * Length * ((Index + 0.5f) / Places), Direction, 90.f, 360.f, RPGSpellCombat::GetForce(Crack, 0.f));
			}
			for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargetsOnLine(Living, Start, Start + Direction * Length, HalfWidth))
			{
				AActor* Victim = Target.Get();
				if (Victim && !AlreadyHit.Contains(Target))
				{
					RPGSpellCombat::Hit(Crack, Victim, RPGSpellCombat::HitPoint(Start, *Victim), (Direction + FVector(0.0, 0.0, 0.45)) * Crack.Row.Knockback * 0.6f,
						DamageScale * Crack.SplitDamage);
				}
			}
		});
	}

	void Slam(const FRPGSpellCast& Spell, UWorld* World, const FVector& Ground, const FVector& Direction, float DamageScale)
	{
		if (!World)
		{
			return;
		}
		if (Spell.Split > 0.f)
		{
			SplitGround(Spell, World, Ground, Direction, DamageScale, RPGSpellCombat::FindTargets(World, FVector(Ground.X, Ground.Y, 0.0), Spell.Row.Radius));
		}
		Strike(Spell, World, Ground, Direction, DamageScale);
		if (Spell.Row.Twist == ERPGSpellTwist::Aftershock)
		{
			After(World, AftershockDelay, [Spell, Ground, Direction, DamageScale](UWorld* Living)
			{
				Strike(Spell, Living, Ground, Direction, DamageScale * AftershockDamage);
			});
		}
		for (int32 Index = 1; Spell.Row.Twist == ERPGSpellTwist::Echo && Index <= Echoes; ++Index)
		{
			After(World, EchoInterval * Index, [Spell, Ground, Direction, DamageScale](UWorld* Living)
			{
				Strike(Spell, Living, Ground, Direction, DamageScale * EchoDamage);
				ReleasePayloads(Spell, Living, Ground, Direction, EchoDamage, nullptr);
			});
		}
	}

	void ReleasePayloads(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, float DamageScale, AActor* Victim)
	{
		const TWeakObjectPtr<AActor> WeakVictim(Victim);
		for (int32 Index = 0; World && Index < Spell.GetPayloadCount(); ++Index)
		{
			if ((*Spell.Payloads)[Index].Shape != ERPGSpellShape::Projectile)
			{
				RPGSpellCombat::CastPayload(Spell, Index, World, Location, Direction, DamageScale, WeakVictim.Get());
				continue;
			}

			// Thrown onwards, over the one who was just hit.
			const FRPGSpellCast Shot = RPGSpellCombat::MakePayload(Spell, Index, DamageScale);
			RPGSpellCombat::RememberLook(Shot, World);
			const int32 Number = FMath::Clamp(Shot.Row.Count, 1, MaxFan);
			for (int32 Shard = 0; Shard < Number && RPGSpellCombat::SpendBudget(World, 1.f); ++Shard)
			{
				const float Yaw = (Shard - (Number - 1) * 0.5f) * Shot.Row.FanDegrees;
				ARPGSpellProjectile::Launch(World, Shot, FVector(Location.X, Location.Y, FanHeight), Direction.RotateAngleAxis(Yaw, FVector::UpVector),
					WeakVictim.Get(), true);
			}
		}
		if (Spell.GetPayloadCount() > 0)
		{
			// The payloads had colours of their own.
			RPGSpellCombat::RememberLook(Spell, World);
		}
	}

	/** Whoever is still alive of the one that was hit and those around. */
	static AActor* FindPrey(UWorld* World, const FVector& Location, AActor* Preferred)
	{
		return RPGSpellCombat::IsTarget(Preferred) ? Preferred : RPGSpellCombat::FindNearest(World, Location, LooseHunt, TArray<const AActor*>());
	}

	void CastAt(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, AActor* Ignored)
	{
		FRPGSpellCast Child = Spell;
		const FVector Forward = Direction.IsNearlyZero() ? FVector::ForwardVector : Direction.GetSafeNormal2D();
		switch (Child.Row.Shape)
		{
		case ERPGSpellShape::Swing:
			if (RPGSpellCombat::SpendBudget(World, 2.f))
			{
				// All cuts in one, all around.
				Child.Row.Range *= LooseReach;
				Cut(Child, World, Location, Forward, 360.f, false, FMath::Sqrt(static_cast<float>(FMath::Max(1, Child.Row.Count))));
			}
			break;
		case ERPGSpellShape::Slam:
			if (RPGSpellCombat::SpendBudget(World, 3.f))
			{
				Child.Row.Radius *= LooseReach;
				Strike(Child, World, Location, Forward, 1.f);
			}
			break;
		case ERPGSpellShape::Whirl:
			if (RPGSpellCombat::SpendBudget(World, 4.f))
			{
				// The same damage in fewer cuts.
				const float Ticks = Child.Row.Duration / FMath::Max(0.05f, Child.Row.TickInterval);
				Child.Row.Range = Child.Row.Radius * LooseReach;
				const float Scale = 0.6f * FMath::Max(1.f, Ticks) / LooseWhirlCuts;
				Cut(Child, World, Location, Forward, 360.f, false, Scale);
				for (int32 Index = 1; Index < LooseWhirlCuts; ++Index)
				{
					After(World, LooseWhirlInterval * Index, [Child, Location, Forward, Scale, Index](UWorld* Living)
					{
						Cut(Child, Living, Location, Forward.RotateAngleAxis(70.f * Index, FVector::UpVector), 360.f, Index % 2 != 0, Scale);
					});
				}
			}
			break;
		case ERPGSpellShape::Lunge:
			if (RPGSpellCombat::SpendBudget(World, 2.f))
			{
				// A shadow of the player runs through whoever is closest.
				const TArray<const AActor*> AlreadyHit = { Ignored };
				const AActor* Prey = RPGSpellCombat::FindNearest(World, Location, Child.Row.Range, AlreadyHit);
				const FVector Way = Prey ? (Prey->GetActorLocation() - Location).GetSafeNormal2D() : Forward;
				const FVector End = Location + (Way.IsNearlyZero() ? Forward : Way) * Child.Row.Range * LooseReach;
				RPGMeleeFX::Streak(World, Location, End, Child.Row.Radius, Child.Look);
				RPGSpellCombat::StrikeWorld(Child, World, (Location + End) * 0.5, FVector::ZeroVector, Child.Row.Range * 0.5f, 360.f, 1.f);
				for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargetsOnLine(World, Location, End, Child.Row.Radius))
				{
					AActor* Victim = Target.Get();
					if (Victim && Victim != Ignored)
					{
						RPGSpellCombat::Hit(Child, Victim, RPGSpellCombat::HitPoint(Location, *Victim),
							RPGSpellCombat::MakeKnockback(Location, *Victim, Child.Row.Knockback, Way));
					}
				}
			}
			break;
		case ERPGSpellShape::Leap:
			if (RPGSpellCombat::SpendBudget(World, 3.f))
			{
				// Comes down on someone a moment later.
				const AActor* Prey = FindPrey(World, Location, Ignored);
				const FVector Ground = Prey ? Prey->GetActorLocation() : Location;
				Child.Row.Radius *= LooseReach;
				if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
				{
					FX->Telegraph(RPGTerrain::Drop(World, FVector(Ground.X, Ground.Y, 0.0)), Child.Row.Radius, Child.Row.Color, LooseLeapDelay);
				}
				After(World, LooseLeapDelay, [Child, Ground, Forward](UWorld* Living) { Strike(Child, Living, Ground, Forward, 1.f); });
			}
			break;
		case ERPGSpellShape::Guard:
			Child.Row.Duration = LooseGuardSeconds;
			ARPGSpellShield::Raise(Child.Caster.Get(), Child, Child.Row.Damage * Child.SpellPower);
			break;
		case ERPGSpellShape::Shelter:
			if (RPGSpellCombat::SpendBudget(World, 4.f))
			{
				Child.Row.Radius *= LooseReach;
				Child.Row.Duration *= 0.6f;
				ARPGSpellShelter::Open(World, Child, Location, true);
			}
			break;
		case ERPGSpellShape::Mark:
			if (AActor* Prey = FindPrey(World, Location, Ignored); Prey && RPGSpellCombat::SpendBudget(World, 1.f))
			{
				URPGMarkComponent::Apply(Prey, Child);
			}
			break;
		default:
			break;
		}
	}
}
