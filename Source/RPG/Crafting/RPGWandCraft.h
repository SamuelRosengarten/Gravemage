#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class URPGDataSubsystem;

/** Making, merging and describing wands, and the weapons of every other class, which follow the same rules. Depends on Core only. */
namespace RPGWandCraft
{
	constexpr int32 MaxSpellsPerCast = 2;

	inline bool IsWand(const FRPGItemRow& Row) { return Row.Type == ERPGItemType::Staff; }

	/** A new unique id for an owned wand. The word stays the same for every family, because saves know it. */
	FName MakeId();
	bool IsInstanceId(FName Id);

	/** A wand of its own from a row of Items.json, at rank I. For the two that every mage starts with. */
	FRPGItemRow Make(const URPGDataSubsystem& Data, const FRPGItemRow& Base);
	/** The same with more traits the rarer it is, as many as it bears. Never below the rarity of the row. How strong it is, is a matter of its rank. */
	FRPGItemRow Roll(const URPGDataSubsystem& Data, const FRPGItemRow& Base, ERPGRarity Rarity);

	/** 4 is "IV". */
	FString ToRoman(int32 Number);

	/** Cleans up what an owned weapon says about itself: names, lists and what is left of oaths. Its numbers come from RPGBond::WorkOut. */
	void Sanitize(FRPGItemRow& Row);

	/** Whether the trait would do anything for the attack. */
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
