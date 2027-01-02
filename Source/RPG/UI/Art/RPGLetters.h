#pragma once

#include "CoreMinimal.h"
#include "UI/RPGUIPaint.h"

class FSlateWindowElementList;
struct FGeometry;
struct FSlateFontInfo;

/** The cuts of the two fonts. Sizes are in units of the interface, see RPGArtPainter.h: one is 2 pixels at 1080p and 4 at 4K. */
enum class ERPGLetters : uint8
{
	/** Crimson Text, half bold. Running text and lists. */
	Text,
	/** Crimson Text, bold. Labels, buttons and numbers. */
	Bold,
	/** Crimson Text, a little smaller. Hints and labels. Nothing that has to be read is smaller than this. */
	Small,
	/** Pirata One, for headings. */
	Title,
	/** Pirata One, very large. For the name of the game. */
	Gothic,
	/** Crimson Text, bold and larger than Bold. Names of things, and numbers that matter. */
	Name,
	Count
};

/**
 * The letters of the whole interface. The files are in Content/UI/Fonts, both fonts are under the SIL Open Font Licence, see NOTICE.md.
 * FRPGArtPainter, FRPGPanelCanvas and RPGPanelSkin write with these functions, and nothing else has to call them. Only for the game thread.
 */
namespace RPGLetters
{
	/** Layers that one line of text needs: its dark edge, and the letters above it. */
	constexpr int32 Layers = 2;

	/** Screen pixels per unit. Letters are as wide as whole pixels allow, so measuring has to know how large they are drawn. Painters set it. */
	void SetScale(float PixelsPerUnit);
	float GetScale();

	/** Puts the scale back at the end of a block that paints something smaller. */
	struct FKeepScale
	{
		FKeepScale() : Kept(GetScale()) {}
		~FKeepScale() { SetScale(Kept); }

	private:
		float Kept;
	};

	/** From one line to the next. */
	int32 GetLineHeight(ERPGLetters Cut);
	float Measure(const FString& String, ERPGLetters Cut);
	TArray<FString> Wrap(const FString& String, ERPGLetters Cut, float MaxWidth);

	/**
	 * Geometry has the units of the interface. X is the left edge, the centre or the right edge. Y is the top of the capitals, as it was for
	 * the pixel letters: 8 high for Text and Bold, 7 for Small, 16 for Title, 46 for Gothic and 10 for Name. Uses Layer and the one above it.
	 * Without its dark edge a line is ink, for parchment.
	 */
	void Draw(FSlateWindowElementList& Elements, int32 Layer, const FGeometry& Geometry, const FString& String, float X, float Y, ERPGLetters Cut,
		const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left, float Scale = 1.f, bool bEdge = true);
}
