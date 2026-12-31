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
	Luck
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
