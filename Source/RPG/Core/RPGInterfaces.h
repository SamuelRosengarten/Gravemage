#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGMapGrid.h"
#include "UObject/Interface.h"
#include "RPGInterfaces.generated.h"

class UEnhancedInputComponent;
class UInputMappingContext;

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGPlayerExtension : public UInterface
{
	GENERATED_BODY()
};

/**
 * Implemented by components listed in [/Script/RPG.RPGMageCharacter] ExtensionComponentClasses.
 * Create UInputActions with the component as outer (kept in a UPROPERTY), map keys in Context and bind them on Input.
 */
class RPG_API IRPGPlayerExtension
{
	GENERATED_BODY()

public:
	/** May run more than once, on every possession. Input is new each time and Context is shared by all extensions. */
	virtual void SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context) = 0;
};

/**
 * The player fights with one weapon. It has two attacks: a quick strike that every weapon of the class has, and its own, which grows with
 * every generation. All other weapons lie in the bag until they are forged into it.
 */
namespace RPGWandBelt
{
	/** Weapons in the hand. */
	constexpr int32 SlotCount = 1;

	/** For IRPGSpellSource::GetSpellSlot and RPGKeys::GetWeapon. */
	constexpr int32 AttackCount = 2;
	constexpr int32 Strike = 0;
	constexpr int32 Skill = 1;

	/** The player's level that opens a slot. */
	inline int32 GetUnlockLevel(int32 SlotIndex)
	{
		return SlotIndex >= 0 && SlotIndex < SlotCount ? 1 : MAX_int32;
	}

	/** The key the player chose for the weapon's own attack, see Core/RPGKeys.h. */
	RPG_API const TCHAR* GetKeyLabel(int32 SlotIndex);
}

/** One toolbar slot, ready to be drawn. */
struct FRPGSpellSlotView
{
	/** Item id of the wand, for URPGDataSubsystem::FindItem. */
	FName WandId;
	FString DisplayName;
	ERPGRarity Rarity = ERPGRarity::Common;

	/** The wand's attack, for URPGDataSubsystem::FindSpell. Fused attacks have ids like "Fused-Fireball+FrostNova". */
	FName SpellId;
	ERPGElement PrimaryElement = ERPGElement::Arcane;
	/** The same as the primary one when the attack has a single element. */
	ERPGElement SecondaryElement = ERPGElement::Arcane;
	/** Of the attack. May exceed 1 for glow. */
	FLinearColor Color = FLinearColor::White;

	float CooldownRemaining = 0.f;
	float CooldownTotal = 0.f;
	/** Counts the wand's own price, and its owner's health for wands that drink blood. */
	bool bEnoughMana = true;

