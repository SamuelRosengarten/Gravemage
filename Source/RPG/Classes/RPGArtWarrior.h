#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtWarrior.generated.h"

/**
 * Rage. Blows given and wounds taken raise it, in three stages, and it fades when the fight is over. A tap spends it in one great blow: a wide
 * cleave, a slam, or a leap that breaks whoever is under it. The blow is raised for a long time and cannot be taken back once it falls. Held, the
 * key sets the rage on fire: faster and harder blows until it has burnt down, but every wound is deeper and the breath is gone afterwards.
 * While it burns a tap ends it with the great blow of the stage that is left.
 *
 * Paths: WarriorTally gets most of the rage back when the great blow kills or meets somebody on the knees, and cannot burn. WarriorPyre only
 * burns: for as long as blows land, on the warrior's own life. WarriorScars takes half the harm while the blow is raised and gives it back.
 */
UCLASS()
class RPG_API URPGArtWarrior : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual void Release(float Held) override;
	virtual bool GoesOn() const override { return bBurns; }
	virtual void OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnKill(const FRPGEnemyKilledEvent& Event) override;
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) override;
	virtual void OnRoll() override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float GetBotHold(const FRPGArtMoment& Moment) const override;

private:
	int32 GetStage() const;
	void AddRage(float Amount);
	void Raise();
	void Fall();
	void EndRaise();
	void Ignite();
	/** It is neither a tap nor a held key any more. */
	void StopDeciding();
	void TickFire(float DeltaTime);
	/** bBurntDown: by itself, and not by a blow or a fall. */
	void PutOut(bool bBurntDown);
	void Quench();
	void ShowStage();
	/** What the great blow earned by killing or executing, once for each. */
	void Reward();

	float Rage = 0.f;
	/** Of all life, taken while the blow was raised. */
	float Taken = 0.f;
	float PyreOwed = 0.f;
	int32 Raised = 0;
	int32 Shown = 0;
	bool bBurns = false;
	bool bRewarded = true;
	int32 BurnStage = 0;
	/** The key is down, and nobody knows yet whether it is a tap. Negative for not. */
	double DecidesAt = -1.0;
	double FallsAt = -1.0;
	double LastFight = -1000.0;
	double LastBlow = -1000.0;
	double FellAt = -1000.0;
	TArray<FRPGFXHandle> Flames;
};
