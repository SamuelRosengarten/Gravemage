#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "FX/RPGFXTypes.h"
#include "Magic/RPGMeleeCombat.h"
#include "RPGMeleeComponent.generated.h"

class ARPGMageCharacter;
struct FRPGBlowRow;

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

	/**
	 * The wind-up: the arms go back, the feet step in and slow down, and the weapon begins to leave a trail. The blow lands in Seconds.
	 * Blow is the part of the chain that it is, or null for a weapon's own attack.
	 */
	void WindUp(const FRPGSpellRow& Row, float Seconds, const FRPGBlowRow* Blow);
	/** A dash ends whatever the body still does for a blow that has landed or was only wound up. */
	void BreakOff();
	/** Every shape but the guard. */
	void Release(const FRPGSpellCast& Spell);

	/** Up for as long as HoldGuard is called with the same slot. Whatever it has stored goes back when it comes down. */
	void RaiseGuard(const FRPGSpellCast& Spell, int32 SlotIndex);
	void HoldGuard(int32 SlotIndex);
	void LowerGuard();
	/** The same without the blow that gives back what it took. */
	void DropGuard();
	bool IsGuarding() const { return Guard.bUp; }

	/**
	 * The shock of an attack of their own throws the caster back: a step for a small one, a roll for a big one. Away from Blast, or against the aim
	 * when it is null. Never into a wall or off the ground. A dash ends it.
	 */
	void ThrowBack(const FRPGSpellCast& Spell, const FVector* Blast);

	/** In the middle of a leap, a lunge or a roll. Nothing else can begin. */
	bool IsCarried() const { return Motion.bActive || Roll.bActive; }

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
		bool bFirst = true;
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

	struct FRoll
	{
		FVector Way = FVector::ZeroVector;
		float Distance = 0.f;
		float Done = 0.f;
		float Elapsed = 0.f;
		/** The hero has a clip for it. Otherwise the whole body is turned. */
		bool bClip = false;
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
	/** Towards an enemy that is almost in reach, Longest at most. Stops at bodies, walls and the edge of the ground. */
	void StepIn(const FVector& Direction, float Reach, float Longest);
	/** Lets the weapon in the hand draw the way of a swing that begins in Delay seconds. */
	void FollowWeapon(const FRPGSpellCast& Spell, float Delay, float Seconds);
	/** The body turns once around itself. */
	void TickTurn(float DeltaTime);
	void TickRoll(float DeltaTime);
	void EndRoll();
	void TickStep(float DeltaTime);
	void SlowDown(float Scale, float Seconds);

	void HandleFilter(const FRPGDamageInfo& Info, float& Amount);
	void HandleDeath(const FRPGDamageInfo& Info);
	/** What holding the shield costs: breath, and footing. Returns false when it breaks. */
	bool BearBlock(float Amount, bool bParry);
	void StopEverything();

	ARPGMageCharacter* GetPlayer() const;

	TArray<FFlurry> Flurries;
	FSpin SpinState;
	FMotion Motion;
	FRoll Roll;
	FGuard Guard;

	/** The side changes with every cut. */
	bool bBackhand = false;
	/** The present swing is drawn by the weapon itself. And the clip has every cut of a flurry in it, not only the first. */
	bool bHandSeen = false;
	bool bFlurrySeen = false;
	/** Degrees of a turn that are left. */
	float TurnLeft = 0.f;

	FVector StepDirection = FVector::ZeroVector;
	float StepLeft = 0.f;
	double SlowUntil = 0.0;
	double AmbushUntil = 0.0;
};
