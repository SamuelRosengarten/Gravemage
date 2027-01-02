#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/TimerHandle.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGWandBeltComponent.generated.h"

class ARPGMageCharacter;
class UInputAction;
class URPGMeleeComponent;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * Uses the weapons of the toolbar, which the code calls wands whatever the class: six keys, one wand on each, one attack in each wand. Looks after mana, cooldowns, cast time and
 * traits, and leaves everything that the body does to URPGMeleeComponent. The inventory owns the wands, this component reads them through IRPGWandSource on every press.
 * Named in Config/DefaultGame.ini and added to the mage at runtime.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGWandBeltComponent : public UActorComponent, public IRPGPlayerExtension, public IRPGSpellSource
{
	GENERATED_BODY()

public:
	URPGWandBeltComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// IRPGPlayerExtension
	virtual void SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context) override;

	// IRPGSpellSource
	virtual int32 GetSpellSlotCount() const override;
	virtual FRPGSpellSlotView GetSpellSlot(int32 Index) const override;

	/** For test scripts: every wand is ready at once. */
	void ResetCooldowns();

private:
	/** By wand, so that moving one to another key does not make it ready. */
	struct FWandState
	{
		double ReadyTime = 0.0;
		float CooldownTotal = 0.f;
		/** Casts that were paid for. */
		int32 Casts = 0;
		/** Seconds that the twist Momentum may still take off the cooldown that is running. */
		float MomentumLeft = 0.f;
	};

	/** Everything about a cast that was decided when it started. The toolbar may change before it is released. */
	struct FCastOrder
	{
		FName WandId;
		FName SpellId;
		FRPGWandProps Wand;
		/** In the chain, from 1. */
		int32 BlowIndex = 0;
		TMap<ERPGStat, float> WandStats;
		float Power = 1.f;
		int32 Slot = INDEX_NONE;
		bool bRepeats = false;
		/** Could not be paid for: a weak blow with nothing extra. Only for fury and resolve. */
		bool bPlain = false;
		/** The part of the chain, for strikes of a family that has one. */
		TOptional<FRPGBlowRow> Blow;
	};

	void OnSlotPressed(int32 SlotIndex);
	void OnSlotHeld(int32 SlotIndex);
	void OnOwnerDeath(const FRPGDamageInfo& Info);
	/** Whatever was wound up or waits for its turn is dropped. */
	void StopCasting();
	void OnEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void OnDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);

	/** bExplain tells the player why a cast was refused. Off for held buttons, which retry every frame. bPressed is a press of its own, buffered or not. */
	void TryCast(int32 SlotIndex, bool bExplain, bool bPressed);
	/** The blow that the chain has come to, or the dash strike. Null for families without a chain. Changes nothing. */
	const FRPGBlowRow* GetNextBlow(ERPGWeaponFamily Family, bool bPressed, bool& bOutDash) const;
	void OnDash();
	/** Remembers a key pressed a moment too early. */
	void QueueCast(int32 SlotIndex, float Delay);
	void CastQueued();
	bool CanPay(float Mana, bool bBlood) const;
	/** Takes the mana, or the blood. Without enough it takes nothing, and returns false unless the class may strike a plain blow. */
	bool PayForCast(float Mana, bool bBlood, bool bExplain, bool& bOutPlain);
	void ReleasePendingCast();
	void Release(const FCastOrder& Order);
	void ReleaseShape(const FRPGSpellCast& Spell, int32 Copies, float Spread, int32 CopyIndex);
	/** Releases the shape once more after Delay seconds. */
	void ReleaseLater(const FRPGSpellCast& Spell, float Spread, int32 CopyIndex, float Delay);

	void ReleaseProjectiles(const FRPGSpellCast& Spell, int32 Copies, float Spread);
	void ReleaseNova(const FRPGSpellCast& Spell);
	void ReleaseGroundArea(const FRPGSpellCast& Spell, int32 CopyIndex);
	void ReleaseChain(const FRPGSpellCast& Spell);
	void ReleaseBeam(const FRPGSpellCast& Spell);
	void ReleaseBlink(const FRPGSpellCast& Spell);
	void FireBeam();

	ARPGMageCharacter* GetMage() const;
	int32 GetPlayerLevel() const;
	const FRPGItemRow* GetBeltWand(int32 SlotIndex) const;
	/** Null while there is none. */
	/** The attack of a wand, or null. */
	const FRPGSpellRow* FindAttack(const FRPGItemRow* Wand, int32 Attack) const;
	/** What the cooldown of an attack is remembered by. */
	FName GetStateId(const FRPGItemRow& Wand, int32 Attack) const;
	FRPGSpellCast MakeCast(const FCastOrder& Order, const FRPGSpellRow& Row) const;
	/** Where attacks leave the wand. */
	FVector GetMuzzle() const;
	void Notify(const FText& Message);

	/** Made together with the belt, on the same player. */
	UPROPERTY(Transient) TObjectPtr<URPGMeleeComponent> Melee;
	/** In slot order. */
	/** Maps the slots to the chosen keys, now and after every change. */
	void RemapKeys();

	UPROPERTY(Transient) TArray<TObjectPtr<UInputAction>> SlotActions;
	UPROPERTY(Transient) TWeakObjectPtr<UInputMappingContext> MappedContext;

	mutable TWeakObjectPtr<UActorComponent> ProgressSource;
	mutable TWeakObjectPtr<UActorComponent> WandSource;

	TMap<FName, FWandState> WandStates;
	/** The strike twice over, for weapons that have nothing else. */
	mutable FName GreatStrike;
	/** Where the chain of strikes is, and until when it goes on from there. */
	int32 ChainIndex = 0;
	/** The place of the last blow, which a dash can still take back. */
	int32 LastBlow = 0;
	double ChainUntil = -1000.0;
	/** The dash whose strike has been used up. */
	double StruckDash = -1000.0;
	FTimerHandle CastTimer;
	FTimerHandle QueueTimer;
	FCastOrder PendingCast;
	bool bCasting = false;
	int32 QueuedSlot = INDEX_NONE;
	/** The key is forgotten after that. */
	double QueuedUntil = -1000.0;

	double NextCastTime = 0.0;
	/** Of any wand: the traits that care about pauses mean the hand, not the wand. */
	double LastCastTime = -1000.0;
	double NextKillEchoTime = 0.0;
	int32 FrenzyStacks = 0;

	double NextNotifyTime = 0.0;

	FRPGSpellCast ActiveBeam;
	float BeamRemaining = 0.f;
	float BeamNextTick = 0.f;
	float BeamNextPayload = 0.f;
};
