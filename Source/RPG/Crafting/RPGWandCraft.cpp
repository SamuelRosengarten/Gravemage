#include "Crafting/RPGWandCraft.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGSpellFusion.h"
#include "Math/RandomStream.h"
#include "Misc/Crc.h"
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

	/** Everything of a merged wand that does not depend on its attack. */
	void Mix(const FRPGItemRow& First, const FRPGItemRow& Second, FRPGItemRow& Row)
	{
		const FRPGWandProps& A = First.Wand;
		const FRPGWandProps& B = Second.Wand;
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
				if (Parent->Traits.IsValidIndex(Index) && Wand.Traits.Num() < RPGWandCraft::MaxTraits)
				{
					Wand.Traits.AddUnique(Parent->Traits[Index]);
				}
			}
		}

		// The front of one and the back of the other.
		Wand.NameFront = A.NameFront.IsEmpty() ? FString(TEXT("Stitched")) : A.NameFront;
		Wand.NameBack = B.NameBack.IsEmpty() ? FString(TEXT("Thing")) : B.NameBack;
		// The parts of the first one, and where it has none those of the second
		Row.Wand.Grip = !First.Wand.Grip.IsNone() ? First.Wand.Grip : Second.Wand.Grip;
		Row.Wand.Heart = !First.Wand.Heart.IsNone() ? First.Wand.Heart : Second.Wand.Heart;
		Row.Wand.Pieces.Reset();
		for (int32 Blow = 1; Blow <= 3; ++Blow)
		{
			Row.Wand.Pieces.Add(!First.Wand.GetPiece(Blow).IsNone() ? First.Wand.GetPiece(Blow) : Second.Wand.GetPiece(Blow));
		}
	}

	/** More than this is forgotten. */
	constexpr int32 MaxSleeping = 12;
	constexpr int32 MaxGeneration = 999;

	void AddAll(TArray<FName>& To, const TArray<FName>& From)
	{
		for (const FName& Id : From)
		{
			To.AddUnique(Id);
		}
	}

	/** Whether the honour was a redeemed shame somewhere up in the family. Sleeping ones do not remember it themselves. */
	bool WasRedeemed(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, FName OathId, int32 Depth = 0)
	{
		if (Weapon.Wand.HasRedeemed(OathId))
		{
			return true;
		}
		for (const FName& Id : Weapon.Wand.Parents)
		{
			const FRPGItemRow* Parent = Depth < 32 ? Data.FindItem(Id) : nullptr;
			if (Parent && WasRedeemed(Data, *Parent, OathId, Depth + 1))
			{
				return true;
			}
		}
		return false;
	}

	/** Always the same for two parents and a thing that sleeps in them, whichever of them is first. */
	bool Wakes(const FRPGItemRow& First, const FRPGItemRow& Second, FName Sleeper)
	{
		const uint32 Seed = FCrc::StrCrc32(*First.Id.ToString()) ^ FCrc::StrCrc32(*Second.Id.ToString()) ^ (FCrc::StrCrc32(*Sleeper.ToString()) * 31u);
		const FRandomStream Stream(static_cast<int32>(Seed));
		return Stream.FRand() < RPGWandCraft::BloodChance;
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
	Mix(First, Second, Row);
	FRPGWandProps& Wand = Row.Wand;
	Wand.SpellId = OutSpell.Id;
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

// ---------------------------------------------------------------------------------------------------------------------
// Heirs

bool RPGWandCraft::HasOaths(const URPGDataSubsystem& Data, ERPGWeaponFamily Family)
{
	return Data.GetOathIds().ContainsByPredicate([&Data, Family](const FName& Id)
	{
		const FRPGOathRow* Oath = Data.FindOath(Id);
		return Oath && Oath->Families.Contains(Family);
	});
}

bool RPGWandCraft::MakeHeir(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, const FHeirPlan& Plan, bool bForge,
	FRPGItemRow& OutWand, FRPGSpellRow& OutSpell, FHeir& OutHeir, FString* OutProblem)
{
	using namespace RPGWandCraftTuning;

	const auto Fail = [OutProblem](const TCHAR* Reason)
	{
		if (OutProblem)
		{
			*OutProblem = Reason;
		}
		return false;
	};
	const FRPGWandProps& A = First.Wand;
	const FRPGWandProps& B = Second.Wand;
	OutHeir = FHeir();
	if (A.Family != B.Family)
	{
		return Fail(TEXT("These two have nothing in common. Only weapons of one kind can be merged."));
	}
	const TArray<FName> AttacksA = RPGSpellFusion::RankIngredients(Data, A.SpellId);
	const TArray<FName> AttacksB = RPGSpellFusion::RankIngredients(Data, B.SpellId);
	if (AttacksA.IsEmpty() || AttacksB.IsEmpty())
	{
		return Fail(TEXT("One of these has forgotten what it does."));
	}

	// Attacks: all of them, or the leading one of each and one more.
	TArray<FName> SleepingAttacks;
	AddAll(SleepingAttacks, A.SleepingAttacks);
	AddAll(SleepingAttacks, B.SleepingAttacks);
	TArray<FName> AtWork;
	if (AttacksA.Num() + AttacksB.Num() <= RPGSpellFusion::MaxIngredients)
	{
		OutHeir.Leading = AttacksA;
		OutHeir.Leading.Append(AttacksB);
		AtWork = OutHeir.Leading;
	}
	else
	{
		OutHeir.Leading = { AttacksA[0], AttacksB[0] };
		for (int32 Index = 1; Index < RPGSpellFusion::MaxIngredients; ++Index)
		{
			for (const TArray<FName>* Attacks : { &AttacksA, &AttacksB })
			{
				if (Attacks->IsValidIndex(Index))
				{
					OutHeir.Spare.AddUnique((*Attacks)[Index]);
				}
			}
		}
		OutHeir.Third = !Plan.bThirdChosen ? OutHeir.Spare[0] : OutHeir.Spare.Contains(Plan.Third) ? Plan.Third : FName();
		AtWork = OutHeir.Leading;
		if (!OutHeir.Third.IsNone())
		{
			AtWork.Add(OutHeir.Third);
		}
	}

	// Honours: the strongest kind first.
	for (const TArray<FName>* Honours : { &A.Redeemed, &B.Redeemed, &A.Honours, &B.Honours })
	{
		AddAll(OutHeir.Honours, *Honours);
	}
	for (const FName& Id : OutHeir.Honours)
	{
		if (OutHeir.Awake.Num() < MaxHonours && (!Plan.bAwakeChosen || Plan.Awake.Contains(Id)))
		{
			OutHeir.Awake.Add(Id);
		}
	}
	// Shames: in turns. An honour in the family makes up for a shame by the same oath.
	for (int32 Index = 0; Index < MaxShames; ++Index)
	{
		for (const FRPGWandProps* Parent : { &A, &B })
		{
			if (Parent->Shames.IsValidIndex(Index) && OutHeir.Shames.Num() < MaxShames && !OutHeir.Honours.Contains(Parent->Shames[Index]))
			{
				OutHeir.Shames.AddUnique(Parent->Shames[Index]);
			}
		}
	}

	// Blood: only what slept before, and only where there is room for it.
	TArray<FName> SleepingHonours;
	AddAll(SleepingHonours, A.SleepingHonours);
	AddAll(SleepingHonours, B.SleepingHonours);
	TArray<FName> Stirring;
	if (OutHeir.Awake.Num() < MaxHonours)
	{
		Stirring.Append(SleepingHonours.FilterByPredicate([&OutHeir](const FName& Id) { return !OutHeir.Honours.Contains(Id) && !OutHeir.Shames.Contains(Id); }));
	}
	if (AtWork.Num() < RPGSpellFusion::MaxIngredients)
	{
		Stirring.Append(SleepingAttacks.FilterByPredicate([&AtWork](const FName& Id) { return !AtWork.Contains(Id); }));
	}
	OutHeir.Blood = Stirring;
	TArray<FName> Awake = OutHeir.Awake;
	for (const FName& Id : Stirring)
	{
		if (bForge && Wakes(First, Second, Id))
		{
			OutHeir.Woken = Id;
			(SleepingHonours.Contains(Id) ? Awake : AtWork).Add(Id);
			break;
		}
	}
	if (!RPGSpellFusion::CombineAll(Data, AtWork, OutSpell))
	{
		return Fail(TEXT("They refuse."));
	}

	FRPGItemRow Row;
	Mix(First, Second, Row);
	FRPGWandProps& Wand = Row.Wand;
	Wand.SpellId = OutSpell.Id;
	for (const FName& Id : Awake)
	{
		(WasRedeemed(Data, First, Id) || WasRedeemed(Data, Second, Id) ? Wand.Redeemed : Wand.Honours).Add(Id);
	}
	Wand.Shames = OutHeir.Shames;
	// What the player has just put to sleep comes first, so that it is not the part that is forgotten.
	AddAll(Wand.SleepingHonours, OutHeir.Honours);
	AddAll(Wand.SleepingHonours, SleepingHonours);
	AddAll(Wand.SleepingAttacks, OutHeir.Spare);
	AddAll(Wand.SleepingAttacks, SleepingAttacks);
	Wand.Generation = FMath::Min(FMath::Max(A.Generation, B.Generation) + 1, MaxGeneration);
	Wand.Quench = !A.Quench.IsNone() ? A.Quench : B.Quench;
	if (Plan.bQuenchChosen && (Plan.Quench == A.Quench || Plan.Quench == B.Quench))
	{
		Wand.Quench = Plan.Quench;
	}
	Wand.Temper = bForge ? Plan.Temper & ((1 << TemperCount) - 1) : 0;
	const auto Sits = [&Wand](ETemper Temper) { return (Wand.Temper & (1 << static_cast<int32>(Temper))) != 0; };
	if (Sits(ETemper::Edge))
	{
		Row.Stats.FindOrAdd(ERPGStat::SpellPower) += TemperDamage;
	}
	if (Sits(ETemper::Balance))
	{
		Wand.Recharge *= 1.f - TemperRecharge;
	}
	if (Sits(ETemper::Point))
	{
		Row.Stats.FindOrAdd(ERPGStat::CritChance) += TemperCritical;
	}

	if (A.NameFront == B.NameFront && A.NameBack == B.NameBack)
	{
		Wand.NameFront = TEXT("Twice-Born");
	}
	Row.DisplayName = FString::Printf(TEXT("%s %s %s"), *Wand.NameFront, *Wand.NameBack, *ToRoman(Wand.Generation));
	Row.Description = FString::Printf(TEXT("Its parents were %s and %s. It has the temper of both."), *First.DisplayName.Left(MaxNameLength), *Second.DisplayName.Left(MaxNameLength));
	Sanitize(Row);
	SanitizeOaths(Data, Row);
	OutWand = MoveTemp(Row);
	return true;
}

RPGWandCraft::EDeed RPGWandCraft::CountFight(const URPGDataSubsystem& Data, FRPGItemRow& Weapon, bool bKept)
{
	FRPGWandProps& Wand = Weapon.Wand;
	const FName Oath = Wand.OathId;
	// The same oath cannot give the same twice, and an honour is never lost.
	if (Oath.IsNone() || Wand.HasHonour(Oath) || Wand.HasRedeemed(Oath) || (!bKept && (Wand.HasShame(Oath) || Wand.Shames.Num() >= MaxShames)))
	{
		return EDeed::None;
	}
	int32& Count = bKept ? Wand.KeptFights : Wand.BrokenFights;
	if (++Count < FightsNeeded)
	{
		return EDeed::None;
	}
	Count = 0;
	Wand.bProven = true;
	if (!bKept)
	{
		Wand.Shames.Add(Oath);
		return EDeed::Shame;
	}

	const bool bInherited = Wand.HasShame(Oath) && Wand.Parents.ContainsByPredicate([&Data, Oath](const FName& Id)
	{
		const FRPGItemRow* Parent = Data.FindItem(Id);
		return Parent && Parent->Wand.HasShame(Oath);
	});
	Wand.Shames.Remove(Oath);
	Wand.SleepingHonours.Remove(Oath);
	const bool bRoom = Wand.Honours.Num() + Wand.Redeemed.Num() < MaxHonours;
	if (bInherited)
	{
		// Nothing is stronger, so an ordinary honour makes way.
		if (!bRoom && Wand.Honours.Num() > 0)
		{
			Wand.SleepingHonours.Insert(Wand.Honours[0], 0);
			Wand.Honours.RemoveAt(0);
		}
		Wand.Redeemed.Add(Oath);
		return EDeed::Redeemed;
	}
	if (!bRoom)
	{
		Wand.SleepingHonours.Insert(Oath, 0);
		return EDeed::SleepingHonour;
	}
	Wand.Honours.Add(Oath);
	return EDeed::Honour;
}

const TCHAR* RPGWandCraft::GetTemperText(ETemper Temper)
{
	switch (Temper)
	{
	case ETemper::Edge: return TEXT("Edge: 5% more damage");
	case ETemper::Balance: return TEXT("Balance: ready 5% sooner");
	default: return TEXT("Point: 3% more critical hits");
	}
}

int32 RPGWandCraft::FindOldTemper(const FRPGItemRow& First, const FRPGItemRow& Second)
{
	return First.Wand.TemperWith == Second.Id && !Second.Id.IsNone() ? First.Wand.TemperThen
		: Second.Wand.TemperWith == First.Id && !First.Id.IsNone() ? Second.Wand.TemperThen : INDEX_NONE;
}

void RPGWandCraft::SanitizeOaths(const URPGDataSubsystem& Data, FRPGItemRow& Row)
{
	using namespace RPGWandCraftTuning;

	FRPGWandProps& Wand = Row.Wand;
	Wand.Quench = Data.FindTrophy(Wand.Quench) ? Wand.Quench : FName();
	const auto IsOath = [&Data, &Wand](FName Id)
	{
		const FRPGOathRow* Oath = Data.FindOath(Id);
		return Oath && Oath->Families.Contains(Wand.Family);
	};
	Wand.OathId = IsOath(Wand.OathId) ? Wand.OathId : FName();
	Wand.KeptFights = Wand.OathId.IsNone() ? 0 : FMath::Clamp(Wand.KeptFights, 0, FightsNeeded - 1);
	Wand.BrokenFights = Wand.OathId.IsNone() ? 0 : FMath::Clamp(Wand.BrokenFights, 0, FightsNeeded - 1);
	Wand.Generation = FMath::Clamp(Wand.Generation, 1, MaxGeneration);

	// Each oath counts once, and the best of it stays.
	TSet<FName> Seen;
	int32 AtWork = 0;
	const auto Filter = [&Seen, &IsOath](TArray<FName>& Ids, int32 Max, int32& Used)
	{
		Ids.RemoveAll([&](const FName& Id)
		{
			if (Used >= Max || !IsOath(Id) || Seen.Contains(Id))
			{
				return true;
			}
			Seen.Add(Id);
			++Used;
			return false;
		});
	};
	Filter(Wand.Redeemed, MaxHonours, AtWork);
	Filter(Wand.Honours, MaxHonours, AtWork);
	int32 Flaws = 0;
	Filter(Wand.Shames, MaxShames, Flaws);
	int32 Asleep = 0;
	Filter(Wand.SleepingHonours, MaxSleeping, Asleep);

	const TArray<FName> Attacks = RPGSpellFusion::GetIngredients(Data, Wand.SpellId);
	TArray<FName> Sleeping;
	for (const FName& Id : Wand.SleepingAttacks)
	{
		const FRPGSpellRow* Spell = Data.FindSpell(Id);
		if (Spell && !Spell->IsFused() && Spell->Family == Wand.Family && !Attacks.Contains(Id) && Sleeping.Num() < MaxSleeping)
		{
			Sleeping.AddUnique(Id);
		}
	}
	Wand.SleepingAttacks = MoveTemp(Sleeping);
}

FString RPGWandCraft::GetLineName(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon)
{
	const FRPGItemRow* Founder = &Weapon;
	for (int32 Depth = 0; Depth < RPGWandCraftTuning::MaxGeneration && Founder->Wand.IsMerged(); ++Depth)
	{
		const FRPGItemRow* Parent = Data.FindItem(Founder->Wand.Parents[0]);
		if (!Parent)
		{
			break;
		}
		Founder = Parent;
	}
	return Founder->Wand.NameBack.IsEmpty() ? FString(TEXT("Nameless")) : Founder->Wand.NameBack;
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
	Number = FMath::Clamp(Number, 1, RPGWandCraftTuning::MaxGeneration);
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
