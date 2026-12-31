#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCombat.h"
#include "GameFramework/Actor.h"
#include "RPGEnemyProjectile.generated.h"

class USphereComponent;

/** Straight, dodgeable shot. Flies through other enemies, stops on props and hits the player once. */
UCLASS(NotPlaceable)
class RPG_API ARPGEnemyProjectile : public AActor
{
	GENERATED_BODY()

public:
	ARPGEnemyProjectile();

	static ARPGEnemyProjectile* Fire(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location, const FVector& InDirection,
		float InSpeed, float InRadius, float InRange);

	virtual void Tick(float DeltaSeconds) override;

	const FVector& GetDirection() const { return Direction; }
	float GetSpeed() const { return Speed; }
	float GetHitRadius() const { return HitRadius; }

private:
	void BuildVisual();
	/** Sparks and splinters where it ends. A shot that only runs out of range fades quietly. */
	void Break();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USphereComponent> Sphere;

	FRPGEnemyAttack Attack;
	FVector Direction = FVector::ForwardVector;
	float Speed = 900.f;
	float HitRadius = 20.f;
	float RemainingRange = 1000.f;
	/** Set once the player has dashed through it. */
	bool bDodged = false;
};
