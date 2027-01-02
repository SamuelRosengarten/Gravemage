#include "UI/Art/RPGArtPainter.h"

#include "Framework/Application/SlateApplication.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGPanelCanvas.h"
#include "UI/Art/RPGWandArt.h"

namespace RPGArtPainterPrivate
{
	/** Units of the screen from top to bottom. */
	constexpr float ScreenHeight = 540.f;
	constexpr float MinWidth = 640.f;
	constexpr int32 ScrollWidth = 10;
	constexpr int32 MinThumb = 18;

	FLinearColor Fade(const FLinearColor& Color, float Opacity)
	{
		return Color.CopyWithNewOpacity(Color.A * Opacity);
	}

	template <typename EnumType>
	FString EnumName(EnumType Value)
	{
		return StaticEnum<EnumType>()->GetNameStringByValue(static_cast<int64>(Value));
	}

	FName GetSpellSprite(FName SpellId)
	{
		return FName(*(TEXT("spell_") + SpellId.ToString()));
	}

	FName GetSpellSprite(const FRPGUIArt& Art, const FRPGSpellRow& Row)
	{
		const FName Own = GetSpellSprite(Row.Id);
		return Art.Find(Own) ? Own : FName(*FString::Printf(TEXT("generic_%s_%s"), *EnumName(Row.Element), *EnumName(Row.Shape)));
	}

	/** Every item has a picture of its own. New ones look like the others of their kind until they get theirs. */
	FName GetItemSprite(const FRPGUIArt& Art, const FRPGItemRow& Row, ERPGResource Resource)
	{
		const auto Named = [](const TCHAR* Name) { return FName(*(FString(TEXT("loot_")) + Name)); };
		const bool bMana = Row.Type == ERPGItemType::Potion && Row.ManaAmount > Row.HealAmount;
		const FName Own = Named(*Row.GetLookId().ToString());
		if (Art.Find(Own) && !(bMana && Resource != ERPGResource::Mana))
		{
			return Own;
		}
		switch (Row.Type)
		{
		case ERPGItemType::Gold: return Named(TEXT("Gold"));
		case ERPGItemType::Potion:
			// Drawn in the colour of what it gives back.
			return Named(bMana ? *(EnumName(Resource) + TEXT("Potion")) : TEXT("HealthPotionSmall"));
		case ERPGItemType::Hat: return Named(TEXT("HatFelt"));
		case ERPGItemType::Robe: return Named(TEXT("RobeApprentice"));
		case ERPGItemType::Ring: return Named(TEXT("RingCopper"));
		default: return Named(TEXT("MatKnuckleBones"));
		}
	}
}

FLinearColor RPGArtColor::Rarity(ERPGRarity Value)
{
	switch (Value)
	{
	case ERPGRarity::Uncommon: return FLinearColor(FColor(112, 214, 112));
	case ERPGRarity::Rare: return FLinearColor(FColor(110, 164, 255));
	case ERPGRarity::Epic: return FLinearColor(FColor(198, 118, 250));
	case ERPGRarity::Legendary: return FLinearColor(FColor(255, 160, 62));
	default: return FLinearColor(FColor(196, 188, 172));
	}
}

FRPGArtPainter::FRPGArtPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer, float Zoom)
	: Elements(InElements)
	, Art(FRPGUIArt::Get())
	, HudArt(FRPGHudArt::Get())
	, AltarArt(FRPGAltarArt::Get())
	, Brush(Art.GetBrush())
	, HudBrush(HudArt.GetBrush())
	, Layer(InLayer)
{
	const float LayoutScale = FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f DeviceSize = FVector2f(AllottedGeometry.GetLocalSize()) * LayoutScale;
	const float ScreenScale = GetPixelScale(DeviceSize) * Zoom;
	Size = FIntPoint(FMath::FloorToInt32(DeviceSize.X / ScreenScale + 0.01f), FMath::FloorToInt32(DeviceSize.Y / ScreenScale + 0.01f));
	Geometry = AllottedGeometry.MakeChild(DeviceSize / ScreenScale, FSlateLayoutTransform(ScreenScale / LayoutScale));
	RPGLetters::SetScale(ScreenScale);
}

float FRPGArtPainter::GetPixelScale(const FVector2f& DeviceSize)
{
	using namespace RPGArtPainterPrivate;
	return FMath::Max(0.25f, FMath::Min(DeviceSize.Y / ScreenHeight, DeviceSize.X / MinWidth));
}

FIntPoint FRPGArtPainter::GetArtSize(const FGeometry& WidgetGeometry)
{
	const FVector2f DeviceSize = FVector2f(WidgetGeometry.GetLocalSize()) * FMath::Max(WidgetGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const float PixelScale = GetPixelScale(DeviceSize);
	// A little more, because 540 may come out as 539.9999.
	return FIntPoint(FMath::FloorToInt32(DeviceSize.X / PixelScale + 0.01f), FMath::FloorToInt32(DeviceSize.Y / PixelScale + 0.01f));
}

FIntPoint FRPGArtPainter::ToArt(const FGeometry& WidgetGeometry, const FVector2f& ScreenPosition)
{
	const float LayoutScale = FMath::Max(WidgetGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f DeviceSize = FVector2f(WidgetGeometry.GetLocalSize()) * LayoutScale;
	const FVector2f Point = FVector2f(WidgetGeometry.AbsoluteToLocal(ScreenPosition)) * (LayoutScale / GetPixelScale(DeviceSize));
	return FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y));
}

