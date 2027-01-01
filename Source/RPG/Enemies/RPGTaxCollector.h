#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGWandererCharacter.h"
#include "RPGTaxCollector.generated.h"

/**
 * Takes a third of the gold and a potion, bows, and runs. He knows the corners of the land, but he is too proud not to look back: when the
 * player is far behind he stops and counts. Every blow shakes coins out of him. At the end of his way, or when he is caught, he fights
 * with his strongbox on a chain: when he has thrown it, it lies there shining for a moment, and a blow then makes it spring open.
 * Whoever gives up the chase meets him again in the same night, and he has more then.
 */
UCLASS()
class RPG_API ARPGTaxCollector : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	virtual ERPGWandererSign GetSign() const override;
	virtual bool IsRunningAway() const override { return Mood == EMood::Runs && State == ERPGEnemyState::Chase; }

	virtual void BeginPlay() override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual bool ShouldKeepFighting() const override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void TickMove(float DeltaSeconds) override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;

private:
	enum EMove : int32 { Grab, Bow, Swing, Throw, Pages };
	enum class EMood : uint8
	{
		/** Wants to reach into the player's pocket. */
		Hunts,
		Runs,
		/** There is no way out, or he has given up looking for one. */
		Cornered
	};

	void TickHunt(float DeltaSeconds);
	void TickRun(float DeltaSeconds);
	void TickCornered(float DeltaSeconds);
	void TryGrab();
	void StartRunning();
	void StandAndFight();
	void Escape();
	/** Points to run to, one after the other, never through the arms of the player. */
	void PlanRoute();
	void SetPace(float Pace);
	/** This share of the purse falls out. */
	void Spill(float Share, int32 Least, const FVector& Way);
	/** The strongbox on its way out, where it lies, and on its way back. Alpha is the share of the lane. */
	void ShowBox(float Alpha);
	void HideBox();

	/** What flies, while the one in his hand is hidden. */
	UPROPERTY(Transient) TObjectPtr<URPGVisualComponent> Box;
	FVector BoxFrom = FVector::ZeroVector;

	EMood Mood = EMood::Hunts;
	TArray<FVector> Route;
	int32 Misses = 0;
	float RunSince = 0.f;
	float HealthAtRun = 0.f;
	float StumbleUntil = 0.f;
	/** On the clock: since when the player is far behind, or close enough to hold him. Negative otherwise. */
	float LostSince = -1.f;
	float CaughtSince = -1.f;
	float NextSpill = 0.f;
	float NextCount = 0.f;
	bool bRanAgain = false;
	bool bBoxStruck = false;
};
