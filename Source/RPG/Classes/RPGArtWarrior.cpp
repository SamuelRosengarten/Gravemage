#include "Classes/RPGArtWarrior.h"

#include "Classes/RPGArtTools.h"
#include "Classes/RPGClassArtComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGArtWarriorTuning
{
	constexpr float Full = 100.f;
	constexpr int32 Stages = 3;
	constexpr float PerStage = 33.f;
	/** Longer than this is not a tap. */
	constexpr double HoldSeconds = 0.26;
	/** By stage. */
	constexpr float WindUp[] = { 0.42f, 0.55f, 0.7f };
	constexpr float Recovery[] = { 0.3f, 0.4f, 0.5f };
	constexpr float RaisedWalk = 0.3f;
	/** Blows of the chain, docs/POWER.md rule 6: the third stage takes about eleven blows to fill. */
	constexpr float Blows[] = { 1.f, 2.f, 3.2f };
	constexpr float Posture[] = { 1.2f, 1.7f, 2.6f };
	/** All victims of one blow after the first. */
	constexpr float FurtherVictim = 0.25f;
	constexpr double OneBlow = 0.12;
	constexpr float FadePerSecond = 12.f;
	/** What a roll out of the raised blow, or a broken posture, costs. */
	constexpr float Spilled = 15.f;
	constexpr float BurnGain = 2.5f;
	constexpr float BurnLifeFloor = 0.2f;
	constexpr float PyreDies = 45.f;
	constexpr double RewardSeconds = 1.2;
	const FName Modifier(TEXT("Art"));
}

int32 URPGArtWarrior::GetStage() const
{
	using namespace RPGArtWarriorTuning;
	return FMath::Clamp(FMath::FloorToInt32((Rage + 0.5f) / PerStage), 0, Stages);
}

void URPGArtWarrior::End()
{
	Quench();
}

void URPGArtWarrior::BeginPath(FName PathId)
{
	Quench();
}

void URPGArtWarrior::OnRest()
{
	Quench();
}

void URPGArtWarrior::Quench()
{
	EndRaise();
	PutOut(false);
	StopDeciding();
	Rage = 0.f;
	ShowStage();
}

// ---------------------------------------------------------------------------------------------------------------------
// Rage

void URPGArtWarrior::AddRage(float Amount)
{
	const int32 Before = GetStage();
	Rage = FMath::Clamp(Rage + Amount, 0.f, RPGArtWarriorTuning::Full);
	LastFight = GetPlayer()->GetWorld()->GetTimeSeconds();
	if (GetStage() > Before && !bBurns)
	{
		RPGArt::Cue(*GetPlayer(), GetStage() == RPGArtWarriorTuning::Stages ? TEXT("RageFull") : TEXT("RageStage"));
		RPGArt::Ring(*GetPlayer(), RPGArt::GetFeet(*GetPlayer()), 60.f + 40.f * GetStage(), FRPGFXLook(ERPGElement::Fire), 0.35f);
		if (GetStage() == RPGArtWarriorTuning::Stages && Has(TEXT("Breath")))
		{
			GetPlayer()->GetStats()->RestoreStamina(GetPlayer()->GetStats()->GetMaxStamina());
		}
	}
	ShowStage();
}

void URPGArtWarrior::ShowStage()
{
	const ARPGMageCharacter* Player = GetPlayer();
	const int32 Wanted = GetStage() + (bBurns ? 3 : 0);
	if (!Player || Shown == Wanted)
	{
		return;
	}
	Shown = Wanted;
	for (FRPGFXHandle& Flame : Flames)
	{
		RPGArt::EndCircle(*Player, Flame);
	}
	Flames.Reset();
	for (int32 Index = 0; Index < Wanted; ++Index)
	{
		Flames.Add(RPGArt::Circle(*Player, ERPGFXSheet::Flame, FRPGFXLook(ERPGElement::Fire), bBurns ? 58.f : 36.f, bBurns ? 46.f : 58.f, bBurns ? 10.f : -20.f, Index, Wanted));
	}
}

void URPGArtWarrior::OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGArtWarriorTuning;
	const ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	if (RPGArt::IsOwn(*this, Info))
	{
		if (Info.bExecution)
		{
			Reward();
		}
		return;
	}
	if (!RPGArt::IsRealBlow(*this, Info))
	{
		return;
	}
	const double Now = Player->GetWorld()->GetTimeSeconds();
	const bool bFirst = Now - LastBlow > OneBlow;
	LastBlow = Now;
	const float Gain = Info.bHeavy ? Number(TEXT("GainHeavy"), 13.f) : Number(TEXT("Gain"), 8.f);
	AddRage(bBurns ? (bFirst ? BurnGain : 0.f) : bFirst ? Gain : Gain * FurtherVictim);
}

