#include "Crafting/RPGPanelSkin.h"

#include "Loot/RPGLootStyle.h"
#include "UI/Art/RPGItemArt.h"

namespace RPGPanelSkinPrivate
{
	const FLinearColor LineColor(FColor(92, 74, 58));
	const FLinearColor BandColor(FColor(30, 26, 36));

	/** Between a window and the right edge of the screen. */
	constexpr float SideRoom = 14.f;

	int32 Snap(float Value)
	{
		return FMath::FloorToInt32(Value + 0.5f);
	}

	FLinearColor Faded(float Opacity)
	{
		return FLinearColor(1.f, 1.f, 1.f, Opacity);
	}

	ERPGPixelFont GetFont(RPGPanelSkin::EText Style)
	{
		switch (Style)
		{
		case RPGPanelSkin::EText::Title: return ERPGPixelFont::Title;
		case RPGPanelSkin::EText::Heading:
		case RPGPanelSkin::EText::Value: return ERPGPixelFont::Bold;
		default: return ERPGPixelFont::Text;
		}
	}

	/** Soft and dark, a little lower than the window itself. */
	void DrawShadow(RPGPanelSkin::FCanvas& Painter, float X, float Y, float Width, float Height)
	{
		constexpr float Reach = 12.f;
		Painter.NineSlice(TEXT("shadow"), X - Reach, Y - Reach + 4.f, Width + Reach * 2.f, Height + Reach * 2.f, 24.f);
	}

	/** Corners of a window hold an ornament. */
	constexpr float WindowBorder = 24.f;
}

float RPGPanelSkin::GetLineHeight(EText Style)
{
	switch (Style)
	{
	case EText::Title: return 24.f;
	case EText::Body: return 13.f;
	case EText::Small: return 11.f;
	default: return 14.f;
	}
}

FLinearColor RPGPanelSkin::GetToneColor(ETone Tone)
{
	switch (Tone)
	{
	case ETone::Dim: return FLinearColor(FColor(166, 160, 164));
	case ETone::Good: return FLinearColor(FColor(138, 220, 108));
	case ETone::Bad: return FLinearColor(FColor(255, 112, 92));
	case ETone::Accent: return FLinearColor(FColor(255, 205, 92));
	case ETone::Off: return FLinearColor(FColor(104, 100, 112));
	default: return FLinearColor(FColor(255, 241, 208));
	}
}

FLinearColor RPGPanelSkin::GetRarityColor(ERPGRarity Rarity)
{
	switch (Rarity)
	{
	case ERPGRarity::Uncommon: return FLinearColor(FColor(128, 220, 122));
	case ERPGRarity::Rare: return FLinearColor(FColor(128, 178, 255));
	case ERPGRarity::Epic: return FLinearColor(FColor(208, 142, 255));
	case ERPGRarity::Legendary: return FLinearColor(FColor(255, 176, 84));
	default: return FLinearColor(FColor(214, 208, 198));
	}
}

FVector2f RPGPanelSkin::GetWindowOrigin(const FVector2f& ScreenSize, float Width, float Height)
{
	return FVector2f(FMath::Max(2.f, FMath::FloorToFloat(ScreenSize.X - Width - RPGPanelSkinPrivate::SideRoom)),
		FMath::Max(2.f, FMath::FloorToFloat((ScreenSize.Y - Height) * 0.5f)));
}

// --- Surfaces --------------------------------------------------------------------------------------------------------

void RPGPanelSkin::Window(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Title)
{
	using namespace RPGPanelSkinPrivate;
	DrawShadow(Painter, X, Y, Width, Height);
	if (Painter.HasArt())
	{
		Painter.NineSlice(TEXT("window"), X, Y, Width, Height, WindowBorder);
	}
	else
	{
		Painter.Kit().Panel({ Snap(X), Snap(Y), Snap(Width), Snap(Height) });
	}
	Text(Painter, Title, X + 20.f, Y + 12.f, EText::Title, FLinearColor(FColor(236, 212, 164)));
	Rule(Painter, X + 20.f, Y + 34.f, Width - 40.f, 1.f);
}

