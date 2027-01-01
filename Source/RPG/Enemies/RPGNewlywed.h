#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGWandererCharacter.h"
#include "RPGNewlywed.generated.h"

/**
 * One of a hanged couple, tied together by the rope that hanged them. They dance with the player between them, and the rope does the rest:
 * pulled tight it cuts, in a waltz it sweeps, and one throws the other on it. Whoever flies shines: a blow then swings them around the
 * thrower until both are tied up. A pillar in the way does the same.
 *
 * Who loses all health only lies down. When the other one falls within six seconds both are dead, otherwise it takes over the strength.
 *
 * The bride is the one that the world knows. She brings the groom along, and she is the last to be counted as dead. One of them leads:
 * it decides, and moves both.
 */
UCLASS()
class RPG_API ARPGNewlywed : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	virtual ERPGWandererSign GetSign() const override;
	virtual float GetSecondsToStrike() const override;
	virtual bool IsDown() const override { return bDown; }

	virtual void SetCampOrders(const FRPGCampOrders& InOrders) override;
	virtual void Alert() override;
	virtual void Strengthen(float HealthScale, float DamageScale, float XPScale) override;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual bool ShouldKeepFighting() const override;
	virtual bool TickRest(float DeltaSeconds) override;
	virtual void TickFight(float DeltaSeconds) override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void TickWarning(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void TickMove(float DeltaSeconds) override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;
	virtual void FilterDamage(const FRPGDamageInfo& Info, float& Amount) override;

private:
	enum EMove : int32 { Cut, Throw, Waltz, Lash, Embrace };
	enum class EFlight : uint8 { None, Flies, Stretched, Wraps, WindsUp };

	bool IsBride() const;
	/** The other one cannot dance: dead, lying down, or never there. */
	bool IsAlone() const;
	/** The one that decides for both. */
	const ARPGNewlywed* GetLeader() const { return bLeads || !Partner.IsValid() ? this : Partner.Get(); }

	// Both together, called on the one that leads
	void TickDance(float DeltaSeconds);
	void TickAlone(float DeltaSeconds);
	void BeginThrow();
	void TickThrow(float DeltaSeconds);
	void TickWaltz(float DeltaSeconds);
	void EndDance(float StandSeconds, float PauseSeconds);
	/** Tied up: to each other, or to something that stood in the way. */
	void TieUp(float Seconds, const FVector& Where);
	void DrawRope();

	// One of them
	/** Past every body, but not through walls. Height is above the ground. */
	void Carry(const FVector& Ground, float Height);
	void Land();
	void Fall();
	void TickDown();
	void Inherit();
	void GetUp();
	void DieForGood();

	TWeakObjectPtr<ARPGNewlywed> Partner;
	bool bLeads = false;
	bool bCarried = false;

	// Of the one that leads
	TWeakObjectPtr<ARPGNewlywed> Thrown;
	EFlight Flight = EFlight::None;
	float FlightSince = 0.f;
	FVector FlightFrom = FVector::ZeroVector;
	FVector Middle = FVector::ZeroVector;
	float DanceYaw = 0.f;
	float DanceWay = 1.f;
	float NextTouch = 0.f;
	int32 Dances = 0;
	bool bTouched = false;

	// Lying down
	bool bFalls = false;
	bool bDown = false;
	/** The other one has taken everything. It never gets up again. */
	bool bSpent = false;
	bool bForGood = false;
	bool bInherited = false;
	float DownSince = 0.f;
	/** Until then the rope is wound around both, on the clock. */
	float TiedUntil = 0.f;
	/** Set when somebody was struck in the air. */
	bool bStruckInFlight = false;
};
