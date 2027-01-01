#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "FX/RPGFXBlades.h"
#include "FX/RPGFXTypes.h"

class UWorld;

/** Pictures of blades: cuts, thrusts, raised shields and smoke. Built from the shared sprites. Without them nothing is drawn. */
namespace RPGMeleeFX
{
	/** Trails in the colours of the element, or of the family when the weapon is plain steel. Heavier blows hang in the air for longer. */
	FRPGTrailStyle MakeStyle(const FRPGFXLook& Look, ERPGWeaponFamily Family, ERPGBlowWeight Weight);
	/** A blow in the shape of its kind, for those that no hand leads and for what a weapon alone does not show. Arc is in degrees. */
	void Blow(UWorld* World, ERPGBlowKind Kind, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGTrailStyle& Style);
	/** The light of a cut that a hand leads. The trail of the weapon draws the steel, this is what hangs in the air after it. */
	void Crescent(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGTrailStyle& Style);
	/** Silk, or a rope, pulled tight between two points. */
	void Thread(UWorld* World, const FVector& Start, const FVector& End, const FRPGFXLook& Look, bool bRope);
	/** Two red cuts that cross in one body. */
	void Cross(UWorld* World, const FVector& Location, const FVector& Way, const FRPGFXLook& Look);
	/** A neat row of holes along a way. */
	void Stitches(UWorld* World, const FVector& Start, const FVector& End, const FRPGFXLook& Look);
	/** What burns, smokes or freezes under an arc, or along a way when Arc is 0. */
	void Wake(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, ERPGElement Element);
	/** The ground splits from Start on. */
	void Split(UWorld* World, const FVector& Start, const FVector& Direction, float Length, float Width, const FRPGFXLook& Look);
	/** The line that something fast leaves in the air. A finisher cuts the air itself open. */
	void Streak(UWorld* World, const FVector& Start, const FVector& End, float Width, const FRPGFXLook& Look, ERPGBlowWeight Weight = ERPGBlowWeight::Heavy);
	/** Dust and stones where a heavy thing comes down. With bErupts what the weapon is made of breaks out of the ground: blood, flames, roots. */
	void Impact(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Power, bool bErupts);

	/** An arc that stands in front of a raised shield until it is released. Call it every frame. */
	void HoldGuard(UWorld* World, FRPGFXHandle& Handle, const FVector& Center, const FVector& Direction, const FRPGFXLook& Look, float Strength);
	void EndGuard(UWorld* World, FRPGFXHandle& Handle);
	/** A blow glances off. A parry flashes. */
	void Block(UWorld* World, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, bool bParry);

	/** Clouds for one moment. Call it again and again while the smoke stands. */
	void SmokePuff(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, int32 Number);
}
