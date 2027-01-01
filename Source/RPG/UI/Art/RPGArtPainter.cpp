#include "UI/Art/RPGArtPainter.h"

#include "Fonts/SlateFontInfo.h"
#include "Misc/Crc.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Styling/CoreStyle.h"
#include "UI/Art/RPGWandArt.h"

namespace RPGArtPainterPrivate
{
	/** Screen height per step of the pixel scale: 2 at 1080p, 3 at 1440p, 4 at 4K. */
	constexpr float HeightPerScale = 500.f;
	constexpr float MinWidth = 640.f;
	constexpr int32 SweepFrames = 32;
	constexpr int32 ScrollWidth = 10;
	constexpr int32 MinThumb = 18;

	bool IsLarge(ERPGPixelFont Font)
	{
		return Font == ERPGPixelFont::Title || Font == ERPGPixelFont::Gothic;
	}

	FLinearColor Fade(const FLinearColor& Color, float Opacity)
	{
		return Color.CopyWithNewOpacity(Color.A * Opacity);
	}

	template <typename EnumType>
	FString EnumName(EnumType Value)
	{
		return StaticEnum<EnumType>()->GetNameStringByValue(static_cast<int64>(Value));
	}

	FName GetSpellSprite(FName SpellId, int32 IconSize)
	{
		return FName(*FString::Printf(TEXT("spell_%s_%d"), *SpellId.ToString(), IconSize));
	}

	FName GetSpellSprite(const FRPGUIArt& Art, const FRPGSpellRow& Row, int32 IconSize)
	{
		const FName Own = GetSpellSprite(Row.Id, IconSize);
		return Art.Find(Own) ? Own
			: FName(*FString::Printf(TEXT("generic_%s_%s_%d"), *EnumName(Row.Element), *EnumName(Row.Shape), IconSize));
	}

	/** FuryPotion and so on, named like the resource. */
	FString GetPotionName(ERPGResource Resource)
	{
		return EnumName(Resource) + TEXT("Potion");
	}

	FName GetItemSprite(const FRPGUIArt& Art, const FRPGItemRow& Row, int32 IconSize, ERPGResource Resource)
	{
		const auto Named = [IconSize](const FString& Name) { return FName(*FString::Printf(TEXT("item_%s_%d"), *Name, IconSize)); };
		switch (Row.Type)
		{
		case ERPGItemType::Gold:
			return Named(TEXT("Gold"));
		case ERPGItemType::Potion:
			return Named(Row.HealAmount >= Row.ManaAmount ? FString(TEXT("HealthPotion")) : GetPotionName(Resource));
		case ERPGItemType::Material:
		{
			const FName Own = Named(Row.Id.ToString());
			if (Art.Find(Own))
			{
				return Own;
			}
			// The id picks a picture, so a new material always looks the same.
			const TCHAR* const Spare[] = { TEXT("MatBloodThimble"), TEXT("MatKnuckleBones"), TEXT("MatStringySinew"), TEXT("MatSlimeGland") };
			return Named(Spare[FCrc::StrCrc32(*Row.Id.ToString()) % UE_ARRAY_COUNT(Spare)]);
		}
		default:
			return Named(EnumName(Row.Type) + TEXT("_") + EnumName(Row.Rarity));
		}
	}

	/** First column of the second spell in this row of a merged icon. The same tear as seam() in Tools/UI/icons.py. */
	int32 GetTear(int32 Row, int32 IconSize)
	{
		constexpr int32 Teeth[8] = { 0, 0, 1, 1, 0, 0, -1, -1 };
		return FMath::Clamp(IconSize - 1 - Row + Teeth[Row % 8], 0, IconSize);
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

FRPGArtPainter::FRPGArtPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer)
	: Elements(InElements)
	, Art(FRPGUIArt::Get())
	, HudArt(FRPGHudArt::Get(GetPixelScale(FVector2f(AllottedGeometry.GetLocalSize()) * FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f))))
	, Brush(Art.GetBrush())
	, HudBrush(HudArt.GetBrush())
	, Layer(InLayer)
{
	const float LayoutScale = FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f DeviceSize = FVector2f(AllottedGeometry.GetLocalSize()) * LayoutScale;
	ScreenScale = GetPixelScale(DeviceSize);
	Size = GetArtSize(AllottedGeometry);
	Geometry = AllottedGeometry.MakeChild(DeviceSize / static_cast<float>(ScreenScale), FSlateLayoutTransform(ScreenScale / LayoutScale));
}

