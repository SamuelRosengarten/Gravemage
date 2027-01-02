#include "Magic/RPGMeleeFX.h"

#include "Core/RPGTerrain.h"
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
	/** Turns the middle of the crescent to the front, in the mirrored half of the sheet. */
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

	/** The last stab of the Guardian: a window of light stands behind the one who is struck, and the ground below answers. */
	void Judgement(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, const FRPGTrailStyle& Style)
	{
		const FVector Point = Center + Direction * Reach * 0.86f;
		FRPGFXSprite Window;
		Window.Sheet = ERPGFXSheet::Runes;
		Window.SetRamps(Style.Second, Style.Second);
		Window.SetFrames(0, 1);
		Window.Location = FVector(Point.X, Point.Y, 118.0) + Direction * 34.0;
		Window.SetSize(95.f, 265.f);
		Window.Ease = 5.f;
		Window.RollSpeed = 55.f;
		Window.Lifetime = 0.46f;
		Window.FadeOut = 0.3f;
		Window.Glow = 1.2f;
		Window.Cover = 0.3f;
		Window.Importance = ERPGFXImportance::Key;
		Field.Spawn(Window);
		FRPGFXSprite Halo = Window;
		Halo.Sheet = ERPGFXSheet::Glow;
		Halo.SetFrames(1, 1);
		Halo.SetSize(320.f, 420.f);
		Halo.RollSpeed = 0.f;
		Halo.Opacity = 0.7f;
		Halo.Cover = 0.f;
		Halo.Lifetime = 0.3f;
		Field.Spawn(Halo);

		const FVector Foot = RPGTerrain::Drop(&Field, FVector(Point.X, Point.Y, 0.0));
		// Twelve short spears fall in from the rim of the window, and it goes out.
		for (int32 Index = 0; Index < 12; ++Index)
		{
			const double Angle = FMath::DegreesToRadians(30.0 * Index);
			const FVector Rim = FVector(FMath::Sin(Angle) * 0.35, FMath::Cos(Angle), FMath::Sin(Angle)) * 120.0;
			FRPGFXSprite Ray;
			Ray.Sheet = ERPGFXSheet::Ember;
			Ray.SetRamps(Style.Second, Style.First);
			Ray.SetFrames(4, 2);
			Ray.Location = Window.Location + Rim;
			Ray.Travel = Rim * 0.9;
			Ray.Heading = Rim;
			Ray.Ease = 2.5f;
			Ray.SizeStart = FVector2f(74.f, 20.f);
			Ray.SizeEnd = FVector2f(34.f, 10.f);
			Ray.Delay = 0.05f;
			Ray.Lifetime = 0.34f;
			Ray.FadeOut = 0.2f;
			Ray.Glow = 1.8f;
			Ray.Cover = 0.3f;
			Field.Spawn(Ray);
		}
		const FRPGFXLook Steel(ERPGElement::Physical);
		RPGFX::Scar(Field, Foot, 240.f, ERPGElement::Physical, Style.Second, 0.9f, 2.6f);
		RPGFX::Crown(Field, Foot, 190.f, 150.f, ERPGFXRamp::Smoke, Style.Second, 0.45f);
		RPGFX::Sparks(Field, Point, Direction + FVector(0.0, 0.0, 0.3), 30.f, 14, 1300.f, Steel);
		Field.FlashLight(FVector(Point.X, Point.Y, 120.0), FLinearColor(6.f, 4.2f, 1.6f), 620.f, 1100.f, 0.42f);
		Field.Shake(0.45f);
	}

	FRPGFXSprite MakeBlade(const FVector& Center, float Reach, const FRPGFXLook& Look)
	{
		FRPGFXSprite Blade;
		Blade.Sheet = ERPGFXSheet::Slash;
		Paint(Blade, Look);
		Blade.Location = FVector(Center.X, Center.Y, BladeHeight);
		Blade.SetSize(Reach * PicturePerReach);
		Blade.bFlat = true;
		Blade.Lifetime = 0.f;
		Blade.Glow = 1.6f;
		Blade.Cover = 0.5f;
		Blade.Importance = ERPGFXImportance::Key;
		return Blade;
	}
}