void URPGArtWarrior::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Enemy && GetPlayer() && !bBurns)
	{
		AddRage(Number(TEXT("GainWound"), 120.f) * Applied / FMath::Max(1.f, GetPlayer()->GetHealth()->GetMaxHealth()));
	}
}

void URPGArtWarrior::OnFilterHurt(const FRPGDamageInfo& Info, float& Amount)
{
	if (Info.SourceTeam != ERPGTeam::Enemy || Amount <= 0.f)
	{
		return;
	}
	if (bBurns)
	{
		Amount *= 1.f + Number(TEXT("BurnHarm"), 0.2f);
	}
	if (FallsAt >= 0.0 && Has(TEXT("Scars")))
	{
		Taken += Amount / FMath::Max(1.f, GetPlayer()->GetHealth()->GetMaxHealth());
		Amount *= 0.5f;
		RPGArt::Cue(*GetPlayer(), TEXT("ArmorHit"));
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// The great blow

bool URPGArtWarrior::Press()
{
	using namespace RPGArtWarriorTuning;
	if (FallsAt >= 0.0 || GetStage() == 0)
	{
		return false;
	}
	if (bBurns)
	{
		Raise();
		return true;
	}
	if (Has(TEXT("Pyre")))
	{
		Ignite();
		return true;
	}
	if (Has(TEXT("Tally")))
	{
		Raise();
		return true;
	}
	DecidesAt = GetPlayer()->GetWorld()->GetTimeSeconds() + HoldSeconds;
	// No strike slips in between.
	RPGArt::FillHands(*GetPlayer(), 1.f);
	return true;
}

void URPGArtWarrior::StopDeciding()
{
	if (DecidesAt >= 0.0)
	{
		DecidesAt = -1.0;
		if (ARPGMageCharacter* Player = GetPlayer())
		{
			RPGArt::FreeHands(*Player);
		}
	}
}

void URPGArtWarrior::Release(float Held)
{
	if (DecidesAt >= 0.0)
	{
		StopDeciding();
		Raise();
	}
}

void URPGArtWarrior::Raise()
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	Raised = GetStage();
	if (!Player || Raised == 0)
	{
		return;
	}
	const int32 Index = Raised - 1;
	const float Seconds = WindUp[Index] + Number(TEXT("Slower"), 0.f);
	FallsAt = Player->GetWorld()->GetTimeSeconds() + Seconds;
	Taken = 0.f;
	Player->FaceAim(Seconds);
	// Until it falls a roll drops it, and after that nothing does.
	Player->Commit(Seconds, Seconds + Recovery[Index], RaisedWalk);
	RPGArt::FillHands(*Player, RaisedWalk);
	Player->GetVisual()->PlayBlow(TEXT("Heavy"), TEXT("Attack"), Seconds / URPGVisualComponent::BlowFraction, Seconds);
	RPGArt::Cue(*Player, Raised == Stages ? TEXT("BossWindup") : TEXT("KnightWindup"));
}

void URPGArtWarrior::EndRaise()
{
	if (FallsAt >= 0.0)
	{
		FallsAt = -1.0;
		if (ARPGMageCharacter* Player = GetPlayer())
		{
			RPGArt::FreeHands(*Player);
		}
	}
}

void URPGArtWarrior::OnRoll()
{
	StopDeciding();
	if (FallsAt >= 0.0)
	{
		EndRaise();
		Rage = FMath::Max(0.f, Rage - RPGArtWarriorTuning::Spilled);
		ShowStage();
	}
}

void URPGArtWarrior::Fall()
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	URPGMeleeComponent* Melee = RPGArt::GetMelee(*Player);
	EndRaise();
	if (!Melee)
	{
		return;
	}
	const int32 Index = Raised - 1;
	const bool bFire = bBurns;
	const float Reach = 1.f + Number(TEXT("Reach"), 0.f);
	const ERPGSpellShape Shapes[] = { ERPGSpellShape::Swing, ERPGSpellShape::Slam, ERPGSpellShape::Leap };
	FRPGSpellRow Blow = RPGArt::MakeRow(*this, Shapes[Index], bFire ? ERPGElement::Fire : ERPGElement::Physical);
	switch (Raised)
	{
	case 1:
		Blow.Range = 285.f * Reach;
		Blow.Arc = 200.f;
		Blow.Knockback = 520.f;
		break;
	case 2:
		Blow.Range = 130.f;
		Blow.Radius = 220.f * Reach;
		Blow.Wave = 1.7f;
		Blow.Knockback = 560.f;
		break;
	default:
		Blow.Range = 480.f;
		Blow.Radius = 250.f * Reach;
		Blow.Wave = 1.9f;
		Blow.Knockback = 640.f;
		break;
	}
	const float GivenBack = FMath::Min(Number(TEXT("ScarMost"), 1.6f), Taken * Number(TEXT("ScarShare"), 6.f));
	FRPGSpellCast Attack = RPGArt::MakeCast(*this, Blow, Blows[Index] * Number(TEXT("Power"), 1.f) + (Has(TEXT("Scars")) ? GivenBack : 0.f),
		Raised == 1 ? ERPGBlowKind::Cut : ERPGBlowKind::Slam, Raised == Stages ? ERPGBlowWeight::Finisher : ERPGBlowWeight::Heavy);
	Attack.Death = Raised == 1 ? ERPGBlowDeath::Halves : ERPGBlowDeath::Crushed;
	Attack.PostureScale *= Posture[Index];
	if (Raised == Stages)
	{
		Attack.Split = 420.f * Reach;
		Attack.SplitDamage = 0.5f;
		if (Has(TEXT("Cinders")))
		{
			Attack.Row.Infusions.AddUnique(ERPGElement::Fire);
		}
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, a great blow of stage %d%s, %.1f blows strong, %.0f%% of all life given back"), Raised,
		bFire ? TEXT(", burning") : TEXT(""), Attack.SpellPower, 100.f * Taken);
	FellAt = Player->GetWorld()->GetTimeSeconds();
	bRewarded = false;
	PutOut(false);
	Rage = FMath::Clamp(Number(TEXT("Leftover"), 0.f), 0.f, Full);
	ShowStage();
	// Last: it may hit at once, and what it kills gives rage back.
	Melee->Release(Attack);
}

