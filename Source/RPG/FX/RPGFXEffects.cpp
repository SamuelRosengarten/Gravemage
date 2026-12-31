#include "FX/RPGFXEffects.h"

#include "Components/SceneComponent.h"
#include "FX/RPGFXField.h"

namespace RPGFXParts
{
	/** Explosions below this are the hits of small shots. */
	constexpr float BigRadius = 120.f;

	FRPGFXSprite Make(ERPGFXSheet Sheet, const FRPGFXLook& Look, const FVector& Location, float SizeStart, float SizeEnd, float Lifetime)
	{
		FRPGFXSprite Sprite;
		Sprite.Sheet = Sheet;
		Sprite.SetLook(Look);
		Sprite.Location = Location;
		Sprite.SetSize(SizeStart, SizeEnd);
		Sprite.Lifetime = FMath::Max(0.03f, Lifetime);
		return Sprite;
	}

	FVector Around(float Degrees)
	{
		const float Radians = FMath::DegreesToRadians(Degrees);
		return FVector(FMath::Cos(Radians), FMath::Sin(Radians), 0.f);
	}

	FVector OnGround(const FVector& Location)
	{
		return FVector(Location.X, Location.Y, 0.0);
	}

	/** A soft light that fades. Never covers anything. */
	void Flash(ARPGFXField& Field, const FRPGFXLook& Look, const FVector& Location, float Size, float Lifetime, float Opacity, int32 Frame = 0)
	{
		FRPGFXSprite Glow = Make(ERPGFXSheet::Glow, Look, Location, Size, Size * 0.75f, Lifetime);
		Glow.SetFrames(Frame, 1);
		Glow.Opacity = Opacity;
		Glow.FadeOut = Lifetime;
		Glow.Cover = 0.f;
		Field.Spawn(Glow);
	}

	void Star(ARPGFXField& Field, const FRPGFXLook& Look, const FVector& Location, float Size, bool bSharp, float Lifetime)
	{
		FRPGFXSprite Burst = Make(ERPGFXSheet::Impact, Look, Location, Size, Size, Lifetime);
		Burst.SetFrames(bSharp ? 8 : 0, 8);
		Burst.Roll = FMath::FRandRange(0.f, 360.f);
		Burst.Glow = 1.4f;
		Burst.Cover = 0.5f;
		Burst.Pull = 40.f;
		Burst.Importance = ERPGFXImportance::Key;
		Field.Spawn(Burst);
	}

	/** Fire that stands where something burnt. */
	void Flames(ARPGFXField& Field, const FRPGFXLook& Look, const FVector& Center, float Radius, int32 Number, float Size, float Seconds)
	{
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const FVector Spot = OnGround(Center) + Around(360.f * Index / Number + FMath::FRandRange(-20.f, 20.f)) * Radius * FMath::FRandRange(0.45f, 1.f);
			const float Height = Size * FMath::FRandRange(0.7f, 1.2f);
			FRPGFXSprite Flame = Make(ERPGFXSheet::Flame, Look, Spot, Height, Height * 0.35f, Seconds * FMath::FRandRange(0.7f, 1.2f));
			Flame.SetFrames(0, 16, 18.f);
			Flame.FramePhase = FMath::RandHelper(16);
			Flame.Pivot = FVector2f(0.f, 0.44f);
			Flame.bEaseIn = true;
			Flame.Ease = 2.5f;
			Flame.Glow = 1.3f;
			Flame.Cover = 0.6f;
			Flame.Delay = FMath::FRandRange(0.f, 0.08f);
			Field.Spawn(Flame);
		}
	}

	/** Bits of the second element of a fused spell. */
	void Accent(ARPGFXField& Field, const FVector& Location, float Radius, ERPGElement Element)
	{
		const FRPGFXLook Look(Element);
		switch (Element)
		{
		case ERPGElement::Fire:
			Flames(Field, Look, Location, Radius * 0.8f, 5, 110.f, 0.6f);
			break;
		case ERPGElement::Frost:
			for (int32 Index = 0; Index < 4; ++Index)
			{
				const FVector Spot = OnGround(Location) + Around(90.f * Index + FMath::FRandRange(-25.f, 25.f)) * Radius * 0.72f;
				RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, FMath::FRandRange(120.f, 170.f), ERPGFXRamp::Ice, ERPGFXRamp::Ice, 0.05f, 0.5f);
			}
			break;
		case ERPGElement::Lightning:
			for (int32 Index = 0; Index < 3; ++Index)
			{
				RPGFX::Lightning(Field, Location, OnGround(Location) + Around(120.f * Index + FMath::FRandRange(-40.f, 40.f)) * Radius + FVector(0.f, 0.f, 15.f), Look, 5.f);
			}
			break;
		case ERPGElement::Nature:
			RPGFX::Debris(Field, Location, 6, 800.f, 26.f, ERPGFXRamp::Nature);
			break;
		case ERPGElement::Void:
		{
			FRPGFXSprite Hole = Make(ERPGFXSheet::Void, Look, Location, Radius * 1.3f, Radius * 0.1f, 0.45f);
			Hole.SetFrames(0, 16, 20.f);
			Hole.bEaseIn = true;
			Hole.Ease = 2.f;
			Hole.Cover = 0.9f;
			Hole.Pull = 60.f;
			Field.Spawn(Hole);
			break;
		}
		case ERPGElement::Physical:
			RPGFX::Debris(Field, Location, 6, 900.f, 24.f, ERPGFXRamp::Rock);
			break;
		default:
			RPGFX::Glitter(Field, Location, FVector(Radius * 0.8f, Radius * 0.8f, 70.f), 10, Look, 0.5f);
			break;
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Parts

void RPGFX::Sparks(ARPGFXField& Field, const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FRPGFXLook& Look)
{
	const FVector Axis = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Heading = FMath::VRandCone(Axis, FMath::DegreesToRadians(SpreadDegrees));
		const bool bStreak = Index % 2 == 0;
		const float Size = bStreak ? FMath::FRandRange(26.f, 46.f) : FMath::FRandRange(14.f, 26.f);
		FRPGFXSprite Spark = RPGFXParts::Make(ERPGFXSheet::Ember, Look, Location, Size, Size * 0.6f, FMath::FRandRange(0.28f, 0.62f));
		Spark.SetFrames(bStreak ? 4 : (Index % 4 == 1 ? 0 : 8), 4);
		Spark.Heading = bStreak ? Heading : FVector::ZeroVector;
		Spark.Velocity = Heading * Speed * FMath::FRandRange(0.4f, 1.f);
		Spark.Gravity = 1400.f;
		Spark.Glow = 1.9f;
		Spark.Cover = 0.3f;
		Spark.Pull = 20.f;
		Spark.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Spark);
	}
}

