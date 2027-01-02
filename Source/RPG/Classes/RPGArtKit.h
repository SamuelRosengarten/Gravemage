#pragma once

#include "CoreMinimal.h"
#include "Magic/RPGSpellCombat.h"

class AActor;
class ARPGFXField;
class ARPGMageCharacter;
class URPGStatsComponent;
struct FRPGItemRow;

/** What the arts of Summoner, Reaper, Ranger and Alchemist have in common. */
namespace RPGArtKit
{
	/** Names the harm that an art does. No piece of the weapon answers to it, and it leaves no marks. */
	extern const FName Source;

	/** The weapon in the hand, or null. */
	const FRPGItemRow* FindWeapon(const ARPGMageCharacter& Player);
	/**
	 * A blow that is worth so many of the quick strikes of the class, with the weapon and the stats in it. So an art grows exactly as fast as
	 * the weapon does, and docs/POWER.md holds for it too. Its critical hits are those of the player.
	 */
	FRPGSpellCast MakeBlow(const ARPGMageCharacter& Player, ERPGElement Element, float Strikes, float Knockback, ERPGBlowWeight Weight);

	/** Takes so much of the pool, or tells that there is not enough. */
	bool Pay(ARPGMageCharacter& Player, float Amount);

	/** The feet of somebody, on the ground. */
	FVector GetGround(const AActor& Who);
	/** Null without the art of the effects. */
	ARPGFXField* GetField(const UObject* WorldContext);
	/** A sign over a head, Above it by so many cm. It stays until it is released. */
	FRPGFXHandle AddSign(const AActor& Over, ERPGFXSheet Sheet, int32 Frame, int32 Frames, ERPGFXRamp Ramp, float Size, float Above);
	double Now(const UObject* WorldContext);
}
