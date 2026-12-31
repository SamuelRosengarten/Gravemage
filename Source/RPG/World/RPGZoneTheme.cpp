#include "World/RPGZoneTheme.h"

namespace RPGZoneThemeBuild
{
	using RPGZone::EPlace;
	using RPGZone::EShape;
	using RPGZone::FPart;
	using RPGZone::FProp;
	using RPGZone::FTheme;

	/** Colours shared by the props that every theme has. */
	struct FPalette
	{
		FLinearColor Wood;
		FLinearColor Stone;
		FLinearColor StoneAlt;
		FLinearColor Metal;
		FLinearColor Flame;
		FLinearColor Ritual;
	};

	const FLinearColor Bone(0.62f, 0.55f, 0.4f);
	const FLinearColor OldBlood(0.09f, 0.006f, 0.006f);

	FPart Part(EShape Shape, const FVector& Location, const FVector& Size, const FLinearColor& Color, const FRotator& Rotation = FRotator::ZeroRotator)
	{
		FPart Result;
		Result.Shape = Shape;
		Result.Location = Location;
		Result.Size = Size;
		Result.Color = Color;
		Result.AltColor = Color;
		Result.Rotation = Rotation;
		return Result;
	}

	FPart Varied(EShape Shape, const FVector& Location, const FVector& Size, const FLinearColor& Color, const FLinearColor& AltColor)
	{
		FPart Result = Part(Shape, Location, Size, Color);
		Result.AltColor = AltColor;
		return Result;
	}

	FPart Solid(FPart Source)
	{
		Source.bCollide = true;
		return Source;
	}

	FPart Glowing(FPart Source)
	{
		Source.bGlow = true;
		return Source;
	}

	FProp& Add(FTheme& Theme, const TCHAR* Name, EPlace Place, int32 Count, float Radius, float Height, bool bBlocks = false)
	{
		FProp& Prop = Theme.Props.AddDefaulted_GetRef();
		Prop.Name = Name;
		Prop.Place = Place;
		Prop.Count = Count;
		Prop.Radius = Radius;
		Prop.Height = Height;
		Prop.bBlocks = bBlocks;
		return Prop;
	}

	void AddLight(FProp& Prop, float Intensity, const FLinearColor& Color, float Height)
	{
		Prop.LightIntensity = Intensity;
		Prop.LightColor = Color;
		Prop.LightHeight = Height;
	}

	// Trees

	void AddRoundTree(FTheme& Theme, const TCHAR* Name, int32 Count, const FLinearColor& Trunk, const FLinearColor& Leaf, const FLinearColor& LeafAlt)
	{
		FProp& Prop = Add(Theme, Name, EPlace::Wild, Count, 190.f, 400.f, true);
		Prop.Parts = {
			Solid(Part(EShape::Cylinder, FVector(0, 0, 85), FVector(48, 48, 170), Trunk)),
			Varied(EShape::Sphere, FVector(0, 0, 250), FVector(290, 290, 240), Leaf, LeafAlt),
			Varied(EShape::Sphere, FVector(-70, 60, 215), FVector(190, 190, 160), Leaf * 0.75f, LeafAlt * 0.75f),
			Varied(EShape::Sphere, FVector(35, -45, 340), FVector(180, 180, 150), Leaf * 1.3f, LeafAlt * 1.3f)
		};
	}

	void AddConeTree(FTheme& Theme, const TCHAR* Name, int32 Count, const FLinearColor& Trunk, const FLinearColor& Leaf, const FLinearColor& Tip, float Width = 1.f)
	{
		FProp& Prop = Add(Theme, Name, EPlace::Wild, Count, 170.f * Width, 440.f, true);
		Prop.Parts = {
			Solid(Part(EShape::Cylinder, FVector(0, 0, 45), FVector(42, 42, 90), Trunk)),
			Part(EShape::Cone, FVector(0, 0, 165), FVector(280 * Width, 280 * Width, 190), Leaf * 0.8f),
			Part(EShape::Cone, FVector(0, 0, 255), FVector(215 * Width, 215 * Width, 170), Leaf),
			Part(EShape::Cone, FVector(0, 0, 355), FVector(145 * Width, 145 * Width, 170), Tip)
		};
	}

	void AddDeadTree(FTheme& Theme, int32 Count, const FLinearColor& Trunk)
	{
		FProp& Prop = Add(Theme, TEXT("DeadTree"), EPlace::Wild, Count, 130.f, 330.f, true);
		Prop.Parts = {
			Solid(Part(EShape::Cone, FVector(0, 0, 160), FVector(62, 62, 320), Trunk)),
			Part(EShape::Cone, FVector(0, 55, 190), FVector(26, 26, 150), Trunk, FRotator(0, 0, 50)),
			Part(EShape::Cone, FVector(0, -48, 230), FVector(22, 22, 120), Trunk, FRotator(0, 0, -55)),
			Part(EShape::Cone, FVector(42, 0, 150), FVector(20, 20, 100), Trunk, FRotator(-55, 0, 0))
		};
	}

	// Ground dressing

	void AddBush(FTheme& Theme, int32 Count, const FLinearColor& Leaf, const FLinearColor& LeafAlt, const FLinearColor& Berry)
	{
		FProp& Prop = Add(Theme, TEXT("Bush"), EPlace::Edge, Count, 65.f, 85.f);
		Prop.Parts = {
			Varied(EShape::Sphere, FVector(0, 0, 32), FVector(120, 110, 85), Leaf, LeafAlt),
			Varied(EShape::Sphere, FVector(-25, 48, 24), FVector(80, 80, 62), Leaf * 1.3f, LeafAlt * 1.3f),
			Part(EShape::Sphere, FVector(-48, -18, 48), FVector(13.0), Berry),
			Part(EShape::Sphere, FVector(-40, 28, 58), FVector(12.0), Berry)
		};
	}

