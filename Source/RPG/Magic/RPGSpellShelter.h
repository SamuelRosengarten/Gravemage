#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGSpellShelter.generated.h"

/**
 * A place that protects the player who stands in it, and hurts enemies who do. With a Ward of 1 every blow misses: that is smoke, and
 * the first attack out of it is always critical. Less is a banner, or whatever the row's Body says.
 * A merged one keeps sending what flies or thrusts at the nearest enemy and lets the rest go when it ends.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGSpellShelter : public AActor
{
	GENERATED_BODY()

public:
	ARPGSpellShelter();

	/** One of the player's own at a time, and one that something else opened. A new one ends the old one. */
	static ARPGSpellShelter* Open(UWorld* World, const FRPGSpellCast& InSpell, const FVector& Location, bool bSecondary = false);

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void Begin(const FRPGSpellCast& InSpell);
	void Finish();
	void TickPayloads();
	/** Lets the blow miss, or takes its share off it. */
	void HandleFilter(const FRPGDamageInfo& Info, float& Amount);
	bool IsInside(const AActor* Actor) const;
	bool IsSmoke() const { return Spell.Row.Ward >= 1.f; }

	FRPGSpellCast Spell;
	/** Ages, by payload. */
	TArray<float> NextPayload;
	float Age = 0.f;
	float NextTick = 0.f;
	float NextPuff = 0.f;
	float NextMiss = 0.f;
	bool bLoose = false;
	bool bFinished = false;
};
