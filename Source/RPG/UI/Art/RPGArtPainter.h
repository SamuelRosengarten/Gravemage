#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Layout/Geometry.h"
#include "Styling/SlateBrush.h"
#include "UI/Art/RPGUIArt.h"
#include "UI/RPGUIPaint.h"

class FSlateWindowElementList;

/**
 * THE INTERFACE KIT. Every window of the game draws with FRPGArtPainter, inside OnPaint of a leaf widget:
 *
 *     FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
 *     const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, MouseEvent.GetScreenSpacePosition());   // in the mouse handlers
 *     const FRPGArtRect Window = FRPGArtRect::Centered(Painter.GetSize(), 400, 260);
 *     const FRPGArtRect Page = Painter.Window(Window, TEXT("Wandcraft"));      // frame, title plate, returns the free room
 *     Painter.Button(Merge, TEXT("Merge"), FRPGArtPainter::GetButtonState(Merge, Mouse, bMouseDown, bCanMerge));
 *     Painter.ItemCell(Page.X, Page.Y, Row, Count, ERPGCellState::Hover);       // 36 by 36, with the glow of the rarity
 *     Painter.Tooltip(FRPGArtPainter::PlaceTooltip(Painter.GetSize(), Mouse, 150, 90));  // last, over everything
 *     return Painter.GetLayer();
 *
 * The vessels, bars and seals of the HUD are in RPGHudPaint.h.
 * Wands, their slots, tooltips and the crafting table are in RPGWandArt.h. Full-screen menus are in SRPGMenuScreens.h.
 *
 * Units are art pixels, always whole numbers. One is 2 screen pixels at 1080p, 3 at 1440p and 4 at 4K, so the art stays
 * crisp and the screen is about 960 by 540 of them. Never smaller than 640 by 360: check that a window fits 640 by 350.
 * Letters: Text and Bold are 8 high with lines of 14, Title is 16 with lines of 28, Gothic is 46 and only for the name of
 * the game. Y is the top of the capitals.
 *
 * Everything comes from one texture, so later calls cover earlier ones and the Slate layer stays the same. Drawing with
 * other brushes in between needs a layer of its own: use GetLayer() + 1 and a new painter after it.
 * New sprites are drawn in Tools/UI (frames.py, icons.py) and appear under their name after make_ui.py.
 */

/** A rectangle in art pixels. */
struct FRPGArtRect
{
	int32 X = 0;
	int32 Y = 0;
	int32 W = 0;
	int32 H = 0;

	static FRPGArtRect Centered(const FIntPoint& Screen, int32 Width, int32 Height)
	{
		return { (Screen.X - Width) / 2, (Screen.Y - Height) / 2, Width, Height };
	}

	bool Contains(const FIntPoint& Point) const { return Point.X >= X && Point.Y >= Y && Point.X < X + W && Point.Y < Y + H; }
	FRPGArtRect Inset(int32 Amount) const { return { X + Amount, Y + Amount, W - Amount * 2, H - Amount * 2 }; }
	int32 Right() const { return X + W; }
	int32 Bottom() const { return Y + H; }
	int32 CenterX() const { return X + W / 2; }
};

/** Where a full-screen picture ended up: the screen position of its corner, and how large its pixels are. */
struct FRPGPicturePlace
{
	FIntPoint Origin = FIntPoint(0, 0);
	int32 Step = 1;

	FIntPoint At(int32 X, int32 Y) const { return FIntPoint(Origin.X + X * Step, Origin.Y + Y * Step); }
};

/** What to show of a forged sprite, in art pixels of its full picture. */
struct FRPGForgedCut
{
	float Left = 0.f;
	float Right = 10000.f;
	float Top = 0.f;
	float Bottom = 10000.f;

	static FRPGForgedCut Across(float From, float To) { return { From, To, 0.f, 10000.f }; }
	static FRPGForgedCut Down(float From, float To) { return { 0.f, 10000.f, From, To }; }
};

enum class ERPGButtonState : uint8
{
	Normal,
	Hover,
	Pressed,
	Disabled
};

enum class ERPGCellState : uint8
{
	Normal,
	Hover,
	Selected
};

/** Colours that go with the art. Multiply letters and white sprites with them. */
namespace RPGArtColor
{
	const FLinearColor White(FColor(255, 255, 255));
	const FLinearColor Cream(FColor(255, 241, 208));
	/** Explanations and anything less important. */
	const FLinearColor Muted(FColor(178, 164, 148));
	const FLinearColor Disabled(FColor(116, 104, 104));
	const FLinearColor Gold(FColor(255, 205, 92));
	const FLinearColor Key(FColor(236, 210, 150));
	const FLinearColor Red(FColor(255, 92, 72));
	const FLinearColor Green(FColor(150, 226, 96));
	const FLinearColor Blue(FColor(120, 186, 255));
	const FLinearColor Frost(FColor(168, 232, 240));
	/** Trail of lost health. */
	const FLinearColor Trail(FColor(246, 214, 160));
	const FLinearColor Shadow(FColor(8, 5, 12));

