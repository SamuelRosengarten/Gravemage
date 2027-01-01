#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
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

struct FRPGProgressView
{
	int32 Level = 1;
	int32 XP = 0;
	int32 XPToNext = 1;
	int32 Gold = 0;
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

/** The oath of the sworn weapon, which is the one on the first key. */
struct FRPGOathView
{
	/** For URPGDataSubsystem::FindItem and FindOath. */
	FName WeaponId;
	FName OathId;
	ERPGOathState State = ERPGOathState::None;
	/** 0 to 3, and how much of the next step is full, 0 to 1. */
	int32 Fervour = 0;
	float FervourProgress = 0.f;
	/** How close the oath is to being broken, 0 to 1: the seconds that are running, or the wounds taken. */
	float Danger = 0.f;
	/** Of FightsNeeded. */
	int32 KeptFights = 0;
	int32 BrokenFights = 0;
	int32 FightsNeeded = 3;
};

UINTERFACE(MinimalAPI, meta = (CannotImplementInterfaceInBlueprint))
class URPGOathSource : public UInterface
{
	GENERATED_BODY()
};

/** Implemented by a component of the player in Oaths/, read by the HUD, the anvil and the held weapon. */
class RPG_API IRPGOathSource
{
	GENERATED_BODY()

public:
	virtual FRPGOathView GetOath() const = 0;
	/** No oath can be changed and nothing forged meanwhile. */
	virtual bool IsInFight() const = 0;
};
