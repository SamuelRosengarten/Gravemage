#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "Styling/SlateBrush.h"
#include "UObject/GCObject.h"

class UTexture2D;

enum class ERPGPixelFont : uint8
{
	/** Capitals of 8 pixels, thin strokes. Running text and lists. */
	Text,
	/** The same size with heavy strokes. Labels, buttons and numbers. */
	Bold,
	/** Capitals of 16 pixels with a metal shine. Headings only. */
	Title,
	/** Capitals of 46 pixels in old gold. Only letters, ' and -. For the name of the game. */
	Gothic,
	Count
};

/**
 * The interface art: one picture with every sprite and letter, and a list of where they are.
 * Tools/UI/make_ui.py draws both files, Content/UI/ui_atlas.png and ui_atlas.json. Nothing is imported in the editor.
 * Draw with FRPGArtPainter, which uses this class. Only for the game thread.
 */
class FRPGUIArt final : public FGCObject
{
public:
	/** In pixels of the picture. */
	struct FSprite
	{
		int32 X = 0;
		int32 Y = 0;
		int32 W = 0;
		int32 H = 0;
		/** Where a trimmed sprite belongs in its full picture. */
		int32 OffsetX = 0;
		int32 OffsetY = 0;
	};

	/** A painted wand. Its sprites are wand_<Name>_<size> and core_<Name>_<element>_<size>, see Tools/UI/wands.py. */
	struct FWandDesign
	{
		FName Name;
		ERPGElement Element = ERPGElement::Arcane;
		/** NameFront and NameBack of the row in Items.json. */
		FString NameFront;
		FString NameBack;
	};

	struct FGlyph
	{
		FSprite Sprite;
		int32 Advance = 0;
	};

	struct FFont
	{
		/** From the top of a letter's sprite down to the top of the capitals. */
		int32 Rise = 0;
		/** From the left of a letter's sprite to the pen. */
		int32 Left = 1;
		int32 CapHeight = 8;
		int32 LineHeight = 14;
		/** By code point. */
		TMap<int32, FGlyph> Glyphs;

		/** Never null for a loaded font: unknown letters give a box. */
		const FGlyph* Find(TCHAR Letter) const;
	};

	/** Loads the files on first use. */
	static FRPGUIArt& Get();

	/** False when the files are missing. FRPGArtPainter then draws plain boxes and engine text. */
	bool IsReady() const { return bReady; }

	const FSprite* Find(FName Name) const { return Sprites.Find(Name); }
	const FFont& GetFont(ERPGPixelFont Font) const { return Fonts[static_cast<int32>(Font)]; }

	const TArray<FWandDesign>& GetWandDesigns() const { return WandDesigns; }

	/** Shows the whole picture. Copy it and set the UV region to show one sprite. */
	const FSlateBrush& GetBrush() const { return Brush; }
	FVector2f GetTextureSize() const { return TextureSize; }

	// FGCObject
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override;
	virtual FString GetReferencerName() const override;

private:
	FRPGUIArt();

	void Load();
	bool LoadPlaces(const FString& Path);
	/** Lets go of the texture before the object system shuts down. */
	void Release();

	TObjectPtr<UTexture2D> Texture;
	bool bReady = false;
	FSlateBrush Brush;
	FVector2f TextureSize = FVector2f(1.f, 1.f);
	TMap<FName, FSprite> Sprites;
	TArray<FWandDesign> WandDesigns;
	FFont Fonts[static_cast<int32>(ERPGPixelFont::Count)];
};

/**
 * The forged parts of the HUD, painted once for each scale of the interface, so that they are as fine as the screen.
 * Tools/UI/make_hud.py draws Content/UI/hud_x1.png to hud_x3.png and hud.json. Draw with FRPGArtPainter::Forged. Only for the game thread.
 */
class FRPGHudArt final : public FGCObject
{
public:
	/** The art for this many screen pixels per art pixel, loaded the first time it is needed. */
	static FRPGHudArt& Get(int32 PixelScale);

	bool IsReady() const { return bReady; }
	/** Places, sizes and offsets are pixels of the picture, GetDetail of them for each art pixel. */
	const FRPGUIArt::FSprite* Find(FName Name) const { return Sprites.Find(Name); }
	int32 GetDetail() const { return Detail; }
	const FSlateBrush& GetBrush() const { return Brush; }
	FVector2f GetTextureSize() const { return TextureSize; }

	// FGCObject
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override;
	virtual FString GetReferencerName() const override;

private:
	explicit FRPGHudArt(int32 InDetail);

	void Load();
	void Release();

	TObjectPtr<UTexture2D> Texture;
	bool bReady = false;
	int32 Detail = 1;
	FSlateBrush Brush;
	FVector2f TextureSize = FVector2f(1.f, 1.f);
	TMap<FName, FRPGUIArt::FSprite> Sprites;
};

/** One full-screen picture from Content/UI, for menus. Loaded when it is made, dropped with its owner. */
class FRPGUIPicture final : public FGCObject
{
public:
	/** File name without folder, as "title_back.png". */
	explicit FRPGUIPicture(const FString& FileName);

	bool IsReady() const { return bReady; }
	const FSlateBrush& GetBrush() const { return Brush; }
	FIntPoint GetSize() const { return Size; }

	// FGCObject
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override;
	virtual FString GetReferencerName() const override;

private:
	TObjectPtr<UTexture2D> Texture;
	bool bReady = false;
	FSlateBrush Brush;
	FIntPoint Size = FIntPoint(0, 0);
};
