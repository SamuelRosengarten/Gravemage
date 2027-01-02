#include "World/RPGWeather.h"

#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "RPG.h"
#include "World/RPGStage.h"

namespace RPGWeatherTuning
{
	/** Seconds of clear sky, and of weather, at least and at most. */
	constexpr double Clear[2] = { 190.0, 330.0 };
	constexpr double Lasts[2] = { 100.0, 180.0 };
	constexpr float FogChance = 0.5f;
	/** Seconds to come or go. */
	constexpr float Comes = 14.f;
	constexpr float GetsWet = 22.f;
	constexpr float Dries = 75.f;
	constexpr float Settles = 45.f;
	constexpr float Melts = 160.f;
	constexpr int32 Steps = 3;

	float Towards(float Value, float Goal, float Delta, float Seconds)
	{
		return FMath::FInterpConstantTo(Value, Goal, Delta, 1.f / Seconds);
	}

	TAutoConsoleVariable<FString> CVarWeather(TEXT("rpg.Weather"), TEXT(""), TEXT("Clear, Fog or Fall: this weather at once and for good, for trying it out. Empty: as it comes."));
}

void FRPGWeather::Set(EKind NewKind, double Until, bool bAtOnce)
{
	Kind = NewKind;
	NextAt = Until;
	if (bAtOnce)
	{
		Fog = Kind == EKind::Fog ? 1.f : 0.f;
		Rain = Snow = Kind == EKind::Fall ? 1.f : 0.f;
		Wet = Cover = Kind == EKind::Fall ? 1.f : 0.f;
		bMoving = true;
	}
}

void FRPGWeather::Reset(UWorld* World)
{
	if (ARPGFXField* Field = World ? ARPGFXField::Get(World) : nullptr)
	{
		for (TArray<int32>& Layer : Layers)
		{
			for (const int32 Id : Layer)
			{
				Field->RemoveAmbient(Id);
			}
		}
	}
	*this = FRPGWeather();
}

void FRPGWeather::Tick(UWorld& World, const FVector2D& Eye, bool bOpenSky, float Delta)
{
	using namespace RPGWeatherTuning;

	const double Now = World.GetTimeSeconds();
#if !UE_BUILD_SHIPPING
	const FString Wanted = CVarWeather.GetValueOnGameThread();
	static FString Given;
	if (Wanted != Given)
	{
		Given = Wanted;
		Set(Wanted == TEXT("Fog") ? EKind::Fog : Wanted == TEXT("Fall") ? EKind::Fall : EKind::Clear, Wanted.IsEmpty() ? Now + Clear[0] : UE_DOUBLE_BIG_NUMBER, true);
	}
#endif
	if (NextAt <= 0.0)
	{
		NextAt = Now + FMath::FRandRange(Clear[0], Clear[1]) * 0.6;
	}
	else if (Now >= NextAt)
	{
		const bool bWasClear = Kind == EKind::Clear;
		Set(!bWasClear ? EKind::Clear : FMath::FRand() < FogChance ? EKind::Fog : EKind::Fall,
			Now + (bWasClear ? FMath::FRandRange(Lasts[0], Lasts[1]) : FMath::FRandRange(Clear[0], Clear[1])), false);
		UE_LOG(LogRPG, Log, TEXT("Weather: %s"), Kind == EKind::Clear ? TEXT("clear") : Kind == EKind::Fog ? TEXT("fog") : TEXT("rain, and snow on the mountain"));
	}

	const float High = static_cast<float>(FMath::SmoothStep(SnowLine - 150.0, SnowLine + 200.0, RPGTerrain::GetZ(&World, Eye, 0.0)));
	const float Falls = bOpenSky && Kind == EKind::Fall ? 1.f : 0.f;
	const float Before = Fog + Rain * 2.f + Snow * 3.f;
	Fog = Towards(Fog, bOpenSky && Kind == EKind::Fog ? 1.f : 0.f, Delta, Comes);
	Rain = Towards(Rain, Falls * (1.f - High), Delta, Comes);
	Snow = Towards(Snow, Falls * High, Delta, Comes);
	bMoving = FMath::Abs(Fog + Rain * 2.f + Snow * 3.f - Before) > 1.e-5f || (Before > 0.f && bMoving);
	const float Falling = Kind == EKind::Fall ? 1.f : 0.f;
	Wet = Towards(Wet, Falling, Delta, Falling > 0.f ? GetsWet : Dries);
	Cover = Towards(Cover, Falling, Delta, Falling > 0.f ? Settles : Melts);

	if (!Values.IsValid())
	{
		Values = LoadObject<UMaterialParameterCollection>(nullptr, TEXT("/Game/Environment/Courtyard/Materials/MPC_Stage.MPC_Stage"), nullptr, LOAD_Quiet | LOAD_NoWarn);
	}
	if (UMaterialParameterCollectionInstance* Collection = Values.IsValid() ? World.GetParameterCollectionInstance(Values.Get()) : nullptr)
	{
		Collection->SetVectorParameterValue(TEXT("Weather"), bOpenSky ? FLinearColor(Wet, Cover, static_cast<float>(SnowLine), 0.f) : FLinearColor(0.f, 0.f, static_cast<float>(SnowLine), 0.f));
	}
	if (ARPGFXField* Field = ARPGFXField::Get(&World))
	{
		Fill(*Field);
	}
}

