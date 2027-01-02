#include "Classes/RPGArtSummoner.h"

#include "Classes/RPGArtKit.h"
#include "Classes/RPGServant.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGSpellCombat.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGSummonerTuning
{
	/** Shorter than this is a tap. */
	constexpr float Hold = 0.28f;
	constexpr int32 MostServants = 6;
	constexpr int32 MostCorpses = 8;
	/** How close to the cursor something has to be to be meant. */
	constexpr double ServantReach = 95.0;
	constexpr double CorpseReach = 260.0;
	constexpr float SendRange = 1400.f;
	constexpr int32 KnellBlow = 3;
	/** Of the enemy whose body it was. */
	constexpr float BaseHalfHeight = 55.f;
	constexpr float BaseRadius = 30.f;
	/** Large bodies make tougher servants, within limits. */
	constexpr float SmallestBody = 0.8f;
	constexpr float LargestBody = 1.45f;
	/** A servant that bursts half dead does so much less. */
	constexpr float LeastBurst = 0.55f;
	constexpr float BurstPush = 620.f;
}

void URPGArtSummoner::End()
{
	OnRest();
}

void URPGArtSummoner::BeginPath(FName PathId)
{
	OnRest();
}

void URPGArtSummoner::OnRest()
{
	Dismiss();
	for (int32 Index = Corpses.Num() - 1; Index >= 0; --Index)
	{
		TakeCorpse(Index, false);
	}
	PressedAt = -1.0;
}

void URPGArtSummoner::Dismiss()
{
	for (const TWeakObjectPtr<ARPGServant>& Each : Servants)
	{
		if (ARPGServant* Servant = Each.Get())
		{
			Servant->Fall(false);
		}
	}
	Servants.Reset();
}

int32 URPGArtSummoner::GetMost() const
{
	return FMath::Clamp(FMath::RoundToInt32(Number(TEXT("Most"), 3.f)), 1, RPGSummonerTuning::MostServants);
}

TArray<ARPGServant*> URPGArtSummoner::ListServants() const
{
	TArray<ARPGServant*> Standing;
	for (const TWeakObjectPtr<ARPGServant>& Each : Servants)
	{
		if (ARPGServant* Servant = Each.Get(); Servant && Servant->IsStanding())
		{
			Standing.Add(Servant);
		}
	}
	return Standing;
}

// --- The dead --------------------------------------------------------------------------------------------------------

void URPGArtSummoner::OnKill(const FRPGEnemyKilledEvent& Event)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(GetPlayer());
	const FRPGEnemyRow* Dead = Data ? Data->FindEnemy(Event.EnemyId) : nullptr;
	const IRPGCampMember* Member = Cast<IRPGCampMember>(Event.Enemy.Get());
	static const FName Crows(TEXT("CrowSwarm"));
	// Neither bosses nor anybody with a name, and nothing that never walked.
	if (!Dead || Event.bBoss || Dead->MoveSpeed <= 0.f || Dead->GetVisualId() == Crows || (Member && !Member->GetTitle().IsEmpty()))
	{
		return;
	}
	if (Corpses.Num() >= RPGSummonerTuning::MostCorpses)
	{
		TakeCorpse(0, false);
	}
	FCorpse& Corpse = Corpses.AddDefaulted_GetRef();
	Corpse.EnemyId = Event.EnemyId;
	Corpse.Ground = RPGTerrain::Drop(GetPlayer(), Event.Location);
	Corpse.Body = Event.Enemy;
	Corpse.Yaw = Event.Enemy.IsValid() ? static_cast<float>(Event.Enemy->GetActorRotation().Yaw) : 0.f;
	Corpse.Until = RPGArtKit::Now(GetPlayer()) + Number(TEXT("CorpseSeconds"), 16.f);
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		FRPGFXSprite Wisp;
		Wisp.Sheet = ERPGFXSheet::Wisp;
		Wisp.SetRamps(ERPGFXRamp::Frost, ERPGFXRamp::White);
		Wisp.SetFrames(0, 4, 8.f);
		Wisp.Location = Corpse.Ground + FVector(0.0, 0.0, 34.0);
		Wisp.SetSize(46.f);
		Wisp.Lifetime = 0.f;
		Wisp.Delay = 0.4f;
		Wisp.FadeIn = 0.3f;
		Wisp.Glow = 1.5f;
		Wisp.Pull = 40.f;
		Wisp.Importance = ERPGFXImportance::Key;
		Corpse.Sign = Field->Spawn(Wisp);
	}
}

void URPGArtSummoner::TakeCorpse(int32 Index, bool bHideBody)
{
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		Field->Release(Corpses[Index].Sign, 0.25f);
	}
	if (AActor* Body = bHideBody ? Corpses[Index].Body.Get() : nullptr)
	{
		Body->SetActorHiddenInGame(true);
	}
	Corpses.RemoveAt(Index);
}

