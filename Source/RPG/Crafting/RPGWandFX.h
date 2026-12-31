#pragma once

#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"

class AActor;
class UStaticMeshComponent;
class UWorld;
struct FRPGSpellRow;

/** Looks that only the wands have: blood, bones and things that burst out of the ground. Built from the shared sprites. */
namespace RPGWandFX
{
	/** Elements and tint of an attack. Fused ones show both elements. */
	FRPGFXLook MakeLook(const FRPGSpellRow& Row);

	/** A thick, lumpy jet of blood that drips. Thin ones are tendons. */
	void BloodStream(UWorld* World, const FVector& Start, const FVector& End, float Width, float Lifetime);
	void BloodBurst(UWorld* World, const FVector& Location, float Radius);
	/** Something in the look's elements shoots out of the ground: blood crystals, flames, ice, roots. */
	void Eruption(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Shake = 0.35f);
	/** Stolen life runs from the victim to the thief. */
	void LifeDrain(UWorld* World, const FVector& From, const FVector& To);

	/** Adds a sculpted model from /Game/Gore to Host, Length cm long. Null when it has not been imported. */
	UStaticMeshComponent* AddGore(AActor* Host, const TCHAR* Name, float Length);
}
