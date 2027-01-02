#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class URPGDataSubsystem;

/**
 * The rules for fusing the attacks of two wands. Depends on Core only.
 *
 * A fused attack holds two or three simple spells. The shape that is best at carrying (see GetCarrierRank in the .cpp) stays the
 * outside of the attack and the others become its payloads, released where the carrier hits, ticks, jumps, breaks or arrives.
 * The same spell twice does not become a payload: it makes that spell bigger. The order of the spells never matters.
 *
 * Fusing trades speed for weight. The new attack waits almost as long as its slowest part, and every part hits as hard as that
 * wait deserves, so a quick little bolt grows into something heavy.
 *
 * The weapons of the other classes follow the same rules. What moves the player carries, a plain cut or a thrown blade is carried.
 * Weapons of two families never fuse.
 */
namespace RPGSpellFusion
{
	constexpr int32 MaxIngredients = 3;

	/** The simple spells inside a spell: the spell itself, or everything a fusion was made from. Empty when any of them is unknown. */
	TArray<FName> GetIngredients(const URPGDataSubsystem& Data, FName SpellId);

	/** The same, in the order in which they carry each other: the first one leads the blow. */
	TArray<FName> RankIngredients(const URPGDataSubsystem& Data, FName SpellId);

	/** Builds the row of an attack with exactly these two or three simple spells in it, without registering it. */
	bool CombineAll(const URPGDataSubsystem& Data, const TArray<FName>& Attacks, FRPGSpellRow& OutRow);

	/** Builds the row of First + Second without registering it. Returns false and says why when they cannot be fused. */
	bool Combine(const URPGDataSubsystem& Data, FName First, FName Second, FRPGSpellRow& OutRow, FString* OutProblem = nullptr);

	/** The id of a weapon whose attacks are held together in another way than fused: "Chained-Fireball+FrostNova", the leading one first. */
	FName MakeBondId(FName Bond, const TArray<FName>& Attacks);

	/** The row of any attack by its id, without registering it. */
	bool BuildFromId(const URPGDataSubsystem& Data, FName SpellId, FRPGSpellRow& OutRow);

	/** Finds a simple or fused spell. A fused one is built from its id and registered when it is not known yet. Null when it cannot exist. */
	const FRPGSpellRow* FindOrBuild(URPGDataSubsystem& Data, FName SpellId);

	/** A simple spell put in several times. One copy is the spell itself. */
	FRPGSpellRow Grow(const FRPGSpellRow& Base, int32 Copies);

	/** The same attack with a larger radius and reach, for the player's stat AreaSize. */
	FRPGSpellRow ScaleArea(const FRPGSpellRow& Base, float Scale);

	/** The hand-named fusion with exactly these ingredients, or null. */
	const FRPGFusionRow* FindRecipe(const URPGDataSubsystem& Data, const TArray<FName>& Ingredients);

	/** The first element in the spell that is not its own. Its own again when there is no other. */
	ERPGElement GetSecondElement(const FRPGSpellRow& Row);

	/** The attacks inside a fused one that are not its carrier, for pictures. A giant attack lists itself. Empty for simple ones. */
	TArray<const FRPGSpellRow*> GetInnerAttacks(const URPGDataSubsystem& Data, const FRPGSpellRow& Row);

	/** What the hits do besides damage, as short words: "Burns", "Slows". */
	TArray<FString> GetEffectWords(const FRPGSpellRow& Row);
}
