#include "UI/RPGUIPaint.h"

#include "Fonts/FontMeasure.h"
#include "Fonts/SlateFontInfo.h"
#include "Framework/Application/SlateApplication.h"
#include "Loot/RPGLootStyle.h"
#include "Math/RandomStream.h"
#include "Misc/Crc.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace RPGPaintPrivate
{
	constexpr float DesignHeight = 1080.f;
	/** Narrower windows shrink the UI instead of overlapping it. */
	constexpr float MinDesignWidth = 1440.f;

	FSlateFontInfo MakeFont(ERPGFont Font, float FontSize, int32 OutlineSize = 0, float OutlineAlpha = 1.f)
	{
		static const FName BoldName(TEXT("Bold"));
		static const FName HeavyName(TEXT("Black"));
		return FCoreStyle::GetDefaultFontStyle(Font == ERPGFont::Heavy ? HeavyName : BoldName, FontSize,
			FFontOutlineSettings(OutlineSize, RPGPalette::Outline.CopyWithNewOpacity(OutlineAlpha)));
	}

	FLinearColor Shade(const FLinearColor& Color, float Amount)
	{
		return FLinearColor(Color.R * Amount, Color.G * Amount, Color.B * Amount, Color.A);
	}
}

FRPGPainter::FRPGPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer)
	: Elements(InElements)
	, WhiteBrush(FCoreStyle::Get().GetBrush("WhiteBrush"))
	, Layer(InLayer)
{
	const float Scale = GetDesignScale(AllottedGeometry);
	Size = FVector2f(AllottedGeometry.GetLocalSize()) / Scale;
	Geometry = AllottedGeometry.MakeChild(Size, FSlateLayoutTransform(Scale));
}

float FRPGPainter::GetDesignScale(const FGeometry& AllottedGeometry)
{
	const FVector2f LocalSize(AllottedGeometry.GetLocalSize());
	const float Scale = FMath::Min(LocalSize.Y / RPGPaintPrivate::DesignHeight, LocalSize.X / RPGPaintPrivate::MinDesignWidth);
	return FMath::Max(Scale, 0.05f);
}

void FRPGPainter::BeginKind(EKind Kind)
{
	if (LastKind != Kind)
	{
		++Layer;
		LastKind = Kind;
	}
}

void FRPGPainter::Rect(float X, float Y, float Width, float Height, const FLinearColor& Color)
{
	if (Width <= 0.f || Height <= 0.f)
	{
		return;
	}
	BeginKind(EKind::Box);
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		WhiteBrush, ESlateDrawEffect::None, Color.CopyWithNewOpacity(Color.A * Opacity));
}

void FRPGPainter::Gradient(float X, float Y, float Width, float Height, const FLinearColor& From, const FLinearColor& To, bool bLeftToRight)
{
	if (Width <= 0.f || Height <= 0.f)
	{
		return;
	}
	BeginKind(EKind::Gradient);
	TArray<FSlateGradientStop> Stops;
	Stops.Add(FSlateGradientStop(FVector2f(0.f, 0.f), From.CopyWithNewOpacity(From.A * Opacity)));
	Stops.Add(FSlateGradientStop(FVector2f(Width, Height), To.CopyWithNewOpacity(To.A * Opacity)));
	// In Slate a "vertical" gradient has vertical stop lines, so it changes from left to right.
	FSlateDrawElement::MakeGradient(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		MoveTemp(Stops), bLeftToRight ? Orient_Vertical : Orient_Horizontal);
}

FVector2f FRPGPainter::MeasureText(const FString& String, float FontSize, ERPGFont Font)
{
	const TSharedRef<FSlateFontMeasure> Measure = FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	return FVector2f(Measure->Measure(FStringView(String), RPGPaintPrivate::MakeFont(Font, FontSize)));
}

void FRPGPainter::Text(const FString& String, float X, float Y, float FontSize, const FLinearColor& Color,
	ERPGTextAlign Align, ERPGFont Font, int32 OutlineSize)
{
	if (String.IsEmpty())
	{
		return;
	}
	const float Alpha = Color.A * Opacity;
	const FVector2f TextSize = MeasureText(String, FontSize, Font);
	if (Align == ERPGTextAlign::Center)
	{
		X -= TextSize.X * 0.5f;
	}
	else if (Align == ERPGTextAlign::Right)
	{
		X -= TextSize.X;
	}

	BeginKind(EKind::Text);
	FSlateDrawElement::MakeText(Elements, Layer,
		Geometry.ToPaintGeometry(TextSize, FSlateLayoutTransform(FVector2f(X, Y))),
		String, RPGPaintPrivate::MakeFont(Font, FontSize, OutlineSize, Alpha), ESlateDrawEffect::None, Color.CopyWithNewOpacity(Alpha));
}