void RPGFX::Debris(ARPGFXField& Field, const FVector& Location, int32 Number, float Speed, float Size, ERPGFXRamp Ramp)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Heading = FMath::VRandCone(FVector::UpVector, FMath::DegreesToRadians(62.f));
		const bool bStone = Ramp == ERPGFXRamp::Rock || Ramp == ERPGFXRamp::Bark || Ramp == ERPGFXRamp::Smoke;
		const float Width = Size * FMath::FRandRange(1.1f, 2.2f);

		FRPGFXSprite Chunk;
		Chunk.Sheet = bStone ? ERPGFXSheet::Boulder : ERPGFXSheet::Shard;
		// Loose stones have no fire in their cracks.
		Chunk.SetRamps(Ramp, Ramp);
		Chunk.SetFrames(bStone ? 0 : 4 * FMath::RandHelper(4), bStone ? 16 : 4, 16.f);
		Chunk.Location = Location;
		Chunk.Velocity = Heading * Speed * FMath::FRandRange(0.5f, 1.f);
		Chunk.Gravity = 2600.f;
		Chunk.Roll = FMath::FRandRange(0.f, 360.f);
		Chunk.RollSpeed = FMath::FRandRange(-700.f, 700.f);
		Chunk.SetSize(Width);
		Chunk.Lifetime = FMath::FRandRange(0.8f, 1.3f);
		Chunk.FadeOut = 0.25f;
		Chunk.Glow = bStone ? 0.9f : 1.2f;
		Chunk.Cover = 1.f;
		Chunk.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Chunk);
	}
}

void RPGFX::Smoke(ARPGFXField& Field, const FVector& Location, float Radius, int32 Number, ERPGFXRamp Ramp, float Opacity)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Out = RPGFXParts::Around(360.f * Index / Number + FMath::FRandRange(-30.f, 30.f));
		const float Size = FMath::Max(50.f, Radius * FMath::FRandRange(0.55f, 0.95f));
		FRPGFXSprite Puff;
		Puff.Sheet = ERPGFXSheet::Smoke;
		Puff.SetRamps(Ramp, Ramp);
		Puff.SetFrames(0, 16);
		Puff.Location = Location + Out * Radius * 0.35f;
		Puff.Travel = Out * Radius * FMath::FRandRange(0.3f, 0.7f) + FVector(0.f, 0.f, FMath::FRandRange(30.f, 110.f));
		Puff.Ease = 2.4f;
		Puff.SetSize(Size * 0.7f, Size * 1.5f);
		Puff.Roll = FMath::FRandRange(-40.f, 40.f);
		Puff.bFlipped = FMath::RandBool();
		Puff.Lifetime = FMath::FRandRange(0.7f, 1.2f);
		Puff.FadeOut = 0.35f;
		Puff.Opacity = Opacity;
		Puff.Glow = 0.75f;
		Puff.Cover = 0.85f;
		Puff.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Puff);
	}
}

void RPGFX::Glitter(ARPGFXField& Field, const FVector& Location, const FVector& Extent, int32 Number, const FRPGFXLook& Look, float Seconds)
{
	const bool bCold = Look.Has(ERPGElement::Frost);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Spot = Location + FVector(FMath::FRandRange(-Extent.X, Extent.X), FMath::FRandRange(-Extent.Y, Extent.Y), FMath::FRandRange(-Extent.Z, Extent.Z));
		FRPGFXSprite Glint = RPGFXParts::Make(ERPGFXSheet::Sparkle, Look, Spot, 0.f, 0.f, FMath::FRandRange(0.25f, 0.5f));
		Glint.SetFrames(4 * (bCold ? Index % 3 : (Index % 2 == 0 ? 0 : 3)), 4);
		Glint.SetSize(FMath::FRandRange(30.f, 62.f));
		Glint.Travel = FVector(0.f, 0.f, FMath::FRandRange(10.f, 45.f));
		Glint.Delay = FMath::FRandRange(0.f, Seconds);
		Glint.Glow = 1.7f;
		Glint.Cover = 0.f;
		Glint.Pull = 40.f;
		Glint.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Glint);
	}
}

void RPGFX::Aftermath(ARPGFXField& Field, const FVector& Location, float Diameter, const FRPGFXLook& Look, float Seconds)
{
	FRPGFXSprite Mark = RPGFXParts::Make(ERPGFXSheet::Aftermath, Look, RPGFXParts::OnGround(Location), Diameter, Diameter, Seconds);
	switch (Look.Element)
	{
	case ERPGElement::Fire:
	case ERPGElement::Lightning: Mark.SetFrames(0, 1); break;
	case ERPGElement::Frost: Mark.SetFrames(1, 1); break;
	case ERPGElement::Void:
	case ERPGElement::Arcane: Mark.SetFrames(2, 1); break;
	default: Mark.SetFrames(3, 1); break;
	}
	Mark.bFlat = true;
	Mark.Roll = FMath::FRandRange(0.f, 360.f);
	// Large ones have thick lines and would shout over the fight.
	Mark.Opacity = Diameter > 600.f ? 0.45f : 0.8f;
	Mark.Glow = 1.f;
	Mark.Cover = 0.7f;
	Mark.FadeIn = 0.06f;
	Mark.FadeOut = Seconds * 0.6f;
	Field.Spawn(Mark);
}

void RPGFX::Shockwave(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Lifetime, float Delay)
{
	FRPGFXSprite Ring = RPGFXParts::Make(ERPGFXSheet::Ring, Look, RPGFXParts::OnGround(Location), Radius * 2.13f, Radius * 2.13f, Lifetime * 1.3f);
	Ring.SetFrames(0, 16);
	Ring.bFlat = true;
	Ring.Roll = FMath::FRandRange(0.f, 360.f);
	Ring.Delay = Delay;
	Ring.Opacity = 0.7f;
	Ring.FadeOut = Lifetime * 0.8f;
	Ring.Glow = 1.f;
	Ring.Cover = 0.3f;
	Field.Spawn(Ring);
}

