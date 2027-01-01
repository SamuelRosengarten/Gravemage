#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/TimerHandle.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGWandBeltComponent.generated.h"

class ARPGMageCharacter;
class UInputAction;
class URPGMeleeComponent;
class URPGOathComponent;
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
		TMap<ERPGStat, float> WandStats;
		float Power = 1.f;
		int32 Slot = INDEX_NONE;
		bool bRepeats = false;
		/** Could not be paid for: a weak blow with nothing extra. Only for fury and resolve. */
		bool bPlain = false;
	};

	void OnSlotPressed(int32 SlotIndex);
	void OnSlotHeld(int32 SlotIndex);
	void OnOwnerDeath(const FRPGDamageInfo& Info);
	void OnEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void OnDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);

	/** bExplain tells the player why a cast was refused. Off for held buttons, which retry every frame. */
	void TryCast(int32 SlotIndex, bool bExplain);
	/** Remembers a key pressed a moment too early for the cast delay of the last wand. */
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
	URPGOathComponent* GetOaths() const;
	/** The attack of a wand, or null. */
	const FRPGSpellRow* FindAttack(const FRPGItemRow* Wand, int32 Attack) const;
	/** What the cooldown of an attack is remembered by. */
	static FName GetStateId(const FRPGItemRow& Wand, int32 Attack);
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
	FTimerHandle CastTimer;
	FTimerHandle QueueTimer;
	FCastOrder PendingCast;
	bool bCasting = false;
	int32 QueuedSlot = INDEX_NONE;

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
