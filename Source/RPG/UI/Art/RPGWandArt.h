#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/RPGArtPainter.h"

/**
 * Weapons, drawn with FRPGArtPainter wherever they appear.
 *
 *     const FRPGWandLook Look = FRPGWandLook::FromItem(ItemRow, SpellRow, Data); // any weapon, merged ones too
 *     RPGWandArt::DrawWand(Painter, Look, X, Y, 40.f);                           // any size
 *
 * The pictures are renders of the models (Tools/Blender/icons_things.py) under the ids of Items.json. An unknown id gets one of the others.
 */

class URPGDataSubsystem;

/** What a wand looks like. Two designs mean a merged wand: both heads, bound together with wire. */
struct FRPGWandLook
{
	/** Id of the wand in Items.json. */
	FName Design;
	/** None for a simple wand. The same as Design when a wand was merged with its like. */
	FName SecondDesign;
	/** Colour of the glowing head, and of the second one. */
	ERPGElement Element = ERPGElement::Arcane;
	ERPGElement SecondElement = ERPGElement::Arcane;
	ERPGRarity Rarity = ERPGRarity::Common;

	bool IsMerged() const { return !SecondDesign.IsNone(); }

	/** Colours the heads. Of two elements, each head gets the one that is its own. */
	void SetElements(ERPGElement Primary, ERPGElement Secondary);

	/**
	 * The design is that of FRPGItemRow::GetLookId. A merged wand also shows the design of its other parent, which Data finds.
	 * Without Data the two halves of its name have to do. Without the spell, every head has the usual colour of its design.
	 */
	static FRPGWandLook FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell = nullptr, const URPGDataSubsystem* Data = nullptr);
};

namespace RPGWandArt
{
	/** Light colour of an element, for tints and text. */
	FLinearColor GetElementColor(ERPGElement Element);

	/** Any weapon in a square of Size. Glow is the light behind its head: 1 when it is ready, 0 for none. */
	void DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, float X, float Y, float Size, float Glow = 1.f,
		const FLinearColor& Tint = FLinearColor::White);
}
