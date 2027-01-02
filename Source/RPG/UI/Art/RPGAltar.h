#pragma once

#include "CoreMinimal.h"
#include "Layout/Geometry.h"
#include "Misc/Optional.h"
#include "UI/Art/RPGArtPainter.h"

/** The wings of the altarpiece, in the order of their gables. */
enum class ERPGWing : uint8
{
	Character,
	Forge,
	Tree,
	Map,
	Book,
	Count
};

/** Ink on parchment. Worth, better and worse have their own, because the colours for dark wood cannot be read there. */
namespace RPGInk
{
	const FLinearColor Black(FColor(40, 22, 16));
	/** Explanations and anything less important. */
	const FLinearColor Pale(FColor(84, 54, 38));
	const FLinearColor Good(FColor(34, 92, 30));
	const FLinearColor Bad(FColor(150, 24, 18));
	/** What is yours to take. */
	const FLinearColor Gold(FColor(134, 78, 10));

	FLinearColor Rarity(ERPGRarity Value);
}

/**
 * THE ALTARPIECE. Every menu is a wing of one black altarpiece: always the same frame, and the same thing in the same place. docs/UI.md says
 * why. Everything is measured in a field of 960 by 540 units in the middle of the screen:
 *
 *     RPGAltar::Back(Painter, Open);                     // the dark behind it, over the whole screen
 *     Painter.Center(RPGAltar::Width, RPGAltar::Height);
 *     RPGAltar::Boards(Painter, 404, 50, 532, 464);      // old oak, where words stand
 *     RPGAltar::Slot(Painter, X, Y, 46, Row->Rarity);    // everything of the screen
 *     RPGAltar::Frame(Painter, View);                    // last: the frame lies over the edges of all that
 *     const FVector2f Point = RPGAltar::ToField(MyGeometry, MouseEvent.GetScreenSpacePosition());
 *
 * Words on wood are written with Text, words on parchment with Ink. Three sizes: Title, Name, and Text or Bold.
 * Tools/UI/altar.py carves it, Tools/UI/mock_altar.py shows the screens without the engine: change the layouts together.
 */
namespace RPGAltar
{
	constexpr int32 Width = 960;
	constexpr int32 Height = 540;
	/** What the frame leaves free: below Top, above Foot, and Side from both edges. */
	constexpr int32 Top = 50;
	constexpr int32 Foot = 514;
	constexpr int32 Side = 24;
	/** Seconds until the wings are open. */
	constexpr float OpenSeconds = 0.2f;

	/** A key and what it does. Keys are named as for FRPGArtPainter::KeyPlate. */
	struct FHint
	{
		FString Key;
		FString What;
	};

	struct FView
	{
		ERPGWing Wing = ERPGWing::Character;
		/** Seconds since the menu was opened. Also moves flames and embers. */
		float Age = 10.f;
		/** The gable under the mouse, or INDEX_NONE. */
		int32 Hovered = INDEX_NONE;
		/** The shoulder buttons turn the wings, and Tab does on a keyboard. */
		bool bPad = false;
		TArray<FHint> Hints;
		/** For what is no wing, as a fire or a choice: one broad gable with this name in the place of the five. */
		FString Title;
	};

	// --- Places --------------------------------------------------------------------------------------------------------

	/** How much smaller the field is than it was made, on screens that have no room for it. */
	float GetFit(const FIntPoint& Screen);
	/** From a point of the screen to the field. */
	FVector2f ToField(const FGeometry& Geometry, const FVector2f& ScreenPosition);
	/** The way back, for test scripts. */
	FVector2f FromField(const FGeometry& Geometry, const FVector2f& Point);
	/** From a share of the screen, as of something in the world behind it. */
	FVector2f ShareToField(const FVector2f& Share, const FIntPoint& Screen);
	/** From the field to the units of a whole screen, for buttons of SRPGMenuScreen. Nothing changes when the screen is the field. */
	FRPGArtRect ToScreen(const FRPGArtRect& Area, const FIntPoint& Screen);
	/** The gable of a wing. */
	FRPGArtRect GetGable(ERPGWing Wing);
	/** The wing whose gable is there, or nothing. */
	TOptional<ERPGWing> FindGable(const FVector2f& Point);
	/** The next one to the right, or to the left. Goes around. */
	ERPGWing GetNext(ERPGWing Wing, int32 Step);
	FText GetName(ERPGWing Wing);
	/** Call once in every paint of a wing. Seconds since the altarpiece was opened, which goes on when one wing follows the other. */
	float Touch();
	/** 0 shut, 1 open. Fast at first. */
	float GetOpening(float Age);

