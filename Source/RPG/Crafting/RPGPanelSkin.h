#pragma once

#include "CoreMinimal.h"
#include "Containers/ArrayView.h"
#include "Core/RPGDataRows.h"
#include "Misc/Optional.h"
#include "UI/Art/RPGPanelCanvas.h"
#include "UI/Art/RPGWandArt.h"

/**
 * The look of the bag and the merging table. Both widgets only decide what is where and call these functions. No function knows
 * about gameplay or handles input. Everything is in units, see FRPGPanelCanvas.
 *
 * Surfaces are dark and flat. Colour always means something: rarity, the selection in gold, the mouse in cream, better in green and
 * worse in red. Tools/UI/panel_mockup.py draws the same without the engine.
 */
namespace RPGPanelSkin
{
	/** What the widgets draw on. */
	using FCanvas = FRPGPanelCanvas;

	enum class EText : uint8
	{
		/** Name of a window. */
		Title,
		/** Name of a section or of the thing being shown. */
		Heading,
		Body,
		/** Numbers that matter. */
		Value,
		/** Hints and labels. */
		Small
	};

	enum class ETone : uint8
	{
		Normal,
		Dim,
		Good,
		Bad,
		/** Traits, twists and gold. */
		Accent,
		/** Not there or not possible. */
		Off
	};

	enum class EButton : uint8
	{
		Disabled,
		Ready,
		Hovered,
		Pressed
	};

	enum class ESign : uint8
	{
		/** 9 by 6. */
		Up,
		Down,
		/** 12 by 12. */
		Plus,
		/** 14 by 13. */
		Becomes,
		/** 13 by 13, for the corner of a cell that is in use. */
		Check
	};

	enum class EEmpty : uint8
	{
		Hat,
		Robe,
		Ring,
		Wand
	};

	/** For grids. */
	constexpr float CellSize = 36.f;
	/** For what is worn, and for the parts of a weapon. */
	constexpr float SlotSize = 50.f;
	/** For the one thing that matters most. */
	constexpr float LargeSize = 90.f;

	struct FSlotLook
	{
		/** Of the content. Not set for an empty place. */
		TOptional<ERPGRarity> Rarity;
		bool bHovered = false;
		/** In use elsewhere, as on the table. */
		bool bMarked = false;
		/** Not open yet. */
		bool bLocked = false;
		/** What the mouse carries may be dropped here. */
		bool bTarget = false;
	};

	/** A key and what it does. LMB and RMB give a picture of the mouse. */
	struct FHint
	{
		const TCHAR* Key;
		const TCHAR* What;
	};

	float GetLineHeight(EText Style);
	FLinearColor GetToneColor(ETone Tone);
	/** For text. */
	FLinearColor GetRarityColor(ERPGRarity Rarity);
	/** Where a window of this size stands: on the right, beside the figure of URPGWardrobeComponent. In a fight the left shows the game. */
	FVector2f GetWindowOrigin(const FVector2f& ScreenSize, float Width, float Height);

	void Window(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Title);
	/** A dark ground for words over the world, without a title. */
	void Plate(FCanvas& Painter, float X, float Y, float Width, float Height);
	/** A thin line, across or down. */
	void Rule(FCanvas& Painter, float X, float Y, float Width, float Height);
	/** Every other row of a table. */
	void Band(FCanvas& Painter, float X, float Y, float Width, float Height);
	/** Lies over everything before it. */
	void Tooltip(FCanvas& Painter, float X, float Y, float Width, float Height, ERPGRarity Rarity);
	/** Size is one of the three above. */
	void Slot(FCanvas& Painter, float X, float Y, float Size, const FSlotLook& Look);
	void Button(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, EButton State);
	/** 22 high looks best. */
	void Tab(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, bool bActive, bool bHovered);
	/** 6 wide. Fraction is how much of the content is visible, Position goes from 0 to 1. */
	void ScrollBar(FCanvas& Painter, float X, float Y, float Height, float Fraction, float Position);
	void Sign(FCanvas& Painter, ESign Which, float X, float Y, ETone Tone = ETone::Normal);

	// Pictures. X and Y are the corner of the slot, and Size is the size of the slot.
	void ItemIcon(FCanvas& Painter, float X, float Y, const FRPGItemRow& Item, float Opacity = 1.f, float Size = CellSize);
	/** Attack is the round emblem in the corner, as on the toolbar. It may be null. */
	void WandIcon(FCanvas& Painter, float X, float Y, float Size, const FRPGWandLook& Look, const FRPGSpellRow* Attack, float Opacity = 1.f);
	void EmptyIcon(FCanvas& Painter, float X, float Y, float Size, EEmpty Which);
	/** 11 square, for lists. */
	void ElementIcon(FCanvas& Painter, float X, float Y, ERPGElement Element);
	/** How many there are in a cell. Nothing for one. */
	void Count(FCanvas& Painter, float X, float Y, int32 Number);
	void KeyPlate(FCanvas& Painter, const FString& Key, float CenterX, float Y);
	void Hints(FCanvas& Painter, TConstArrayView<FHint> Entries, float X, float Y);

	/** Y is the top of the capitals. */
	void Text(FCanvas& Painter, const FString& String, float X, float Y, EText Style, const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left);
	void Text(FCanvas& Painter, const FString& String, float X, float Y, EText Style, ETone Tone = ETone::Normal, ERPGTextAlign Align = ERPGTextAlign::Left);
	float MeasureText(const FString& String, EText Style);
	TArray<FString> Wrap(const FString& String, EText Style, float MaxWidth);
}
