#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "RPGDataRows.generated.h"

/**
 * Rows loaded from Content/Data/*.json by URPGDataSubsystem.
 * Each file is a JSON array of objects whose keys match the property names (case-insensitive).
 */

UENUM(BlueprintType)
enum class ERPGSpellShape : uint8
{
	Projectile,
	Nova,
	GroundArea,
	Chain,
	Beam,
	Blink,
	Shield,

	// Of the weapons that are swung. All of them can be payloads too: at a point, without the player.
	/** Count cuts in front of the player, TickInterval apart. Range is the reach, Arc the width. Every third cast is a heavy one. */
	Swing,
	/** A blow on the ground Range ahead that hits Radius, and a shock wave that runs out to Radius times Wave. */
	Slam,
	/** Hits everyone within Radius every TickInterval for Duration, while the player walks on. */
	Whirl,
	/** Range forwards, through everyone. Hits each of them once within Radius of the way. */
	Lunge,
	/** Jumps to the cursor, up to Range away, and comes down like a slam. */
	Leap,
	/** Held up for as long as the key is, at most Duration. Blocks what comes from the front Arc, stores it and gives it back. */
	Guard,
	/** A place of Radius for Duration that takes the share Ward of all damage off the player inside: smoke, or a banner. */
	Shelter,
	/** Sits on one enemy for Duration, remembers what it suffers and bursts within Radius when it dies or the time is up. */
	Mark
};

/** What makes a hand-named fusion more than the sum of its spells. Content/Data/Fusions.json explains each one to the player. */
UENUM(BlueprintType)
enum class ERPGSpellTwist : uint8
{
	None,
	/** Hits on slowed enemies are much stronger. */
	ThermalShock,
	/** Meteors fall into the middle of the field, and its collapse is stronger for each enemy inside. */
	Convergence,
	/** The end of the shield freezes everything around it solid. */
	DeepFreeze,
	/** Every kill takes seconds off the cooldown. */
	RefundOnKill,
	/** Lightning may strike the same enemies again and again. */
	ChainReturns,
	/** Smaller projectiles hunt enemies. */
	HomingShards,
	/** Lightning grows stronger with every jump. */
	Superconduct,
	/** The end of the shield gives back the damage it absorbed. */
	Vengeance,
	/** Every meteor explodes a second time. */
	Aftershock,
	/** The impact repeats twice. */
	Echo,
	/** Goes through every enemy. */
	Pierce,
	/** Whoever has little life left loses it. Bosses are only hit harder. */
	Executioner,
	/** Enemies that burn, bleed or rot take more. */
	Hemorrhage,
	/** Every enemy hit takes a moment off the cooldown. */
	Momentum
};

/** How a projectile travels. */
UENUM(BlueprintType)
enum class ERPGSpellPath : uint8
{
	Straight,
	/** Turns towards enemies. */
	Homing,
	/** Flies out, turns around and comes back to the caster. Hits on both ways. */
	Returning,
	/** Runs along the ground and makes something burst out of it every few steps. */
	Furrow
};

/** What a spell looks like when its element does not say enough. */
UENUM(BlueprintType)
enum class ERPGSpellBody : uint8
{
	Auto,
	Nail,
	Fly,
	/** A real bone, turning in the air. */
	Bone,
	/** A severed arm. */
	Arm,
	/** Everything in blood red, whatever the element. */
	Blood,
	/** The player's own weapon, thrown. */
	Sword,
	Shield,
	Knife,
	/** Shelters only: a flag in the ground instead of smoke. */
	Banner
};