int32 FRPGArtPainter::GetPixelScale(const FVector2f& DeviceSize)
{
	using namespace RPGArtPainterPrivate;
	// Small windows keep readable letters as long as 640 by 360 art pixels fit.
	const int32 ByHeight = FMath::Max(FMath::RoundToInt32(DeviceSize.Y / HeightPerScale), DeviceSize.Y >= 720.f ? 2 : 1);
	const int32 ByWidth = FMath::FloorToInt32(DeviceSize.X / MinWidth);
	return FMath::Max(1, FMath::Min(ByHeight, ByWidth));
}

FIntPoint FRPGArtPainter::GetArtSize(const FGeometry& WidgetGeometry)
{
	const FVector2f DeviceSize = FVector2f(WidgetGeometry.GetLocalSize()) * FMath::Max(WidgetGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const int32 PixelScale = GetPixelScale(DeviceSize);
	return FIntPoint(FMath::FloorToInt32(DeviceSize.X / PixelScale), FMath::FloorToInt32(DeviceSize.Y / PixelScale));
}

FIntPoint FRPGArtPainter::ToArt(const FGeometry& WidgetGeometry, const FVector2f& ScreenPosition)
{
	const float LayoutScale = FMath::Max(WidgetGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f DeviceSize = FVector2f(WidgetGeometry.GetLocalSize()) * LayoutScale;
	const FVector2f Point = FVector2f(WidgetGeometry.AbsoluteToLocal(ScreenPosition)) * (LayoutScale / GetPixelScale(DeviceSize));
	return FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y));
}

// --- Parts -----------------------------------------------------------------------------------------------------------

void FRPGArtPainter::Quad(int32 FromX, int32 FromY, int32 FromW, int32 FromH, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (!Art.IsReady() || FromW <= 0 || FromH <= 0 || Width <= 0 || Height <= 0)
	{
		return;
	}
	if (bForged)
	{
		bForged = false;
		++Layer;
	}
	const FVector2f Texture = Art.GetTextureSize();
	Brush.SetUVRegion(FBox2f(FVector2f(FromX / Texture.X, FromY / Texture.Y), FVector2f((FromX + FromW) / Texture.X, (FromY + FromH) / Texture.Y)));
	// The element copies what it needs, so the brush may change right after.
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Width), static_cast<float>(Height)),
			FSlateLayoutTransform(FVector2f(static_cast<float>(X), static_cast<float>(Y)))),
		&Brush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::TileQuad(int32 FromX, int32 FromY, int32 FromW, int32 FromH, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (FromW <= 0 || FromH <= 0)
	{
		return;
	}
	for (int32 Row = 0; Row < Height; Row += FromH)
	{
		const int32 PartHeight = FMath::Min(FromH, Height - Row);
		for (int32 Column = 0; Column < Width; Column += FromW)
		{
			const int32 PartWidth = FMath::Min(FromW, Width - Column);
			Quad(FromX, FromY, PartWidth, PartHeight, X + Column, Y + Row, PartWidth, PartHeight, Tint);
		}
	}
}

void FRPGArtPainter::Rect(int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Color)
{
	static const FName WhiteName(TEXT("white"));
	if (const FRPGUIArt::FSprite* White = Art.IsReady() ? Art.Find(WhiteName) : nullptr)
	{
		Quad(White->X + 1, White->Y + 1, 1, 1, X, Y, Width, Height, Color);
	}
	else if (Width > 0 && Height > 0)
	{
		FSlateDrawElement::MakeBox(Elements, ++Layer,
			Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Width), static_cast<float>(Height)),
				FSlateLayoutTransform(FVector2f(static_cast<float>(X), static_cast<float>(Y)))),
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

void FRPGArtPainter::Sprite(FName Name, int32 X, int32 Y, const FLinearColor& Tint)
{
	SpriteScaled(Name, X, Y, 1, Tint);
}

