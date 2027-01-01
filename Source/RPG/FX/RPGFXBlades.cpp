#include "FX/RPGFXBlades.h"

#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"

namespace RPGFXBladeParts
{
	/** Longest piece of a trail, in cm at the tip and in degrees. */
	constexpr double PieceLength = 24.0;
	constexpr double PieceDegrees = 9.0;
	constexpr int32 MaxPieces = 14;
	/** Sine of the angle between the blade and its way, below which it is a thrust. */
	constexpr double LeastAcross = 0.28;
	constexpr float BladeHeight = 62.f;

	/** One quad: its bright edge runs from TipA to TipB, its body hangs towards the hilt. */
	void Piece(ARPGFXField& Field, const FVector& HiltA, const FVector& TipA, const FVector& HiltB, const FVector& TipB, const FRPGTrailStyle& Style,
		float Delay, float Height)
	{
		const FVector Way = TipB - TipA;
		const FVector Blade = ((TipA - HiltA) + (TipB - HiltB)) * 0.5;
		const double Length = Way.Size();
		const double BladeLength = Blade.Size();
		if (Length < 0.5 || BladeLength < 3.0)
		{
			return;
		}
		const double Across = (Way ^ Blade).Size() / (Length * BladeLength);
		if (Across < LeastAcross)
		{
			return;
		}
		const bool bOwnArt = Field.HasSheet(ERPGFXSheet::Edge);
		FRPGFXSprite Sprite;
		Sprite.Sheet = bOwnArt ? ERPGFXSheet::Edge : ERPGFXSheet::Beam;
		Sprite.SetRamps(Style.First, Style.Second);
		Sprite.Tint = Style.Tint;
		Sprite.Location = (TipA + TipB) * 0.5;
		Sprite.Heading = Way;
		Sprite.Side = Blade;
		Sprite.bStretched = true;
		Sprite.Pivot = FVector2f(0.f, -0.5f);
		const float Width = static_cast<float>(Length) * 1.02f + 0.4f;
		const float Tall = static_cast<float>(BladeLength * Across) * Style.Width * Height * (bOwnArt ? 1.f : 0.6f);
		Sprite.SizeStart = FVector2f(Width, Tall);
		Sprite.SizeEnd = FVector2f(Width, Tall * 0.3f);
		Sprite.SetFrames(0, bOwnArt ? 16 : 1);
		Sprite.Lifetime = Style.Life;
		Sprite.Delay = Delay;
		Sprite.FadeOut = Style.Life * 0.35f;
		Sprite.Glow = Style.Glow;
		Sprite.Cover = Style.Cover;
		Sprite.Opacity = Style.Opacity;
		Sprite.Pull = 20.f;
		Sprite.Importance = ERPGFXImportance::Key;
		Field.Spawn(Sprite);
	}

	/** One picture of a whole cut. Top is where the cut begins, or where it ends when bFlipped. */
	void Crescent(ARPGFXField& Field, const FVector& Middle, const FVector& Ahead, const FVector& Top, bool bFlipped, bool bWhirl, float Reach, float Wide,
		const FRPGTrailStyle& Style)
	{
		/** The rim of the crescent lies at this share of half the picture, see slash() in Tools/FX/make_textures.py. */
		constexpr float Rim = 0.9f;
		const float Size = Reach * 2.f / Rim;
		FRPGFXSprite Moon;
		Moon.Sheet = ERPGFXSheet::Slash;
		Moon.SetRamps(Style.First, Style.Second);
		Moon.Tint = Style.Tint;
		Moon.Location = Middle;
		Moon.Heading = Ahead;
		Moon.Side = Top;
		Moon.bStretched = true;
		Moon.bFlipped = bFlipped;
		Moon.SizeStart = FVector2f(Size, Size * Wide);
		Moon.SizeEnd = Moon.SizeStart * 1.05f;
		Moon.SetFrames(bWhirl ? 8 : 0, 8);
		Moon.Lifetime = Style.Life * 1.45f;
		Moon.Glow = Style.Glow;
		Moon.Cover = Style.Cover;
		Moon.Opacity = Style.Opacity;
		Moon.Importance = ERPGFXImportance::Key;

		// The echo is the second colour alone. It hangs behind the first and goes last, thin enough to look through.
		FRPGFXSprite Echo = Moon;
		Echo.SetRamps(Style.Second, Style.Second);
		Echo.SetFrames((bWhirl ? 8 : 0) + 2, 6);
		Echo.SizeStart = Moon.SizeStart * 1.03f;
		Echo.SizeEnd = Moon.SizeStart * 1.14f;
		Echo.Delay = Moon.Lifetime * 0.3f;
		Echo.Lifetime = Style.Life * 2.2f;
		Echo.FadeOut = Echo.Lifetime * 0.7f;
		Echo.Glow = Style.Glow * 0.6f;
		Echo.Opacity = Style.Opacity * 0.5f;
		Echo.Cover = 0.4f;
		Echo.Importance = ERPGFXImportance::Normal;
		Field.Spawn(Echo);
		Field.Spawn(Moon);
	}

