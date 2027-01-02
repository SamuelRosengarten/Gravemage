#include "Classes/RPGArtMage.h"

#include "Classes/RPGArtTools.h"
#include "Classes/RPGClassArtComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellGroundArea.h"
#include "Magic/RPGSpellProjectile.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGArtMageTuning
{
	constexpr int32 MostSigils = 3;
	/** A strike, and an attack of the wand that goes on for a while, leave no more than one sigil in this time. */
	constexpr double StrikeInterval = 0.25;
	constexpr double SkillInterval = 2.0;
	constexpr double FieldInterval = 6.0;
	constexpr float LightSize = 34.f;
	constexpr float LightRadius = 62.f;
	constexpr float LightHeight = 34.f;
	/** Of the walking speed while the hands are raised. */
	constexpr float RaisedWalk = 0.35f;
	constexpr float Recovery = 0.18f;
	/** After the first part of a spell of three. */
	constexpr float ThenDelay = 0.45f;
	constexpr float AgainDelay = 0.4f;
	constexpr double ArmSeconds = 0.6;
	constexpr double SignInterval = 0.9;
	constexpr float TrapRadius = 130.f;
	constexpr float PlantRange = 900.f;
	/** Above the ground, for what flies. */
	constexpr double FlightHeight = 80.0;
	constexpr float BotReach = 900.f;
}

void URPGArtMage::Begin()
{
	RPGSigils::Load();
}

void URPGArtMage::End()
{
	EndRaise();
	Clear();
	Planted.Reset();
}

void URPGArtMage::BeginPath(FName PathId)
{
	EndRaise();
	Planted.Reset();
}

void URPGArtMage::OnRest()
{
	EndRaise();
	Clear();
	Planted.Reset();
}

// ---------------------------------------------------------------------------------------------------------------------
// Sigils

TArray<ERPGElement> URPGArtMage::ListElements() const
{
	TArray<ERPGElement> Elements;
	for (const FSigil& Sigil : Sigils)
	{
		Elements.Add(Sigil.Element);
	}
	while (Has(TEXT("Ink")) && Elements.Num() > 0 && Elements.Num() < RPGArtMageTuning::MostSigils)
	{
		const ERPGElement Last = Elements.Last();
		Elements.Add(Last);
	}
	return Elements;
}

const FRPGSigilRow* URPGArtMage::FindSpell() const
{
	return RPGSigils::Find(ListElements());
}

void URPGArtMage::AddSigil(ERPGElement Element)
{
	while (Sigils.Num() >= RPGArtMageTuning::MostSigils)
	{
		DropSigil(0);
	}
	FSigil Sigil;
	Sigil.Element = Element;
	Sigil.Born = GetPlayer()->GetWorld()->GetTimeSeconds();
	Sigils.Add(Sigil);
	RPGArt::Cue(*GetPlayer(), TEXT("SigilGathered"));
	ShowSigils();
	if (Sigils.Num() == RPGArtMageTuning::MostSigils)
	{
		RPGArt::Glitter(*GetPlayer(), FRPGFXLook(Element), 6);
	}
}

void URPGArtMage::DropSigil(int32 Index)
{
	if (const ARPGMageCharacter* Player = GetPlayer())
	{
		RPGArt::EndCircle(*Player, Sigils[Index].Light);
	}
	Sigils.RemoveAt(Index);
}

void URPGArtMage::Clear()
{
	while (Sigils.Num() > 0)
	{
		DropSigil(Sigils.Num() - 1);
	}
}

void URPGArtMage::ShowSigils()
{
	using namespace RPGArtMageTuning;
	const ARPGMageCharacter* Player = GetPlayer();
	for (int32 Index = 0; Index < Sigils.Num(); ++Index)
	{
		RPGArt::EndCircle(*Player, Sigils[Index].Light);
		Sigils[Index].Light = RPGArt::Circle(*Player, ERPGFXSheet::Arcane, FRPGFXLook(Sigils[Index].Element), LightSize, LightRadius, LightHeight, Index, Sigils.Num());
	}
}