void FRPGArtPainter::SpriteScaled(FName Name, int32 X, int32 Y, int32 Scale, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(Found->X, Found->Y, Found->W, Found->H, X + Found->OffsetX * Scale, Y + Found->OffsetY * Scale, Found->W * Scale, Found->H * Scale, Tint);
	}
}

void FRPGArtPainter::SpriteCentered(FName Name, int32 CenterX, int32 CenterY, const FLinearColor& Tint)
{
	const FIntPoint SpriteSize = GetSpriteSize(Name);
	Sprite(Name, CenterX - SpriteSize.X / 2, CenterY - SpriteSize.Y / 2, Tint);
}

FRPGPicturePlace FRPGArtPainter::Picture(const FRPGUIPicture& Source, const FVector2f& Focus, const FIntPoint& Shift)
{
	FRPGPicturePlace Place;
	const FIntPoint From = Source.GetSize();
	if (!Source.IsReady() || From.X <= 0 || From.Y <= 0)
	{
		return Place;
	}
	// Whole steps only, so that its pixels stay square.
	Place.Step = FMath::Max(1, FMath::Max(FMath::DivideAndRoundUp(Size.X, From.X), FMath::DivideAndRoundUp(Size.Y, From.Y)));
	const int32 Width = FMath::DivideAndRoundUp(Size.X, Place.Step);
	const int32 Height = FMath::DivideAndRoundUp(Size.Y, Place.Step);
	const int32 FromX = FMath::Clamp(FMath::RoundToInt32((From.X - Width) * Focus.X) - Shift.X, 0, From.X - Width);
	const int32 FromY = FMath::Clamp(FMath::RoundToInt32((From.Y - Height) * Focus.Y) - Shift.Y, 0, From.Y - Height);
	Place.Origin = FIntPoint(-FromX * Place.Step, -FromY * Place.Step);

	FSlateBrush Whole = Source.GetBrush();
	Whole.SetUVRegion(FBox2f(FVector2f(static_cast<float>(FromX) / From.X, static_cast<float>(FromY) / From.Y),
		FVector2f(static_cast<float>(FromX + Width) / From.X, static_cast<float>(FromY + Height) / From.Y)));
	FSlateDrawElement::MakeBox(Elements, ++Layer,
		Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Width * Place.Step), static_cast<float>(Height * Place.Step)), FSlateLayoutTransform()),
		&Whole, ESlateDrawEffect::None, FLinearColor(1.f, 1.f, 1.f, Opacity));
	// Another texture, so what follows needs a layer of its own.
	++Layer;
	return Place;
}

void FRPGArtPainter::SpriteStretched(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(Found->X, Found->Y, Found->W, Found->H, X, Y, Width, Height, Tint);
	}
}

void FRPGArtPainter::SpritePart(FName Name, int32 X, int32 Y, int32 FromX, int32 FromY, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		const int32 PartWidth = FMath::Min(Width, Found->W - FromX);
		const int32 PartHeight = FMath::Min(Height, Found->H - FromY);
		Quad(Found->X + FromX, Found->Y + FromY, PartWidth, PartHeight, X, Y, PartWidth, PartHeight, Tint);
	}
}

void FRPGArtPainter::Tile(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		TileQuad(Found->X, Found->Y, Found->W, Found->H, X, Y, Width, Height, Tint);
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
	const int32 FromMiddleW = Found->W - Border * 2;
	const int32 FromMiddleH = Found->H - Border * 2;
	const int32 MiddleW = Area.W - Border * 2;
	const int32 MiddleH = Area.H - Border * 2;
	const int32 FromRight = Found->X + Found->W - Border;
	const int32 FromBottom = Found->Y + Found->H - Border;
	const int32 Right = Area.Right() - Border;
	const int32 Bottom = Area.Bottom() - Border;

	if (bMiddle)
	{
		Quad(Found->X + Border, Found->Y + Border, FromMiddleW, FromMiddleH, Area.X + Border, Area.Y + Border, MiddleW, MiddleH, Tint);
	}
	TileQuad(Found->X + Border, Found->Y, FromMiddleW, Border, Area.X + Border, Area.Y, MiddleW, Border, Tint);
	TileQuad(Found->X + Border, FromBottom, FromMiddleW, Border, Area.X + Border, Bottom, MiddleW, Border, Tint);
	TileQuad(Found->X, Found->Y + Border, Border, FromMiddleH, Area.X, Area.Y + Border, Border, MiddleH, Tint);
	TileQuad(FromRight, Found->Y + Border, Border, FromMiddleH, Right, Area.Y + Border, Border, MiddleH, Tint);
	Quad(Found->X, Found->Y, Border, Border, Area.X, Area.Y, Border, Border, Tint);
	Quad(FromRight, Found->Y, Border, Border, Right, Area.Y, Border, Border, Tint);
	Quad(Found->X, FromBottom, Border, Border, Area.X, Bottom, Border, Border, Tint);
	Quad(FromRight, FromBottom, Border, Border, Right, Bottom, Border, Border, Tint);
}

