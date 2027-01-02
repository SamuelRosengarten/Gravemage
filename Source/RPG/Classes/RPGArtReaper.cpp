#include "Classes/RPGArtReaper.h"

#include "Classes/RPGArtKit.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeFX.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGReaperTuning
{
	/** Shorter than this is a tap. */
	constexpr float Tap = 0.28f;
	constexpr int32 SheafBlow = 3;
	constexpr float SignSize[] = { 30.f, 40.f, 54.f };
	constexpr float SignHeight = 64.f;
	const FName Modifier(TEXT("ReaperArt"));
	const FName BloodPaid(TEXT("ReaperPrice"));
}

void URPGArtReaper::End()
{
	Forget();
}

void URPGArtReaper::BeginPath(FName PathId)
{
	Forget();
}

void URPGArtReaper::OnRest()
{
	Forget();
}

void URPGArtReaper::Forget()
{
	while (Marks.Num() > 0)
	{
		Unmark(Marks.Num() - 1);
	}
	Debt = 0.f;
	HeldSince = -1.0;
	bPaying = false;
	SetPaid(0);
}

void URPGArtReaper::SetPaid(int32 Count)
{
	Paid = Count;
	if (const ARPGMageCharacter* Player = GetPlayer())
	{
		TMap<ERPGStat, float> Stats;
		if (Paid > 0)
		{
			Stats.Add(ERPGStat::SpellPower, Paid * Number(TEXT("PowerPerPay"), 0.1f));
		}
		Player->GetStats()->SetModifiers(RPGReaperTuning::Modifier, Stats);
	}
}

// --- Marks -----------------------------------------------------------------------------------------------------------

void URPGArtReaper::ShowMark(FMark& Each) const
{
	using namespace RPGReaperTuning;
	const AActor* On = Each.On.Get();
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		Field->Release(Each.Sign, 0.1f);
	}
	if (On)
	{
		Each.Sign = RPGArtKit::AddSign(*On, ERPGFXSheet::Skull, 0, 4, ERPGFXRamp::Blood, SignSize[FMath::Clamp(Each.Count, 1, 3) - 1], SignHeight);
	}
}

void URPGArtReaper::AddMark(AActor& Victim, int32 Count)
{
	if (!RPGSpellCombat::IsTarget(&Victim))
	{
		return;
	}
	URPGEventSubsystem::PlayCueAt(GetPlayer(), TEXT("ReapMark"), Victim.GetActorLocation());
	FMark* Found = Marks.FindByPredicate([&Victim](const FMark& Each) { return Each.On.Get() == &Victim; });
	if (!Found)
	{
		Found = &Marks.AddDefaulted_GetRef();
		Found->On = &Victim;
	}
	const int32 Before = Found->Count;
	Found->Count = FMath::Min(Before + Count, FMath::RoundToInt32(Number(TEXT("MostMarks"), 3.f)));
	Found->Until = RPGArtKit::Now(GetPlayer()) + Number(TEXT("MarkSeconds"), 9.f);
	if (Found->Count != Before)
	{
		ShowMark(*Found);
	}
}

void URPGArtReaper::Unmark(int32 Index)
{
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		Field->Release(Marks[Index].Sign, 0.2f);
	}
	Marks.RemoveAtSwap(Index);
}

bool URPGArtReaper::IsRipe(const FMark& Each) const
{
	return Each.Count >= (Number(TEXT("FullOnly"), 0.f) > 0.f ? FMath::RoundToInt32(Number(TEXT("MostMarks"), 3.f)) : 1);
}

void URPGArtReaper::OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied)
{
	// Only the chain itself. Wounds that bleed carry its number as well, but they do not push.
	if (Info.Blow > 0 && Info.SourceId != RPGArtKit::Source && !Info.Knockback.IsNearlyZero())
	{
		AddMark(Victim, Info.Blow == RPGReaperTuning::SheafBlow ? 2 : 1);
	}
}

void URPGArtReaper::OnKill(const FRPGEnemyKilledEvent& Event)
{
	const int32 Index = Marks.IndexOfByPredicate([&Event](const FMark& Each) { return Each.On == Event.Enemy; });
	if (Index == INDEX_NONE)
	{
		return;
	}
	const int32 Count = Marks[Index].Count;
	Unmark(Index);
	TArray<const AActor*> Ignored = { Event.Enemy.Get() };
	for (int32 Jump = FMath::RoundToInt32(Number(TEXT("Jumps"), 0.f)); Jump > 0; --Jump)
	{
		AActor* Next = RPGSpellCombat::FindNearest(GetWorld(), Event.Location, Number(TEXT("JumpReach"), 480.f), Ignored);
		if (!Next)
		{
			break;
		}
		Ignored.Add(Next);
		RPGMeleeFX::Thread(GetWorld(), Event.Location + FVector(0.0, 0.0, 60.0), Next->GetActorLocation(), FRPGFXLook(ERPGElement::Physical), false);
		AddMark(*Next, Count);
	}
}

