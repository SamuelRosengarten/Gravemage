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
 * Everything is measured in units. The screen is always 540 of them high, whatever its resolution, so that one is 2 pixels at 1080p, 2.67
 * at 1440p and 4 at 4K, and 16:9 is 960 wide. Never narrower than 640: check that a window fits 640 by 350.
 * Sprites are painted much finer than that and scaled down smoothly, and nothing has to lie on whole units.
 * Letters, see RPGLetters.h: Text and Bold have capitals of 8 with lines of 14, Title has 16 with lines of 28, and Gothic 46, only for the
 * name of the game. Y is the top of the capitals.
 *
 * Sprites come from one texture, so later calls cover earlier ones. Letters and the forged parts of the HUD are other textures: each
 * change between them opens a new Slate layer by itself. Drawing with other brushes in between needs a layer of its own: use
 * GetLayer() + 1 and a new painter after it.
 * New sprites are drawn in Tools/UI (ornaments.py, fine.py) and appear under their name after make_ui.py.
 */

/** A rectangle in units. */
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

/** Where a full-screen picture ended up: the position of its corner, and how many units one of its own is. */
struct FRPGPicturePlace
{
	FIntPoint Origin = FIntPoint(0, 0);
	int32 Step = 1;

	FIntPoint At(int32 X, int32 Y) const { return FIntPoint(Origin.X + X * Step, Origin.Y + Y * Step); }
};

