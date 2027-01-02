#include "FX/RPGFXEffects.h"

#include "Components/SceneComponent.h"
#include "Core/RPGTerrain.h"
#include "FX/RPGFXBlades.h"
#include "FX/RPGFXField.h"
#include "HAL/IConsoleManager.h"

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

	FVector OnGround(const ARPGFXField& Field, const FVector& Location)
	{
		return RPGTerrain::Drop(&Field, FVector(Location.X, Location.Y, 0.0));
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
			const FVector Spot = OnGround(Field, Center) + Around(360.f * Index / Number + FMath::FRandRange(-20.f, 20.f)) * Radius * FMath::FRandRange(0.45f, 1.f);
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
				const FVector Spot = OnGround(Field, Location) + Around(90.f * Index + FMath::FRandRange(-25.f, 25.f)) * Radius * 0.72f;
				RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, FMath::FRandRange(120.f, 170.f), ERPGFXRamp::Ice, ERPGFXRamp::Ice, 0.05f, 0.5f);
			}
			break;
		case ERPGElement::Lightning:
			for (int32 Index = 0; Index < 3; ++Index)
			{
				RPGFX::Lightning(Field, Location, OnGround(Field, Location) + Around(120.f * Index + FMath::FRandRange(-40.f, 40.f)) * Radius + FVector(0.f, 0.f, 15.f), Look, 5.f);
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
	if (Look.Element != ERPGElement::Fire && Field.HasSheet(ERPGFXSheet::Scar))
	{
		RPGFX::Scar(Field, RPGFXParts::OnGround(Field, Location), Diameter, Look.Element, Look.Element == ERPGElement::Physical ? ERPGFXRamp::Gold : Look.First(),
			FMath::Min(1.1f, Seconds * 0.5f), Seconds);
		return;
	}
	FRPGFXSprite Mark = RPGFXParts::Make(ERPGFXSheet::Aftermath, Look, RPGFXParts::OnGround(Field, Location), Diameter, Diameter, Seconds);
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

void RPGFX::Scar(ARPGFXField& Field, const FVector& Location, float Diameter, ERPGElement Element, ERPGFXRamp Hot, float HotSeconds, float Seconds, float Delay)
{
	FRPGFXSprite Mark;
	Mark.Sheet = ERPGFXSheet::Scar;
	// Rows and columns of scar() in Tools/FX/make_textures.py
	ERPGFXRamp Body = ERPGFXRamp::Rock;
	switch (Element)
	{
	case ERPGElement::Lightning: Mark.SetFrames(FMath::RandRange(4, 7), 1); break;
	case ERPGElement::Arcane: Mark.SetFrames(FMath::RandRange(8, 9), 1); break;
	case ERPGElement::Void: Mark.SetFrames(FMath::RandRange(10, 11), 1); break;
	case ERPGElement::Nature: Mark.SetFrames(FMath::RandRange(12, 13), 1); Body = ERPGFXRamp::Bark; break;
	case ERPGElement::Frost: Mark.SetFrames(FMath::RandRange(14, 15), 1); Body = ERPGFXRamp::Frost; break;
	default: Mark.SetFrames(FMath::RandHelper(4), 1); break;
	}
	Mark.Location = Location;
	Mark.SetSize(Diameter);
	Mark.bFlat = true;
	Mark.Roll = FMath::FRandRange(0.f, 360.f);
	Mark.Delay = Delay;
	Mark.Importance = ERPGFXImportance::Normal;

	// Cold: dark joints that stay. Frost and roots keep a little of their colour.
	const bool bKeeps = Element == ERPGElement::Frost || Element == ERPGElement::Nature;
	FRPGFXSprite Cold = Mark;
	Cold.SetRamps(Body, bKeeps ? Hot : ERPGFXRamp::Smoke);
	Cold.Glow = bKeeps ? 0.5f : 0.4f;
	Cold.Opacity = Element == ERPGElement::Frost ? 0.5f : 0.8f;
	Cold.Cover = 0.85f;
	Cold.Lifetime = FMath::Max(Seconds, HotSeconds);
	Cold.FadeOut = Cold.Lifetime * 0.5f;
	Field.Spawn(Cold);

	Mark.SetRamps(Body, Hot);
	Mark.Lifetime = HotSeconds;
	Mark.FadeOut = HotSeconds * 0.85f;
	Mark.Glow = 1.35f;
	Mark.Cover = 0.7f;
	Mark.Opacity = Diameter > 600.f ? 0.7f : 1.f;
	Field.Spawn(Mark);

	// Its light lies on the stones around it.
	FRPGFXSprite Light = Mark;
	Light.Sheet = ERPGFXSheet::Glow;
	Light.SetRamps(Hot, Hot);
	Light.SetFrames(0, 1);
	Light.SetSize(Diameter * 1.35f);
	Light.Glow = 0.7f;
	Light.Cover = 0.f;
	Light.Opacity = 0.4f;
	Field.Spawn(Light);
}

void RPGFX::Crown(ARPGFXField& Field, const FVector& Ground, float Width, float Height, ERPGFXRamp First, ERPGFXRamp Second, float Seconds, float Delay)
{
	FRPGFXSprite Earth;
	Earth.Sheet = ERPGFXSheet::Lance;
	Earth.SetRamps(First, Second);
	Earth.SetFrames(12, 4);
	Earth.Location = Ground;
	Earth.Pivot = FVector2f(0.f, 0.47f);
	Earth.SizeStart = FVector2f(Width * 0.8f, Height * 0.8f);
	Earth.SizeEnd = FVector2f(Width * 1.25f, Height * 1.1f);
	Earth.Ease = 2.4f;
	Earth.bFlipped = false;
	Earth.Lifetime = Seconds;
	Earth.FadeOut = Seconds * 0.45f;
	Earth.Delay = Delay;
	Earth.Glow = 0.95f;
	Earth.Cover = 0.85f;
	Earth.Opacity = 0.8f;
	Earth.Importance = ERPGFXImportance::Key;
	Field.Spawn(Earth);
}

void RPGFX::Facets(ARPGFXField& Field, const FVector& Location, float Radius, int32 Number, float Size, const FRPGFXLook& Look)
{
	const float Offset = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Out = (RPGFXParts::Around(Offset + 360.f * Index / Number) + FVector(0.f, 0.f, FMath::FRandRange(-0.15f, 0.75f))).GetSafeNormal();
		const float Width = Size * FMath::FRandRange(0.7f, 1.25f);
		FRPGFXSprite Card = RPGFXParts::Make(ERPGFXSheet::Facet, Look, Location + Out * Radius * 0.3f, Width, Width * 0.55f, FMath::FRandRange(0.4f, 0.75f));
		// Three stages of a turn. It cracks only at its end.
		Card.SetFrames(4 * (Index % 4), 3, FMath::FRandRange(9.f, 16.f));
		Card.FramePhase = FMath::RandHelper(3);
		Card.Travel = Out * Radius * FMath::FRandRange(0.7f, 1.25f);
		Card.Ease = 3.f;
		Card.Gravity = 160.f;
		Card.RollSpeed = FMath::FRandRange(-160.f, 160.f);
		Card.Glow = 1.25f;
		Card.Cover = 0.85f;
		Card.FadeOut = 0.18f;
		Card.Pull = 20.f;
		Field.Spawn(Card);
	}
}