// --- Parts -----------------------------------------------------------------------------------------------------------

void FRPGArtPainter::Begin(EDrawn What, int32 Which)
{
	// What comes from elsewhere always has a layer of its own.
	if (Last != What || LastSheet != Which || What == EDrawn::Other)
	{
		Layer = GetLayer() + 1;
		Last = What;
		LastSheet = Which;
	}
}

void FRPGArtPainter::Center(int32 Width, int32 Height)
{
	const float Fit = FMath::Min3(1.f, static_cast<float>(Size.X) / Width, static_cast<float>(Size.Y) / Height);
	const float Pixels = RPGLetters::GetScale();
	// On whole pixels of the screen, so that the letters stay sharp.
	const FVector2f Corner(FMath::RoundToFloat((Size.X - Width * Fit) * 0.5f * Pixels) / Pixels, FMath::RoundToFloat((Size.Y - Height * Fit) * 0.5f * Pixels) / Pixels);
	Geometry = Geometry.MakeChild(FVector2f(static_cast<float>(Width), static_cast<float>(Height)), FSlateLayoutTransform(Fit, Corner));
	Size = FIntPoint(Width, Height);
	RPGLetters::SetScale(Pixels * Fit);
}

void FRPGArtPainter::Quad(const FRPGUIArt::FSprite& From, float FromX, float FromY, float FromW, float FromH, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	if (!Art.IsReady() || FromW == 0.f || FromH <= 0.f || Width <= 0.f || Height <= 0.f || Tint.A * Opacity <= 0.f)
	{
		return;
	}
	Begin(EDrawn::Sprites);
	Brush.SetUVRegion(From.GetRegion(Art.GetTextureSize(), FromX, FromY, FromW, FromH));
	// The element copies what it needs, so the brush may change right after.
	FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		&Brush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::Rect(float X, float Y, float Width, float Height, const FLinearColor& Color)
{
	static const FName WhiteName(TEXT("white"));
	if (const FRPGUIArt::FSprite* White = Art.IsReady() ? Art.Find(WhiteName) : nullptr)
	{
		// Its middle, so that nothing of its neighbours comes in.
		Quad(*White, White->W * 0.5f, White->H * 0.5f, 0.01f, 0.01f, X, Y, Width, Height, Color);
	}
	else if (Width > 0.f && Height > 0.f)
	{
		Begin(EDrawn::Sprites);
		FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
			FCoreStyle::Get().GetBrush("WhiteBrush"), ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Color, Opacity));
	}
}

bool FRPGArtPainter::HasSprite(FName Name) const
{
	return Art.Find(Name) != nullptr;
}

FIntPoint FRPGArtPainter::GetSpriteSize(FName Name) const
{
	const FRPGUIArt::FSprite* Found = Art.Find(Name);
	return Found ? FIntPoint(Found->W, Found->H) : FIntPoint(0, 0);
}

void FRPGArtPainter::Sprite(FName Name, float X, float Y, const FLinearColor& Tint)
{
	SpriteScaled(Name, X, Y, 1.f, Tint);
}

void FRPGArtPainter::SpriteScaled(FName Name, float X, float Y, float Scale, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(*Found, 0.f, 0.f, Found->W, Found->H, X + Found->OffsetX * Scale, Y + Found->OffsetY * Scale, Found->W * Scale, Found->H * Scale, Tint);
	}
}

void FRPGArtPainter::SpriteCentered(FName Name, float CenterX, float CenterY, const FLinearColor& Tint)
{
	const FIntPoint SpriteSize = GetSpriteSize(Name);
	Sprite(Name, CenterX - SpriteSize.X * 0.5f, CenterY - SpriteSize.Y * 0.5f, Tint);
}

FRPGPicturePlace FRPGArtPainter::Picture(const FRPGUIPicture& Source, const FVector2f& Focus, const FIntPoint& Shift)
{
	FRPGPicturePlace Place;
	const FIntPoint From = Source.GetSize();
	if (!Source.IsReady() || From.X <= 0 || From.Y <= 0)
	{
		return Place;
	}
	// Whole steps, so that everything that is drawn onto it stays where it belongs.
	Place.Step = FMath::Max(1, FMath::Max(FMath::DivideAndRoundUp(Size.X, From.X), FMath::DivideAndRoundUp(Size.Y, From.Y)));
	const int32 Width = FMath::DivideAndRoundUp(Size.X, Place.Step);
	const int32 Height = FMath::DivideAndRoundUp(Size.Y, Place.Step);
	const int32 FromX = FMath::Clamp(FMath::RoundToInt32((From.X - Width) * Focus.X) - Shift.X, 0, From.X - Width);
	const int32 FromY = FMath::Clamp(FMath::RoundToInt32((From.Y - Height) * Focus.Y) - Shift.Y, 0, From.Y - Height);
	Place.Origin = FIntPoint(-FromX * Place.Step, -FromY * Place.Step);

	FSlateBrush Whole = Source.GetBrush();
	Whole.SetUVRegion(FBox2f(FVector2f(static_cast<float>(FromX) / From.X, static_cast<float>(FromY) / From.Y),
		FVector2f(static_cast<float>(FromX + Width) / From.X, static_cast<float>(FromY + Height) / From.Y)));
	Layer = GetLayer() + 1;
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Width * Place.Step), static_cast<float>(Height * Place.Step)), FSlateLayoutTransform()),
		&Whole, ESlateDrawEffect::None, FLinearColor(1.f, 1.f, 1.f, Opacity));
	// Another texture, so what follows needs a layer of its own.
	Last = EDrawn::Nothing;
	return Place;
}