	void AddRock(FTheme& Theme, int32 Count, const FLinearColor& Stone, const FLinearColor& StoneAlt, const FLinearColor& Cap)
	{
		FProp& Prop = Add(Theme, TEXT("Rock"), EPlace::Edge, Count, 85.f, 105.f, true);
		Prop.MinScale = 0.6f;
		Prop.MaxScale = 1.35f;
		Prop.Parts = {
			Solid(Varied(EShape::Sphere, FVector(0, 0, 32), FVector(140, 115, 105), Stone, StoneAlt)),
			Varied(EShape::Sphere, FVector(-20, 62, 16), FVector(75, 68, 55), Stone * 0.8f, StoneAlt * 0.8f),
			Part(EShape::Sphere, FVector(6, -4, 60), FVector(100, 82, 62), Cap)
		};
	}

	void AddGrass(FTheme& Theme, const TCHAR* Name, int32 Count, const FLinearColor& Blade, const FLinearColor& BladeAlt)
	{
		FProp& Prop = Add(Theme, Name, EPlace::Open, Count, 0.f, 40.f);
		Prop.Parts = {
			Varied(EShape::Cone, FVector(0, 0, 19), FVector(11, 11, 38), Blade, BladeAlt),
			Varied(EShape::Cone, FVector(0, 13, 14), FVector(10, 10, 30), Blade * 1.25f, BladeAlt * 1.25f),
			Varied(EShape::Cone, FVector(7, -12, 13), FVector(10, 10, 28), Blade * 0.8f, BladeAlt * 0.8f)
		};
	}

	void AddFlower(FTheme& Theme, int32 Count, const FLinearColor& Petal, const FLinearColor& PetalAlt)
	{
		FProp& Prop = Add(Theme, TEXT("Flower"), EPlace::Open, Count, 0.f, 35.f);
		Prop.Parts = {
			Part(EShape::Cylinder, FVector(0, 0, 13), FVector(3, 3, 26), FLinearColor(0.08f, 0.25f, 0.05f)),
			Varied(EShape::Sphere, FVector(0, 0, 28), FVector(22, 22, 9), Petal, PetalAlt),
			Part(EShape::Sphere, FVector(0, 0, 32), FVector(9.0), FLinearColor(0.9f, 0.6f, 0.08f))
		};
	}

	void AddMushroom(FTheme& Theme, const TCHAR* Name, EPlace Place, int32 Count, const FLinearColor& Cap, bool bGlows)
	{
		FProp& Prop = Add(Theme, Name, Place, Count, 35.f, 60.f);
		const FLinearColor Stem(0.6f, 0.5f, 0.36f);
		FPart Big = Part(EShape::Sphere, FVector(0, 0, 42), FVector(56, 56, 32), Cap);
		FPart Small = Part(EShape::Sphere, FVector(-14, 28, 22), FVector(30, 30, 18), Cap);
		Big.bGlow = bGlows;
		Small.bGlow = bGlows;
		Prop.Parts = {
			Part(EShape::Cylinder, FVector(0, 0, 20), FVector(16, 16, 40), Stem),
			Part(EShape::Cylinder, FVector(-14, 28, 10), FVector(9, 9, 20), Stem),
			Big,
			Small
		};
		if (bGlows)
		{
			AddLight(Prop, 5.f, Cap, 70.f);
		}
	}

	void AddCrystal(FTheme& Theme, const TCHAR* Name, int32 Count, const FLinearColor& Color, const FLinearColor& Core)
	{
		FProp& Prop = Add(Theme, Name, EPlace::Edge, Count, 80.f, 170.f, true);
		Prop.Parts = {
			Solid(Part(EShape::Cone, FVector(0, 0, 80), FVector(58, 58, 160), Color)),
			Part(EShape::Cone, FVector(-12, 34, 50), FVector(38, 38, 100), Color * 0.8f, FRotator(0, 0, 22)),
			Glowing(Part(EShape::Cone, FVector(-14, -32, 42), FVector(30, 30, 90), Core, FRotator(0, 0, -26)))
		};
		AddLight(Prop, 6.f, Core, 90.f);
	}

	// Props that every theme has, in its own colours

