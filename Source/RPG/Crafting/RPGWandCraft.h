#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class URPGDataSubsystem;

/** Making, merging and describing wands, and the weapons of every other class, which follow the same rules. Depends on Core only. */
namespace RPGWandCraft
{
	constexpr int32 MaxTraits = 4;
	constexpr int32 MaxSpellsPerCast = 3;

	inline bool IsWand(const FRPGItemRow& Row) { return Row.Type == ERPGItemType::Staff; }

	/** A new unique id for an owned wand. The word stays the same for every family, because saves know it. */
	FName MakeId();
	bool IsInstanceId(FName Id);

	/** A wand of its own from a row of Items.json, exactly as the row says. For the two that every mage starts with. */
	FRPGItemRow Make(const FRPGItemRow& Base);
	/** The same with slightly different numbers, and more power and traits the rarer it is. Never below the rarity of the row. */
	FRPGItemRow Roll(const URPGDataSubsystem& Data, const FRPGItemRow& Base, ERPGRarity Rarity);

	/**
	 * Both wands in one: the attacks fused, the better number of each pair with a little of the other, summed stats within limits
	 * and the traits of both. Always gives the same result for the same two wands, so the preview is exact. OutWand has no Id yet
	 * and OutSpell is not registered yet. Returns false and says why when the attacks do not fit together.
	 */
	bool Merge(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, FRPGItemRow& OutWand, FRPGSpellRow& OutSpell,
		FString* OutProblem = nullptr);

	// Heirs, for families that have oaths. Rules in docs/OATHS.md

	constexpr int32 MaxHonours = 3;
	constexpr int32 MaxShames = 2;
	/** Kept or broken, until they become an honour or a shame. */
	constexpr int32 FightsNeeded = 3;
	/** That one thing which sleeps in the family wakes up in an heir. */
	constexpr float BloodChance = 0.2f;

	/** Whether weapons of this family swear oaths and have heirs. The others merge. */
	bool HasOaths(const URPGDataSubsystem& Data, ERPGWeaponFamily Family);

	/** One hammer strike each, in this order. What sits is worth a little for good. */
	enum class ETemper : uint8
	{
		/** More damage. */
		Edge,
		/** Ready sooner. */
		Balance,
		/** More critical hits. */
		Point
	};
	constexpr int32 TemperCount = 3;
	constexpr float TemperDamage = 0.05f;
	constexpr float TemperRecharge = 0.05f;
	constexpr float TemperCritical = 0.03f;
	const TCHAR* GetTemperText(ETemper Temper);
	/** The strikes that these two had when they were forged before, or INDEX_NONE. */
	int32 FindOldTemper(const FRPGItemRow& First, const FRPGItemRow& Second);

	/** What the player decides about an heir. Nothing decided takes the first that fit. */
	struct FHeirPlan
	{
		/** One of FHeir::Spare, or None to leave the place empty. */
		FName Third;
		bool bThirdChosen = false;
		TArray<FName> Awake;
		bool bAwakeChosen = false;
		/** What either parent was quenched in. Without a choice the first one's stays. */
		FName Quench;
		bool bQuenchChosen = false;
		/** The hammer strikes that sat, ETemper as bits. Only counts when it is forged. */
		int32 Temper = 0;
	};

	/** What came of the plan, and what else could be chosen. */
	struct FHeir
	{
		/** Attacks that it has in any case, and what the third one can be picked from. */
		TArray<FName> Leading;
		TArray<FName> Spare;
		FName Third;
		/** Oath ids of all honours of both parents, and those that stay at work. */
		TArray<FName> Honours;
		TArray<FName> Awake;
		TArray<FName> Shames;
		/** Honours and attacks that slept in the parents and would have room. Each wakes with BloodChance, one at most. */
		TArray<FName> Blood;
		/** Only after the forging. */
		FName Woken;
	};

	/**
	 * The heir of two weapons. Exact but for the blood, which stays out of a preview and is decided by bForge. The same two parents
	 * always wake the same, so that nobody has to forge again and again. OutWand has no Id yet and OutSpell is not registered yet.
	 */
	bool MakeHeir(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, const FHeirPlan& Plan, bool bForge,
		FRPGItemRow& OutWand, FRPGSpellRow& OutSpell, FHeir& OutHeir, FString* OutProblem = nullptr);

	enum class EDeed : uint8
	{
		None,
		Honour,
		/** There are three at work already, so it sleeps. */
		SleepingHonour,
		Shame,
		/** A parent's shame was made good. */
		Redeemed
	};
	/** Counts one fight with the oath that the weapon has now, and says what came of it. */
	EDeed CountFight(const URPGDataSubsystem& Data, FRPGItemRow& Weapon, bool bKept);

	/** Drops oaths, honours and attacks that do not exist and puts everything within its limits. */
	void SanitizeOaths(const URPGDataSubsystem& Data, FRPGItemRow& Row);

	/** "Doorstop", for "of the line of the Doorstop". */
	FString GetLineName(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon);
	/** 4 is "IV". */
	FString ToRoman(int32 Number);

	/** Forces every number of a loaded wand into the legal range. Does not look at the attack or the parents. */
	void Sanitize(FRPGItemRow& Row);

	/** Whether the trait would do anything for the attack. A merge may have put it into one where it does not. */
	bool Suits(ERPGWandTrait Trait, const FRPGSpellRow& Spell);

	/** Copies of the attack that one cast really releases. Jumps, shields and beams are never copied. */
	int32 GetCopies(const FRPGWandProps& Wand, const FRPGSpellRow& Spell);
	/** Share of the damage in each copy. All of them together are always more than one cast. */
	float GetCopyPower(int32 Copies);

	/** The attack with the numbers of this wand in it, before the player's own stats. */
	struct FAttackNumbers
	{
		/** Of each copy. */
		float Damage = 0.f;
		float Mana = 0.f;
		float Cooldown = 0.f;
	};
	FAttackNumbers GetNumbers(const FRPGItemRow& Wand, const FRPGSpellRow& Spell);

	/** One line of a wand, ready to be shown and compared. */
	struct FWandLine
	{
		const TCHAR* Label = TEXT("");
		FString Text;
		float Value = 0.f;
		bool bLessIsBetter = false;
	};
	/** Always the same lines in the same order. */
	TArray<FWandLine> ListNumbers(const FRPGItemRow& Wand, const FRPGSpellRow& Spell);

	const TCHAR* GetTraitName(ERPGWandTrait Trait);
	const TCHAR* GetTraitText(ERPGWandTrait Trait);
}
