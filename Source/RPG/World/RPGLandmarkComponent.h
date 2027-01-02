#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "World/RPGStage.h"
#include "RPGLandmarkComponent.generated.h"

class URPGCampEncounterComponent;
class URPGOpenWorldComponent;
class URPGWorldProgressComponent;

enum class ERPGLandmark : uint8
{
	Watchfire,
	Chest,
	Shrine
};

USTRUCT()
struct FRPGLandmark
{
	GENERATED_BODY()

	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Scenery;

	ERPGLandmark Kind = ERPGLandmark::Watchfire;
	FName Id;
	FString Name;
	/** Of a chest. */
	FName Loot;
	int32 Place = 0;
	FVector2D At = FVector2D::ZeroVector;
	/** Where somebody stands who wakes up or arrives here. */
	FVector2D Stand = FVector2D::ZeroVector;
	FRPGStageBuilder Builder;
	bool bShown = false;
	/** Lit, opened or used, when its models were last made. */
	bool bShownDone = false;
};

/**
 * What can be found in an open world. Nothing needs a key: a watchfire is lit, a chest opened and a shrine used by walking up to it,
 * and whoever stays at a burning watchfire for a moment rests there.
 */
UCLASS()
class RPG_API URPGLandmarkComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGLandmarkComponent();

	void StartWorld(URPGOpenWorldComponent& InWorld, URPGCampEncounterComponent& InCamps);
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Every one, lit or not. */
	const TArray<FRPGLandmark>& GetLandmarks() const { return Landmarks; }
	bool IsDone(const FRPGLandmark& Landmark) const;
	/** Where one stands at a watchfire, also before StartWorld. False for an unknown one. */
	static bool FindStand(const URPGOpenWorldComponent& InWorld, FName FireId, FVector2D& OutPoint);

private:
	void Show(FRPGLandmark& Landmark, bool bDone);
	void Hide(FRPGLandmark& Landmark);
	void Reach(const FRPGLandmark& Landmark, APawn& Player);
	/** Health, the camps, the place to wake up, and the save. */
	void Rest(const FRPGLandmark& Fire, APawn& Player);
	void Announce(const FText& Text) const;
	URPGWorldProgressComponent* FindProgress() const;

	UPROPERTY(Transient) TObjectPtr<URPGOpenWorldComponent> World;
	UPROPERTY(Transient) TObjectPtr<URPGCampEncounterComponent> Camps;
	UPROPERTY(Transient) TArray<FRPGLandmark> Landmarks;
	/** Their few models stay in memory. */
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> Kept;

	/** The fire the player stands at, and for how long. */
	FName Near;
	float Stayed = 0.f;
	bool bRested = false;
	/** Asked for in the window. Resting again at the same fire is allowed then. */
	bool bWantsRest = false;
	/** The player has died, and has not reached a fire since. */
	bool bWoke = false;
};