void FRPGArtPainter::ThreeSlice(FName Name, int32 X, int32 Y, int32 Width, int32 Cap)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		TileQuad(Found->X + Cap, Found->Y, Found->W - Cap * 2, Found->H, X + Cap, Y, Width - Cap * 2, Found->H, FLinearColor::White);
		Quad(Found->X, Found->Y, Cap, Found->H, X, Y, Cap, Found->H, FLinearColor::White);
		Quad(Found->X + Found->W - Cap, Found->Y, Cap, Found->H, X + Width - Cap, Y, Cap, Found->H, FLinearColor::White);
	}
}

// --- Forged parts ----------------------------------------------------------------------------------------------------

bool FRPGArtPainter::HasForged() const
{
	return HudArt.IsReady();
}

void FRPGArtPainter::Forged(FName Name, float X, float Y, const FLinearColor& Tint, const FRPGForgedCut& Cut)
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
	if (!bForged)
	{
		bForged = true;
		++Layer;
	}
	const FVector2f Texture = HudArt.GetTextureSize();
	HudBrush.SetUVRegion(FBox2f(FVector2f((Found->X + Left) / Texture.X, (Found->Y + Top) / Texture.Y), FVector2f((Found->X + Right) / Texture.X, (Found->Y + Bottom) / Texture.Y)));
	// On whole pixels of the screen, or the picture would lose some of its own.
	const float Pixel = 1.f / Detail;
	const float PlaceX = static_cast<float>(FMath::RoundToInt32(X * ScreenScale)) / ScreenScale + (Found->OffsetX + Left) * Pixel;
	const float PlaceY = static_cast<float>(FMath::RoundToInt32(Y * ScreenScale)) / ScreenScale + (Found->OffsetY + Top) * Pixel;
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f((Right - Left) * Pixel, (Bottom - Top) * Pixel), FSlateLayoutTransform(FVector2f(PlaceX, PlaceY))),
		&HudBrush, ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Tint, Opacity));
}

void FRPGArtPainter::ForgedLoop(FName Name, float X, float Y, float Time, float Rate, const FLinearColor& Tint, const FRPGForgedCut& Cut, int32 Count)
{
	const float At = FMath::Fmod(FMath::Max(0.f, Time * Rate), static_cast<float>(Count));
	const int32 Now = FMath::Min(FMath::FloorToInt32(At), Count - 1);
	// The number of a name is one more than what is written at its end.
	Forged(FName(Name, Now + 1), X, Y, Tint, Cut);
	Forged(FName(Name, (Now + 1) % Count + 1), X, Y, Tint.CopyWithNewOpacity(Tint.A * (At - Now)), Cut);
}

// --- Letters ---------------------------------------------------------------------------------------------------------

int32 FRPGArtPainter::MeasureText(const FString& String, ERPGPixelFont Font, int32 Scale)
{
	const FRPGUIArt& Loaded = FRPGUIArt::Get();
	if (String.IsEmpty())
	{
		return 0;
	}
	if (!Loaded.IsReady())
	{
		return String.Len() * (Font == ERPGPixelFont::Gothic ? 36 : Font == ERPGPixelFont::Title ? 13 : 7) * Scale;
	}
	const FRPGUIArt::FFont& Letters = Loaded.GetFont(Font);
	int32 Width = 0;
	for (const TCHAR Letter : String)
	{
		const FRPGUIArt::FGlyph* Glyph = Letters.Find(Letter);
		Width += Glyph ? Glyph->Advance : 0;
	}
	// The gap after the last letter does not count.
	return FMath::Max(0, Width - (RPGArtPainterPrivate::IsLarge(Font) ? 2 : 1)) * Scale;
}

