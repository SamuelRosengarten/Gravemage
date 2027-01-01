#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGSpellProjectile.generated.h"

class USceneComponent;
class USphereComponent;
class UStaticMeshComponent;

/**
 * Everything that a wand throws. The row's Path decides how it travels:
 *   Straight, Homing   until an enemy, a wall or the end of its range, then it hits everything within Radius
 *   Returning          through everything, out and back to the caster
 *   Furrow             invisible, along the ground, with something bursting out of it every few steps
 * On the way or at the end it releases the payloads of a fused attack.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGSpellProjectile : public AActor
{
	GENERATED_BODY()

public:
	ARPGSpellProjectile();

	/** More projectiles than this are never alive at once. The mage's own casts have some room that other sources cannot take. */
	static constexpr int32 MaxLive = 72;
	static constexpr int32 MaxLiveSecondary = 48;

	/** Ignored is flown through. bSecondary marks projectiles that were not cast by the mage directly. Null when there are too many. */
	static ARPGSpellProjectile* Launch(UWorld* World, const FRPGSpellCast& InSpell, const FVector& Location, const FVector& InDirection,
		AActor* Ignored = nullptr, bool bSecondary = false);

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void Begin(const FRPGSpellCast& InSpell, const FVector& InDirection);
	void BuildVisual();
	void BuildThrownWeapon(float Scale);
	void TickFlight(float DeltaSeconds);
	void TickFurrow(float DeltaSeconds);

	/** Turns towards the nearest enemy that was not hit yet. */
	void Steer(float DeltaSeconds);
	/** Starts the way back. Everything can be hit once more. */
	void TurnBack();
	void Impact(const FVector& Location, AActor* DirectHit);
	void Erupt(const FVector& Ground);
	void ReleasePayloads(const FVector& Location, AActor* DirectHit);
	void Explode(const FVector& Location, AActor* DirectHit);
	void Split(const FVector& Location, AActor* DirectHit);
	/** Repeats the impact after the projectile is gone. */
	void ScheduleEchoes(const FVector& Location) const;

	/** Only marks the actor as a projectile for other systems. Hits come from sweeps in Tick. */
	UPROPERTY(VisibleAnywhere, Category = "Spell") TObjectPtr<USphereComponent> Collision;
	/** The sculpted bone or arm, for spells that throw one. */
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Model;
	/** Carries the shapes of a thrown weapon and turns them. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Thrown;

	static int32 LiveCount;

	FRPGSpellCast Spell;
	/** Enemies that this projectile flies through. */
	TArray<TWeakObjectPtr<AActor>> Passed;
	FVector Direction = FVector::ForwardVector;
	float BodySize = 30.f;
	float Travelled = 0.f;
	/** Furrows: distance of the next eruption. */
	float NextEruption = 0.f;
	int32 Eruptions = 0;
	int32 PiercesLeft = 0;
	/** How many more hits release the payloads. */
	int32 ReleasesLeft = 1;
	ERPGSpellPath Path = ERPGSpellPath::Straight;
	/** A severed arm hangs on a tendon, but only the one that the mage threw. */
	bool bTendon = false;
	bool bSmall = false;
	bool bComingBack = false;
	bool bFinished = false;
};
