#pragma once

#include "CoreMinimal.h"
#include "CollisionShape.h"
#include "Core/RPGDataRows.h"
#include "FX/RPGFXBlow.h"
#include "FX/RPGFXTypes.h"

class AActor;
class UWorld;
struct FHitResult;

/** One released attack: its row and the stats of the caster and the wand at that moment. Safe to keep after the caster is gone. */
struct FRPGSpellCast
{
	FRPGSpellRow Row;
	/** Elements and tint for the effects. Fused attacks show both elements. */
	FRPGFXLook Look;
	/** Item id of the wand. Kills are credited to it. */
	FName WandId;
	TWeakObjectPtr<AActor> Caster;
	float SpellPower = 1.f;
	float CritChance = 0.f;
	float CritDamage = 1.f;

	/**
	 * Fused attacks only: the rows of Row.Payloads, in the same order and ready to cast. Payloads are cast without payloads of
	 * their own, so an attack can never set itself off again.
	 */
	TSharedPtr<const TArray<FRPGSpellRow>> Payloads;

	/** From the wand. */
	int32 Pierces = 0;
	bool bSplits = false;
	float CritMana = 0.f;
	/** From the player: makes burning, bleeding and poison stronger, as a share. */
	float AfflictionPower = 0.f;

	// How it strikes, see RPGCombo::Dress. None stands for blows that nobody has described, such as those of the oaths.
	ERPGBlowKind Kind = ERPGBlowKind::None;
	ERPGBlowWeight Weight = ERPGBlowWeight::Medium;
	ERPGBlowDeath Death = ERPGBlowDeath::None;
	/** Longest step into it, in cm. */
	float Step = 120.f;
	/** Lunges that end behind whoever is meant. */
	bool bThrough = false;
	/** Slams that split the ground ahead: how far, and with which part of the damage. */
	float Split = 0.f;
	float SplitDamage = 0.f;
	/** Which blow of the chain, from 1. 0 for everything else, so that no piece of the weapon answers. */
	int32 BlowIndex = 0;
	/** Multiplies what the weight of the blow wears off a posture. */
	float PostureScale = 1.f;
	/** Of the harm, against somebody who has not been hurt yet. */
	float OpeningScale = 1.f;
	/** The weapon in the hand draws its own way through the air, so that no picture is needed. Only known to URPGMeleeComponent. */
	bool bByHand = false;

	int32 GetPayloadCount() const { return Payloads.IsValid() ? Payloads->Num() : 0; }
	bool HasInfusion(ERPGElement Element) const { return Row.Infusions.Contains(Element); }
};

/** Targeting and damage shared by every spell shape. */
namespace RPGSpellCombat
{
	using FTargets = TArray<TWeakObjectPtr<AActor>>;

	/** Alive, has health and is not on the player's team. */
	bool IsTarget(const AActor* Actor);

	/** Bosses and other heavy bodies resist being dragged around. */
	bool IsHeavy(const AActor* Actor);

	/** Valid targets touching a vertical cylinder-like volume. Height does not matter, the game is played on a plane. */
	FTargets FindTargets(const UWorld* World, const FVector& Center, float Radius);

	/** Valid targets touching a thick horizontal line, nearest first. */
	FTargets FindTargetsOnLine(const UWorld* World, const FVector& Start, const FVector& End, float Radius);

	/** Sweeps against walls and props only. Characters, projectiles, pickups and loose physics bodies are ignored. */
	bool SweepWorld(const UWorld* World, const FVector& Start, const FVector& End, const FCollisionShape& Shape, const AActor* Ignored, FHitResult& OutHit);

	/** Launch velocity away from Center with some lift. A negative strength pulls, without lift. */
	FVector MakeKnockback(const FVector& Center, const AActor& Victim, float Strength, const FVector& Fallback);

	/** Point on the victim's body that faces Source. */
	FVector HitPoint(const FVector& Source, const AActor& Victim);

	/** Rolls the critical hit, applies the damage and frost, and plays the hit burst. Returns the damage applied. */
	float Hit(const FRPGSpellCast& Spell, AActor* Victim, const FVector& HitLocation, const FVector& Knockback, float DamageScale = 1.f);

	/** Hits every target around Center once. First is hit even when it only touches the edge. Returns the number of hits. */
	int32 HitArea(const FRPGSpellCast& Spell, const UWorld* World, const FVector& Center, float Radius, const FVector& Fallback,
		AActor* First = nullptr, float DamageScale = 1.f, float KnockbackScale = 1.f);

	/** How hard the world feels this attack, see FRPGWorldStrike. Radius is that of a blast, or 0 for a blade. */
	float GetForce(const FRPGSpellCast& Spell, float Radius);
	/** Tells the world about it. HitArea does so itself. */
	void StrikeWorld(const FRPGSpellCast& Spell, const UWorld* World, const FVector& Location, const FVector& Direction, float Radius, float Arc, float Force,
		const FHitResult* Direct = nullptr);

	/** The nearest target that is not in Ignored, or null. */
	AActor* FindNearest(const UWorld* World, const FVector& Center, float Radius, const TArray<const AActor*>& Ignored);

	// Shapes that need no actor of their own. They can start anywhere, not only at the mage.

	void Nova(const FRPGSpellCast& Spell, UWorld* World, const FVector& Center, const FVector& Direction);
	/** Strikes First and leaps on from it. Row.Radius is the reach of a leap and Row.Count the number of leaps. */
	void Chain(const FRPGSpellCast& Spell, UWorld* World, const FVector& Start, AActor* First, const FVector& Direction);
	/** Where a beam ended, and the first enemy in it. */
	struct FBeamHit
	{
		FVector End = FVector::ZeroVector;
		TWeakObjectPtr<AActor> First;
	};
	/** Muzzle is only where the beam is drawn from. Ignored does not stop it. */
	FBeamHit BeamLine(const FRPGSpellCast& Spell, UWorld* World, const FVector& Start, const FVector& Muzzle, const FVector& Direction,
		const AActor* Ignored, float Lifetime);

	/** The picture of something bursting, in the look of the spell. Fused ones are larger and show the second element as well. */
	void ShowBlast(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, float Radius, float Power);
	/** Effects that only know a colour find both elements after this. */
	void RememberLook(const FRPGSpellCast& Spell, UWorld* World);

	// Payloads

	/**
	 * Everything that spells set off on their own is paid from one small budget per world that refills with time.
	 * When it is empty the extra effect is skipped, so no fusion can flood the game.
	 */
	bool SpendBudget(const UWorld* World, float Cost);

	/** One payload as a spell of its own, without payloads. */
	FRPGSpellCast MakePayload(const FRPGSpellCast& Spell, int32 Index, float DamageScale);
	/** Releases a payload at a point: projectiles fly out as a ring of Shards, the other shapes happen there. */
	void CastPayload(const FRPGSpellCast& Spell, int32 Index, UWorld* World, const FVector& Location, const FVector& Direction,
		float DamageScale, AActor* Ignored = nullptr, int32 Shards = 6);
	/** The same for any spell without payloads. */
	void CastAt(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, const FVector& Direction, AActor* Ignored, int32 Shards);
	/** Fires a projectile or beam payload at the nearest enemy, or in a random direction. */
	void ShootPayload(const FRPGSpellCast& Spell, int32 Index, UWorld* World, const FVector& Location, float Reach, float DamageScale);
	/** Seconds between two releases, for carriers that last. */
	float GetPayloadInterval(const FRPGSpellRow& Payload);
}