void FRPGArtPainter::Text(const FString& String, int32 X, int32 Y, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align, int32 Scale)
{
	if (String.IsEmpty() || Color.A * Opacity <= 0.f)
	{
		return;
	}
	if (Align != ERPGTextAlign::Left)
	{
		const int32 Width = MeasureText(String, Font, Scale);
		X -= Align == ERPGTextAlign::Center ? Width / 2 : Width;
	}

	if (!Art.IsReady())
	{
		const float FontSize = (Font == ERPGPixelFont::Gothic ? 40.f : Font == ERPGPixelFont::Title ? 16.f : 8.f) * Scale;
		FSlateDrawElement::MakeText(Elements, ++Layer,
			Geometry.ToPaintGeometry(FVector2f(static_cast<float>(MeasureText(String, Font, Scale)), FontSize * 2.f),
				FSlateLayoutTransform(FVector2f(static_cast<float>(X), static_cast<float>(Y) - FontSize * 0.4f))),
			String, FCoreStyle::GetDefaultFontStyle("Bold", FontSize), ESlateDrawEffect::None, RPGArtPainterPrivate::Fade(Color, Opacity));
		return;
	}

	const FRPGUIArt::FFont& Letters = Art.GetFont(Font);
	for (const TCHAR Letter : String)
	{
		if (const FRPGUIArt::FGlyph* Glyph = Letters.Find(Letter))
		{
			// The sprite holds the outline too, so it starts left of the pen.
			const FRPGUIArt::FSprite& From = Glyph->Sprite;
			Quad(From.X, From.Y, From.W, From.H, X - Letters.Left * Scale, Y - Letters.Rise * Scale, From.W * Scale, From.H * Scale, Color);
			X += Glyph->Advance * Scale;
		}
	}
}

int32 FRPGArtPainter::GetLineHeight(ERPGPixelFont Font)
{
	return Font == ERPGPixelFont::Gothic ? 62 : Font == ERPGPixelFont::Title ? 28 : 14;
}

TArray<FString> FRPGArtPainter::WrapText(const FString& String, int32 MaxWidth, ERPGPixelFont Font)
{
	TArray<FString> Words;
	String.ParseIntoArrayWS(Words);
	TArray<FString> Lines;
	FString Line;
	for (const FString& Word : Words)
	{
		const FString Candidate = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
		if (!Line.IsEmpty() && MeasureText(Candidate, Font) > MaxWidth)
		{
			Lines.Add(Line);
			Line = Word;
		}
		else
		{
			Line = Candidate;
		}
	}
	if (!Line.IsEmpty())
	{
		Lines.Add(Line);
	}
	return Lines;
}

