#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/RPGWandArt.h"

class URPGDataSubsystem;

/** Which picture an item has. Owned wands are copies with an id of their own, so their design is found through GetLookId. */
namespace RPGItemArt
{
	/** A merged wand shows the heads of both wands that went into it. Attack gives the colour of a simple one. */
	FRPGWandLook GetWandLook(const URPGDataSubsystem& Data, const FRPGItemRow& Wand, const FRPGSpellRow* Attack = nullptr);

	/** The painted wand alone, without the halo that RPGWandArt::DrawWand puts behind its head. PictureSize is 16, 32, 40 or 80. */
	void DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, int32 X, int32 Y, int32 PictureSize, const FLinearColor& Tint = FLinearColor::White);

	/** Name in the panel atlas of the picture of 32 pixels. Every item of Items.json that is not a wand has one. */
	FName GetSpriteName(const FRPGItemRow& Item);
}
