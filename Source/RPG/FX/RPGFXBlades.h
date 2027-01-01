#pragma once

#include "CoreMinimal.h"
#include "Containers/ArrayView.h"
#include "FX/RPGFXBlow.h"
#include "FX/RPGFXTypes.h"

class ARPGFXField;

/** What a blade leaves in the air: a thin sheet with a bright edge where the tip was, and a tail that tears into strands. */
struct FRPGTrailStyle
{
	/** The edge, and the strands behind it. */
	ERPGFXRamp First = ERPGFXRamp::Physical;
	ERPGFXRamp Second = ERPGFXRamp::Physical;
	FLinearColor Tint = FLinearColor::White;
	/** Seconds until the tail is gone. */
	float Life = 0.16f;
	/** Share of the blade that leaves something, from the tip. */
	float Width = 0.8f;
	float Glow = 1.5f;
	float Cover = 0.85f;
	float Opacity = 1.f;
	/** Heavier blows throw more sparks, more light and a longer echo. */
	ERPGBlowWeight Weight = ERPGBlowWeight::Medium;
	/** What the blow throws on everything around it. */
	FLinearColor Light = FLinearColor(2.2f, 2.f, 1.7f);
};

/** Pictures of blows. Each kind has a shape of its own. All of them need ARPGFXField::HasArt. */
namespace RPGFX
{
	/** The sheet between two places of the same blade. Long ways are cut into smaller ones. A blade that moves along itself leaves nothing. */
	void TrailStep(ARPGFXField& Field, const FVector& HiltA, const FVector& TipA, const FVector& HiltB, const FVector& TipB, const FRPGTrailStyle& Style);

	/** A crescent of light around Center, or a whirl from 300 degrees on: a hot rim, torn strands, sparks, a light and a darker echo. Tilt lifts the side where it begins, as a share of Reach. */
	void Arc(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, float Degrees, bool bBackhand, float Tilt,
		const FRPGTrailStyle& Style, float Sweep);
	/** From over the head down to the ground in front. */
	void Chop(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, const FRPGTrailStyle& Style, float Sweep);
	/** A spear of light, widest near its beginning. */
	void Thrust(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style, float Sweep);
	/** The air itself is cut open from Start to End: black inside, and a moment later small cuts all along it. The last blow of a dagger. */
	void Slit(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style);
	/** A short, blunt front that is pushed ahead, with dust. */
	void Bash(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, const FRPGTrailStyle& Style);
	/** The ground splits along a line: cracks, stones and dust that run ahead. */
	void Split(ARPGFXField& Field, const FVector& Start, const FVector& Direction, float Length, float Width, const FRPGFXLook& Look);

	/** Something taut from end to end: silk, or a rope. */
	void Line(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style);
	/** Two short cuts through one body. */
	void Cross(ARPGFXField& Field, const FVector& Location, const FVector& Way, float Size, const FRPGTrailStyle& Style);
	/** What an element leaves on the ground under a blow: flames, vapour or ice. Nothing for the others. */
	void Wake(ARPGFXField& Field, TConstArrayView<FVector> Places, ERPGElement Element);

	/** Where a blow meets a body: a small flash, and sparks that go on the way of the blow. */
	void Struck(ARPGFXField& Field, const FVector& Location, const FRPGBlowLook& Blow, const FRPGFXLook& Look, bool bCritical);

	/** A red edge and soot behind it, heavy and torn. Nothing of the player's looks like it. */
	FRPGTrailStyle MakeHostileStyle(ERPGElement Element);
}