	/** The light of a blow. Light ones throw no shadows, see ARPGFXField::StartLight. */
	void Shine(ARPGFXField& Field, const FVector& Location, const FRPGTrailStyle& Style)
	{
		constexpr float Candelas[] = { 50.f, 130.f, 230.f, 420.f };
		const int32 Weight = FMath::Clamp(static_cast<int32>(Style.Weight), 0, 3);
		Field.FlashLight(Location, Style.Light, Candelas[Weight], 520.f + 130.f * Weight, 0.16f + 0.04f * Weight);
	}

	FVector AtBladeHeight(const FVector& Point)
	{
		return FVector(Point.X, Point.Y, BladeHeight);
	}
}

void RPGFX::TrailStep(ARPGFXField& Field, const FVector& HiltA, const FVector& TipA, const FVector& HiltB, const FVector& TipB, const FRPGTrailStyle& Style)
{
	using namespace RPGFXBladeParts;

	const FVector BladeA = TipA - HiltA;
	const FVector BladeB = TipB - HiltB;
	const FVector From = BladeA.GetSafeNormal();
	const FVector To = BladeB.GetSafeNormal();
	if (From.IsNearlyZero() || To.IsNearlyZero())
	{
		return;
	}
	const double Degrees = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(From | To, -1.0, 1.0)));
	const int32 Pieces = FMath::Clamp(FMath::CeilToInt32(FMath::Max(FVector::Dist(TipA, TipB) / PieceLength, Degrees / PieceDegrees)), 1, MaxPieces);
	// Between two frames the blade turns, so its tip goes round and not straight.
	const FQuat Turn = FQuat::FindBetweenNormals(From, To);
	FVector Hilt = HiltA;
	FVector Tip = TipA;
	for (int32 Index = 1; Index <= Pieces; ++Index)
	{
		const double Share = static_cast<double>(Index) / Pieces;
		const FVector NextHilt = FMath::Lerp(HiltA, HiltB, Share);
		const FVector NextTip = NextHilt + FQuat::Slerp(FQuat::Identity, Turn, Share).RotateVector(From) * FMath::Lerp(BladeA.Size(), BladeB.Size(), Share);
		Piece(Field, Hilt, Tip, NextHilt, NextTip, Style, 0.f, 1.f);
		Hilt = NextHilt;
		Tip = NextTip;
	}
}

void RPGFX::Arc(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, float Degrees, bool bBackhand, float Tilt,
	const FRPGTrailStyle& Style, float Sweep)
{
	using namespace RPGFXBladeParts;

	const bool bWhirl = Degrees >= 300.f;
	const double Side = bBackhand ? -1.0 : 1.0;
	// The side where the cut begins, lifted by the tilt. The top of the picture, or its bottom in a backhand.
	const FVector Left = Direction ^ FVector::UpVector;
	const FVector Top = (Left + FVector::UpVector * (bWhirl ? 0.0 : Tilt * Side)).GetSafeNormal();
	const FVector Middle = AtBladeHeight(Center);
	Crescent(Field, Middle, Direction, Top, bBackhand, bWhirl, Reach, bWhirl ? 1.f : FMath::Clamp(Degrees / 165.f, 0.72f, 1.14f), Style);

	// Sparks leave the rim where the blade is, on the way of the blade.
	const int32 Weight = static_cast<int32>(Style.Weight);
	const int32 Number = 4 + 4 * Weight + (bWhirl ? 6 : 0);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const double Share = (Index + FMath::FRand()) / Number;
		const FVector Out = Direction.RotateAngleAxis((Share - 0.5) * Degrees * Side, FVector::UpVector);
		const FVector Along = Out.RotateAngleAxis(78.0 * Side, FVector::UpVector);
		FRPGFXSprite Spark;
		Spark.Sheet = ERPGFXSheet::Ember;
		Spark.SetRamps(Style.First, Style.Second);
		Spark.Tint = Style.Tint;
		Spark.SetFrames(4, 4);
		Spark.Location = Middle + Out * Reach * FMath::FRandRange(0.82f, 0.98f) + FVector(0.0, 0.0, (0.5 - Share) * Tilt * Reach);
		Spark.Velocity = Along * FMath::FRandRange(180.f, 520.f) + FVector(0.f, 0.f, FMath::FRandRange(0.f, 130.f));
		Spark.Heading = Spark.Velocity;
		Spark.Gravity = 700.f;
		Spark.SetSize(FMath::FRandRange(20.f, 42.f), 12.f);
		Spark.Delay = Sweep * static_cast<float>(Share);
		Spark.Lifetime = FMath::FRandRange(0.22f, 0.5f);
		Spark.Glow = 1.7f;
		Spark.Cover = 0.3f;
		Spark.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Spark);
	}
	Shine(Field, Middle + Direction * (bWhirl ? 0.0 : Reach * 0.55) + FVector(0.0, 0.0, 25.0), Style);
}