void RPGPanelSkin::Plate(FCanvas& Painter, float X, float Y, float Width, float Height)
{
	if (Painter.HasArt())
	{
		Painter.NineSlice(TEXT("plate"), X, Y, Width, Height, 12.f);
	}
	else
	{
		Painter.Rect(X, Y, Width, Height, FLinearColor(0.008f, 0.005f, 0.010f, 0.85f));
	}
}

void RPGPanelSkin::Rule(FCanvas& Painter, float X, float Y, float Width, float Height)
{
	using namespace RPGPanelSkinPrivate;
	if (Width > Height && Painter.Picture(TEXT("rule"), X, Y - 1.f, Width, 3.f))
	{
		return;
	}
	Painter.Rect(X, Y, FMath::Max(Width, 0.5f), FMath::Max(Height, 0.5f), LineColor);
}

void RPGPanelSkin::Band(FCanvas& Painter, float X, float Y, float Width, float Height)
{
	Painter.Rect(X, Y, Width, Height, RPGPanelSkinPrivate::BandColor);
}

void RPGPanelSkin::Tooltip(FCanvas& Painter, float X, float Y, float Width, float Height, ERPGRarity Rarity)
{
	using namespace RPGPanelSkinPrivate;
	Painter.Raise();
	DrawShadow(Painter, X, Y, Width, Height);
	if (Painter.HasArt())
	{
		Painter.NineSlice(TEXT("tooltip"), X, Y, Width, Height, 8.f);
	}
	else
	{
		Painter.Kit().Tooltip({ Snap(X), Snap(Y), Snap(Width), Snap(Height) });
	}
	Painter.Picture(TEXT("glint"), X + 2.f, Y - 2.f, Width - 4.f, 6.f, GetRarityColor(Rarity));
}

void RPGPanelSkin::Slot(FCanvas& Painter, float X, float Y, float Size, const FSlotLook& Look)
{
	using namespace RPGPanelSkinPrivate;
	if (!Painter.HasArt())
	{
		Painter.Kit().Cell(Snap(X + (Size - FRPGArtPainter::CellSize) * 0.5f), Snap(Y + (Size - FRPGArtPainter::CellSize) * 0.5f),
			Look.bHovered || Look.bTarget ? ERPGCellState::Hover : Look.bMarked ? ERPGCellState::Selected : ERPGCellState::Normal);
		return;
	}

	const TCHAR* const Kind = Look.bLocked ? TEXT("Locked") : Look.Rarity.IsSet() ? RPGLootStyle::RarityName(Look.Rarity.GetValue()) : TEXT("Empty");
	const TCHAR* const Shape = Size >= LargeSize ? TEXT("large_") : Size >= SlotSize ? TEXT("slot_") : TEXT("cell_");
	Painter.Picture(FName(*(FString(Shape) + Kind)), X, Y, Size, Size);
	// Light around it. It has the same width on every size.
	const auto Ring = [&](FName Name, float Outset, const FLinearColor& Tint)
	{
		Painter.NineSlice(Name, X - Outset, Y - Outset, Size + Outset * 2.f, Size + Outset * 2.f, 14.f, Tint);
	};
	if (Look.bMarked)
	{
		Ring(TEXT("selected"), 4.f, FLinearColor::White);
	}
	if (Look.bHovered)
	{
		Ring(TEXT("hover"), 4.f, FLinearColor::White);
	}
	if (Look.bTarget)
	{
		// Cells stand close together, so their hooks do as well.
		Ring(TEXT("target"), Size >= SlotSize ? 5.f : 2.f, GetToneColor(ETone::Normal));
	}
	if (Look.bLocked)
	{
		// Slots of the toolbar have their level below the lock.
		Painter.Sprite(TEXT("padlock"), X + (Size - 13.f) * 0.5f, Y + (Size - 15.f) * 0.5f - (Size >= SlotSize ? 4.f : 0.f));
	}
}

