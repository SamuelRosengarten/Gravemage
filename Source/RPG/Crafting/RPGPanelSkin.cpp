#include "Crafting/RPGPanelSkin.h"

#include "Loot/RPGLootStyle.h"
#include "UI/Art/RPGItemArt.h"

namespace RPGPanelSkinPrivate
{
	const FLinearColor LineColor(FColor(52, 52, 68));
	const FLinearColor BandColor(FColor(30, 29, 41));

	/** Height of the bar and the toolbar at the bottom of the screen, see SRPGHudOverlay.cpp, and a little air. */
	constexpr float PlayerBlock = 117.f;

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

	/** A dark edge outside, a little lower than the window itself. */
	void DrawShadow(RPGPanelSkin::FCanvas& Painter, int32 X, int32 Y, int32 Width, int32 Height)
	{
		Painter.Rect(X - 2, Y + 2, Width + 4, Height + 2, FLinearColor(0.f, 0.f, 0.f, 0.4f));
	}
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
	return FVector2f(FMath::FloorToFloat((ScreenSize.X - Width) * 0.5f),
		FMath::Max(2.f, FMath::FloorToFloat((ScreenSize.Y - RPGPanelSkinPrivate::PlayerBlock - Height) * 0.5f)));
}

// --- Surfaces --------------------------------------------------------------------------------------------------------

void RPGPanelSkin::Window(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Title)
{
	using namespace RPGPanelSkinPrivate;
	const FRPGArtRect Area = { Snap(X), Snap(Y), Snap(Width), Snap(Height) };
	DrawShadow(Painter, Area.X, Area.Y, Area.W, Area.H);
	if (Painter.HasArt())
	{
		Painter.NineSlice(TEXT("window"), Area.X, Area.Y, Area.W, Area.H, 16);
	}
	else
	{
		Painter.Kit().Panel(Area);
	}
	Text(Painter, Title, X + 20.f, Y + 12.f, EText::Title);
	Rule(Painter, X + 20.f, Y + 34.f, Width - 40.f, 1.f);
}

void RPGPanelSkin::Rule(FCanvas& Painter, float X, float Y, float Width, float Height)
{
	using namespace RPGPanelSkinPrivate;
	Painter.Rect(Snap(X), Snap(Y), Snap(Width), Snap(Height), LineColor);
}

void RPGPanelSkin::Band(FCanvas& Painter, float X, float Y, float Width, float Height)
{
	using namespace RPGPanelSkinPrivate;
	Painter.Rect(Snap(X), Snap(Y), Snap(Width), Snap(Height), BandColor);
}

void RPGPanelSkin::Tooltip(FCanvas& Painter, float X, float Y, float Width, float Height, ERPGRarity Rarity)
{
	using namespace RPGPanelSkinPrivate;
	const FRPGArtRect Area = { Snap(X), Snap(Y), Snap(Width), Snap(Height) };
	Painter.Raise();
	DrawShadow(Painter, Area.X, Area.Y, Area.W, Area.H);
	if (Painter.HasArt())
	{
		Painter.NineSlice(TEXT("tooltip"), Area.X, Area.Y, Area.W, Area.H, 8);
	}
	else
	{
		Painter.Kit().Tooltip(Area);
	}
	Painter.Rect(Area.X + 1, Area.Y + 1, Area.W - 2, 2, GetRarityColor(Rarity));
}