	FLinearColor Rarity(ERPGRarity Value);
}

class FRPGArtPainter
{
public:
	FRPGArtPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer);

	/** Screen pixels per art pixel. */
	static int32 GetPixelScale(const FVector2f& DeviceSize);
	/** Size of a widget in art pixels, the same as GetSize() while it is painted. */
	static FIntPoint GetArtSize(const FGeometry& WidgetGeometry);
	/** From a screen position, as in a pointer event, to art pixels of the widget. */
	static FIntPoint ToArt(const FGeometry& WidgetGeometry, const FVector2f& ScreenPosition);

	/** Of the widget, in art pixels. */
	FIntPoint GetSize() const { return Size; }
	/** Highest layer used so far, for the return value of OnPaint. */
	int32 GetLayer() const { return Layer; }
	/** Multiplies the alpha of everything drawn after this. */
	void SetOpacity(float InOpacity) { Opacity = FMath::Clamp(InOpacity, 0.f, 1.f); }

	// --- Parts ---------------------------------------------------------------------------------------------------

	void Rect(int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Color);
	bool HasSprite(FName Name) const;
	/** Zero when there is no such sprite. */
	FIntPoint GetSpriteSize(FName Name) const;
	/** X and Y are the top left corner. Unknown names draw nothing. */
	void Sprite(FName Name, int32 X, int32 Y, const FLinearColor& Tint = FLinearColor::White);
	/** Every pixel becomes a square of Scale. */
	void SpriteScaled(FName Name, int32 X, int32 Y, int32 Scale, const FLinearColor& Tint = FLinearColor::White);
	void SpriteCentered(FName Name, int32 CenterX, int32 CenterY, const FLinearColor& Tint = FLinearColor::White);
	/**
	 * Fills the whole widget with a picture, cut where it does not fit. Focus is the part that stays, from 0 to 1. Shift slides
	 * it by art pixels, as far as it is larger than the screen.
	 */
	FRPGPicturePlace Picture(const FRPGUIPicture& Source, const FVector2f& Focus = FVector2f(0.5f, 0.5f), const FIntPoint& Shift = FIntPoint(0, 0));
	/** Any size. Only whole multiples keep the pixels square. */
	void SpriteStretched(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint = FLinearColor::White);
	/** A piece of a sprite at its own size. */
	void SpritePart(FName Name, int32 X, int32 Y, int32 FromX, int32 FromY, int32 Width, int32 Height, const FLinearColor& Tint = FLinearColor::White);
	/** Repeats a sprite over an area. */
	void Tile(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint = FLinearColor::White);
	/** Corners keep their size, sides repeat, the middle is filled when bMiddle is set. */
	void NineSlice(FName Name, const FRPGArtRect& Area, int32 Border, bool bMiddle = true, const FLinearColor& Tint = FLinearColor::White);
	/** Left cap, repeated middle, right cap, at the sprite's own height. */
	void ThreeSlice(FName Name, int32 X, int32 Y, int32 Width, int32 Cap);

	// --- Forged parts, from FRPGHudArt. Finer than the rest, so that places may lie between art pixels. ----------------

	bool HasForged() const;
	void Forged(FName Name, float X, float Y, const FLinearColor& Tint = FLinearColor::White, const FRPGForgedCut& Cut = FRPGForgedCut());
	/** <Name>_0 to <Name>_<Count - 1>, each blending into the next one. Rate is pictures per second. */
	void ForgedLoop(FName Name, float X, float Y, float Time, float Rate, const FLinearColor& Tint = FLinearColor::White,
		const FRPGForgedCut& Cut = FRPGForgedCut(), int32 Count = 8);

	/** The potions and the feed show the colour of this. */
	void SetResource(ERPGResource InResource) { Resource = InResource; }

	// --- Letters -------------------------------------------------------------------------------------------------

	/** X is the left edge, the centre or the right edge, depending on Align. Y is the top of the capitals. */
	void Text(const FString& String, int32 X, int32 Y, ERPGPixelFont Font = ERPGPixelFont::Text, const FLinearColor& Color = RPGArtColor::Cream,
		ERPGTextAlign Align = ERPGTextAlign::Left, int32 Scale = 1);
	static int32 MeasureText(const FString& String, ERPGPixelFont Font = ERPGPixelFont::Text, int32 Scale = 1);
	static int32 GetLineHeight(ERPGPixelFont Font);
	static TArray<FString> WrapText(const FString& String, int32 MaxWidth, ERPGPixelFont Font = ERPGPixelFont::Text);
	/** Wrapped lines, one below the other. Returns the height. */
	int32 Paragraph(const FString& String, int32 X, int32 Y, int32 MaxWidth, const FLinearColor& Color = RPGArtColor::Cream,
		ERPGPixelFont Font = ERPGPixelFont::Text, ERPGTextAlign Align = ERPGTextAlign::Left);

	// --- Windows -------------------------------------------------------------------------------------------------

	/** Dark page in an ornate gold frame. At least 32 by 32. */
	void Panel(const FRPGArtRect& Area);
	/** A panel with its name on a plate that hangs over the upper edge by 11. Returns the free room inside. */
	FRPGArtRect Window(const FRPGArtRect& Area, const FString& Title);
	/** A plate with a name, centred. 27 high. */
	void TitlePlate(int32 CenterX, int32 Y, const FString& Title);
	/** Nearly opaque box for explanations. Leave 9 free on each side. */
	void Tooltip(const FRPGArtRect& Area);
	/** Next to the mouse, but always on the screen. */
	static FRPGArtRect PlaceTooltip(const FIntPoint& Screen, const FIntPoint& Mouse, int32 Width, int32 Height);
	/** Thin line with a stud in the middle. */
	void Divider(int32 CenterX, int32 Y);
	/** Long ornamental line with a ruby, 215 by 19. */
	void Flourish(int32 CenterX, int32 Y);

	static ERPGButtonState GetButtonState(const FRPGArtRect& Area, const FIntPoint& Mouse, bool bMouseDown, bool bEnabled = true);
	/** At least 20 high. The label sits lower while the button is pressed. */
	void Button(const FRPGArtRect& Area, const FString& Label, ERPGButtonState State);
	/** 20 high looks best. Put the page directly below, 1 pixel up, so that the active tab opens into it. */
	void Tab(const FRPGArtRect& Area, const FString& Label, bool bActive, bool bHover = false);
	/** 13 by 13. */
	void Checkbox(int32 X, int32 Y, bool bChecked);
	/** 10 wide. Fraction is how much of the content is visible, Position goes from 0 to 1. */
	void ScrollBar(int32 X, int32 Y, int32 Height, float Fraction, float Position);
	/** The thumb of the same scroll bar, for dragging. */
	static FRPGArtRect GetScrollThumb(int32 X, int32 Y, int32 Height, float Fraction, float Position);
	/** 13 high with its knob. Fraction goes from 0 to 1. */
	void Slider(int32 X, int32 Y, int32 Width, float Fraction, bool bActive);
	/**
	 * The name of a key on a small plate, 15 by 14 or wider. LMB, RMB and Mouse give a picture of the mouse. Pad and the name of
	 * a gamepad button (PadA, PadB, PadX, PadY, PadLB, PadRB, PadLT, PadRT, PadLS, PadRS, PadMenu) give that button.
	 */
	static int32 MeasureKey(const FString& Key);
	void KeyPlate(const FString& Key, int32 CenterX, int32 Y);

	// --- Items and spells ----------------------------------------------------------------------------------------

	static constexpr int32 CellSize = 36;
	static constexpr int32 SlotSize = 42;

	/** Square of 36 for grids. */
	void Cell(int32 X, int32 Y, ERPGCellState State = ERPGCellState::Normal);
	/** A cell with an item in it: glow and rim of its rarity, picture, and the count when it is above 1. */
	void ItemCell(int32 X, int32 Y, const FRPGItemRow& Row, int32 Count, ERPGCellState State = ERPGCellState::Normal);
	/** 16 or 32 pixels. Wands are drawn by RPGWandArt and can have any size. */
	void ItemIcon(const FRPGItemRow& Row, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** 16 as a round emblem, or 32 or 48 pixels. Fused spells show their first two different ingredients. */
	void SpellIcon(const FRPGSpellRow& Row, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** Two spells in one picture, split by a glowing tear. For previews of a fusion. */
	void MergedSpellIcon(const FRPGSpellRow& First, const FRPGSpellRow& Second, int32 X, int32 Y, int32 IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** Clock sweep over a picture of 32 or 40. Remaining goes from 1 to 0. */
	void CooldownSweep(int32 X, int32 Y, float Remaining, int32 PictureSize = 32);
	/** Ornate frame of 42 around a picture of 32 that starts at 5. Names: slot_a, slot_b, slot_c, slot_cooling, slot_locked. */
	void SlotFrame(FName Name, int32 X, int32 Y);
	/** The bright frame with its glow. */
	void SlotSelected(int32 X, int32 Y);

private:
	/** Draws a rectangle of the texture. */
	void Quad(int32 FromX, int32 FromY, int32 FromW, int32 FromH, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint);
	void TileQuad(int32 FromX, int32 FromY, int32 FromW, int32 FromH, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint);
	void SplitIcon(FName First, FName Second, int32 X, int32 Y, const FLinearColor& Tint);

	FSlateWindowElementList& Elements;
	const FRPGUIArt& Art;
	const FRPGHudArt& HudArt;
	/** A copy of the art's brush. Its UV region changes with every sprite. */
	FSlateBrush Brush;
	FSlateBrush HudBrush;
	FGeometry Geometry;
	FIntPoint Size;
	int32 Layer;
	/** Pixels of the screen per art pixel. */
	int32 ScreenScale = 1;
	/** The last thing drawn came from HudArt. Another texture needs a layer of its own. */
	bool bForged = false;
	ERPGResource Resource = ERPGResource::Mana;
	float Opacity = 1.f;
};