FRPGTrailStyle RPGMeleeFX::MakeStyle(const FRPGFXLook& Look, ERPGWeaponFamily Family, ERPGBlowWeight Weight)
{
	const int32 Heaviness = FMath::Clamp(static_cast<int32>(Weight), 0, 3);
	constexpr float Lives[] = { 0.16f, 0.22f, 0.26f, 0.32f };
	constexpr float Glows[] = { 1.1f, 1.15f, 1.25f, 1.4f };

	FRPGTrailStyle Style;
	Style.First = Look.First();
	Style.Second = Look.Other();
	Style.Life = Lives[Heaviness];
	Style.Glow = Glows[Heaviness];
	Style.Weight = Weight;
	Style.Light = Look.LightColor();
	if (Look.Element == ERPGElement::Physical)
	{
		// Wet greatswords, gilded shields, and daggers of cold, bare steel.
		const ERPGFXRamp Strands = Family == ERPGWeaponFamily::SwordShield ? ERPGFXRamp::Gold : Family == ERPGWeaponFamily::Dagger ? ERPGFXRamp::White : ERPGFXRamp::Blood;
		Style.First = Family == ERPGWeaponFamily::Dagger ? ERPGFXRamp::White : ERPGFXRamp::Physical;
		Style.Second = Look.IsFused() ? Look.Other() : Strands;
	}
	Style.Tint = Look.Tint;
	Style.Width = Family == ERPGWeaponFamily::Greatsword ? 0.6f : Family == ERPGWeaponFamily::Dagger ? 0.8f : 0.6f;
	return Style;
}

void RPGMeleeFX::Blow(UWorld* World, ERPGBlowKind Kind, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGTrailStyle& Style)
{
	ARPGFXField* Field = RPGMeleeFXParts::FindField(World);
	if (!Field)
	{
		return;
	}
	switch (Kind)
	{
	case ERPGBlowKind::Stab:
		RPGFX::Thrust(*Field, Center + Direction * 35.f, Center + Direction * Reach * 1.05f, Style.Weight == ERPGBlowWeight::Finisher ? 42.f : 30.f, Style, 0.05f);
		if (Style.Weight == ERPGBlowWeight::Finisher)
		{
			RPGMeleeFXParts::Judgement(*Field, Center, Direction, Reach, Style);
		}
		break;
	case ERPGBlowKind::Bash:
		RPGFX::Bash(*Field, Center, Direction, Reach, Style);
		break;
	case ERPGBlowKind::Slam:
		RPGFX::Chop(*Field, Center, Direction, Reach, Style, 0.07f);
		break;
	case ERPGBlowKind::Spin:
		RPGFX::Arc(*Field, Center, Direction, Reach, 350.f, bBackhand, 0.f, Style, 0.12f);
		break;
	default:
		RPGFX::Arc(*Field, Center, Direction, Reach * 0.92f, FMath::Clamp(Arc, 50.f, 300.f), bBackhand, 0.14f, Style, 0.055f);
		break;
	}
}

void RPGMeleeFX::Crescent(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGTrailStyle& Style)
{
	if (ARPGFXField* Field = RPGMeleeFXParts::FindField(World))
	{
		RPGFX::Arc(*Field, Center, Direction, Reach, FMath::Clamp(Arc, 50.f, 360.f), bBackhand, 0.16f, Style, 0.05f);
	}
}

void RPGMeleeFX::Thread(UWorld* World, const FVector& Start, const FVector& End, const FRPGFXLook& Look, bool bRope)
{
	ARPGFXField* Field = RPGMeleeFXParts::FindField(World);
	if (!Field)
	{
		return;
	}
	FRPGTrailStyle Style;
	Style.First = bRope ? ERPGFXRamp::Bark : ERPGFXRamp::White;
	Style.Second = bRope ? ERPGFXRamp::Bark : Look.Other();
	Style.Life = bRope ? 0.5f : 0.4f;
	Style.Width = 1.f;
	Style.Glow = bRope ? 1.1f : 1.3f;
	Style.Cover = bRope ? 0.95f : 0.5f;
	RPGFX::Line(*Field, Start, End, bRope ? 22.f : 13.f, Style);
	RPGFX::Smoke(*Field, FVector(End.X, End.Y, 20.f), 40.f, 2, ERPGFXRamp::Smoke, 0.4f);
}

