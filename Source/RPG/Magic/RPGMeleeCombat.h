#pragma once

#include "CoreMinimal.h"
#include "Magic/RPGSpellCombat.h"

class ARPGMageCharacter;

/**
 * The blows of the swinging classes. They need no player and can happen anywhere, so that a payload, an echo and the hand itself use
 * the same ones. What only a body can do, combos, leaps, raising a shield, is in URPGMeleeComponent.
 */
namespace RPGMeleeCombat
{
	/** Asks for a moment of stillness. Once for each blow, however many it hits. */
	void HitStop(const UWorld* World, float RealSeconds);
	/** What a blow that has met somebody feels like: stillness, a shake and a sound by its weight. */
	void Feel(UWorld* World, ERPGBlowWeight Weight);

	/** Everyone whose body the blade touches. An Arc of 360 is a full circle. */
	RPGSpellCombat::FTargets FindTargetsInArc(const UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc);
	/** The enemy that the player means: near the cursor, or in front of them. Null when there is none within Range. */
	AActor* FindAimed(const ARPGMageCharacter& Player, float Range);
	/** Where a blow should go: at the enemy closest to where the player aims, if there is one near enough. */
	FVector AssistAim(const ARPGMageCharacter& Player, float Reach);
	/** How far the player can go in this direction before a wall, or the edge of the ground when bStayOnFloor. */
	float FindClearWay(const ARPGMageCharacter& Player, const FVector& Direction, float Distance, bool bStayOnFloor);
	/** Puts the player on free ground at Landing, or as close to it as possible on the way back to Start. False when there is none. */
	bool Land(ARPGMageCharacter& Player, const FVector& Start, const FVector& Landing);

	/** What one cut met. */
	struct FCut
	{
		int32 Hits = 0;
		/** The nearest enemy that was hit. It may be dead. */
		TWeakObjectPtr<AActor> First;
		/** Where it stood, or the end of the blade when nobody was there. */
		FVector Point = FVector::ZeroVector;
	};
	/** One blow in front of Center, or all around, with the picture of its kind unless the hand draws it. Row.Range is the reach. */
	FCut Cut(const FRPGSpellCast& Spell, UWorld* World, const FVector& Center, const FVector& Direction, float Arc, bool bBackhand, float DamageScale);

	/** The ground breaks: Row.Radius, then the shock wave, and the split ahead. Repeats itself for some twists. */
	void Slam(const FRPGSpellCast& Spell, UWorld* World, const FVector& Ground, const FVector& Direction, float DamageScale = 1.f);

	/** Releases everything that a merged attack carries. Things that fly leave as a fan in Direction, the rest happens at Location. */
	void ReleasePayloads(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, float DamageScale, AActor* Victim);

	/** A melee attack as a payload or an echo: at Location, by nobody's hand. */
	void CastAt(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, AActor* Ignored);
}
