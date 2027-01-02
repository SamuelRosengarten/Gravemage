#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "Styling/SlateBrush.h"
#include "UI/Art/RPGLetters.h"
#include "UObject/GCObject.h"

class UTexture2D;

/** The name from the time when letters were pixel art. */
using ERPGPixelFont = ERPGLetters;

/**
 * The interface art: one picture with every sprite, and a list of where they are. Sprites are painted much larger than they are shown, and
 * the texture has smaller copies of itself (mipmaps), so that they are smooth on every screen.
 * Tools/UI/make_ui.py draws both files, Content/UI/ui_atlas.png and ui_atlas.json. Nothing is imported in the editor.
 * Draw with FRPGArtPainter, which uses this class. Only for the game thread.
 */
class FRPGUIArt final : public FGCObject
{
public:
	struct FSprite
	{
		/** Where it is in the picture, in its pixels. */
		int32 X = 0;
		int32 Y = 0;
		int32 PixelW = 0;
		int32 PixelH = 0;
		/** How large it is shown, in units. */
		int32 W = 0;
		int32 H = 0;
		/** Where a trimmed sprite belongs in its full picture. */
		int32 OffsetX = 0;
		int32 OffsetY = 0;

		/** The part of the texture that shows a rectangle of it, given in units. */
		FBox2f GetRegion(const FVector2f& Texture, float FromX, float FromY, float FromW, float FromH) const;
	};

	/** A weapon with a picture of its own, rendered from its model. The sprite is wand_<Name>, see Tools/UI/things.py. */
	struct FWandDesign
	{
		FName Name;
		ERPGElement Element = ERPGElement::Arcane;
		/** NameFront and NameBack of the row in Items.json. */
		FString NameFront;
		FString NameBack;
	};

	/** Loads the files on first use. */
	static FRPGUIArt& Get();

	/** False when the files are missing. FRPGArtPainter then draws plain boxes and engine text. */
	bool IsReady() const { return bReady; }

	const FSprite* Find(FName Name) const { return Sprites.Find(Name); }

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
};

/**
 * The forged parts of the HUD, sculpted in Blender and painted GetDetail() times as fine as a unit.
 * Tools/UI/make_hud.py draws Content/UI/hud.png and hud.json. Draw with FRPGArtPainter::Forged. Only for the game thread.
 */
class FRPGHudArt final : public FGCObject
{
public:
	/** Loaded the first time it is needed. */
	static FRPGHudArt& Get();

	bool IsReady() const { return bReady; }
	/** Here sizes and offsets are pixels of the picture too, GetDetail of them for each unit. */
	const FRPGUIArt::FSprite* Find(FName Name) const { return Sprites.Find(Name); }
	int32 GetDetail() const { return Detail; }
	const FSlateBrush& GetBrush() const { return Brush; }
	FVector2f GetTextureSize() const { return TextureSize; }

	// FGCObject
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override;
	virtual FString GetReferencerName() const override;

private:
	FRPGHudArt();

	void Load();
	void Release();

	TObjectPtr<UTexture2D> Texture;
	bool bReady = false;
	int32 Detail = 1;
	FSlateBrush Brush;
	FVector2f TextureSize = FVector2f(1.f, 1.f);
	TMap<FName, FRPGUIArt::FSprite> Sprites;
};

/**
 * The black altarpiece: frames, slots, buttons and signs, carved by Tools/UI/altar.py and lit in Blender. Tools/UI/make_altar.py packs them
 * into Content/UI/altar_0.png, altar_1.png, ... and altar.json, GetDetail() pixels for each unit. Draw with FRPGArtPainter::Carved and the
 * parts in RPGAltar.h. Loaded the first time it is needed. Only for the game thread.
 */
class FRPGAltarArt final : public FGCObject
{
public:
	struct FPart
	{
		/** Which of the sheets. */
		int32 Sheet = 0;
		/** In pixels. */
		FBox2f Place = FBox2f(ForceInit);
	};

	static FRPGAltarArt& Get();

	/** False when the files are missing. Everything then draws plain boxes. */
	bool IsReady() const { return bReady; }
	const FPart* Find(FName Name) const { return Parts.Find(Name); }
	/** In units. Zero when there is no such part. */
	FVector2f GetSize(FName Name) const;
	float GetDetail() const { return Detail; }
	int32 GetSheetCount() const { return Brushes.Num(); }
	/** Shows a whole sheet. Copy it and set the UV region. */
	const FSlateBrush& GetBrush(int32 Sheet) const { return Brushes[Sheet]; }
	/** Of a sheet, in pixels. */
	FVector2f GetTextureSize(int32 Sheet) const { return Sizes[Sheet]; }

	// FGCObject
	virtual void AddReferencedObjects(FReferenceCollector& Collector) override;
	virtual FString GetReferencerName() const override;

private:
	FRPGAltarArt();

	void Load();
	void Release();

	TArray<TObjectPtr<UTexture2D>> Textures;
	TArray<FSlateBrush> Brushes;
	TArray<FVector2f> Sizes;
	TMap<FName, FPart> Parts;
	float Detail = 4.f;
	bool bReady = false;
};

/** One full-screen picture from Content/UI, for menus. Loaded when it is made, dropped with its owner. */
class FRPGUIPicture final : public FGCObject
{
public:
	/** File name without folder, as "title_back.png". When there is a title_back_x4.png, that one is used, with four pixels for each unit. */
	explicit FRPGUIPicture(const FString& FileName);

	bool IsReady() const { return bReady; }
	const FSlateBrush& GetBrush() const { return Brush; }
	/** In units, whatever its pixels are. */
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