void URPGArtMage::OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGArtMageTuning;
	// Some fields do not push. They count as well, but what burns or bleeds after a strike does not.
	const bool bPushes = !Info.Knockback.IsNearlyZero();
	if (Info.Posture <= 0.f || RPGArt::IsOwn(*this, Info) || (Info.Blow > 0 && !bPushes) || !GetPlayer())
	{
		return;
	}
	const double Now = GetPlayer()->GetWorld()->GetTimeSeconds();
	if (Info.Blow > 0)
	{
		if (Now >= NextStrike)
		{
			NextStrike = Now + StrikeInterval;
			AddSigil(Info.Element);
		}
		return;
	}
	// The wand's own attack, and what is merged into it: one for each element, however many it hits.
	double& Last = Left.FindOrAdd(Info.Element, -1000.0);
	if (Now - Last >= (bPushes ? SkillInterval : FieldInterval))
	{
		Last = Now;
		AddSigil(Info.Element);
	}
}

void URPGArtMage::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	// Only a wound. What was dodged or blocked takes nothing.
	if (Applied > 0.f && Info.SourceTeam == ERPGTeam::Enemy && Sigils.Num() > 0 && !Has(TEXT("Steadfast")))
	{
		DropSigil(0);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// The art

bool URPGArtMage::GoesOn() const
{
	return Planted.Num() > 0 && Sigils.IsEmpty() && LoosesAt < 0.0;
}

bool URPGArtMage::PayInk()
{
	ARPGMageCharacter* Player = GetPlayer();
	URPGHealthComponent* Health = Player->GetHealth();
	const int32 Missing = Has(TEXT("Ink")) ? RPGArtMageTuning::MostSigils - Sigils.Num() : 0;
	const float Price = Missing * Number(TEXT("InkLife"), 0.07f) * Health->GetMaxHealth();
	if (Price <= 0.f)
	{
		return true;
	}
	if (Health->GetHealth() <= Price + 1.f)
	{
		return false;
	}
	FRPGDamageInfo Wound;
	// Armor does not make the ink cheaper, and no protection makes it free.
	Wound.Amount = Price * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
	Wound.SourceTeam = ERPGTeam::Neutral;
	Wound.SourceId = GetRow().Id;
	Wound.HitLocation = Player->GetActorLocation();
	Wound.Instigator = Player;
	const bool bProtected = Health->IsInvulnerable();
	Health->SetInvulnerable(false);
	Health->ApplyDamage(Wound);
	Health->SetInvulnerable(bProtected);
	return Health->IsAlive();
}

bool URPGArtMage::Press()
{
	using namespace RPGArtMageTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (GoesOn())
	{
		for (int32 Index = Planted.Num() - 1; Index >= 0; --Index)
		{
			SetOff(Index);
		}
		return true;
	}
	const FRPGSigilRow* Spell = FindSpell();
	if (!Spell || LoosesAt >= 0.0 || !PayInk())
	{
		return false;
	}
	const float WindUp = FMath::Max(0.1f, Number(TEXT("WindUp"), 0.4f));
	LoosesAt = Player->GetWorld()->GetTimeSeconds() + WindUp;
	Player->FaceAim(WindUp + Recovery);
	// Until it is loosed a roll drops it.
	Player->Commit(WindUp, WindUp + Recovery, RaisedWalk);
	RPGArt::FillHands(*Player, RaisedWalk);
	Player->GetVisual()->PlayBlow(TEXT("Heavy"), TEXT("Cast"), WindUp / URPGVisualComponent::BlowFraction, WindUp);
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
	{
		FX->BeginCast(Player->GetActorLocation() + Player->GetAimDirection() * 55.f, FRPGFXLook(Spell->Spell.Element, Sigils.Last().Element), WindUp, 1.f + 0.3f * Sigils.Num());
	}
	return true;
}

void URPGArtMage::EndRaise()
{
	if (LoosesAt >= 0.0)
	{
		LoosesAt = -1.0;
		if (ARPGMageCharacter* Player = GetPlayer())
		{
			RPGArt::FreeHands(*Player);
		}
	}
}

void URPGArtMage::OnRoll()
{
	if (LoosesAt >= 0.0)
	{
		// The sigils stay, and it can be raised again as soon as the roll is over.
		EndRaise();
		GetHost()->Hasten(GetCooldown());
	}
}

void URPGArtMage::Tick(float DeltaTime)
{
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const double Now = Player->GetWorld()->GetTimeSeconds();
	if (RPGArt::IsFallen(*Player))
	{
		EndRaise();
		return;
	}
	if (LoosesAt >= 0.0)
	{
		if (Now >= LoosesAt)
		{
			Loose();
		}
	}
	else
	{
		// Not while they are being raised.
		const double Seconds = Number(TEXT("SigilSeconds"), 9.f);
		const int32 Before = Sigils.Num();
		for (int32 Index = Sigils.Num() - 1; Index >= 0; --Index)
		{
			if (Now - Sigils[Index].Born > Seconds)
			{
				DropSigil(Index);
			}
		}
		if (Sigils.Num() != Before)
		{
			ShowSigils();
		}
	}
	TickPlanted();
}

void URPGArtMage::Loose()
{
	using namespace RPGArtMageTuning;
	ARPGMageCharacter* Player = GetPlayer();
	EndRaise();
	const FRPGSigilRow* Spell = FindSpell();
	if (!Spell)
	{
		return;
	}
	const float Scale = Number(TEXT("Power"), 1.f);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: art, %s (%s), %d sigils"), *Spell->DisplayName, *Spell->Id.ToString(), Sigils.Num());
	const FSigil Last = Sigils.Last();
	TSet<ERPGElement> Different;
	for (const FSigil& Sigil : Sigils)
	{
		Different.Add(Sigil.Element);
	}
	Clear();
	if (Different.Num() == MostSigils && Number(TEXT("Motley"), 0.f) > 0.f)
	{
		Player->GetStats()->RestoreMana(Player->GetStats()->GetMaxMana() * Number(TEXT("Motley"), 0.f));
	}
	if (Has(TEXT("Keep")))
	{
		AddSigil(Last.Element);
	}
	if (Has(TEXT("Plant")))
	{
		Plant(*Spell, Scale);
		return;
	}
	AActor* First = RPGMeleeCombat::FindAimed(*Player, FMath::Max(400.f, Spell->Spell.Range));
	const FVector Direction = Player->GetAimDirection();
	FVector Target = Spell->bAtSelf ? RPGArt::GetFeet(*Player) : RPGArt::GetAimedGround(*Player, Spell->Spell.Range);
	// With a stick the cursor is always far away. Whoever is meant is meant.
	if (First && !Spell->bAtSelf && FVector::Dist2D(First->GetActorLocation(), Target) < 350.0)
	{
		Target = RPGTerrain::Drop(Player, First->GetActorLocation());
	}
	SendOut(*Spell, Player->GetActorLocation() + FVector(0.0, 0.0, 10.0), Direction, Target, First, true, Scale);
}

// ---------------------------------------------------------------------------------------------------------------------
// The spells

FRPGSpellCast URPGArtMage::MakeSpell(const URPGClassArt& Art, const FRPGSigilRow& Spell, float Scale)
{
	FRPGSpellRow Base = Spell.Spell;
	Base.Id = Art.GetRow().Id;
	Base.Family = ERPGWeaponFamily::Wand;
	const bool bHeavy = Base.Damage >= 1.f;
	FRPGSpellCast Attack = RPGArt::MakeCast(Art, Base, Spell.Spell.Damage * Scale, ERPGBlowKind::Bolt, bHeavy ? ERPGBlowWeight::Heavy : ERPGBlowWeight::Light);
	Attack.PostureScale *= Spell.Posture * Art.Number(TEXT("Posture"), 1.f);
	return Attack;
}

void URPGArtMage::SendOut(const FRPGSigilRow& Spell, const FVector& Origin, const FVector& Direction, const FVector& Target, AActor* First, bool bFromHand, float Scale)
{
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = Player->GetWorld();
	const FRPGSpellCast Attack = MakeSpell(*this, Spell, Scale);
	// Before it strikes, because then there may be nobody left.
	const FVector ThenAt = First && !Spell.bAtSelf ? RPGTerrain::Drop(Player, First->GetActorLocation()) : Target;
	RPGSpellCombat::RememberLook(Attack, World);
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
	{
		FX->CastFlash(Origin + (bFromHand ? Direction * 55.f : FVector::ZeroVector), Direction, Attack.Look, 1.5f);
		FX->Shake(0.35f);
	}
	// On top of what the elements sound like by themselves.
	URPGEventSubsystem::PlayCueAt(Player, TEXT("SigilLoosed"), Origin);

	switch (Attack.Row.Shape)
	{
	case ERPGSpellShape::Projectile:
	{
		const int32 Shots = FMath::Clamp(Attack.Row.Count, 1, 9);
		for (int32 Index = 0; Index < Shots; ++Index)
		{
			const float Yaw = (Index - (Shots - 1) * 0.5f) * Attack.Row.FanDegrees;
			ARPGSpellProjectile::Launch(World, Attack, Origin, Direction.RotateAngleAxis(Yaw, FVector::UpVector), nullptr, !bFromHand);
		}
		break;
	}
	case ERPGSpellShape::Beam:
		RPGSpellCombat::BeamLine(Attack, World, Origin, Origin + Direction * (bFromHand ? 55.f : 0.f), Direction, Player, 0.3f);
		break;
	case ERPGSpellShape::Chain:
		if (First)
		{
			RPGSpellCombat::Chain(Attack, World, Origin, First, Direction);
		}
		else if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
		{
			// Nobody there: it cracks into the ground.
			FX->Lightning(Origin, Target, Attack.Look, 9.f);
			FX->Explosion(Target, 70.f, Attack.Look, 1.f);
		}
		break;
	case ERPGSpellShape::GroundArea:
		ARPGSpellGroundArea::Open(World, Attack, Target, !bFromHand);
		break;
	default:
	{
		const FVector Center = Target + FVector(0.0, 0.0, RPGArtMageTuning::FlightHeight);
		if (Attack.Row.Element == ERPGElement::Lightning)
		{
			if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Player))
			{
				FX->Lightning(Center + FVector(0.0, 0.0, 900.0), Target, Attack.Look, 16.f);
			}
		}
		RPGSpellCombat::Nova(Attack, World, Center, Direction);
		if (Spell.Freeze > 0.f)
		{
			for (const TWeakObjectPtr<AActor>& Caught : RPGSpellCombat::FindTargets(World, Center, Attack.Row.Radius))
			{
				URPGFrostSlowComponent::Freeze(Caught.Get(), Spell.Freeze, Attack.Row.Color);
			}
		}
		break;
	}
	}
	if (!Spell.Then.IsNone())
	{
		Follow(Spell, ThenAt, Direction, Scale);
	}
}

