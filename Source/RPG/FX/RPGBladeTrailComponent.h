#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FX/RPGFXBlades.h"
#include "RPGBladeTrailComponent.generated.h"

class URPGVisualComponent;

/** One swing that a trail is to follow. */
struct FRPGTrailPlan
{
	FRPGTrailStyle Style;
	/** From the grip to the tip, in cm. */
	float Length = 110.f;
	/** The air is cut a little further out than the steel reaches, in lengths. */
	float Stretch = 1.f;
	/** Seconds until the blade begins to swing, and how long it does. */
	float Delay = 0.f;
	float Seconds = 0.2f;
	bool bRight = true;
	bool bLeft = false;
};

/** Draws the trails of the weapons that a body really holds, from hilt to tip, for the player and for enemies. Sleeps between two swings. */
UCLASS()
class RPG_API URPGBladeTrailComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGBladeTrailComponent();

	/** The one of this actor, made when it is needed for the first time. */
	static URPGBladeTrailComponent* FindOrAdd(AActor& Actor);

	/** Replaces the swing before it. False when there is no hand to follow, and then the caller draws the blow itself. */
	bool Begin(const FRPGTrailPlan& InPlan);
	void Stop();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	struct FHand
	{
		FVector Hilt = FVector::ZeroVector;
		FVector Tip = FVector::ZeroVector;
		bool bKnown = false;
	};

	const URPGVisualComponent* FindBody() const;
	void Follow(const URPGVisualComponent& Body, bool bLeft, FHand& Hand) const;

	FRPGTrailPlan Plan;
	FHand Right;
	FHand Left;
	float Elapsed = 0.f;
};
