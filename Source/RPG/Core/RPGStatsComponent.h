#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "RPGStatsComponent.generated.h"

DECLARE_MULTICAST_DELEGATE(FRPGOnStatsChanged);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnManaChanged, float /*Mana*/, float /*MaxMana*/);

/** What fills fury and resolve. How much each gives is in RPGStatsComponent.cpp. */
enum class ERPGResourceGain : uint8
{
	/** A blow of the player landed. Called for every enemy hit. */
	Blow,
	/** The player was hurt. */
	Wound,
	/** A raised shield stopped a blow. */
	Block,
	/** It did so at the last moment. */
	Parry
};

/**
 * Player stats (base value plus named additive modifiers), the pool that attacks are paid from, which is mana, fury, resolve or energy by class,
 * and stamina, which every class has for its strikes, its rolls and its shield.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGStatsComponent : public UActorComponent, public IRPGBodySource
{
	GENERATED_BODY()

public:
	URPGStatsComponent();

	static URPGStatsComponent* Find(const AActor* Actor);

	/** Fury and resolve that come at once in more than this are from a potion, not from a blow. */
	static constexpr float PotionJump = 38.f;

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	float GetStat(ERPGStat Stat) const;

	/** Replaces every modifier from Source, for example "Level" or "Equipment.Hat". An empty map removes them. */
	void SetModifiers(FName Source, const TMap<ERPGStat, float>& InModifiers);

	/** Never more than the whole pool, so that even the dearest attack can be paid by someone who has saved up for it. */
	float GetPrice(float Amount) const { return FMath::Min(Amount, GetMaxMana()); }
	bool TrySpendMana(float Amount);
	void RestoreMana(float Amount);
	/** What the pool is. The functions keep the name of the first kind. Fury and resolve begin empty, the others full. */
	void SetResource(ERPGResource InResource);
	ERPGResource GetResource() const { return Resource; }
	/** Without enough of it an attack still happens, but plain. */
	bool AllowsPlainBlows() const { return Resource == ERPGResource::Fury || Resource == ERPGResource::Resolve; }
	/** Fury and resolve only: something happened in the fight that fills the pool. Also holds off the fading. */
	void BuildResource(float Amount);
	/** The same by the rules of the class. Share is the lost part of all health and only matters for Wound. Mana and energy ignore it. */
	void Gain(ERPGResourceGain From, float Share = 0.f);
	/** As after a rest: fury and resolve are gone, mana and energy are full. */
	void ResetResource();

	float GetMana() const { return Mana; }
	float GetMaxMana() const { return FMath::Max(1.f, GetStat(ERPGStat::MaxMana)); }

	// Stamina

	/** Also the posture, which is in the health component. */
	virtual FRPGBodyView GetBodyView() const override;
	float GetStamina() const { return Stamina; }
	float GetMaxStamina() const;
	float GetStaminaShare() const { return Stamina / GetMaxStamina(); }
	bool IsExhausted() const { return bExhausted; }
	/** Whoever has any may begin something, and then it may cost more than there is. Exhausted is who used up everything. */
	bool CanSpendStamina(float Amount) const;
	/** bPressed: the player asked for it just now, and is told when it is refused. Held buttons ask again every frame. */
	bool TrySpendStamina(float Amount, bool bPressed);
	/** What cannot be refused, such as a blow against the shield. False when there was not enough. */
	bool DrainStamina(float Amount);
	void RestoreStamina(float Amount);
	void RefuseStamina();
	/** It comes back slowly behind a raised shield. */
	void SetGuarding(bool bInGuarding) { bGuarding = bInGuarding; }

	// What the tree changes

	void SetPerks(const TSet<ERPGPerk>& InPerks) { Perks = InPerks; }
	bool HasPerk(ERPGPerk Perk) const { return Perks.Contains(Perk); }
	/** Nearly dead, and it makes the player stronger. */
	bool IsCornered() const;

	/** At a fire, or awake again after death: stamina is back, and everything that is given once between two fires. */
	void Rest();
	FSimpleMulticastDelegate OnRested;

	FRPGOnStatsChanged OnStatsChanged;
	FRPGOnManaChanged OnManaChanged;
	/** Something was refused for want of stamina. */
	FSimpleMulticastDelegate OnStaminaRefused;

private:
	/** SpellPower is a damage multiplier, CritDamage a multiplier on critical hits, MoveSpeed cm/s, ManaRegen and HealthRegen per second. */
	UPROPERTY(EditAnywhere, Category = "Stats")
	TMap<ERPGStat, float> BaseStats;

	void TickStamina(float DeltaTime);

	TMap<FName, TMap<ERPGStat, float>> Modifiers;
	TSet<ERPGPerk> Perks;
	float Stamina = 100.f;
	/** Seconds since stamina was last used. */
	float Breath = 0.f;
	bool bExhausted = false;
	bool bGuarding = false;
	double StaminaRefusedAt = -1000.0;
	float Mana = 0.f;
	ERPGResource Resource = ERPGResource::Mana;
	/** Seconds since the pool was last paid from or filled by the fight. */
	float Quiet = 0.f;
	/** Energy stands still until Quiet reaches this. */
	float Pause = 0.f;
	/** When a blow last gave its full share, and how many more enemies may still add to it. */
	double LastBlow = -1000.0;
	int32 ExtraHits = 0;
	/** Life that has grown back but is not a whole point yet. */
	float RegenOwed = 0.f;
};
