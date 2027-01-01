#include "Crafting/RPGWandCraft.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGSpellFusion.h"
#include "Misc/Guid.h"

namespace RPGWandCraftTuning
{
	const TCHAR* const IdPrefix = TEXT("Wand-");
	constexpr int32 MaxNameLength = 60;
	constexpr int32 MaxPartLength = 24;
	/** How much of the weaker stat a merged wand adds to the stronger one. */
	constexpr float StatShare = 0.5f;
	/** A merged wand is always more than the better of the two. */
	constexpr float MergePower = 0.1f;
	/** How far a merged number is pulled from the better wand towards the worse one. */
	constexpr float WorseShare = 0.2f;

	const ERPGWandTrait AllTraits[] =
	{
		ERPGWandTrait::ThirdFree, ERPGWandTrait::Splitting, ERPGWandTrait::KillEcho, ERPGWandTrait::Blood, ERPGWandTrait::Overcharge,
		ERPGWandTrait::Leech, ERPGWandTrait::Frenzy, ERPGWandTrait::Echoing, ERPGWandTrait::Piercing
	};

	/** Only these make sense on a wand, because they only count for its own attack. */
	float GetStatCap(ERPGStat Stat)
	{
		switch (Stat)
		{
		case ERPGStat::SpellPower: return 1.5f;
		case ERPGStat::CritChance: return 0.35f;
		case ERPGStat::CritDamage: return 1.f;
		default: return 0.f;
		}
	}

	float ClampFinite(float Value, float Min, float Max, float Fallback)
	{
		return FMath::IsFinite(Value) ? FMath::Clamp(Value, Min, Max) : Fallback;
	}

	/** For numbers where less is better. */
	float MergeLow(float A, float B)
	{
		return FMath::Lerp(FMath::Min(A, B), FMath::Max(A, B), WorseShare);
	}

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