void RPGFX::Shatter(ARPGFXField& Field, const FVector& Location, float Size, int32 Number, ERPGFXRamp Ramp, float Delay)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Heading = FMath::VRandCone(FVector::UpVector, FMath::DegreesToRadians(70.f));
		FRPGFXSprite Splinter;
		Splinter.Sheet = ERPGFXSheet::Shard;
		Splinter.SetRamps(Ramp, Ramp);
		Splinter.SetFrames(4 * FMath::RandHelper(4), 4, 14.f);
		Splinter.Location = Location + FVector(FMath::FRandRange(-0.2f, 0.2f) * Size, FMath::FRandRange(-0.2f, 0.2f) * Size, FMath::FRandRange(0.1f, 0.5f) * Size);
		Splinter.Velocity = Heading * FMath::FRandRange(160.f, 460.f);
		Splinter.Gravity = 1500.f;
		Splinter.Roll = FMath::FRandRange(0.f, 360.f);
		Splinter.RollSpeed = FMath::FRandRange(-600.f, 600.f);
		Splinter.SetSize(Size * FMath::FRandRange(0.14f, 0.34f));
		Splinter.Delay = Delay;
		Splinter.Lifetime = FMath::FRandRange(0.5f, 0.95f);
		Splinter.FadeOut = 0.3f;
		Splinter.Glow = 1.2f;
		Splinter.Cover = 1.f;
		Splinter.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Splinter);
	}
}

void RPGFX::Spores(ARPGFXField& Field, const FVector& Location, float Radius, int32 Number, const FRPGFXLook& Look)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Out = RPGFXParts::Around(FMath::FRandRange(0.f, 360.f)) * Radius * FMath::FRandRange(0.15f, 1.f);
		const float Size = FMath::FRandRange(15.f, 34.f);
		FRPGFXSprite Spore = RPGFXParts::Make(ERPGFXSheet::Sparkle, Look, Location + Out * 0.4f, Size, Size * 0.6f, FMath::FRandRange(0.8f, 1.7f));
		Spore.SetFrames(12, 4);
		Spore.Travel = Out * 0.6f + FVector(0.f, 0.f, FMath::FRandRange(40.f, 130.f));
		Spore.Ease = 2.5f;
		Spore.Sway = FVector(0.f, FMath::FRandRange(6.f, 16.f), 0.f);
		Spore.SwayRate = FMath::FRandRange(2.f, 5.f);
		Spore.SwayPhase = FMath::FRandRange(0.f, UE_TWO_PI);
		Spore.FadeIn = 0.08f;
		Spore.FadeOut = 0.5f;
		Spore.Glow = 1.7f;
		Spore.Cover = 0.1f;
		Spore.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Spore);
	}
}

