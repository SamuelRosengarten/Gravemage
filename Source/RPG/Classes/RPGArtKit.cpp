#include "Classes/RPGArtKit.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "Player/RPGMageCharacter.h"

const FName RPGArtKit::Source(TEXT("Art"));

namespace RPGArtKitTuning
{
	/** StrikePower of RPGWandBeltComponent.cpp. */
	constexpr float StrikePower = 1.2f;
	constexpr float PlainStrike = 20.f;
}

const FRPGItemRow* RPGArtKit::FindWeapon(const ARPGMageCharacter& Player)
{
	for (UActorComponent* Component : Player.GetComponents())
	{
		if (const IRPGWandSource* Bag = Cast<IRPGWandSource>(Component))
		{
			return Bag->GetBeltWand(0);
		}
	}
	return nullptr;
}

FRPGSpellCast RPGArtKit::MakeBlow(const ARPGMageCharacter& Player, ERPGElement Element, float Strikes, float Knockback, ERPGBlowWeight Weight)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Player);
	const FRPGClassRow* Class = RPGClasses::FindRow(&Player);
	// The strike of a class is the attack of the first weapon it ever had.
	const FRPGItemRow* First = Data && Class && Class->StartWeapons.Num() > 0 ? Data->FindItem(Class->StartWeapons[0]) : nullptr;
	const FRPGSpellRow* Strike = First ? Data->FindSpell(First->Wand.SpellId) : nullptr;
	const FRPGItemRow* Weapon = FindWeapon(Player);
	const URPGStatsComponent* Stats = Player.GetStats();
	const auto GetTotal = [Stats, Weapon](ERPGStat Stat) { return Stats->GetStat(Stat) + (Weapon ? Weapon->Stats.FindRef(Stat) : 0.f); };

	FRPGSpellCast Spell;
	Spell.Row.Id = Source;
	Spell.Row.Shape = ERPGSpellShape::Slam;
	Spell.Row.Element = Element;
	Spell.Row.Damage = (Strike ? Strike->Damage : RPGArtKitTuning::PlainStrike) * Strikes;
	Spell.Row.Knockback = Knockback;
	Spell.Row.Color = FRPGFXLook::ElementColor(Element);
	Spell.Look = FRPGFXLook(Element);
	Spell.WandId = Source;
	Spell.Caster = const_cast<ARPGMageCharacter*>(&Player);
	Spell.SpellPower = FMath::Max(0.f, GetTotal(ERPGStat::SpellPower)) * RPGArtKitTuning::StrikePower;
	Spell.CritChance = FMath::Clamp(GetTotal(ERPGStat::CritChance), 0.f, 1.f);
	Spell.CritDamage = FMath::Max(1.f, GetTotal(ERPGStat::CritDamage));
	Spell.AfflictionPower = Stats->GetStat(ERPGStat::AfflictionPower);
	Spell.PostureScale = FMath::Max(0.1f, 1.f + Stats->GetStat(ERPGStat::PostureDamage));
	Spell.Kind = ERPGBlowKind::Bolt;
	Spell.Weight = Weight;
	return Spell;
}

bool RPGArtKit::Pay(ARPGMageCharacter& Player, float Amount)
{
	URPGStatsComponent* Stats = Player.GetStats();
	return Amount <= 0.f || Stats->TrySpendMana(Stats->GetPrice(Amount));
}

FVector RPGArtKit::GetGround(const AActor& Who)
{
	const FVector Here = Who.GetActorLocation();
	return RPGTerrain::Drop(&Who, Here - FVector(0.0, 0.0, Who.GetSimpleCollisionHalfHeight()));
}

ARPGFXField* RPGArtKit::GetField(const UObject* WorldContext)
{
	ARPGFXField* Field = ARPGFXField::Get(WorldContext);
	return Field && Field->HasArt() ? Field : nullptr;
}

FRPGFXHandle RPGArtKit::AddSign(const AActor& Over, ERPGFXSheet Sheet, int32 Frame, int32 Frames, ERPGFXRamp Ramp, float Size, float Above)
{
	ARPGFXField* Field = GetField(&Over);
	if (!Field || !Over.GetRootComponent())
	{
		return FRPGFXHandle();
	}
	FRPGFXSprite Sign;
	Sign.Sheet = Sheet;
	Sign.SetRamps(Ramp, ERPGFXRamp::White);
	Sign.SetFrames(Frame, Frames, Frames > 1 ? 9.f : 0.f);
	Sign.Follow = Over.GetRootComponent();
	Sign.Location = FVector(0.0, 0.0, Over.GetSimpleCollisionHalfHeight() + Above);
	Sign.SetSize(Size);
	Sign.Lifetime = 0.f;
	Sign.FadeIn = 0.1f;
	Sign.Glow = 1.3f;
	Sign.Pull = 60.f;
	Sign.Importance = ERPGFXImportance::Key;
	return Field->Spawn(Sign);
}

double RPGArtKit::Now(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetTimeSeconds() : 0.0;
}
