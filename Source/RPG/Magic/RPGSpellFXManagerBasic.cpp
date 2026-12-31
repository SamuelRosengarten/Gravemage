#include "Magic/RPGSpellFXManager.h"

/**
 * The plain effects made of engine shapes. The game falls back to them while the art of Tools/FX has not been imported.
 * Everything here goes through the public functions again, so nothing is drawn twice.
 */
namespace RPGSpellFXBasic
{
	/** The playable ground is flat at Z = 0. Flat effects float just above it. */
	constexpr float GroundZ = 4.f;
	constexpr float BigRadius = 120.f;

	FVector OnGround(const FVector& Location, float Height = GroundZ)
	{
		return FVector(Location.X, Location.Y, Height);
	}

	FVector FlatDirection(float Degrees)
	{
		const float Radians = FMath::DegreesToRadians(Degrees);
		return FVector(FMath::Cos(Radians), FMath::Sin(Radians), 0.f);
	}

	FQuat YawQuat(float Degrees)
	{
		return FQuat(FVector::UpVector, FMath::DegreesToRadians(Degrees));
	}

	FQuat AlongX(const FVector& Direction)
	{
		return FRotationMatrix::MakeFromX(Direction).ToQuat();
	}
}

void ARPGSpellFXManager::BasicSparks(const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FLinearColor& Color)
{
	const FVector Axis = Direction.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Heading = FMath::VRandCone(Axis, FMath::DegreesToRadians(SpreadDegrees));
		const float Length = FMath::FRandRange(18.f, 42.f);

		FRPGFXParticle Spark;
		Spark.Shape = ERPGFXShape::Cube;
		Spark.Surface = ERPGFXSurface::Core;
		Spark.Color = Hot(Color);
		Spark.Location = Location;
		Spark.Velocity = Heading * Speed * FMath::FRandRange(0.4f, 1.f);
		Spark.Gravity = 1400.f;
		Spark.Rotation = RPGSpellFXBasic::AlongX(Heading);
		Spark.SizeStart = FVector(Length, 5.f, 5.f);
		Spark.SizeEnd = FVector(4.f, 1.f, 1.f);
		Spark.Lifetime = FMath::FRandRange(0.25f, 0.55f);
		SpawnShape(Spark);
	}
}

void ARPGSpellFXManager::BasicDebris(const FVector& Location, int32 Number, float Speed, float Size, const FLinearColor& Color)
{
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector Heading = FMath::VRandCone(FVector::UpVector, FMath::DegreesToRadians(62.f));

		FRPGFXParticle Chunk;
		Chunk.Shape = ERPGFXShape::Cube;
		Chunk.Surface = ERPGFXSurface::Solid;
		Chunk.Color = Color;
		Chunk.Location = Location;
		Chunk.Velocity = Heading * Speed * FMath::FRandRange(0.5f, 1.f);
		Chunk.Gravity = 2600.f;
		Chunk.Rotation = FQuat(FMath::VRand(), FMath::FRandRange(0.f, UE_TWO_PI));
		Chunk.SpinAxis = FMath::VRand();
		Chunk.SpinDegreesPerSecond = FMath::FRandRange(300.f, 900.f);
		Chunk.SizeStart = FVector(FMath::FRandRange(0.5f, 1.f), FMath::FRandRange(0.5f, 1.f), FMath::FRandRange(0.4f, 0.8f)) * Size;
		Chunk.SizeEnd = Chunk.SizeStart;
		Chunk.Lifetime = FMath::FRandRange(0.8f, 1.3f);
		Chunk.bShrinkLate = true;
		SpawnShape(Chunk);
	}
}

void ARPGSpellFXManager::BasicShockwave(const FVector& Location, float Radius, const FLinearColor& Color, float Thickness, float Lifetime, float Delay)
{
	const int32 Segments = Radius > 350.f ? 20 : 14;
	const float StartRadius = Radius * 0.12f;
	const float ArcPerCm = UE_TWO_PI / Segments * 1.12f;
	for (int32 Index = 0; Index < Segments; ++Index)
	{
		const float Degrees = 360.f * Index / Segments;
		const FVector Outward = RPGSpellFXBasic::FlatDirection(Degrees);

		// Travel and size share one easing curve, so the segments stay joined while the ring grows.
		FRPGFXParticle Arc;
		Arc.Shape = ERPGFXShape::Cube;
		Arc.Surface = ERPGFXSurface::Glow;
		Arc.Color = Bright(Color, 1.6f);
		Arc.Location = RPGSpellFXBasic::OnGround(Location, RPGSpellFXBasic::GroundZ + 8.f) + Outward * StartRadius;
		Arc.Travel = Outward * (Radius - StartRadius);
		Arc.Rotation = RPGSpellFXBasic::YawQuat(Degrees);
		Arc.SizeStart = FVector(Thickness, StartRadius * ArcPerCm, Thickness * 0.8f);
		Arc.SizeEnd = FVector(Thickness * 0.35f, Radius * ArcPerCm, Thickness * 0.15f);
		Arc.Lifetime = Lifetime;
		Arc.Delay = Delay;
		Arc.Ease = 2.6f;
		SpawnShape(Arc);
	}
}

