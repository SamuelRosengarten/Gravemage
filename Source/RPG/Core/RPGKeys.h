#pragma once

#include "CoreMinimal.h"
#include "InputCoreTypes.h"

/** What the player does with a key. The order is that of the Controls page, and the weapons follow the toolbar. */
enum class ERPGAction : uint8
{
	MoveUp,
	MoveDown,
	MoveLeft,
	MoveRight,
	Dash,
	Weapon1,
	Weapon2,
	/** What only the class can do. */
	Art,
	HealthPotion,
	ManaPotion,
	Bag,
	Anvil,
	Upgrades,
	Map,
	/** These two are listed, but cannot be changed. */
	Pause,
	Zoom,
	Count
};

/**
 * The one list of keys. Everything that maps, checks or shows a key asks here. Each action has one key (or mouse button) and
 * one gamepad button. What differs from the defaults is kept in URPGSettings; test runs get the defaults and write nothing.
 */
namespace RPGKeys
{
	constexpr int32 Count = static_cast<int32>(ERPGAction::Count);

	/** The weapon in a slot of the toolbar, 0 to 5. */
	inline ERPGAction GetWeapon(int32 SlotIndex) { return static_cast<ERPGAction>(static_cast<int32>(ERPGAction::Weapon1) + SlotIndex); }

	RPG_API FName GetId(ERPGAction Action);
	RPG_API FText GetName(ERPGAction Action);
	/** Invalid when the action has none. */
	RPG_API FKey GetKey(ERPGAction Action);
	RPG_API FKey GetPad(ERPGAction Action);
	RPG_API bool IsFixed(ERPGAction Action);
	/** The game cannot be played without it, so it always keeps a key. */
	RPG_API bool IsNeeded(ERPGAction Action);
	/** False for walking, which stays on the left stick. */
	RPG_API bool TakesPad(ERPGAction Action);

	/** True for the key and for the gamepad button of the action. */
	RPG_API bool Matches(ERPGAction Action, const FKey& Key);
	/** Keys that only steer a menu or panel while one is open, whatever action they are on. */
	RPG_API bool IsMenuKey(const FKey& Key);
	/** Escape, the wheel, the Windows keys and a few others that the game needs cannot be chosen. */
	RPG_API bool CanBind(const FKey& Key);

	/**
	 * A gamepad button changes the button, anything else the key. A taken one swaps with its owner. False when refused.
	 * OutMessage says for the player what happened.
	 */
	RPG_API bool Set(ERPGAction Action, const FKey& Key, FText& OutMessage);
	/** Takes the key away, or the button when there is no key. Refused for what is needed to play. */
	RPG_API bool Clear(ERPGAction Action, FText& OutMessage);
	/** Back to the default, swapping with whoever has it now. */
	RPG_API void Reset(ERPGAction Action);
	RPG_API void ResetAll();

	/** The name for a sentence: "Q", "LMB", "Space", "Mouse 4", "Num 5". "--" for none. */
	RPG_API FString GetLabel(const FKey& Key);
	/** Short enough for a key plate on the toolbar. Gamepad buttons give the names of their pictures, see FRPGArtPainter::KeyPlate. */
	RPG_API FString GetShortLabel(const FKey& Key);

	// The same for the key of an action. The text stays valid until the keys change.
	RPG_API const TCHAR* GetKeyLabel(ERPGAction Action);
	RPG_API const TCHAR* GetCapLabel(ERPGAction Action);
	RPG_API const TCHAR* GetPadLabel(ERPGAction Action);

	/** After every change. */
	RPG_API FSimpleMulticastDelegate& OnChanged();
}