	void AddCommon(FTheme& Theme, const FPalette& Palette, int32 FencePanels)
	{
		{
			// Runs along X, so that it can follow the path.
			FProp& Prop = Add(Theme, TEXT("Fence"), EPlace::PathSide, FencePanels, 0.f, 95.f, true);
			Prop.MinScale = 0.95f;
			Prop.MaxScale = 1.05f;
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(-90, 0, 45), FVector(17, 17, 95), Palette.Wood),
				Part(EShape::Cylinder, FVector(90, 0, 42), FVector(17, 17, 88), Palette.Wood),
				Solid(Part(EShape::Cube, FVector(0, 0, 65), FVector(195, 7, 13), Palette.Wood * 1.3f, FRotator(1.5f, 0, 0))),
				Solid(Part(EShape::Cube, FVector(0, 0, 33), FVector(195, 7, 13), Palette.Wood * 1.15f, FRotator(-2.f, 0, 0)))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Ruin"), EPlace::Edge, 16, 130.f, 215.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cube, FVector(0, 0, 14), FVector(125, 125, 28), Palette.StoneAlt)),
				Solid(Part(EShape::Cylinder, FVector(0, 0, 115), FVector(68, 68, 180), Palette.Stone)),
				Part(EShape::Cube, FVector(5, 0, 207), FVector(92, 92, 18), Palette.StoneAlt, FRotator(6, 14, 0)),
				Part(EShape::Cylinder, FVector(-85, 50, 26), FVector(58, 58, 88), Palette.Stone, FRotator(0, 0, 88))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Bones"), EPlace::CampRim, 3, 45.f, 45.f);
			Prop.Parts = {
				Part(EShape::Sphere, FVector(0, 0, 17), FVector(38, 32, 33), Bone),
				Part(EShape::Cube, FVector(-13, 0, 6), FVector(20, 22, 10), Bone * 0.85f),
				Part(EShape::Sphere, FVector(-17, -7, 19), FVector(8.0), OldBlood),
				Part(EShape::Sphere, FVector(-17, 7, 19), FVector(8.0), OldBlood),
				Part(EShape::Cylinder, FVector(10, 38, 6), FVector(8, 8, 62), Bone, FRotator(90, 30, 0)),
				Part(EShape::Cylinder, FVector(-8, -36, 6), FVector(8, 8, 54), Bone, FRotator(90, -50, 0)),
				Part(EShape::Cylinder, FVector(0, 8, 1.6f), FVector(135, 115, 3), OldBlood)
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Cage"), EPlace::CampRim, 1, 95.f, 285.f, true);
			Prop.MinScale = 0.95f;
			Prop.MaxScale = 1.05f;
			Prop.Parts = {
				Solid(Part(EShape::Cylinder, FVector(0, 0, 140), FVector(20, 20, 280), Palette.Wood)),
				Part(EShape::Cube, FVector(0, 50, 270), FVector(15, 125, 15), Palette.Wood),
				Part(EShape::Cylinder, FVector(0, 95, 240), FVector(4, 4, 50), Palette.Metal),
				Part(EShape::Cylinder, FVector(0, 95, 212), FVector(72, 72, 7), Palette.Metal),
				Part(EShape::Cylinder, FVector(0, 95, 110), FVector(72, 72, 7), Palette.Metal),
				Part(EShape::Cylinder, FVector(-32, 95, 161), FVector(5, 5, 100), Palette.Metal),
				Part(EShape::Cylinder, FVector(32, 95, 161), FVector(5, 5, 100), Palette.Metal),
				Part(EShape::Cylinder, FVector(0, 63, 161), FVector(5, 5, 100), Palette.Metal),
				Part(EShape::Cylinder, FVector(0, 127, 161), FVector(5, 5, 100), Palette.Metal),
				Part(EShape::Sphere, FVector(0, 95, 128), FVector(32, 28, 28), Bone),
				Part(EShape::Cylinder, FVector(0, 95, 1.6f), FVector(100, 85, 3), OldBlood)
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Campfire"), EPlace::CampCentre, 1, 70.f, 80.f);
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 3), FVector(120, 120, 6), Palette.Stone * 0.5f),
				Part(EShape::Cylinder, FVector(0, 0, 13), FVector(14, 14, 90), Palette.Wood, FRotator(80, 0, 0)),
				Part(EShape::Cylinder, FVector(0, 0, 15), FVector(14, 14, 90), Palette.Wood, FRotator(80, 65, 0)),
				Part(EShape::Cylinder, FVector(0, 0, 17), FVector(14, 14, 90), Palette.Wood, FRotator(80, 125, 0)),
				Glowing(Part(EShape::Cone, FVector(0, 0, 48), FVector(44, 44, 74), Palette.Flame)),
				Glowing(Part(EShape::Cone, FVector(-10, 14, 34), FVector(26, 26, 46), Palette.Flame * 1.6f))
			};
			AddLight(Prop, 14.f, Palette.Flame, 100.f);
		}
		{
			FProp& Prop = Add(Theme, TEXT("RitualStone"), EPlace::ArenaRim, 14, 0.f, 240.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cube, FVector(0, 0, 105), FVector(58, 82, 230), Palette.Stone * 0.7f, FRotator(4, 0, 3))),
				Glowing(Part(EShape::Cube, FVector(-31, 0, 125), FVector(6, 11, 85), Palette.Ritual, FRotator(4, 0, 3))),
				Glowing(Part(EShape::Cube, FVector(-31, 0, 140), FVector(6, 46, 10), Palette.Ritual, FRotator(4, 0, 28)))
			};
		}
		{
			// A ring crossed by a triangle, drawn on the ground of the boss arena.
			FProp& Prop = Add(Theme, TEXT("RitualCircle"), EPlace::ArenaCentre, 1, 0.f, 35.f);
			Prop.MinScale = 1.f;
			Prop.MaxScale = 1.f;
			constexpr double RingRadius = 420.0;
			Prop.Parts.Add(Part(EShape::Cylinder, FVector(0, 0, 2.6f), FVector(980, 980, 1), Palette.Stone * 0.35f));
			Prop.Parts.Add(Part(EShape::Cylinder, FVector(30, -20, 3.2f), FVector(430, 380, 1), OldBlood));
			for (int32 Index = 0; Index < 18; ++Index)
			{
				const double Angle = Index * 20.0;
				const FVector Spot = FRotator(0, Angle, 0).RotateVector(FVector(RingRadius, 0, 4));
				Prop.Parts.Add(Glowing(Part(EShape::Cube, Spot, FVector(12, 128, 4), Palette.Ritual, FRotator(0, Angle, 0))));
			}
			for (int32 Index = 0; Index < 3; ++Index)
			{
				const double Angle = Index * 120.0;
				const FVector Spot = FRotator(0, Angle, 0).RotateVector(FVector(RingRadius * 0.5, 0, 4.5));
				Prop.Parts.Add(Glowing(Part(EShape::Cube, Spot, FVector(10, RingRadius * 1.732, 4), Palette.Ritual, FRotator(0, Angle, 0))));
			}
			AddLight(Prop, 20.f, Palette.Ritual, 180.f);
		}
	}

	// Themes

	void BuildForest(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.23f, 0.12f, 0.05f), FLinearColor(0.27f, 0.26f, 0.23f), FLinearColor(0.2f, 0.22f, 0.16f),
			FLinearColor(0.05f, 0.045f, 0.045f), FLinearColor(4.f, 1.3f, 0.25f), FLinearColor(3.f, 0.12f, 0.08f) }, 48);
		const FLinearColor Trunk(0.16f, 0.075f, 0.03f);
		AddRoundTree(Theme, TEXT("Oak"), 230, Trunk, FLinearColor(0.09f, 0.27f, 0.035f), FLinearColor(0.21f, 0.3f, 0.03f));
		AddConeTree(Theme, TEXT("Pine"), 170, Trunk * 0.8f, FLinearColor(0.025f, 0.16f, 0.07f), FLinearColor(0.06f, 0.26f, 0.09f));
		AddBush(Theme, 130, FLinearColor(0.06f, 0.23f, 0.04f), FLinearColor(0.14f, 0.27f, 0.03f), FLinearColor(0.65f, 0.03f, 0.05f));
		AddRock(Theme, 60, FLinearColor(0.2f, 0.2f, 0.19f), FLinearColor(0.26f, 0.23f, 0.19f), FLinearColor(0.1f, 0.2f, 0.05f));
		AddGrass(Theme, TEXT("Grass"), 420, FLinearColor(0.13f, 0.34f, 0.05f), FLinearColor(0.24f, 0.38f, 0.06f));
		AddFlower(Theme, 180, FLinearColor(0.75f, 0.16f, 0.32f), FLinearColor(0.3f, 0.25f, 0.8f));
		AddMushroom(Theme, TEXT("Mushroom"), EPlace::Edge, 40, FLinearColor(0.6f, 0.05f, 0.03f), false);
		AddMushroom(Theme, TEXT("GlowMushroom"), EPlace::Edge, 16, FLinearColor(0.3f, 2.4f, 1.9f), true);
		{
			FProp& Prop = Add(Theme, TEXT("Stump"), EPlace::Edge, 22, 60.f, 50.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cylinder, FVector(0, 0, 21), FVector(72, 72, 42), Trunk)),
				Part(EShape::Cylinder, FVector(0, 0, 43), FVector(62, 62, 3), FLinearColor(0.42f, 0.27f, 0.12f)),
				Part(EShape::Cone, FVector(-34, 22, 9), FVector(34, 34, 34), Trunk, FRotator(25, 0, 0))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Reeds"), EPlace::PondRim, 22, 0.f, 95.f);
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 42), FVector(4, 4, 84), FLinearColor(0.12f, 0.28f, 0.06f)),
				Part(EShape::Cylinder, FVector(0, 0, 80), FVector(9, 9, 26), FLinearColor(0.2f, 0.09f, 0.03f)),
				Part(EShape::Cone, FVector(0, 14, 34), FVector(9, 9, 68), FLinearColor(0.16f, 0.36f, 0.07f)),
				Part(EShape::Cone, FVector(8, -13, 28), FVector(9, 9, 56), FLinearColor(0.12f, 0.3f, 0.06f))
			};
		}

		Theme.PondColor = FLinearColor(0.015f, 0.12f, 0.15f);
		Theme.Glow = FLinearColor(0.35f, 2.8f, 2.f);
		Theme.SkyIntensity = 1.6f;
		Theme.Gain = FLinearColor(1.03f, 1.f, 0.95f);
		Theme.Saturation = 1.12f;
	}

	void BuildSnow(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.2f, 0.13f, 0.09f), FLinearColor(0.3f, 0.35f, 0.44f), FLinearColor(0.6f, 0.68f, 0.78f),
			FLinearColor(0.07f, 0.08f, 0.1f), FLinearColor(3.8f, 1.5f, 0.4f), FLinearColor(0.2f, 1.1f, 3.4f) }, 30);
		const FLinearColor Snow(0.72f, 0.79f, 0.88f);
		const FLinearColor Trunk(0.12f, 0.07f, 0.05f);
		AddConeTree(Theme, TEXT("Pine"), 330, Trunk, FLinearColor(0.05f, 0.17f, 0.17f), Snow);
		AddDeadTree(Theme, 60, FLinearColor(0.2f, 0.16f, 0.16f));
		AddRock(Theme, 70, FLinearColor(0.2f, 0.23f, 0.3f), FLinearColor(0.27f, 0.29f, 0.35f), Snow);
		AddCrystal(Theme, TEXT("IceCrystal"), 26, FLinearColor(0.22f, 0.55f, 0.8f), FLinearColor(0.35f, 1.6f, 2.8f));
		AddGrass(Theme, TEXT("FrostGrass"), 200, FLinearColor(0.35f, 0.5f, 0.55f), FLinearColor(0.5f, 0.6f, 0.68f));
		{
			FProp& Prop = Add(Theme, TEXT("SnowMound"), EPlace::Open, 150, 0.f, 30.f);
			Prop.MaxScale = 1.9f;
			Prop.Parts = {
				Part(EShape::Sphere, FVector(0, 0, 0), FVector(150, 120, 42), Snow),
				Part(EShape::Sphere, FVector(25, 50, 0), FVector(90, 80, 28), Snow * 0.93f)
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Icicles"), EPlace::PondRim, 16, 0.f, 60.f);
			Prop.Parts = {
				Part(EShape::Cone, FVector(0, 0, 28), FVector(20, 20, 58), FLinearColor(0.4f, 0.7f, 0.9f)),
				Part(EShape::Cone, FVector(0, 20, 17), FVector(16, 16, 36), FLinearColor(0.5f, 0.78f, 0.95f))
			};
		}

		Theme.PondColor = FLinearColor(0.28f, 0.52f, 0.68f);
		Theme.Glow = FLinearColor(0.4f, 1.6f, 3.4f);
		Theme.SkyIntensity = 1.2f;
		Theme.SkyTint = FLinearColor(0.85f, 0.93f, 1.f);
		Theme.Gain = FLinearColor(0.96f, 1.f, 1.06f);
		Theme.Saturation = 1.04f;
		// White ground needs higher limits, or it would clip.
		Theme.MinEV = 1.f;
		Theme.MaxEV = 4.f;
		Theme.ExposureBias = 1.5f;
	}

	void BuildMud(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.12f, 0.075f, 0.04f), FLinearColor(0.18f, 0.18f, 0.14f), FLinearColor(0.12f, 0.15f, 0.07f),
			FLinearColor(0.09f, 0.045f, 0.025f), FLinearColor(1.6f, 3.f, 0.4f), FLinearColor(1.f, 2.8f, 0.15f) }, 34);
		const FLinearColor Trunk(0.09f, 0.06f, 0.035f);
		const FLinearColor Moss(0.1f, 0.15f, 0.03f);
		{
			FProp& Prop = Add(Theme, TEXT("Willow"), EPlace::Wild, 210, 190.f, 370.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cylinder, FVector(0, 0, 95), FVector(62, 62, 190), Trunk)),
				Varied(EShape::Sphere, FVector(0, 0, 270), FVector(290, 290, 170), Moss, FLinearColor(0.16f, 0.17f, 0.04f)),
				Part(EShape::Cone, FVector(0, 118, 205), FVector(62, 62, 170), Moss * 0.8f, FRotator(180, 0, 0)),
				Part(EShape::Cone, FVector(-105, -45, 200), FVector(66, 66, 180), Moss * 1.2f, FRotator(180, 0, 0)),
				Part(EShape::Cone, FVector(60, -102, 208), FVector(58, 58, 160), Moss * 0.9f, FRotator(180, 0, 0))
			};
		}
		AddDeadTree(Theme, 110, Trunk * 1.3f);
		AddBush(Theme, 110, Moss, FLinearColor(0.18f, 0.16f, 0.05f), FLinearColor(0.4f, 0.1f, 0.4f));
		AddRock(Theme, 50, FLinearColor(0.14f, 0.12f, 0.09f), FLinearColor(0.18f, 0.16f, 0.11f), Moss);
		AddGrass(Theme, TEXT("SwampGrass"), 330, FLinearColor(0.16f, 0.2f, 0.05f), FLinearColor(0.25f, 0.21f, 0.08f));
		AddMushroom(Theme, TEXT("GlowMushroom"), EPlace::Edge, 24, FLinearColor(1.3f, 2.2f, 0.2f), true);
		{
			FProp& Prop = Add(Theme, TEXT("MudBubble"), EPlace::Open, 90, 0.f, 20.f);
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 1.7f), FVector(130, 105, 3), FLinearColor(0.05f, 0.03f, 0.015f)),
				Part(EShape::Sphere, FVector(12, 8, 3), FVector(32, 32, 26), FLinearColor(0.13f, 0.085f, 0.04f)),
				Part(EShape::Sphere, FVector(-24, -14, 3), FVector(18, 18, 16), FLinearColor(0.13f, 0.085f, 0.04f))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Reeds"), EPlace::PondRim, 30, 0.f, 105.f);
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 46), FVector(4, 4, 92), FLinearColor(0.2f, 0.2f, 0.07f)),
				Part(EShape::Cylinder, FVector(0, 0, 88), FVector(10, 10, 28), FLinearColor(0.13f, 0.06f, 0.025f)),
				Part(EShape::Cone, FVector(0, 15, 36), FVector(10, 10, 72), FLinearColor(0.18f, 0.22f, 0.06f))
			};
		}

		Theme.PondColor = FLinearColor(0.045f, 0.06f, 0.012f);
		Theme.Glow = FLinearColor(1.2f, 2.8f, 0.3f);
		Theme.SkyIntensity = 1.5f;
		Theme.SkyTint = FLinearColor(0.93f, 1.f, 0.78f);
		Theme.Saturation = 0.98f;
		Theme.Vignette = 0.55f;
		Theme.Gain = FLinearColor(1.f, 1.01f, 0.92f);
		Theme.MinEV = -1.f;
		Theme.MaxEV = 1.8f;
		Theme.ExposureBias = 0.3f;
	}

	void BuildMedieval(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.19f, 0.11f, 0.055f), FLinearColor(0.31f, 0.3f, 0.3f), FLinearColor(0.23f, 0.22f, 0.21f),
			FLinearColor(0.05f, 0.05f, 0.06f), FLinearColor(4.f, 1.4f, 0.25f), FLinearColor(2.4f, 0.12f, 0.9f) }, 54);
		const FLinearColor Trunk(0.12f, 0.07f, 0.04f);
		AddConeTree(Theme, TEXT("Cypress"), 200, Trunk, FLinearColor(0.035f, 0.12f, 0.05f), FLinearColor(0.05f, 0.16f, 0.06f), 0.6f);
		AddRoundTree(Theme, TEXT("Maple"), 150, Trunk, FLinearColor(0.42f, 0.13f, 0.025f), FLinearColor(0.45f, 0.24f, 0.03f));
		AddBush(Theme, 90, FLinearColor(0.07f, 0.17f, 0.04f), FLinearColor(0.3f, 0.12f, 0.03f), FLinearColor(0.5f, 0.02f, 0.03f));
		AddRock(Theme, 40, FLinearColor(0.23f, 0.22f, 0.22f), FLinearColor(0.29f, 0.27f, 0.24f), FLinearColor(0.2f, 0.21f, 0.16f));
		AddGrass(Theme, TEXT("Grass"), 340, FLinearColor(0.24f, 0.25f, 0.06f), FLinearColor(0.36f, 0.27f, 0.08f));
		AddFlower(Theme, 70, FLinearColor(0.5f, 0.02f, 0.03f), FLinearColor(0.6f, 0.55f, 0.45f));
		{
			FProp& Prop = Add(Theme, TEXT("Grave"), EPlace::Edge, 70, 65.f, 95.f, true);
			Prop.bFacesCamera = true;
			const FLinearColor Slab(0.25f, 0.25f, 0.27f);
			Prop.Parts = {
				Part(EShape::Sphere, FVector(-55, 0, 0), FVector(120, 70, 24), FLinearColor(0.12f, 0.08f, 0.045f)),
				Solid(Part(EShape::Cube, FVector(0, 0, 35), FVector(16, 58, 72), Slab, FRotator(4, 0, 3))),
				Part(EShape::Cylinder, FVector(0, 0, 70), FVector(58, 58, 16), Slab, FRotator(94, 0, 0)),
				Part(EShape::Cube, FVector(-9, 0, 52), FVector(5, 7, 32), Slab * 0.45f, FRotator(4, 0, 3)),
				Part(EShape::Cube, FVector(-9, 0, 57), FVector(5, 24, 7), Slab * 0.45f, FRotator(4, 0, 3))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Lantern"), EPlace::Edge, 18, 50.f, 190.f);
			const FLinearColor Iron(0.045f, 0.045f, 0.055f);
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 78), FVector(12, 12, 156), Iron),
				Part(EShape::Cylinder, FVector(0, 0, 6), FVector(38, 38, 12), Iron),
				Glowing(Part(EShape::Cube, FVector(0, 0, 171), FVector(26, 26, 30), FLinearColor(4.f, 1.9f, 0.5f))),
				Part(EShape::Cone, FVector(0, 0, 197), FVector(46, 46, 24), Iron)
			};
			AddLight(Prop, 9.f, FLinearColor(1.f, 0.55f, 0.2f), 150.f);
		}
		{
			FProp& Prop = Add(Theme, TEXT("Crate"), EPlace::CampRim, 2, 60.f, 75.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cube, FVector(0, 0, 32), FVector(64, 64, 64), FLinearColor(0.28f, 0.16f, 0.07f))),
				Part(EShape::Cube, FVector(0, 0, 32), FVector(68, 10, 68), FLinearColor(0.15f, 0.085f, 0.04f)),
				Part(EShape::Cube, FVector(0, 0, 32), FVector(10, 68, 68), FLinearColor(0.15f, 0.085f, 0.04f))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("MoatStone"), EPlace::PondRim, 26, 0.f, 40.f);
			Prop.Parts = { Varied(EShape::Cube, FVector(0, 0, 15), FVector(55, 82, 36), FLinearColor(0.24f, 0.24f, 0.25f), FLinearColor(0.31f, 0.29f, 0.27f)) };
		}

		Theme.PondColor = FLinearColor(0.025f, 0.05f, 0.075f);
		Theme.Glow = FLinearColor(2.4f, 0.5f, 2.6f);
		Theme.SkyIntensity = 1.5f;
		Theme.SkyTint = FLinearColor(1.f, 0.92f, 0.88f);
		Theme.Gain = FLinearColor(1.05f, 0.99f, 0.93f);
		Theme.MinEV = -1.f;
		Theme.MaxEV = 2.f;
		Theme.ExposureBias = 0.35f;
		Theme.Vignette = 0.5f;
	}

	void BuildHell(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.06f, 0.035f, 0.03f), FLinearColor(0.11f, 0.075f, 0.075f), FLinearColor(0.16f, 0.08f, 0.065f),
			FLinearColor(0.03f, 0.025f, 0.028f), FLinearColor(5.f, 1.f, 0.1f), FLinearColor(4.5f, 0.2f, 0.05f) }, 26);
		const FLinearColor Basalt(0.055f, 0.04f, 0.045f);
		const FLinearColor BasaltAlt(0.1f, 0.05f, 0.045f);
		const FLinearColor Lava(5.f, 0.85f, 0.06f);
		{
			FProp& Prop = Add(Theme, TEXT("Spire"), EPlace::Wild, 290, 170.f, 400.f, true);
			Prop.Parts = {
				Solid(Varied(EShape::Cone, FVector(0, 0, 195), FVector(155, 135, 400), Basalt, BasaltAlt)),
				Part(EShape::Cone, FVector(15, 72, 115), FVector(100, 90, 240), BasaltAlt, FRotator(0, 0, 9)),
				Part(EShape::Cone, FVector(-45, -60, 75), FVector(90, 82, 160), Basalt * 1.4f, FRotator(-8, 0, -10))
			};
		}
		AddDeadTree(Theme, 80, FLinearColor(0.035f, 0.02f, 0.02f));
		AddRock(Theme, 80, Basalt, BasaltAlt, FLinearColor(0.15f, 0.06f, 0.045f));
		AddCrystal(Theme, TEXT("EmberCrystal"), 22, FLinearColor(0.3f, 0.03f, 0.02f), FLinearColor(4.f, 0.5f, 0.08f));
		AddGrass(Theme, TEXT("AshGrass"), 190, FLinearColor(0.12f, 0.055f, 0.045f), FLinearColor(0.2f, 0.07f, 0.04f));
		{
			FProp& Prop = Add(Theme, TEXT("LavaCrack"), EPlace::Open, 34, 0.f, 4.f);
			Prop.MaxScale = 1.7f;
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, 0, 1.8f), FVector(270, 120, 2), FLinearColor(0.02f, 0.012f, 0.012f)),
				Glowing(Part(EShape::Cube, FVector(-55, 6, 3), FVector(105, 11, 3), Lava, FRotator(0, 14, 0))),
				Glowing(Part(EShape::Cube, FVector(42, 4, 3), FVector(108, 14, 3), Lava, FRotator(0, -17, 0)))
			};
			AddLight(Prop, 7.f, FLinearColor(1.f, 0.25f, 0.04f), 60.f);
		}
		{
			FProp& Prop = Add(Theme, TEXT("RibCage"), EPlace::Edge, 22, 150.f, 175.f);
			Prop.Parts.Add(Part(EShape::Cylinder, FVector(0, 0, 12), FVector(20, 20, 250), Bone, FRotator(90, 0, 0)));
			for (int32 Index = 0; Index < 4; ++Index)
			{
				const double X = -90.0 + Index * 58.0;
				Prop.Parts.Add(Part(EShape::Cone, FVector(X, 52, 75), FVector(17, 17, 165), Bone, FRotator(0, 0, -14)));
				Prop.Parts.Add(Part(EShape::Cone, FVector(X, -52, 75), FVector(17, 17, 165), Bone * 0.9f, FRotator(0, 0, 14)));
			}
		}
		{
			FProp& Prop = Add(Theme, TEXT("Slag"), EPlace::PondRim, 22, 0.f, 45.f);
			Prop.Parts = { Varied(EShape::Sphere, FVector(0, 0, 10), FVector(88, 70, 55), Basalt, BasaltAlt) };
		}

		Theme.PondColor = FLinearColor(3.6f, 0.55f, 0.04f);
		Theme.bPondGlows = true;
		Theme.Glow = FLinearColor(4.f, 0.7f, 0.1f);
		Theme.SkyIntensity = 1.3f;
		Theme.SkyTint = FLinearColor(1.f, 0.5f, 0.38f);
		Theme.Bloom = 0.95f;
		Theme.LensFlare = 0.4f;
		Theme.Vignette = 0.6f;
		Theme.Contrast = 1.1f;
		Theme.Gain = FLinearColor(1.07f, 0.96f, 0.91f);
		Theme.MinEV = -1.8f;
		Theme.MaxEV = 1.2f;
		Theme.ExposureBias = 0.2f;
	}

	void BuildNewAge(FTheme& Theme)
	{
		// First, so that fences, campfires and the ritual circle get space, lights and glow parts before the scattered props.
		AddCommon(Theme, { FLinearColor(0.13f, 0.14f, 0.2f), FLinearColor(0.2f, 0.21f, 0.29f), FLinearColor(0.12f, 0.13f, 0.19f),
			FLinearColor(0.09f, 0.1f, 0.14f), FLinearColor(0.5f, 1.8f, 3.8f), FLinearColor(3.4f, 0.2f, 2.2f) }, 36);
		const FLinearColor Dark(0.045f, 0.05f, 0.075f);
		const FLinearColor Panel(0.16f, 0.18f, 0.25f);
		const FLinearColor Cyan(0.2f, 2.2f, 3.4f);
		const FLinearColor Pink(3.2f, 0.25f, 1.9f);
		{
			FProp& Prop = Add(Theme, TEXT("Tower"), EPlace::Wild, 250, 180.f, 430.f, true);
			Prop.Parts = {
				Solid(Varied(EShape::Cube, FVector(0, 0, 200), FVector(150, 150, 400), Dark, Panel * 0.6f)),
				Part(EShape::Cube, FVector(0, 0, 407), FVector(165, 165, 16), Panel),
				Part(EShape::Cube, FVector(0, 0, 150), FVector(158, 158, 12), Panel),
				Part(EShape::Cylinder, FVector(40, 40, 450), FVector(7, 7, 80), Panel)
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("HoloTree"), EPlace::Edge, 24, 120.f, 290.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cylinder, FVector(0, 0, 60), FVector(26, 26, 120), Panel)),
				Part(EShape::Cylinder, FVector(0, 0, 8), FVector(90, 90, 16), Dark),
				Glowing(Part(EShape::Cone, FVector(0, 0, 175), FVector(130, 130, 120), Cyan * 0.45f)),
				Glowing(Part(EShape::Cone, FVector(0, 0, 245), FVector(88, 88, 95), Pink * 0.5f))
			};
			AddLight(Prop, 9.f, FLinearColor(0.2f, 0.8f, 1.f), 180.f);
		}
		{
			FProp& Prop = Add(Theme, TEXT("NeonSign"), EPlace::Edge, 18, 90.f, 215.f);
			Prop.bFacesCamera = true;
			Prop.Parts = {
				Part(EShape::Cylinder, FVector(0, -48, 75), FVector(9, 9, 150), Panel),
				Part(EShape::Cylinder, FVector(0, 48, 75), FVector(9, 9, 150), Panel),
				Part(EShape::Cube, FVector(0, 0, 170), FVector(14, 135, 72), Dark),
				Glowing(Part(EShape::Cube, FVector(-9, 0, 188), FVector(5, 105, 9), Pink)),
				Glowing(Part(EShape::Cube, FVector(-9, -14, 163), FVector(5, 72, 9), Cyan))
			};
			AddLight(Prop, 9.f, FLinearColor(1.f, 0.15f, 0.65f), 150.f);
		}
		{
			FProp& Prop = Add(Theme, TEXT("Planter"), EPlace::Edge, 80, 75.f, 90.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cube, FVector(0, 0, 21), FVector(120, 62, 42), Panel)),
				Varied(EShape::Sphere, FVector(0, 0, 55), FVector(108, 56, 58), FLinearColor(0.05f, 0.2f, 0.17f), FLinearColor(0.2f, 0.07f, 0.26f))
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("Crate"), EPlace::CampRim, 2, 65.f, 75.f, true);
			Prop.Parts = {
				Solid(Part(EShape::Cube, FVector(0, 0, 35), FVector(82, 82, 70), Panel)),
				Glowing(Part(EShape::Cube, FVector(0, 0, 47), FVector(85, 85, 5), Cyan))
			};
		}
		AddRock(Theme, 45, FLinearColor(0.12f, 0.12f, 0.16f), FLinearColor(0.17f, 0.15f, 0.2f), FLinearColor(0.21f, 0.2f, 0.28f));
		AddGrass(Theme, TEXT("Cables"), 170, FLinearColor(0.05f, 0.055f, 0.08f), FLinearColor(0.22f, 0.05f, 0.18f));
		{
			FProp& Prop = Add(Theme, TEXT("FloorPlate"), EPlace::Open, 170, 0.f, 3.f);
			Prop.Parts = {
				Varied(EShape::Cube, FVector(0, 0, 1.2f), FVector(150, 150, 2), Panel * 0.7f, Dark * 1.6f),
				Part(EShape::Cube, FVector(0, 0, 1.7f), FVector(112, 112, 2), Panel * 0.5f)
			};
		}
		{
			FProp& Prop = Add(Theme, TEXT("PoolEdge"), EPlace::PondRim, 26, 0.f, 25.f);
			Prop.Parts = { Part(EShape::Cube, FVector(0, 0, 10), FVector(42, 95, 24), Panel) };
		}

		Theme.PondColor = FLinearColor(0.12f, 1.f, 1.5f);
		Theme.bPondGlows = true;
		Theme.Glow = FLinearColor(2.8f, 0.5f, 3.4f);
		Theme.SkyIntensity = 2.2f;
		Theme.SkyTint = FLinearColor(0.62f, 0.68f, 1.f);
		Theme.Bloom = 1.05f;
		Theme.LensFlare = 0.5f;
		Theme.Vignette = 0.55f;
		Theme.Saturation = 1.15f;
		Theme.Gain = FLinearColor(0.98f, 0.97f, 1.07f);
		Theme.MinEV = -2.f;
		Theme.MaxEV = 1.f;
		Theme.ExposureBias = 0.2f;
	}
}