/** A spell carried inside a fused one. Always a simple spell, so a payload can never carry another payload. */
USTRUCT(BlueprintType)
struct RPG_API FRPGSpellPayload
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FName SpellId;
	/** How often the spell was put in. More copies make it bigger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") int32 Copies = 1;
	/** Multiplies its damage. Quick spells hit harder inside an attack that is cast less often. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Power = 1.f;
};

/** The attack of a wand: Content/Data/Spells.json, or built by RPGSpellFusion for merged wands. */
USTRUCT(BlueprintType)
struct RPG_API FRPGSpellRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FName Id;
	/** The kind of weapon that has this attack. Only attacks of one family can be fused. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") ERPGWeaponFamily Family = ERPGWeaponFamily::Wand;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FString DisplayName;
	/** One plain sentence. Fused spells get theirs from the phrases and nouns of their parts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FString Description;
	/** Starts the sentence: "Throws a heavy ball of fire". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FString Phrase;
	/** Names it inside another sentence: "a ring of frost", "nails". */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FString Noun;
	/** What makes a named fusion special, in a sentence of its own. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FString TwistText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") ERPGElement Element = ERPGElement::Arcane;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") ERPGSpellShape Shape = ERPGSpellShape::Projectile;
	/** Not used any more: wands open their attacks. Still here because the HUD overlay names it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") int32 UnlockLevel = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float ManaCost = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Cooldown = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float CastTime = 0.f;
	/** Per hit, or per tick for spells that last. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Damage = 10.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Range = 1500.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Radius = 100.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Speed = 2000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Duration = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float TickInterval = 0.25f;
	/** Projectiles fired, or jumps for chains. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") int32 Count = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float Knockback = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FLinearColor Color = FLinearColor::White;

	/** Projectiles only. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") ERPGSpellPath Path = ERPGSpellPath::Straight;
	/** Between neighbours when Count is above 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float FanDegrees = 9.f;
	/** Enemies that a projectile flies through before it stops. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") int32 Pierces = 0;
	/** Share of the damage that heals the caster. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") float LifeSteal = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") ERPGSpellBody Body = ERPGSpellBody::Auto;
	/** Elements whose side effects every hit has: burning, slowing, arcing, pulling, poisoning, bleeding. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") TArray<ERPGElement> Infusions;

	/** Swings and guards only: degrees, half to each side. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") float Arc = 120.f;
	/** Slams and leaps only: how far the shock wave runs, in radii. 0 for none. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") float Wave = 0.f;
	/** Extra damage against the wounded, as a share. All of it at the very end of their life, none at full health. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") float Execute = 0.f;
	/** Extra damage from behind, as a share. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") float BackStab = 0.f;
	/** Shelters only: share of the damage that does not reach the player inside. 1 lets every blow miss. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Melee") float Ward = 0.f;

	/** Optional Niagara systems. Built-in effects are used while these do not exist. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FSoftObjectPath CastFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FSoftObjectPath TravelFX;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Spell") FSoftObjectPath ImpactFX;

	/** The rest is only filled for fused spells. Every simple spell inside, sorted, with repeats. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") TArray<FName> Ingredients;
	/** Spells released by this one. What releases them depends on Shape: an impact, a tick, a jump, a broken shield. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") TArray<FRPGSpellPayload> Payloads;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") ERPGSpellTwist Twist = ERPGSpellTwist::None;

	bool IsFused() const { return Ingredients.Num() > 0; }
};

/** Content/Data/Fusions.json: hand-named fusions with a twist on top of the general rules. */
USTRUCT(BlueprintType)
struct RPG_API FRPGFusionRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") FString DisplayName;
	/** One sentence about the twist, shown after the generated description. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") FString Description;
	/** Two or three spell ids in any order. The same id may repeat. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") TArray<FName> Ingredients;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") ERPGSpellTwist Twist = ERPGSpellTwist::None;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") float DamageScale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Fusion") float ManaScale = 1.f;
};

UENUM(BlueprintType)
enum class ERPGEnemyBehavior : uint8
{
	Melee,
	Ranged,
	Charger,
	Boss
};

/** Content/Data/Enemies.json */
USTRUCT(BlueprintType)
struct RPG_API FRPGEnemyRow
{
	GENERATED_BODY()

	FName GetVisualId() const { return VisualId.IsNone() ? Id : VisualId; }

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") FString DisplayName;
	/** Whose model and boss moves to use. Empty means its own, so that variants need no new art. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") FName VisualId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") ERPGEnemyBehavior Behavior = ERPGEnemyBehavior::Melee;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") ERPGElement Element = ERPGElement::Physical;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float MaxHealth = 50.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float Damage = 8.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float MoveSpeed = 300.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float AggroRange = 1200.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float AttackRange = 150.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float AttackInterval = 1.5f;
	/** Seconds of telegraph before an attack lands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float AttackWindup = 0.45f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") float Scale = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") FLinearColor Color = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") int32 XP = 10;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") FName LootTableId;
	/** Fraction of damage ignored per element. Negative means weak to it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Enemy") TMap<ERPGElement, float> Resistances;
};

UENUM(BlueprintType)
enum class ERPGItemType : uint8
{
	/** Wands. The name stays for the data files and old saves. */
	Staff,
	Hat,
	Robe,
	Ring,
	Potion,
	Material,
	Gold
};

