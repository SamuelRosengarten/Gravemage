#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class URPGDataSubsystem;

/**
 * Two weapons of a kind become one: what there is to choose from, and exactly what comes of a choice. There are no dice in it, and the window of
 * the forge shows the same result that the last blow makes. What it may be worth is a matter of RPGBond. Depends on Core only. See docs/FORGE.md.
 */
namespace RPGMerge
{
	/** What the player has decided. */
	struct FPlan
	{
		FName Bond;
		/** Only for a graft. */
		FName Graft;
		/** Rows of Items.json, the leading one first, and at least one of each weapon. */
		TArray<FName> Heads;
		TArray<ERPGWandTrait> Traits;
		FName Grip;
		/** One of theirs, or what two of them become. */
		FName Heart;
		/** One for each blow. */
		TArray<FName> Pieces;
		/** An item, and the one trait that it gives. */
		FName Catalyst;
		ERPGWandTrait CatalystTrait = ERPGWandTrait::None;
		/** What it was quenched in and how well it was struck, 0 to 1. */
		FName Finish;
		float Skill = 0.f;
	};

	/** Everything that the two bring along. */
	struct FOffer
	{
		TArray<FName> FirstHeads;
		TArray<FName> SecondHeads;
		TArray<ERPGWandTrait> Traits;
		TArray<FName> Grips;
		/** The mixed one is the last. */
		TArray<FName> Hearts;
		TArray<FName> Pieces;
	};

	struct FResult
	{
		/** Without an id. */
		FRPGItemRow Weapon;
		/** Not registered yet. */
		FRPGSpellRow Attack;
		int32 Strain = 0;
		int32 Bears = 0;
		/** Marrow that is left over. */
		int32 Melted = 0;
		/** Compared with the first weapon, in a few words each. */
		TArray<FString> Gained;
		/** What of both is not in it any more. */
		TArray<FString> Lost;
	};

	FOffer ListOffer(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second);
	/** A good first choice for this bond: the first weapon leads, and the most important things that fit without a curse come along. */
	FPlan Suggest(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, FName Bond);
	/** False with a reason when it cannot be done. Always gives the same for the same plan. */
	bool Make(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, const FPlan& Plan, FResult& OutResult, FString* OutProblem = nullptr);
}