void RPGPanelSkin::Slot(FCanvas& Painter, float X, float Y, float Size, const FSlotLook& Look)
{
	using namespace RPGPanelSkinPrivate;
	const int32 Left = Snap(X);
	const int32 Top = Snap(Y);
	const int32 Pixels = Snap(Size);
	if (!Painter.HasArt())
	{
		Painter.Kit().Cell(Left + (Pixels - FRPGArtPainter::CellSize) / 2, Top + (Pixels - FRPGArtPainter::CellSize) / 2,
			Look.bHovered || Look.bTarget ? ERPGCellState::Hover : Look.bMarked ? ERPGCellState::Selected : ERPGCellState::Normal);
		return;
	}

	const TCHAR* const Kind = Look.bLocked ? TEXT("Locked") : Look.Rarity.IsSet() ? RPGLootStyle::RarityName(Look.Rarity.GetValue()) : TEXT("Empty");
	const TCHAR* const Shape = Size >= LargeSize ? TEXT("large_") : Size >= SlotSize ? TEXT("slot_") : TEXT("cell_");
	Painter.Sprite(FName(*(FString(Shape) + Kind)), Left, Top);
	if (Look.bMarked)
	{
		Painter.Sprite(FName(*FString::Printf(TEXT("selected_%d"), Pixels)), Left - 2, Top - 2);
	}
	if (Look.bHovered)
	{
		Painter.Sprite(FName(*FString::Printf(TEXT("hover_%d"), Pixels)), Left - 2, Top - 2);
	}
	if (Look.bTarget)
	{
		// Cells stand close together, so their hooks do as well.
		const int32 Outset = Size >= SlotSize ? 4 : 1;
		Painter.Sprite(FName(*FString::Printf(TEXT("target_%d"), Pixels)), Left - Outset, Top - Outset, GetToneColor(ETone::Normal));
	}
	if (Look.bLocked)
	{
		// Slots of the toolbar have their level below the lock.
		Painter.Sprite(TEXT("padlock"), Left + (Pixels - 13) / 2, Top + (Pixels - 15) / 2 - (Size >= SlotSize ? 4 : 0));
	}
}

void RPGPanelSkin::Button(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, EButton State)
{
	using namespace RPGPanelSkinPrivate;
	const FRPGArtRect Area = { Snap(X), Snap(Y), Snap(Width), Snap(Height) };
	if (!Painter.HasArt())
	{
		Painter.Kit().Button(Area, Label, State == EButton::Disabled ? ERPGButtonState::Disabled : State == EButton::Hovered ? ERPGButtonState::Hover
			: State == EButton::Pressed ? ERPGButtonState::Pressed : ERPGButtonState::Normal);
		return;
	}
	static const FName Names[] = { TEXT("button_off"), TEXT("button"), TEXT("button_hover"), TEXT("button_press") };
	Painter.NineSlice(Names[static_cast<int32>(State)], Area.X, Area.Y, Area.W, Area.H, 8);
	Text(Painter, Label, X + Width * 0.5f, static_cast<float>(Area.Y + (Area.H - 8) / 2 + (State == EButton::Pressed ? 1 : 0)), EText::Heading,
		State == EButton::Disabled ? ETone::Off : ETone::Normal, ERPGTextAlign::Center);
}

void RPGPanelSkin::Tab(FCanvas& Painter, float X, float Y, float Width, float Height, const FString& Label, bool bActive, bool bHovered)
{
	using namespace RPGPanelSkinPrivate;
	const FRPGArtRect Area = { Snap(X), Snap(Y), Snap(Width), Snap(Height) };
	if (!Painter.HasArt())
	{
		Painter.Kit().Tab(Area, Label, bActive, bHovered);
		return;
	}
	Painter.NineSlice(bActive ? TEXT("tab_on") : bHovered ? TEXT("tab_hover") : TEXT("tab_off"), Area.X, Area.Y, Area.W, Area.H, 8);
	Text(Painter, Label, X + Width * 0.5f, static_cast<float>(Area.Y + (Area.H - 8) / 2), EText::Heading,
		bActive || bHovered ? ETone::Normal : ETone::Dim, ERPGTextAlign::Center);
}

void RPGPanelSkin::ScrollBar(FCanvas& Painter, float X, float Y, float Height, float Fraction, float Position)
{
	using namespace RPGPanelSkinPrivate;
	const int32 Track = Snap(Height);
	const int32 Thumb = FMath::Clamp(Snap(Height * Fraction), FMath::Min(16, Track), Track);
	const int32 Top = Snap(Y) + Snap((Track - Thumb) * FMath::Clamp(Position, 0.f, 1.f));
	if (!Painter.HasArt())
	{
		Painter.Rect(Snap(X), Snap(Y), 6, Track, BandColor);
		Painter.Rect(Snap(X), Top, 6, Thumb, GetToneColor(ETone::Dim));
		return;
	}
	Painter.NineSlice(TEXT("scroll_track"), Snap(X), Snap(Y), 6, Track, 2);
	Painter.NineSlice(TEXT("scroll_thumb"), Snap(X), Top, 6, Thumb, 2);
}

