#pragma once

#include "CoreMinimal.h"

class UPrimitiveComponent;

/**
 * Marks what has to stand out from the scenery: characters and loot. M_RPG_Pixelate (Tools/Unreal/create_materials.py) gives the marked
 * ones a dark line around them and a light edge in the colour of their kind, and lets everything else step back.
 */
namespace RPGFocus
{
	/** On an actor without health: it lies there to be picked up. */
	RPG_API extern const FName LootTag;

	/** By the owner: the player and what flies from the player's hand, enemies, or loot. */
	RPG_API void Mark(UPrimitiveComponent& Component);
	/** The same as loot, whoever owns it: chests, shrines and cold watchfires. */
	RPG_API void MarkThing(UPrimitiveComponent& Component);
	RPG_API void Clear(UPrimitiveComponent& Component);
}
