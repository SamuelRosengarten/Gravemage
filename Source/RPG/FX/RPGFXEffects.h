#pragma once

#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"

class ARPGFXField;
class USceneComponent;

/**
 * Finished effects made of sprites, for spells and enemies. All of them need ARPGFXField::HasArt.
 * Ground heights are taken from the location for marks that belong to an attack, everything else uses the flat ground at Z = 0.
 */
namespace RPGFX
{
	// Casting

	/** Power streams into the staff during a wind-up. */
	void Gather(ARPGFXField& Field, const FVector& Location, const FRPGFXLook& Look, float Radius, int32 Number, float Duration);
	/** The moment a spell leaves the staff. Power 1 is an ordinary cast. */
	void Release(ARPGFXField& Field, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, float Power);
	/** Rune circle under a caster. Calling it again while Circle lives keeps it there instead of drawing a new one. */
	void CastCircle(ARPGFXField& Field, FRPGFXHandle& Circle, const USceneComponent* Caster, const FRPGFXLook& Look, float Diameter, float Seconds);

	// Impacts

	void Explosion(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Power);
	void Hit(ARPGFXField& Field, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, bool bCritical);
	/** Crystals burst out of the ground in rings around Location. */
	void FrostNova(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look);
	/** One flash of lightning with side branches. Width 9 is a spell, 5 a spark. */
	void Lightning(ARPGFXField& Field, const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width);
	void Beam(ARPGFXField& Field, const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width, float Lifetime);

	// Parts

	void Shockwave(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Lifetime, float Delay = 0.f);
	void Sparks(ARPGFXField& Field, const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FRPGFXLook& Look);
	/** Splinters and stones that fall and stay for a moment. */
	void Debris(ARPGFXField& Field, const FVector& Location, int32 Number, float Speed, float Size, ERPGFXRamp Ramp);
	void Smoke(ARPGFXField& Field, const FVector& Location, float Radius, int32 Number, ERPGFXRamp Ramp, float Opacity = 0.6f);
	void Trail(ARPGFXField& Field, const FVector& Location, const FVector& Direction, float Size, const FRPGFXLook& Look);
	/** What an element leaves on the ground. */
	void Aftermath(ARPGFXField& Field, const FVector& Location, float Diameter, const FRPGFXLook& Look, float Seconds);
	/** Glints that swell and fade around Location. */
	void Glitter(ARPGFXField& Field, const FVector& Location, const FVector& Extent, int32 Number, const FRPGFXLook& Look, float Seconds);
	/** A clump that shoots out of the ground, stands for Hold seconds and fades. Ice, blood crystal or roots by sheet and ramp. */
	void Sprout(ARPGFXField& Field, ERPGFXSheet Sheet, const FVector& Ground, float Size, ERPGFXRamp First, ERPGFXRamp Second, float Delay, float Hold,
		float Opacity = 1.f);

	// Marks

	/** Where a player spell will land: a thin circle in the spell's own colours. */
	void SpellMark(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Seconds);

	// Enemies

	/** Ramp in which an enemy's element burns. Physical ones burn blood red. */
	ERPGFXRamp GetHostileRamp(ERPGElement Element);
	/** Something bursts out of a marked circle: roots, ice, flames, lightning or blood crystals. */
	void Eruption(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element, float Hold);
	/** A falling hazard hits the ground. */
	void Crash(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element);
	/** A heavy blow cracks the ground around a boss. */
	void Slam(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element);
	/** A blade sweeps over the ground in front of a fighter. Center is the middle of the area that was hit. */
	void Cut(ARPGFXField& Field, const FVector& Origin, const FVector& Center, float Radius, ERPGElement Element);
	/** Flames that ride on a shock front with this radius. */
	void FrontFlames(ARPGFXField& Field, const FVector& Ground, float Radius, float Speed, ERPGElement Element, int32 Number);
	/** An enemy shot breaks on a wall or a body. */
	void ShotBreaks(ARPGFXField& Field, const FVector& Location, const FVector& Direction, ERPGElement Element, float Size);
}
