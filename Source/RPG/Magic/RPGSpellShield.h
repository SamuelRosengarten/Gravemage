#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGSpellShield.generated.h"

class UStaticMeshComponent;

/**
 * Owns one shield on the caster: sets it, orbits shards while it holds, and clears it when time runs out.
 * A fused shield shoots or strikes back while it holds and releases the rest of its payloads when it ends.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGSpellShield : public AActor
{
	GENERATED_BODY()

public:
	ARPGSpellShield();

	/** Creates the shield. The same spell restarts the one that is still up, another spell replaces it. */
	static ARPGSpellShield* Raise(AActor* InBearer, const FRPGSpellCast& InSpell, float Amount);

	virtual void Tick(float DeltaSeconds) override;

private:
	void Restart(float Amount, float Duration);
	void BuildVisual(const FRPGSpellCast& InSpell);
	void Finish(bool bBroken);
	/** Leaves without a bang, for a shield that another one replaces. */
	void Dismiss();
	void TickPayloads(bool bWasHit);
	void ReleaseEndPayloads();

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Bubble;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shards;

	FRPGSpellCast Spell;
	/** Ages, by payload. */
	TArray<float> NextPayload;
	TWeakObjectPtr<AActor> Bearer;
	FLinearColor ShieldColor = FLinearColor::White;
	float Remaining = 0.f;
	float Age = 0.f;
	float LastAmount = 0.f;
	/** Damage taken since it was raised. */
	float Absorbed = 0.f;
	/** Relative to the normal bubble. */
	float SizeScale = 1.f;
	/** 1 just after absorbing a hit, fading to 0. */
	float HitPulse = 0.f;
	bool bFinished = false;
};
