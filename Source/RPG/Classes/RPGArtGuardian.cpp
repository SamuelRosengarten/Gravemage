#include "Classes/RPGArtGuardian.h"

#include "Classes/RPGArtTools.h"
#include "Classes/RPGClassArtComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/World.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellProjectile.h"
#include "Magic/RPGSpellShelter.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGArtGuardianTuning
{
	constexpr float StanceWalk = 0.25f;
	/** A catch frees the hands, and some of the breath comes back. */
	constexpr float CatchBreath = 18.f;
	/** Of whoever thrust too early: more harm until the shield is down. */
	constexpr float OpenHarm = 1.25f;
	constexpr float AnswerReach = 340.f;
	constexpr float AnswerKnockback = 620.f;
	constexpr float BoltSpeed = 2200.f;
	constexpr float PayRadius = 340.f;
	constexpr float ShockRadius = 250.f;
	constexpr float MirrorReach = 950.f;
	constexpr float MirrorWidth = 60.f;
	constexpr double UsurySeconds = 3.0;
	/** The key has to be down this long, and the shield lowered, before the debts are collected. */
	constexpr float CollectWindUp = 0.5f;
	constexpr float CollectRecovery = 0.4f;
	constexpr float CollectWalk = 0.3f;
	constexpr float CatchStop = 0.07f;
	constexpr float BotReacts = 0.17f;

	const FRPGFXLook Holy(ERPGElement::Physical, ERPGElement::Lightning);
}

int32 URPGArtGuardian::GetMost() const
{
	return FMath::Clamp(FMath::RoundToInt32(Number(TEXT("Debts"), 4.f)), 1, 8);
}

float URPGArtGuardian::GetWindow() const
{
	return FMath::Clamp(Number(TEXT("Window"), 0.22f), 0.05f, 0.6f);
}

void URPGArtGuardian::End()
{
	EndStance();
	Forget();
}

void URPGArtGuardian::BeginPath(FName PathId)
{
	EndStance();
	Forget();
}

void URPGArtGuardian::OnRest()
{
	EndStance();
	Forget();
}

void URPGArtGuardian::Forget()
{
	Debts = 0;
	LastCatch = -1000.0;
	if (CollectsAt >= 0.0 && GetPlayer())
	{
		RPGArt::FreeHands(*GetPlayer());
	}
	CollectsAt = -1.0;
}

// ---------------------------------------------------------------------------------------------------------------------
// The thrust

bool URPGArtGuardian::Press()
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (ThrustAt >= 0.0 || CollectsAt >= 0.0 || !Player->GetStats()->TrySpendStamina(FMath::Max(0.f, Number(TEXT("Breath"), 16.f)), true))
	{
		return false;
	}
	if (URPGMeleeComponent* Melee = RPGArt::GetMelee(*Player))
	{
		// A shield that is already up would take the blow first.
		Melee->DropGuard();
	}
	const float Window = GetWindow();
	const float Stance = Window + Number(TEXT("Open"), 0.38f);
	const double Now = Player->GetWorld()->GetTimeSeconds();
	bKey = true;
	bCaught = false;
	ThrustAt = Now;
	WindowEnds = Now + Window;
	StanceEnds = Now + Stance;
	Player->FaceAim(Stance);
	// A roll is still possible until the window closes. After that the arm is stretched out for everybody to see.
	Player->Commit(Window, Stance, StanceWalk);
	RPGArt::FillHands(*Player, StanceWalk);
	Player->GetVisual()->PlayBlow(TEXT("Guard"), TEXT("Cast"), Stance, Window * 0.5f);
	RPGArt::Cue(*Player, TEXT("ShieldUp"));
	return true;
}

void URPGArtGuardian::Release(float Held)
{
	bKey = false;
}

void URPGArtGuardian::EndStance()
{
	ARPGMageCharacter* Player = GetPlayer();
	if (ThrustAt >= 0.0 && Player)
	{
		RPGMeleeFX::EndGuard(Player->GetWorld(), Arc);
		RPGArt::FreeHands(*Player);
	}
	ThrustAt = -1.0;
}

void URPGArtGuardian::OnRoll()
{
	bKey = false;
	EndStance();
	if (CollectsAt >= 0.0)
	{
		CollectsAt = -1.0;
		RPGArt::FreeHands(*GetPlayer());
	}
}