void RPGFX::Blood(ARPGFXField& Field, const FVector& Location, const FVector& Way, int32 Amount, float SpreadDegrees)
{
	// The player's setting, registered by Gore. By name, because this folder does not include the feature folders.
	static const IConsoleVariable* const Level = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.Gore"));
	if (Level && Level->GetInt() <= 0)
	{
		return;
	}
	Amount = FMath::Clamp(Amount, 0, 4);
	const FVector Ahead = (Way.GetSafeNormal2D() + FVector(0.f, 0.f, 0.12f)).GetSafeNormal();
	const float Size = 62.f + 26.f * Amount;
	FRPGFXSprite Spray;
	Spray.Sheet = ERPGFXSheet::Splash;
	Spray.SetRamps(ERPGFXRamp::Blood, ERPGFXRamp::Blood);
	Spray.SetFrames(0, 4);
	Spray.Location = Location;
	Spray.Heading = Ahead;
	Spray.Pivot = FVector2f(-0.46f, 0.f);
	Spray.SizeStart = FVector2f(Size, Size * 0.8f);
	Spray.SizeEnd = FVector2f(Size * 1.6f, Size * 1.1f);
	Spray.bFlipped = FMath::RandBool();
	Spray.Ease = 2.f;
	Spray.Lifetime = 0.2f + 0.03f * Amount;
	Spray.Glow = 0.8f;
	Spray.Cover = 1.f;
	Spray.Pull = 30.f;
	Spray.Importance = ERPGFXImportance::Normal;
	Field.Spawn(Spray);

	const int32 Number = 2 + 2 * Amount;
	for (int32 Index = 0; Index < Number; ++Index)
	{
		constexpr float Gravity = 1500.f;
		const FVector Velocity = FMath::VRandCone(Ahead + FVector(0.f, 0.f, 0.35f), FMath::DegreesToRadians(SpreadDegrees)) * FMath::FRandRange(220.f, 420.f + 90.f * Amount);
		FRPGFXSprite Drop = Spray;
		Drop.SetFrames(4 + FMath::RandHelper(4), 1);
		Drop.Pivot = FVector2f::ZeroVector;
		Drop.Heading = Velocity;
		Drop.Velocity = Velocity;
		Drop.Gravity = Gravity;
		Drop.SetSize(FMath::FRandRange(14.f, 27.f));
		// Exactly until it lands
		const float Rise = static_cast<float>(Velocity.Z);
		const float High = FMath::Max(1.f, static_cast<float>(Location.Z - RPGTerrain::GetZ(&Field, FVector2D(Location), 0.0)) - 5.f);
		const float Falls = (Rise + FMath::Sqrt(FMath::Max(0.f, Rise * Rise + 2.f * Gravity * High))) / Gravity;
		Drop.Lifetime = FMath::Max(0.05f, Falls);
		Drop.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Drop);

		FRPGFXSprite Stain = Drop;
		Stain.SetFrames(8 + FMath::RandHelper(4), 1);
		Stain.Location = RPGTerrain::Drop(&Field, FVector(Location.X + Velocity.X * Falls, Location.Y + Velocity.Y * Falls, 0.0));
		Stain.Velocity = FVector::ZeroVector;
		Stain.Gravity = 0.f;
		Stain.Heading = FVector::ZeroVector;
		Stain.bFlat = true;
		Stain.Roll = FMath::FRandRange(-25.f, 25.f);
		const float Wide = FMath::FRandRange(20.f, 44.f);
		Stain.SetSize(Wide * 0.5f, Wide);
		Stain.Ease = 8.f;
		Stain.Delay = Drop.Lifetime;
		Stain.Lifetime = FMath::FRandRange(1.6f, 2.8f);
		Stain.FadeOut = 0.9f;
		Stain.Glow = 0.7f;
		Field.Spawn(Stain);
	}
	if (Amount >= 3)
	{
		// A heavy blow opens somebody: it stands up like a crown.
		FRPGFXSprite Crest = Spray;
		Crest.SetFrames(12, 4);
		Crest.Heading = FVector::ZeroVector;
		Crest.Pivot = FVector2f(0.f, 0.4f);
		Crest.SetSize(Size * 0.9f, Size * 1.5f);
		Crest.Lifetime = 0.36f;
		Crest.FadeOut = 0.12f;
		Field.Spawn(Crest);
	}
}