/** What to show of a forged sprite, in units of its full picture. */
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
	/** Names of windows, in the black letter. */
	const FLinearColor Title(FColor(236, 212, 164));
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
	/** A Zoom of 0.8 paints everything at four fifths of its size, with a screen that has more units. Keep the letters with RPGLetters::FKeepScale. */
	FRPGArtPainter(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer, float Zoom = 1.f);

	/** Screen pixels per unit. */
	static float GetPixelScale(const FVector2f& DeviceSize);
	/** Size of a widget in units, the same as GetSize() while it is painted. */
	static FIntPoint GetArtSize(const FGeometry& WidgetGeometry);
	/** From a screen position, as in a pointer event, to units of the widget. */
	static FIntPoint ToArt(const FGeometry& WidgetGeometry, const FVector2f& ScreenPosition);

	/** Of the widget, in units. */
	FIntPoint GetSize() const { return Size; }
	/** Highest layer used so far, for the return value of OnPaint. */
	int32 GetLayer() const { return Layer + (Last == EDrawn::Letters ? RPGLetters::Layers - 1 : 0); }
	/** Multiplies the alpha of everything drawn after this. */
	void SetOpacity(float InOpacity) { Opacity = FMath::Clamp(InOpacity, 0.f, 1.f); }

	// --- Parts ---------------------------------------------------------------------------------------------------

	void Rect(float X, float Y, float Width, float Height, const FLinearColor& Color);
	bool HasSprite(FName Name) const;
	/** Zero when there is no such sprite. */
	FIntPoint GetSpriteSize(FName Name) const;
	/** X and Y are the top left corner. Unknown names draw nothing. */
	void Sprite(FName Name, float X, float Y, const FLinearColor& Tint = FLinearColor::White);
	void SpriteScaled(FName Name, float X, float Y, float Scale, const FLinearColor& Tint = FLinearColor::White);
	void SpriteCentered(FName Name, float CenterX, float CenterY, const FLinearColor& Tint = FLinearColor::White);
	/**
	 * Fills the whole widget with a picture, cut where it does not fit. Focus is the part that stays, from 0 to 1. Shift slides
	 * it by units, as far as it is larger than the screen.
	 */
	FRPGPicturePlace Picture(const FRPGUIPicture& Source, const FVector2f& Focus = FVector2f(0.5f, 0.5f), const FIntPoint& Shift = FIntPoint(0, 0));
	/** Any size. */
	void SpriteStretched(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White, bool bMirrored = false);
	/** A piece of a sprite at its own size. */
	void SpritePart(FName Name, float X, float Y, float FromX, float FromY, float Width, float Height, const FLinearColor& Tint = FLinearColor::White);
	/** Repeats a sprite over an area. */
	void Tile(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White);
	/** Corners keep their size, sides and middle are stretched. The middle is only filled when bMiddle is set. */
	void NineSlice(FName Name, const FRPGArtRect& Area, int32 Border, bool bMiddle = true, const FLinearColor& Tint = FLinearColor::White);
	/** Left cap, stretched middle, right cap, at the sprite's own height. */
	void ThreeSlice(FName Name, float X, float Y, float Width, int32 Cap);

	// --- Forged parts, from FRPGHudArt ---------------------------------------------------------------------------

	bool HasForged() const;
	void Forged(FName Name, float X, float Y, const FLinearColor& Tint = FLinearColor::White, const FRPGForgedCut& Cut = FRPGForgedCut(), float Scale = 1.f);
	/** <Name>_0 to <Name>_<Count - 1>, each blending into the next one. Rate is pictures per second. */
	void ForgedLoop(FName Name, float X, float Y, float Time, float Rate, const FLinearColor& Tint = FLinearColor::White,
		const FRPGForgedCut& Cut = FRPGForgedCut(), int32 Count = 8, float Scale = 1.f);

	// --- The altarpiece, from FRPGAltarArt. Whole frames, slots and buttons are in RPGAltar.h ------------------------

	bool HasCarved() const { return AltarArt.IsReady(); }
	/** X and Y are the top left corner. Scale 1 is the size it was carved for. Unknown names draw nothing. */
	void Carved(FName Name, float X, float Y, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);
	void CarvedCentered(FName Name, float CenterX, float CenterY, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);
	/** The part of it between two corners, given in its own units, in any size. */
	void CarvedPart(FName Name, const FBox2f& From, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White);
	/** Corners keep their shape and are Border * Scale large, the rest is stretched. */
	void CarvedNine(FName Name, float X, float Y, float Width, float Height, float Border, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);
	/** Turned around its middle, in radians, clockwise. */
	void CarvedTurned(FName Name, float CenterX, float CenterY, float Angle, float Scale = 1.f, const FLinearColor& Tint = FLinearColor::White);
	/** A soft light. It lies over what is there, so keep Strength low. */
	void Light(float CenterX, float CenterY, float Radius, const FLinearColor& Color, float Strength);
	void Line(const FVector2f& From, const FVector2f& To, const FLinearColor& Color, float Thickness = 1.f);
	/** Another picture in any size. From is a part of it in shares, from 0 to 1. */
	void Sheet(const FRPGUIPicture& Source, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White,
		const FBox2f& From = FBox2f(FVector2f(0.f, 0.f), FVector2f(1.f, 1.f)));
	/** A picture of the panel atlas, as parts of weapons and what blows say to each other, in any size. False when there is none of this name. */
	bool Painted(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint = FLinearColor::White);
	/** A mesh with a picture on it. Places in units, Shares from 0 to 1, three of Order for each triangle. */
	void Mesh(const FRPGUIPicture& Source, TConstArrayView<FVector2f> Places, TConstArrayView<FVector2f> Shares, TConstArrayView<FLinearColor> Colors, TArray<uint32>&& Order);

	/**
	 * From now on everything is measured in a field of this size in the middle of the widget, smaller units included when it does not fit.
	 * GetSize is then the field. For the mouse use RPGAltar::ToField.
	 */
	void Center(int32 Width, int32 Height);

	/** The potions and the feed show the colour of this. */
	void SetResource(ERPGResource InResource) { Resource = InResource; }

	// --- Letters -------------------------------------------------------------------------------------------------

	/** X is the left edge, the centre or the right edge, depending on Align. Y is the top of the capitals. */
	void Text(const FString& String, float X, float Y, ERPGPixelFont Font = ERPGPixelFont::Text, const FLinearColor& Color = RPGArtColor::Cream,
		ERPGTextAlign Align = ERPGTextAlign::Left, int32 Scale = 1);
	/** Without the dark edge, for parchment. */
	void Ink(const FString& String, float X, float Y, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left);
	/** Wrapped lines of ink. Returns the Y below them. */
	float InkParagraph(const FString& String, float X, float Y, int32 MaxWidth, ERPGPixelFont Font, const FLinearColor& Color, ERPGTextAlign Align = ERPGTextAlign::Left);
	static int32 MeasureText(const FString& String, ERPGPixelFont Font = ERPGPixelFont::Text, int32 Scale = 1);
	static int32 GetLineHeight(ERPGPixelFont Font);
	static TArray<FString> WrapText(const FString& String, int32 MaxWidth, ERPGPixelFont Font = ERPGPixelFont::Text);
	/** Wrapped lines, one below the other. Returns the height. */
	int32 Paragraph(const FString& String, float X, float Y, int32 MaxWidth, const FLinearColor& Color = RPGArtColor::Cream,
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
	void KeyPlate(const FString& Key, float CenterX, float Y);

	// --- Items and spells ----------------------------------------------------------------------------------------

	static constexpr int32 CellSize = 36;
	static constexpr int32 SlotSize = 42;

	/** Square of 36 for grids. */
	void Cell(int32 X, int32 Y, ERPGCellState State = ERPGCellState::Normal);
	/** A cell with an item in it: glow and rim of its rarity, picture, and the count when it is above 1. */
	void ItemCell(int32 X, int32 Y, const FRPGItemRow& Row, int32 Count, ERPGCellState State = ERPGCellState::Normal);
	/** Any size. Weapons are drawn by RPGWandArt. */
	void ItemIcon(const FRPGItemRow& Row, float X, float Y, float IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** A round emblem of any size. Fused spells show their first two different ingredients. */
	void SpellIcon(const FRPGSpellRow& Row, float X, float Y, float IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** Two spells in one picture, half of each. For previews of a fusion. */
	void MergedSpellIcon(const FRPGSpellRow& First, const FRPGSpellRow& Second, float X, float Y, float IconSize, const FLinearColor& Tint = FLinearColor::White);
	/** A shade over a picture that runs out upwards. Remaining goes from 1 to 0. */
	void CooldownSweep(float X, float Y, float Remaining, float PictureSize = 32.f);

private:
	enum class EDrawn : uint8
	{
		Nothing,
		Sprites,
		Forged,
		Letters,
		Carved,
		Painted,
		Other
	};

	/** Another texture, or letters, need a layer of their own. */
	void Begin(EDrawn What, int32 Which = 0);
	/** A part of an altar sheet, in its pixels. */
	void CarvedQuad(const FRPGAltarArt::FPart& Part, const FBox2f& Pixels, float X, float Y, float Width, float Height, const FLinearColor& Tint);
	/** Draws a rectangle of a sprite, given in its units. */
	void Quad(const FRPGUIArt::FSprite& From, float FromX, float FromY, float FromW, float FromH, float X, float Y, float Width, float Height, const FLinearColor& Tint);
	void SplitIcon(FName First, FName Second, float X, float Y, float IconSize, const FLinearColor& Tint);

	FSlateWindowElementList& Elements;
	const FRPGUIArt& Art;
	const FRPGHudArt& HudArt;
	const FRPGAltarArt& AltarArt;
	/** A copy of the art's brush. Its UV region changes with every sprite. */
	FSlateBrush Brush;
	FSlateBrush HudBrush;
	FSlateBrush AltarBrush;
	FSlateBrush PartBrush;
	FGeometry Geometry;
	FIntPoint Size;
	int32 Layer;
	EDrawn Last = EDrawn::Nothing;
	int32 LastSheet = 0;
	ERPGResource Resource = ERPGResource::Mana;
	float Opacity = 1.f;
};