void RPGPanelSkin::Sign(FCanvas& Painter, ESign Which, float X, float Y, ETone Tone)
{
	using namespace RPGPanelSkinPrivate;
	static const FName Names[] = { TEXT("up"), TEXT("down"), TEXT("plus"), TEXT("becomes"), TEXT("check") };
	Painter.Sprite(Names[static_cast<int32>(Which)], Snap(X), Snap(Y), Which == ESign::Check ? FLinearColor::White : GetToneColor(Tone));
}

// --- Pictures --------------------------------------------------------------------------------------------------------

void RPGPanelSkin::ItemIcon(FCanvas& Painter, float X, float Y, const FRPGItemRow& Item, float Opacity)
{
	using namespace RPGPanelSkinPrivate;
	const FName Picture = RPGItemArt::GetSpriteName(Item);
	if (Painter.HasSprite(Picture))
	{
		Painter.Sprite(Picture, Snap(X) + 2, Snap(Y) + 2, Faded(Opacity));
	}
	else
	{
		// New items look like the others of their kind until they get their own picture.
		Painter.Kit().ItemIcon(Item, Snap(X) + 2, Snap(Y) + 2, 32, Faded(Opacity));
	}
}

void RPGPanelSkin::WandIcon(FCanvas& Painter, float X, float Y, float Size, const FRPGWandLook& Look, const FRPGSpellRow* Attack, float Opacity)
{
	using namespace RPGPanelSkinPrivate;
	const int32 Picture = Size >= LargeSize ? 80 : Size >= SlotSize ? 40 : 32;
	const int32 Inset = (Snap(Size) - Picture) / 2;
	RPGItemArt::DrawWand(Painter.Kit(), Look, Snap(X) + Inset, Snap(Y) + Inset, Picture, Faded(Opacity));
	if (Attack)
	{
		const int32 Corner = Size >= SlotSize ? 1 : -1;
		Painter.Kit().SpellIcon(*Attack, Snap(X) + Corner, Snap(Y) + Corner, 16, Faded(Opacity));
	}
}

void RPGPanelSkin::EmptyIcon(FCanvas& Painter, float X, float Y, float Size, EEmpty Which)
{
	using namespace RPGPanelSkinPrivate;
	static const FName Names[] = { TEXT("ghost_Hat"), TEXT("ghost_Robe"), TEXT("ghost_Ring"), TEXT("ghost_Wand") };
	const int32 Inset = (Snap(Size) - (Which == EEmpty::Wand ? 40 : 32)) / 2;
	Painter.Sprite(Names[static_cast<int32>(Which)], Snap(X) + Inset, Snap(Y) + Inset);
}

void RPGPanelSkin::ElementIcon(FCanvas& Painter, float X, float Y, ERPGElement Element)
{
	using namespace RPGPanelSkinPrivate;
	Painter.Sprite(FName(*(TEXT("pip_") + StaticEnum<ERPGElement>()->GetNameStringByValue(static_cast<int64>(Element)))), Snap(X), Snap(Y));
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
	using namespace RPGPanelSkinPrivate;
	Painter.Kit().KeyPlate(Key, Snap(CenterX), Snap(Y));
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
			Width = bMouse ? 11.f : 15.f;
			KeyPlate(Painter, Key, X + FMath::FloorToFloat(Width * 0.5f), Y);
		}
		else
		{
			Width = MeasureText(Key, EText::Small);
			Text(Painter, Key, X, Y + 3.f, EText::Small);
		}
		X += Width + 5.f;
		Text(Painter, Entry.What, X, Y + 3.f, EText::Small, ETone::Dim);
		X += MeasureText(Entry.What, EText::Small) + 16.f;
	}
}

// --- Text ------------------------------------------------------------------------------------------------------------

void RPGPanelSkin::Text(FCanvas& Painter, const FString& String, float X, float Y, EText Style, const FLinearColor& Color, ERPGTextAlign Align)
{
	using namespace RPGPanelSkinPrivate;
	if (Style == EText::Small)
	{
		Painter.SmallText(String, Snap(X), Snap(Y), Color, Align);
	}
	else
	{
		Painter.Kit().Text(String, Snap(X), Snap(Y), GetFont(Style), Color, Align);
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