/** Special behaviour of a wand. See RPGWandCraft for the texts. */
UENUM(BlueprintType)
enum class ERPGWandTrait : uint8
{
	None,
	/** Every third cast costs nothing. */
	ThirdFree,
	/** Projectiles split in two where they hit. */
	Splitting,
	/** A kill casts the spell again from the corpse. */
	KillEcho,
	/** Spells cost health instead of mana. */
	Blood,
	/** The first cast after a pause hits harder. */
	Overcharge,
	/** Critical hits give mana back. */
	Leech,
	/** Casting without pause gets faster and faster. */
	Frenzy,
	/** Some casts go off twice. */
	Echoing,
	/** Projectiles fly through the first enemy. */
	Piercing
};

/** What a wand casts and how. */
USTRUCT(BlueprintType)
struct RPG_API FRPGWandProps
{
	GENERATED_BODY()

	/** What kind of weapon it is. The name of this struct is older than the other kinds. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") ERPGWeaponFamily Family = ERPGWeaponFamily::Wand;
	/** Its one attack, a row of Spells.json or a fused id. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") FName SpellId;
	/** Seconds after a cast before any other wand can be used. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") float CastDelay = 0.f;
	/** Multiplies cooldowns. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") float Recharge = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") float ManaMultiplier = 1.f;
	/** Largest error of a projectile, in degrees to either side. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") float Spread = 0.f;
	/** Copies of the spell released by one cast. Each copy is weaker, all of them together are stronger. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") int32 SpellsPerCast = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") TArray<ERPGWandTrait> Traits;

	/** Owned wands only: the row of Items.json that the wand looks like, for its picture. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") FName LookId;
	/** The two halves of the name that merged wands inherit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") FString NameFront;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") FString NameBack;
	/** Merged wands only: the ids of the two originals, kept whole so that they can be taken out again. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") TArray<FName> Parents;
	/** Items.json only: the player's level from which it may drop. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") int32 DropLevel = 1;
	/** False for the rows of Items.json, true for the wands that the player owns. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand") bool bInstance = false;

	// Oath and family, owned weapons only. Rules in docs/OATHS.md
	/** Row of Oaths.json. None until one is sworn. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FName OathId;
	/** Fights with the present oath. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") int32 KeptFights = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") int32 BrokenFights = 0;
	/** Oath ids whose honour, shame or redeemed honour is at work in this weapon. An id is in one of the three at most. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<FName> Honours;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<FName> Shames;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<FName> Redeemed;
	/** Of the family, but not at work: oath ids of honours, and spell ids of attacks. An heir may wake one. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<FName> SleepingHonours;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<FName> SleepingAttacks;
	/** 1 for the founder of a line. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") int32 Generation = 1;
	/** It has earned a deed of its own, so its parents rest for good. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") bool bProven = false;

	bool Has(ERPGWandTrait Trait) const { return Traits.Contains(Trait); }
	bool HasHonour(FName Oath) const { return Honours.Contains(Oath); }
	bool HasShame(FName Oath) const { return Shames.Contains(Oath); }
	bool HasRedeemed(FName Oath) const { return Redeemed.Contains(Oath); }
	bool IsMerged() const { return Parents.Num() == 2; }
};

/** Content/Data/Items.json. Owned wands are generated copies of a row with their own Id and properties. */
USTRUCT(BlueprintType)
struct RPG_API FRPGItemRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FString Description;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") ERPGItemType Type = ERPGItemType::Material;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") ERPGRarity Rarity = ERPGRarity::Common;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") int32 MaxStack = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") int32 GoldValue = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") float HealAmount = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") float ManaAmount = 0.f;
	/** Worn items change the player. The stats of a wand only count for its own attack. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") TMap<ERPGStat, float> Stats;
	/** Only for the type Staff. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Item") FRPGWandProps Wand;

	/** The id to look up art with. Owned wands have an Id of their own, but the picture of the wand they were made from. */
	FName GetLookId() const { return Wand.LookId.IsNone() ? Id : Wand.LookId; }
};