void RPGMeleeFX::Cross(UWorld* World, const FVector& Location, const FVector& Way, const FRPGFXLook& Look)
{
	if (ARPGFXField* Field = RPGMeleeFXParts::FindField(World))
	{
		FRPGTrailStyle Style = MakeStyle(Look, ERPGWeaponFamily::Dagger, ERPGBlowWeight::Finisher);
		if (Look.Element == ERPGElement::Physical)
		{
			Style.First = Style.Second = ERPGFXRamp::Blood;
		}
		RPGFX::Cross(*Field, Location, Way, 190.f, Style);
	}
}

void RPGMeleeFX::Stitches(UWorld* World, const FVector& Start, const FVector& End, const FRPGFXLook& Look)
{
	ARPGFXField* Field = RPGMeleeFXParts::FindField(World);
	const FVector Way = End - Start;
	const int32 Number = FMath::Clamp(FMath::FloorToInt32(Way.Size2D() / 65.0), 0, 10);
	for (int32 Index = 1; Field && Index <= Number; ++Index)
	{
		const FVector Spot = Start + Way * (static_cast<double>(Index) / (Number + 1));
		FRPGFXSprite Hole;
		Hole.Sheet = ERPGFXSheet::Impact;
		RPGMeleeFXParts::Paint(Hole, Look);
		Hole.SetFrames(8, 8);
		Hole.Location = FVector(Spot.X, Spot.Y, RPGMeleeFXParts::BladeHeight);
		Hole.SetSize(46.f);
		Hole.Lifetime = 0.16f;
		Hole.Delay = 0.1f + 0.025f * Index;
		Hole.Glow = 1.4f;
		Hole.Pull = 30.f;
		Field->Spawn(Hole);
	}
}

void RPGMeleeFX::Wake(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, ERPGElement Element)
{
	ARPGFXField* Field = RPGMeleeFXParts::FindField(World);
	if (!Field)
	{
		return;
	}
	TArray<FVector, TInlineAllocator<12>> Places;
	const int32 Number = FMath::Clamp(FMath::RoundToInt32(Arc > 0.f ? Arc / 24.f : Reach / 70.f), 2, 12);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const double Share = (Index + 0.5) / Number;
		Places.Add(Arc > 0.f ? Center + Direction.RotateAngleAxis((Share - 0.5) * Arc, FVector::UpVector) * Reach * FMath::FRandRange(0.6f, 0.9f)
			: Center + Direction * Reach * Share);
	}
	RPGFX::Wake(*Field, Places, Element);
}

void RPGMeleeFX::Split(UWorld* World, const FVector& Start, const FVector& Direction, float Length, float Width, const FRPGFXLook& Look)
{
	if (ARPGFXField* Field = RPGMeleeFXParts::FindField(World))
	{
		RPGFX::Split(*Field, Start, Direction, Length, Width, Look);
		Field->Shake(0.6f);
	}
}

void RPGMeleeFX::Streak(UWorld* World, const FVector& Start, const FVector& End, float Width, const FRPGFXLook& Look, ERPGBlowWeight Weight)
{
	using namespace RPGMeleeFXParts;

	if (ARPGFXField* Field = FindField(World))
	{
		if (Weight == ERPGBlowWeight::Finisher && Field->HasSheet(ERPGFXSheet::Lance))
		{
			FRPGTrailStyle Style = MakeStyle(Look, ERPGWeaponFamily::Dagger, Weight);
			if (Look.Element == ERPGElement::Physical)
			{
				Style.Second = ERPGFXRamp::Blood;
			}
			RPGFX::Slit(*Field, Start, End, FMath::Clamp(Width, 40.f, 90.f), Style);
		}
		else
		{
			RPGFX::Thrust(*Field, Start, End, FMath::Clamp(Width * 0.45f, 14.f, 40.f), MakeStyle(Look, ERPGWeaponFamily::Dagger, ERPGBlowWeight::Heavy), 0.07f);
		}
		RPGFX::Smoke(*Field, FVector(Start.X, Start.Y, 18.f), Width, 3, ERPGFXRamp::Smoke, 0.45f);
	}
}

