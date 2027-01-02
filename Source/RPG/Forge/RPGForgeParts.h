#pragma once

#include "UI/Art/RPGAltar.h"

class URPGDataSubsystem;
struct FRPGItemRow;
struct FRPGSpellRow;
struct FRPGTrophyRow;

/** Pictures of weapons, grips, hearts and pieces, for all pages of the forge. X and Y are the corner of the slot and Size is that of the slot. */
namespace RPGForgeParts
{
	/** Parts that nobody has painted yet are a patch of their colour with a letter. */
	void Paint(FRPGArtPainter& Painter, const FRPGTrophyRow& Part, float X, float Y, float Size, float Opacity = 1.f);
	void PaintWeapon(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, const FRPGSpellRow* Attack, float X, float Y, float Size, float Opacity = 1.f);
	/** How much it is worth, for the light of its slot. */
	ERPGRarity GetRarity(const FRPGTrophyRow& Part);
	/** A line of words over the smithy, with soot behind it. */
	void Say(FRPGArtPainter& Painter, const FString& Words, float CenterX, float Y, ERPGPixelFont Font, const FLinearColor& Color);
}
