#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGTypes.h"
#include "RPGBurnComponent.generated.h"

/**
 * Burning, poison and bleeding. A victim has at most one of each: a new one refreshes the old one, so nothing stacks without end.
 */
UCLASS()
class RPG_API URPGBurnComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGBurnComponent();

	/** Hit is the blow that caused it. TotalDamage is spread over the whole effect. */
	static void Apply(AActor* Victim, const FRPGDamageInfo& Hit, ERPGElement Element, float TotalDamage);

	/** Burns, bleeds or is poisoned. */
	static bool IsAiling(const AActor* Actor);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	struct FAilment
	{
		FRPGDamageInfo TickDamage;
		/** World times, because the victim's own time may be slowed by frost. */
		double ExpireTime = 0.0;
		double NextTickTime = 0.0;
	};

	/** One per element. */
	TArray<FAilment> Ailments;
};