void RPGFX::Chop(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, const FRPGTrailStyle& Style, float Sweep)
{
	using namespace RPGFXBladeParts;

	// The same moon, standing on its edge: from behind the head down to the ground.
	const double Angle = FMath::DegreesToRadians(56.0);
	const FVector Ahead = Direction * FMath::Cos(Angle) + FVector::UpVector * FMath::Sin(Angle);
	const FVector Top = FVector::UpVector * FMath::Cos(Angle) - Direction * FMath::Sin(Angle);
	Crescent(Field, FVector(Center.X, Center.Y, 70.0), Ahead, Top, false, false, Reach, 1.f, Style);
	Shine(Field, FVector(Center.X, Center.Y, 120.0) + Direction * Reach * 0.6, Style);
}

void RPGFX::Thrust(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style, float Sweep)
{
	using namespace RPGFXBladeParts;

	const FVector From = AtBladeHeight(Start);
	const FVector Line = AtBladeHeight(End) - From;
	const double Length = Line.Size();
	if (Length < 10.0)
	{
		return;
	}
	if (Field.HasSheet(ERPGFXSheet::Lance))
	{
		FRPGFXSprite Spear;
		Spear.Sheet = ERPGFXSheet::Lance;
		Spear.SetRamps(Style.First, Style.Second);
		Spear.Tint = Style.Tint;
		Spear.Location = From + Line * 0.5;
		Spear.Travel = Line * 0.05;
		Spear.Heading = Line;
		Spear.bStretched = true;
		const float Long = static_cast<float>(Length) * 1.06f;
		Spear.SizeStart = FVector2f(Long, Width * 4.4f);
		Spear.SizeEnd = FVector2f(Long, Width * 3.4f);
		Spear.SetFrames(0, 4);
		Spear.Lifetime = Style.Life * 1.3f;
		Spear.Glow = Style.Glow;
		Spear.Cover = Style.Cover;
		Spear.Opacity = Style.Opacity;
		Spear.Pull = 30.f;
		Spear.Importance = ERPGFXImportance::Key;
		FRPGFXSprite Echo = Spear;
		Echo.SetRamps(Style.Second, Style.Second);
		Echo.SetFrames(1, 3);
		Echo.Delay = Style.Life * 0.5f;
		Echo.Lifetime = Style.Life * 1.8f;
		Echo.FadeOut = Echo.Lifetime * 0.7f;
		Echo.Glow = Style.Glow * 0.6f;
		Echo.Opacity = Style.Opacity * 0.5f;
		Echo.Cover = 0.35f;
		Echo.Importance = ERPGFXImportance::Normal;
		Field.Spawn(Echo);
		Field.Spawn(Spear);
		return;
	}
	const FVector Side = (FVector::UpVector ^ Line).GetSafeNormal();
	const int32 Pieces = FMath::Clamp(FMath::CeilToInt32(Length / 34.0), 3, 18);
	const auto GetWidth = [Width](double Share)
	{
		// Opens quickly and comes to a long point.
		return Width * 0.5 * FMath::Min(1.0, Share / 0.22 + 0.12) * FMath::Pow(1.0 - Share, 0.8) + 3.0;
	};
	for (int32 Index = 0; Index < Pieces; ++Index)
	{
		const double Share = static_cast<double>(Index) / Pieces;
		const double Next = static_cast<double>(Index + 1) / Pieces;
		const FVector A = From + Line * Share;
		const FVector B = From + Line * Next;
		// Two halves that share the bright line in the middle.
		for (const double Half : { -1.0, 1.0 })
		{
			Piece(Field, A + Side * (Half * GetWidth(Share)), A, B + Side * (Half * GetWidth(Next)), B, Style, Sweep * static_cast<float>(Share), 1.f);
		}
	}
}

