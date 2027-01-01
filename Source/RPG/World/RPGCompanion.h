#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "RPGCompanion.generated.h"

class URPGVisualComponent;

/**
 * Somebody who fights at the player's side for a while. First they hang from a rope and wait to be cut down. Enemies take no notice of
 * them, so they cannot die, and they stand in nobody's way.
 */
UCLASS()
class RPG_API ARPGCompanion : public ACharacter
{
	GENERATED_BODY()

public:
	ARPGCompanion();

	/** Call it once, right after spawning. WeaponId is a row of Items.json. */
	void Hang(FName VisualId, FName WeaponId);
	void CutDown();
	/** Nobody came in time. */
	void Die();
	bool IsHanging() const { return Step == EStep::Hangs; }

	virtual void Tick(float DeltaSeconds) override;

	/** Puts a weapon into the hands of any body, the way the player holds it. */
	static void GiveWeapon(AActor& Holder, FName WeaponId);

private:
	enum class EStep : uint8 { Hangs, Fights, Dead };

	/** The closest enemy that is awake. */
	AActor* FindFoe(const APawn& Player) const;
	void Strike();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Visual;

	EStep Step = EStep::Hangs;
	TWeakObjectPtr<AActor> Foe;
	FName Weapon;
	float NextLook = 0.f;
	float NextStrike = 0.f;
	/** Seconds until the blow that has begun lands. Negative without one. */
	float Lands = -1.f;
	float Age = 0.f;
};
