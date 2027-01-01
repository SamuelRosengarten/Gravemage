#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RPGEnemyRopeComponent.generated.h"

class UInstancedStaticMeshComponent;

/** A rope or a chain between two points of the world, drawn anew whenever Draw is called. Has no collision and hurts nobody. */
UCLASS()
class RPG_API URPGEnemyRopeComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URPGEnemyRopeComponent();

	/** Links instead of strands. Call it before the first Draw. */
	void SetChain(bool bInChain) { bChain = bInChain; }

	/** A thread that gives light in this colour, a little thicker than a rope, so that it is seen on a dark floor. Call it before the first Draw. */
	void SetThread(const FLinearColor& InGlow) { bThread = true; Glow = InGlow; }

	/** Sag is how far its middle hangs down. A loop with this radius lies around End, or none at 0. */
	void Draw(const FVector& Start, const FVector& End, float Sag = 0.f, float LoopRadius = 0.f);
	void HideRope();

private:
	void AddStrand(const FVector& From, const FVector& To, float Width);
	void AddLink(const FVector& From, const FVector& To, bool bUpright);

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Strands;
	TArray<FTransform> Placed;
	bool bChain = false;
	bool bThread = false;
	FLinearColor Glow = FLinearColor::Black;
};