void RPGFX::Signature(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look)
{
	using namespace RPGFXParts;

	const FVector Ground = OnGround(Field, Location);
	const bool bLarge = Radius >= 90.f;
	const float Turn = FMath::FRandRange(0.f, 360.f);
	switch (Look.Element)
	{
	case ERPGElement::Arcane:
	{
		// A seal snaps open, holds for a blink and flies apart as cards of glass.
		FRPGFXSprite Seal = Make(ERPGFXSheet::Runes, Look, Location, Radius * 0.7f, FMath::Min(Radius * 2.3f, 310.f), bLarge ? 0.3f : 0.2f);
		Seal.SetFrames(2, 1);
		Seal.Ease = 5.f;
		Seal.Roll = Turn;
		Seal.RollSpeed = 130.f;
		Seal.Glow = 1.15f;
		Seal.Cover = 0.3f;
		Seal.Opacity = 0.75f;
		Seal.FadeOut = Seal.Lifetime * 0.5f;
		Seal.Pull = 50.f;
		Seal.Importance = ERPGFXImportance::Key;
		Field.Spawn(Seal);
		RPGFX::Facets(Field, Location, FMath::Max(55.f, Radius * 1.1f), bLarge ? 14 : 7, bLarge ? 66.f : 42.f, Look);
		break;
	}

	case ERPGElement::Fire:
		Flames(Field, Look, Location, Radius * 0.8f, bLarge ? 7 : 4, bLarge ? 105.f : 62.f, 0.55f);
		RPGFX::Smoke(Field, Location, Radius * 0.7f, 2, ERPGFXRamp::Smoke, 0.45f);
		break;

	case ERPGElement::Frost:
	{
		// Crystals grow out of the ground, stand in the light and break.
		const int32 Number = bLarge ? 6 : 3;
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const FVector Spot = Ground + Around(Turn + 360.f * Index / Number) * Radius * FMath::FRandRange(0.35f, 0.9f);
			const float Size = (bLarge ? 125.f : 78.f) * FMath::FRandRange(0.8f, 1.25f);
			const float Hold = FMath::FRandRange(0.25f, 0.4f);
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, Size, ERPGFXRamp::Ice, Look.IsFused() ? Look.Other() : ERPGFXRamp::Ice, 0.02f * Index, Hold, 0.62f);
			RPGFX::Shatter(Field, Spot, Size, bLarge ? 5 : 4, ERPGFXRamp::Ice, 0.15f + Hold);
		}
		RPGFX::Glitter(Field, Location, FVector(Radius * 0.9f, Radius * 0.9f, 50.f), bLarge ? 10 : 5, Look, 0.6f);
		break;
	}

	case ERPGElement::Lightning:
	{
		const int32 Number = bLarge ? 5 : 3;
		for (int32 Index = 0; Index < Number; ++Index)
		{
			RPGFX::Discharge(Field, Location, Ground + Around(Turn + 360.f * Index / Number + FMath::FRandRange(-30.f, 30.f)) * FMath::Max(70.f, Radius * 1.35f) + FVector(0.f, 0.f, 8.f), Look,
				bLarge ? 62.f : 44.f, 0.05f * (Index % 2));
		}
		FRPGFXSprite Arcs = Make(ERPGFXSheet::Arcs, FRPGFXLook(ERPGElement::Lightning), Location, Radius * 2.2f, Radius * 2.6f, 0.34f);
		Arcs.SetFrames(FMath::RandHelper(9), 7);
		Arcs.Glow = 1.5f;
		Arcs.Cover = 0.2f;
		Arcs.Pull = 50.f;
		Field.Spawn(Arcs);
		break;
	}

	case ERPGElement::Nature:
	{
		const int32 Number = bLarge ? 5 : 2;
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const FVector Spot = Ground + Around(Turn + 360.f * Index / Number) * Radius * FMath::FRandRange(0.3f, 0.85f);
			RPGFX::Sprout(Field, ERPGFXSheet::Roots, Spot, (bLarge ? 130.f : 85.f) * FMath::FRandRange(0.8f, 1.2f), ERPGFXRamp::Bark, Look.First(), 0.025f * Index, 0.25f, 0.62f);
		}
		RPGFX::Spores(Field, Location, FMath::Max(70.f, Radius * 1.2f), bLarge ? 18 : 8, Look);
		RPGFX::Smoke(Field, Location, Radius * 0.8f, bLarge ? 4 : 2, Look.First(), 0.35f);
		break;
	}

	case ERPGElement::Void:
	{
		// Light falls in from all sides. What is left is a dark heart with a burning rim, and then it lets go.
		FRPGFXSprite Hole = Make(ERPGFXSheet::Void, Look, Location, FMath::Min(Radius * 2.5f, 330.f), Radius * 0.2f, bLarge ? 0.33f : 0.26f);
		Hole.SetFrames(0, 16, 24.f);
		Hole.bEaseIn = true;
		Hole.Ease = 1.9f;
		Hole.RollSpeed = 200.f;
		Hole.Glow = 1.35f;
		Hole.Cover = 0.85f;
		Hole.Opacity = 0.9f;
		Hole.Pull = 70.f;
		Hole.Importance = ERPGFXImportance::Key;
		Field.Spawn(Hole);
		RPGFX::Gather(Field, Location, Look, FMath::Max(90.f, Radius * 2.1f), bLarge ? 16 : 8, Hole.Lifetime * 0.8f);
		RPGFX::Shockwave(Field, Location, Radius * 1.5f, Look, 0.3f, Hole.Lifetime * 0.85f);
		break;
	}

	default:
		RPGFX::Crown(Field, Ground, Radius * 2.1f, Radius * 1.9f, ERPGFXRamp::Rock, ERPGFXRamp::Gold, 0.45f);
		RPGFX::Debris(Field, Ground + FVector(0.f, 0.f, 10.f), bLarge ? 9 : 4, 900.f, bLarge ? 20.f : 12.f, ERPGFXRamp::Rock);
		RPGFX::Smoke(Field, Ground + FVector(0.f, 0.f, 25.f), Radius * 0.8f, bLarge ? 5 : 2, ERPGFXRamp::Smoke, 0.6f);
		break;
	}
}