int32 FRPGArtPainter::Paragraph(const FString& String, int32 X, int32 Y, int32 MaxWidth, const FLinearColor& Color, ERPGPixelFont Font, ERPGTextAlign Align)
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
	Tile(TEXT("panel_fill"), Area.X + 7, Area.Y + 7, Area.W - 14, Area.H - 14);
	NineSlice(TEXT("panel"), Area, 16, false);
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
	const int32 Width = FMath::Max(96, MeasureText(Title, ERPGPixelFont::Bold) + 56);
	ThreeSlice(TEXT("title_plate"), CenterX - Width / 2, Y, Width, 26);
	Text(Title, CenterX, Y + 9, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void FRPGArtPainter::Tooltip(const FRPGArtRect& Area)
{
	NineSlice(TEXT("tooltip"), Area, 10);
}

FRPGArtRect FRPGArtPainter::PlaceTooltip(const FIntPoint& Screen, const FIntPoint& Mouse, int32 Width, int32 Height)
{
	const int32 X = Mouse.X + 14 + Width <= Screen.X - 4 ? Mouse.X + 14 : Mouse.X - 14 - Width;
	const int32 Y = Mouse.Y + 10;
	return { FMath::Clamp(X, 4, FMath::Max(4, Screen.X - 4 - Width)), FMath::Clamp(Y, 4, FMath::Max(4, Screen.Y - 4 - Height)), Width, Height };
}

void FRPGArtPainter::Divider(int32 CenterX, int32 Y)
{
	Sprite(TEXT("divider"), CenterX - 48, Y);
}

void FRPGArtPainter::Flourish(int32 CenterX, int32 Y)
{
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
	static const FName Names[] = { TEXT("button"), TEXT("button_hover"), TEXT("button_press"), TEXT("button_off") };
	NineSlice(Names[static_cast<int32>(State)], Area, 7);
	const FLinearColor Color = State == ERPGButtonState::Disabled ? RPGArtColor::Disabled : State == ERPGButtonState::Normal ? RPGArtColor::Key : RPGArtColor::Cream;
	const int32 Sink = State == ERPGButtonState::Pressed ? 1 : 0;
	Text(Label, Area.CenterX(), Area.Y + (Area.H - 8) / 2 + Sink, ERPGPixelFont::Bold, Color, ERPGTextAlign::Center);
}

void FRPGArtPainter::Tab(const FRPGArtRect& Area, const FString& Label, bool bActive, bool bHover)
{
	NineSlice(bActive ? TEXT("tab_on") : TEXT("tab_off"), Area, 7);
	Text(Label, Area.CenterX(), Area.Y + (Area.H - 8) / 2 + (bActive ? 0 : 1), ERPGPixelFont::Bold,
		bActive ? RPGArtColor::Cream : bHover ? RPGArtColor::Key : RPGArtColor::Muted, ERPGTextAlign::Center);
}

void FRPGArtPainter::Checkbox(int32 X, int32 Y, bool bChecked)
{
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
	Tile(TEXT("scroll_track"), X, Y, RPGArtPainterPrivate::ScrollWidth, Height);
	const FRPGArtRect Thumb = GetScrollThumb(X, Y, Height, Fraction, Position);
	if (const FRPGUIArt::FSprite* From = Art.Find(TEXT("scroll_thumb")))
	{
		constexpr int32 Cap = 7;
		const int32 Middle = From->H - Cap * 2;
		TileQuad(From->X, From->Y + Cap, From->W, Middle, Thumb.X, Thumb.Y + Cap, From->W, Thumb.H - Cap * 2, FLinearColor::White);
		Quad(From->X, From->Y, From->W, Cap, Thumb.X, Thumb.Y, From->W, Cap, FLinearColor::White);
		Quad(From->X, From->Y + From->H - Cap, From->W, Cap, Thumb.X, Thumb.Bottom() - Cap, From->W, Cap, FLinearColor::White);
	}
}

void FRPGArtPainter::Slider(int32 X, int32 Y, int32 Width, float Fraction, bool bActive)
{
	constexpr int32 Inset = 3;
	const int32 Filled = FMath::RoundToInt32((Width - Inset * 2) * FMath::Clamp(Fraction, 0.f, 1.f));
	NineSlice(TEXT("slider_track"), { X, Y + 2, Width, 9 }, 4);
	Tile(TEXT("slider_fill"), X + Inset, Y + 4, Filled, 5, bActive ? FLinearColor::White : FLinearColor(FColor(190, 170, 176)));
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

void FRPGArtPainter::KeyPlate(const FString& Key, int32 CenterX, int32 Y)
{
	const FName KeySprite = RPGArtPainterPrivate::GetKeySprite(Key);
	if (HasSprite(KeySprite))
	{
		const FIntPoint KeySize = GetSpriteSize(KeySprite);
		Sprite(KeySprite, CenterX - KeySize.X / 2, Y + 7 - KeySize.Y / 2);
		return;
	}
	const int32 Width = MeasureKey(Key);
	NineSlice(TEXT("key_plate"), { CenterX - Width / 2, Y, Width, 14 }, 4);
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
	Sprite(TEXT("slot_back"), X + 2, Y + 2);
	Sprite(State == ERPGCellState::Selected ? TEXT("cell_selected") : State == ERPGCellState::Hover ? TEXT("cell_hover") : TEXT("cell"), X, Y);
}

void FRPGArtPainter::ItemCell(int32 X, int32 Y, const FRPGItemRow& Row, int32 Count, ERPGCellState State)
{
	Sprite(FName(*(TEXT("rarity_") + RPGArtPainterPrivate::EnumName(Row.Rarity))), X + 2, Y + 2);
	ItemIcon(Row, X + 2, Y + 2, 32);
	Sprite(TEXT("cell"), X, Y);
	Sprite(TEXT("cell_rim"), X, Y, RPGArtColor::Rarity(Row.Rarity).CopyWithNewOpacity(Row.Rarity == ERPGRarity::Common ? 0.35f : 0.85f));
	if (State != ERPGCellState::Normal)
	{
		Sprite(State == ERPGCellState::Selected ? TEXT("cell_selected") : TEXT("cell_hover"), X, Y);
	}
	if (Count > 1)
	{
		Text(FString::FromInt(Count), X + CellSize - 3, Y + CellSize - 11, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Right);
	}
}

void FRPGArtPainter::ItemIcon(const FRPGItemRow& Row, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint)
{
	if (Row.Type == ERPGItemType::Staff)
	{
		RPGWandArt::DrawWand(*this, FRPGWandLook::FromItem(Row), X, Y, IconSize, 1.f, Tint);
		return;
	}
	Sprite(RPGArtPainterPrivate::GetItemSprite(Art, Row, IconSize, Resource), X, Y, Tint);
}

void FRPGArtPainter::SpellIcon(const FRPGSpellRow& Row, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint)
{
	using namespace RPGArtPainterPrivate;

	FName Parts[2] = { NAME_None, NAME_None };
	for (const FName& Ingredient : Row.Ingredients)
	{
		const FName Name = GetSpellSprite(Ingredient, IconSize);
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

	const FName Whole = GetSpellSprite(Art, Row, IconSize);
	if (Parts[0].IsNone())
	{
		Sprite(Whole, X, Y, Tint);
	}
	else
	{
		// A spell fused with itself shows its own picture next to the plain one of the result.
		SplitIcon(Parts[0], Parts[1].IsNone() ? Whole : Parts[1], X, Y, Tint);
	}
}

void FRPGArtPainter::MergedSpellIcon(const FRPGSpellRow& First, const FRPGSpellRow& Second, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint)
{
	SplitIcon(RPGArtPainterPrivate::GetSpellSprite(Art, First, IconSize), RPGArtPainterPrivate::GetSpellSprite(Art, Second, IconSize), X, Y, Tint);
}

void FRPGArtPainter::SplitIcon(FName First, FName Second, int32 X, int32 Y, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* A = Art.Find(First);
	const FRPGUIArt::FSprite* B = Art.Find(Second);
	if (!A || !B || A->H != B->H)
	{
		Sprite(A ? First : Second, X, Y, Tint);
		return;
	}
	for (int32 Row = 0; Row < A->H; ++Row)
	{
		const int32 Tear = RPGArtPainterPrivate::GetTear(Row, A->H);
		Quad(A->X, A->Y + Row, Tear, 1, X, Y + Row, Tear, 1, Tint);
		Quad(B->X + Tear, B->Y + Row, B->W - Tear, 1, X + Tear, Y + Row, B->W - Tear, 1, Tint);
	}
	Sprite(A->H == 48 ? TEXT("tear_48") : A->H == 16 ? TEXT("tear_16") : TEXT("tear_32"), X, Y, Tint);
}

void FRPGArtPainter::CooldownSweep(int32 X, int32 Y, float Remaining, int32 PictureSize)
{
	using namespace RPGArtPainterPrivate;
	const int32 Frame = FMath::Clamp(FMath::CeilToInt32(Remaining * SweepFrames), 0, SweepFrames);
	if (Frame > 0)
	{
		Sprite(FName(*FString::Printf(TEXT("%s_%d"), PictureSize == 40 ? TEXT("sweep40") : TEXT("sweep"), Frame)), X, Y);
	}
}

void FRPGArtPainter::SlotFrame(FName Name, int32 X, int32 Y)
{
	Sprite(Name, X, Y);
}

void FRPGArtPainter::SlotSelected(int32 X, int32 Y)
{
	Sprite(TEXT("slot_selected"), X - 3, Y - 3);
}