void URPGArtGuardian::OnFilterHurt(const FRPGDamageInfo& Info, float& Amount)
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (ThrustAt < 0.0 || Amount <= 0.f || Info.SourceTeam != ERPGTeam::Enemy || !Player)
	{
		return;
	}
	const FVector Facing = Player->GetAimDirection();
	const FVector Way = RPGArt::GetWayOfHarm(Info, Player->GetActorLocation());
	const float Arcs = Number(TEXT("Arc"), 200.f);
	const bool bFront = Arcs >= 359.f || Way.IsNearlyZero() || FVector::DotProduct(Way, Facing) >= FMath::Cos(FMath::DegreesToRadians(Arcs * 0.5f));
	if (bFront && Player->GetWorld()->GetTimeSeconds() <= WindowEnds)
	{
		Amount = 0.f;
		Catch(Info, Way.IsNearlyZero() ? Facing : Way);
	}
	else if (!bCaught)
	{
		Amount *= OpenHarm;
	}
}

void URPGArtGuardian::Catch(const FRPGDamageInfo& Info, const FVector& Way)
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = Player->GetWorld();
	const double Now = World->GetTimeSeconds();
	const bool bUsury = Has(TEXT("Usury")) && Now - LastCatch <= UsurySeconds;
	const int32 Most = GetMost();
	Debts = FMath::Min(Most, Debts + (bUsury ? 2 : 1));
	DebtsEnd = Now + Number(TEXT("DebtSeconds"), 12.f);
	LastCatch = Now;
	if (!bCaught)
	{
		// The first one frees the body: a roll or a blow may follow at once.
		bCaught = true;
		StanceEnds = WindowEnds;
		Player->Commit(0.f, 0.f, 1.f);
		Player->GetStats()->RestoreStamina(CatchBreath);
		if (Has(TEXT("Ready")))
		{
			GetHost()->Hasten(GetCooldown());
		}
	}
	Player->GetStats()->Gain(ERPGResourceGain::Parry);
	RPGMeleeFX::Block(World, Player->GetActorLocation() + Way * 60.f + FVector(0.0, 0.0, 20.0), Way, Holy, true);
	RPGArt::Ring(*Player, RPGArt::GetFeet(*Player), 90.f + 35.f * Debts, Holy, 0.3f);
	RPGArt::Cue(*Player, TEXT("Parry"));
	RPGMeleeCombat::HitStop(World, CatchStop);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, %s is caught after %.2f s, %d debts"), *Info.SourceId.ToString(), Now - ThrustAt, Debts);

	const bool bPaysAll = Debts >= Most && !Has(TEXT("Ledger")) && !Has(TEXT("Hallow")) && !Has(TEXT("Mirror"));
	const int32 Worth = Debts;
	World->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, Attacker = Info.Instigator, Way, Worth, bPaysAll]()
	{
		if (!GetPlayer() || RPGArt::IsFallen(*GetPlayer()))
		{
			return;
		}
		Answer(Attacker.Get(), Way, Worth);
		if (bPaysAll)
		{
			PayAll();
		}
	}));
	if (bPaysAll)
	{
		Debts = 0;
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// The answer

void URPGArtGuardian::Answer(AActor* Attacker, const FVector& Way, int32 Worth)
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = Player->GetWorld();
	const FVector Center = Player->GetActorLocation();
	if (const float Shock = Number(TEXT("Shock"), 0.f); Shock > 0.f)
	{
		for (const TWeakObjectPtr<AActor>& Near : RPGSpellCombat::FindTargets(World, Center, ShockRadius))
		{
			if (URPGHealthComponent* Health = URPGHealthComponent::Find(Near.Get()))
			{
				Health->WearPosture(Shock);
			}
		}
	}
	if (Has(TEXT("Ledger")))
	{
		// It is written down, and that is all.
		return;
	}
	if (Has(TEXT("Hallow")))
	{
		Hallow(Worth);
		return;
	}
	const float Blows = Number(TEXT("Answer"), 0.8f) + Number(TEXT("PerDebt"), 0.4f) * (Worth - 1);
	const bool bThere = RPGSpellCombat::IsTarget(Attacker);
	const FVector Direction = bThere ? (Attacker->GetActorLocation() - Center).GetSafeNormal2D() : Way;
	Player->FaceTowards(Direction, 0.3f);
	Player->GetVisual()->PlayBlow(TEXT("Swing2"), TEXT("Attack"), 0.36f, 0.04f);
	if (Has(TEXT("Mirror")))
	{
		FRPGSpellRow Light = RPGArt::MakeRow(*this, ERPGSpellShape::Beam, ERPGElement::Arcane);
		Light.Range = MirrorReach;
		Light.Radius = MirrorWidth;
		Light.Knockback = 360.f;
		RPGSpellCombat::BeamLine(RPGArt::MakeCast(*this, Light, Blows, ERPGBlowKind::Bolt, ERPGBlowWeight::Heavy), World, Center, Center + Direction * 55.f, Direction, Player, 0.35f);
		RPGArt::Cue(*Player, TEXT("ArcaneBolt"));
		return;
	}
	const float Gap = bThere ? static_cast<float>(FVector::Dist2D(Attacker->GetActorLocation(), Center)) - Attacker->GetSimpleCollisionRadius() : 0.f;
	FRPGSpellRow Back = RPGArt::MakeRow(*this, ERPGSpellShape::Swing, ERPGElement::Physical);
	Back.Knockback = AnswerKnockback;
	if (bThere && Gap <= AnswerReach)
	{
		FRPGSpellCast Attack = RPGArt::MakeCast(*this, Back, Blows, ERPGBlowKind::Bash, ERPGBlowWeight::Heavy);
		Attack.PostureScale *= Number(TEXT("Posture"), 1.5f);
		RPGMeleeFX::Blow(World, ERPGBlowKind::Bash, Center, Direction, FMath::Max(150.f, Gap + 60.f), 100.f, false, RPGMeleeFX::MakeStyle(Holy, Back.Family, ERPGBlowWeight::Heavy));
		RPGSpellCombat::Hit(Attack, Attacker, RPGSpellCombat::HitPoint(Center, *Attacker), RPGSpellCombat::MakeKnockback(Center, *Attacker, AnswerKnockback, Direction));
		RPGMeleeCombat::Feel(World, ERPGBlowWeight::Heavy);
		return;
	}
	// Too far for an arm: what was caught flies back.
	Back.Shape = ERPGSpellShape::Projectile;
	Back.Range = 1500.f;
	Back.Radius = 55.f;
	Back.Speed = BoltSpeed;
	Back.Element = ERPGElement::Arcane;
	Back.Color = FRPGFXLook::ElementColor(ERPGElement::Arcane);
	ARPGSpellProjectile::Launch(World, RPGArt::MakeCast(*this, Back, Blows, ERPGBlowKind::Bolt, ERPGBlowWeight::Medium), Center + FVector(0.0, 0.0, 10.0), Direction);
}

