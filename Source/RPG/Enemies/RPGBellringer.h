#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGWandererCharacter.h"
#include "RPGBellringer.generated.h"

/**
 * A hunchback with a church bell on his back. Each toll is a wave over the ground and wakes three of the dead. The bell swings three times
 * before, and on the last swing it hangs in the air and shines: a blow in that moment rings it back. Then whatever he woke falls down
 * again, and he does not know where he is for a while. Striking the bell too early only makes that moment shorter.
 */
UCLASS()
class RPG_API ARPGBellringer : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	virtual ERPGWandererSign GetSign() const override;
	virtual float GetSecondsToStrike() const override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void TickWarning(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;
	virtual void FilterDamage(const FRPGDamageInfo& Info, float& Amount) override;

private:
	enum EMove : int32 { Toll, Slam, Clapper };

	/** In the seconds of the wind-up. */
	float GetMomentStart() const;
	FVector GetBellPlace() const;
	void WakeTheDead();
	void DropTheDead();
	void RingBack();

	TArray<TWeakObjectPtr<ARPGEnemyCharacter>> Woken;
	float NextToll = 0.f;
	int32 EarlyBlows = 0;
	int32 Swings = 0;
	bool bRungBack = false;
};