void RPGMeleeFX::Impact(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Power, bool bErupts)
{
	using namespace RPGMeleeFXParts;

	const FVector Foot = RPGTerrain::Drop(World, FVector(Ground.X, Ground.Y, 0.0));
	if (ARPGFXField* Field = FindField(World))
	{
		RPGFX::Smoke(*Field, Foot + FVector(0.f, 0.f, 22.f), Radius * 0.8f, 7, ERPGFXRamp::Smoke, 0.6f);
		RPGFX::Debris(*Field, Foot, FMath::RoundToInt32(9.f * Power), 1150.f, 22.f, ERPGFXRamp::Rock);
		RPGFX::Shockwave(*Field, Foot, Radius, Look, 0.32f);
		const ERPGFXRamp Hot = Look.Element == ERPGElement::Physical ? ERPGFXRamp::Gold : Look.First();
		RPGFX::Scar(*Field, Foot, Radius * 2.f, ERPGElement::Physical, Hot, 1.f, 3.f);
		RPGFX::Crown(*Field, Foot, Radius * 2.2f, Radius * 1.5f * FMath::Clamp(Power, 0.7f, 1.3f), ERPGFXRamp::Rock, Hot, 0.5f);
		FRPGFXSprite Star;
		Star.Sheet = ERPGFXSheet::Impact;
		Star.SetRamps(Hot, Hot);
		Star.SetFrames(8, 8);
		Star.Location = Foot + FVector(0.f, 0.f, 32.f);
		Star.SizeStart = Star.SizeEnd = FVector2f(Radius * 2.3f, Radius * 1.3f);
		Star.Lifetime = 0.22f;
		Star.Glow = 1.3f;
		Star.Cover = 0.5f;
		Star.Pull = 30.f;
		Star.Importance = ERPGFXImportance::Key;
		Field->Spawn(Star);
		RPGFX::Sparks(*Field, Foot + FVector(0.f, 0.f, 15.f), FVector::UpVector, 62.f, FMath::RoundToInt32(12.f * Power), 1150.f,
			Look.Element == ERPGElement::Physical ? FRPGFXLook(ERPGElement::Fire) : Look);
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
		// A standing wall of light with open gaps, or it would hide the one who holds it.
		const bool bWall = Field->HasSheet(ERPGFXSheet::Lance);
		FRPGFXSprite Fresh = MakeBlade(Center, 105.f, Look);
		if (bWall)
		{
			Fresh.Sheet = ERPGFXSheet::Lance;
			Fresh.SetFrames(9, 1);
			Fresh.Pivot = FVector2f(-0.5f, 0.f);
			Fresh.bFlat = false;
			Fresh.bStretched = true;
			Fresh.SetSize(250.f);
			if (Look.Element == ERPGElement::Physical)
			{
				Fresh.SetRamps(ERPGFXRamp::Gold, Look.IsFused() ? Look.Other() : ERPGFXRamp::Gold);
			}
			Fresh.FadeIn = 0.08f;
		}
		else
		{
			Fresh.SetFrames(10, 1);
			Fresh.Roll = BackhandRoll;
		}
		Handle = Field->Spawn(Fresh);
		Arc = Field->Find(Handle);
	}
	if (Arc)
	{
		Arc->Location = FVector(Center.X, Center.Y, BladeHeight) - Direction * 12.0;
		Arc->Heading = Direction;
		Arc->Side = Direction ^ FVector::UpVector;
		// A blow pushes it outwards and lets it burn up.
		Arc->SetSize((Arc->bFlat ? 231.f : 250.f) * (1.f + 0.16f * Strength));
		Arc->Glow = 0.8f + 1.3f * Strength;
		Arc->Opacity = 0.5f + 0.45f * Strength;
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
