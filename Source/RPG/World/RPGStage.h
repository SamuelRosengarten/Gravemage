#pragma once

#include "CoreMinimal.h"
#include "World/RPGEncounterComponent.h"
#include "RPGStage.generated.h"

class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class USceneComponent;

/**
 * An area composed by hand in Tools/Blender, as written to Content/Data/<ZoneId>.json by its build script.
 * Vectors are arrays, because that is what Python writes.
 */
USTRUCT()
struct FRPGStageInstance
{
	GENERATED_BODY()

	UPROPERTY() FString Mesh;
	UPROPERTY() TArray<double> At;
	UPROPERTY() double Yaw = 0.0;
	UPROPERTY() double Scale = 1.0;
};

USTRUCT()
struct FRPGStageLight
{
	GENERATED_BODY()

	UPROPERTY() TArray<double> At;
	UPROPERTY() TArray<double> Color;
	UPROPERTY() float Candelas = 0.f;
	UPROPERTY() float Radius = 0.f;
	/** Fraction of the brightness that dances like fire. */
	UPROPERTY() float Flicker = 0.f;
	UPROPERTY() bool Shadows = false;
	/** "ritual" for the light of the circle, which the encounter controls. */
	UPROPERTY() FString Tag;
};

USTRUCT()
struct FRPGStageEffect
{
	GENERATED_BODY()

	/** flame, smoke or mist. */
	UPROPERTY() FString Kind;
	UPROPERTY() TArray<double> At;
	UPROPERTY() double Size = 100.0;
	UPROPERTY() TArray<double> Color;
};

USTRUCT()
struct FRPGStageBlocker
{
	GENERATED_BODY()

	UPROPERTY() TArray<double> Min;
	UPROPERTY() TArray<double> Max;
};

USTRUCT()
struct FRPGStageCamera
{
	GENERATED_BODY()

	UPROPERTY() float Pitch = 42.f;
	UPROPERTY() float Fov = 35.f;
	UPROPERTY() float Arm = 3000.f;
	/** How far up the screen the camera looks past the player. */
	UPROPERTY() float Ahead = 0.f;
};

USTRUCT()
struct FRPGStageData
{
	GENERATED_BODY()

	UPROPERTY() TArray<FString> Parts;
	UPROPERTY() TArray<FRPGStageInstance> Instances;
	UPROPERTY() TArray<FRPGStageLight> Lights;
	UPROPERTY() TArray<FRPGStageEffect> Effects;
	UPROPERTY() TArray<FRPGStageBlocker> Blockers;
	UPROPERTY() FRPGStageCamera Camera;
	UPROPERTY() FRPGEncounterData Encounter;
	/** Solid ground, as groups of four: lowest X and Y, highest X and Y. */
	UPROPERTY() TArray<double> Floors;
	/** Middle of the boss arena. */
	UPROPERTY() TArray<double> Ritual;

	/** False if there is no such file, which is the case for generated zones. */
	static bool Load(FName ZoneId, FRPGStageData& Out);
};

/** Builds a stage as components of the zone generator, and animates its lights. */
class FRPGStageBuilder
{
public:
	/** Adds every component it creates to OutComponents, which owns them. */
	void Build(AActor& Owner, const FRPGStageData& Data, FName ZoneId, TArray<TObjectPtr<USceneComponent>>& OutComponents);
	void Tick(double Time);
	void Reset();

	/** The ritual circle and its light, if this stage has them. */
	UMaterialInstanceDynamic* GetCircle() const { return Circle.Get(); }
	UPointLightComponent* GetCircleLight() const { return CircleLight.Get(); }

private:
	struct FFlame
	{
		TWeakObjectPtr<UPointLightComponent> Light;
		float Candelas = 0.f;
		float Flicker = 0.f;
		float Phase = 0.f;
	};
	TArray<FFlame> Flames;
	TWeakObjectPtr<UMaterialInstanceDynamic> Circle;
	TWeakObjectPtr<UPointLightComponent> CircleLight;
};