void RPGFX::Slit(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style)
{
	using namespace RPGFXBladeParts;

	const FVector From = AtBladeHeight(Start) + FVector(0.0, 0.0, 22.0);
	const FVector Line = AtBladeHeight(End) + FVector(0.0, 0.0, 22.0) - From;
	const double Length = Line.Size();
	if (Length < 10.0)
	{
		return;
	}
	const FVector Way = Line / Length;
	FRPGFXSprite Cut;
	Cut.Sheet = ERPGFXSheet::Lance;
	Cut.SetRamps(Style.First, Style.Second);
	Cut.Location = From + Line * 0.5;
	Cut.Heading = Line;
	Cut.bStretched = true;
	const float Long = static_cast<float>(Length) * 1.1f;
	Cut.SizeStart = FVector2f(Long, Width * 2.6f);
	Cut.SizeEnd = FVector2f(Long, Width * 2.f);
	Cut.SetFrames(4, 4);
	Cut.Lifetime = 0.34f;
	Cut.Glow = Style.Glow;
	Cut.Cover = 0.95f;
	Cut.Pull = 40.f;
	Cut.Importance = ERPGFXImportance::Key;
	Field.Spawn(Cut);

	// Then the air falls shut, and every cut that nobody saw opens at once.
	constexpr int32 Number = 9;
	const FVector Across = (FVector::UpVector ^ Way).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, FVector::RightVector);
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const double Share = 0.1 + 0.8 * (Index + 0.5) / Number;
		const FVector Slant = (Way * FMath::FRandRange(0.25f, 0.9f) + Across * (Index % 2 == 0 ? 1.0 : -1.0) + FVector(0.0, 0.0, FMath::FRandRange(-0.5f, 0.7f))).GetSafeNormal();
		FRPGFXSprite Small = Cut;
		Small.Location = From + Line * Share + FVector(0.0, 0.0, FMath::FRandRange(-18.f, 26.f));
		Small.Heading = Slant;
		Small.SetFrames(0, 4);
		const float Size = Width * FMath::FRandRange(1.5f, 2.5f);
		Small.SizeStart = FVector2f(Size, Width * 0.75f);
		Small.SizeEnd = FVector2f(Size * 1.25f, Width * 0.4f);
		Small.Delay = 0.17f + 0.018f * Index;
		Small.Lifetime = 0.2f;
		Small.Cover = 0.8f;
		Field.Spawn(Small);

		FRPGFXSprite Smear = Small;
		Smear.Sheet = ERPGFXSheet::Smoke;
		Smear.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
		Smear.bStretched = false;
		Smear.Heading = FVector::ZeroVector;
		Smear.Roll = FMath::FRandRange(0.f, 360.f);
		Smear.SetFrames(2, 14);
		Smear.SetSize(Width * 0.5f, Width * 1.2f);
		Smear.Delay = 0.015f * Index;
		Smear.Lifetime = 0.5f;
		Smear.FadeOut = 0.4f;
		Smear.Opacity = 0.5f;
		Smear.Glow = 0.5f;
		Smear.Importance = ERPGFXImportance::Dust;
		Field.Spawn(Smear);
	}
	Field.FlashLight(From + Line * 0.5 + FVector(0.0, 0.0, 30.0), Style.Light, 260.f, 700.f, 0.22f);
	Field.FlashLight(From + Line + FVector(0.0, 0.0, 30.0), Style.Light, 340.f, 700.f, 0.42f);
}

