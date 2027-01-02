#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "FX/RPGFXTypes.h"
#include "Magic/RPGSpellCombat.h"

class ARPGMageCharacter;
class URPGClassArt;
class URPGMeleeComponent;
struct FRPGDamageInfo;

/**
 * What the arts of the classes have in common. Their harm is counted in blows: one is the average of the chain of the weapon in the hand,
 * so an art grows with the weapon and never instead of it (docs/POWER.md, rule 6).
 */
namespace RPGArt
{
	/** Harm of one average blow of the chain, before critical hits. The only place that has to know how strong a weapon is. */
	float GetBlow(const ARPGMageCharacter& Player);

	/**
	 * An attack of the art that is worth so many blows, with the critical hits, the reach and the posture harm of the player. Its harm counts
	 * as that of the art: IsOwn knows it again. Kind and weight say how it feels, and whether it can execute.
	 */
	FRPGSpellCast MakeCast(const URPGClassArt& Art, const FRPGSpellRow& Row, float Blows, ERPGBlowKind Kind, ERPGBlowWeight Weight);
	/** An empty row with the shape and the element, in the family of the player. */
	FRPGSpellRow MakeRow(const URPGClassArt& Art, ERPGSpellShape Shape, ERPGElement Element);
	bool IsOwn(const URPGClassArt& Art, const FRPGDamageInfo& Info);
	/** A blow of the weapon itself, and not a wound that burns, a piece or a payload without weight. */
	bool IsRealBlow(const URPGClassArt& Art, const FRPGDamageInfo& Info);

	URPGMeleeComponent* GetMelee(const ARPGMageCharacter& Player);
	/** Dead or on the knees: whatever was begun is over. */
	bool IsFallen(const ARPGMageCharacter& Player);

	/** No blow and no sip can begin, and the feet are this slow. A roll is still possible unless Commit says otherwise. */
	void FillHands(ARPGMageCharacter& Player, float WalkScale);
	void FreeHands(ARPGMageCharacter& Player);

	/** Attacker stands in the back of Victim. */
	bool IsBehind(const AActor& Victim, const FVector& Attacker);
	/** Where somebody hits from, as seen from Center. Zero when nobody knows. */
	FVector GetWayOfHarm(const FRPGDamageInfo& Info, const FVector& Center);

	/** The point under the cursor, at most Range away, on the ground. */
	FVector GetAimedGround(const ARPGMageCharacter& Player, float Range);
	/** What lies under the feet. */
	FVector GetFeet(const ARPGMageCharacter& Player);

	void Cue(const ARPGMageCharacter& Player, const TCHAR* Name);
	/** A ring that runs out over the ground, with light. */
	void Ring(const ARPGMageCharacter& Player, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Seconds);
	/** Glints around the body. */
	void Glitter(const ARPGMageCharacter& Player, const FRPGFXLook& Look, int32 Number);
	/** Flames, runes or whatever Sheet is, that go round the body until they are released. Place and Places put several of them evenly. */
	FRPGFXHandle Circle(const ARPGMageCharacter& Player, ERPGFXSheet Sheet, const FRPGFXLook& Look, float Size, float Radius, float Height, int32 Place, int32 Places);
	void EndCircle(const ARPGMageCharacter& Player, FRPGFXHandle& Handle);
}
