#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

/** Static look of each theme: prop set, palette and atmosphere. No UObjects, so it is cheap to rebuild on every zone change. */
namespace RPGZone
{
	/** Engine basic shapes, 100 cm wide with a centred pivot. */
	enum class EShape : uint8
	{
		Cube,
		Sphere,
		Cylinder,
		Cone,
		Num
	};

	/** Where a prop is scattered, and what its Count means. */
	enum class EPlace : uint8
	{
		/** Away from every clearing. Count in total. */
		Wild,
		/** Hugging the edge of the path and clearings. Count in total. */
		Edge,
		/** Small walk-through dressing on and beside the path. Count in total. */
		Open,
		/** Panels following the path. Count in total. */
		PathSide,
		/** On the rim of each camp. Count per camp. */
		CampRim,
		/** One in the middle of each camp. Count is ignored. */
		CampCentre,
		/** Around the pond. Count in total. */
		PondRim,
		/** Evenly around the boss arena. Count in total. */
		ArenaRim,
		/** One in the middle of the boss arena. Count is ignored. */
		ArenaCentre
	};

	struct FPart
	{
		EShape Shape = EShape::Cube;
		/** Centre of the shape, relative to the prop's base. */
		FVector Location = FVector::ZeroVector;
		/** Full size in cm. */
		FVector Size = FVector(100.0);
		FLinearColor Color = FLinearColor::White;
		/** Used by half of the instances, for variety. */
		FLinearColor AltColor = FLinearColor::White;
		FRotator Rotation = FRotator::ZeroRotator;
		/** Unlit and emissive. Color may exceed 1. */
		bool bGlow = false;
		/** Only read when the prop itself blocks. */
		bool bCollide = false;
	};

	struct FProp
	{
		/** Imported art is /Game/Environment/<Theme>/SM_<Theme>_<Name>. */
		const TCHAR* Name = TEXT("");
		EPlace Place = EPlace::Wild;
		int32 Count = 0;
		/** Free space kept around a prop, in cm. Zero for small dressing. */
		float Radius = 0.f;
		/** Tall props are kept from hiding the clearings behind them. */
		float Height = 100.f;
		float MinScale = 0.85f;
		float MaxScale = 1.2f;
		bool bBlocks = false;
		/** Keeps the -X side turned towards the camera. */
		bool bFacesCamera = false;
		TArray<FPart> Parts;
		/** Shadowless point light in candelas. Zero for none. */
		float LightIntensity = 0.f;
		FLinearColor LightColor = FLinearColor::White;
		float LightHeight = 100.f;
	};

	struct FTheme
	{
		TArray<FProp> Props;

		FLinearColor PondColor = FLinearColor(0.02f, 0.12f, 0.2f);
		bool bPondGlows = false;
		/** Also colours the portal and the ritual light. */
		FLinearColor Glow = FLinearColor(0.4f, 1.f, 3.f);

		float SkyIntensity = 1.5f;
		FLinearColor SkyTint = FLinearColor::White;
		float Bloom = 0.8f;
		float LensFlare = 0.3f;
		float Vignette = 0.45f;
		float Saturation = 1.08f;
		float Contrast = 1.05f;
		FLinearColor Gain = FLinearColor::White;
		/** Exposure limits in EV100. */
		float MinEV = -0.5f;
		float MaxEV = 2.5f;
		float ExposureBias = 0.5f;
	};

	FTheme MakeTheme(ERPGZoneTheme Theme);

	/** Folder and asset name part, for example "Forest". */
	const TCHAR* GetThemeName(ERPGZoneTheme Theme);
}