void RPGFX::Shockwave(ARPGFXField& Field, const FVector& Location, float Radius, const FRPGFXLook& Look, float Lifetime, float Delay)
{
	FRPGFXSprite Ring = RPGFXParts::Make(ERPGFXSheet::Ring, Look, RPGFXParts::OnGround(Field, Location), Radius * 2.13f, Radius * 2.13f, Lifetime * 1.3f);
	Ring.SetFrames(0, 16);
	Ring.bFlat = true;
	Ring.Roll = FMath::FRandRange(0.f, 360.f);
	Ring.Delay = Delay;
	Ring.Opacity = 0.85f;
	Ring.FadeOut = Lifetime * 0.7f;
	Ring.Glow = 1.1f;
	Ring.Cover = 0.5f;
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
	FRPGFXSprite Rune = RPGFXParts::Make(ERPGFXSheet::Runes, Look, RPGFXParts::OnGround(Field, Location), Radius * 2.1f, Radius * 2.1f, Seconds);
	Rune.SetFrames(1, 1);
	Rune.bFlat = true;
	Rune.RollSpeed = 50.f;
	Rune.ProgressStart = 0.f;
	Rune.ProgressTime = Seconds * 0.7f;
	Rune.Glow = 1.f;
	Rune.Cover = 0.35f;
	Rune.Opacity = 0.65f;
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
	// The mouth of the staff: a cone that opens on the way of the shot.
	FRPGFXSprite Cone = RPGFXParts::Make(ERPGFXSheet::Lance, Look, Location, 95.f * Power, 125.f * Power, 0.12f);
	Cone.SetFrames(8, 3);
	Cone.Heading = Direction;
	Cone.Pivot = FVector2f(-0.42f, 0.f);
	Cone.Ease = 2.f;
	Cone.Glow = 1.3f;
	Cone.Cover = 0.4f;
	Cone.Opacity = 0.8f;
	Cone.FadeOut = 0.07f;
	Cone.Pull = 30.f;
	Field.Spawn(Cone);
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
	// It says whose spell this is, and no more. The warnings of the enemies have to stay the brightest lines on the ground.
	Rune.Glow = 0.85f;
	Rune.Cover = 0.3f;
	Rune.Opacity = Diameter > 280.f ? 0.75f : 0.5f;
	Rune.Importance = ERPGFXImportance::Key;
	Circle = Field.Spawn(Rune);
}

// ---------------------------------------------------------------------------------------------------------------------
// Impacts