void RPGPanelSkin::Button(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, EButton State)
{
	using namespace RPGPanelSkinPrivate;
	if (!Painter.HasArt())
	{
		Painter.Kit().Button({ Snap(X), Snap(Y), Snap(Width), Snap(Height) }, Label, State == EButton::Disabled ? ERPGButtonState::Disabled : State == EButton::Hovered ? ERPGButtonState::Hover
			: State == EButton::Pressed ? ERPGButtonState::Pressed : ERPGButtonState::Normal);
		return;
	}
	static const FName Names[] = { TEXT("button_off"), TEXT("button"), TEXT("button_hover"), TEXT("button_press") };
	Painter.NineSlice(Names[static_cast<int32>(State)], X, Y, Width, Height, 10.f);
	Text(Painter, Label, X + Width * 0.5f, Y + (Height - 8.f) * 0.5f + (State == EButton::Pressed ? 0.5f : 0.f), EText::Heading,
		State == EButton::Disabled ? ETone::Off : ETone::Normal, ERPGTextAlign::Center);
}

void RPGPanelSkin::Tab(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, bool bActive, bool bHovered)
{
	using namespace RPGPanelSkinPrivate;
	if (!Painter.HasArt())
	{
		Painter.Kit().Tab({ Snap(X), Snap(Y), Snap(Width), Snap(Height) }, Label, bActive, bHovered);
		return;
	}
	Painter.NineSlice(bActive ? TEXT("tab_on") : bHovered ? TEXT("tab_hover") : TEXT("tab_off"), X, Y, Width, Height, 8.f);
	Text(Painter, Label, X + Width * 0.5f, Y + (Height - 8.f) * 0.5f, EText::Heading,
		bActive || bHovered ? ETone::Normal : ETone::Dim, ERPGTextAlign::Center);
}

void RPGPanelSkin::ScrollBar(FCanvas& Painter, float X, float Y, float Height, float Fraction, float Position)
{
	using namespace RPGPanelSkinPrivate;
	const float Thumb = FMath::Clamp(Height * Fraction, FMath::Min(16.f, Height), Height);
	const float Top = Y + (Height - Thumb) * FMath::Clamp(Position, 0.f, 1.f);
	if (!Painter.HasArt())
	{
		Painter.Rect(X, Y, 6.f, Height, BandColor);
		Painter.Rect(X, Top, 6.f, Thumb, GetToneColor(ETone::Dim));
		return;
	}
	Painter.NineSlice(TEXT("scroll_track"), X, Y, 6.f, Height, 3.f);
	Painter.NineSlice(TEXT("scroll_thumb"), X, Top, 6.f, Thumb, 3.f);
}

void RPGPanelSkin::Sign(FCanvas& Painter, ESign Which, float X, float Y, ETone Tone)
{
	static const FName Names[] = { TEXT("up"), TEXT("down"), TEXT("plus"), TEXT("becomes"), TEXT("check") };
	Painter.Sprite(Names[static_cast<int32>(Which)], X, Y, Which == ESign::Check ? FLinearColor::White : GetToneColor(Tone));
}

// --- Pictures --------------------------------------------------------------------------------------------------------

void RPGPanelSkin::ItemIcon(FCanvas& Painter, float X, float Y, const FRPGItemRow& Item, float Opacity, float Size)
{
	const float Inset = Size * 0.055f;
	Painter.Kit().ItemIcon(Item, X + Inset, Y + Inset, Size - Inset * 2.f, RPGPanelSkinPrivate::Faded(Opacity));
}

void RPGPanelSkin::WandIcon(FCanvas& Painter, float X, float Y, float Size, const FRPGWandLook& Look, const FRPGSpellRow* Attack, float Opacity)
{
	using namespace RPGPanelSkinPrivate;
	const float Inset = Size >= SlotSize ? 3.5f : 1.5f;
	RPGItemArt::DrawWand(Painter.Kit(), Look, X + Inset, Y + Inset, Size - Inset * 2.f, Faded(Opacity));
	if (Attack)
	{
		const float Corner = Size >= SlotSize ? 1.f : -1.f;
		const float Emblem = Size >= SlotSize ? 16.f : 13.f;
		Painter.Kit().SpellIcon(*Attack, X + Corner, Y + Corner, Emblem, Faded(Opacity));
	}
}