RPGZone::FTheme RPGZone::MakeTheme(ERPGZoneTheme Theme)
{
	FTheme Result;
	switch (Theme)
	{
	case ERPGZoneTheme::Snow: RPGZoneThemeBuild::BuildSnow(Result); break;
	case ERPGZoneTheme::Mud: RPGZoneThemeBuild::BuildMud(Result); break;
	case ERPGZoneTheme::Medieval: RPGZoneThemeBuild::BuildMedieval(Result); break;
	case ERPGZoneTheme::Hell: RPGZoneThemeBuild::BuildHell(Result); break;
	case ERPGZoneTheme::NewAge: RPGZoneThemeBuild::BuildNewAge(Result); break;
	default: RPGZoneThemeBuild::BuildForest(Result); break;
	}
	return Result;
}

const TCHAR* RPGZone::GetThemeName(ERPGZoneTheme Theme)
{
	switch (Theme)
	{
	case ERPGZoneTheme::Snow: return TEXT("Snow");
	case ERPGZoneTheme::Mud: return TEXT("Mud");
	case ERPGZoneTheme::Medieval: return TEXT("Medieval");
	case ERPGZoneTheme::Hell: return TEXT("Hell");
	case ERPGZoneTheme::NewAge: return TEXT("NewAge");
	default: return TEXT("Forest");
	}
}
