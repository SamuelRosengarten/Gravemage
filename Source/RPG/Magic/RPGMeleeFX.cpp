#include "Magic/RPGMeleeFX.h"

#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGSpellFXManager.h"

namespace RPGMeleeFXParts
{
	/** Height of a belt over the ground. */
	constexpr float BladeHeight = 62.f;
	/** The edge of the crescent lies at 0.9 of half the picture, see slash() in Tools/FX/make_textures.py. */
	constexpr float PicturePerReach = 2.2f;
	/** Turns the middle of the crescent to the front. The second half of the sheet is mirrored. */
	constexpr float ForehandRoll = 43.f;
	constexpr float BackhandRoll = 137.f;

	ARPGFXField* FindField(const UWorld* World)
	{
		ARPGFXField* Field = World ? ARPGFXField::Get(World) : nullptr;
		return Field && Field->HasArt() ? Field : nullptr;
	}

	/** Plain steel has blood on its edge. Everything else shows its elements. */
	void Paint(FRPGFXSprite& Sprite, const FRPGFXLook& Look)
	{
		Sprite.SetLook(Look);
		if (Look.Element == ERPGElement::Physical)
		{
			Sprite.SetRamps(ERPGFXRamp::Physical, Look.IsFused() ? Look.Other() : ERPGFXRamp::Blood);
		}
	}

	FRPGFXSprite MakeBlade(const FVector& Center, float Reach, const FRPGFXLook& Look, bool bBackhand, float Lifetime)
	{
		FRPGFXSprite Blade;
		Blade.Sheet = ERPGFXSheet::Slash;
		Paint(Blade, Look);
		Blade.Location = FVector(Center.X, Center.Y, BladeHeight);
		Blade.SetSize(Reach * PicturePerReach * 0.94f, Reach * PicturePerReach * 1.04f);
		Blade.Ease = 2.f;
		Blade.SetFrames(bBackhand ? 8 : 0, 8);
		Blade.bFlat = true;
		Blade.Lifetime = Lifetime;
		Blade.Glow = 1.6f;
		Blade.Cover = 0.5f;
		Blade.Importance = ERPGFXImportance::Key;
		return Blade;
	}
}

void RPGMeleeFX::Crescent(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, const FRPGFXLook& Look, bool bBackhand, float Power)
{
	using namespace RPGMeleeFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	FRPGFXSprite Blade = MakeBlade(Center, Reach, Look, bBackhand, 0.24f + 0.06f * Power);
	Blade.Heading = Direction;
	Blade.Roll = bBackhand ? BackhandRoll : ForehandRoll;
	Field->Spawn(Blade);
	if (Power > 1.2f || Look.IsFused())
	{
		// A second edge behind the first one, for heavy blows and in the other element.
		FRPGFXSprite Echo = Blade;
		if (Look.IsFused())
		{
			Echo.SetRamps(Look.Other(), Look.Other());
		}
		Echo.SetSize(Reach * PicturePerReach * 0.72f, Reach * PicturePerReach * 0.84f);
		Echo.Location.Z -= 14.f;
		Echo.Delay = 0.04f;
		Echo.Opacity = 0.75f;
		Field->Spawn(Echo);
	}
	const FVector Front = Center + Direction * Reach * 0.7f;
	RPGFX::Sparks(*Field, FVector(Front.X, Front.Y, BladeHeight), Direction.RotateAngleAxis(bBackhand ? -60.f : 60.f, FVector::UpVector), 35.f,
		FMath::RoundToInt32(4.f * Power), 700.f, Look);
}

void RPGMeleeFX::Circle(UWorld* World, const FVector& Center, float Reach, const FRPGFXLook& Look, float Degrees)
{
	using namespace RPGMeleeFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	for (int32 Half = 0; Half < 2; ++Half)
	{
		FRPGFXSprite Blade = MakeBlade(Center, Reach, Look, false, 0.26f);
		Blade.Heading = FRotator(0.f, Degrees + 180.f * Half, 0.f).Vector();
		Blade.Roll = ForehandRoll;
		Blade.RollSpeed = 500.f;
		Field->Spawn(Blade);
	}
}

