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

/** The toolbar. Every slot holds one wand, and every wand has one attack. */
namespace RPGWandBelt
{
	constexpr int32 SlotCount = 6;

	/** The player's level that opens a slot. */
	inline int32 GetUnlockLevel(int32 SlotIndex)
	{
		constexpr int32 Levels[SlotCount] = { 1, 1, 2, 3, 4, 5 };
		return SlotIndex >= 0 && SlotIndex < SlotCount ? Levels[SlotIndex] : MAX_int32;
	}

	inline const TCHAR* GetKeyLabel(int32 SlotIndex)
	{
		static const TCHAR* const Labels[SlotCount] = { TEXT("LMB"), TEXT("RMB"), TEXT("Q"), TEXT("E"), TEXT("R"), TEXT("F") };
		return SlotIndex >= 0 && SlotIndex < SlotCount ? Labels[SlotIndex] : TEXT("");
	}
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

/** Implemented by the wand belt, read by the HUD and by Audio. Index is the toolbar slot. */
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
