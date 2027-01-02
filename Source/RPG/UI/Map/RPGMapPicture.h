#pragma once

#include "CoreMinimal.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "UI/Art/SRPGMenuScreens.h"

/** Draws the sheets of the maps and the markers on them, in units, see RPGArtPainter.h. */
namespace RPGMapPicture
{
	/** Side of a cell of map_markers.png. */
	constexpr int32 MarkerCell = 48;

	/** The cells of map_markers.png, from the left. markers() in Tools/UI/make_map.py. */
	enum class EMarker : uint8
	{
		Cleared,
		Open,
		Locked,
		Here,
		Chosen,
		Glow
	};

	/** A cell of the markers or the whole sheet, with the geometry that FRPGArtPainter uses. */
	inline void DrawPart(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Source,
		const FIntRect& From, const FVector2f& To, const FLinearColor& Tint, float Scale = 1.f)
	{
		if (!Source || !Source->IsReady())
		{
			return;
		}
		const float LayoutScale = FMath::Max(Allotted.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
		const FVector2f DeviceSize = FVector2f(Allotted.GetLocalSize()) * LayoutScale;
		const float PixelScale = FRPGArtPainter::GetPixelScale(DeviceSize);
		const FGeometry Geometry = Allotted.MakeChild(DeviceSize / PixelScale, FSlateLayoutTransform(PixelScale / LayoutScale));

		const FVector2f Texture(static_cast<float>(Source->GetSize().X), static_cast<float>(Source->GetSize().Y));
		FSlateBrush Brush = Source->GetBrush();
		Brush.SetUVRegion(FBox2f(FVector2f(From.Min.X / Texture.X, From.Min.Y / Texture.Y), FVector2f(From.Max.X / Texture.X, From.Max.Y / Texture.Y)));
		FSlateDrawElement::MakeBox(Elements, Layer,
			Geometry.ToPaintGeometry(FVector2f(static_cast<float>(From.Width()), static_cast<float>(From.Height())) * Scale,
				FSlateLayoutTransform(To)),
			&Brush, ESlateDrawEffect::None, Tint);
	}

	inline void DrawPart(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Source,
		const FIntRect& From, const FIntPoint& To, const FLinearColor& Tint)
	{
		DrawPart(Elements, Allotted, Layer, Source, From, FVector2f(static_cast<float>(To.X), static_cast<float>(To.Y)), Tint);
	}

	/** For the small map. */
	inline void DrawMarkerScaled(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Markers,
		EMarker Marker, const FVector2f& Center, float Scale, const FLinearColor& Tint)
	{
		const int32 Left = static_cast<int32>(Marker) * MarkerCell;
		DrawPart(Elements, Allotted, Layer, Markers, FIntRect(Left, 0, Left + MarkerCell, MarkerCell),
			Center - FVector2f(0.5f * MarkerCell * Scale, 0.5f * MarkerCell * Scale), Tint, Scale);
	}

	inline void DrawMarker(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Markers,
		EMarker Marker, const FIntPoint& Center, const FLinearColor& Tint)
	{
		const int32 Left = static_cast<int32>(Marker) * MarkerCell;
		DrawPart(Elements, Allotted, Layer, Markers, FIntRect(Left, 0, Left + MarkerCell, MarkerCell),
			Center - FIntPoint(MarkerCell / 2, MarkerCell / 2), Tint);
	}
}