void URPGArtMage::Follow(const FRPGSigilRow& Spell, const FVector& Target, const FVector& Direction, float Scale)
{
	using namespace RPGArtMageTuning;
	const int32 Times = 1 + FMath::Clamp(FMath::RoundToInt32(Number(TEXT("ThenAgain"), 0.f)), 0, 2);
	UWorld* World = GetPlayer()->GetWorld();
	for (int32 Index = 0; Index < Times; ++Index)
	{
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Id = Spell.Then, Target, Direction, Scale]()
		{
			const ARPGMageCharacter* Player = GetPlayer();
			if (const FRPGSigilRow* Then = Player ? RPGSigils::Find(Id) : nullptr)
			{
				RPGSpellCombat::CastAt(MakeSpell(*this, *Then, Scale), Player->GetWorld(), Target + FVector(0.0, 0.0, FlightHeight), Direction, nullptr, 4);
			}
		}), ThenDelay + AgainDelay * Index, false);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// In the ground

void URPGArtMage::Plant(const FRPGSigilRow& Spell, float Scale)
{
	using namespace RPGArtMageTuning;
	ARPGMageCharacter* Player = GetPlayer();
	const double Now = Player->GetWorld()->GetTimeSeconds();
	while (Planted.Num() >= FMath::Max(1, FMath::RoundToInt32(Number(TEXT("Traps"), 2.f))))
	{
		Planted.RemoveAt(0);
	}
	FPlanted Trap;
	Trap.Spell = Spell.Id;
	Trap.Ground = RPGArt::GetAimedGround(*Player, PlantRange);
	Trap.Scale = Scale;
	Trap.ArmedAt = Now + ArmSeconds;
	Trap.EndsAt = Now + Number(TEXT("TrapSeconds"), 20.f);
	Planted.Add(Trap);
	RPGArt::Ring(*Player, Trap.Ground, TrapRadius, FRPGFXLook(Spell.Spell.Element), 0.4f);
	URPGEventSubsystem::PlayCueAt(Player, TEXT("VoidOpen"), Trap.Ground);
}

