#pragma once

#include "CoreMinimal.h"

class ARPGFXField;
class UMaterialParameterCollection;
struct FRPGStageLook;

/** What falls from the sky, and how the land takes it. All shares are 0 to 1. Up on the mountain the rain is snow. */
class FRPGWeather
{
public:
	enum class EKind : uint8
	{
		Clear,
		Fog,
		/** Rain below the snow line, snow above it. */
		Fall
	};

	/** Most of the time it is clear. Call it in every frame while the land is there. bOpenSky is false under a roof. */
	void Tick(UWorld& World, const FVector2D& Eye, bool bOpenSky, float Delta);
	/** The light of a place in the weather of the moment. */
	void Change(FRPGStageLook& Look) const;
	/** True while the light has to be set again. */
	bool IsMoving() const { return bMoving; }
	void Set(EKind NewKind, double Until, bool bAtOnce);
	void Reset(UWorld* World);

	/** Below it rains, above it snows, in cm. Also where the snow stays, see WEATHER in Tools/Unreal/import_stage.py. */
	static constexpr double SnowLine = 1500.0;

private:
	void Fill(ARPGFXField& Field);

	EKind Kind = EKind::Clear;
	double NextAt = 0.0;
	float Fog = 0.f;
	float Rain = 0.f;
	float Snow = 0.f;
	/** What is left on the ground goes slower than what falls. */
	float Wet = 0.f;
	float Cover = 0.f;
	bool bMoving = false;
	/** Of what is in the air: rings of the rain, rain, snow, mist. Each in steps, so that it comes and goes softly. */
	TArray<int32> Layers[4];
	TWeakObjectPtr<UMaterialParameterCollection> Values;
};