void RPGFX::Bash(ARPGFXField& Field, const FVector& Center, const FVector& Direction, float Reach, const FRPGTrailStyle& Style)
{
	using namespace RPGFXBladeParts;

	const FVector Foot = Center + Direction * Reach * 0.55f;
	if (Field.HasSheet(ERPGFXSheet::Lance))
	{
		// A wall of force that is pushed ahead. The one who strikes stands at the left edge of the picture.
		FRPGFXSprite Wall;
		Wall.Sheet = ERPGFXSheet::Lance;
		Wall.SetRamps(Style.First, Style.Second);
		Wall.Tint = Style.Tint;
		Wall.Location = AtBladeHeight(Center + Direction * 18.0);
		Wall.Travel = Direction * Reach * 0.15;
		Wall.Heading = Direction;
		Wall.Side = Direction ^ FVector::UpVector;
		Wall.bStretched = true;
		Wall.Pivot = FVector2f(-0.5f, 0.f);
		Wall.SetSize(Reach * 1.8f);
		Wall.SetFrames(8, 4);
		Wall.Lifetime = Style.Life * 1.35f;
		Wall.Ease = 2.f;
		Wall.Glow = Style.Glow;
		Wall.Cover = Style.Cover;
		Wall.Importance = ERPGFXImportance::Key;
		Field.Spawn(Wall);
		RPGFX::Crown(Field, FVector(Foot.X, Foot.Y, 0.0) + Direction * Reach * 0.25, Reach * 1.1f, Reach * 0.8f, ERPGFXRamp::Rock, Style.Second, 0.42f, 0.04f);
	}
	Shine(Field, Foot + FVector(0.0, 0.0, 20.0), Style);
	RPGFX::Smoke(Field, FVector(Foot.X, Foot.Y, 22.f), Reach * 0.35f, 4, ERPGFXRamp::Smoke, 0.5f);
	RPGFX::Debris(Field, FVector(Foot.X, Foot.Y, 10.0), 5, 620.f, 11.f, ERPGFXRamp::Rock);
}

void RPGFX::Split(ARPGFXField& Field, const FVector& Start, const FVector& Direction, float Length, float Width, const FRPGFXLook& Look)
{
	const FVector Foot(Start.X, Start.Y, 0.0);
	const FVector Side = FVector::UpVector ^ Direction;
	const bool bSteel = Look.Element == ERPGElement::Physical;
	const ERPGFXRamp Hot = bSteel ? ERPGFXRamp::Gold : Look.First();
	const int32 Pieces = FMath::Clamp(FMath::CeilToInt32(Length / FMath::Max(40.f, Width * 0.62f)), 2, 9);
	for (int32 Index = 0; Index < Pieces; ++Index)
	{
		const float Share = (Index + 0.5f) / Pieces;
		const float Delay = 0.16f * Share;
		const FVector Spot = Foot + Direction * Length * Share + Side * FMath::FRandRange(-0.14f, 0.14f) * Width;
		// Narrower towards its end
		const float Size = Width * FMath::Lerp(1.9f, 1.1f, Share);
		RPGFX::Scar(Field, Spot, Size, Look.Element, Hot, 0.9f, 3.f, Delay);

		// The slabs stand up on both sides and sink back.
		for (const float Half : { -1.f, 1.f })
		{
			const FVector Root = Spot + Side * (Half * Width * FMath::FRandRange(0.2f, 0.36f));
			const float Tall = Width * FMath::FRandRange(0.85f, 1.25f) * FMath::Lerp(1.15f, 0.75f, Share);
			if (Look.Element == ERPGElement::Nature)
			{
				RPGFX::Sprout(Field, ERPGFXSheet::Roots, Root, Tall, ERPGFXRamp::Bark, ERPGFXRamp::Nature, Delay, 0.12f, 0.75f);
			}
			else
			{
				const ERPGFXRamp Slab = Look.Element == ERPGElement::Frost ? ERPGFXRamp::Ice : ERPGFXRamp::Rock;
				RPGFX::Sprout(Field, ERPGFXSheet::Ice, Root, Tall, Slab, Look.Element == ERPGElement::Frost ? ERPGFXRamp::Ice : ERPGFXRamp::Smoke, Delay, 0.12f, 0.75f);
			}
		}
		if (Index % 2 == 0)
		{
			RPGFX::Crown(Field, Spot, Width * 1.5f, Width * FMath::Lerp(1.9f, 1.2f, Share), ERPGFXRamp::Rock, Hot, 0.5f, Delay);
		}
		else
		{
			RPGFX::Smoke(Field, Spot + FVector(0.f, 0.f, 20.f), Width * 0.6f, 2, ERPGFXRamp::Smoke, 0.5f);
		}

		for (int32 Stone = 0; Stone < 3; ++Stone)
		{
			const FVector Out = (Side * FMath::FRandRange(-0.8f, 0.8f) + Direction * 0.35f + FVector(0.f, 0.f, 1.5f)).GetSafeNormal();
			FRPGFXSprite Chunk;
			Chunk.Sheet = ERPGFXSheet::Boulder;
			Chunk.SetRamps(ERPGFXRamp::Rock, Stone == 0 ? Hot : ERPGFXRamp::Rock);
			Chunk.SetFrames(FMath::RandHelper(16), 1);
			Chunk.Location = Spot + FVector(0.f, 0.f, 8.f);
			Chunk.SetSize(FMath::FRandRange(14.f, 34.f) * (1.2f - 0.5f * Share));
			Chunk.Velocity = Out * FMath::FRandRange(420.f, 880.f);
			Chunk.Gravity = 1900.f;
			Chunk.RollSpeed = FMath::FRandRange(-500.f, 500.f);
			Chunk.Lifetime = FMath::FRandRange(0.7f, 1.2f);
			Chunk.FadeOut = 0.25f;
			Chunk.Delay = Delay;
			Chunk.Cover = 1.f;
			Field.Spawn(Chunk);
		}
	}
	RPGFX::Sparks(Field, Foot + Direction * Length * 0.3 + FVector(0.0, 0.0, 12.0), Direction + FVector(0.0, 0.0, 0.9), 40.f, 12, 1200.f, bSteel ? FRPGFXLook(ERPGElement::Fire) : Look);
	Field.FlashLight(Foot + Direction * Length * 0.6 + FVector(0.0, 0.0, 95.0), bSteel ? FLinearColor(6.f, 3.4f, 1.1f) : Look.LightColor(), 420.f, 900.f, 0.6f);
}

