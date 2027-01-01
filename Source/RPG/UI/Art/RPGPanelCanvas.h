#pragma once

#include "CoreMinimal.h"
#include "Layout/Geometry.h"
#include "Styling/SlateBrush.h"
#include "Templates/UniquePtr.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGUIArt.h"

class FSlateWindowElementList;

/**
 * The art of the bag and the merging table: slots, buttons, a picture of every item, and a smaller cut of the pixel font.
 * Tools/UI/make_panels.py draws both files, Content/UI/panel_atlas.png and panel_atlas.json. Only for the game thread.
 */
class FRPGPanelArt
{
public:
	/** Loads the files on first use. */
	static FRPGPanelArt& Get();

	/** False when the files are missing. RPGPanelSkin then draws with the parts of FRPGArtPainter. */
	bool IsReady() const { return Picture.IsValid() && Picture->IsReady(); }

	const FRPGUIArt::FSprite* Find(FName Name) const { return Sprites.Find(Name); }
	const FRPGUIArt::FFont& GetSmallFont() const { return SmallFont; }

	/** Shows the whole picture. Copy it and set the UV region to show one sprite. Only when ready. */
	const FSlateBrush& GetBrush() const { return Picture->GetBrush(); }
	FIntPoint GetTextureSize() const { return Picture->GetSize(); }

private:
	FRPGPanelArt();

	bool LoadPlaces(const FString& Path);
	/** Lets go of the texture before the object system shuts down. */
	void Release();

	TUniquePtr<FRPGUIPicture> Picture;
	TMap<FName, FRPGUIArt::FSprite> Sprites;
	FRPGUIArt::FFont SmallFont;
};

/**
 * Draws the panels, inside OnPaint of a leaf widget. One unit is one pixel of the art, always a whole number of screen pixels:
 * 2 at 1080p, 3 at 1440p and 4 at 4K. Positions are whole units.
 *
 * Two textures are in use: this one, and the one of FRPGArtPainter with the wands, spells, large letters and key plates. What Kit()
 * draws lies above what the canvas draws, whatever the order, until Raise() puts a new layer over everything so far.
 */
class FRPGPanelCanvas
{
public:
	FRPGPanelCanvas(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer);

	/** The widget's own units in one unit of the canvas, for the mouse. */
	static float GetDesignScale(const FGeometry& AllottedGeometry);

	/** Of the widget. */
	FVector2f GetSize() const { return Size; }
	/** Highest layer used so far, for the return value of OnPaint. */
	int32 GetLayer() const { return KitPainter.IsValid() ? FMath::Max(Layer, KitPainter->GetLayer()) : Layer; }
	void Raise();
	FRPGArtPainter& Kit();

	bool HasArt() const { return Art.IsReady(); }
	bool HasSprite(FName Name) const { return Art.Find(Name) != nullptr; }
	void Rect(int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Color);
	/** Unknown names draw nothing. */
	void Sprite(FName Name, int32 X, int32 Y, const FLinearColor& Tint = FLinearColor::White);
	/** The same in any size, for the large pictures. False when there is none of this name. */
	bool Picture(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint = FLinearColor::White);
	/** A straight line between two points. */
	void Line(const FVector2f& From, const FVector2f& To, const FLinearColor& Color, float Thickness = 1.f);
	/** Corners keep their size, the rest is stretched from the pixel in the middle. */
	void NineSlice(FName Name, int32 X, int32 Y, int32 Width, int32 Height, int32 Border);

	/** Capitals of 7 pixels. X is the left edge, the centre or the right edge. Y is the top of the capitals. */
	void SmallText(const FString& String, int32 X, int32 Y, const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left);
	static int32 MeasureSmallText(const FString& String);
	static TArray<FString> WrapSmallText(const FString& String, int32 MaxWidth);

private:
	static int32 GetPixelScale(const FGeometry& AllottedGeometry);
	/** Draws a rectangle of the texture. */
	void Quad(const FIntRect& From, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint);

	FSlateWindowElementList& Elements;
	const FRPGPanelArt& Art;
	/** A copy of the art's brush. Its UV region changes with every sprite. */
	FSlateBrush Brush;
	FGeometry Geometry;
	FGeometry KitGeometry;
	FVector2f Size;
	int32 Layer;
	TUniquePtr<FRPGArtPainter> KitPainter;
};