void RPGMeleeFX::Streak(UWorld* World, const FVector& Start, const FVector& End, float Width, const FRPGFXLook& Look)
{
	using namespace RPGMeleeFXParts;

	const FVector From(Start.X, Start.Y, BladeHeight);
	const FVector To(End.X, End.Y, BladeHeight);
	if (FVector::DistSquared2D(From, To) < 1.0)
	{
		return;
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
	{
		FX->Beam(From, To, Look, FMath::Clamp(Width * 0.3f, 10.f, 40.f), 0.2f);
	}
	if (ARPGFXField* Field = FindField(World))
	{
		RPGFX::Smoke(*Field, FVector(Start.X, Start.Y, 18.f), Width, 3, ERPGFXRamp::Smoke, 0.45f);
	}
}

void RPGMeleeFX::Impact(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Power, bool bErupts)
{
	using namespace RPGMeleeFXParts;

	const FVector Foot(Ground.X, Ground.Y, 0.0);
	if (ARPGFXField* Field = FindField(World))
	{
		RPGFX::Smoke(*Field, Foot + FVector(0.f, 0.f, 22.f), Radius * 0.8f, 7, ERPGFXRamp::Smoke, 0.6f);
		RPGFX::Debris(*Field, Foot, FMath::RoundToInt32(9.f * Power), 1150.f, 22.f, ERPGFXRamp::Rock);
		RPGFX::Shockwave(*Field, Foot, Radius, Look, 0.32f);
		RPGFX::Aftermath(*Field, Foot, Radius * 1.7f, Look, 2.4f);
	}
	if (bErupts)
	{
		RPGWandFX::Eruption(World, Foot, Radius * 0.7f, Look, 0.f);
	}
}

void RPGMeleeFX::HoldGuard(UWorld* World, FRPGFXHandle& Handle, const FVector& Center, const FVector& Direction, const FRPGFXLook& Look, float Strength)
{
	using namespace RPGMeleeFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	FRPGFXSprite* Arc = Field->Find(Handle);
	if (!Arc)
	{
		FRPGFXSprite Fresh = MakeBlade(Center, 105.f, Look, false, 0.f);
		Fresh.SetFrames(3, 1);
		Fresh.Roll = ForehandRoll;
		Fresh.Importance = ERPGFXImportance::Key;
		Handle = Field->Spawn(Fresh);
		Arc = Field->Find(Handle);
	}
	if (Arc)
	{
		Arc->Location = FVector(Center.X, Center.Y, BladeHeight);
		Arc->Heading = Direction;
		Arc->Glow = 0.9f + 1.6f * Strength;
		Arc->Opacity = 0.55f + 0.4f * Strength;
	}
}

void RPGMeleeFX::EndGuard(UWorld* World, FRPGFXHandle& Handle)
{
	if (ARPGFXField* Field = RPGMeleeFXParts::FindField(World))
	{
		Field->Release(Handle, 0.12f);
	}
	Handle = FRPGFXHandle();
}

void RPGMeleeFX::Block(UWorld* World, const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, bool bParry)
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World);
	if (!FX)
	{
		return;
	}
	const FLinearColor Color = bParry ? FLinearColor(5.f, 4.f, 2.4f) : Look.LightColor();
	FX->Sparks(Location, Direction, 45.f, bParry ? 16 : 7, bParry ? 1300.f : 800.f, Color);
	FX->FlashLight(Location, Color, bParry ? 520.f : 180.f, 700.f, 0.18f);
	if (bParry)
	{
		FX->Shockwave(Location, 240.f, Color, 26.f, 0.28f);
	}
	FX->Shake(bParry ? 0.5f : 0.2f);
}

void RPGMeleeFX::SmokePuff(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, int32 Number)
{
	using namespace RPGMeleeFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	const ERPGFXRamp Ramp = Look.Element == ERPGElement::Physical ? ERPGFXRamp::Smoke : Look.First();
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const FVector2D Offset = FMath::RandPointInCircle(Radius * 0.75f);
		RPGFX::Smoke(*Field, FVector(Ground.X + Offset.X, Ground.Y + Offset.Y, 45.f), Radius * 0.42f, 2, Index % 3 == 0 && Look.IsFused() ? Look.Other() : Ramp, 0.6f);
	}
}