void ARPGSpellFXManager::BasicCastFlash(const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Power)
{
	FRPGFXParticle Flash;
	Flash.Surface = ERPGFXSurface::Glow;
	Flash.Color = Bright(Color, 2.f);
	Flash.Location = Location;
	Flash.SizeStart = FVector(25.f) * Power;
	Flash.SizeEnd = FVector(110.f) * Power;
	Flash.Lifetime = 0.14f;
	Flash.Ease = 2.f;
	SpawnShape(Flash);

	Sparks(Location, Direction, 38.f, FMath::RoundToInt32(4.f * Power), 700.f * Power, Color);
	FlashLight(Location, Color, 90.f * Power, 700.f, 0.16f);
}

void ARPGSpellFXManager::BasicTrail(const FVector& Location, const FVector& Direction, float Size, ERPGElement Element, const FLinearColor& Color)
{
	FRPGFXParticle Puff;
	Puff.Shape = Element == ERPGElement::Fire ? ERPGFXShape::Sphere : ERPGFXShape::Cube;
	Puff.Surface = ERPGFXSurface::Glow;
	Puff.Color = Bright(Color, 1.1f);
	Puff.Location = Location + FMath::VRand() * Size * 0.25f;
	Puff.Travel = -Direction * Size * 0.5f + FMath::VRand() * Size * 0.4f;
	Puff.Rotation = FQuat(FMath::VRand(), FMath::FRandRange(0.f, UE_TWO_PI));
	Puff.SpinAxis = FMath::VRand();
	Puff.SpinDegreesPerSecond = 500.f;
	Puff.SizeStart = FVector(Size * FMath::FRandRange(0.6f, 0.95f));
	Puff.SizeEnd = FVector(Size * 0.1f);
	Puff.Lifetime = FMath::FRandRange(0.18f, 0.32f);
	SpawnShape(Puff);
}

void ARPGSpellFXManager::BasicHitBurst(const FVector& Location, const FVector& Direction, const FLinearColor& Color, bool bCritical)
{
	const float Power = bCritical ? 1.7f : 1.f;

	FRPGFXParticle Pop;
	Pop.Surface = ERPGFXSurface::Core;
	Pop.Color = Hot(Color);
	Pop.Location = Location;
	Pop.SizeStart = FVector(48.f) * Power;
	Pop.SizeEnd = FVector(2.f);
	Pop.Lifetime = 0.1f;
	SpawnShape(Pop);

	Sparks(Location, Direction.GetSafeNormal() + FVector(0.f, 0.f, 0.35f), 32.f, bCritical ? 8 : 4, 1000.f * Power, Color);
	if (bCritical)
	{
		Shockwave(Location, 150.f, Color, 16.f, 0.22f);
	}
}

