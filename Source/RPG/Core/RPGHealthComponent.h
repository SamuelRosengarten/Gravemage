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
DECLARE_DELEGATE_RetVal_OneParam(bool, FRPGOnDeathsDoor, const FRPGDamageInfo&);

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

	// Posture. Blows wear it down and it recovers by itself. Whoever is broken is on the knees for a while, and the next heavy blow executes them.

	/** 0 for those who have none. Whole again. */
	void InitPosture(float InMaxPosture, float InRecoverySeconds);
	void WearPosture(float Amount);
	/** Called by whoever hears OnPostureBroken, as soon as the body can fall. Until then nothing recovers. */
	void Break(float Seconds);
	void EndBreak();
	bool IsAboutToBreak() const { return bWornOut; }
	bool IsBroken() const;
	float GetMaxPosture() const { return MaxPosture; }
	/** 1 stands firm, 0 is broken. 1 also for those without posture. */
	float GetPostureShare() const;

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
	/** The posture is used up. Call Break. */
	FSimpleMulticastDelegate OnPostureBroken;
	/** Asked by a deadly blow. True leaves one point of life. */
	FRPGOnDeathsDoor OnDeathsDoor;

	/** What the blow that executes does, in parts of itself. */
	float ExecutionScale = 2.5f;
	/** On the knees any blow of an enemy counts as the one that executes, not only a heavy one. For the player. */
	bool bAnyBlowExecutes = false;
	/** Whoever has less than this share of life left after an execution dies of it. */
	float ExecutionKills = 0.f;
	/** An execution leaves at least one point of life. For bosses. */
	bool bSurvivesExecution = false;

private:
	double Now() const;
	float GetWorn() const;

	float MaxPosture = 0.f;
	float PostureRecovery = 6.f;
	/** As it was at WornAt. */
	float Worn = 0.f;
	double WornAt = -1000.0;
	double BrokenAt = -1000.0;
	double BrokenUntil = -1000.0;
	bool bWornOut = false;
	UPROPERTY(EditAnywhere, Category = "Health")
	float MaxHealth = 100.f;

	float Health = 100.f;
	float Shield = 0.f;
	bool bInvulnerable = false;
};
