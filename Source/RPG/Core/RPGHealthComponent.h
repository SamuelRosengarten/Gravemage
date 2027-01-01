#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGTypes.h"
#include "RPGHealthComponent.generated.h"

class URPGHealthComponent;

DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnHealthChanged, float /*Health*/, float /*MaxHealth*/);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnDamaged, const FRPGDamageInfo&, float /*Applied*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnDeath, const FRPGDamageInfo&);
DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnFilterDamage, const FRPGDamageInfo&, float& /*Amount*/);
DECLARE_MULTICAST_DELEGATE_OneParam(FRPGOnFilterHealing, float& /*Amount*/);

UCLASS(ClassGroup = (RPG), meta = (BlueprintSpawnableComponent))
class RPG_API URPGHealthComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGHealthComponent();

	static URPGHealthComponent* Find(const AActor* Actor);

	/** Sets the maximum and refills. */
	void InitHealth(float InMaxHealth);

	/** Changes the maximum and keeps the current health fraction. */
	void SetMaxHealth(float InMaxHealth);

	/** Returns the damage applied after resistance, armor and shield. Same-team hits are ignored. */
	float ApplyDamage(const FRPGDamageInfo& Info);

	void Heal(float Amount);

	/** Absorbs damage before health does. Replaces the current shield when larger. */
	void SetShield(float Amount) { Shield = FMath::Max(Shield, Amount); }
	void ClearShield() { Shield = 0.f; }

	void SetInvulnerable(bool bInInvulnerable) { bInvulnerable = bInInvulnerable; }
	bool IsInvulnerable() const { return bInvulnerable; }

	float GetHealth() const { return Health; }
	float GetMaxHealth() const { return MaxHealth; }
	float GetShield() const { return Shield; }
	float GetHealthFraction() const { return MaxHealth > 0.f ? Health / MaxHealth : 0.f; }
	bool IsAlive() const { return Health > 0.f; }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health")
	ERPGTeam Team = ERPGTeam::Neutral;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health")
	TMap<ERPGElement, float> Resistances;

	/** Damage is multiplied by 100 / (100 + Armor). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Health")
	float Armor = 0.f;

	/** Asked first, before resistances: a raised shield or smoke lowers Amount. At 0 the hit never happened. */
	FRPGOnFilterDamage OnFilterDamage;
	/** Asked by Heal, whatever it is that heals. */
	FRPGOnFilterHealing OnFilterHealing;
	FRPGOnHealthChanged OnHealthChanged;
	FRPGOnDamaged OnDamaged;
	FRPGOnDeath OnDeath;

private:
	UPROPERTY(EditAnywhere, Category = "Health")
	float MaxHealth = 100.f;

	float Health = 100.f;
	float Shield = 0.f;
	bool bInvulnerable = false;
};