void URPGArtMage::TickPlanted()
{
	using namespace RPGArtMageTuning;
	const ARPGMageCharacter* Player = GetPlayer();
	const double Now = Player->GetWorld()->GetTimeSeconds();
	for (int32 Index = Planted.Num() - 1; Index >= 0; --Index)
	{
		FPlanted& Trap = Planted[Index];
		if (Now >= Trap.EndsAt)
		{
			Planted.RemoveAt(Index);
			continue;
		}
		const FRPGSigilRow* Spell = RPGSigils::Find(Trap.Spell);
		ARPGFXField* Field = ARPGFXField::Get(Player);
		if (Spell && Field && Field->HasArt() && Now >= Trap.NextSign)
		{
			Trap.NextSign = Now + SignInterval;
			RPGFX::SpellMark(*Field, Trap.Ground, TrapRadius, FRPGFXLook(Spell->Spell.Element, Spell->Sigils.Last()), static_cast<float>(SignInterval) * 1.3f);
		}
		if (Now >= Trap.ArmedAt && RPGSpellCombat::FindTargets(Player->GetWorld(), Trap.Ground, TrapRadius).Num() > 0)
		{
			SetOff(Index);
		}
	}
}

void URPGArtMage::SetOff(int32 Index)
{
	const FPlanted Trap = Planted[Index];
	Planted.RemoveAt(Index);
	const FRPGSigilRow* Spell = RPGSigils::Find(Trap.Spell);
	if (!Spell)
	{
		return;
	}
	UWorld* World = GetPlayer()->GetWorld();
	const FVector Origin = Trap.Ground + FVector(0.0, 0.0, RPGArtMageTuning::FlightHeight);
	AActor* First = RPGSpellCombat::FindNearest(World, Origin, FMath::Min(700.f, FMath::Max(400.f, Spell->Spell.Range)), TArray<const AActor*>());
	FVector Direction = First ? (First->GetActorLocation() - Origin).GetSafeNormal2D() : FVector::ZeroVector;
	Direction = Direction.IsNearlyZero() ? GetPlayer()->GetActorForwardVector() : Direction;
	SendOut(*Spell, Origin, Direction, Trap.Ground, First, false, Trap.Scale);
}

// ---------------------------------------------------------------------------------------------------------------------
// For others

void URPGArtMage::Describe(FRPGArtView& View) const
{
	View.Gathered = Sigils.Num();
	View.Most = RPGArtMageTuning::MostSigils;
	for (const FSigil& Sigil : Sigils)
	{
		View.Colors.Add(FRPGFXLook::ElementColor(Sigil.Element));
	}
	View.bPrimed = Sigils.Num() == RPGArtMageTuning::MostSigils || GoesOn();
	const FRPGSigilRow* Spell = FindSpell();
	View.Words = Spell ? Spell->DisplayName : GoesOn() ? FString(TEXT("Set them off")) : FString();
}

float URPGArtMage::GetBotHold(const FRPGArtMoment& Moment) const
{
	const bool bReady = GoesOn() ? false : Sigils.Num() == RPGArtMageTuning::MostSigils;
	return bReady && Moment.Prey && Moment.Distance < RPGArtMageTuning::BotReach && Moment.BlowFalls > 0.8f ? 0.05f : -1.f;
}
