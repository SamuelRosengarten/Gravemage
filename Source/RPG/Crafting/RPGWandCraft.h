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
