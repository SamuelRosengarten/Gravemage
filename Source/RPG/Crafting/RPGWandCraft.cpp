#include "Crafting/RPGWandCraft.h"

#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"
#include "Misc/Guid.h"

namespace RPGWandCraftTuning
{
	const TCHAR* const IdPrefix = TEXT("Wand-");
	constexpr int32 MaxNameLength = 60;
	constexpr int32 MaxPartLength = 24;
	const ERPGWandTrait AllTraits[] =
	{
		ERPGWandTrait::ThirdFree, ERPGWandTrait::Splitting, ERPGWandTrait::KillEcho, ERPGWandTrait::Blood, ERPGWandTrait::Overcharge,
		ERPGWandTrait::Leech, ERPGWandTrait::Frenzy, ERPGWandTrait::Echoing, ERPGWandTrait::Piercing, ERPGWandTrait::Keen, ERPGWandTrait::Double
	};

	/** The player has only one body, one shield and one place to stand. Copies of those would only repeat what the first one did. */
	bool CanBeCopied(ERPGSpellShape Shape)
	{
		switch (Shape)
		{
		case ERPGSpellShape::Blink:
		case ERPGSpellShape::Shield:
		case ERPGSpellShape::Beam:
		case ERPGSpellShape::Whirl:
		case ERPGSpellShape::Lunge:
		case ERPGSpellShape::Leap:
		case ERPGSpellShape::Guard:
		case ERPGSpellShape::Shelter:
		case ERPGSpellShape::Mark:
			return false;
		default:
			return true;
		}
	}

	void AddRandomTrait(FRPGWandProps& Wand, const FRPGSpellRow& Spell)
	{
		TArray<ERPGWandTrait> Free;
		for (const ERPGWandTrait Trait : AllTraits)
		{
			if (!Wand.Has(Trait) && RPGWandCraft::Suits(Trait, Spell))
			{
				Free.Add(Trait);
			}
		}
		if (Free.Num() > 0)
		{
			Wand.Traits.Add(Free[FMath::RandHelper(Free.Num())]);
		}
	}

	int32 RollTraitCount(ERPGRarity Rarity)
	{
		switch (Rarity)
		{
		case ERPGRarity::Common: return FMath::FRand() < 0.25f ? 1 : 0;
		case ERPGRarity::Uncommon: return 1;
		case ERPGRarity::Rare: return FMath::FRand() < 0.4f ? 2 : 1;
		case ERPGRarity::Epic: return 2;
		default: return FMath::FRand() < 0.5f ? 3 : 2;
		}
	}

}

bool RPGWandCraft::Suits(ERPGWandTrait Trait, const FRPGSpellRow& Spell)
{
	const bool bProjectile = Spell.Shape == ERPGSpellShape::Projectile;
	// Protects more than it hurts.
	const bool bShelters = Spell.Shape == ERPGSpellShape::Shield || Spell.Shape == ERPGSpellShape::Shelter;
	switch (Trait)
	{
	case ERPGWandTrait::Splitting:
		return bProjectile && Spell.Path != ERPGSpellPath::Furrow && Spell.Path != ERPGSpellPath::Returning;
	case ERPGWandTrait::Piercing:
		return bProjectile && (Spell.Path == ERPGSpellPath::Straight || Spell.Path == ERPGSpellPath::Homing);
	case ERPGWandTrait::KillEcho:
		return !bShelters && Spell.Shape != ERPGSpellShape::Blink && Spell.Shape != ERPGSpellShape::Guard;
	case ERPGWandTrait::Echoing:
	case ERPGWandTrait::Double:
		return RPGWandCraftTuning::CanBeCopied(Spell.Shape);
	case ERPGWandTrait::Leech:
	case ERPGWandTrait::Overcharge:
	case ERPGWandTrait::Keen:
		return !bShelters;
	default:
		return true;
	}
}

FName RPGWandCraft::MakeId()
{
	return FName(*(FString(RPGWandCraftTuning::IdPrefix) + FGuid::NewGuid().ToString(EGuidFormats::Digits)));
}