void FRPGWeather::Fill(ARPGFXField& Field)
{
	struct FAir
	{
		ERPGFXAmbient Kind;
		float Share;
		int32 Count;
		FVector Center;
		FVector Extent;
		FVector Wind;
		float Opacity;
	};
	const FAir Airs[] =
	{
		{ ERPGFXAmbient::Drips, Rain, 10, FVector(150.0, 0.0, 300.0), FVector(1350.0, 1500.0, 60.0), FVector(20.0, 60.0, 0.0), 0.7f },
		{ ERPGFXAmbient::Rain, Rain, 80, FVector(100.0, 0.0, 520.0), FVector(1500.0, 1800.0, 260.0), FVector(25.0, 70.0, 0.0), 1.f },
		{ ERPGFXAmbient::Snow, Snow, 75, FVector(150.0, 0.0, 330.0), FVector(1400.0, 1700.0, 300.0), FVector(14.0, 46.0, 0.0), 1.f },
		{ ERPGFXAmbient::Mist, Fog, 13, FVector(200.0, 0.0, 26.0), FVector(1500.0, 1700.0, 16.0), FVector(8.0, 26.0, 0.0), 1.5f },
	};
	static_assert(UE_ARRAY_COUNT(Airs) == UE_ARRAY_COUNT(Layers));
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Airs); ++Index)
	{
		const FAir& Air = Airs[Index];
		Layers[Index].RemoveAll([&Field](int32 Id) { return !Field.HasAmbient(Id); });
		const int32 Wanted = FMath::CeilToInt32(Air.Share * RPGWeatherTuning::Steps - 0.05f);
		while (Layers[Index].Num() < Wanted)
		{
			FRPGFXAmbientArea Area;
			Area.Kind = Air.Kind;
			Area.bAroundView = true;
			Area.Center = Air.Center;
			Area.Extent = Air.Extent;
			Area.Count = Air.Count;
			Area.Wind = Air.Wind;
			Area.Opacity = Air.Opacity;
			Layers[Index].Add(Field.AddAmbient(Area));
		}
		while (Layers[Index].Num() > FMath::Max(0, Wanted))
		{
			Field.RemoveAmbient(Layers[Index].Pop());
		}
	}
}

void FRPGWeather::Change(FRPGStageLook& Look) const
{
	const auto Mix = [](TArray<double>& Color, const FVector& To, float Share)
	{
		for (int32 Index = 0; Index < 3 && Color.Num() == 3; ++Index)
		{
			Color[Index] = FMath::Lerp(Color[Index], To[Index], static_cast<double>(Share));
		}
	};
	// The sun never goes out: it is what parts things from each other
	Look.Moon *= (1.f - 0.3f * Fog) * (1.f - 0.35f * Rain) * (1.f - 0.4f * Snow);
	Look.Sky *= 1.f + 0.3f * Fog + 0.45f * Rain + 0.35f * Snow;
	Look.Haze *= 1.f + 1.5f * Fog + 0.6f * Rain + 0.5f * Snow;
	Look.Canopy *= 1.f - 0.2f * Rain;
	Look.MoonShafts *= 1.f + 0.5f * Fog;
	Look.Saturation *= 1.f - 0.05f * (Fog + Rain);
	Mix(Look.HazeColor, FVector(0.075, 0.072, 0.072), Fog * 0.8f);
	Mix(Look.MoonColor, FVector(1.0, 0.84, 0.66), FMath::Max(Rain * 0.55f, Snow * 0.6f));
}