void FRPGArtPainter::SpriteStretched(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint, bool bMirrored)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(*Found, bMirrored ? Found->W : 0.f, 0.f, bMirrored ? -Found->W : Found->W, Found->H, X, Y, Width, Height, Tint);
	}
}

void FRPGArtPainter::SpritePart(FName Name, float X, float Y, float FromX, float FromY, float Width, float Height, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		const float PartWidth = FMath::Min(Width, Found->W - FromX);
		const float PartHeight = FMath::Min(Height, Found->H - FromY);
		Quad(*Found, FromX, FromY, PartWidth, PartHeight, X, Y, PartWidth, PartHeight, Tint);
	}
}

void FRPGArtPainter::Tile(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* Found = Art.Find(Name);
	if (!Found || Found->W <= 0 || Found->H <= 0)
	{
		return;
	}
	for (float Row = 0.f; Row < Height; Row += Found->H)
	{
		const float PartHeight = FMath::Min<float>(Found->H, Height - Row);
		for (float Column = 0.f; Column < Width; Column += Found->W)
		{
			const float PartWidth = FMath::Min<float>(Found->W, Width - Column);
			Quad(*Found, 0.f, 0.f, PartWidth, PartHeight, X + Column, Y + Row, PartWidth, PartHeight, Tint);
		}
	}
}

void FRPGArtPainter::NineSlice(FName Name, const FRPGArtRect& Area, int32 Border, bool bMiddle, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* Found = Art.Find(Name);
	if (!Found)
	{
		if (!Art.IsReady() && bMiddle)
		{
			Rect(Area.X, Area.Y, Area.W, Area.H, RPGArtColor::Shadow);
		}
		return;
	}
	// Start and size of the three columns and rows, in the sprite and on the screen.
	const float FromX[3] = { 0.f, static_cast<float>(Border), static_cast<float>(Found->W - Border) };
	const float FromY[3] = { 0.f, static_cast<float>(Border), static_cast<float>(Found->H - Border) };
	const float FromW[3] = { static_cast<float>(Border), static_cast<float>(Found->W - Border * 2), static_cast<float>(Border) };
	const float FromH[3] = { static_cast<float>(Border), static_cast<float>(Found->H - Border * 2), static_cast<float>(Border) };
	const float ToX[3] = { static_cast<float>(Area.X), static_cast<float>(Area.X + Border), static_cast<float>(Area.Right() - Border) };
	const float ToY[3] = { static_cast<float>(Area.Y), static_cast<float>(Area.Y + Border), static_cast<float>(Area.Bottom() - Border) };
	const float ToW[3] = { static_cast<float>(Border), static_cast<float>(Area.W - Border * 2), static_cast<float>(Border) };
	const float ToH[3] = { static_cast<float>(Border), static_cast<float>(Area.H - Border * 2), static_cast<float>(Border) };
	for (int32 Row = 0; Row < 3; ++Row)
	{
		for (int32 Column = 0; Column < 3; ++Column)
		{
			if (bMiddle || Row != 1 || Column != 1)
			{
				Quad(*Found, FromX[Column], FromY[Row], FromW[Column], FromH[Row], ToX[Column], ToY[Row], ToW[Column], ToH[Row], Tint);
			}
		}
	}
}

void FRPGArtPainter::ThreeSlice(FName Name, float X, float Y, float Width, int32 Cap)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(*Found, Cap, 0.f, Found->W - Cap * 2, Found->H, X + Cap, Y, Width - Cap * 2, Found->H, FLinearColor::White);
		Quad(*Found, 0.f, 0.f, Cap, Found->H, X, Y, Cap, Found->H, FLinearColor::White);
		Quad(*Found, Found->W - Cap, 0.f, Cap, Found->H, X + Width - Cap, Y, Cap, Found->H, FLinearColor::White);
	}
}

// --- Forged parts ----------------------------------------------------------------------------------------------------

bool FRPGArtPainter::HasForged() const
{
	return HudArt.IsReady();
}

void FRPGArtPainter::Forged(FName Name, float X, float Y, const FLinearColor& Tint, const FRPGForgedCut& Cut, float Scale)
{
	const FRPGUIArt::FSprite* Found = HudArt.IsReady() && Tint.A * Opacity > 0.01f ? HudArt.Find(Name) : nullptr;
	if (!Found)
	{
		return;
	}
	const int32 Detail = HudArt.GetDetail();
	const int32 Left = FMath::Max(0, FMath::RoundToInt32(Cut.Left * Detail) - Found->OffsetX);
	const int32 Right = FMath::Min(Found->W, FMath::RoundToInt32(Cut.Right * Detail) - Found->OffsetX);
	const int32 Top = FMath::Max(0, FMath::RoundToInt32(Cut.Top * Detail) - Found->OffsetY);
	const int32 Bottom = FMath::Min(Found->H, FMath::RoundToInt32(Cut.Bottom * Detail) - Found->OffsetY);
	if (Right <= Left || Bottom <= Top)
	{
		return;
	}
	Begin(EDrawn::Forged);
	const FVector2f Texture = HudArt.GetTextureSize();
	HudBrush.SetUVRegion(FBox2f(FVector2f((Found->X + Left) / Texture.X, (Found->Y + Top) / Texture.Y), FVector2f((Found->X + Right) / Texture.X, (Found->Y + Bottom) / Texture.Y)));
	const float Pixel = Scale / Detail;
	const float PlaceX = X + (Found->OffsetX + Left) * Pixel;
	const float PlaceY = Y + (Found->OffsetY + Top) * Pixel;
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f((Right - Left) * Pixel, (Bottom - Top) * Pixel), FSlateLayoutTransform(FVector2f(PlaceX, PlaceY))),
		&HudBrush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::ForgedLoop(FName Name, float X, float Y, float Time, float Rate, const FLinearColor& Tint, const FRPGForgedCut& Cut, int32 Count, float Scale)
{
	const float At = FMath::Fmod(FMath::Max(0.f, Time * Rate), static_cast<float>(Count));
	const int32 Now = FMath::Min(FMath::FloorToInt32(At), Count - 1);
	// The number of a name is one more than what is written at its end.
	Forged(FName(Name, Now + 1), X, Y, Tint, Cut, Scale);
	Forged(FName(Name, (Now + 1) % Count + 1), X, Y, Tint.CopyWithNewOpacity(Tint.A * (At - Now)), Cut, Scale);
}