void RPGFX::Line(ARPGFXField& Field, const FVector& Start, const FVector& End, float Width, const FRPGTrailStyle& Style)
{
	using namespace RPGFXBladeParts;

	const FVector Way = End - Start;
	const double Length = Way.Size();
	if (Length < 10.0)
	{
		return;
	}
	const FVector Side = (FVector::UpVector ^ Way).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, FVector::RightVector) * (Width * 0.5);
	const int32 Pieces = FMath::Clamp(FMath::CeilToInt32(Length / 60.0), 1, 20);
	for (int32 Index = 0; Index < Pieces; ++Index)
	{
		const FVector A = Start + Way * (static_cast<double>(Index) / Pieces);
		const FVector B = Start + Way * (static_cast<double>(Index + 1) / Pieces);
		for (const double Half : { -1.0, 1.0 })
		{
			Piece(Field, A + Side * Half, A, B + Side * Half, B, Style, 0.f, 1.f);
		}
	}
}

void RPGFX::Cross(ARPGFXField& Field, const FVector& Location, const FVector& Way, float Size, const FRPGTrailStyle& Style)
{
	const FVector Side = (FVector::UpVector ^ Way).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, FVector::RightVector);
	for (const double Half : { -1.0, 1.0 })
	{
		const FVector Slant = (Way.GetSafeNormal2D() + Side * Half).GetSafeNormal() * Size * 0.5;
		RPGFX::Thrust(Field, Location - Slant, Location + Slant, Size * 0.2f, Style, 0.04f);
	}
}

void RPGFX::Wake(ARPGFXField& Field, TConstArrayView<FVector> Places, ERPGElement Element)
{
	for (const FVector& Place : Places)
	{
		const FVector Spot(Place.X + FMath::FRandRange(-14.f, 14.f), Place.Y + FMath::FRandRange(-14.f, 14.f), 0.0);
		const float Size = FMath::FRandRange(48.f, 82.f);
		if (Element == ERPGElement::Frost)
		{
			RPGFX::Sprout(Field, ERPGFXSheet::Ice, Spot, Size, ERPGFXRamp::Ice, ERPGFXRamp::Ice, FMath::FRandRange(0.f, 0.06f), 0.35f, 0.7f);
		}
		else if (Element == ERPGElement::Nature)
		{
			RPGFX::Smoke(Field, Spot + FVector(0.f, 0.f, 24.f), Size * 0.5f, 1, ERPGFXRamp::Nature, 0.4f);
		}
		else if (Element == ERPGElement::Fire)
		{
			FRPGFXSprite Flame;
			Flame.Sheet = ERPGFXSheet::Flame;
			Flame.SetRamps(ERPGFXRamp::Fire, ERPGFXRamp::Fire);
			Flame.Location = Spot;
			Flame.SetSize(Size, Size * 0.35f);
			Flame.SetFrames(0, 16, 18.f);
			Flame.FramePhase = FMath::RandHelper(16);
			Flame.Pivot = FVector2f(0.f, 0.44f);
			Flame.bEaseIn = true;
			Flame.Ease = 2.5f;
			Flame.Glow = 1.3f;
			Flame.Lifetime = FMath::FRandRange(0.6f, 1.2f);
			Flame.Delay = FMath::FRandRange(0.f, 0.07f);
			Field.Spawn(Flame);
		}
	}
}

