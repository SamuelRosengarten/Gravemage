#pragma once

#include "Components/ActorComponent.h"
#include "CoreMinimal.h"

#include "RPGZoomComponent.generated.h"

/**
 * How far the player has zoomed out. An area sets its own view, this scales it, moves smoothly and is remembered between areas and games.
 * Further out the camera also looks down more steeply, so that the edge of an area stays out of the picture.
 */
UCLASS()
class RPG_API URPGZoomComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGZoomComponent();

	/** The view of the area, at zoom 1. Takes effect at once. */
	void SetBase(float InArm, float InPitch);
	/** Turns of the wheel. Positive is closer. */
	void AddSteps(float Steps);
	void SetZoom(float InZoom, bool bAtOnce);

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Apply();

	float BaseArm = 3000.f;
	float BasePitch = 42.f;
	float Current = 1.f;
	float Target = 1.f;
};
