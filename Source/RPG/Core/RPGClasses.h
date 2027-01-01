#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

class AActor;
class IRPGClassSource;
struct FRPGClassRow;

/** What everyone wants to know about the player's class: see docs/CLASSES.md. */
namespace RPGClasses
{
	/** The class of every save from before there were classes, and of a new game that names none. */
	RPG_API FName GetDefaultClass();

	/** The component of the player that knows the class. Null for anyone else. */
	RPG_API IRPGClassSource* FindSource(const AActor* Player);
	RPG_API const FRPGClassRow* FindRow(const AActor* Player);
	/** The only kind of weapon that the player finds and uses. Wands for anyone without a class. */
	RPG_API ERPGWeaponFamily GetFamily(const AActor* Player);

	/** "Mana", "Fury", "Resolve", "Energy". For every screen that names the pool of the class. */
	RPG_API const TCHAR* GetResourceName(ERPGResource Resource);
	/** What the class pays with. Mana for anyone without a class. */
	RPG_API ERPGResource GetResource(const AActor* Player);
	/** The data calls every pool mana. This puts the word of the class into any text: stats, upgrades, potions and traits. */
	RPG_API FString NameResource(const FString& Text, ERPGResource Resource);
	/** Of its potions and numbers. */
	RPG_API FLinearColor GetResourceColor(ERPGResource Resource);

	/** "wand", "greatsword", "sword and shield". For the middle of a sentence. */
	RPG_API const TCHAR* GetWeaponNoun(ERPGWeaponFamily Family, bool bPlural = false);
}
