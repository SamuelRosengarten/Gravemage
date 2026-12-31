#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Layout/Geometry.h"

class FSlateWindowElementList;
struct FSlateBrush;

/** Colours of the wooden, parchment and blood look. Linear values made from sRGB. */
namespace RPGPalette
{
	const FLinearColor Outline(FColor(24, 13, 9));
	const FLinearColor WoodDark(FColor(66, 36, 20));
	const FLinearColor Wood(FColor(112, 66, 36));
	const FLinearColor WoodLight(FColor(158, 102, 56));
	const FLinearColor Slot(FColor(44, 27, 20));
	const FLinearColor Parchment(FColor(232, 208, 160));
	const FLinearColor ParchmentDark(FColor(198, 166, 114));
	const FLinearColor Ink(FColor(58, 34, 22));
	const FLinearColor Cream(FColor(255, 241, 208));
	const FLinearColor Blood(FColor(150, 8, 14));
	const FLinearColor BloodDark(FColor(84, 3, 9));
	const FLinearColor BloodBright(FColor(226, 28, 30));
	const FLinearColor Mana(FColor(44, 98, 226));
	const FLinearColor ManaBright(FColor(110, 176, 255));
	const FLinearColor XP(FColor(130, 204, 62));
	const FLinearColor Gold(FColor(255, 200, 52));
	const FLinearColor Good(FColor(44, 128, 40));
	const FLinearColor Bad(FColor(186, 20, 20));
}

enum class ERPGTextAlign : uint8
{
	Left,
	Center,
	Right
};

enum class ERPGFont : uint8
{
	Bold,
	Heavy
};

/** 12 by 12 pixel art, one string per row. See RPGUIPaint.cpp for the letters. */
struct FRPGPixelIcon
{
	const TCHAR* Rows[12];
};

/**
 * Immediate-mode drawing for the game UI, used inside OnPaint.
 * Everything is measured in design units: the screen is always 1080 units high, whatever the resolution or DPI scale.
 */
class FRPGPainter
{
public:
	FRPGPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer);

	/** Converts between the widget's own space and design units. */
	static float GetDesignScale(const FGeometry& AllottedGeometry);

	FVector2f GetSize() const { return Size; }
	/** Highest layer used so far, for the return value of OnPaint. */
	int32 GetLayer() const { return Layer; }
	/** Multiplies the alpha of everything drawn after this. */
	void SetOpacity(float InOpacity) { Opacity = FMath::Clamp(InOpacity, 0.f, 1.f); }

	void Rect(float X, float Y, float Width, float Height, const FLinearColor& Color);
	/** Fades from one colour to the other, left to right or top to bottom. */
	void Gradient(float X, float Y, float Width, float Height, const FLinearColor& From, const FLinearColor& To, bool bLeftToRight);
	/** X is the left edge, the centre or the right edge, depending on Align. Y is the top. */
	void Text(const FString& String, float X, float Y, float FontSize, const FLinearColor& Color,
		ERPGTextAlign Align = ERPGTextAlign::Left, ERPGFont Font = ERPGFont::Bold, int32 OutlineSize = 0);
	static FVector2f MeasureText(const FString& String, float FontSize, ERPGFont Font = ERPGFont::Bold);
	static TArray<FString> WrapText(const FString& String, float FontSize, float MaxWidth);

	/** Wooden board with a bevel and clipped corners. */
	void WoodPanel(float X, float Y, float Width, float Height);
	void ParchmentPanel(float X, float Y, float Width, float Height);
	/** Sunken square for an item or a spell. */
	void SlotFrame(float X, float Y, float SlotSize, const FLinearColor& Rim);
	void Bar(float X, float Y, float Width, float Height, float Fraction, float TrailFraction, const FLinearColor& Fill, const FLinearColor& Shine);
	/** Pixelated round flask, filled from the bottom. */
	void Orb(float CenterX, float CenterY, float Radius, float Fraction, const FLinearColor& Fill, const FLinearColor& Shine, float Time);
	void Icon(const FRPGPixelIcon& Pixels, float X, float Y, float IconSize, const FLinearColor& Main);
	/** A repeatable splash of blood with a few drips. */
	void Splatter(float X, float Y, float Scale, int32 Seed);

private:
	enum class EKind : uint8
	{
		None,
		Box,
		Gradient,
		Text
	};

	/** Slate does not order different element kinds inside one layer, so each change of kind opens a new layer. */
	void BeginKind(EKind Kind);

	FSlateWindowElementList& Elements;
	const FSlateBrush* WhiteBrush;
	FGeometry Geometry;
	FVector2f Size;
	int32 Layer;
	float Opacity = 1.f;
	EKind LastKind = EKind::None;
};

namespace RPGUIIcons
{
	const FRPGPixelIcon& ForItem(const FRPGItemRow& Row);
	FLinearColor ItemColor(const FRPGItemRow& Row);
	const FRPGPixelIcon& ForElement(ERPGElement Element);
	const FRPGPixelIcon& ForEquipmentSlot(int32 EquipmentIndex);
	const FRPGPixelIcon& Lock();
	const FRPGPixelIcon& Skull();
	const FRPGPixelIcon& Coin();
	const FRPGPixelIcon& Potion();
}
