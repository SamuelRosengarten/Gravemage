#pragma once

#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"

class UWorld;

/** Pictures of blades: cuts, thrusts, raised shields and smoke. Built from the shared sprites. Without them nothing is drawn. */
namespace RPGMeleeFX
{
	/** A crescent that sweeps around Center over the front that Direction points at. Backhand sweeps the other way. */
	void Crescent(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, const FRPGFXLook& Look, bool bBackhand, float Power = 1.f);
	/** Two crescents that close the circle. */
	void Circle(UWorld* World, const FVector& Center, float Reach, const FRPGFXLook& Look, float Degrees);
	/** The line that something fast leaves in the air. */
	void Streak(UWorld* World, const FVector& Start, const FVector& End, float Width, const FRPGFXLook& Look);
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
