#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtAssassin.generated.h"

/**
 * Shadow. With somebody under the cursor one press steps behind them, and while walking away from them, or with nobody there, it steps out of
 * the fight. Either way the assassin is in the shadow for a moment. The first blow from there ends it, and into a back it strikes a second time,
 * hard enough to execute. A second press in the shadow steps once more. A wound taken in the shadow is deeper and ends it. Killing from
 * the shadow makes it ready sooner.
 *
 * Paths: AssassinThroat cannot step away, but its stab kills the wounded at once and a kill throws it back into the shadow. AssassinDouble leaves
 * a shade where it stood: the second press goes back to it, and the place that is left bursts. AssassinPlague stays in the shadow through
 * its blows and poisons everybody it cuts, but has no stab.
 */
UCLASS()
class RPG_API URPGArtAssassin : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual bool GoesOn() const override;
	virtual void OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnKill(const FRPGEnemyKilledEvent& Event) override;
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float GetBotHold(const FRPGArtMoment& Moment) const override;

	/** An actor tag of the player in the shadow, for enemies that look for somebody to follow. */
	static const FName Unseen;

private:
	bool StepBehind(AActor& Prey);
	bool StepAway(const FVector& Wanted);
	bool StepBack();
	/** To a place on free ground. False when there is none. */
	bool StepTo(const FVector& Spot);
	void EnterShadow(float Share);
	void LeaveShadow();
	void Stab(AActor& Victim);
	/** What is left behind at a place, by path and tree. */
	void LeaveSmoke(const FVector& Ground);
	double Now() const;

	bool bShadow = false;
	double ShadowEnds = -1000.0;
	/** Nothing hurts during the step itself. */
	double StepEnds = -1000.0;
	int32 StepsLeft = 0;
	double StabbedAt = -1000.0;
	double NextPuff = 0.0;
	double NextCut = 0.0;
	/** Of the double. */
	FVector Shade = FVector::ZeroVector;
	double ShadeEnds = -1000.0;
	/** How often a shade is left behind once more on the way back. */
	int32 ShadesLeft = 0;
	TArray<FRPGFXHandle> Wisps;
};