void RPGFX::Trail(ARPGFXField& Field, const FVector& Location, const FVector& Direction, float Size, const FRPGFXLook& Look)
{
	const FVector Drift = -Direction * Size * 0.5f + FMath::VRand() * Size * 0.35f;
	FRPGFXSprite Puff = RPGFXParts::Make(ERPGFXSheet::Flame, Look, Location + FMath::VRand() * Size * 0.25f, Size * 1.3f, Size * 0.4f, FMath::FRandRange(0.24f, 0.42f));
	Puff.Travel = Drift;
	Puff.Importance = ERPGFXImportance::Dust;
	Puff.Glow = 1.4f;
	Puff.Cover = 0.5f;
	switch (Look.Element)
	{
	case ERPGElement::Fire:
	case ERPGElement::Nature:
	case ERPGElement::Void:
	case ERPGElement::Physical:
		Puff.SetFrames(FMath::RandHelper(8), 8);
		break;
	case ERPGElement::Lightning:
		Puff.Sheet = ERPGFXSheet::Arcs;
		Puff.SetFrames(FMath::RandHelper(13), 3);
		Puff.SetSize(Size * 1.6f);
		Puff.Lifetime = 0.14f;
		break;
	default:
		Puff.Sheet = ERPGFXSheet::Sparkle;
		Puff.SetFrames(Look.Element == ERPGElement::Frost ? 4 * FMath::RandHelper(3) : 12, 4);
		Puff.SetSize(FMath::Clamp(Size, 26.f, 60.f));
		Puff.Cover = 0.f;
		break;
	}
	Field.Spawn(Puff);
}

void RPGFX::Sprout(ARPGFXField& Field, ERPGFXSheet Sheet, const FVector& Ground, float Size, ERPGFXRamp First, ERPGFXRamp Second, float Delay, float Hold,
	float Opacity)
{
	constexpr float GrowTime = 0.13f;
	FRPGFXSprite Clump;
	Clump.Sheet = Sheet;
	Clump.SetRamps(First, Second);
	Clump.Location = Ground;
	// The foot of the clump sits this far below the middle of the picture.
	Clump.Pivot = FVector2f(0.f, Sheet == ERPGFXSheet::Ice ? 0.33f : 0.31f);
	Clump.bFlipped = false;
	Clump.Glow = Sheet == ERPGFXSheet::Ice ? 1.f : 0.95f;
	Clump.Cover = 0.95f;
	Clump.Importance = ERPGFXImportance::Key;

	const int32 Variant = 4 * FMath::RandHelper(4);
	Clump.SetFrames(Variant, 3);
	Clump.SetSize(Size * 0.92f, Size);
	Clump.Delay = Delay;
	Clump.Lifetime = GrowTime;
	Field.Spawn(Clump);

	Clump.SetFrames(Variant + 3, 1);
	Clump.SetSize(Size);
	Clump.Delay = Delay + GrowTime;
	// Solid while it breaks out, then glassy, so that nobody can hide behind it.
	Clump.Opacity = Opacity;
	Clump.Lifetime = Hold + 0.28f;
	Clump.FadeOut = 0.28f;
	Field.Spawn(Clump);
}

void RPGFX::SpellMark(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Seconds)
{
	FRPGFXSprite Rune = RPGFXParts::Make(ERPGFXSheet::Runes, Look, RPGFXParts::OnGround(Location), Radius * 2.1f, Radius * 2.1f, Seconds);
	Rune.SetFrames(1, 1);
	Rune.bFlat = true;
	Rune.RollSpeed = 50.f;
	Rune.ProgressStart = 0.f;
	Rune.ProgressTime = Seconds * 0.7f;
	Rune.Glow = 1.f;
	Rune.Cover = 0.35f;
	Rune.Opacity = 0.85f;
	Rune.FadeOut = 0.08f;
	Field.Spawn(Rune);
}

// ---------------------------------------------------------------------------------------------------------------------
// Casting

void RPGFX::Gather(ARPGFXField& Field, const FVector& Location, const FRPGFXLook& Look, float Radius, int32 Number, float Duration)
{
	const float Offset = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector From = Location + RPGFXParts::Around(Offset + 360.f * Index / Number) * Radius * FMath::FRandRange(0.75f, 1.f)
			+ FVector(0.f, 0.f, FMath::FRandRange(-40.f, 60.f));
		FRPGFXSprite Streak = RPGFXParts::Make(ERPGFXSheet::Ember, Look, From, 26.f, 58.f, Duration * FMath::FRandRange(0.8f, 1.2f));
		Streak.SetFrames(4, 1);
		Streak.Travel = Location - From;
		Streak.Heading = Streak.Travel;
		Streak.Ease = 2.4f;
		Streak.bEaseIn = true;
		Streak.FadeIn = Duration * 0.4f;
		Streak.Glow = 1.8f;
		Streak.Cover = 0.2f;
		if (Index % 3 == 2 && Look.IsFused())
		{
			Streak.SetLook(FRPGFXLook(Look.Second));
		}
		Field.Spawn(Streak);
	}

	FRPGFXSprite Core = RPGFXParts::Make(ERPGFXSheet::Glow, Look, Location, Radius * 0.3f, Radius * 1.1f, Duration);
	Core.SetFrames(0, 1);
	Core.FadeIn = Duration;
	Core.bEaseIn = true;
	Core.Ease = 2.f;
	Core.Cover = 0.f;
	Core.Glow = 1.3f;
	Core.Pull = 50.f;
	Field.Spawn(Core);
}

void RPGFX::Release(ARPGFXField& Field, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, float Power)
{
	RPGFXParts::Star(Field, Look, Location, 95.f * Power, true, 0.18f);
	RPGFXParts::Flash(Field, Look, Location, 190.f * Power, 0.16f, 0.7f, 1);
	RPGFX::Sparks(Field, Location, Direction, 38.f, FMath::RoundToInt32(5.f * Power), 700.f * Power, Look);
	Field.FlashLight(Location, Look.LightColor(), 90.f * Power, 700.f, 0.16f);
}