void ARPGSpellFXManager::BasicExplosion(const FVector& Location, float Radius, ERPGElement Element, const FLinearColor& Color, float Power)
{
	const bool bBig = Radius >= RPGSpellFXBasic::BigRadius;
	const float Width = FMath::Max(40.f, Radius) * 2.f;

	// A few frames of white-hot core sell the impact, then the coloured fireball swells and dies.
	FRPGFXParticle Core;
	Core.Surface = ERPGFXSurface::Core;
	Core.Color = Hot(Color);
	Core.Location = Location;
	Core.SizeStart = FVector(Width * 0.42f);
	Core.SizeEnd = FVector(Width * 0.05f);
	Core.Lifetime = bBig ? 0.16f : 0.09f;
	Core.Ease = 2.f;
	Core.bEaseIn = true;
	SpawnShape(Core);

	FRPGFXParticle Shell;
	Shell.Surface = ERPGFXSurface::Glow;
	Shell.Color = Bright(Color, bBig ? 1.3f : 1.8f);
	Shell.Location = Location;
	Shell.SizeStart = FVector(Width * 0.3f);
	Shell.SizeEnd = FVector(Width);
	Shell.Lifetime = bBig ? 0.34f : 0.18f;
	Shell.Ease = 3.f;
	SpawnShape(Shell);

	FlashLight(Location + FVector(0.f, 0.f, 90.f), Color, (bBig ? 900.f : 130.f) * Power, FMath::Clamp(Radius * 5.f, 500.f, 1800.f), bBig ? 0.45f : 0.16f);

	if (!bBig)
	{
		Sparks(Location, FVector::UpVector, 85.f, 6, 900.f, Color);
		return;
	}

	FRPGFXParticle Scorch;
	Scorch.Shape = ERPGFXShape::Cylinder;
	Scorch.Surface = ERPGFXSurface::Glow;
	Scorch.Color = Bright(Color, 0.8f);
	Scorch.Location = RPGSpellFXBasic::OnGround(Location);
	Scorch.SizeStart = FVector(Width * 0.7f, Width * 0.7f, 2.f);
	Scorch.SizeEnd = FVector(Width * 0.85f, Width * 0.85f, 2.f);
	Scorch.Lifetime = 0.8f;
	SpawnShape(Scorch);

	Shockwave(Location, Radius * 1.3f, Color, Radius * 0.16f, 0.36f);
	Sparks(Location, FVector::UpVector, 80.f, 12, 1500.f * Power, Color);

	switch (Element)
	{
	case ERPGElement::Fire:
		Debris(Location, 9, 1250.f * Power, 34.f, FLinearColor(0.05f, 0.025f, 0.015f));
		// Rolling fireballs climbing out of the blast.
		for (int32 Index = 0; Index < 6; ++Index)
		{
			FRPGFXParticle Flame;
			Flame.Surface = ERPGFXSurface::Glow;
			Flame.Color = Bright(Color, 1.1f);
			Flame.Location = Location;
			Flame.Travel = RPGSpellFXBasic::FlatDirection(60.f * Index + FMath::FRandRange(-20.f, 20.f)) * Radius * 0.65f
				+ FVector(0.f, 0.f, FMath::FRandRange(60.f, 220.f));
			Flame.SizeStart = FVector(Width * 0.3f);
			Flame.SizeEnd = FVector(Width * 0.08f);
			Flame.Lifetime = FMath::FRandRange(0.35f, 0.6f);
			Flame.Ease = 2.5f;
			SpawnShape(Flame);
		}
		break;

	case ERPGElement::Frost:
		Debris(Location, 10, 1100.f * Power, 26.f, FLinearColor(0.45f, 0.8f, 1.f));
		break;

	case ERPGElement::Void:
		Debris(Location, 8, 1300.f * Power, 28.f, FLinearColor(0.02f, 0.005f, 0.04f));
		Shockwave(Location, Radius * 1.9f, Color, Radius * 0.09f, 0.55f, 0.08f);
		break;

	case ERPGElement::Lightning:
		for (int32 Index = 0; Index < 4; ++Index)
		{
			const FVector Outward = RPGSpellFXBasic::FlatDirection(90.f * Index + FMath::FRandRange(-35.f, 35.f));
			Lightning(Location, RPGSpellFXBasic::OnGround(Location + Outward * Radius, 20.f), Color, 5.f);
		}
		break;

	default:
		Shockwave(Location, Radius * 1.7f, Color, Radius * 0.08f, 0.5f, 0.07f);
		Debris(Location, 5, 1000.f * Power, 24.f, FLinearColor(0.08f, 0.06f, 0.1f));
		break;
	}

	Shake(FMath::Clamp(Radius / 260.f, 0.45f, 1.6f) * Power);
}

