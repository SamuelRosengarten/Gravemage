#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class AActor;
struct FRPGBlowRow;
struct FRPGSpellCast;
class URPGDataSubsystem;

/** What the parts of a weapon do to its blows before they land. What happens when they land is in RPGForgeComponent. Rules in docs/FORGE.md. */
namespace RPGForge
{
	constexpr int32 Blows = 3;
	/** The same part three times is as good as it gets. */
	constexpr int32 MostRank = 3;

	const FRPGTrophyRow* FindGrip(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon);
	const FRPGTrophyRow* FindHeart(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon);
	/** Blow counts from 1. */
	const FRPGTrophyRow* FindPiece(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow);

	/** Tempo, reach and force of one blow with this grip, and with a piece that changes its shape. */
	void ShapeBlow(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow, bool bDash, FRPGBlowRow& Row);
	/** Element and light of the heart. */
	void Dress(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, FRPGSpellCast& Spell);

	// Bonds. The belt asks for these, and URPGForgeComponent of the player keeps count.

	/** The attack that the right button does next: the weapon's own, the link that its chain has come to, or the graft that is awake. */
	FName GetOwnAttack(const AActor* Player, const FRPGItemRow& Weapon);
	/** The second head of a graft is awake: free, and it has a wait of its own. */
	bool IsGraftAwake(const AActor* Player, const FRPGItemRow& Weapon);
	/** The own attack was paid for and begins. Moves the chain on, puts the graft to sleep and lets a curse take its share. */
	void NoteOwnAttack(const AActor* Player, const FRPGItemRow& Weapon);
	/** Breath for each use of the own attack. */
	float GetBondStamina(const FRPGWandProps& Weapon);
	/** What goes off together with the own attack, or null. OutPower is its strength. */
	const FRPGSpellRow* FindTwin(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, float& OutPower);

	/** What the blow is to its neighbours: its piece, and the heart. */
	TArray<FName> GetNatures(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow);
	/** The reaction between two blows that follow each other, or None. */
	FName FindReaction(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 First, int32 Then);

	struct FReaction
	{
		FName Id;
		/** Natures that lead to it. Any of Then, or the third blow when Then is empty. */
		TArray<FName> First;
		TArray<FName> Then;
		const TCHAR* Name;
		const TCHAR* Text;
	};
	/** All of them, in the order of the book. */
	TConstArrayView<FReaction> GetReactions();
	const FReaction* FindReactionRow(FName Id);

	/** Drops parts that do not exist or sit where they do not belong. */
	void Sanitize(const URPGDataSubsystem& Data, FRPGWandProps& Weapon);
}