void RPGFX::CastCircle(ARPGFXField& Field, FRPGFXHandle& Circle, const USceneComponent* Caster, const FRPGFXLook& Look, float Diameter, float Seconds)
{
	if (!Caster)
	{
		return;
	}
	if (FRPGFXSprite* Existing = Field.Find(Circle))
	{
		Existing->SetLook(Look);
		Existing->SizeStart = Existing->SizeEnd = FVector2f(FMath::Max(Diameter, Existing->SizeEnd.X * 0.98f));
		Field.Extend(Circle, Seconds);
		return;
	}

	FRPGFXSprite Rune = RPGFXParts::Make(ERPGFXSheet::Runes, Look, FVector(0.0, 0.0, -Caster->GetComponentLocation().Z), Diameter, Diameter, Seconds);
	Rune.Follow = Caster;
	Rune.SetFrames(static_cast<int32>(Look.Element) % 3, 1);
	Rune.bFlat = true;
	Rune.RollSpeed = 40.f;
	Rune.ProgressStart = 0.f;
	Rune.ProgressTime = 0.18f;
	Rune.FadeOut = 0.25f;
	Rune.Glow = 1.05f;
	Rune.Cover = 0.4f;
	Rune.Importance = ERPGFXImportance::Key;
	Circle = Field.Spawn(Rune);
}

// ---------------------------------------------------------------------------------------------------------------------
// Impacts

void RPGFX::Hit(ARPGFXField& Field, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, bool bCritical)
{
	const float Power = bCritical ? 1.7f : 1.f;
	RPGFXParts::Star(Field, Look, Location, 105.f * Power, bCritical, 0.22f);
	RPGFX::Sparks(Field, Location, Direction.GetSafeNormal() + FVector(0.f, 0.f, 0.35f), 32.f, bCritical ? 10 : 5, 1000.f * Power, Look);
	if (bCritical)
	{
		RPGFXParts::Flash(Field, Look, Location, 260.f, 0.2f, 0.7f, 1);
		RPGFX::Shockwave(Field, Location, 150.f, Look, 0.22f);
	}
}

void RPGFX::Explosion(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Power)
{
	const FLinearColor Light = Look.LightColor();
	if (Radius < RPGFXParts::BigRadius)
	{
		const float Size = FMath::Max(40.f, Radius) * 2.8f;
		RPGFXParts::Star(Field, Look, Location, Size, Look.Element != ERPGElement::Fire, 0.24f);
		RPGFXParts::Flash(Field, Look, Location, Size * 1.5f, 0.18f, 0.6f);
		RPGFX::Sparks(Field, Location, FVector::UpVector, 85.f, 7, 900.f, Look);
		if (Look.Has(ERPGElement::Frost))
		{
			RPGFX::Debris(Field, Location, 4, 700.f, 14.f, ERPGFXRamp::Ice);
		}
		if (Look.Has(ERPGElement::Lightning))
		{
			FRPGFXSprite Arcs = RPGFXParts::Make(ERPGFXSheet::Arcs, FRPGFXLook(ERPGElement::Lightning), Location, Size * 1.2f, Size * 1.3f, 0.26f);
			Arcs.SetFrames(FMath::RandHelper(10), 5);
			Arcs.Glow = 1.6f;
			Arcs.Cover = 0.2f;
			Arcs.Pull = 50.f;
			Field.Spawn(Arcs);
		}
		if (Look.Element == ERPGElement::Arcane)
		{
			RPGFX::Glitter(Field, Location, FVector(Radius * 0.7f), 4, Look, 0.12f);
		}
		Field.FlashLight(Location + FVector(0.f, 0.f, 90.f), Light, 130.f * Power, FMath::Clamp(Radius * 5.f, 500.f, 1800.f), 0.16f);
		return;
	}

	const FVector Middle = Location + FVector(0.f, 0.f, Radius * 0.16f);
	Field.FlashLight(Location + FVector(0.f, 0.f, 90.f), Light, 900.f * Power, FMath::Clamp(Radius * 5.f, 500.f, 1800.f), 0.45f);
	RPGFX::Aftermath(Field, Location, Radius * 2.f, Look, Look.Element == ERPGElement::Fire ? 3.5f : 2.2f);
	RPGFX::Shockwave(Field, Location, Radius * 1.3f, Look, 0.4f);
	RPGFX::Sparks(Field, Location, FVector::UpVector, 80.f, 16, 1500.f * Power, Look);
	RPGFXParts::Flash(Field, Look, Middle, Radius * 2.8f, 0.2f, 0.4f);

	const auto Fireball = [&Field, &Look, &Middle, Radius](float Seconds)
	{
		constexpr float FlashTime = 0.09f;
		FRPGFXSprite Ball = RPGFXParts::Make(ERPGFXSheet::Explosion, Look, Middle, Radius * 1.9f, Radius * 1.95f, FlashTime);
		Ball.SetFrames(0, 4);
		Ball.Roll = FMath::FRandRange(-25.f, 25.f);
		Ball.bFlipped = FMath::RandBool();
		Ball.Glow = 1.05f;
		Ball.Cover = 0.75f;
		Ball.Importance = ERPGFXImportance::Key;
		Field.Spawn(Ball);

		// Solid for the blink of an eye. After that the enemies inside have to be visible again.
		Ball.SetFrames(4, 12);
		Ball.SetSize(Radius * 1.95f, Radius * 2.1f);
		// Rises a little as it cools.
		Ball.Travel = FVector(0.f, 0.f, Radius * 0.22f);
		Ball.Delay = FlashTime;
		Ball.Lifetime = Seconds - FlashTime;
		Ball.Opacity = 0.42f;
		Ball.Cover = 0.6f;
		Ball.FadeOut = Ball.Lifetime;
		Field.Spawn(Ball);
	};

	switch (Look.Element)
	{
	case ERPGElement::Fire:
		Fireball(0.55f);
		RPGFXParts::Flames(Field, Look, Location, Radius * 0.8f, 8, 125.f, 0.75f);
		RPGFX::Smoke(Field, Middle, Radius * 0.75f, 5, ERPGFXRamp::Smoke, 0.55f);
		RPGFX::Debris(Field, Location, 7, 1250.f * Power, 24.f, ERPGFXRamp::Rock);
		break;

	case ERPGElement::Frost:
	{
		FRPGFXSprite Burst = RPGFXParts::Make(ERPGFXSheet::Frost, Look, Middle, Radius * 2.3f, Radius * 2.3f, 0.5f);
		Burst.SetFrames(0, 16);
		Burst.Glow = 1.25f;
		Burst.Cover = 0.45f;
		Field.Spawn(Burst);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const FVector Spot = RPGFXParts::OnGround(Location) + RPGFXParts::Around(72.f * Index + FMath::FRandRange(-18.f, 18.f)) * Radius * FMath::FRandRange(0.35f, 0.75f);
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, FMath::FRandRange(120.f, 180.f), ERPGFXRamp::Ice, ERPGFXRamp::Ice, 0.02f * Index, 0.4f, 0.65f);
		}
		RPGFX::Glitter(Field, Middle, FVector(Radius * 0.8f, Radius * 0.8f, 80.f), 12, Look, 0.5f);
		RPGFX::Debris(Field, Location, 9, 1100.f * Power, 22.f, ERPGFXRamp::Ice);
		break;
	}

	case ERPGElement::Lightning:
		RPGFXParts::Star(Field, Look, Middle, Radius * 1.9f, true, 0.3f);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const FVector Tip = RPGFXParts::OnGround(Location) + RPGFXParts::Around(72.f * Index + FMath::FRandRange(-28.f, 28.f)) * Radius;
			RPGFX::Lightning(Field, Middle, Tip + FVector(0.f, 0.f, 15.f), Look, 6.f);
		}
		break;

	case ERPGElement::Void:
	{
		Fireball(0.52f);
		FRPGFXSprite Hole = RPGFXParts::Make(ERPGFXSheet::Void, Look, Middle, Radius * 1.5f, Radius * 0.1f, 0.4f);
		Hole.SetFrames(0, 16, 24.f);
		Hole.Glow = 1.4f;
		Hole.Cover = 0.95f;
		Hole.Pull = 80.f;
		Field.Spawn(Hole);
		RPGFX::Shockwave(Field, Location, Radius * 1.9f, Look, 0.55f, 0.08f);
		break;
	}

	case ERPGElement::Nature:
		Fireball(0.55f);
		RPGFX::Debris(Field, Location, 10, 1000.f * Power, 24.f, ERPGFXRamp::Nature);
		RPGFX::Smoke(Field, Middle, Radius * 0.8f, 5, ERPGFXRamp::Nature, 0.35f);
		break;

	case ERPGElement::Physical:
		RPGFXParts::Star(Field, Look, Middle, Radius * 1.8f, true, 0.3f);
		RPGFX::Smoke(Field, Middle, Radius * 0.9f, 8, ERPGFXRamp::Smoke, 0.7f);
		RPGFX::Debris(Field, Location, 12, 1200.f * Power, 26.f, ERPGFXRamp::Rock);
		break;

	default:
		Fireball(0.45f);
		RPGFXParts::Star(Field, Look, Middle, Radius * 1.7f, true, 0.3f);
		RPGFX::Glitter(Field, Middle, FVector(Radius * 0.9f, Radius * 0.9f, 90.f), 14, Look, 0.45f);
		RPGFX::Shockwave(Field, Location, Radius * 1.7f, Look, 0.5f, 0.07f);
		break;
	}

	if (Look.IsFused())
	{
		RPGFXParts::Accent(Field, Location, Radius, Look.Second);
	}
	Field.Shake(FMath::Clamp(Radius / 260.f, 0.45f, 1.6f) * Power);
}

