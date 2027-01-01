#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

class AActor;
class USceneComponent;
struct FRPGItemRow;

/**
 * What the weapons of the swinging classes look like in the hand, on the ground and in the air. One design for each row of
 * Items.json, put together from engine shapes until there is art. Wands are not in here: theirs is part of the mage's model.
 *
 * Art replaces a design as soon as it exists: /Game/Weapons/SM_Weapon_<ItemId>, and SM_Weapon_<ItemId>_Off for the left hand.
 * The grip is at the origin and the weapon points along +X, its flat side up. Centimetres for a body of 140.
 */
namespace RPGWeaponModel
{
	/** What the right hand holds. Everything hangs on Parent and belongs to Host. */
	void AddMain(AActor& Host, USceneComponent& Parent, FName LookId);
	/** The shield, or the second dagger. Nothing for weapons that take both hands. */
	void AddOff(AActor& Host, USceneComponent& Parent, FName LookId);

	/** Both parts, crossed, around the middle of Parent. */
	void AddPile(AActor& Host, USceneComponent& Parent, const FRPGItemRow& Row);

	/** The part that a class throws. Plain ones are a single shape, for the splinters of merged attacks. */
	void AddThrown(AActor& Host, USceneComponent& Parent, FName LookId, ERPGWeaponFamily Family, bool bPlain);

	/** Light along the edges of everything that hangs on Parent, over its own material. 0 takes it away. Does nothing without the effect art. */
	void SetGlow(USceneComponent& Parent, const FLinearColor& Color, float Strength);
	/** Leaves nothing but that light: a weapon that is not there. */
	void MakeGhost(USceneComponent& Parent, const FLinearColor& Color, float Strength);

	/** A flag on a pole, standing on Parent. */
	void AddBanner(AActor& Host, USceneComponent& Parent, const FLinearColor& Color);
}
