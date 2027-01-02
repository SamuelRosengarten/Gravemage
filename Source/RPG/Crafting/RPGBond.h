#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class URPGDataSubsystem;

/**
 * The rules of docs/POWER.md: what a weapon deals, what it bears and what it does to its owner when it bears too much. All of it is worked out from
 * what was decided about the weapon (its heads, bond, rank, traits and finish) and never from older numbers, so nothing can add up. Depends on Core
 * only. The numbers are in Content/Data: MergeRules, Bonds, Curses and Catalysts. Tools/Balance/merge_budget.py works the same out on paper.
 */
namespace RPGBond
{
	/** Ids of Bonds.json. */
	extern const FName Fused;
	extern const FName Chained;
	extern const FName Grafted;
	extern const FName Twinned;
	/** What can wake a graft. */
	extern const FName ThirdBlow;
	extern const FName Dodge;
	extern const FName Kill;
	/** What a weapon can be quenched in. */
	extern const FName Water;
	extern const FName Blood;
	extern const FName Oil;

	/** Reads the files, if that has not been done yet. Never in a fight. */
	void Load();
	/** A number of MergeRules.json. 0 and an error in the log when there is none. */
	float Rule(const TCHAR* Name);
	const TArray<FRPGBondRow>& GetBonds();
	const FRPGBondRow* FindBond(FName Id);
	const FRPGCurseRow* FindCurse(FName Id);
	/** Null for items that do nothing in a merge. */
	const FRPGCatalystRow* FindCatalyst(FName ItemId);
	const TArray<FRPGCatalystRow>& GetCatalysts();
	/** What two hearts become, whichever is first. Null for the same one twice. */
	const FRPGTrophyRow* FindMixedHeart(const URPGDataSubsystem& Data, FName First, FName Second);

	const TCHAR* GetGraftText(FName Graft);
	const TCHAR* GetFinishText(FName Finish);
	/** The sheen that it leaves on the weapon. Black for none. */
	FLinearColor GetFinishColor(FName Finish);

	/** The attacks that are bound in the weapon, the leading one first. At least one for every weapon that has a known look. */
	TArray<FName> GetAttacks(const URPGDataSubsystem& Data, const FRPGWandProps& Wand);

	// Harm

	/** What the own attack of a weapon does without the strength of its owner. */
	struct FHarm
	{
		/** In a second, against one, and against five who stand together. */
		float Single = 0.f;
		float Group = 0.f;
		/** Against one, the strongest single use. */
		float Press = 0.f;
	};
	/** The weapon as it is in Items.json. */
	FHarm GetHeadHarm(const URPGDataSubsystem& Data, FName Head);
	/** An owned weapon at rank I, with its Measure. */
	FHarm GetHarm(const URPGDataSubsystem& Data, const FRPGWandProps& Wand);

	// Strain

	int32 GetTraitStrain(ERPGWandTrait Trait);
	int32 GetStrain(const URPGDataSubsystem& Data, const FRPGWandProps& Wand);
	/** How much a weapon of this rank bears without a curse. */
	int32 GetBearing(int32 Rank);

	/** 1 + 0.25 for each rank above the first. The only thing that raises the harm. */
	float GetRankHarm(int32 Rank);
	/** Marrow for the step to this rank. */
	int32 GetRankPrice(int32 Rank);
	/** What a weapon that is melted leaves. */
	int32 GetMeltWorth(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon);

	/** Sets every number of an owned weapon, its curse and its attack. Does nothing when its look is not known. */
	void WorkOut(const URPGDataSubsystem& Data, FRPGItemRow& Row);

	/**
	 * Makes a weapon from before the rules into one that keeps to them: finds its heads, its rank and the traits that it can bear. Returns the
	 * marrow that pays for what was taken away. Find looks a weapon up by its id while nothing has been registered yet.
	 */
	int32 BringUnderRules(const URPGDataSubsystem& Data, FRPGItemRow& Row, int32 HighestRank, TFunctionRef<const FRPGItemRow*(FName)> Find);
}