// --- Life ------------------------------------------------------------------------------------------------------------

bool URPGArtReaper::PayLife()
{
	using namespace RPGReaperTuning;
	ARPGMageCharacter* Player = GetPlayer();
	URPGHealthComponent* Health = Player->GetHealth();
	const float Price = Health->GetMaxHealth() * Number(TEXT("PayShare"), 0.08f);
	if (Health->GetHealth() - Price < Health->GetMaxHealth() * Number(TEXT("LeastLife"), 0.15f))
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
		return false;
	}
	FRPGDamageInfo Wound;
	// Armor does not make it cheaper, and neither does a roll.
	Wound.Amount = Price * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
	Wound.SourceTeam = ERPGTeam::Neutral;
	Wound.SourceId = BloodPaid;
	Wound.HitLocation = Player->GetActorLocation();
	Wound.Instigator = Player;
	const bool bProtected = Health->IsInvulnerable();
	Health->SetInvulnerable(false);
	const float Before = Health->GetHealth();
	Health->ApplyDamage(Wound);
	Health->SetInvulnerable(bProtected);
	if (!Health->IsAlive())
	{
		return false;
	}
	const float Given = Before - Health->GetHealth();
	if (Given <= 0.f)
	{
		return false;
	}
	URPGEventSubsystem::PlayCue(Player, TEXT("LifePaid"));
	Debt += Given;
	PaidUntil = RPGArtKit::Now(Player) + Number(TEXT("PaidSeconds"), 10.f);
	SetPaid(FMath::Min(Paid + 1, FMath::RoundToInt32(Number(TEXT("MostPaid"), 4.f))));
	RPGWandFX::BloodBurst(GetWorld(), Player->GetActorLocation(), 60.f + 15.f * Paid);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the reaper pays %.0f life, %d of %.0f, and owes %.0f"), Given, Paid, Number(TEXT("MostPaid"), 4.f), Debt);
	return true;
}

bool URPGArtReaper::Reap()
{
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = GetWorld();
	const FVector Me = Player->GetActorLocation();
	const double Range = Number(TEXT("ReapRange"), 1000.f);
	// Taken out first: whoever dies of it changes the list.
	TArray<FMark> Ripe;
	for (int32 Index = Marks.Num() - 1; Index >= 0; --Index)
	{
		const AActor* On = Marks[Index].On.Get();
		if (On && IsRipe(Marks[Index]) && FVector::Dist2D(Me, On->GetActorLocation()) <= Range)
		{
			Ripe.Add(Marks[Index]);
			Unmark(Index);
		}
	}
	if (Ripe.IsEmpty())
	{
		return false;
	}
	const float Strikes = Number(TEXT("ReapStrikes"), 0.45f);
	const float Ends = Number(TEXT("Ends"), 0.f);
	FRPGSpellCast Blow = RPGArtKit::MakeBlow(*Player, ERPGElement::Physical, Strikes, 180.f, ERPGBlowWeight::Heavy);
	Blow.Kind = ERPGBlowKind::Cut;
	Blow.Death = ERPGBlowDeath::Head;
	Blow.PostureScale *= Number(TEXT("ReapPosture"), 1.f);
	int32 Reaped = 0;
	for (const FMark& Each : Ripe)
	{
		AActor* Victim = Each.On.Get();
		if (!RPGSpellCombat::IsTarget(Victim))
		{
			continue;
		}
		Reaped += Each.Count;
		const FVector There = Victim->GetActorLocation();
		const FVector Way = (There - Me).GetSafeNormal2D();
		RPGMeleeFX::Cross(World, There, Way, Blow.Look);
		RPGWandFX::LifeDrain(World, There, Me);
		const TWeakObjectPtr<AActor> Weak(Victim);
		RPGSpellCombat::Hit(Blow, Victim, RPGSpellCombat::HitPoint(Me, *Victim), Way * 180.0, static_cast<float>(Each.Count));
		if (Ends > 0.f && RPGSpellCombat::IsTarget(Weak.Get()) && !RPGSpellCombat::IsHeavy(Weak.Get()))
		{
			const URPGHealthComponent* Left = URPGHealthComponent::Find(Weak.Get());
			if (Left->GetHealthFraction() < Ends)
			{
				FRPGSpellCast Last = Blow;
				Last.CritChance = 0.f;
				Last.SpellPower = 1.f;
				// More than armor and resistance can hold back.
				Last.Row.Damage = Left->GetHealth() * 6.f;
				RPGSpellCombat::Hit(Last, Weak.Get(), There, Way * 180.0);
			}
		}
	}
	RPGMeleeCombat::Feel(World, Reaped >= 3 ? ERPGBlowWeight::Finisher : ERPGBlowWeight::Heavy);
	URPGEventSubsystem::PlayCue(Player, TEXT("ReapHarvest"));
	const float Back = Debt * FMath::Min(1.f, Reaped * Number(TEXT("BackPerMark"), 0.16f));
	if (Back > 0.f)
	{
		Debt -= Back;
		Player->GetHealth()->Heal(Back);
	}
	if (Number(TEXT("KeepsPaid"), 0.f) <= 0.f)
	{
		SetPaid(0);
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the reaper reaps %d marks on %d, and wins back %.0f life"), Reaped, Ripe.Num(), Back);
	return Reaped > 0;
}

void URPGArtReaper::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Enemy)
	{
		Debt = FMath::Max(0.f, Debt - Applied);
	}
}