void RPGFX::FrostNova(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look)
{
	const FVector Ground = RPGFXParts::OnGround(Location);

	FRPGFXSprite Burst = RPGFXParts::Make(ERPGFXSheet::Frost, Look, Ground, Radius * 2.2f, Radius * 2.2f, 0.62f);
	Burst.SetFrames(0, 16);
	Burst.bFlat = true;
	Burst.Opacity = 0.8f;
	Burst.Glow = 1.1f;
	Burst.Cover = 0.4f;
	Field.Spawn(Burst);

	// Rings of crystals, each a little later than the one inside it. The middle stays free, because the mage stands there.
	for (int32 Ring = 0; Ring < 3; ++Ring)
	{
		const int32 Number = 4 + Ring * 3;
		const float RingRadius = Radius * (0.36f + 0.27f * Ring);
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const float Degrees = 360.f * (Index + 0.5f * Ring) / Number + FMath::FRandRange(-9.f, 9.f);
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Ground + RPGFXParts::Around(Degrees) * RingRadius, FMath::FRandRange(115.f, 160.f) + 14.f * Ring,
				ERPGFXRamp::Ice, Look.IsFused() ? Look.Other() : ERPGFXRamp::Ice, 0.05f * Ring + FMath::FRandRange(0.f, 0.03f), FMath::FRandRange(0.35f, 0.5f), 0.62f);
		}
	}

	RPGFX::Aftermath(Field, Location, Radius * 2.f, Look, 2.6f);
	RPGFX::Shockwave(Field, Location, Radius * 1.12f, Look, 0.42f);
	RPGFX::Sparks(Field, Location, FVector::UpVector, 88.f, 14, 1500.f, Look);
	RPGFX::Smoke(Field, Ground + FVector(0.f, 0.f, 30.f), Radius * 0.7f, 6, ERPGFXRamp::Frost, 0.3f);
	RPGFX::Glitter(Field, Ground + FVector(0.f, 0.f, 90.f), FVector(Radius * 0.85f, Radius * 0.85f, 80.f), 22, Look, 0.9f);
	RPGFX::Debris(Field, Location, 10, 1000.f, 18.f, ERPGFXRamp::Ice);
	if (Look.IsFused())
	{
		RPGFXParts::Accent(Field, Location, Radius * 0.8f, Look.Second);
	}
	Field.FlashLight(Location + FVector(0.f, 0.f, 120.f), Look.LightColor(), 1100.f, 1600.f, 0.5f);
	Field.Shake(1.1f);
}