bool RPGWandCraft::IsInstanceId(FName Id)
{
	return Id.ToString().StartsWith(RPGWandCraftTuning::IdPrefix);
}

void RPGWandCraft::Sanitize(FRPGItemRow& Row)
{
	using namespace RPGWandCraftTuning;

	Row.Type = ERPGItemType::Staff;
	Row.Rarity = static_cast<ERPGRarity>(FMath::Min(static_cast<int32>(Row.Rarity), static_cast<int32>(ERPGRarity::Legendary)));
	Row.MaxStack = 1;
	Row.GoldValue = FMath::Clamp(Row.GoldValue, 1, 100000);
	Row.HealAmount = 0.f;
	Row.ManaAmount = 0.f;
	Row.DisplayName.LeftInline(MaxNameLength);
	if (Row.DisplayName.IsEmpty())
	{
		Row.DisplayName = TEXT("Nameless Thing");
	}
	if (Row.Wand.Family > ERPGWeaponFamily::Flask)
	{
		Row.Wand.Family = ERPGWeaponFamily::Wand;
	}

	FRPGWandProps& Wand = Row.Wand;
	Wand.NameFront.LeftInline(MaxPartLength);
	Wand.NameBack.LeftInline(MaxPartLength);
	Wand.bInstance = true;

	// Keeps the order, drops repeats and values that this build does not know.
	TArray<ERPGWandTrait> Traits;
	for (const ERPGWandTrait Trait : Wand.Traits)
	{
		for (const ERPGWandTrait Known : AllTraits)
		{
			if (Trait == Known)
			{
				Traits.AddUnique(Trait);
			}
		}
	}
	Wand.Traits = MoveTemp(Traits);

	// Nothing reads what is left of the oaths, and it would only make the save larger.
	Wand.OathId = Wand.Quench = Wand.TemperWith = NAME_None;
	Wand.Honours.Reset();
	Wand.Shames.Reset();
	Wand.Redeemed.Reset();
	Wand.SleepingHonours.Reset();
	Wand.SleepingAttacks.Reset();
	Wand.KeptFights = Wand.BrokenFights = Wand.Temper = Wand.TemperThen = 0;
	Wand.bProven = false;
}

FRPGItemRow RPGWandCraft::Make(const URPGDataSubsystem& Data, const FRPGItemRow& Base)
{
	FRPGItemRow Row = Base;
	Row.Id = NAME_None;
	Row.Wand.LookId = Base.Id;
	Row.Wand.Parents.Reset();
	Row.Wand.Rank = 1;
	Sanitize(Row);
	RPGBond::WorkOut(Data, Row);
	return Row;
}

FRPGItemRow RPGWandCraft::Roll(const URPGDataSubsystem& Data, const FRPGItemRow& Base, ERPGRarity Rarity)
{
	using namespace RPGWandCraftTuning;

	FRPGItemRow Row = Base;
	const FRPGSpellRow* Spell = Data.FindSpell(Base.Wand.SpellId);
	const int32 RaisedBy = FMath::Max(0, static_cast<int32>(Rarity) - static_cast<int32>(Base.Rarity));
	Row.Rarity = FMath::Max(Rarity, Base.Rarity);
	Row.GoldValue = FMath::RoundToInt(Base.GoldValue * (1.f + 1.2f * RaisedBy));
	Row.Wand.Rank = 1;
	const int32 TraitCount = FMath::Min(RollTraitCount(Row.Rarity), FMath::RoundToInt(RPGBond::Rule(TEXT("MostTraits"))));
	for (int32 Tries = Row.Wand.Traits.Num(); Spell && Tries < TraitCount; ++Tries)
	{
		AddRandomTrait(Row.Wand, *Spell);
		// What is found is never cursed.
		if (RPGBond::GetStrain(Data, Row.Wand) > RPGBond::GetBearing(Row.Wand.Rank))
		{
			Row.Wand.Traits.Pop();
		}
	}
	Row.Id = NAME_None;
	Row.Wand.LookId = Base.Id;
	Row.Wand.Parents.Reset();
	Sanitize(Row);
	RPGBond::WorkOut(Data, Row);
	return Row;
}