void ARPGSpellFXManager::BasicFrostNova(const FVector& Location, float Radius, const FLinearColor& Color)
{
	FRPGFXParticle Dome;
	Dome.Surface = ERPGFXSurface::Glow;
	Dome.Color = Bright(Color, 0.9f);
	Dome.Location = Location;
	Dome.SizeStart = FVector(60.f);
	Dome.SizeEnd = FVector(Radius * 2.f, Radius * 2.f, Radius * 0.9f);
	Dome.Lifetime = 0.4f;
	Dome.Ease = 3.f;
	SpawnShape(Dome);

	// Three rings of spikes burst out of the ground, each a little later than the one inside it.
	for (int32 Ring = 0; Ring < 3; ++Ring)
	{
		const int32 Number = 7 + Ring * 4;
		const float RingRadius = Radius * (0.34f + 0.3f * Ring);
		for (int32 Index = 0; Index < Number; ++Index)
		{
			const float Degrees = 360.f * Index / Number + FMath::FRandRange(-9.f, 9.f);
			const FVector Outward = RPGSpellFXBasic::FlatDirection(Degrees);
			const float Height = FMath::FRandRange(85.f, 165.f);

			FRPGFXParticle Spike;
			Spike.Shape = ERPGFXShape::Cone;
			Spike.Surface = ERPGFXSurface::Solid;
			Spike.Color = FLinearColor(0.45f, 0.8f, 1.f);
			Spike.Location = RPGSpellFXBasic::OnGround(Location + Outward * RingRadius, -Height);
			Spike.Travel = FVector(0.f, 0.f, Height * 1.35f);
			Spike.Rotation = FQuat::FindBetweenNormals(FVector::UpVector, (FVector::UpVector + Outward * 0.55f).GetSafeNormal());
			Spike.SizeStart = FVector(Height * 0.3f, Height * 0.3f, Height);
			Spike.SizeEnd = Spike.SizeStart;
			Spike.Lifetime = FMath::FRandRange(0.75f, 1.05f);
			Spike.Delay = 0.05f * Ring;
			Spike.Ease = 9.f;
			Spike.bShrinkLate = true;
			SpawnShape(Spike);
		}
	}

	Shockwave(Location, Radius * 1.1f, Color, 60.f, 0.38f);
	Shockwave(Location, Radius * 1.35f, Color, 26.f, 0.55f, 0.07f);
	Sparks(Location, FVector::UpVector, 88.f, 14, 1500.f, Color);
	FlashLight(Location + FVector(0.f, 0.f, 120.f), Color, 1100.f, 1600.f, 0.5f);
	Shake(1.1f);
}

void ARPGSpellFXManager::BasicFrostShard(const FVector& Location, float Radius, const FLinearColor& Color)
{
	FRPGFXParticle Shard;
	Shard.Shape = ERPGFXShape::Cone;
	Shard.Surface = ERPGFXSurface::Core;
	Shard.Color = Bright(Color, 0.7f);
	Shard.Location = Location + RPGSpellFXBasic::FlatDirection(FMath::FRandRange(0.f, 360.f)) * Radius;
	Shard.Travel = FVector(0.f, 0.f, 50.f);
	Shard.SpinDegreesPerSecond = 240.f;
	Shard.SizeStart = FVector(11.f, 11.f, 26.f);
	Shard.SizeEnd = FVector(1.f);
	Shard.Lifetime = 0.55f;
	SpawnShape(Shard);
}

void ARPGSpellFXManager::BasicLightning(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width)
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
	const int32 Segments = FMath::Clamp(FMath::CeilToInt32(Length / 110.f), 3, 7);
	const float Jitter = FMath::Min(48.f, Length * 0.12f);

	// Two different paths one after the other, which reads as a flicker.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		FVector Previous = Start;
		for (int32 Index = 1; Index <= Segments; ++Index)
		{
			FVector Next = Start + Line * (static_cast<float>(Index) / Segments);
			if (Index < Segments)
			{
				Next += Side * FMath::FRandRange(-Jitter, Jitter) + Up * FMath::FRandRange(-Jitter, Jitter);
			}

			const FVector Step = Next - Previous;
			const float StepLength = static_cast<float>(Step.Size());

			FRPGFXParticle Bolt;
			Bolt.Shape = ERPGFXShape::Cube;
			Bolt.Surface = ERPGFXSurface::Core;
			Bolt.Color = Hot(Color);
			Bolt.Location = (Previous + Next) * 0.5f;
			Bolt.Rotation = RPGSpellFXBasic::AlongX(Step);
			Bolt.SizeStart = FVector(StepLength + Width, Width, Width);
			Bolt.SizeEnd = FVector(StepLength + Width, Width * 0.15f, Width * 0.15f);
			Bolt.Lifetime = 0.11f;
			Bolt.Delay = Pass * 0.09f;
			SpawnShape(Bolt);

			if (Pass == 0)
			{
				Bolt.Surface = ERPGFXSurface::Glow;
				Bolt.Color = Bright(Color, 0.8f);
				Bolt.SizeStart = FVector(StepLength + Width * 2.f, Width * 5.f, Width * 5.f);
				Bolt.SizeEnd = FVector(StepLength, Width * 2.f, Width * 2.f);
				Bolt.Lifetime = 0.26f;
				SpawnShape(Bolt);
			}
			Previous = Next;
		}
	}
}

