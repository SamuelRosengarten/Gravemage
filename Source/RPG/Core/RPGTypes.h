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
	/** What a sip from either flask gives, as a share. */
	PotionPower,
	HealthRegen,

	// Of the body. All of them are shares.
	MaxStamina,
	StaminaRegen,
	/** How much a blow wears down the posture of an enemy. */
	PostureDamage,
	/** How much the player's own posture takes. */
	Poise
};

/** What a node of the upgrade tree changes about the way one plays. Asked with URPGStatsComponent::HasPerk, by whoever it concerns. */
UENUM(BlueprintType)
enum class ERPGPerk : uint8
{
	None,
	/** The second roll in a row is as good as the first. */
	SecondRoll,
	/** A blow that lands gives back some of its stamina, and wears the posture down more. */
	StaminaThief,
	/** Once between two fires a deadly blow leaves one point of life. */
	LastStand,
	/** An execution heals, and gives back stamina. */
	Headsman,
	/** Every so many kills there is a sip more in the flask. */
	RedRefill,
	/** Drinks in half the time, and walks on. */
	QuickSip,
	/** The blow after a perfect dodge wears the posture down three times as much. */
	Riposte,
	/** A blow that has begun is not felt: half the harm, and no wear on the posture. */
	Unshaken,
	/** A strike out of a roll costs nothing and is harder. */
	RollingStrike,
	/** Stamina comes back almost at once. */
	LongBreath,
	/** The third blow of a chain gives back what it cost when it lands. */
	FinishersBreath,
	/** Empty, one rolls and strikes with life instead. */
	BloodPrice,
	/** Nearly dead one strikes harder, and stamina comes back twice as fast. */
	Cornered,
	/** The first blow against somebody unhurt is much harder. */
	OpeningBlow,
	/** Half of the blood stays when one dies. */
	ThickBlood,
	/** A perfect dodge fills a third of the pool. */
	CoolHead,
	/** Whoever has stood still for a moment strikes much harder. */
	Patience,
	/** The weapon's own attack wears the posture down twice as much. */
	Breaker,
	/** An execution makes the weapon's own attack ready again. */
	Encore,
	/** Blocking costs half the stamina. */
	StoneArm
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

/** Of the old rows in Oaths.json. Nothing uses them any more but the names of old saves. */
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

	/** Which blow of the chain it was, from 1, or 0 for anything else. A strike out of a dash is the first. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	int32 Blow = 0;

	/** How much of the victim's posture it wears down. 0 for wounds that burn or bleed, and for whatever enemies do: the player's wears down by the harm. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	float Posture = 0.f;

	/** Heavy enough to execute somebody on their knees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	bool bHeavy = false;

	/** Set by the health component: it met somebody whose posture was broken. For gore, the log and the perks. */
	UPROPERTY(BlueprintReadWrite, Category = "Damage")
	bool bExecution = false;

	/** World-space launch velocity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Damage")
	FVector Knockback = FVector::ZeroVector;

	UPROPERTY(BlueprintReadWrite, Category = "Damage")
	TWeakObjectPtr<AActor> Instigator;
};