void RPGFX::Struck(ARPGFXField& Field, const FVector& Location, const FRPGBlowLook& Blow, const FRPGFXLook& Look, bool bCritical)
{
	const int32 Weight = static_cast<int32>(Blow.Weight);
	const FVector Way = Blow.Way.IsNearlyZero() ? FVector::UpVector : Blow.Way;
	const bool bSteel = Look.Element == ERPGElement::Physical;

	FRPGFXSprite Flash;
	Flash.Sheet = ERPGFXSheet::Impact;
	Flash.SetLook(Look);
	if (bSteel)
	{
		Flash.SetRamps(ERPGFXRamp::Gold, ERPGFXRamp::Blood);
	}
	Flash.SetFrames(8, 8);
	Flash.Location = Location;
	// Flat and long on the way of a cut or a stab, round where something blunt lands.
	const float Size = 52.f + 17.f * Weight + (bCritical ? 26.f : 0.f);
	const bool bEdge = Blow.Kind == ERPGBlowKind::Cut || Blow.Kind == ERPGBlowKind::Stab || Blow.Kind == ERPGBlowKind::Spin;
	Flash.SizeStart = Flash.SizeEnd = bEdge ? FVector2f(Size * 1.7f, Size * 0.55f) : FVector2f(Size * 1.25f);
	Flash.Heading = Way;
	Flash.Lifetime = 0.13f + 0.02f * Weight;
	Flash.Glow = 1.3f;
	Flash.Cover = 0.5f;
	Flash.Pull = 45.f;
	Flash.Importance = ERPGFXImportance::Key;
	Field.Spawn(Flash);

	constexpr int32 Numbers[] = { 3, 5, 9, 14 };
	const float Spread = Blow.Kind == ERPGBlowKind::Stab ? 12.f : Blow.Kind == ERPGBlowKind::Bash || Blow.Kind == ERPGBlowKind::Slam ? 42.f : 22.f;
	RPGFX::Sparks(Field, Location, Way + FVector(0.f, 0.f, 0.22f), Spread, Numbers[FMath::Clamp(Weight, 0, 3)] + (bCritical ? 4 : 0), 850.f + 260.f * Weight, Look);
	if (bSteel && bEdge)
	{
		// Where steel meets armour it is white for a moment, and the sparks are gold.
		RPGFX::Sparks(Field, Location, -Way + FVector(0.f, 0.f, 0.8f), 38.f, 2 + 2 * Weight, 620.f + 120.f * Weight, FRPGFXLook(ERPGElement::Fire));
	}
	RPGFX::Blood(Field, Location, Way, Weight + (bCritical ? 1 : 0), Spread);
	if (Blow.Weight == ERPGBlowWeight::Finisher)
	{
		Field.FlashLight(Location + FVector(0.f, 0.f, 60.f), Look.LightColor(), 220.f, 700.f, 0.16f);
	}
}

FRPGTrailStyle RPGFX::MakeHostileStyle(ERPGElement Element)
{
	FRPGTrailStyle Style;
	// The player's edges are white, theirs are red like their warnings.
	Style.First = RPGFX::GetHostileRamp(Element);
	Style.Second = ERPGFXRamp::Smoke;
	Style.Life = 0.21f;
	Style.Width = 0.95f;
	Style.Glow = 1.2f;
	Style.Cover = 0.8f;
	Style.Opacity = 0.9f;
	Style.Light = FLinearColor(5.f, 0.6f, 0.45f);
	return Style;
}
