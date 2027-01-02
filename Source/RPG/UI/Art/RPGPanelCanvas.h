#pragma once

#include "CoreMinimal.h"
#include "Layout/Geometry.h"
#include "Styling/SlateBrush.h"
#include "Templates/UniquePtr.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGUIArt.h"

class FSlateWindowElementList;

/**
 * The art of the bag, the forge and the watchfire: windows, slots, buttons and the parts of weapons, painted much finer than they are shown.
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

	/** Shows the whole picture. Copy it and set the UV region to show one sprite. Only when ready. */
	const FSlateBrush& GetBrush() const { return Picture->GetBrush(); }
	FVector2f GetTextureSize() const { return FVector2f(Picture->GetSize()); }

private:
	FRPGPanelArt();

	bool LoadPlaces(const FString& Path);
	/** Lets go of the texture before the object system shuts down. */
	void Release();

	TUniquePtr<FRPGUIPicture> Picture;
	TMap<FName, FRPGUIArt::FSprite> Sprites;
};

/**
 * Draws the panels, inside OnPaint of a leaf widget, in the units of FRPGArtPainter: the screen is 540 of them high.
 *
 * Two textures are in use: this one, and the one of FRPGArtPainter with the weapons, spells and key plates. What Kit() draws, and all
 * letters, lie above what the canvas draws, whatever the order, until Raise() puts a new layer over everything so far.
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
	void Rect(float X, float Y, float Width, float Height, const FLinearColor& Color);
	/** Unknown names draw nothing. */
	void Sprite(FName Name, float X, float Y, const FLinearColor& Tint = FLinearColor::White);
	/** The same in any size, for the large pictures. False when there is none of this name. */
	bool Picture(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White);
	/** A straight line between two points. */
	void Line(const FVector2f& From, const FVector2f& To, const FLinearColor& Color, float Thickness = 1.f);
	/** Corners keep their size, the rest is stretched from the middle of the sprite. */
	void NineSlice(FName Name, float X, float Y, float Width, float Height, float Border, const FLinearColor& Tint = FLinearColor::White);

	/** Capitals of 7. X is the left edge, the centre or the right edge. Y is the top of the capitals. */
	void SmallText(const FString& String, float X, float Y, const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left);
	static int32 MeasureSmallText(const FString& String);
	static TArray<FString> WrapSmallText(const FString& String, int32 MaxWidth);

private:
	/** Draws a part of the texture, as FSprite::GetRegion gives it. */
	void Quad(const FBox2f& Region, float X, float Y, float Width, float Height, const FLinearColor& Tint);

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
