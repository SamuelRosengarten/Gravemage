#include "Magic/RPGCombo.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "JsonObjectConverter.h"
#include "Magic/RPGSpellCombat.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGComboRows
{
	static TArray<FRPGComboRow> Rows;
	/** Attacks that take longer to raise than this are heavy. */
	constexpr float HeavyWindUp = 0.12f;
	constexpr float HeavyShot = 40.f;
	constexpr float RecoilPerCopy = 1.6f;
	constexpr float LongestRecoil = 420.f;
}

void RPGCombo::Load()
{
	RPGComboRows::Rows.Reset();
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data/Combos.json");
	FString Text;
	TArray<TSharedPtr<FJsonValue>> Values;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Values))
	{
		UE_LOG(LogRPG, Error, TEXT("Combos.json is missing or not valid. Every strike is the same"));
		return;
	}
	for (const TSharedPtr<FJsonValue>& Value : Values)
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		FRPGComboRow Row;
		FText Reason;
		if (!Value.IsValid() || !Value->TryGetObject(Object) || !FJsonObjectConverter::JsonObjectToUStruct(Object->ToSharedRef(), &Row, 0, 0, false, &Reason)
			|| Row.Blows.IsEmpty())
		{
			UE_LOG(LogRPG, Error, TEXT("Combos.json: a row cannot be read. %s"), *Reason.ToString());
			continue;
		}
		RPGComboRows::Rows.Add(MoveTemp(Row));
	}
	UE_LOG(LogRPG, Log, TEXT("Loaded %d rows from Combos.json"), RPGComboRows::Rows.Num());
}

const FRPGComboRow* RPGCombo::Find(ERPGWeaponFamily Family)
{
	return RPGComboRows::Rows.FindByPredicate([Family](const FRPGComboRow& Row) { return Row.Family == Family; });
}

FRPGSpellRow RPGCombo::MakeRow(const FRPGSpellRow& Strike, const FRPGBlowRow& Blow)
{
	FRPGSpellRow Row = Strike;
	Row.Shape = Blow.Shape;
	Row.Cooldown = Blow.Time;
	Row.CastTime = Blow.WindUp;
	Row.Damage *= Blow.Damage;
	Row.Count = FMath::Max(1, Blow.Hits);
	Row.TickInterval = Blow.HitInterval;
	Row.Range = Blow.Reach > 0.f ? Blow.Reach : Row.Range;
	Row.Radius = Blow.Radius > 0.f ? Blow.Radius : Row.Radius;
	Row.Speed = Blow.Speed > 0.f ? Blow.Speed : Row.Speed;
	Row.Arc = Blow.Arc;
	Row.Knockback = Blow.Knockback;
	Row.Recoil = Blow.Recoil;
	return Row;
}

int32 RPGCombo::CountCopies(const FRPGSpellRow& Row)
{
	int32 Most = 1;
	for (const FName& Id : Row.Ingredients)
	{
		int32 Same = 0;
		for (const FName& Other : Row.Ingredients)
		{
			Same += Other == Id ? 1 : 0;
		}
		Most = FMath::Max(Most, Same);
	}
	return Most;
}

float RPGCombo::GetRecoil(const FRPGSpellRow& Row)
{
	return FMath::Min(RPGComboRows::LongestRecoil, FMath::Max(0.f, Row.Recoil) * (1.f + RPGComboRows::RecoilPerCopy * (CountCopies(Row) - 1)));
}

void RPGCombo::Dress(FRPGSpellCast& Spell, const FRPGBlowRow& Blow)
{
	Spell.Kind = Blow.Kind;
	Spell.Weight = Blow.Weight;
	Spell.Death = Blow.Death;
	Spell.Step = Blow.Step;
	Spell.bThrough = Blow.bThrough;
	Spell.Split = Blow.Split;
	Spell.SplitDamage = Blow.SplitDamage;
	Spell.CritChance = Blow.bCritical ? 1.f : Spell.CritChance;
}

void RPGCombo::Dress(FRPGSpellCast& Spell)
{
	const FRPGSpellRow& Row = Spell.Row;
	Spell.bByHand = false;
	Spell.bThrough = false;
	Spell.Split = 0.f;
	Spell.Kind = ERPGBlowKind::Bolt;
	Spell.Weight = Row.Damage >= RPGComboRows::HeavyShot ? ERPGBlowWeight::Heavy : ERPGBlowWeight::Light;
	Spell.Death = ERPGBlowDeath::None;
	switch (Row.Shape)
	{
	case ERPGSpellShape::Swing:
		Spell.Kind = ERPGBlowKind::Cut;
		Spell.Weight = Row.CastTime >= RPGComboRows::HeavyWindUp ? ERPGBlowWeight::Heavy : ERPGBlowWeight::Medium;
		Spell.Death = Spell.Weight == ERPGBlowWeight::Heavy ? ERPGBlowDeath::Halves : ERPGBlowDeath::None;
		break;
	case ERPGSpellShape::Slam:
	case ERPGSpellShape::Leap:
		// Daggers come down point first.
		Spell.Kind = Row.Family == ERPGWeaponFamily::Dagger ? ERPGBlowKind::Stab : ERPGBlowKind::Slam;
		Spell.Weight = ERPGBlowWeight::Heavy;
		Spell.Death = Row.Family == ERPGWeaponFamily::Dagger ? ERPGBlowDeath::Head : ERPGBlowDeath::Crushed;
		break;
	case ERPGSpellShape::Whirl:
		Spell.Kind = ERPGBlowKind::Spin;
		Spell.Weight = ERPGBlowWeight::Light;
		break;
	case ERPGSpellShape::Lunge:
		Spell.Kind = Row.Family == ERPGWeaponFamily::SwordShield ? ERPGBlowKind::Bash : ERPGBlowKind::Stab;
		Spell.Weight = Row.Family == ERPGWeaponFamily::SwordShield || Row.Family == ERPGWeaponFamily::Scythe ? ERPGBlowWeight::Heavy : ERPGBlowWeight::Medium;
		Spell.Kind = Row.Family == ERPGWeaponFamily::Scythe ? ERPGBlowKind::Cut : Spell.Kind;
		Spell.Death = Row.Family == ERPGWeaponFamily::Scythe ? ERPGBlowDeath::Halves : Spell.Death;
		break;
	case ERPGSpellShape::Guard:
		Spell.Kind = ERPGBlowKind::Bash;
		Spell.Weight = ERPGBlowWeight::Heavy;
		break;
	default:
		break;
	}
	if (Row.Execute > 0.f)
	{
		// The executioner's work
		Spell.Weight = ERPGBlowWeight::Finisher;
		Spell.Death = ERPGBlowDeath::Head;
	}
}