int32 URPGArtSummoner::FindCorpse() const
{
	const FVector Aim = GetPlayer()->GetAimPoint();
	const FVector Me = GetPlayer()->GetActorLocation();
	int32 AtCursor = INDEX_NONE;
	int32 Nearest = INDEX_NONE;
	double BestAim = RPGSummonerTuning::CorpseReach;
	double BestNear = Number(TEXT("CorpseReach"), 700.f);
	for (int32 Index = 0; Index < Corpses.Num(); ++Index)
	{
		const double FromAim = FVector::Dist2D(Corpses[Index].Ground, Aim);
		const double FromMe = FVector::Dist2D(Corpses[Index].Ground, Me);
		if (FromAim < BestAim)
		{
			BestAim = FromAim;
			AtCursor = Index;
		}
		if (FromMe < BestNear)
		{
			BestNear = FromMe;
			Nearest = Index;
		}
	}
	return AtCursor != INDEX_NONE ? AtCursor : Nearest;
}

bool URPGArtSummoner::RaiseCorpse(int32 Index)
{
	using namespace RPGSummonerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Player);
	const FRPGEnemyRow* Dead = Data ? Data->FindEnemy(Corpses[Index].EnemyId) : nullptr;
	if (!Dead)
	{
		TakeCorpse(Index, false);
		return false;
	}
	// Out of the list before anything bursts: whoever dies of that is put into it.
	const FVector Ground = Corpses[Index].Ground;
	const float Yaw = Corpses[Index].Yaw;
	TakeCorpse(Index, true);
	TArray<ARPGServant*> Standing = ListServants();
	if (Standing.Num() >= GetMost())
	{
		// The weakest makes room, and not quietly.
		Standing.Sort([](const ARPGServant& A, const ARPGServant& B) { return A.GetLifeShare() < B.GetLifeShare(); });
		const FVector Place = Standing[0]->GetActorLocation();
		const float Share = Standing[0]->GetLifeShare();
		Standing[0]->Fall(true);
		Burst(Place, Share);
	}

	const URPGStatsComponent* Stats = Player->GetStats();
	const float Service = FMath::Max(0.2f, 1.f + Stats->GetStat(ERPGStat::SummonPower));
	const float Body = FMath::Clamp(Dead->Scale, SmallestBody, LargestBody);
	const float Size = Number(TEXT("Size"), 1.f);
	FRPGServantForm Form;
	Form.VisualId = Dead->GetVisualId();
	Form.Color = Dead->Color;
	Form.HalfHeight = BaseHalfHeight * FMath::Max(0.3f, Dead->Scale) * Size;
	Form.Radius = BaseRadius * Body * Size;
	// A model is as large as the enemy it was made for.
	const FRPGEnemyRow* Original = Dead->VisualId.IsNone() ? nullptr : Data->FindEnemy(Dead->VisualId);
	Form.VisualScale = Size * (Original && Original->Scale > 0.f ? Dead->Scale / Original->Scale : 1.f);
	Form.Health = Player->GetHealth()->GetMaxHealth() * Number(TEXT("Health"), 0.6f) * Body * Service;
	Form.Speed = Number(TEXT("Speed"), 430.f);
	Form.Strikes = Number(TEXT("Strikes"), 0.34f) * Service;
	Form.Interval = Number(TEXT("Interval"), 1.7f);
	Form.BossShare = Number(TEXT("BossShare"), 0.5f);
	Form.Seconds = Number(TEXT("Seconds"), 45.f);
	Form.bBulwark = Number(TEXT("Bulwark"), 0.f) > 0.f;

	ARPGServant* Servant = ARPGServant::Raise(*Player, Form, Ground, Yaw);
	if (!Servant)
	{
		return false;
	}
	Servants.Add(Servant);
	RPGWandFX::BloodBurst(GetWorld(), Ground + FVector(0.0, 0.0, 30.0), 110.f);
	if (ARPGFXField* Field = RPGArtKit::GetField(Player))
	{
		RPGFX::Eruption(*Field, Ground, 75.f, ERPGElement::Frost, 0.5f);
		Field->Shake(0.15f);
	}
	URPGEventSubsystem::PlayCueAt(Player, TEXT("ServantRaise"), Ground);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s is raised, %.0f health, %d of %d serve"), *Dead->Id.ToString(), Form.Health, ListServants().Num(), GetMost());
	return true;
}

