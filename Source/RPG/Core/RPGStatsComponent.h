#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGTypes.h"
#include "RPGStatsComponent.generated.h"

DECLARE_MULTICAST_DELEGATE(FRPGOnStatsChanged);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnManaChanged, float /*Mana*/, float /*MaxMana*/);

/** Player stats (base value plus named additive modifiers) and mana. */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGStatsComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGStatsComponent();

	static URPGStatsComponent* Find(const AActor* Actor);

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	float GetStat(ERPGStat Stat) const;

	/** Replaces every modifier from Source, for example "Level" or "Equipment.Hat". An empty map removes them. */
	void SetModifiers(FName Source, const TMap<ERPGStat, float>& InModifiers);

	bool TrySpendMana(float Amount);
	void RestoreMana(float Amount);
	float GetMana() const { return Mana; }
	float GetMaxMana() const { return FMath::Max(1.f, GetStat(ERPGStat::MaxMana)); }

	FRPGOnStatsChanged OnStatsChanged;
	FRPGOnManaChanged OnManaChanged;

private:
	/** SpellPower is a damage multiplier, CritDamage a multiplier on critical hits, MoveSpeed cm/s, ManaRegen and HealthRegen per second. */
	UPROPERTY(EditAnywhere, Category = "Stats")
	TMap<ERPGStat, float> BaseStats;

	TMap<FName, TMap<ERPGStat, float>> Modifiers;
	float Mana = 0.f;
	/** Life that has grown back but is not a whole point yet. */
	float RegenOwed = 0.f;
};
