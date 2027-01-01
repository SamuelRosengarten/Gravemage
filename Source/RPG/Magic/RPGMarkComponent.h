#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGMarkComponent.generated.h"

class USceneComponent;

/**
 * Sits on an enemy and remembers a share of what the player does to it. Bursts when the enemy dies or the time is up, whichever comes
 * first, and then releases what a merged mark carries. One enemy has one mark: a new one takes over what the old one remembers.
 */
UCLASS()
class RPG_API URPGMarkComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGMarkComponent();

	static void Apply(AActor* Victim, const FRPGSpellCast& Spell);
	/** The burst alone, for a mark that found nobody. */
	static void Burst(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, float Stored);

	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Begin(const FRPGSpellCast& InSpell);
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);
	/** Bursts in a moment, because the killer may be in the middle of its own hits, and leaves. */
	void Finish();

	/** Floats over the head. The picture hangs on it. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Sign;

	FRPGSpellCast Spell;
	float Stored = 0.f;
	/** World time, because frost slows the victim's own. */
	double ExpireTime = 0.0;
	bool bFinished = false;
};