void URPGArtGuardian::PayAll()
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	FRPGSpellRow Wave = RPGArt::MakeRow(*this, ERPGSpellShape::Nova, ERPGElement::Physical);
	Wave.Radius = PayRadius;
	Wave.Knockback = 700.f;
	FRPGSpellCast Attack = RPGArt::MakeCast(*this, Wave, Number(TEXT("PayAll"), 1.f), ERPGBlowKind::Slam, ERPGBlowWeight::Heavy);
	Attack.PostureScale *= 2.f;
	const FVector Feet = RPGArt::GetFeet(*Player);
	RPGMeleeFX::Impact(Player->GetWorld(), Feet, Attack.Row.Radius * 0.6f, Holy, 1.2f, false);
	RPGArt::Ring(*Player, Feet, Attack.Row.Radius, Holy, 0.4f);
	RPGSpellCombat::HitArea(Attack, Player->GetWorld(), Player->GetActorLocation(), Attack.Row.Radius, Player->GetActorForwardVector());
	RPGArt::Cue(*Player, TEXT("BossSlam"));
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
	{
		FX->Shake(0.9f);
	}
}

void URPGArtGuardian::Hallow(int32 Worth)
{
	ARPGMageCharacter* Player = GetPlayer();
	FRPGSpellRow Ground = RPGArt::MakeRow(*this, ERPGSpellShape::Shelter, ERPGElement::Lightning);
	Ground.Radius = Number(TEXT("HallowRadius"), 220.f) + 25.f * (Worth - 1);
	Ground.Duration = Number(TEXT("HallowSeconds"), 4.f);
	Ground.TickInterval = 0.5f;
	Ground.Ward = Number(TEXT("HallowWard"), 0.35f);
	Ground.Body = ERPGSpellBody::Banner;
	// No weight of its own: it wears nothing down and executes nobody.
	const FRPGSpellCast Attack = RPGArt::MakeCast(*this, Ground, Number(TEXT("HallowBlows"), 0.1f), ERPGBlowKind::None, ERPGBlowWeight::Light);
	// Beside a banner of the weapon itself.
	ARPGSpellShelter::Open(Player->GetWorld(), Attack, RPGArt::GetFeet(*Player), true);
	Player->GetStats()->RestoreStamina(Number(TEXT("HallowBreath"), 12.f) * Worth);
	RPGArt::Cue(*Player, TEXT("ShieldUp"));
}