FString RPGWandCraft::ToRoman(int32 Number)
{
	struct FSign
	{
		int32 Value;
		const TCHAR* Text;
	};
	static const FSign Signs[] = {
		{ 900, TEXT("CM") }, { 500, TEXT("D") }, { 400, TEXT("CD") }, { 100, TEXT("C") }, { 90, TEXT("XC") }, { 50, TEXT("L") },
		{ 40, TEXT("XL") }, { 10, TEXT("X") }, { 9, TEXT("IX") }, { 5, TEXT("V") }, { 4, TEXT("IV") }, { 1, TEXT("I") } };
	FString Text;
	Number = FMath::Clamp(Number, 1, 999);
	for (const FSign& Sign : Signs)
	{
		for (; Number >= Sign.Value; Number -= Sign.Value)
		{
			Text += Sign.Text;
		}
	}
	return Text;
}

int32 RPGWandCraft::GetCopies(const FRPGWandProps& Wand, const FRPGSpellRow& Spell)
{
	return RPGWandCraftTuning::CanBeCopied(Spell.Shape) ? FMath::Clamp(Wand.SpellsPerCast, 1, MaxSpellsPerCast) : 1;
}

float RPGWandCraft::GetCopyPower(int32 Copies)
{
	return Copies <= 1 ? 1.f : 0.65f;
}

RPGWandCraft::FAttackNumbers RPGWandCraft::GetNumbers(const FRPGItemRow& Wand, const FRPGSpellRow& Spell)
{
	FAttackNumbers Numbers;
	Numbers.Damage = Spell.Damage * (1.f + Wand.Stats.FindRef(ERPGStat::SpellPower)) * GetCopyPower(GetCopies(Wand.Wand, Spell)) * Wand.Wand.Measure;
	Numbers.Mana = Spell.ManaCost * Wand.Wand.ManaMultiplier;
	Numbers.Cooldown = Spell.Cooldown * Wand.Wand.Recharge;
	return Numbers;
}

TArray<RPGWandCraft::FWandLine> RPGWandCraft::ListNumbers(const FRPGItemRow& Wand, const FRPGSpellRow& Spell)
{
	const FAttackNumbers Numbers = GetNumbers(Wand, Spell);
	TArray<FWandLine> Lines;
	const auto Add = [&Lines](const TCHAR* Label, const FString& Text, float Value, bool bLessIsBetter)
	{
		FWandLine& Line = Lines.AddDefaulted_GetRef();
		Line.Label = Label;
		Line.Text = Text;
		Line.Value = Value;
		Line.bLessIsBetter = bLessIsBetter;
	};
	const TCHAR* DamageLabel = TEXT("Damage");
	switch (Spell.Shape)
	{
	case ERPGSpellShape::Shield: DamageLabel = TEXT("Absorbs"); break;
	case ERPGSpellShape::Chain: DamageLabel = TEXT("Damage per strike"); break;
	case ERPGSpellShape::GroundArea: DamageLabel = Spell.Count > 1 ? TEXT("Damage per rock") : TEXT("Damage per bite"); break;
	case ERPGSpellShape::Beam: DamageLabel = Spell.Duration > 0.f ? TEXT("Damage per second") : TEXT("Damage"); break;
	case ERPGSpellShape::Projectile: DamageLabel = Spell.Count > 1 ? TEXT("Damage each") : TEXT("Damage"); break;
	case ERPGSpellShape::Swing: DamageLabel = Spell.Count > 1 ? TEXT("Damage per cut") : TEXT("Damage"); break;
	case ERPGSpellShape::Whirl: DamageLabel = TEXT("Damage per turn"); break;
	case ERPGSpellShape::Shelter: DamageLabel = TEXT("Damage per bite"); break;
	default: break;
	}
	const bool bStream = Spell.Shape == ERPGSpellShape::Beam && Spell.Duration > 0.f;
	const float Damage = Numbers.Damage * (bStream ? 1.f / FMath::Max(0.05f, Spell.TickInterval) : 1.f);

	// Each value is what the text shows, so equal texts never count as a difference.
	const float Cooldown = FMath::RoundToFloat(Numbers.Cooldown * 10.f) / 10.f;
	const float Delay = FMath::RoundToFloat(Wand.Wand.CastDelay * 100.f) / 100.f;
	const float Crit = FMath::RoundToFloat(Wand.Stats.FindRef(ERPGStat::CritChance) * 100.f);
	const float CritDamage = FMath::RoundToFloat(Wand.Stats.FindRef(ERPGStat::CritDamage) * 100.f);
	Add(DamageLabel, FString::FromInt(FMath::RoundToInt(Damage)), FMath::RoundToFloat(Damage), false);
	Add(TEXT("Mana"), FString::FromInt(FMath::RoundToInt(Numbers.Mana)), FMath::RoundToFloat(Numbers.Mana), true);
	Add(TEXT("Cooldown"), FString::Printf(TEXT("%.1f s"), Cooldown), Cooldown, true);
	Add(Wand.Wand.Family == ERPGWeaponFamily::Wand ? TEXT("Cast delay") : TEXT("Recovery"), FString::Printf(TEXT("%.2f s"), Delay), Delay, true);
	const int32 Copies = GetCopies(Wand.Wand, Spell);
	Add(Wand.Wand.Family == ERPGWeaponFamily::Wand ? TEXT("Casts at once") : TEXT("Blows at once"), FString::FromInt(Copies), static_cast<float>(Copies), false);
	Add(TEXT("Critical chance"), FString::Printf(TEXT("+%d%%"), FMath::RoundToInt(Crit)), Crit, false);
	Add(TEXT("Critical damage"), FString::Printf(TEXT("+%d%%"), FMath::RoundToInt(CritDamage)), CritDamage, false);
	return Lines;
}