void RPGFX::Lightning(ARPGFXField& Field, const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width)
{
	const FVector Line = End - Start;
	const float Length = static_cast<float>(Line.Size());
	if (Length < 1.f)
	{
		return;
	}
	const FVector Along = Line / Length;
	const FVector Side = FVector::CrossProduct(Along, FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector Up = FVector::CrossProduct(Side, Along);
	const int32 Segments = FMath::Clamp(FMath::RoundToInt32(Length / 105.f), 1, 14);
	const float Jitter = FMath::Min(38.f, Length * 0.1f);
	const float Height = FMath::Clamp(Width * 12.5f, 46.f, 150.f);

	// The same flash three times along different paths: the main stroke, a thin companion, then the stroke that lingers.
	struct FPass
	{
		float Delay;
		float Lifetime;
		float Height;
		float Glow;
		float Jitter;
	};
	const FPass Passes[] = { { 0.f, 0.11f, 1.f, 1.7f, 1.f }, { 0.02f, 0.16f, 0.6f, 1.2f, 2.1f }, { 0.09f, 0.2f, 0.9f, 1.4f, 1.2f } };
	for (int32 PassIndex = 0; PassIndex < UE_ARRAY_COUNT(Passes); ++PassIndex)
	{
		const FPass& Pass = Passes[PassIndex];
		if (PassIndex == 1 && Width < 7.f)
		{
			continue;
		}
		FVector Previous = Start;
		for (int32 Index = 1; Index <= Segments; ++Index)
		{
			FVector Next = Start + Line * (static_cast<float>(Index) / Segments);
			if (Index < Segments)
			{
				const float Reach = Jitter * Pass.Jitter;
				Next += Side * FMath::FRandRange(-Reach, Reach) + Up * FMath::FRandRange(-Reach, Reach);
			}

			FRPGFXSprite Bolt = RPGFXParts::Make(ERPGFXSheet::Bolt, Look, (Previous + Next) * 0.5, 0.f, 0.f, Pass.Lifetime);
			Bolt.Heading = Next - Previous;
			Bolt.bStretched = true;
			Bolt.SizeStart = Bolt.SizeEnd = FVector2f(static_cast<float>(FVector::Dist(Previous, Next)) + 1.f, Height * Pass.Height);
			// Half of the pictures have side branches.
			Bolt.SetFrames(PassIndex == 1 ? FMath::RandHelper(6) : FMath::RandRange(4, 15), 1);
			Bolt.bFlipped = FMath::RandBool();
			Bolt.Delay = Pass.Delay;
			Bolt.FadeOut = Pass.Lifetime * 0.5f;
			Bolt.Glow = Pass.Glow;
			Bolt.Cover = 0.45f;
			Bolt.Pull = 60.f;
			Bolt.Importance = ERPGFXImportance::Key;
			Field.Spawn(Bolt);
			if (PassIndex == 0)
			{
				RPGFXParts::Flash(Field, Look, Bolt.Location, 210.f * Height / 110.f, 0.26f, 0.32f);
			}
			Previous = Next;
		}
	}

	RPGFXParts::Star(Field, Look, End, Height * 1.5f, true, 0.24f);
	FRPGFXSprite Arcs = RPGFXParts::Make(ERPGFXSheet::Arcs, Look, End, Height * 1.4f, Height * 1.6f, 0.34f);
	Arcs.SetFrames(FMath::RandHelper(9), 7);
	Arcs.Glow = 1.5f;
	Arcs.Cover = 0.2f;
	Arcs.Pull = 70.f;
	Field.Spawn(Arcs);
	RPGFX::Sparks(Field, End, -Line, 75.f, Width < 7.f ? 3 : 7, 800.f, Look);
}

void RPGFX::Beam(ARPGFXField& Field, const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width, float Lifetime)
{
	const FVector Line = End - Start;
	const float Length = static_cast<float>(Line.Size());
	if (Length < 1.f)
	{
		return;
	}

	// Square tiles that continue into each other, all showing the same moment of the same loop.
	const float Height = FMath::Clamp(Width * 2.6f, 60.f, 240.f);
	const int32 Tiles = FMath::Clamp(FMath::RoundToInt32(Length / Height), 1, 28);
	const int32 FirstFrame = FMath::RandHelper(16);
	for (int32 Index = 0; Index < Tiles; ++Index)
	{
		FRPGFXSprite Tile = RPGFXParts::Make(ERPGFXSheet::Beam, Look, Start + Line * ((Index + 0.5f) / Tiles), 0.f, 0.f, Lifetime * 1.35f);
		Tile.SizeStart = FVector2f(Length / Tiles, Height);
		Tile.SizeEnd = FVector2f(Length / Tiles, Height * 0.55f);
		Tile.bEaseIn = true;
		Tile.Ease = 2.f;
		Tile.Heading = Line;
		Tile.bStretched = true;
		Tile.SetFrames(FirstFrame % 8, 8);
		Tile.FadeOut = Lifetime * 0.5f;
		Tile.Glow = 1.1f;
		Tile.Cover = 0.6f;
		Tile.Pull = 40.f;
		Tile.Importance = ERPGFXImportance::Key;
		Field.Spawn(Tile);
	}

	RPGFXParts::Flash(Field, Look, Start, Height * 1.8f, Lifetime * 1.2f, 0.7f, 1);
	RPGFXParts::Flash(Field, Look, End, Height * 2.6f, Lifetime * 1.4f, 0.6f);
	RPGFXParts::Star(Field, Look, End, Height * 1.4f, true, 0.24f);
	RPGFX::Sparks(Field, End, -Line, 70.f, 7, 900.f, Look);
	Field.FlashLight(End, Look.LightColor(), 260.f, 900.f, Lifetime * 1.5f);
}

// ---------------------------------------------------------------------------------------------------------------------
// Enemies

ERPGFXRamp RPGFX::GetHostileRamp(ERPGElement Element)
{
	return Element == ERPGElement::Physical ? ERPGFXRamp::Blood : static_cast<ERPGFXRamp>(Element);
}

namespace RPGFXParts
{
	/** Look of an enemy attack. Physical ones borrow the colour of blood. */
	void Paint(FRPGFXSprite& Sprite, ERPGElement Element)
	{
		const ERPGFXRamp Ramp = RPGFX::GetHostileRamp(Element);
		Sprite.SetRamps(Ramp, Ramp);
	}

	FLinearColor HostileLight(ERPGElement Element)
	{
		return Element == ERPGElement::Physical ? FLinearColor(5.f, 0.5f, 0.45f) : FRPGFXLook::ElementColor(Element);
	}

	/** Cracks that glow in the attack's colour. */
	void Cracks(ARPGFXField& Field, const FVector& Ground, float Diameter, ERPGElement Element, float Seconds)
	{
		FRPGFXSprite Mark = Make(ERPGFXSheet::Aftermath, FRPGFXLook(Element), Ground, Diameter, Diameter, Seconds);
		Paint(Mark, Element);
		Mark.SetFrames(Element == ERPGElement::Frost ? 1 : (Element == ERPGElement::Fire ? 0 : 3), 1);
		Mark.bFlat = true;
		Mark.Roll = FMath::FRandRange(0.f, 360.f);
		Mark.Glow = 1.35f;
		Mark.Cover = 0.85f;
		Mark.FadeOut = Seconds * 0.65f;
		Field.Spawn(Mark);
	}

	void HostileSparks(ARPGFXField& Field, const FVector& Location, const FVector& Direction, float Spread, int32 Number, float Speed, ERPGElement Element)
	{
		const FVector Axis = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const FVector Heading = FMath::VRandCone(Axis, FMath::DegreesToRadians(Spread));
			const float Size = FMath::FRandRange(20.f, 42.f);
			FRPGFXSprite Spark = Make(ERPGFXSheet::Ember, FRPGFXLook(Element), Location, Size, Size * 0.6f, FMath::FRandRange(0.28f, 0.6f));
			Paint(Spark, Element);
			Spark.SetFrames(4, 4);
			Spark.Heading = Heading;
			Spark.Velocity = Heading * Speed * FMath::FRandRange(0.4f, 1.f);
			Spark.Gravity = 1400.f;
			Spark.Glow = 1.7f;
			Spark.Cover = 0.4f;
			Spark.Importance = ERPGFXImportance::Dust;
			Field.Spawn(Spark);
		}
	}
}