void URPGArtWarrior::OnKill(const FRPGEnemyKilledEvent& Event)
{
	if (RPGArt::IsOwn(*this, Event.KillingBlow))
	{
		Reward();
	}
}

void URPGArtWarrior::Reward()
{
	const ARPGMageCharacter* Player = GetPlayer();
	if (bRewarded || !Player || !Has(TEXT("Tally")) || Player->GetWorld()->GetTimeSeconds() - FellAt > RPGArtWarriorTuning::RewardSeconds)
	{
		return;
	}
	bRewarded = true;
	// One stage is the price of it.
	const float Back = RPGArtWarriorTuning::PerStage * (Raised - 1) - Rage;
	if (Back > 0.f)
	{
		AddRage(Back + 1.f);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Fire

void URPGArtWarrior::Ignite()
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	bBurns = true;
	BurnStage = 0;
	LastBlow = Player->GetWorld()->GetTimeSeconds();
	RPGArt::Cue(*Player, TEXT("FireExplosion"));
	RPGWandFX::Eruption(Player->GetWorld(), RPGArt::GetFeet(*Player), 110.f, FRPGFXLook(ERPGElement::Fire));
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, the rage burns at stage %d"), GetStage());
}

void URPGArtWarrior::TickFire(float DeltaTime)
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (FallsAt < 0.0)
	{
		const double Now = Player->GetWorld()->GetTimeSeconds();
		if (Has(TEXT("Pyre")))
		{
			// It lives on blows, and on whoever carries it.
			Rage -= Now - LastBlow > Number(TEXT("PyreSeconds"), 2.5f) ? PyreDies * DeltaTime : 0.f;
			URPGHealthComponent* Health = Player->GetHealth();
			const float Bite = Health->GetMaxHealth() * Number(TEXT("PyreLife"), 0.015f) * DeltaTime;
			if (Health->GetHealthFraction() > BurnLifeFloor)
			{
				FRPGDamageInfo Wound;
				Wound.Amount = Bite * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
				Wound.Element = ERPGElement::Fire;
				Wound.SourceTeam = ERPGTeam::Neutral;
				Wound.SourceId = GetRow().Id;
				PyreOwed += Wound.Amount;
				// In whole points, so that the numbers over the head can be read.
				if (PyreOwed >= 3.f)
				{
					Wound.Amount = PyreOwed;
					PyreOwed = 0.f;
					Wound.HitLocation = Player->GetActorLocation();
					Wound.Instigator = Player;
					Health->ApplyDamage(Wound);
				}
			}
		}
		else
		{
			Rage -= Full / FMath::Max(1.f, Number(TEXT("BurnSeconds"), 8.f)) * DeltaTime;
		}
	}
	if (Rage <= 0.f)
	{
		PutOut(true);
		return;
	}
	const int32 Stage = FMath::Max(1, GetStage());
	if (Stage != BurnStage)
	{
		BurnStage = Stage;
		TMap<ERPGStat, float> Bonus;
		Bonus.Add(ERPGStat::AttackSpeed, Number(TEXT("BurnSpeed"), 0.07f) * Stage);
		Bonus.Add(ERPGStat::PostureDamage, Number(TEXT("BurnPosture"), 0.12f) * Stage);
		Bonus.Add(ERPGStat::MoveSpeed, 15.f * Stage);
		Player->GetStats()->SetModifiers(Modifier, Bonus);
	}
}