	/** False while the slot is locked. UnlockLevel says when it opens. */
	bool bUnlocked = false;
	int32 UnlockLevel = 1;
	/** No wand in it. */
	bool bEmpty = true;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGSpellSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by the wand belt, read by the HUD and by Audio. Index is one of the two attacks. */
class RPG_API IRPGSpellSource
{
	GENERATED_BODY()

public:
	virtual int32 GetSpellSlotCount() const = 0;
	virtual FRPGSpellSlotView GetSpellSlot(int32 Index) const = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGWandSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by the inventory, which owns the wands. Read by the wand belt, which casts them. */
class RPG_API IRPGWandSource
{
	GENERATED_BODY()

public:
	/** The wand in a toolbar slot, or null for an empty one. */
	virtual const FRPGItemRow* GetBeltWand(int32 SlotIndex) const = 0;
};

/** Where the player died last in an open world, and what was left there. */
struct FRPGGrave
{
	bool bDug = false;
	FVector2D At = FVector2D::ZeroVector;
	/** The weapon that was in the hand. */
	FName Weapon;
	/** Only in graves of saves from before there was blood. */
	int32 Gold = 0;
	/** Everything the player carried. */
	int32 Blood = 0;
};

/** What somebody does who lives in a camp of an open world. */
struct FRPGCampOrders
{
	/** Those with the same number call each other. INDEX_NONE: lives by the rules of a closed court instead. */
	int32 Camp = INDEX_NONE;
	/** Sees the player from this far away when nothing is in between. Less from behind. */
	float NoticeRange = 850.f;
	/** Gives up when the player is this far from where it lives. */
	float Leash = 2600.f;
	/** Everybody stands around this point and looks at it. */
	FVector Middle = FVector::ZeroVector;
	/** Walked to and fro. Empty for those who stay where they are. */
	TArray<FVector> Patrol;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGCampMember : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by enemies, used by World. */
class RPG_API IRPGCampMember
{
	GENERATED_BODY()

public:
	/** Call it right after spawning. */
	virtual void SetCampOrders(const FRPGCampOrders& InOrders) = 0;
	/** Starts the fight now, wherever the player is. */
	virtual void Alert() = 0;
	/** Multiplies what it can take and what it deals. Wounds stay as large a share as they were. */
	virtual void Strengthen(float Health, float Damage, float XP) = 0;
	/** Has seen the player and fights. */
	virtual bool IsAwake() const = 0;
	/** Stands over the health bar of somebody who has a name. Empty for all others. */
	virtual FString GetTitle() const { return FString(); }
};

struct FRPGProgressView
{
	int32 Level = 1;
	/** Blood towards the next level, never more than XPToNext. All of it is in Blood. */
	int32 XP = 0;
	/** The price of the next level at a watchfire. */
	int32 XPToNext = 1;
	int32 Gold = 0;
	int32 Blood = 0;
};

/** The body of the player, for the bars. Times are those of the world. */
struct FRPGBodyView
{
	/** 1 is rested. */
	float Stamina = 1.f;
	/** Used up: no roll and no strike until it has come back a little. */
	bool bExhausted = false;
	/** When something was last refused for want of stamina. The bar should twitch. */
	double RefusedAt = -1000.0;
	/** 1 stands firm, 0 is broken. */
	float Posture = 1.f;
	/** On the knees, and the next blow hurts more. */
	bool bBroken = false;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGBodySource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by URPGStatsComponent, read by the HUD. */
class RPG_API IRPGBodySource
{
	GENERATED_BODY()

public:
	virtual FRPGBodyView GetBodyView() const = 0;
};

struct FRPGFlaskView
{
	int32 Sips = 0;
	int32 MostSips = 0;
	/** From 0 to 1 while the player drinks from this one, otherwise 0. */
	float Drinking = 0.f;
	/** When it was last asked for and empty. */
	double RefusedAt = -1000.0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGFlaskSource : public UInterface
{
	GENERATED_BODY()
};

/** The two flasks: one for life, one for what the class pays with. Implemented by the inventory, read by the HUD. */
class RPG_API IRPGFlaskSource
{
	GENERATED_BODY()

public:
	virtual FRPGFlaskView GetFlask(bool bHealth) const = 0;
};

/** What a window at a watchfire shows. */
struct FRPGFireView
{
	/** The player stands at a burning fire and nobody fights. Only then BuyLevel does something. */
	bool bAtFire = false;
	/** FRPGMapFire::Id, None away from the fires. */
	FName Fire;
	int32 Blood = 0;
	int32 Level = 1;
	/** Of the next level. 0 at the highest. */
	int32 Price = 0;
	bool bCanAfford = false;
	bool bHighest = false;
	/** What lies at the grave, and is lost with the next death. */
	int32 BloodAtGrave = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGFireSource : public UInterface
{
	GENERATED_BODY()
};

/** Blood and what it buys. Implemented by progression, read by the window of the watchfire. OnLevelUp in URPGEventSubsystem tells of each level. */
class RPG_API IRPGFireSource
{
	GENERATED_BODY()

public:
	virtual FRPGFireView GetFireView() const = 0;
	/** One level. False away from a fire, without enough blood and at the highest level. */
	virtual bool BuyLevel() = 0;
	/** Blood, level or the fire at which the player stands. */
	virtual FSimpleMulticastDelegate& OnFireChanged() = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGProgressSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by progression, read by the HUD, and by the wand belt and the inventory for the slots that are open. */
class RPG_API IRPGProgressSource
{
	GENERATED_BODY()

public:
	virtual FRPGProgressView GetProgress() const = 0;
};

struct FRPGMapFire
{
	FName Id;
	FString Name;
	/** Name of the place it is in. */
	FString Place;
	FVector2D At = FVector2D::ZeroVector;
	bool bLit = false;
	/** Where the player rested last. */
	bool bLast = false;
};

struct FRPGMapStronghold
{
	FString Name;
	/** Where its boss is. */
	FVector2D At = FVector2D::ZeroVector;
	/** Its boss is dead. */
	bool bFreed = false;
	/** Behind the door with the seals. */
	bool bBig = false;
};

/** Everything on the map of an open world, in its own coordinates. */
struct FRPGWorldMapView
{
	FName ZoneId;
	FString Name;
	FRPGMapGrid Grid;
	/** For FRPGMapGrid::IsSeen. */
	TArray<uint8> Seen;
	/** Where one can walk. */
	TArray<FBox2D> Floors;
	TArray<FRPGMapFire> Fires;
	TArray<FRPGMapStronghold> Strongholds;
	FRPGGrave Grave;
	FVector2D Player = FVector2D::ZeroVector;
	int32 Seals = 0;
	int32 BrokenSeals = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGWorldProgress : public UInterface
{
	GENERATED_BODY()
};

/** Which areas the player has cleared, and travel between them. Implemented by a component of the player, read by the map. */
class RPG_API IRPGWorldProgress
{
	GENERATED_BODY()

public:
	virtual FName GetCurrentZone() const = 0;
	/** Its boss is dead. */
	virtual bool IsZoneCleared(FName ZoneId) const = 0;
	/** Everything in OpensAfter is cleared. */
	virtual bool IsZoneOpen(FName ZoneId) const = 0;
	/** False during a fight, while dead and on the way to another area. */
	virtual bool CanTravel() const = 0;
	/** Fades out and loads an open area. False when it cannot be done now. */
	virtual bool TravelTo(FName ZoneId) = 0;
	/** False when the current zone is not an open world. */
	virtual bool GetWorldMap(FRPGWorldMapView& OutView) const = 0;
	/** Fades out and wakes up at a burning watchfire. False when it cannot be done now. */
	virtual bool TravelToFire(FName FireId) = 0;
	virtual FSimpleMulticastDelegate& OnWorldProgressChanged() = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGClassSource : public UInterface
{
	GENERATED_BODY()
};

/** The player's class and its upgrade tree. Implemented by a component of the player, read by the upgrade screen and the guide. */
class RPG_API IRPGClassSource
{
	GENERATED_BODY()

public:
	/** For URPGDataSubsystem::FindClass. */
	virtual FName GetClassId() const = 0;
	virtual int32 GetUpgradePoints() const = 0;
	virtual bool OwnsUpgrade(FName UpgradeId) const = 0;
	/** There is a point left, it belongs to the class, and a neighbour is owned. */
	virtual bool CanBuyUpgrade(FName UpgradeId) const = 0;
	virtual bool BuyUpgrade(FName UpgradeId) = 0;
	/** Gives all points back. */
	virtual void ResetUpgrades() = 0;
	virtual FSimpleMulticastDelegate& OnUpgradesChanged() = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGFightSense : public UInterface
{
	GENERATED_BODY()
};

/** Knows whether the player is in a fight. Implemented by URPGForgeComponent. */
class RPG_API IRPGFightSense
{
	GENERATED_BODY()

public:
	/** Nothing can be forged meanwhile. */
	virtual bool IsInFight() const = 0;
};

/** Where the player is going. Shown by the small map. */
struct FRPGGoalView
{
	/** False without an open world, and when every stronghold is free. */
	bool bThere = false;
	/** By the player, on the map. */
	bool bChosen = false;
	FString Name;
	FVector2D At = FVector2D::ZeroVector;
	/** Along the roads. */
	double Metres = 0.0;
	/** Of the weakest there. */
	int32 Level = 0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGGoalSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by a component of the player in World/, read by the HUD and the map. */
class RPG_API IRPGGoalSource
{
	GENERATED_BODY()

public:
	virtual FRPGGoalView GetGoal() const = 0;
	/** A stronghold or a fire of FRPGWorldMapView. */
	virtual void FollowGoal(const FVector2D& At, const FString& Name) = 0;
};

/** What only the player's class can do, for the HUD and the screens. Names and texts are in FRPGArtRow. */
struct FRPGArtView
{
	/** None while the class has none. */
	FName ArtId;
	FName Path;
	/** The choice of a path is open: the first boss is dead. */
	bool bPathsOpen = false;
	float Cost = 0.f;
	/** 1 just after it was used, 0 when it is ready. */
	float Cooldown = 0.f;
	bool bHeld = false;
	/** What the class has gathered: sigils, servants, marks, debts. Most is 0 when there is nothing to count. */
	int32 Gathered = 0;
	int32 Most = 0;
	/** One for each that was gathered, when they differ. */
	TArray<FLinearColor> Colors;
	/** 0 to 1 for arts that fill up instead. Below 0 for none. */
	float Charge = -1.f;
	/** It would do something great now. */
	bool bPrimed = false;
	/** What the key would do right now, in two or three words. Empty: the name of the art is shown. */
	FString Words;
	/** On the clock of real time. */
	double RefusedAt = -1000.0;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGArtSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by URPGClassArtComponent of the player. */
class RPG_API IRPGArtSource
{
	GENERATED_BODY()

public:
	virtual FRPGArtView GetArt() const = 0;
	/** Three rows of ClassArts.json. */
	virtual TArray<FName> GetPaths() const = 0;
	/** Only at a watchfire, and only when the choice is open. Another path can be taken there at any time. */
	virtual bool ChoosePath(FName PathId) = 0;
	virtual FSimpleMulticastDelegate& OnArtChanged() = 0;
};