void RPGFX::Eruption(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element, float Hold)
{
	RPGFXParts::Cracks(Field, Ground, Radius * 2.5f, Element, 1.8f);
	RPGFXParts::HostileSparks(Field, Ground + FVector(0.f, 0.f, 20.f), FVector::UpVector, 40.f, 8, 1100.f, Element);
	Field.FlashLight(Ground + FVector(0.f, 0.f, 70.f), RPGFXParts::HostileLight(Element), 220.f, Radius * 4.5f, 0.35f);

	const float Turn = FMath::FRandRange(0.f, 360.f);
	const auto Clump = [&](ERPGFXSheet Sheet, ERPGFXRamp First, ERPGFXRamp Second)
	{
		// One tall clump in the middle and two small ones behind and in front of it.
		RPGFX::Sprout(Field, Sheet, Ground, Radius * 2.7f, First, Second, 0.f, Hold);
		RPGFX::Sprout(Field, Sheet, Ground + RPGFXParts::Around(Turn) * Radius * 0.55f, Radius * 1.5f, First, Second, 0.04f, Hold - 0.05f);
		RPGFX::Sprout(Field, Sheet, Ground + RPGFXParts::Around(Turn + 160.f) * Radius * 0.6f, Radius * 1.3f, First, Second, 0.06f, Hold - 0.08f);
	};

	switch (Element)
	{
	case ERPGElement::Nature:
		Clump(ERPGFXSheet::Roots, ERPGFXRamp::Bark, ERPGFXRamp::Nature);
		RPGFX::Debris(Field, Ground, 6, 900.f, 18.f, ERPGFXRamp::Bark);
		RPGFX::Smoke(Field, Ground, Radius * 0.8f, 4, ERPGFXRamp::Smoke, 0.6f);
		break;
	case ERPGElement::Frost:
		Clump(ERPGFXSheet::Ice, ERPGFXRamp::Ice, ERPGFXRamp::Ice);
		RPGFX::Debris(Field, Ground, 6, 900.f, 16.f, ERPGFXRamp::Ice);
		break;
	case ERPGElement::Fire:
		RPGFXParts::Flames(Field, FRPGFXLook(Element), Ground, Radius * 0.75f, 9, Radius * 2.f, Hold + 0.35f);
		RPGFX::Debris(Field, Ground, 5, 1000.f, 18.f, ERPGFXRamp::Rock);
		break;
	case ERPGElement::Lightning:
		RPGFX::Lightning(Field, Ground + FVector(120.f, FMath::FRandRange(-120.f, 120.f), 720.f), Ground + FVector(0.f, 0.f, 10.f), FRPGFXLook(Element), 9.f);
		break;
	default:
		// Crystals of blood, or of whatever else the attacker is made of.
		Clump(ERPGFXSheet::Ice, RPGFX::GetHostileRamp(Element), RPGFX::GetHostileRamp(Element));
		RPGFX::Debris(Field, Ground, 6, 950.f, 16.f, RPGFX::GetHostileRamp(Element));
		RPGFX::Smoke(Field, Ground, Radius * 0.7f, 3, ERPGFXRamp::Smoke, 0.5f);
		break;
	}
}

void RPGFX::Crash(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element)
{
	RPGFXParts::Cracks(Field, Ground, Radius * 2.2f, Element, 2.4f);
	RPGFXParts::HostileSparks(Field, Ground + FVector(0.f, 0.f, 20.f), FVector::UpVector, 75.f, 12, 1200.f, Element);
	Field.FlashLight(Ground + FVector(0.f, 0.f, 90.f), RPGFXParts::HostileLight(Element), 420.f, Radius * 5.f, 0.4f);
	Field.Shake(0.45f);

	const FVector Middle = Ground + FVector(0.f, 0.f, Radius * 0.35f);
	FRPGFXSprite Ring = RPGFXParts::Make(ERPGFXSheet::Ring, FRPGFXLook(Element), Ground, Radius * 2.3f, Radius * 2.3f, 0.45f);
	RPGFXParts::Paint(Ring, Element);
	Ring.SetFrames(0, 16);
	Ring.bFlat = true;
	Ring.Cover = 0.3f;
	Field.Spawn(Ring);

	if (Element == ERPGElement::Frost)
	{
		FRPGFXSprite Burst = RPGFXParts::Make(ERPGFXSheet::Frost, FRPGFXLook(Element), Middle, Radius * 2.1f, Radius * 2.1f, 0.5f);
		Burst.SetFrames(0, 16);
		Burst.Glow = 1.2f;
		Burst.Cover = 0.5f;
		Field.Spawn(Burst);
		RPGFX::Sprout(Field, ERPGFXSheet::Ice, Ground, Radius * 1.5f, ERPGFXRamp::Ice, ERPGFXRamp::Ice, 0.f, 0.35f);
		RPGFX::Debris(Field, Ground, 10, 1000.f, 20.f, ERPGFXRamp::Ice);
		return;
	}

	FRPGFXSprite Ball = RPGFXParts::Make(ERPGFXSheet::Explosion, FRPGFXLook(Element), Middle, Radius * 1.9f, Radius * 2.1f, 0.55f);
	RPGFXParts::Paint(Ball, Element);
	Ball.SetFrames(0, 16);
	Ball.bFlipped = FMath::RandBool();
	Ball.Opacity = 0.7f;
	Ball.Cover = 0.7f;
	Ball.FadeOut = 0.45f;
	Field.Spawn(Ball);
	RPGFX::Smoke(Field, Middle, Radius * 0.7f, 4, ERPGFXRamp::Smoke, 0.55f);
	RPGFX::Debris(Field, Ground, 8, 1100.f, 20.f, Element == ERPGElement::Nature ? ERPGFXRamp::Nature : ERPGFXRamp::Rock);
}