void ARPGSpellFXManager::BasicBeam(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width, float Lifetime)
{
	const FVector Line = End - Start;
	const float Length = static_cast<float>(Line.Size());
	if (Length < 1.f)
	{
		return;
	}

	FRPGFXParticle Ray;
	Ray.Shape = ERPGFXShape::Cube;
	Ray.Surface = ERPGFXSurface::Core;
	Ray.Color = Hot(Color);
	Ray.Location = (Start + End) * 0.5f;
	Ray.Rotation = RPGSpellFXBasic::AlongX(Line);
	Ray.SizeStart = FVector(Length, Width * 0.5f, Width * 0.5f);
	Ray.SizeEnd = FVector(Length, 1.f, 1.f);
	Ray.Lifetime = Lifetime;
	SpawnShape(Ray);

	Ray.Surface = ERPGFXSurface::Glow;
	Ray.Color = Bright(Color, 1.f);
	Ray.SizeStart = FVector(Length, Width * 1.6f, Width * 1.6f);
	Ray.SizeEnd = FVector(Length, Width, Width);
	Ray.Lifetime = Lifetime * 1.4f;
	SpawnShape(Ray);

	Sparks(End, -Line, 70.f, 5, 900.f, Color);
	FlashLight(End, Color, 260.f, 900.f, Lifetime * 1.5f);
}

void ARPGSpellFXManager::BasicTelegraph(const FVector& Location, float Radius, const FLinearColor& Color, float Lifetime)
{
	FRPGFXParticle Fill;
	Fill.Shape = ERPGFXShape::Cylinder;
	Fill.Surface = ERPGFXSurface::Glow;
	Fill.Color = Bright(Color, 0.22f);
	Fill.Location = RPGSpellFXBasic::OnGround(Location);
	Fill.SizeStart = FVector(10.f, 10.f, 2.f);
	Fill.SizeEnd = FVector(Radius * 2.f, Radius * 2.f, 2.f);
	Fill.Lifetime = Lifetime;
	Fill.bBrighten = true;
	SpawnShape(Fill);

	constexpr int32 Segments = 12;
	const float ArcLength = UE_TWO_PI * Radius / Segments * 0.7f;
	for (int32 Index = 0; Index < Segments; ++Index)
	{
		const float Degrees = 360.f * Index / Segments;
		FRPGFXParticle Dash;
		Dash.Shape = ERPGFXShape::Cube;
		Dash.Surface = ERPGFXSurface::Glow;
		Dash.Color = Bright(Color, 1.f);
		Dash.Location = RPGSpellFXBasic::OnGround(Location + RPGSpellFXBasic::FlatDirection(Degrees) * Radius);
		Dash.Rotation = RPGSpellFXBasic::YawQuat(Degrees);
		Dash.SizeStart = FVector(9.f, ArcLength, 3.f);
		Dash.SizeEnd = Dash.SizeStart;
		Dash.Lifetime = Lifetime;
		Dash.bBrighten = true;
		SpawnShape(Dash);
	}
}

void ARPGSpellFXManager::BasicImplosion(const FVector& Location, float Radius, const FLinearColor& Color, int32 Shards, float Lifetime)
{
	const float Offset = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Index < Shards; ++Index)
	{
		const FVector Outward = RPGSpellFXBasic::FlatDirection(Offset + 360.f * Index / Shards);
		const FVector From = Location + Outward * Radius * FMath::FRandRange(0.75f, 1.f) + FVector(0.f, 0.f, FMath::FRandRange(-40.f, 60.f));

		FRPGFXParticle Streak;
		Streak.Shape = ERPGFXShape::Cube;
		Streak.Surface = ERPGFXSurface::Glow;
		Streak.Color = Bright(Color, 1.5f);
		Streak.bBrighten = true;
		Streak.Location = From;
		Streak.Travel = Location - From;
		Streak.Rotation = RPGSpellFXBasic::AlongX(Location - From);
		Streak.SizeStart = FVector(26.f, 10.f, 10.f);
		Streak.SizeEnd = FVector(90.f, 3.f, 3.f);
		Streak.Lifetime = Lifetime * FMath::FRandRange(0.8f, 1.2f);
		Streak.Ease = 2.4f;
		Streak.bEaseIn = true;
		SpawnShape(Streak);
	}
}