void URPGArtSummoner::Burst(const FVector& Place, float Share)
{
	using namespace RPGSummonerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const float Service = FMath::Max(0.2f, 1.f + Player->GetStats()->GetStat(ERPGStat::SummonPower));
	const float Radius = Number(TEXT("BurstRadius"), 230.f);
	FRPGSpellCast Blast = RPGArtKit::MakeBlow(*Player, ERPGElement::Physical, Number(TEXT("BurstStrikes"), 1.3f) * Service * FMath::Lerp(LeastBurst, 1.f, FMath::Clamp(Share, 0.f, 1.f)),
		BurstPush, ERPGBlowWeight::Heavy);
	Blast.Kind = ERPGBlowKind::Slam;
	Blast.Death = ERPGBlowDeath::Crushed;
	Blast.Row.Radius = Radius;
	Blast.Row.Body = ERPGSpellBody::Blood;
	Blast.Row.Infusions = { ERPGElement::Physical };
	RPGWandFX::BloodBurst(GetWorld(), Place, Radius);
	RPGSpellCombat::ShowBlast(Blast, GetWorld(), Place, Radius, 1.1f);
	URPGEventSubsystem::PlayCueAt(Player, TEXT("CorpseBurst"), Place);
	const int32 Hits = RPGSpellCombat::HitArea(Blast, GetWorld(), Place, Radius, FVector::ForwardVector);
	if (const float Back = Number(TEXT("ManaBack"), 0.f); Back > 0.f)
	{
		Player->GetStats()->RestoreMana(Back);
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: a corpse bursts and hits %d"), Hits);
}

// --- The key ---------------------------------------------------------------------------------------------------------

bool URPGArtSummoner::Press()
{
	if (GetPlayer()->IsHindered())
	{
		return false;
	}
	PressedAt = RPGArtKit::Now(GetPlayer());
	bSent = false;
	return true;
}

void URPGArtSummoner::Release(float Held)
{
	if (PressedAt >= 0.0 && !bSent && GetPlayer()->GetHealth()->IsAlive())
	{
		Tap();
	}
	PressedAt = -1.0;
}

void URPGArtSummoner::Tap()
{
	using namespace RPGSummonerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const FVector Aim = Player->GetAimPoint();
	const int32 Corpse = FindCorpse();
	const double FromCorpse = Corpse == INDEX_NONE ? UE_BIG_NUMBER : FVector::Dist2D(Corpses[Corpse].Ground, Aim);
	ARPGServant* Meant = nullptr;
	double Best = FMath::Min(ServantReach, FromCorpse);
	for (ARPGServant* Servant : ListServants())
	{
		const double Distance = FVector::Dist2D(Servant->GetActorLocation(), Aim);
		if (Distance < Best)
		{
			Best = Distance;
			Meant = Servant;
		}
	}
	const auto Refuse = [this]() { RefusedAt = GetWorld()->GetRealTimeSeconds(); };
	const bool bBurstsCorpse = !Meant && Corpse != INDEX_NONE && Number(TEXT("CorpseBursts"), 0.f) > 0.f;
	if (!Meant && Corpse == INDEX_NONE)
	{
		Refuse();
		return;
	}
	if (!RPGArtKit::Pay(*Player, Number(Meant || bBurstsCorpse ? TEXT("BurstCost") : TEXT("RaiseCost"), 15.f)))
	{
		Refuse();
		return;
	}
	Player->FaceAim(0.3f);
	Player->GetVisual()->PlayBlow(TEXT("Cast"), TEXT("Cast"), 0.45f, 0.1f);
	Player->Commit(0.f, 0.3f, 0.35f);
	URPGEventSubsystem::PlayCue(Player, TEXT("BellSecondToll"));
	if (Meant)
	{
		const FVector Place = Meant->GetActorLocation();
		const float Share = Meant->GetLifeShare();
		Meant->Fall(true);
		Burst(Place, Share);
		return;
	}
	if (bBurstsCorpse)
	{
		const FVector Place = Corpses[Corpse].Ground + FVector(0.0, 0.0, 50.0);
		TakeCorpse(Corpse, true);
		Burst(Place, 1.f);
		return;
	}
	RaiseCorpse(Corpse);
	for (int32 More = FMath::RoundToInt32(Number(TEXT("AtOnce"), 1.f)) - 1; More > 0; --More)
	{
		// The others come along only while there is room for them.
		const int32 Next = ListServants().Num() < GetMost() ? FindCorpse() : INDEX_NONE;
		if (Next == INDEX_NONE)
		{
			break;
		}
		RaiseCorpse(Next);
	}
}

void URPGArtSummoner::Send()
{
	ARPGMageCharacter* Player = GetPlayer();
	if (Number(TEXT("CorpseBursts"), 0.f) > 0.f && ListServants().Num() < GetMost())
	{
		// On this path a tap is for corpses, so the key raises while it is held.
		if (const int32 Corpse = FindCorpse(); Corpse != INDEX_NONE && RPGArtKit::Pay(*Player, Number(TEXT("RaiseCost"), 20.f)))
		{
			RaiseCorpse(Corpse);
		}
	}
	const TArray<ARPGServant*> Standing = ListServants();
	if (Standing.IsEmpty())
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
		return;
	}
	AActor* Prey = RPGMeleeCombat::FindAimed(*Player, RPGSummonerTuning::SendRange);
	const FVector Aim = Player->GetAimPoint();
	for (ARPGServant* Servant : Standing)
	{
		if (Prey)
		{
			Servant->SendAt(Prey);
		}
		else
		{
			Servant->SendTo(Aim);
		}
	}
	URPGEventSubsystem::PlayCue(Player, TEXT("ServantSend"));
	if (ARPGFXField* Field = RPGArtKit::GetField(Player))
	{
		RPGFX::SpellMark(*Field, RPGTerrain::Drop(Player, Prey ? RPGArtKit::GetGround(*Prey) : FVector(Aim.X, Aim.Y, RPGArtKit::GetGround(*Player).Z)), 70.f, FRPGFXLook(ERPGElement::Frost), 0.7f);
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %d servants are sent %s"), Standing.Num(), Prey ? *FString::Printf(TEXT("at %s"), *Prey->GetName()) : TEXT("to a place"));
}

void URPGArtSummoner::OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied)
{
	// The last stroke of the chain drives them on.
	if (Info.Blow == RPGSummonerTuning::KnellBlow && !Info.Knockback.IsNearlyZero())
	{
		for (ARPGServant* Servant : ListServants())
		{
			Servant->Hurry();
		}
	}
}