void RPGFX::Slam(ARPGFXField& Field, const FVector& Ground, float Radius, ERPGElement Element)
{
	RPGFXParts::Cracks(Field, Ground, Radius * 2.f, Element, 3.f);
	RPGFXParts::HostileSparks(Field, Ground + FVector(0.f, 0.f, 25.f), FVector::UpVector, 70.f, 18, 1500.f, Element);
	RPGFX::Smoke(Field, Ground + FVector(0.f, 0.f, 25.f), Radius * 0.85f, 9, ERPGFXRamp::Smoke, 0.7f);
	RPGFX::Debris(Field, Ground, 14, 1350.f, 24.f, ERPGFXRamp::Rock);
	Field.FlashLight(Ground + FVector(0.f, 0.f, 120.f), RPGFXParts::HostileLight(Element), 800.f, Radius * 4.f, 0.45f);
	Field.Shake(1.f);

	FRPGFXSprite Star = RPGFXParts::Make(ERPGFXSheet::Impact, FRPGFXLook(Element), Ground + FVector(0.f, 0.f, 40.f), Radius * 1.3f, Radius * 1.4f, 0.3f);
	RPGFXParts::Paint(Star, Element);
	Star.SetFrames(8, 8);
	Star.Glow = 1.4f;
	Star.Cover = 0.4f;
	Field.Spawn(Star);

	// A crown of spikes or flames stands at the rim for a moment.
	constexpr int32 Number = 9;
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Spot = Ground + RPGFXParts::Around(360.f * Index / Number + FMath::FRandRange(-10.f, 10.f)) * Radius * FMath::FRandRange(0.62f, 0.86f);
		const float Size = FMath::FRandRange(110.f, 165.f);
		FRPGFXSprite Flame = RPGFXParts::Make(ERPGFXSheet::Flame, FRPGFXLook(Element), Spot, Size, Size * 0.3f, FMath::FRandRange(0.4f, 0.7f));
		RPGFXParts::Paint(Flame, Element);
		Flame.SetFrames(0, 16, 18.f);
		Flame.FramePhase = FMath::RandHelper(16);
		Flame.Pivot = FVector2f(0.f, 0.44f);
		Flame.bEaseIn = true;
		Flame.Ease = 2.f;
		Flame.Glow = 1.2f;
		Field.Spawn(Flame);
	}
}

void RPGFX::Cut(ARPGFXField& Field, const FVector& Origin, const FVector& Center, float Radius, ERPGElement Element)
{
	const FVector Direction = (Center - Origin).GetSafeNormal2D();
	if (Direction.IsNearlyZero())
	{
		return;
	}

	// A crescent that hangs over the ground at the height of a waist. Its middle lies 43 degrees before the picture's right side.
	const bool bBackhand = FMath::RandBool();
	const FVector Pivot = Center - Direction * Radius * 0.55f;
	FRPGFXSprite Blade = RPGFXParts::Make(ERPGFXSheet::Slash, FRPGFXLook(ERPGElement::Physical), FVector(Pivot.X, Pivot.Y, Center.Z + 55.0),
		Radius * 2.9f, Radius * 3.1f, 0.3f);
	Blade.SetRamps(ERPGFXRamp::Physical, RPGFX::GetHostileRamp(Element));
	Blade.SetFrames(0, 8);
	Blade.bFlat = true;
	Blade.Heading = Direction;
	Blade.Roll = bBackhand ? 28.f : 58.f;
	Blade.Glow = 1.5f;
	Blade.Cover = 0.5f;
	Blade.Importance = ERPGFXImportance::Key;
	Field.Spawn(Blade);

	RPGFXParts::HostileSparks(Field, Center + FVector(0.f, 0.f, 30.f), Direction + FVector(0.f, 0.f, 0.5f), 50.f, 7, 800.f, Element);
	RPGFX::Smoke(Field, Center + FVector(0.f, 0.f, 12.f), Radius * 0.6f, 3, ERPGFXRamp::Smoke, 0.45f);
	RPGFX::Debris(Field, Center, 3, 600.f, 13.f, ERPGFXRamp::Rock);
}

void RPGFX::FrontFlames(ARPGFXField& Field, const FVector& Ground, float Radius, float Speed, ERPGElement Element, int32 Number)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Out = RPGFXParts::Around(FMath::FRandRange(0.f, 360.f));
		const float Size = FMath::FRandRange(70.f, 115.f);
		FRPGFXSprite Flame = RPGFXParts::Make(ERPGFXSheet::Flame, FRPGFXLook(Element), Ground + Out * Radius, Size, Size * 0.4f, FMath::FRandRange(0.25f, 0.4f));
		RPGFXParts::Paint(Flame, Element);
		Flame.SetFrames(FMath::RandHelper(8), 8);
		Flame.Velocity = Out * Speed * 0.85f;
		Flame.Pivot = FVector2f(0.f, 0.44f);
		Flame.Glow = 1.2f;
		Flame.Cover = 0.5f;
		Field.Spawn(Flame);
	}
}

void RPGFX::ShotBreaks(ARPGFXField& Field, const FVector& Location, const FVector& Direction, ERPGElement Element, float Size)
{
	FRPGFXSprite Star = RPGFXParts::Make(ERPGFXSheet::Impact, FRPGFXLook(Element), Location, Size * 2.6f, Size * 2.6f, 0.24f);
	RPGFXParts::Paint(Star, Element);
	Star.SetFrames(8, 8);
	Star.Roll = FMath::FRandRange(0.f, 360.f);
	Star.Glow = 1.4f;
	Star.Pull = 40.f;
	Field.Spawn(Star);
	RPGFXParts::HostileSparks(Field, Location, -Direction, 55.f, 6, 700.f, Element);

	switch (Element)
	{
	case ERPGElement::Physical: RPGFX::Debris(Field, Location, 4, 520.f, 12.f, ERPGFXRamp::Bone); break;
	case ERPGElement::Frost: RPGFX::Debris(Field, Location, 4, 520.f, 12.f, ERPGFXRamp::Ice); break;
	case ERPGElement::Nature: RPGFX::Debris(Field, Location, 4, 520.f, 12.f, ERPGFXRamp::Nature); break;
	default: break;
	}
	Field.FlashLight(Location, RPGFXParts::HostileLight(Element), 60.f, 450.f, 0.15f);
}
