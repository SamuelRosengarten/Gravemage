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

	/** The weapon alone, without the halo that RPGWandArt::DrawWand puts behind its head. */
	void DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, float X, float Y, float PictureSize, const FLinearColor& Tint = FLinearColor::White);
}