const TCHAR* RPGWandCraft::GetTraitName(ERPGWandTrait Trait)
{
	switch (Trait)
	{
	case ERPGWandTrait::ThirdFree: return TEXT("Third One Free");
	case ERPGWandTrait::Splitting: return TEXT("Splintering");
	case ERPGWandTrait::KillEcho: return TEXT("Last Words");
	case ERPGWandTrait::Blood: return TEXT("Thirsty");
	case ERPGWandTrait::Overcharge: return TEXT("Held Breath");
	case ERPGWandTrait::Leech: return TEXT("Marrow Sipper");
	case ERPGWandTrait::Frenzy: return TEXT("Impatient");
	case ERPGWandTrait::Echoing: return TEXT("Stuttering");
	case ERPGWandTrait::Piercing: return TEXT("Long Needle");
	case ERPGWandTrait::Keen: return TEXT("Keen");
	case ERPGWandTrait::Double: return TEXT("Seeing Double");
	default: return TEXT("Nothing");
	}
}

const TCHAR* RPGWandCraft::GetTraitText(ERPGWandTrait Trait)
{
	switch (Trait)
	{
	case ERPGWandTrait::ThirdFree: return TEXT("Every third use is free.");
	case ERPGWandTrait::Splitting: return TEXT("Projectiles split in two where they hit.");
	case ERPGWandTrait::KillEcho: return TEXT("Its kills repeat the attack from the corpse.");
	case ERPGWandTrait::Blood: return TEXT("It drinks your blood instead of your mana.");
	case ERPGWandTrait::Overcharge: return TEXT("After 2.5 quiet seconds it hits 60% harder.");
	case ERPGWandTrait::Leech: return TEXT("Critical hits give back 3 mana.");
	case ERPGWandTrait::Frenzy: return TEXT("Used without a pause it gets up to 35% faster.");
	case ERPGWandTrait::Echoing: return TEXT("One time in five it goes off twice.");
	case ERPGWandTrait::Piercing: return TEXT("Projectiles fly through the first enemy they hit.");
	case ERPGWandTrait::Keen: return TEXT("Critical hits come 8% more often.");
	case ERPGWandTrait::Double: return TEXT("It goes off as two, each of them weaker.");
	default: return TEXT("");
	}
}