void URPGArtReaper::OnFilterHurt(const FRPGDamageInfo& Info, float& Amount)
{
	if (Info.SourceTeam == ERPGTeam::Enemy && Paid > 0)
	{
		Amount *= 1.f + Paid * Number(TEXT("HarmPerPay"), 0.06f);
	}
}

// --- The key ---------------------------------------------------------------------------------------------------------

bool URPGArtReaper::Press()
{
	HeldSince = RPGArtKit::Now(GetPlayer());
	NextPay = HeldSince + RPGReaperTuning::Tap;
	bPaying = false;
	return true;
}

void URPGArtReaper::Release(float Held)
{
	HeldSince = -1.0;
	if (!bPaying && Held < RPGReaperTuning::Tap && GetPlayer()->GetHealth()->IsAlive() && !Reap())
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
	}
}

void URPGArtReaper::Tick(float DeltaTime)
{
	const ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const double Now = RPGArtKit::Now(Player);
	if (!Player->GetHealth()->IsAlive())
	{
		if (Marks.Num() > 0 || Debt > 0.f || Paid > 0)
		{
			Forget();
		}
		return;
	}
	for (int32 Index = Marks.Num() - 1; Index >= 0; --Index)
	{
		if (!Marks[Index].On.IsValid() || Now >= Marks[Index].Until)
		{
			Unmark(Index);
		}
	}
	if (Paid > 0 && Now >= PaidUntil)
	{
		// The time is up. What was not reaped is gone.
		SetPaid(0);
		Debt = 0.f;
	}
	if (HeldSince >= 0.0 && Now >= NextPay)
	{
		bPaying = true;
		NextPay = Now + Number(TEXT("PayEvery"), 0.55f);
		if (Paid < FMath::RoundToInt32(Number(TEXT("MostPaid"), 4.f)))
		{
			PayLife();
		}
	}
}

void URPGArtReaper::Describe(FRPGArtView& View) const
{
	for (const FMark& Each : Marks)
	{
		View.Gathered += Each.Count;
		View.bPrimed |= IsRipe(Each) && (Each.Count >= 3 || Debt > 0.f);
	}
	View.Most = FMath::Max(9, View.Gathered);
	View.Charge = Paid / FMath::Max(1.f, Number(TEXT("MostPaid"), 4.f));
	View.RefusedAt = FMath::Max(View.RefusedAt, RefusedAt);
}

float URPGArtReaper::WantsKey(const AActor& Prey) const
{
	const URPGHealthComponent* Health = GetPlayer()->GetHealth();
	int32 Ripe = 0;
	for (const FMark& Each : Marks)
	{
		Ripe += IsRipe(Each) ? Each.Count : 0;
	}
	if (Ripe >= 3)
	{
		return 0.1f;
	}
	// Whoever is healthy and has somebody in reach pays once.
	const bool bNear = FVector::Dist2D(GetPlayer()->GetActorLocation(), Prey.GetActorLocation()) < 520.0;
	return bNear && Paid == 0 && Health->GetHealthFraction() > 0.7f ? RPGReaperTuning::Tap + 0.15f : -1.f;
}