// --- The altarpiece --------------------------------------------------------------------------------------------------

void FRPGArtPainter::CarvedQuad(const FRPGAltarArt::FPart& Part, const FBox2f& Pixels, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	if (Width <= 0.f || Height <= 0.f || Tint.A * Opacity <= 0.003f)
	{
		return;
	}
	if (Last != EDrawn::Carved || LastSheet != Part.Sheet)
	{
		AltarBrush = AltarArt.GetBrush(Part.Sheet);
	}
	Begin(EDrawn::Carved, Part.Sheet);
	const FVector2f Texture = AltarArt.GetTextureSize(Part.Sheet);
	AltarBrush.SetUVRegion(FBox2f((Part.Place.Min + Pixels.Min) / Texture, (Part.Place.Min + Pixels.Max) / Texture));
	FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		&AltarBrush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::Carved(FName Name, float X, float Y, float Scale, const FLinearColor& Tint)
{
	if (const FRPGAltarArt::FPart* Found = AltarArt.Find(Name))
	{
		const FVector2f Pixels = Found->Place.GetSize();
		const FVector2f Shown = Pixels * (Scale / AltarArt.GetDetail());
		CarvedQuad(*Found, FBox2f(FVector2f::ZeroVector, Pixels), X, Y, Shown.X, Shown.Y, Tint);
	}
}

void FRPGArtPainter::CarvedCentered(FName Name, float CenterX, float CenterY, float Scale, const FLinearColor& Tint)
{
	const FVector2f Half = AltarArt.GetSize(Name) * (0.5f * Scale);
	Carved(Name, CenterX - Half.X, CenterY - Half.Y, Scale, Tint);
}

void FRPGArtPainter::CarvedPart(FName Name, const FBox2f& From, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	if (const FRPGAltarArt::FPart* Found = AltarArt.Find(Name))
	{
		const float Detail = AltarArt.GetDetail();
		CarvedQuad(*Found, FBox2f(From.Min * Detail, From.Max * Detail), X, Y, Width, Height, Tint);
	}
}

void FRPGArtPainter::CarvedNine(FName Name, float X, float Y, float Width, float Height, float Border, float Scale, const FLinearColor& Tint)
{
	const FRPGAltarArt::FPart* const Found = AltarArt.Find(Name);
	if (!Found)
	{
		if (!AltarArt.IsReady())
		{
			Rect(X, Y, Width, Height, RPGArtColor::Shadow.CopyWithNewOpacity(0.9f * Tint.A));
		}
		return;
	}
	const FVector2f Own = Found->Place.GetSize() / AltarArt.GetDetail();
	// A small area gets smaller corners.
	const float Edge = FMath::Min3(Border * Scale, Width * 0.5f, Height * 0.5f);
	const float FromX[4] = { 0.f, Border, Own.X - Border, Own.X };
	const float FromY[4] = { 0.f, Border, Own.Y - Border, Own.Y };
	const float ToX[4] = { X, X + Edge, X + Width - Edge, X + Width };
	const float ToY[4] = { Y, Y + Edge, Y + Height - Edge, Y + Height };
	for (int32 Row = 0; Row < 3; ++Row)
	{
		for (int32 Column = 0; Column < 3; ++Column)
		{
			CarvedPart(Name, FBox2f(FVector2f(FromX[Column], FromY[Row]), FVector2f(FromX[Column + 1], FromY[Row + 1])), ToX[Column], ToY[Row],
				ToX[Column + 1] - ToX[Column], ToY[Row + 1] - ToY[Row], Tint);
		}
	}
}

void FRPGArtPainter::CarvedTurned(FName Name, float CenterX, float CenterY, float Angle, float Scale, const FLinearColor& Tint)
{
	const FRPGAltarArt::FPart* const Found = AltarArt.Find(Name);
	if (!Found || Tint.A * Opacity <= 0.003f)
	{
		return;
	}
	if (Last != EDrawn::Carved || LastSheet != Found->Sheet)
	{
		AltarBrush = AltarArt.GetBrush(Found->Sheet);
	}
	Begin(EDrawn::Carved, Found->Sheet);
	const FVector2f Texture = AltarArt.GetTextureSize(Found->Sheet);
	AltarBrush.SetUVRegion(FBox2f(Found->Place.Min / Texture, Found->Place.Max / Texture));
	const FVector2f Shown = Found->Place.GetSize() * (Scale / AltarArt.GetDetail());
	FSlateDrawElement::MakeRotatedBox(Elements, Layer, Geometry.ToPaintGeometry(Shown, FSlateLayoutTransform(FVector2f(CenterX, CenterY) - Shown * 0.5f)),
		&AltarBrush, ESlateDrawEffect::None, Angle, TOptional<FVector2f>(), FSlateDrawElement::RelativeToElement, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::Light(float CenterX, float CenterY, float Radius, const FLinearColor& Color, float Strength)
{
	static const FName Halo(TEXT("halo"));
	const FVector2f Own = AltarArt.GetSize(Halo);
	CarvedPart(Halo, FBox2f(FVector2f::ZeroVector, Own), CenterX - Radius, CenterY - Radius, Radius * 2.f, Radius * 2.f, Color.CopyWithNewOpacity(FMath::Clamp(Strength, 0.f, 1.f)));
}

void FRPGArtPainter::Line(const FVector2f& From, const FVector2f& To, const FLinearColor& Color, float Thickness)
{
	Begin(EDrawn::Other);
	TArray<FVector2f> Points;
	Points.Add(From);
	Points.Add(To);
	FSlateDrawElement::MakeLines(Elements, Layer, Geometry.ToPaintGeometry(), MoveTemp(Points), ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Color, Opacity), true, Thickness);
}

void FRPGArtPainter::Sheet(const FRPGUIPicture& Source, float X, float Y, float Width, float Height, const FLinearColor& Tint, const FBox2f& From)
{
	if (!Source.IsReady() || Width <= 0.f || Height <= 0.f)
	{
		return;
	}
	Begin(EDrawn::Other);
	FSlateBrush Whole = Source.GetBrush();
	Whole.SetUVRegion(From);
	FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		&Whole, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

bool FRPGArtPainter::Painted(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	const FRPGPanelArt& Parts = FRPGPanelArt::Get();
	const FRPGUIArt::FSprite* Found = Parts.IsReady() ? Parts.Find(Name) : nullptr;
	if (!Found)
	{
		return false;
	}
	if (Last != EDrawn::Painted)
	{
		PartBrush = Parts.GetBrush();
	}
	Begin(EDrawn::Painted);
	PartBrush.SetUVRegion(Found->GetRegion(Parts.GetTextureSize(), 0.f, 0.f, static_cast<float>(Found->W), static_cast<float>(Found->H)));
	FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		&PartBrush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
	return true;
}

void FRPGArtPainter::Mesh(const FRPGUIPicture& Source, TConstArrayView<FVector2f> Places, TConstArrayView<FVector2f> Shares, TConstArrayView<FLinearColor> Colors, TArray<uint32>&& Order)
{
	if (!Source.IsReady() || Places.Num() != Shares.Num() || Places.Num() != Colors.Num() || Order.IsEmpty())
	{
		return;
	}
	Begin(EDrawn::Other);
	const FSlateRenderTransform& Transform = Geometry.GetAccumulatedRenderTransform();
	TArray<FSlateVertex> Points;
	Points.Reserve(Places.Num());
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		Points.Add(FSlateVertex::Make<ESlateVertexRounding::Disabled>(Transform, Places[Index], Shares[Index], RPGArtPainterPrivate::Fade(Colors[Index], Opacity).ToFColor(true)));
	}
	TArray<SlateIndex> Corners;
	Corners.Reserve(Order.Num());
	for (const uint32 Corner : Order)
	{
		Corners.Add(static_cast<SlateIndex>(Corner));
	}
	FSlateDrawElement::MakeCustomVerts(Elements, Layer, FSlateApplication::Get().GetRenderer()->GetResourceHandle(Source.GetBrush()), Points, Corners, nullptr, 0, 0);
}

// --- Letters ---------------------------------------------------------------------------------------------------------

int32 FRPGArtPainter::MeasureText(const FString& String, ERPGPixelFont Font, int32 Scale)
{
	return FMath::CeilToInt32(RPGLetters::Measure(String, Font) * Scale);
}

void FRPGArtPainter::Text(const FString& String, float X, float Y, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align, int32 Scale)
{
	if (String.IsEmpty() || Color.A * Opacity <= 0.f)
	{
		return;
	}
	Begin(EDrawn::Letters);
	RPGLetters::Draw(Elements, Layer, Geometry, String, X, Y, Font, RPGArtPainterPrivate::Fade(Color, Opacity), Align, static_cast<float>(Scale));
}

void FRPGArtPainter::Ink(const FString& String, float X, float Y, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align)
{
	if (!String.IsEmpty() && Color.A * Opacity > 0.f)
	{
		Begin(EDrawn::Letters);
		RPGLetters::Draw(Elements, Layer, Geometry, String, X, Y, Font, RPGArtPainterPrivate::Fade(Color, Opacity), Align, 1.f, false);
	}
}

float FRPGArtPainter::InkParagraph(const FString& String, float X, float Y, int32 MaxWidth, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align)
{
	for (const FString& Row : WrapText(String, MaxWidth, Font))
	{
		Ink(Row, X, Y, Font, Color, Align);
		Y += GetLineHeight(Font);
	}
	return Y;
}

int32 FRPGArtPainter::GetLineHeight(ERPGPixelFont Font)
{
	return RPGLetters::GetLineHeight(Font);
}

TArray<FString> FRPGArtPainter::WrapText(const FString& String, int32 MaxWidth, ERPGPixelFont Font)
{
	return RPGLetters::Wrap(String, Font, static_cast<float>(MaxWidth));
}

int32 FRPGArtPainter::Paragraph(const FString& String, float X, float Y, int32 MaxWidth, const FLinearColor& Color, ERPGPixelFont Font, ERPGTextAlign Align)
{
	const TArray<FString> Lines = WrapText(String, MaxWidth, Font);
	const int32 LineHeight = GetLineHeight(Font);
	for (int32 Index = 0; Index < Lines.Num(); ++Index)
	{
		Text(Lines[Index], X, Y + Index * LineHeight, Font, Color, Align);
	}
	return Lines.Num() * LineHeight;
}

// --- Windows ---------------------------------------------------------------------------------------------------------

void FRPGArtPainter::Panel(const FRPGArtRect& Area)
{
	if (HasCarved())
	{
		RPGAltar::Shade(*this, Area.X - 16.f, Area.Y - 12.f, Area.W + 32.f, Area.H + 34.f);
		RPGAltar::Page(*this, static_cast<float>(Area.X), static_cast<float>(Area.Y), static_cast<float>(Area.W), static_cast<float>(Area.H));
		return;
	}
	NineSlice(TEXT("panel"), Area, 24);
	if (!Art.IsReady())
	{
		Rect(Area.X, Area.Y, Area.W, Area.H, RPGArtColor::Shadow);
	}
}

FRPGArtRect FRPGArtPainter::Window(const FRPGArtRect& Area, const FString& Title)
{
	Panel(Area);
	TitlePlate(Area.CenterX(), Area.Y - 11, Title);
	return { Area.X + 12, Area.Y + 22, Area.W - 24, Area.H - 34 };
}

void FRPGArtPainter::TitlePlate(int32 CenterX, int32 Y, const FString& Title)
{
	if (HasCarved())
	{
		// A plank with the name in the black letter.
		const int32 Wide = FMath::Max(120, MeasureText(Title, ERPGPixelFont::Title) + 64);
		RPGAltar::Button(*this, { CenterX - Wide / 2, Y - 2, Wide, 30 }, FString(), ERPGButtonState::Normal);
		Text(Title, CenterX, Y + 5, ERPGPixelFont::Title, RPGArtColor::Title, ERPGTextAlign::Center);
		return;
	}
	const int32 Width = FMath::Max(96, MeasureText(Title, ERPGPixelFont::Bold) + 56);
	ThreeSlice(TEXT("title_plate"), CenterX - Width / 2, Y, Width, 26);
	Text(Title, CenterX, Y + 9, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void FRPGArtPainter::Tooltip(const FRPGArtRect& Area)
{
	if (HasCarved())
	{
		RPGAltar::Card(*this, static_cast<float>(Area.X), static_cast<float>(Area.Y), static_cast<float>(Area.W), static_cast<float>(Area.H));
		return;
	}
	NineSlice(TEXT("tooltip"), Area, 8);
}

FRPGArtRect FRPGArtPainter::PlaceTooltip(const FIntPoint& Screen, const FIntPoint& Mouse, int32 Width, int32 Height)
{
	const int32 X = Mouse.X + 14 + Width <= Screen.X - 4 ? Mouse.X + 14 : Mouse.X - 14 - Width;
	const int32 Y = Mouse.Y + 10;
	return { FMath::Clamp(X, 4, FMath::Max(4, Screen.X - 4 - Width)), FMath::Clamp(Y, 4, FMath::Max(4, Screen.Y - 4 - Height)), Width, Height };
}

void FRPGArtPainter::Divider(int32 CenterX, int32 Y)
{
	if (HasCarved())
	{
		RPGAltar::Divide(*this, static_cast<float>(CenterX), Y + 3.f, 130.f);
		return;
	}
	Sprite(TEXT("divider"), CenterX - 48, Y);
}

void FRPGArtPainter::Flourish(int32 CenterX, int32 Y)
{
	if (HasCarved())
	{
		RPGAltar::Divide(*this, static_cast<float>(CenterX), Y + 9.f, 215.f);
		return;
	}
	Sprite(TEXT("flourish_left"), CenterX - 107, Y + 2);
	Sprite(TEXT("flourish_right"), CenterX + 11, Y + 2);
	Sprite(TEXT("flourish_centre"), CenterX - 11, Y);
}

ERPGButtonState FRPGArtPainter::GetButtonState(const FRPGArtRect& Area, const FIntPoint& Mouse, bool bMouseDown, bool bEnabled)
{
	if (!bEnabled)
	{
		return ERPGButtonState::Disabled;
	}
	if (!Area.Contains(Mouse))
	{
		return ERPGButtonState::Normal;
	}
	return bMouseDown ? ERPGButtonState::Pressed : ERPGButtonState::Hover;
}

void FRPGArtPainter::Button(const FRPGArtRect& Area, const FString& Label, ERPGButtonState State)
{
	if (HasCarved())
	{
		RPGAltar::Button(*this, Area, Label, State);
		return;
	}
	static const FName Names[] = { TEXT("button"), TEXT("button_hover"), TEXT("button_press"), TEXT("button_off") };
	NineSlice(Names[static_cast<int32>(State)], Area, 10);
	const FLinearColor Color = State == ERPGButtonState::Disabled ? RPGArtColor::Disabled : State == ERPGButtonState::Normal ? RPGArtColor::Key : RPGArtColor::Cream;
	const int32 Sink = State == ERPGButtonState::Pressed ? 1 : 0;
	Text(Label, Area.CenterX(), Area.Y + (Area.H - 8) / 2 + Sink, ERPGPixelFont::Bold, Color, ERPGTextAlign::Center);
}

void FRPGArtPainter::Tab(const FRPGArtRect& Area, const FString& Label, bool bActive, bool bHover)
{
	if (HasCarved())
	{
		// The same planks as buttons. The one that is open burns.
		RPGAltar::Button(*this, Area, FString(), bActive ? ERPGButtonState::Hover : ERPGButtonState::Normal);
		Text(Label, Area.CenterX(), Area.Y + (Area.H - 8) / 2, ERPGPixelFont::Bold, bActive ? RPGArtColor::Cream : bHover ? RPGArtColor::Key : RPGArtColor::Muted, ERPGTextAlign::Center);
		return;
	}
	NineSlice(bActive ? TEXT("tab_on") : TEXT("tab_off"), Area, 8);
	Text(Label, Area.CenterX(), Area.Y + (Area.H - 8) / 2 + (bActive ? 0 : 1), ERPGPixelFont::Bold,
		bActive ? RPGArtColor::Cream : bHover ? RPGArtColor::Key : RPGArtColor::Muted, ERPGTextAlign::Center);
}

void FRPGArtPainter::Checkbox(int32 X, int32 Y, bool bChecked)
{
	if (HasCarved())
	{
		// A socket, and a drop of light in it.
		Carved(bChecked ? TEXT("node_Small_own") : TEXT("node_Small_far"), X + 6.5f - 32.f * 0.66f, Y + 6.5f - 32.f * 0.66f, 0.66f);
		return;
	}
	Sprite(bChecked ? TEXT("check_on") : TEXT("check_off"), X, Y);
}

FRPGArtRect FRPGArtPainter::GetScrollThumb(int32 X, int32 Y, int32 Height, float Fraction, float Position)
{
	using namespace RPGArtPainterPrivate;
	const int32 Thumb = FMath::Clamp(FMath::RoundToInt32(Height * FMath::Clamp(Fraction, 0.f, 1.f)), FMath::Min(MinThumb, Height), Height);
	return { X, Y + FMath::RoundToInt32((Height - Thumb) * FMath::Clamp(Position, 0.f, 1.f)), ScrollWidth, Thumb };
}

void FRPGArtPainter::ScrollBar(int32 X, int32 Y, int32 Height, float Fraction, float Position)
{
	NineSlice(TEXT("scroll_track"), { X, Y, RPGArtPainterPrivate::ScrollWidth, Height }, 4);
	NineSlice(TEXT("scroll_thumb"), GetScrollThumb(X, Y, Height, Fraction, Position), 4);
}

void FRPGArtPainter::Slider(int32 X, int32 Y, int32 Width, float Fraction, bool bActive)
{
	if (HasCarved())
	{
		// A groove with blood in it, and a red stone.
		const float Full = Width * FMath::Clamp(Fraction, 0.f, 1.f);
		const FLinearColor Silver(FColor(120, 116, 128));
		const float Top = Y + 3.5f;
		Rect(X, Top, Width, 6.f, FLinearColor(FColor(6, 4, 7)));
		Rect(X, Top, Width, 0.6f, Silver.CopyWithNewOpacity(0.6f));
		Rect(X, Top + 5.5f, Width, 0.6f, Silver);
		Rect(X + 1.f, Top + 1.1f, FMath::Max(0.f, Full - 1.f), 3.8f, bActive ? FLinearColor(FColor(190, 30, 26)) : FLinearColor(FColor(112, 26, 26)));
		if (bActive)
		{
			Light(X + Full, Y + 6.5f, 16.f, FLinearColor(FColor(255, 120, 50)), 0.5f);
		}
		CarvedCentered(TEXT("node_Small_own"), X + Full, Y + 6.5f, 0.55f);
		return;
	}
	constexpr int32 Inset = 3;
	const int32 Filled = FMath::RoundToInt32((Width - Inset * 2) * FMath::Clamp(Fraction, 0.f, 1.f));
	NineSlice(TEXT("slider_track"), { X, Y + 2, Width, 9 }, 4);
	SpriteStretched(TEXT("slider_fill"), X + Inset, Y + 4, Filled, 5, bActive ? FLinearColor::White : FLinearColor(FColor(190, 170, 176)));
	SpriteCentered(TEXT("slider_knob"), X + Inset + Filled, Y + 6);
}

namespace RPGArtPainterPrivate
{
	/** The picture for a key that has no letters. None for all others. */
	FName GetKeySprite(const FString& Key)
	{
		if (Key == TEXT("LMB"))
		{
			return TEXT("mouse_left");
		}
		if (Key == TEXT("RMB"))
		{
			return TEXT("mouse_right");
		}
		if (Key == TEXT("Mouse"))
		{
			return TEXT("mouse_aim");
		}
		return Key.StartsWith(TEXT("Pad")) ? FName(*(TEXT("pad_") + Key.RightChop(3))) : NAME_None;
	}
}

int32 FRPGArtPainter::MeasureKey(const FString& Key)
{
	if (const FRPGUIArt::FSprite* Found = FRPGUIArt::Get().Find(RPGArtPainterPrivate::GetKeySprite(Key)))
	{
		return Found->W;
	}
	return FMath::Max(15, MeasureText(Key, ERPGPixelFont::Bold) + 9);
}

void FRPGArtPainter::KeyPlate(const FString& Key, float CenterX, float Y)
{
	const FName KeySprite = RPGArtPainterPrivate::GetKeySprite(Key);
	if (HasSprite(KeySprite))
	{
		const FIntPoint KeySize = GetSpriteSize(KeySprite);
		Sprite(KeySprite, CenterX - KeySize.X * 0.5f, Y + 7.f - KeySize.Y * 0.5f);
		return;
	}
	const int32 Width = MeasureKey(Key);
	NineSlice(TEXT("key_plate"), { FMath::RoundToInt32(CenterX - Width * 0.5f), FMath::RoundToInt32(Y), Width, 14 }, 5);
	Text(Key, CenterX, Y + 3, ERPGPixelFont::Bold, RPGArtColor::Key, ERPGTextAlign::Center);
}

// --- Items and spells ------------------------------------------------------------------------------------------------

void FRPGArtPainter::Cell(int32 X, int32 Y, ERPGCellState State)
{
	if (!Art.IsReady())
	{
		Rect(X, Y, CellSize, CellSize, RPGArtColor::Shadow);
		return;
	}
	Sprite(State == ERPGCellState::Selected ? TEXT("cell_selected") : State == ERPGCellState::Hover ? TEXT("cell_hover") : TEXT("cell"), X, Y);
}

void FRPGArtPainter::ItemCell(int32 X, int32 Y, const FRPGItemRow& Row, int32 Count, ERPGCellState State)
{
	Cell(X, Y, State);
	SpriteStretched(TEXT("halo"), X - 2.f, Y - 2.f, CellSize + 4.f, CellSize + 4.f, RPGArtColor::Rarity(Row.Rarity).CopyWithNewOpacity(Row.Rarity == ERPGRarity::Common ? 0.15f : 0.45f));
	ItemIcon(Row, X + 2.f, Y + 2.f, 32.f);
	if (Count > 1)
	{
		Text(FString::FromInt(Count), X + CellSize - 3, Y + CellSize - 11, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Right);
	}
}

void FRPGArtPainter::ItemIcon(const FRPGItemRow& Row, float X, float Y, float IconSize, const FLinearColor& Tint)
{
	if (Row.Type == ERPGItemType::Staff)
	{
		RPGWandArt::DrawWand(*this, FRPGWandLook::FromItem(Row), X, Y, IconSize, 1.f, Tint);
		return;
	}
	SpriteStretched(RPGArtPainterPrivate::GetItemSprite(Art, Row, Resource), X, Y, IconSize, IconSize, Tint);
}

void FRPGArtPainter::SpellIcon(const FRPGSpellRow& Row, float X, float Y, float IconSize, const FLinearColor& Tint)
{
	using namespace RPGArtPainterPrivate;

	FName Parts[2] = { NAME_None, NAME_None };
	for (const FName& Ingredient : Row.Ingredients)
	{
		const FName Name = GetSpellSprite(Ingredient);
		if (!Art.Find(Name) || Name == Parts[0])
		{
			continue;
		}
		if (Parts[0].IsNone())
		{
			Parts[0] = Name;
		}
		else
		{
			Parts[1] = Name;
			break;
		}
	}

	const FName Whole = GetSpellSprite(Art, Row);
	if (Parts[0].IsNone())
	{
		SpriteStretched(Whole, X, Y, IconSize, IconSize, Tint);
	}
	else
	{
		// A spell fused with itself shows its own picture next to the plain one of the result.
		SplitIcon(Parts[0], Parts[1].IsNone() ? Whole : Parts[1], X, Y, IconSize, Tint);
	}
}

void FRPGArtPainter::MergedSpellIcon(const FRPGSpellRow& First, const FRPGSpellRow& Second, float X, float Y, float IconSize, const FLinearColor& Tint)
{
	SplitIcon(RPGArtPainterPrivate::GetSpellSprite(Art, First), RPGArtPainterPrivate::GetSpellSprite(Art, Second), X, Y, IconSize, Tint);
}

void FRPGArtPainter::SplitIcon(FName First, FName Second, float X, float Y, float IconSize, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* A = Art.Find(First);
	const FRPGUIArt::FSprite* B = Art.Find(Second);
	if (!A || !B)
	{
		SpriteStretched(A ? First : Second, X, Y, IconSize, IconSize, Tint);
		return;
	}
	const float Half = IconSize * 0.5f;
	Quad(*A, 0.f, 0.f, A->W * 0.5f, A->H, X, Y, Half, IconSize, Tint);
	Quad(*B, B->W * 0.5f, 0.f, B->W * 0.5f, B->H, X + Half, Y, Half, IconSize, Tint);
	Rect(X + Half - IconSize * 0.016f, Y + IconSize * 0.06f, IconSize * 0.032f, IconSize * 0.88f, RPGArtColor::Cream.CopyWithNewOpacity(0.75f * Tint.A));
}

void FRPGArtPainter::CooldownSweep(float X, float Y, float Remaining, float PictureSize)
{
	const float Covered = PictureSize * FMath::Clamp(Remaining, 0.f, 1.f);
	Rect(X, Y, PictureSize, Covered, RPGArtColor::Shadow.CopyWithNewOpacity(0.75f));
}