void RPGFX::Hit(ARPGFXField& Field, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, bool bCritical)
{
	const float Power = bCritical ? 1.7f : 1.f;
	RPGFXParts::Star(Field, Look, Location, 115.f * Power, bCritical, 0.22f);
	RPGFX::Sparks(Field, Location, Direction.GetSafeNormal() + FVector(0.f, 0.f, 0.35f), 32.f, bCritical ? 10 : 5, 1000.f * Power, Look);
	RPGFX::Blood(Field, Location, Direction, bCritical ? 2 : 0, 26.f);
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
		// A quick shot is over within a third of a second. The last blow of a staff, from 90 cm on, gets everything but the cloud.
		const float Size = FMath::Max(40.f, Radius) * 2.8f;
		const bool bLarge = Radius >= 90.f;
		RPGFXParts::Star(Field, Look, Location, Size * (bLarge ? 0.95f : 1.15f), Look.Element != ERPGElement::Fire, 0.24f);
		RPGFXParts::Flash(Field, Look, Location, Size * 1.5f, 0.18f, 0.7f, 1);
		RPGFX::Sparks(Field, Location, FVector::UpVector, 85.f, bLarge ? 16 : 9, bLarge ? 1250.f : 900.f, Look);
		RPGFX::Shockwave(Field, Location, FMath::Max(62.f, Radius * 1.35f), Look, 0.28f);
		RPGFX::Aftermath(Field, Location, FMath::Max(130.f, Radius * 2.3f), Look, bLarge ? 2.4f : 1.5f);
		RPGFX::Signature(Field, Location, FMath::Max(38.f, Radius), Look);
		if (Look.IsFused())
		{
			RPGFX::Signature(Field, Location, FMath::Max(34.f, Radius * 0.75f), FRPGFXLook(Look.Second));
		}
		Field.FlashLight(FVector(Location.X, Location.Y, FMath::Max(Location.Z, 80.0)), Light, (bLarge ? 460.f : 190.f) * Power, FMath::Clamp(Radius * 6.f, 600.f, 1800.f), bLarge ? 0.4f : 0.24f);
		return;
	}

	const FVector Middle = Location + FVector(0.f, 0.f, Radius * 0.16f);
	Field.FlashLight(Location + FVector(0.f, 0.f, 90.f), Light, 900.f * Power, FMath::Clamp(Radius * 5.f, 500.f, 1800.f), 0.45f);
	RPGFX::Aftermath(Field, Location, Radius * 2.f, Look, Look.Element == ERPGElement::Fire ? 3.5f : 3.f);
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
		RPGFX::Signature(Field, Location, Radius * 0.9f, Look);
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const FVector Spot = RPGFXParts::OnGround(Field, Location) + RPGFXParts::Around(72.f * Index + FMath::FRandRange(-18.f, 18.f)) * Radius * FMath::FRandRange(0.35f, 0.75f);
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, FMath::FRandRange(150.f, 210.f), ERPGFXRamp::Ice, ERPGFXRamp::Ice, 0.02f * Index, 0.4f, 0.65f);
			RPGFX::Shatter(Field, Spot, 170.f, 4, ERPGFXRamp::Ice, 0.55f);
		}
		RPGFX::Glitter(Field, Middle, FVector(Radius * 0.8f, Radius * 0.8f, 80.f), 12, Look, 0.5f);
		RPGFX::Debris(Field, Location, 9, 1100.f * Power, 22.f, ERPGFXRamp::Ice);
		break;
	}

	case ERPGElement::Lightning:
		// From the sky, and then away over the ground in all directions.
		RPGFXParts::Star(Field, Look, Middle, Radius * 1.5f, true, 0.3f);
		RPGFX::Lightning(Field, Middle + FVector(140.0, FMath::FRandRange(-130.f, 130.f), 620.0), RPGFXParts::OnGround(Field, Location) + FVector(0.0, 0.0, 12.0), Look, 11.f);
		RPGFX::Signature(Field, Middle, Radius * 0.85f, Look);
		break;

	case ERPGElement::Void:
		RPGFX::Signature(Field, Middle, Radius * 0.8f, Look);
		Fireball(0.52f);
		break;

	case ERPGElement::Nature:
		Fireball(0.5f);
		RPGFX::Signature(Field, Location, Radius * 0.9f, Look);
		RPGFX::Debris(Field, Location, 10, 1000.f * Power, 24.f, ERPGFXRamp::Nature);
		break;

	case ERPGElement::Physical:
		RPGFXParts::Star(Field, Look, Middle, Radius * 1.3f, true, 0.3f);
		RPGFX::Signature(Field, Location, Radius, Look);
		RPGFX::Smoke(Field, Middle, Radius * 0.9f, 5, ERPGFXRamp::Smoke, 0.6f);
		RPGFX::Debris(Field, Location, 8, 1200.f * Power, 26.f, ERPGFXRamp::Rock);
		break;

	default:
		Fireball(0.42f);
		RPGFX::Signature(Field, Middle, Radius * 0.95f, Look);
		RPGFX::Facets(Field, Middle, Radius * 0.7f, 10, 84.f, Look);
		RPGFX::Glitter(Field, Middle, FVector(Radius * 0.9f, Radius * 0.9f, 90.f), 14, Look, 0.45f);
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
	const FVector Ground = RPGFXParts::OnGround(Field, Location);

	FRPGFXSprite Burst = RPGFXParts::Make(ERPGFXSheet::Frost, Look, Ground, Radius * 2.2f, Radius * 2.2f, 0.62f);
	Burst.SetFrames(0, 16);
	Burst.bFlat = true;
	Burst.Opacity = 0.8f;
	Burst.Glow = 1.1f;
	Burst.Cover = 0.4f;
	Field.Spawn(Burst);

	// Rings of crystals, each a little later than the one inside it. The middle stays free, because the mage stands there.
	const auto Break = [&Field](const FVector& Spot, float Size, float When) { RPGFX::Shatter(Field, Spot, Size, 3, ERPGFXRamp::Ice, When); };
	for (int32 Ring = 0; Ring < 3; ++Ring)
	{
		const int32 Number = 4 + Ring * 3;
		const float RingRadius = Radius * (0.36f + 0.27f * Ring);
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const float Degrees = 360.f * (Index + 0.5f * Ring) / Number + FMath::FRandRange(-9.f, 9.f);
			const FVector Spot = Ground + RPGFXParts::Around(Degrees) * RingRadius;
			const float Size = FMath::FRandRange(125.f, 175.f) + 18.f * Ring;
			const float Begin = 0.05f * Ring + FMath::FRandRange(0.f, 0.03f);
			const float Hold = FMath::FRandRange(0.35f, 0.5f);
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, Size, ERPGFXRamp::Ice, Look.IsFused() ? Look.Other() : ERPGFXRamp::Ice, Begin, Hold, 0.62f);
			Break(Spot, Size, Begin + 0.13f + Hold);
		}
	}

	RPGFX::Aftermath(Field, Location, Radius * 2.f, Look, 3.2f);
	RPGFX::Shockwave(Field, Location, Radius * 1.12f, Look, 0.42f);
	RPGFX::Sparks(Field, Location, FVector::UpVector, 88.f, 14, 1500.f, Look);
	RPGFX::Smoke(Field, Ground + FVector(0.f, 0.f, 30.f), Radius * 0.7f, 6, ERPGFXRamp::Frost, 0.3f);
	RPGFX::Glitter(Field, Ground + FVector(0.f, 0.f, 90.f), FVector(Radius * 0.85f, Radius * 0.85f, 80.f), 22, Look, 0.9f);
	RPGFX::Debris(Field, Location, 8, 1000.f, 18.f, ERPGFXRamp::Ice);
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

	const bool bStrong = Width >= 7.f;
	TArray<FVector, TInlineAllocator<16>> Main;
	TArray<FVector, TInlineAllocator<16>> Again;
	for (int32 Index = 0; Index <= Segments; ++Index)
	{
		const FVector Straight = Start + Line * (static_cast<float>(Index) / Segments);
		const float Reach = Index == 0 || Index == Segments ? 0.f : Jitter;
		Main.Add(Straight + Side * FMath::FRandRange(-Reach, Reach) + Up * FMath::FRandRange(-Reach, Reach));
		Again.Add(Straight + Side * FMath::FRandRange(-Reach, Reach) * 1.3f + Up * FMath::FRandRange(-Reach, Reach) * 1.3f);
	}
	const auto Stroke = [&Field, &Look](const FVector& A, const FVector& B, float Tall, float Delay, float Seconds, float Glow, float Opacity, bool bForks)
	{
		FRPGFXSprite Bolt = RPGFXParts::Make(ERPGFXSheet::Bolt, Look, (A + B) * 0.5, 0.f, 0.f, Seconds);
		Bolt.Heading = B - A;
		Bolt.bStretched = true;
		Bolt.SizeStart = FVector2f(static_cast<float>(FVector::Dist(A, B)) + 1.f, Tall);
		Bolt.SizeEnd = Bolt.SizeStart;
		// Half of the pictures have side branches.
		Bolt.SetFrames(bForks ? FMath::RandRange(4, 15) : FMath::RandHelper(6), 1);
		Bolt.bFlipped = FMath::RandBool();
		Bolt.Delay = Delay;
		Bolt.FadeOut = Seconds * 0.6f;
		Bolt.Glow = Glow;
		Bolt.Opacity = Opacity;
		Bolt.Cover = 0.45f;
		Bolt.Pull = 60.f;
		Bolt.Importance = Opacity < 1.f ? ERPGFXImportance::Normal : ERPGFXImportance::Key;
		Field.Spawn(Bolt);
	};
	for (int32 Index = 1; Index <= Segments; ++Index)
	{
		// The stroke, a second one on another way, and then the first again, as the eye keeps it.
		Stroke(Main[Index - 1], Main[Index], Height, 0.f, 0.12f, 1.7f, 1.f, true);
		Stroke(Again[Index - 1], Again[Index], Height * 0.8f, 0.07f, 0.13f, 1.4f, 1.f, true);
		Stroke(Main[Index - 1], Main[Index], Height * 0.7f, 0.13f, bStrong ? 0.42f : 0.22f, 0.8f, 0.6f, false);
		RPGFXParts::Flash(Field, Look, (Main[Index - 1] + Main[Index]) * 0.5, 210.f * Height / 110.f, 0.26f, 0.32f);
		if (bStrong && Index < Segments && (Index % 2 == 1 || FMath::RandBool()))
		{
			// A branch that finds the ground, or nothing.
			const double Half = FMath::RandBool() ? 1.0 : -1.0;
			const FVector Tip = Main[Index] + Along * FMath::FRandRange(50.f, 120.f) + Side * (Half * FMath::FRandRange(50.f, 125.f)) - FVector(0.0, 0.0, FMath::FRandRange(10.f, 70.f));
			RPGFX::Discharge(Field, Main[Index], FVector(Tip.X, Tip.Y, FMath::Max(8.0, Tip.Z)), Look, Height * 0.5f, 0.02f);
		}
	}

	RPGFXParts::Star(Field, Look, End, Height * 1.6f, true, 0.24f);
	FRPGFXSprite Arcs = RPGFXParts::Make(ERPGFXSheet::Arcs, Look, End, Height * 1.4f, Height * 1.8f, 0.38f);
	Arcs.SetFrames(FMath::RandHelper(9), 7);
	Arcs.Glow = 1.5f;
	Arcs.Cover = 0.2f;
	Arcs.Pull = 70.f;
	Field.Spawn(Arcs);
	RPGFX::Sparks(Field, End, -Line, 75.f, bStrong ? 9 : 3, 800.f, Look);
	if (bStrong)
	{
		RPGFX::Aftermath(Field, End, 165.f + Width * 5.f, Look, 2.2f);
		Field.FlashLight(FVector(End.X, End.Y, FMath::Max(End.Z, 85.0)), Look.LightColor(), 380.f, 1000.f, 0.3f);
	}
}