void RPGPanelSkin::EmptyIcon(FCanvas& Painter, float X, float Y, float Size, EEmpty Which)
{
	static const FName Names[] = { TEXT("ghost_Hat"), TEXT("ghost_Robe"), TEXT("ghost_Ring"), TEXT("ghost_Wand") };
	const float Inset = Size * 0.16f;
	Painter.Picture(Names[static_cast<int32>(Which)], X + Inset, Y + Inset, Size - Inset * 2.f, Size - Inset * 2.f);
}

void RPGPanelSkin::ElementIcon(FCanvas& Painter, float X, float Y, ERPGElement Element)
{
	Painter.Sprite(FName(*(TEXT("pip_") + StaticEnum<ERPGElement>()->GetNameStringByValue(static_cast<int64>(Element)))), X, Y);
}

void RPGPanelSkin::Count(FCanvas& Painter, float X, float Y, int32 Number)
{
	if (Number > 1)
	{
		Text(Painter, FString::FromInt(Number), X + CellSize - 3.f, Y + CellSize - 11.f, EText::Value, ETone::Normal, ERPGTextAlign::Right);
	}
}

void RPGPanelSkin::KeyPlate(FCanvas& Painter, const FString& Key, float CenterX, float Y)
{
	Painter.Kit().KeyPlate(Key, CenterX, Y);
}

void RPGPanelSkin::Hints(FCanvas& Painter, TConstArrayView<FHint> Entries, float X, float Y)
{
	for (const FHint& Entry : Entries)
	{
		const FString Key(Entry.Key);
		const bool bMouse = Key == TEXT("LMB") || Key == TEXT("RMB");
		float Width = 0.f;
		if (bMouse || Key.Len() == 1)
		{
			Width = static_cast<float>(FRPGArtPainter::MeasureKey(Key));
			KeyPlate(Painter, Key, X + Width * 0.5f, Y);
		}
		else
		{
			Width = MeasureText(Key, EText::Small);
			Text(Painter, Key, X, Y + 3.5f, EText::Small);
		}
		X += Width + 5.f;
		Text(Painter, Entry.What, X, Y + 3.5f, EText::Small, ETone::Dim);
		X += MeasureText(Entry.What, EText::Small) + 16.f;
	}
}

// --- Text ------------------------------------------------------------------------------------------------------------

void RPGPanelSkin::Text(FCanvas& Painter, const FString& String, float X, float Y, EText Style, const FLinearColor& Color, ERPGTextAlign Align)
{
	using namespace RPGPanelSkinPrivate;
	if (Style == EText::Small)
	{
		Painter.SmallText(String, X, Y, Color, Align);
	}
	else
	{
		Painter.Kit().Text(String, X, Y, GetFont(Style), Color, Align);
	}
}

void RPGPanelSkin::Text(FCanvas& Painter, const FString& String, float X, float Y, EText Style, ETone Tone, ERPGTextAlign Align)
{
	Text(Painter, String, X, Y, Style, GetToneColor(Tone), Align);
}

float RPGPanelSkin::MeasureText(const FString& String, EText Style)
{
	return static_cast<float>(Style == EText::Small ? FCanvas::MeasureSmallText(String) : FRPGArtPainter::MeasureText(String, RPGPanelSkinPrivate::GetFont(Style)));
}

TArray<FString> RPGPanelSkin::Wrap(const FString& String, EText Style, float MaxWidth)
{
	const int32 Width = FMath::FloorToInt32(MaxWidth);
	return Style == EText::Small ? FCanvas::WrapSmallText(String, Width) : FRPGArtPainter::WrapText(String, Width, RPGPanelSkinPrivate::GetFont(Style));
}
