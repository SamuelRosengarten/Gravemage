#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "RPGFrostSlowComponent.generated.h"

/**
 * Temporarily slows the actor it sits on through CustomTimeDilation, then puts it back to 1 and removes itself.
 * Other systems may drive the same value for hit-stop: anything slower than this slow is left alone until it ends.
 */
UCLASS()
class RPG_API URPGFrostSlowComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGFrostSlowComponent();

	/** Slows Victim, or refreshes the slow it already has. */
	static void Apply(AActor* Victim, float Duration, const FLinearColor& Color);

	/** Stops Victim almost completely for FreezeDuration, then slows it for a while. Heavy bodies are only slowed. */
	static void Freeze(AActor* Victim, float FreezeDuration, const FLinearColor& Color);

	static bool IsSlowed(const AActor* Actor);

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** The time scale that the victim should have now. */
	float GetWantedFactor(double Now) const;

	FLinearColor ShardColor = FLinearColor::White;
	/** World times, because this component's own delta time is slowed too. */
	double ExpireTime = 0.0;
	double ReleaseDeadline = 0.0;
	double NextShardTime = 0.0;
	double FreezeUntil = 0.0;
	float SlowFactor = 1.f;
	/** What this component set last. Anything slower belongs to someone else. */
	float AppliedFactor = 1.f;
};
