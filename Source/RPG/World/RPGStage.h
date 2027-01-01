#pragma once

#include "CoreMinimal.h"
#include "World/RPGEncounterComponent.h"
#include "RPGStage.generated.h"

class UBoxComponent;
class UMaterialInstanceDynamic;
class UMaterialParameterCollection;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMeshComponent;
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
	/** Thousands of the same model, such as grass. Six numbers for each: X, Y, Z, yaw, scale, and tone from 0 to 2. Replaces the values above. */
	UPROPERTY() TArray<float> Many;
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

/** Something small that drifts, flies or falls around the player. One entry of Life in LOOK. */
USTRUCT()
struct FRPGStageLife
{
	GENERATED_BODY()

	/** Leaves, Ash, Fireflies, Drips or Mist. */
	UPROPERTY() FString Kind;
	/** How many there are around the player at the same time. Drips: how many fall in a second. */
	UPROPERTY() int32 Count = 20;
	UPROPERTY() float Scale = 1.f;
	UPROPERTY() float Opacity = 1.f;
	UPROPERTY() TArray<double> Color;
	/** Drops of blood instead of water. */
	UPROPERTY() bool Blood = false;
	/** Only in this part of the stage: lowest X and Y, highest X and Y. Everywhere without it. */
	UPROPERTY() TArray<double> Area;
};

/** The light and the air of a stage. LOOK in its Blender file overrides single values. */
USTRUCT()
struct FRPGStageLook
{
	GENERATED_BODY()

	/** Moonlight: it draws edges, long shadows and shafts in the haze. */
	UPROPERTY() float MoonPitch = -40.f;
	UPROPERTY() float MoonYaw = 148.f;
	UPROPERTY() float Moon = 5.2f;
	UPROPERTY() TArray<double> MoonColor = { 0.6, 0.74, 1.0 };
	/** Light without shadows that keeps the dark parts blue and readable. */
	UPROPERTY() float Fill = 1.3f;
	UPROPERTY() float Sky = 6.f;
	UPROPERTY() float Exposure = 0.4f;
	/** How thick the air is, and how much of the moon and of each flame it catches. */
	UPROPERTY() float Haze = 0.016f;
	UPROPERTY() TArray<double> HazeColor = { 0.03, 0.05, 0.11 };
	UPROPERTY() float MoonShafts = 4.f;
	UPROPERTY() float LightShafts = 3.f;
	/** Multiplies the light of flames and lamps. */
	UPROPERTY() float Lamps = 1.f;
	UPROPERTY() float Bloom = 1.1f;
	/** Star-shaped glare around everything very bright. */
	UPROPERTY() bool Glare = true;
	UPROPERTY() float LensFlare = 0.35f;
	UPROPERTY() float Vignette = 0.5f;
	/** Softness of what is far in front of or behind the player, like a photograph of a model. 0 keeps everything sharp. */
	UPROPERTY() float Blur = 1.f;
	/** Tint of the darkest and of the brightest parts. */
	UPROPERTY() TArray<double> ShadowTint = { 0.94, 0.97, 1.1 };
	UPROPERTY() TArray<double> LightTint = { 1.05, 1.0, 0.94 };
	/** Soft discs of light around flames and lamps. 0 for none. */
	UPROPERTY() float Halos = 1.f;
	/** Tiny things that drift through the mist. */
	UPROPERTY() float Motes = 1.f;
	UPROPERTY() TArray<double> MoteColor = { 1.0, 0.8, 0.5 };
	UPROPERTY() TArray<FRPGStageLife> Life;
	/** Direction and speed of the air in cm per second, for everything in Life. */
	UPROPERTY() TArray<double> Wind = { 7.0, 20.0, 0.0 };
	/** How many moths circle a lamp, and how often it spits sparks. 0 for none. */
	UPROPERTY() float Moths = 1.f;
	UPROPERTY() float Sparks = 1.f;
	/** How many of the dead have crows on them. They fly up when a fight begins. 0 for none. */
	UPROPERTY() float Crows = 1.f;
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
	UPROPERTY() FRPGStageLook Look;
	UPROPERTY() FRPGEncounterData Encounter;
	/** Solid ground, as groups of four: lowest X and Y, highest X and Y. */
	UPROPERTY() TArray<double> Floors;
	/** Middle of the boss arena. */
	UPROPERTY() TArray<double> Ritual;
	/** A stage without art, for tests: its ground and blockers are drawn as grey boxes. */
	UPROPERTY() bool Grey = false;

	/** False if there is no such file, which is the case for generated zones. */
	static bool Load(FName ZoneId, FRPGStageData& Out);
};

/** Builds a stage as components of the zone generator, and animates its lights. */
class FRPGStageBuilder
{
public:
	/** Adds every component it creates to OutComponents, which owns them. */
	void Build(AActor& Owner, const FRPGStageData& Data, FName ZoneId, TArray<TObjectPtr<USceneComponent>>& OutComponents);
	/** Lets the flames dance and tells the plants where the player is. */
	void Tick(double Time);
	/** An empty or unknown name does nothing. */
	void HidePart(const FString& Part);
	void Reset();

	/** The ritual circle and its light, if this stage has them. */
	UMaterialInstanceDynamic* GetCircle() const { return Circle.Get(); }
	UPointLightComponent* GetCircleLight() const { return CircleLight.Get(); }

private:
	void AddLife(class ARPGFXField& Field, const FRPGStageData& Data);

	struct FFlame
	{
		TWeakObjectPtr<UPointLightComponent> Light;
		float Candelas = 0.f;
		float Flicker = 0.f;
		float Phase = 0.f;
	};
	TArray<FFlame> Flames;
	/** For the world, whose materials have to know about the player. */
	TWeakObjectPtr<AActor> Zone;
	/** MPC_Stage. Null as long as the materials of the stages have not been made. */
	TWeakObjectPtr<UMaterialParameterCollection> Values;
	/** Fights that have not begun yet: where the player starts them, and where crows take fright. */
	struct FAlarm
	{
		FBox2D Trigger;
		FBox2D Court;
	};
	TArray<FAlarm> Alarms;
	/** The large meshes of the stage, by name. */
	TMap<FString, TWeakObjectPtr<UStaticMeshComponent>> Parts;
	TWeakObjectPtr<UMaterialInstanceDynamic> Circle;
	TWeakObjectPtr<UPointLightComponent> CircleLight;
};