void URPGArtSummoner::Tick(float DeltaTime)
{
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	if (!Player->GetHealth()->IsAlive())
	{
		if (Servants.Num() > 0 || Corpses.Num() > 0)
		{
			OnRest();
		}
		return;
	}
	const double Now = RPGArtKit::Now(Player);
	if (PressedAt >= 0.0 && !bSent && Now - PressedAt >= RPGSummonerTuning::Hold)
	{
		bSent = true;
		Send();
	}

	ARPGFXField* Field = RPGArtKit::GetField(Player);
	for (int32 Index = Corpses.Num() - 1; Index >= 0; --Index)
	{
		FCorpse& Corpse = Corpses[Index];
		if (Now >= Corpse.Until)
		{
			TakeCorpse(Index, false);
			continue;
		}
		if (const AActor* Body = Corpse.Body.Get())
		{
			const FVector There = Body->GetActorLocation();
			Corpse.Ground = RPGTerrain::Drop(Player, FVector(There.X, There.Y, Corpse.Ground.Z));
			if (FRPGFXSprite* Wisp = Field ? Field->Find(Corpse.Sign) : nullptr)
			{
				Wisp->Location = Corpse.Ground + FVector(0.0, 0.0, 34.0);
			}
		}
	}

	// Taken out first: a burst can kill, and a kill adds to the corpses.
	TArray<FVector> Bursting;
	for (int32 Index = Servants.Num() - 1; Index >= 0; --Index)
	{
		ARPGServant* Servant = Servants[Index].Get();
		if (Servant && Servant->IsStanding())
		{
			continue;
		}
		FVector Place = FVector::ZeroVector;
		if (Servant && Servant->TakeFallen(Place) && Number(TEXT("BurstsAtDeath"), 0.f) > 0.f)
		{
			Servant->SetActorHiddenInGame(true);
			Bursting.Add(Place);
		}
		Servants.RemoveAt(Index);
	}
	for (const FVector& Place : Bursting)
	{
		Burst(Place, 1.f);
	}
}

void URPGArtSummoner::Describe(FRPGArtView& View) const
{
	View.Gathered = ListServants().Num();
	View.Most = GetMost();
	View.Cost = Number(TEXT("RaiseCost"), 20.f);
	View.bPrimed = Corpses.Num() > 0 && View.Gathered < View.Most;
	View.RefusedAt = FMath::Max(View.RefusedAt, RefusedAt);
}

float URPGArtSummoner::WantsKey(const AActor& Prey) const
{
	const int32 Standing = ListServants().Num();
	const bool bPays = GetPlayer()->GetStats()->GetMana() > Number(TEXT("RaiseCost"), 20.f);
	const bool bHoldRaises = Number(TEXT("CorpseBursts"), 0.f) > 0.f;
	if (bPays && FindCorpse() != INDEX_NONE && (Standing < GetMost() || bHoldRaises))
	{
		return bHoldRaises && Standing < GetMost() ? RPGSummonerTuning::Hold + 0.1f : 0.1f;
	}
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Prey);
	// Now and then against somebody who is worth it.
	return Standing > 0 && Health && Health->GetMaxHealth() > 400.f && FMath::FRand() < 0.15f ? RPGSummonerTuning::Hold + 0.1f : -1.f;
}
