#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FX/RPGFXTypes.h"
#include "Magic/RPGMeleeCombat.h"
#include "RPGMeleeComponent.generated.h"

class ARPGMageCharacter;

/**
 * What the player's body does during the attacks of the swinging classes: steps into a blow, spins, runs through enemies, leaps and
 * raises a shield. The weapon belt pays for the attacks, times them and hands them over here.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGMeleeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGMeleeComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The wind-up: the arms go back, the feet slow down. */
	void WindUp(const FRPGSpellRow& Row, float Seconds);
	/** Every shape but the guard. */
	void Release(const FRPGSpellCast& Spell);

	/** Up for as long as HoldGuard is called with the same slot. Whatever it has stored goes back when it comes down. */
	void RaiseGuard(const FRPGSpellCast& Spell, int32 SlotIndex);
	void HoldGuard(int32 SlotIndex);
	void LowerGuard();
	bool IsGuarding() const { return Guard.bUp; }

	/** In the middle of a leap or a lunge. Nothing else can begin. */
	bool IsCarried() const { return Motion.bActive; }

	/** The next attack within Seconds is a critical one. */
	void GrantAmbush(float Seconds);
	/** Uses it up. */
	bool TakeAmbush();

private:
	/** The cuts of one swing that are still to come. */
	struct FFlurry
	{
		FRPGSpellCast Spell;
		int32 CutsLeft = 0;
		float NextCut = 0.f;
		bool bHeavy = false;
	};

	struct FSpin
	{
		FRPGSpellCast Spell;
		float Remaining = 0.f;
		float NextTick = 0.f;
		float NextPayload = 0.f;
		float Degrees = 0.f;
		bool bActive = false;
	};

	/** A leap or a lunge. */
	struct FMotion
	{
		FRPGSpellCast Spell;
		FVector Start = FVector::ZeroVector;
		FVector End = FVector::ZeroVector;
		float Elapsed = 0.f;
		float Duration = 0.f;
		RPGSpellCombat::FTargets Hit;
		TWeakObjectPtr<AActor> LastHit;
		bool bLeap = false;
		bool bActive = false;
	};

	struct FGuard
	{
		FRPGSpellCast Spell;
		int32 Slot = INDEX_NONE;
		double RaisedAt = 0.0;
		double HeldAt = 0.0;
		/** Damage that it took off the player, before armor. */
		float Stored = 0.f;
		/** 1 just after a block, fading to 0. */
		float Pulse = 0.f;
		bool bUp = false;
		FRPGFXHandle Arc;
	};

	void Swing(const FRPGSpellCast& Spell);
	void Cut(FFlurry& Flurry);
	void SlamAhead(const FRPGSpellCast& Spell);
	void Spin(const FRPGSpellCast& Spell);
	void EndSpin(bool bFinished);
	void Lunge(const FRPGSpellCast& Spell);
	void Leap(const FRPGSpellCast& Spell);
	void PlaceShelter(const FRPGSpellCast& Spell);
	void PlaceMark(const FRPGSpellCast& Spell);

	void BeginMotion(const FRPGSpellCast& Spell, const FVector& End, float Duration, bool bLeap);
	void EndMotion(bool bArrived);
	void TickFlurries(float DeltaTime);
	void TickSpin(float DeltaTime);
	void TickMotion(float DeltaTime);
	void TickGuard(float DeltaTime);
	/** Towards an enemy that is almost in reach. Stops at bodies, walls and the edge of the ground. */
	void StepIn(const FVector& Direction, float Reach);
	void TickStep(float DeltaTime);
	void SlowDown(float Scale, float Seconds);

	void HandleFilter(const FRPGDamageInfo& Info, float& Amount);
	void HandleDeath(const FRPGDamageInfo& Info);
	void StopEverything();

	ARPGMageCharacter* GetPlayer() const;

	TArray<FFlurry> Flurries;
	FSpin SpinState;
	FMotion Motion;
	FGuard Guard;

	/** Swings without a pause: every third one is heavy, and the side changes with every cut. */
	int32 Combo = 0;
	double LastSwing = -1000.0;
	bool bBackhand = false;

	FVector StepDirection = FVector::ZeroVector;
	float StepLeft = 0.f;
	double SlowUntil = 0.0;
	double AmbushUntil = 0.0;
};
