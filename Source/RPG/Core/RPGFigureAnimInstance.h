#pragma once

#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "CoreMinimal.h"
#include "RPGFigureAnimInstance.generated.h"

class UAnimSequence;

/** What a body shows: a loop, the loop it comes from, a clip laid over both, and where it looks. Times are in seconds of each clip. */
struct FRPGFigurePose
{
	const UAnimSequence* Loop = nullptr;
	double LoopTime = 0.0;
	/** Fades out while FromWeight goes from 1 to 0. */
	const UAnimSequence* From = nullptr;
	double FromTime = 0.0;
	float FromWeight = 0.f;
	const UAnimSequence* Act = nullptr;
	double ActTime = 0.0;
	float ActWeight = 0.f;
	/** Of the head, against the body of the clip. A third of it is taken by the chest. */
	FRotator Look = FRotator::ZeroRotator;
};

USTRUCT()
struct FRPGFigureProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FRPGFigureProxy() = default;
	explicit FRPGFigureProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

	FRPGFigurePose Pose;
};

/**
 * Plays the clips of a body with soft changes between them and lets it look around, for the time the player sees it up close.
 * In the game itself URPGVisualComponent plays clips one at a time. It sets Pose in every frame and keeps the clips alive.
 */
UCLASS(Transient, NotBlueprintable)
class RPG_API URPGFigureAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
	FRPGFigurePose Pose;

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FRPGFigureProxy(this); }
	virtual void DestroyAnimInstanceProxy(FAnimInstanceProxy* InProxy) override { delete InProxy; }
};