// ---------------------------------------------------------------------------------------------------------------------
// The ledger

void URPGArtGuardian::BeginCollecting()
{
	using namespace RPGArtGuardianTuning;
	ARPGMageCharacter* Player = GetPlayer();
	CollectsAt = Player->GetWorld()->GetTimeSeconds() + CollectWindUp;
	Player->FaceAim(CollectWindUp);
	Player->Commit(CollectWindUp, CollectWindUp + CollectRecovery, CollectWalk);
	RPGArt::FillHands(*Player, CollectWalk);
	Player->GetVisual()->PlayBlow(TEXT("Heavy"), TEXT("Attack"), CollectWindUp / URPGVisualComponent::BlowFraction, CollectWindUp);
	RPGArt::Cue(*Player, TEXT("BossWindup"));
}

void URPGArtGuardian::Collect()
{
	ARPGMageCharacter* Player = GetPlayer();
	CollectsAt = -1.0;
	RPGArt::FreeHands(*Player);
	URPGMeleeComponent* Melee = RPGArt::GetMelee(*Player);
	if (!Melee || Debts == 0)
	{
		return;
	}
	FRPGSpellRow Slam = RPGArt::MakeRow(*this, ERPGSpellShape::Slam, ERPGElement::Physical);
	Slam.Range = 120.f;
	Slam.Radius = 190.f + 22.f * Debts;
	Slam.Wave = 1.6f;
	Slam.Knockback = 640.f;
	// Two debts are worth more than twice one: it pays to wait, and waiting is the danger.
	const float Blows = Number(TEXT("PerDebt"), 0.15f) * Debts * (Debts + 1);
	FRPGSpellCast Attack = RPGArt::MakeCast(*this, Slam, Blows, ERPGBlowKind::Slam, Debts >= 4 ? ERPGBlowWeight::Finisher : ERPGBlowWeight::Heavy);
	Attack.Look = RPGArtGuardianTuning::Holy;
	Attack.Death = ERPGBlowDeath::Crushed;
	Attack.PostureScale *= 1.f + 0.3f * Debts;
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, %d debts are collected, %.1f blows strong"), Debts, Blows);
	Debts = 0;
	Melee->Release(Attack);
}

void URPGArtGuardian::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Enemy && Debts > 0 && !Has(TEXT("Steadfast")))
	{
		Debts = Has(TEXT("Ledger")) ? Debts / 2 : Debts - 1;
	}
}

void URPGArtGuardian::Tick(float DeltaTime)
{
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const double Now = Player->GetWorld()->GetTimeSeconds();
	if (RPGArt::IsFallen(*Player))
	{
		bKey = false;
		EndStance();
		if (CollectsAt >= 0.0)
		{
			CollectsAt = -1.0;
			RPGArt::FreeHands(*Player);
		}
		return;
	}
	if (ThrustAt >= 0.0)
	{
		const float Left = static_cast<float>((WindowEnds - Now) / FMath::Max(0.01f, GetWindow()));
		RPGMeleeFX::HoldGuard(Player->GetWorld(), Arc, Player->GetActorLocation(), Player->GetAimDirection(), RPGArtGuardianTuning::Holy, FMath::Clamp(Left, 0.f, 1.f));
		if (Now >= StanceEnds)
		{
			EndStance();
			if (bKey && !bCaught && Debts > 0 && Has(TEXT("Ledger")))
			{
				BeginCollecting();
			}
		}
	}
	if (CollectsAt >= 0.0 && Now >= CollectsAt)
	{
		Collect();
	}
	if (Debts > 0 && CollectsAt < 0.0 && Now >= DebtsEnd)
	{
		Debts = 0;
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// For others

void URPGArtGuardian::Describe(FRPGArtView& View) const
{
	View.Gathered = Debts;
	View.Most = GetMost();
	const bool bLedger = Has(TEXT("Ledger"));
	View.bPrimed = bLedger ? Debts >= 3 : Debts >= View.Most - 1;
	View.Words = bLedger && Debts > 0 ? FString(TEXT("Hold to collect")) : View.bPrimed && !Has(TEXT("Mirror")) && !Has(TEXT("Hallow")) ? FString(TEXT("The next pays all")) : FString();
}

float URPGArtGuardian::GetBotHold(const FRPGArtMoment& Moment) const
{
	if (Moment.BlowFalls < RPGArtGuardianTuning::BotReacts)
	{
		return 0.05f;
	}
	return Has(TEXT("Ledger")) && Debts >= 3 && Moment.Prey && Moment.Distance < 260.f && Moment.BlowFalls > 1.4f ? 1.2f : -1.f;
}