	float GetRarityPower(ERPGRarity Rarity)
	{
		switch (Rarity)
		{
		case ERPGRarity::Uncommon: return 0.12f;
		case ERPGRarity::Rare: return 0.25f;
		case ERPGRarity::Epic: return 0.4f;
		case ERPGRarity::Legendary: return 0.6f;
		default: return 0.f;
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
		return RPGWandCraftTuning::CanBeCopied(Spell.Shape);
	case ERPGWandTrait::Leech:
	case ERPGWandTrait::Overcharge:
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

	TMap<ERPGStat, float> Stats;
	for (const TPair<ERPGStat, float>& Stat : Row.Stats)
	{
		const float Value = ClampFinite(Stat.Value, 0.f, GetStatCap(Stat.Key), 0.f);
		if (Value > 0.f)
		{
			Stats.Add(Stat.Key, Value);
		}
	}
	Row.Stats = MoveTemp(Stats);

	FRPGWandProps& Wand = Row.Wand;
	Wand.CastDelay = ClampFinite(Wand.CastDelay, 0.03f, 0.8f, 0.2f);
	Wand.Recharge = ClampFinite(Wand.Recharge, 0.65f, 1.5f, 1.f);
	Wand.ManaMultiplier = ClampFinite(Wand.ManaMultiplier, 0.6f, 2.f, 1.f);
	Wand.Spread = ClampFinite(Wand.Spread, 0.f, 25.f, 0.f);
	Wand.SpellsPerCast = FMath::Clamp(Wand.SpellsPerCast, 1, MaxSpellsPerCast);
	Wand.NameFront.LeftInline(MaxPartLength);
	Wand.NameBack.LeftInline(MaxPartLength);
	Wand.bInstance = true;

	// Keeps the order, drops repeats and values that this build does not know.
	TArray<ERPGWandTrait> Traits;
	for (const ERPGWandTrait Trait : Wand.Traits)
	{
		for (const ERPGWandTrait Known : AllTraits)
		{
			if (Trait == Known && Traits.Num() < MaxTraits)
			{
				Traits.AddUnique(Trait);
			}
		}
	}
	Wand.Traits = MoveTemp(Traits);
}

FRPGItemRow RPGWandCraft::Make(const FRPGItemRow& Base)
{
	FRPGItemRow Row = Base;
	Row.Id = NAME_None;
	Row.Wand.LookId = Base.Id;
	Row.Wand.Parents.Reset();
	Sanitize(Row);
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

	FRPGWandProps& Wand = Row.Wand;
	Wand.CastDelay *= FMath::FRandRange(0.85f, 1.15f);
	Wand.Recharge *= FMath::FRandRange(0.94f, 1.04f) - 0.02f * RaisedBy;
	Wand.ManaMultiplier *= FMath::FRandRange(0.92f, 1.06f);
	Wand.Spread *= FMath::FRandRange(0.7f, 1.2f);

	float& Power = Row.Stats.FindOrAdd(ERPGStat::SpellPower, 0.f);
	Power += (GetRarityPower(Row.Rarity) - GetRarityPower(Base.Rarity)) * FMath::FRandRange(0.9f, 1.15f) + FMath::FRandRange(0.f, 0.05f);
	if (Row.Rarity >= ERPGRarity::Rare)
	{
		Row.Stats.FindOrAdd(ERPGStat::CritChance, 0.f) += FMath::FRandRange(0.02f, 0.05f);
	}

	if (Row.Rarity >= ERPGRarity::Rare && Spell && CanBeCopied(Spell->Shape) && FMath::FRand() < 0.25f)
	{
		++Wand.SpellsPerCast;
	}

	const int32 TraitCount = FMath::Min(RollTraitCount(Row.Rarity), MaxTraits);
	for (int32 Tries = Wand.Traits.Num(); Spell && Tries < TraitCount; ++Tries)
	{
		AddRandomTrait(Wand, *Spell);
	}
	Wand.LookId = Base.Id;
	Wand.Parents.Reset();
	Row.Id = NAME_None;
	Sanitize(Row);
	return Row;
}

bool RPGWandCraft::Merge(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, FRPGItemRow& OutWand, FRPGSpellRow& OutSpell,
	FString* OutProblem)
{
	using namespace RPGWandCraftTuning;

	const FRPGWandProps& A = First.Wand;
	const FRPGWandProps& B = Second.Wand;
	if (A.Family != B.Family)
	{
		if (OutProblem)
		{
			*OutProblem = FString::Printf(TEXT("A %s and a %s have nothing to say to each other."), RPGClasses::GetWeaponNoun(A.Family), RPGClasses::GetWeaponNoun(B.Family));
		}
		return false;
	}
	if (!RPGSpellFusion::Combine(Data, A.SpellId, B.SpellId, OutSpell, OutProblem))
	{
		return false;
	}

	FRPGItemRow Row;
	Row.Type = ERPGItemType::Staff;
	// Two of a kind are raised, otherwise the better one counts.
	const int32 Rarity = FMath::Max(static_cast<int32>(First.Rarity), static_cast<int32>(Second.Rarity)) + (First.Rarity == Second.Rarity ? 1 : 0);
	Row.Rarity = static_cast<ERPGRarity>(FMath::Min(Rarity, static_cast<int32>(ERPGRarity::Legendary)));
	Row.GoldValue = First.GoldValue + Second.GoldValue;

	Row.Stats = First.Stats;
	for (const TPair<ERPGStat, float>& Stat : Second.Stats)
	{
		float& Value = Row.Stats.FindOrAdd(Stat.Key, 0.f);
		Value = FMath::Max(Value, Stat.Value) + StatShare * FMath::Min(Value, Stat.Value);
	}
	Row.Stats.FindOrAdd(ERPGStat::SpellPower, 0.f) += MergePower;

	FRPGWandProps& Wand = Row.Wand;
	Wand.Family = A.Family;
	Wand.SpellId = OutSpell.Id;
	Wand.Parents = { First.Id, Second.Id };
	Wand.CastDelay = MergeLow(A.CastDelay, B.CastDelay);
	Wand.Recharge = MergeLow(A.Recharge, B.Recharge);
	Wand.ManaMultiplier = MergeLow(A.ManaMultiplier, B.ManaMultiplier);
	Wand.Spread = MergeLow(A.Spread, B.Spread);
	Wand.SpellsPerCast = FMath::Max(A.SpellsPerCast, B.SpellsPerCast) + (A.SpellsPerCast > 1 && B.SpellsPerCast > 1 ? 1 : 0);
	Wand.LookId = (Second.Rarity > First.Rarity ? Second : First).GetLookId();

	// In turns, so that both parents keep their first traits when there is no room for all.
	for (int32 Index = 0; Index < FMath::Max(A.Traits.Num(), B.Traits.Num()); ++Index)
	{
		for (const FRPGWandProps* Parent : { &A, &B })
		{
			if (Parent->Traits.IsValidIndex(Index) && Wand.Traits.Num() < MaxTraits)
			{
				Wand.Traits.AddUnique(Parent->Traits[Index]);
			}
		}
	}

	// The front of one and the back of the other.
	Wand.NameFront = A.NameFront.IsEmpty() ? FString(TEXT("Stitched")) : A.NameFront;
	Wand.NameBack = B.NameBack.IsEmpty() ? FString(TEXT("Thing")) : B.NameBack;
	if (A.NameFront == B.NameFront && A.NameBack == B.NameBack)
	{
		Wand.NameFront = TEXT("Two-Headed");
	}
	else if (First.Wand.IsMerged() || Second.Wand.IsMerged())
	{
		Wand.NameFront = TEXT("Abominable");
	}
	Row.DisplayName = Wand.NameFront + TEXT(" ") + Wand.NameBack;
	Row.Description = FString::Printf(TEXT("%s and %s, tied together with something that used to be inside someone."),
		*First.DisplayName.Left(MaxNameLength), *Second.DisplayName.Left(MaxNameLength));

	Sanitize(Row);
	OutWand = MoveTemp(Row);
	return true;
}

int32 RPGWandCraft::GetCopies(const FRPGWandProps& Wand, const FRPGSpellRow& Spell)
{
	return RPGWandCraftTuning::CanBeCopied(Spell.Shape) ? FMath::Clamp(Wand.SpellsPerCast, 1, MaxSpellsPerCast) : 1;
}

float RPGWandCraft::GetCopyPower(int32 Copies)
{
	return Copies <= 1 ? 1.f : Copies == 2 ? 0.65f : 0.5f;
}

RPGWandCraft::FAttackNumbers RPGWandCraft::GetNumbers(const FRPGItemRow& Wand, const FRPGSpellRow& Spell)
{
	FAttackNumbers Numbers;
	Numbers.Damage = Spell.Damage * (1.f + Wand.Stats.FindRef(ERPGStat::SpellPower)) * GetCopyPower(GetCopies(Wand.Wand, Spell));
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
	default: return TEXT("");
	}
}