	// --- The frame -----------------------------------------------------------------------------------------------------

	/** Darkens the whole screen. Before Center. */
	void Back(FRPGArtPainter& Painter, float Strength);
	/** Old oak behind words. Parts of one picture, so that the boards run on from one area to the next. */
	void Boards(FRPGArtPainter& Painter, float X, float Y, float W, float H, const FLinearColor& Tint = FLinearColor::White);
	void Frame(FRPGArtPainter& Painter, const FView& View);
	/** The niche of a figure, 384 by 464: two pillars, a pointed bow, briars over it, and two candles. */
	void Arch(FRPGArtPainter& Painter, float X, float Y, float Time);

	// --- Grounds for words ---------------------------------------------------------------------------------------------

	/** A sunken field with a moulding. Leave 16 free on each side. */
	void Page(FRPGArtPainter& Painter, float X, float Y, float W, float H);
	/** Parchment: what is said about one thing. Leave 22 free on each side and write with Ink. */
	void Slip(FRPGArtPainter& Painter, float X, float Y, float W, float H);
	/** Dark leather, for short words over everything else. Leave 11 free. */
	void Card(FRPGArtPainter& Painter, float X, float Y, float W, float H);
	/** Soft darkness behind something that stands out. */
	void Shade(FRPGArtPainter& Painter, float X, float Y, float W, float H, float Strength = 1.f);
	/** Soot behind one line of letters. Y is the top of its capitals. W counts the ends, which fade over a quarter of it. */
	void Soot(FRPGArtPainter& Painter, float CenterX, float Y, float W, float Strength = 1.f);
	/** A silver line with thorns. */
	void Divide(FRPGArtPainter& Painter, float CenterX, float Y, float W);
	/** A thin line of ink. */
	void InkLine(FRPGArtPainter& Painter, float X, float Y, float W);

	// --- Things --------------------------------------------------------------------------------------------------------

	enum class EClaws : uint8
	{
		None,
		/** Silver: under the hand. */
		Hover,
		/** Gold: chosen. */
		Chosen
	};

	/** A niche of any size; up to 46 it has the thinner rim. Worth is told by light and by the number of stones. Not set for an empty place. */
	void Slot(FRPGArtPainter& Painter, float X, float Y, float Size, const TOptional<ERPGRarity>& Rarity, EClaws Claws = EClaws::None, float Opacity = 1.f);
	/** The room for the picture in a slot, from its corner. */
	constexpr float GetSlotInset(float Size) { return Size * 0.12f; }
	/** At least 20 high and 60 wide. Under the hand its rim burns. */
	void Button(FRPGArtPainter& Painter, const FRPGArtRect& Area, const FString& Label, ERPGButtonState State);
	/** Claws around something else. Half is half the side of what they hold. */
	void Claws(FRPGArtPainter& Painter, float CenterX, float CenterY, float Half, EClaws Kind, float Opacity = 1.f);
	/** Wax with a star in it, 40 wide at Scale 1. */
	void Seal(FRPGArtPainter& Painter, float CenterX, float CenterY, ERPGRarity Rarity, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);
	/** Foot is the wick. Scale 1 belongs to a candle that is 8 thick. */
	void Flame(FRPGArtPainter& Painter, float X, float FootY, float Scale, float Time);
	enum class EDoor : uint8
	{
		Cold,
		/** Under the hand: its frame burns. */
		Lit,
		/** Behind bars. */
		Shut
	};

	/** A niche with a pointed bow, 104 by 146 at Scale 1. X and Y are its corner. */
	void Door(FRPGArtPainter& Painter, float X, float Y, EDoor Kind, float Scale = 1.f);
	/** A silver thread from a slot to where a thing is worn. */
	void Tie(FRPGArtPainter& Painter, const FVector2f& From, const FVector2f& To, float Strength);

	enum class EMedal : uint8
	{
		Open,
		/** Chained. */
		Locked,
		/** Its bearer is dead. */
		Freed,
		/** In a golden wreath: the one that is fought now. */
		Big
	};

	/** A face in a round frame, 40 wide at Scale 1 without its thorns. Who is the id of an enemy or its visual. */
	void Medal(FRPGArtPainter& Painter, float CenterX, float CenterY, FName Who, EMedal Kind, float Scale = 1.f, float Opacity = 1.f);
}
