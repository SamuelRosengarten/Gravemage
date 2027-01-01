#pragma once

#include "CoreMinimal.h"
#include "RPGTypes.generated.h"

UENUM(BlueprintType)
enum class ERPGElement : uint8
{
	Arcane,
	Fire,
	Frost,
	Lightning,
	Nature,
	Void,
	Physical
};

UENUM(BlueprintType)
enum class ERPGTeam : uint8
{
	Neutral,
	Player,
	Enemy
};

UENUM(BlueprintType)
enum class ERPGZoneTheme : uint8
{
	Forest,
	Snow,
	Hell,
	Mud,
	Medieval,
	NewAge
};

UENUM(BlueprintType)
enum class ERPGRarity : uint8
{
	Common,
	Uncommon,
	Rare,
	Epic,
	Legendary
};

/** Percentages are fractions: 0.1 means 10%. */
UENUM(BlueprintType)
enum class ERPGStat : uint8
{
	MaxHealth,
	MaxMana,
	ManaRegen,
	SpellPower,
	CritChance,
	CritDamage,
	CooldownReduction,
	MoveSpeed,
	Armor,
	Luck,
	/** Shorter casts and swings, as a share. */
	AttackSpeed,
	/** Share of all damage that heals. */
	LifeSteal,
	/** Radius and reach of all attacks, as a share. */
	AreaSize,
	/** Health and damage of servants, as a share. */
	SummonPower,
	/** Burning, bleeding, poison: damage over time, as a share. */
	AfflictionPower,
	/** What potions give, as a share. */
	PotionPower,
	HealthRegen
};

/** The kinds of weapons. A class uses one of them, and only weapons of one kind merge. */
UENUM(BlueprintType)
enum class ERPGWeaponFamily : uint8
{
	Wand,
	Greatsword,
	SwordShield,
	Dagger,
	Bell,
	Scythe,
	Bow,
	Flask
};

/** What a class pays its attacks with. All of them are the pool of URPGStatsComponent, see docs/OATHS.md */
UENUM(BlueprintType)
enum class ERPGResource : uint8
{
	/** Grows back by itself. Without enough there is no cast. */
	Mana,
	/** Grows by hitting and being hit, fades out of a fight. Without enough the blow is plain. */
	Fury,
	/** Grows by blocking, fades out of a fight. Without enough the blow is plain. */
	Resolve,
	/** Runs out fast and grows back fast. */
	Energy
};

/** How an oath is kept and broken. The code of each is in Oaths/. */
UENUM(BlueprintType)
enum class ERPGOathRule : uint8
{
	NoRetreat,
	StrongestFirst,
	NoHealing,
	NoRest,
	TrueAim,
	ThreeWounds
};

UENUM(BlueprintType)
enum class ERPGOathState : uint8
{
	/** No sworn weapon, or it has no oath. */
	None,
	/** Sworn, but there is no fight. */
	Waiting,
	Kept,
	/** Kept, but about to be broken. */
	Warning,
	/** Until the next fight. */
	Broken
};

/** One hit. Everything that hurts anything goes through URPGHealthComponent::ApplyDamage with one of these. */
USTRUCT(BlueprintType)
struct RPG_API FRPGDamageInfo
{
	GENERATED_BODY()

	/** Final outgoing damage, after the attacker's own scaling and before the victim's resistances and armor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	float Amount = 0.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	ERPGElement Element = ERPGElement::Physical;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	ERPGTeam SourceTeam = ERPGTeam::Neutral;

	/** Already rolled and already included in Amount. For presentation only. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	bool bCritical = false;

	/** Spell or attack id, for effects and logs. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	FName SourceId;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	FVector HitLocation = FVector::ZeroVector;

	/** World-space launch velocity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	FVector Knockback = FVector::ZeroVector;

	UPROPERTY(BlueprintReadWrite, Category = "Damage")
	TWeakObjectPtr<AActor> Instigator;
};