void URPGArtWarrior::PutOut(bool bBurntDown)
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!bBurns || !Player)
	{
		return;
	}
	bBurns = false;
	PyreOwed = 0.f;
	Player->GetStats()->SetModifiers(Modifier, TMap<ERPGStat, float>());
	if (bBurntDown)
	{
		Rage = 0.f;
		Player->GetStats()->DrainStamina(Number(TEXT("BurntBreath"), 45.f));
		RPGArt::Cue(*Player, TEXT("ShieldBreak"));
		if (Has(TEXT("Cinders")))
		{
			FRPGSpellRow Ashes = RPGArt::MakeRow(*this, ERPGSpellShape::Nova, ERPGElement::Fire);
			Ashes.Radius = 290.f;
			Ashes.Knockback = 480.f;
			RPGSpellCombat::Nova(RPGArt::MakeCast(*this, Ashes, 1.f, ERPGBlowKind::Spin, ERPGBlowWeight::Heavy), Player->GetWorld(), Player->GetActorLocation(), Player->GetActorForwardVector());
		}
	}
	ShowStage();
}

void URPGArtWarrior::Tick(float DeltaTime)
{
	using namespace RPGArtWarriorTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const double Now = Player->GetWorld()->GetTimeSeconds();
	if (RPGArt::IsFallen(*Player))
	{
		if (FallsAt >= 0.0)
		{
			EndRaise();
			Rage = FMath::Max(0.f, Rage - Spilled);
		}
		StopDeciding();
		PutOut(false);
		ShowStage();
		return;
	}
	if (DecidesAt >= 0.0 && Now >= DecidesAt)
	{
		StopDeciding();
		Ignite();
	}
	if (FallsAt >= 0.0 && Now >= FallsAt)
	{
		Fall();
	}
	if (bBurns)
	{
		TickFire(DeltaTime);
	}
	else if (FallsAt < 0.0 && Rage > 0.f && Now - LastFight > Number(TEXT("FadeAfter"), 6.f))
	{
		Rage = FMath::Max(0.f, Rage - FadePerSecond * DeltaTime);
	}
	ShowStage();
}

// ---------------------------------------------------------------------------------------------------------------------
// For others

void URPGArtWarrior::Describe(FRPGArtView& View) const
{
	using namespace RPGArtWarriorTuning;
	static const TCHAR* const Names[] = { TEXT("Cleave"), TEXT("Groundbreaker"), TEXT("Judgement") };
	const int32 Stage = GetStage();
	View.Gathered = Stage;
	View.Most = Stages;
	View.Charge = Rage / Full;
	View.bPrimed = Stage == Stages || bBurns;
	View.Words = Stage > 0 ? FString(Names[Stage - 1]) : FString();
}

float URPGArtWarrior::GetBotHold(const FRPGArtMoment& Moment) const
{
	const int32 Stage = GetStage();
	if (bBurns)
	{
		return Stage == 1 && Moment.Prey && Moment.Distance < 260.f && Moment.BlowFalls > 0.7f ? 0.05f : -1.f;
	}
	if (!Moment.Prey || Moment.BlowFalls < 1.f)
	{
		return -1.f;
	}
	if (Stage == RPGArtWarriorTuning::Stages && Moment.Distance < 480.f)
	{
		// A crowd is worth a fire, one neck is worth the blow.
		return Moment.Near >= 3 && !Moment.bBroken ? 0.5f : 0.05f;
	}
	return Stage == 2 && Moment.bBroken && Moment.Distance < 280.f ? 0.05f : -1.f;
}
