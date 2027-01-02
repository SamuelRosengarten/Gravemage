#pragma once

#include "Core/RPGDataRows.h"
#include "CoreMinimal.h"
#include "RPGSigils.generated.h"

/** Content/Data/Sigils.json: what comes of one, two or three sigils of the Mage. Written by Tools/Data/make_sigils.py, which also says how it is thought out. */
USTRUCT()
struct RPG_API FRPGSigilRow
{
	GENERATED_BODY()

	/** One letter for each element, in the order of ERPGElement: A F I L N V B. The third spells of triples are called Then and a letter. */
	UPROPERTY() FName Id;
	UPROPERTY() TArray<ERPGElement> Sigils;
	UPROPERTY() FString DisplayName;
	UPROPERTY() FString Text;
	/** Damage is that of one hit, in blows of the wand. */
	UPROPERTY() FRPGSpellRow Spell;
	/** Novas: around the caster and not at the cursor. */
	UPROPERTY() bool bAtSelf = false;
	/** What it wears off a posture, as a multiple. */
	UPROPERTY() float Posture = 1.f;
	/** Seconds for which everybody in it stands still. */
	UPROPERTY() float Freeze = 0.f;
	/** The row that follows at the same place. None for none. */
	UPROPERTY() FName Then;
};

namespace RPGSigils
{
	/** Reads the file once. */
	void Load();
	const FRPGSigilRow* Find(FName Id);
	/** In any order, one to three of them. */
	const FRPGSigilRow* Find(TArray<ERPGElement> Sigils);
}