TArray<FString> FRPGPainter::WrapText(const FString& String, float FontSize, float MaxWidth)
{
	TArray<FString> Words;
	String.ParseIntoArrayWS(Words);
	TArray<FString> Lines;
	FString Line;
	for (const FString& Word : Words)
	{
		const FString Candidate = Line.IsEmpty() ? Word : Line + TEXT(" ") + Word;
		if (!Line.IsEmpty() && MeasureText(Candidate, FontSize).X > MaxWidth)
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

void FRPGPainter::WoodPanel(float X, float Y, float Width, float Height)
{
	using namespace RPGPalette;
	// Outline without its corner pixels, then a light top edge and a dark bottom edge.
	Rect(X + 4, Y, Width - 8, Height, Outline);
	Rect(X, Y + 4, Width, Height - 8, Outline);
	Rect(X + 4, Y + 4, Width - 8, Height - 8, Wood);
	Rect(X + 4, Y + 4, Width - 8, 4, WoodLight);
	Rect(X + 4, Y + 4, 4, Height - 8, WoodLight);
	Rect(X + 4, Y + Height - 8, Width - 8, 4, WoodDark);
	Rect(X + Width - 8, Y + 4, 4, Height - 8, WoodDark);

	// Plank joints.
	for (float Seam = Y + 40.f; Seam < Y + Height - 20.f; Seam += 36.f)
	{
		Rect(X + 10, Seam, Width - 20, 2, WoodDark.CopyWithNewOpacity(0.55f));
	}
	// Nails.
	for (const FVector2f& Nail : { FVector2f(X + 12, Y + 12), FVector2f(X + Width - 18, Y + 12), FVector2f(X + 12, Y + Height - 18), FVector2f(X + Width - 18, Y + Height - 18) })
	{
		Rect(Nail.X, Nail.Y, 6, 6, Outline);
		Rect(Nail.X + 1, Nail.Y + 1, 3, 3, ParchmentDark);
	}
}

void FRPGPainter::ParchmentPanel(float X, float Y, float Width, float Height)
{
	using namespace RPGPalette;
	Rect(X + 4, Y, Width - 8, Height, Outline);
	Rect(X, Y + 4, Width, Height - 8, Outline);
	Rect(X + 4, Y + 4, Width - 8, Height - 8, ParchmentDark);
	Rect(X + 8, Y + 8, Width - 16, Height - 16, Parchment);
}

void FRPGPainter::SlotFrame(float X, float Y, float SlotSize, const FLinearColor& Rim)
{
	using namespace RPGPalette;
	Rect(X + 2, Y, SlotSize - 4, SlotSize, Outline);
	Rect(X, Y + 2, SlotSize, SlotSize - 4, Outline);
	Rect(X + 3, Y + 3, SlotSize - 6, SlotSize - 6, Rim);
	Rect(X + 6, Y + 6, SlotSize - 12, SlotSize - 12, Slot);
	Rect(X + 6, Y + 6, SlotSize - 12, 3, Outline);
}

void FRPGPainter::Bar(float X, float Y, float Width, float Height, float Fraction, float TrailFraction, const FLinearColor& Fill, const FLinearColor& Shine)
{
	using namespace RPGPalette;
	Rect(X - 4, Y, Width + 8, Height, Outline);
	Rect(X, Y - 4, Width, Height + 8, Outline);
	Rect(X, Y, Width, Height, Slot);
	const float Filled = Width * FMath::Clamp(Fraction, 0.f, 1.f);
	const float Trail = Width * FMath::Clamp(TrailFraction, 0.f, 1.f);
	Rect(X + Filled, Y, Trail - Filled, Height, Cream);
	Rect(X, Y, Filled, Height, Fill);
	Rect(X, Y, Filled, FMath::Max(2.f, Height * 0.25f), Shine);
	Rect(X, Y + Height * 0.8f, Filled, Height * 0.2f, RPGPaintPrivate::Shade(Fill, 0.5f));
}

void FRPGPainter::Orb(float CenterX, float CenterY, float Radius, float Fraction, const FLinearColor& Fill, const FLinearColor& Shine, float Time)
{
	using namespace RPGPalette;
	constexpr float Pixel = 4.f;
	const float FrameRadius = Radius + 2.f * Pixel;
	const float Surface = CenterY + Radius - 2.f * Radius * FMath::Clamp(Fraction, 0.f, 1.f);
	const auto HalfWidth = [Pixel](float RowRadius, float Offset)
	{
		const float Squared = RowRadius * RowRadius - Offset * Offset;
		return Squared > 0.f ? FMath::RoundToFloat(FMath::Sqrt(Squared) / Pixel) * Pixel : 0.f;
	};

	for (float Offset = -FrameRadius + Pixel * 0.5f; Offset < FrameRadius; Offset += Pixel)
	{
		const float Top = CenterY + Offset - Pixel * 0.5f;
		const float Frame = HalfWidth(FrameRadius, Offset);
		const float Rim = HalfWidth(FrameRadius - Pixel, Offset);
		const float Glass = HalfWidth(Radius, Offset);
		Rect(CenterX - Frame, Top, Frame * 2.f, Pixel, Outline);
		Rect(CenterX - Rim, Top, Rim * 2.f, Pixel, Offset < 0.f ? WoodLight : Wood);
		Rect(CenterX - Glass, Top, Glass * 2.f, Pixel, Slot);
		if (Top < Surface)
		{
			continue;
		}
		const float Depth = FMath::Clamp((Top - Surface) / (Radius * 2.f), 0.f, 1.f);
		const bool bSurfaceRow = Top - Surface < Pixel && Fraction < 0.995f;
		Rect(CenterX - Glass, Top, Glass * 2.f, Pixel, bSurfaceRow ? Shine : RPGPaintPrivate::Shade(Fill, 1.f - Depth * 0.6f));
	}

	// Bubbles rise inside the liquid.
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const float Progress = FMath::Frac(Time * 0.25f + Index * 0.27f);
		const float BubbleY = CenterY + Radius * (0.75f - 1.5f * Progress);
		if (BubbleY > Surface + Pixel)
		{
			Rect(CenterX + (Index - 1.5f) * Radius * 0.35f, BubbleY, Pixel, Pixel, Shine.CopyWithNewOpacity(0.7f));
		}
	}
	// Glass highlight.
	Rect(CenterX - Radius * 0.55f, CenterY - Radius * 0.6f, Pixel * 4.f, Pixel, Cream.CopyWithNewOpacity(0.5f));
	Rect(CenterX - Radius * 0.65f, CenterY - Radius * 0.6f + Pixel, Pixel * 2.f, Pixel * 3.f, Cream.CopyWithNewOpacity(0.5f));
}

void FRPGPainter::Icon(const FRPGPixelIcon& Pixels, float X, float Y, float IconSize, const FLinearColor& Main)
{
	constexpr int32 Count = 12;
	const float Pixel = IconSize / Count;
	for (int32 Row = 0; Row < Count; ++Row)
	{
		const TCHAR* Line = Pixels.Rows[Row];
		const int32 Length = FMath::Min(FCString::Strlen(Line), Count);
		for (int32 Start = 0; Start < Length;)
		{
			const TCHAR Code = Line[Start];
			int32 End = Start + 1;
			while (End < Length && Line[End] == Code)
			{
				++End;
			}

			FLinearColor Color = Main;
			bool bVisible = true;
			switch (Code)
			{
			case TEXT('X'): Color = RPGPalette::Outline; break;
			case TEXT('A'): break;
			case TEXT('B'): Color = FMath::Lerp(Main, FLinearColor::White, 0.5f); break;
			case TEXT('C'): Color = RPGPaintPrivate::Shade(Main, 0.4f); break;
			case TEXT('W'): Color = RPGPalette::Cream; break;
			case TEXT('S'): Color = RPGPalette::WoodLight; break;
			case TEXT('G'): Color = RPGPalette::Gold; break;
			case TEXT('R'): Color = RPGPalette::Blood; break;
			default: bVisible = false; break;
			}
			if (bVisible)
			{
				Color.A = Main.A;
				Rect(X + Start * Pixel, Y + Row * Pixel, (End - Start) * Pixel, Pixel, Color);
			}
			Start = End;
		}
	}
}

void FRPGPainter::Splatter(float X, float Y, float Scale, int32 Seed)
{
	const FRandomStream Random(Seed);
	for (int32 Index = 0; Index < 16; ++Index)
	{
		// Large drops near the centre, small ones flung outward.
		const float Distance = Random.FRand();
		const float Angle = Random.FRand() * UE_TWO_PI;
		const float DropSize = FMath::Max(2.f, FMath::RoundToFloat((1.f - Distance) * 5.f) * 2.f) * Scale;
		const float DropX = X + FMath::Cos(Angle) * Distance * 34.f * Scale;
		const float DropY = Y + FMath::Sin(Angle) * Distance * 20.f * Scale;
		Rect(DropX, DropY, DropSize * 1.4f, DropSize, Index % 3 == 0 ? RPGPalette::BloodDark : RPGPalette::Blood);
		if (Index % 5 == 0)
		{
			Rect(DropX + DropSize * 0.3f, DropY + DropSize, 3.f * Scale, (8.f + 18.f * Random.FRand()) * Scale, RPGPalette::Blood);
		}
	}
}

// X outline, A main colour, B light, C dark, W cream, S wood, G gold, R blood, anything else is transparent.
namespace RPGUIIcons
{
	const FRPGPixelIcon StaffIcon = {{
		TEXT("........XXX."), TEXT(".......XABAX"), TEXT("......XABBAX"), TEXT("......XAAACX"), TEXT(".....XSXACX."), TEXT("....XSSXXX.."),
		TEXT("...XSSX....."), TEXT("..XSSX......"), TEXT(".XSSX......."), TEXT("XSSX........"), TEXT("XSX........."), TEXT(".X..........") }};
	const FRPGPixelIcon HatIcon = {{
		TEXT("......XXX..."), TEXT(".....XABAX.."), TEXT("....XABXX..."), TEXT("....XAAX...."), TEXT("...XABAAX..."), TEXT("...XAAAAX..."),
		TEXT("..XABAAACX.."), TEXT("..XGGGGGGX.."), TEXT(".XXAAAAACXX."), TEXT("XABAAAAAAACX"), TEXT("XXCCCCCCCCXX"), TEXT("..XXXXXXXX..") }};
	const FRPGPixelIcon RobeIcon = {{
		TEXT("....XXXX...."), TEXT("..XXAXXAXX.."), TEXT(".XABAAAAACX."), TEXT("XABAAGGAAACX"), TEXT("XAXAAGGAAXCX"), TEXT("XXXAAGGAAXXX"),
		TEXT("..XGGGGGGX.."), TEXT("..XABAAACX.."), TEXT(".XABAAAAACX."), TEXT(".XABAAAAACX."), TEXT("XABAAAAAAACX"), TEXT("XXXXXXXXXXXX") }};
	const FRPGPixelIcon RingIcon = {{
		TEXT("....XXXX...."), TEXT("...XABBAX..."), TEXT("...XAAACX..."), TEXT("...XXACXX..."), TEXT("..XGGXXGGX.."), TEXT(".XGGX..XGGX."),
		TEXT(".XGX....XGX."), TEXT(".XGX....XGX."), TEXT(".XGGX..XGGX."), TEXT("..XGGGGGGX.."), TEXT("...XXXXXX..."), TEXT("............") }};
	const FRPGPixelIcon PotionIcon = {{
		TEXT("....XXXX...."), TEXT("....XSSX...."), TEXT("...XXXXXX..."), TEXT("....XWWX...."), TEXT("....XWWX...."), TEXT("...XWAAWX..."),
		TEXT("..XAAAAAAX.."), TEXT(".XABBAAAACX."), TEXT(".XABAAAAACX."), TEXT(".XAAAAAACCX."), TEXT("..XAACCCCX.."), TEXT("...XXXXXX...") }};
	const FRPGPixelIcon CoinIcon = {{
		TEXT("............"), TEXT("....XXXX...."), TEXT("..XXGGGGXX.."), TEXT("..XGWWGGGX.."), TEXT(".XGWGXXGGGX."), TEXT(".XGWGXGGGGX."),
		TEXT(".XGGGXXGGGX."), TEXT(".XGGGGGGGGX."), TEXT("..XGGGGGGX.."), TEXT("..XXGGGGXX.."), TEXT("....XXXX...."), TEXT("............") }};
	const FRPGPixelIcon BoneIcon = {{
		TEXT("........XX.."), TEXT(".......XWWX."), TEXT(".......XWWXX"), TEXT("......XWWWWX"), TEXT(".....XWWXXX."), TEXT("....XWWX...."),
		TEXT(".XXXWWX....."), TEXT("XWWWWX......"), TEXT("XXWWX......."), TEXT(".XWWXRR....."), TEXT("..XX.R......"), TEXT("............") }};
	const FRPGPixelIcon EyeIcon = {{
		TEXT("............"), TEXT("....XXXX...."), TEXT("..XXWWWWXX.."), TEXT(".XWWWWWWRWX."), TEXT(".XWWAAAWWRX."), TEXT("XWWAAXXAWWWX"),
		TEXT("XWRAAXXAWWWX"), TEXT(".XWRAAAWWWX."), TEXT(".XWWWWWWWWX."), TEXT("..XXWWWWXX.."), TEXT("....XXXXRR.."), TEXT("..........R.") }};
	const FRPGPixelIcon HeartIcon = {{
		TEXT("....XX.XX..."), TEXT("....XRXRX..."), TEXT("..XXXRRXXXX."), TEXT(".XABAXXAAACX"), TEXT("XABBAAAAAACX"), TEXT("XABAAAAAAACX"),
		TEXT("XAAAAAAAACCX"), TEXT(".XAAAAAACCX."), TEXT("..XAAAACCX.."), TEXT("...XAACCX..."), TEXT("....XCCX...."), TEXT(".....XX.....") }};
	const FRPGPixelIcon LockIcon = {{
		TEXT("....XXXX...."), TEXT("...XWWWWX..."), TEXT("..XWXXXXWX.."), TEXT("..XWX..XWX.."), TEXT("..XWX..XWX.."), TEXT(".XXXXXXXXXX."),
		TEXT(".XGGGGGGGGX."), TEXT(".XGGGXXGGGX."), TEXT(".XGGGXXGGGX."), TEXT(".XGGGXXGGGX."), TEXT(".XGGGGGGGGX."), TEXT(".XXXXXXXXXX.") }};
	const FRPGPixelIcon SkullIcon = {{
		TEXT("...XXXXXX..."), TEXT("..XWWWWWWX.."), TEXT(".XWWWWWWWWX."), TEXT(".XWWWWWWWWX."), TEXT(".XWXXWWXXWX."), TEXT(".XWXRWWXRWX."),
		TEXT(".XWWWXXWWWX."), TEXT("..XWWWWWWX.."), TEXT("...XWXWXWX.."), TEXT("...XWXWXWX.."), TEXT("....XXXXX..."), TEXT("............") }};

	const FRPGPixelIcon ArcaneIcon = {{
		TEXT(".....XX....."), TEXT(".....XX....."), TEXT("....XBBX...."), TEXT("....XBBX...."), TEXT(".XXXABBAXXX."), TEXT("XBBBBWWBBBBX"),
		TEXT("XAAABWWBAAAX"), TEXT(".XXXABBAXXX."), TEXT("....XBBX...."), TEXT("....XAAX...."), TEXT(".....XX....."), TEXT(".....XX.....") }};
	const FRPGPixelIcon FireIcon = {{
		TEXT(".....X......"), TEXT("....XAX....."), TEXT("....XAAX.X.."), TEXT("...XAAAXXAX."), TEXT("..XAAAAAAAX."), TEXT(".XAAABAAAAAX"),
		TEXT(".XAABBBAABAX"), TEXT("XAABBWBBBBAX"), TEXT("XAABWWWWBBAX"), TEXT(".XAABWWWBAX."), TEXT("..XAABBAAX.."), TEXT("...XXXXXX...") }};
	const FRPGPixelIcon FrostIcon = {{
		TEXT(".....XX....."), TEXT(".X..XWWX..X."), TEXT("XWX.XAAX.XWX"), TEXT(".XAXXAAXXAX."), TEXT("..XAABBAAX.."), TEXT(".XXABWWBAXX."),
		TEXT(".XXABWWBAXX."), TEXT("..XAABBAAX.."), TEXT(".XAXXAAXXAX."), TEXT("XWX.XAAX.XWX"), TEXT(".X..XWWX..X."), TEXT(".....XX.....") }};
	const FRPGPixelIcon LightningIcon = {{
		TEXT(".....XXXXXX."), TEXT("....XBBBAX.."), TEXT("...XBBBAX..."), TEXT("...XBBAX...."), TEXT("..XBBBXXXX.."), TEXT("..XBBWBBAX.."),
		TEXT("..XXXBWAX..."), TEXT("....XWBX...."), TEXT("....XBX....."), TEXT("...XBX......"), TEXT("...XX......."), TEXT("............") }};
	const FRPGPixelIcon NatureIcon = {{
		TEXT("........XXXX"), TEXT(".....XXXAABX"), TEXT("...XXAAABACX"), TEXT("..XAAAABAACX"), TEXT(".XAAAABAAACX"), TEXT(".XAABBAAAACX"),
		TEXT(".XAABAAAACX."), TEXT(".XABAAAACX.."), TEXT(".XBAAACXX..."), TEXT(".XSXXXX....."), TEXT("XSX........."), TEXT("XX..........") }};
	const FRPGPixelIcon VoidIcon = {{
		TEXT("...XXXXXX..."), TEXT("..XAAAAAAX.."), TEXT(".XABBBBAAAX."), TEXT("XABBXXXXAAAX"), TEXT("XABXCCCCXAAX"), TEXT("XABXCXXCXAAX"),
		TEXT("XAAXCXXCXBAX"), TEXT("XAAXCCCCXBAX"), TEXT("XAAAXXXXBBAX"), TEXT(".XAAABBBBAX."), TEXT("..XAAAAAAX.."), TEXT("...XXXXXX...") }};
	const FRPGPixelIcon PhysicalIcon = {{
		TEXT("..........XX"), TEXT(".........XWX"), TEXT("........XWWX"), TEXT(".......XWWX."), TEXT("......XWWX.."), TEXT(".XX..XWWX..."),
		TEXT(".XGXXWWX...."), TEXT("..XGGWX....."), TEXT("...XGGX....."), TEXT("..XSXXGX...."), TEXT(".XSX..XX...."), TEXT(".XX.........") }};

	const FRPGPixelIcon& Lock() { return LockIcon; }
	const FRPGPixelIcon& Skull() { return SkullIcon; }
	const FRPGPixelIcon& Coin() { return CoinIcon; }
	const FRPGPixelIcon& Potion() { return PotionIcon; }

	const FRPGPixelIcon& ForEquipmentSlot(int32 EquipmentIndex)
	{
		switch (EquipmentIndex)
		{
		case 0: return StaffIcon;
		case 1: return HatIcon;
		case 2: return RobeIcon;
		default: return RingIcon;
		}
	}

	const FRPGPixelIcon& ForItem(const FRPGItemRow& Row)
	{
		switch (Row.Type)
		{
		case ERPGItemType::Staff: return StaffIcon;
		case ERPGItemType::Hat: return HatIcon;
		case ERPGItemType::Robe: return RobeIcon;
		case ERPGItemType::Ring: return RingIcon;
		case ERPGItemType::Potion: return PotionIcon;
		case ERPGItemType::Gold: return CoinIcon;
		default: break;
		}
		// Materials share three pictures. The id picks one, so an item always looks the same.
		const FRPGPixelIcon* const Lumps[] = { &BoneIcon, &EyeIcon, &HeartIcon };
		return *Lumps[FCrc::StrCrc32(*Row.Id.ToString()) % UE_ARRAY_COUNT(Lumps)];
	}

	FLinearColor ItemColor(const FRPGItemRow& Row)
	{
		if (Row.Type == ERPGItemType::Potion)
		{
			return Row.HealAmount >= Row.ManaAmount ? RPGPalette::BloodBright : RPGPalette::Mana;
		}
		if (Row.Type == ERPGItemType::Material)
		{
			const uint32 Hash = FCrc::StrCrc32(*Row.Id.ToString());
			return FLinearColor(static_cast<float>(Hash % 360), 0.75f, 0.6f).HSVToLinearRGB();
		}
		return RPGLootStyle::RarityColor(Row.Rarity);
	}

	const FRPGPixelIcon& ForElement(ERPGElement Element)
	{
		switch (Element)
		{
		case ERPGElement::Fire: return FireIcon;
		case ERPGElement::Frost: return FrostIcon;
		case ERPGElement::Lightning: return LightningIcon;
		case ERPGElement::Nature: return NatureIcon;
		case ERPGElement::Void: return VoidIcon;
		case ERPGElement::Physical: return PhysicalIcon;
		default: return ArcaneIcon;
		}
	}
}
