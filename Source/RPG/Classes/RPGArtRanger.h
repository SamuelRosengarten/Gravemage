#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtRanger.generated.h"

class ARPGDashTrap;

/**
 * The hunter's eye. Held, the next arrow grows and a weak spot wanders over the body of whoever is aimed at: a shot whose line goes through
 * it is critical and breaks their stance. Aiming costs energy and nearly stops the feet, and a wound or a roll ends it. A tap leaves a trap.
 */
UCLASS(Transient)
class RPG_API URPGArtRanger : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual void Release(float Held) override;
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnRoll() override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float WantsKey(const AActor& Prey) const override;

private:
	void StopAiming();
	void Shoot();
	bool LayTrap();
	int32 CountTraps() const;
	void TickSpot();
	void HideSpot();
	void TickHawk();
	/** Where it is on the body now, seen from the player. */
	FVector GetSpot(const AActor& Prey) const;

	UPROPERTY(Transient) TArray<TObjectPtr<ARPGDashTrap>> Traps;

	TWeakObjectPtr<AActor> Quarry;
	FRPGFXHandle SpotSign;
	/** 0 to 1. */
	float Focus = 0.f;
	double PressedAt = -1.0;
	double FreeUntil = -1.0;
	double RefusedAt = -1000.0;
	bool bAims = false;

	TWeakObjectPtr<AActor> HawkPrey;
	int32 HawkDives = 0;
	double NextDive = 0.0;
};
