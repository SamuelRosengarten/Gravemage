#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGOathBlade.generated.h"

class USceneComponent;

/** What the ghost of a weapon is made of. */
struct FRPGGhostLook
{
	/** Row of Items.json whose model it has. */
	FName LookId;
	/** Of the oath. */
	FLinearColor Color = FLinearColor::White;
};

/** The ghost of a weapon: falls from above, sweeps through the air or circles around the player. Oaths call it. */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGOathBlade : public AActor
{
	GENERATED_BODY()

public:
	ARPGOathBlade();

	/** Comes down on Prey, which it follows on the way, and breaks the ground with Blow. */
	static void Fall(UWorld* World, const FRPGSpellCast& Blow, const FRPGGhostLook& Look, const AActor& Prey);
	/** Only a picture: follows a cut around Center. */
	static void Sweep(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGGhostLook& Look);
	/** One of Count around InBearer, hitting everyone in its way with Blow until nobody calls Keep any more. */
	static ARPGOathBlade* Orbit(const FRPGSpellCast& Blow, const FRPGGhostLook& Look, AActor& InBearer, int32 Index, int32 Count);
	void Keep(const FRPGSpellCast& Blow, float Seconds);

	virtual void Tick(float DeltaSeconds) override;

private:
	enum class EMode : uint8
	{
		Fall,
		Stuck,
		Sweep,
		Orbit
	};

	static ARPGOathBlade* Make(UWorld* World, EMode InMode, const FVector& Location, const FRPGGhostLook& Look, float Scale);
	void TickFall(float DeltaSeconds);
	void TickOrbit(float DeltaSeconds);

	UPROPERTY(VisibleAnywhere, Category = "Oath") TObjectPtr<USceneComponent> Root;
	/** The weapon hangs on it, with its grip at the origin and its tip along +X. */
	UPROPERTY(VisibleAnywhere, Category = "Oath") TObjectPtr<USceneComponent> Pivot;

	FRPGSpellCast Spell;
	TWeakObjectPtr<const AActor> Target;
	TWeakObjectPtr<AActor> Bearer;
	/** Orbit: when each enemy can be hit again. */
	TMap<TWeakObjectPtr<AActor>, float> NextHit;
	EMode Mode = EMode::Sweep;
	FLinearColor Color = FLinearColor::White;
	float Size = 1.f;
	float Age = 0.f;
	float Until = 0.f;
	float StartYaw = 0.f;
	float EndYaw = 0.f;
};