void RPGFX::Discharge(ARPGFXField& Field, const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Height, float Delay)
{
	const FVector Line = End - Start;
	const double Length = Line.Size();
	if (Length < 5.0)
	{
		return;
	}
	const FVector Side = (Line ^ FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const FVector Knee = Start + Line * FMath::FRandRange(0.35f, 0.65f) + Side * (Length * FMath::FRandRange(-0.2f, 0.2f)) + FVector(0.0, 0.0, Length * 0.12);
	const FVector Places[] = { Start, Knee, End };
	for (int32 Index = 1; Index < UE_ARRAY_COUNT(Places); ++Index)
	{
		FRPGFXSprite Bolt = RPGFXParts::Make(ERPGFXSheet::Bolt, Look, (Places[Index - 1] + Places[Index]) * 0.5, 0.f, 0.f, 0.14f);
		Bolt.Heading = Places[Index] - Places[Index - 1];
		Bolt.bStretched = true;
		Bolt.SizeStart = Bolt.SizeEnd = FVector2f(static_cast<float>(FVector::Dist(Places[Index - 1], Places[Index])) + 1.f, Index == 1 ? Height : Height * 0.7f);
		Bolt.SetFrames(FMath::RandRange(0, 11), 1);
		Bolt.bFlipped = FMath::RandBool();
		Bolt.Delay = Delay;
		Bolt.Glow = 1.5f;
		Bolt.Cover = 0.4f;
		Bolt.Pull = 50.f;
		Field.Spawn(Bolt);
		Bolt.Delay = Delay + 0.14f;
		Bolt.Lifetime = 0.24f;
		Bolt.FadeOut = 0.2f;
		Bolt.Glow = 0.8f;
		Bolt.Opacity = 0.55f;
		Bolt.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Bolt);
	}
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
	Field.FlashLight(FVector(End.X, End.Y, FMath::Max(End.Z, 80.0)), Look.LightColor(), 260.f, 900.f, Lifetime * 1.5f);
	// Streams are drawn anew many times a second and have to stay light.
	if (Lifetime < 0.25f)
	{
		return;
	}

	const FVector Way = Line / Length;
	const FVector Across = (FVector::UpVector ^ Way).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	const int32 Number = FMath::Clamp(FMath::RoundToInt32(Length / 75.f), 3, 16);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const float Share = (Index + 0.5f) / Number;
		const FVector Spot = Start + Line * Share;
		// Its light on the ground below
		FRPGFXSprite Pool = RPGFXParts::Make(ERPGFXSheet::Glow, Look, RPGFXParts::OnGround(Field, Spot), Height * 2.6f, Height * 1.6f, Lifetime * 1.4f);
		Pool.SetFrames(0, 1);
		Pool.bFlat = true;
		Pool.FadeOut = Lifetime;
		Pool.Opacity = 0.4f;
		Pool.Cover = 0.f;
		Pool.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Pool);

		// Torn strands run along both sides, and stay when the ray itself is gone.
		const float Half = Index % 2 == 0 ? 1.f : -1.f;
		FRPGFXSprite Strand = RPGFXParts::Make(ERPGFXSheet::Wisp, Look, Spot + Across * (Half * Height * 0.26f), 0.f, 0.f, Lifetime * FMath::FRandRange(1.5f, 2.1f));
		Strand.SizeStart = FVector2f(Height * 2.3f, Height * 0.8f);
		Strand.SizeEnd = FVector2f(Height * 2.9f, Height * 0.3f);
		Strand.Heading = Line;
		Strand.bStretched = true;
		Strand.SetFrames(0, 16, 22.f);
		Strand.FramePhase = FMath::RandHelper(16);
		Strand.Travel = Way * FMath::FRandRange(40.f, 130.f) + Across * (Half * Height * 0.25f);
		Strand.FadeOut = Strand.Lifetime * 0.6f;
		Strand.Opacity = 0.75f;
		Strand.Glow = 1.2f;
		Strand.Cover = 0.4f;
		Strand.Pull = 50.f;
		Field.Spawn(Strand);
		if (Index % 2 == 0)
		{
			RPGFX::Sparks(Field, Spot, Across * Half + FVector(0.f, 0.f, 0.6f), 35.f, 2, 420.f, Look);
		}
	}
	RPGFX::Aftermath(Field, End, FMath::Clamp(Height * 1.7f, 130.f, 260.f), Look, 2.f);
	RPGFX::Signature(Field, End, FMath::Clamp(Height * 0.55f, 40.f, 88.f), Look);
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

	/** Cracks that glow in the attack's colour and cool down. */
	void Cracks(ARPGFXField& Field, const FVector& Ground, float Diameter, ERPGElement Element, float Seconds)
	{
		if (Field.HasSheet(ERPGFXSheet::Scar))
		{
			RPGFX::Scar(Field, Ground, Diameter, Element, RPGFX::GetHostileRamp(Element), Seconds * 0.55f, Seconds);
			return;
		}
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
	RPGFX::Crown(Field, Ground, Radius * 2.2f, Radius * 1.9f, ERPGFXRamp::Rock, RPGFX::GetHostileRamp(Element), 0.45f);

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

	const ERPGFXRamp Hot = RPGFX::GetHostileRamp(Element);
	RPGFX::Crown(Field, Ground, Radius * 2.2f, Radius * 1.7f, ERPGFXRamp::Rock, Hot, 0.55f);
	for (int32 Index = 0; Index < 7; ++Index)
	{
		// Slabs of the ground stand up around the blow.
		const FVector Spot = Ground + RPGFXParts::Around(51.f * Index + FMath::FRandRange(-14.f, 14.f)) * Radius * FMath::FRandRange(0.4f, 0.72f);
		const bool bRoots = Element == ERPGElement::Nature;
		RPGFX::Sprout(Field, bRoots ? ERPGFXSheet::Roots : ERPGFXSheet::Ice, Spot, Radius * FMath::FRandRange(0.55f, 0.85f),
			bRoots ? ERPGFXRamp::Bark : Element == ERPGElement::Frost ? ERPGFXRamp::Ice : ERPGFXRamp::Rock,
			bRoots ? Hot : Element == ERPGElement::Frost ? ERPGFXRamp::Ice : ERPGFXRamp::Smoke, 0.02f * Index, 0.3f, 0.8f);
	}

	// A crown of flames stands at the rim for a moment.
	constexpr int32 Number = 7;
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

void RPGFX::Cut(ARPGFXField& Field, const FVector& Origin, const FVector& Center, float Radius, ERPGElement Element, bool bTrailed)
{
	const FVector Direction = (Center - Origin).GetSafeNormal2D();
	if (Direction.IsNearlyZero())
	{
		return;
	}

	if (!bTrailed)
	{
		// From high on one side down to the ground on the other: a chop, and not the flat cut of the player.
		const FVector Pivot = Center - Direction * Radius * 0.75f;
		RPGFX::Arc(Field, Pivot, Direction, Radius * 1.55f, 105.f, FMath::RandBool(), 0.75f, RPGFX::MakeHostileStyle(Element), 0.07f);
	}

	// Where it ends, the ground is scratched.
	RPGFXParts::HostileSparks(Field, Center + FVector(0.f, 0.f, 18.f), Direction + FVector(0.f, 0.f, 0.35f), 32.f, 6, 750.f, Element);
	RPGFX::Smoke(Field, Center + FVector(0.f, 0.f, 12.f), Radius * 0.5f, 3, ERPGFXRamp::Smoke, 0.45f);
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