USTRUCT(BlueprintType)
struct RPG_API FRPGLootEntry
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") FName ItemId;
	/** Independent roll from 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") float Chance = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") int32 MinCount = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") int32 MaxCount = 1;
};

/** Content/Data/LootTables.json */
USTRUCT(BlueprintType)
struct RPG_API FRPGLootTableRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") TArray<FRPGLootEntry> Entries;
	/** These enemies use this table instead of the one named in Enemies.json. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") TArray<FName> EnemyIds;
	/** Not used any more: wands have rules of their own in WandDrops.json. Still here because the loot subsystem names it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Loot") int32 WandPity = 0;
};

/** Content/Data/WandDrops.json: which enemies leave wands behind, and how often. */
USTRUCT(BlueprintType)
struct RPG_API FRPGWandDropRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") FName Id;
	/** Enemies of this row. They go before LootTables. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") TArray<FName> EnemyIds;
	/** Or every enemy with one of these loot tables. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") TArray<FName> LootTables;
	/** Kills until the first wand, and then between two wands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") int32 FirstKills = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") int32 MinKills = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") int32 MaxKills = 1;
	/** Weights of Common, Uncommon, Rare, Epic and Legendary. A wand is never below its own rarity in Items.json. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") TArray<float> RarityWeights;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") TArray<FName> WandIds;
	/** Rows without enemies: WandIds belong to the row with this Id as well. Lets a boss leave a weapon for each class. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") FName AddTo;
	/** Rows without enemies: what any other row drops when it has nothing for the player's class. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Wand drop") bool bPool = false;
};

/** Content/Data/Classes.json, see docs/CLASSES.md */
USTRUCT(BlueprintType)
struct RPG_API FRPGClassRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") FString DisplayName;
	/** How it plays, in one sentence. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") FString Description;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") ERPGWeaponFamily Family = ERPGWeaponFamily::Wand;
	/** Item ids of the weapons a new character starts with. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") TArray<FName> StartWeapons;
	/** Added to the stats that every character has. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") TMap<ERPGStat, float> Stats;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") FLinearColor Color = FLinearColor::White;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") FName VisualId = TEXT("Mage");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") ERPGResource Resource = ERPGResource::Mana;
	/** False shows it as sealed. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Class") bool bPlayable = false;
};

UENUM(BlueprintType)
enum class ERPGUpgradeKind : uint8
{
	Start,
	Small,
	Notable,
	Keystone
};

/** Content/Data/Upgrades.json: one node of the upgrade tree of a class. */
USTRUCT(BlueprintType)
struct RPG_API FRPGUpgradeRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FName ClassId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") ERPGUpgradeKind Kind = ERPGUpgradeKind::Small;
	/** Life, Damage, Speed or Class. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") FName Branch;
	/** Place in the tree. The start is 0, 0 and neighbours are about 1 apart. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") float X = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") float Y = 0.f;
	/** One owned neighbour is enough to buy a node. Links count in both directions. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") TArray<FName> Links;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Upgrade") TMap<ERPGStat, float> Stats;
};

/** Content/Data/Oaths.json: a promise that a weapon carries, and what comes of it. See docs/OATHS.md */
USTRUCT(BlueprintType)
struct RPG_API FRPGOathRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FName Id;
	/** The promise, as the weapon says it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString Words;
	/** What keeps it, in one short sentence. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString RuleText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") ERPGOathRule Rule = ERPGOathRule::NoRetreat;
	/** The weapons that can swear it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") TArray<ERPGWeaponFamily> Families;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FLinearColor Color = FLinearColor::White;
	/** Seconds, metres or wounds, whatever the rule counts. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") float Limit = 0.f;

	/** The third step of fervour. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString PowerText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString HonourName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString HonourText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString ShameName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString ShameText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString RedeemedName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Oath") FString RedeemedText;
};

/** Content/Data/Zones.json */
USTRUCT(BlueprintType)
struct RPG_API FRPGZoneRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FName Id;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FString DisplayName;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") ERPGZoneTheme Theme = ERPGZoneTheme::Forest;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") int32 Seed = 1;
	/** Half the side length of the square play area, in cm. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") float HalfExtent = 6000.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") TArray<FName> EnemyIds;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") int32 EnemyCount = 20;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FName BossId;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FName NextZoneId;
	/** Areas of one biome share a map. None keeps an area off the map. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") FName Biome;
	/** From the top left of the map, 0 to 1. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") float MapX = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") float MapY = 0.5f;
	/** All of them must be cleared before this area opens. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") TArray<FName> OpensAfter;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") int32 LevelMin = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") int32 LevelMax = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Map") FString MapText;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FLinearColor GroundColor = FLinearColor(0.12f, 0.3f, 0.08f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FLinearColor AccentColor = FLinearColor(0.4f, 0.25f, 0.1f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FLinearColor SunColor = FLinearColor(1.f, 0.9f, 0.75f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") float SunIntensity = 6.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") float SunPitch = -45.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") FLinearColor FogColor = FLinearColor(0.5f, 0.6f, 0.7f);
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Zone") float FogDensity = 0.02f;
};
