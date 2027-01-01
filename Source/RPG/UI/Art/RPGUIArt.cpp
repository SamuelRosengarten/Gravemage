#include "UI/Art/RPGUIArt.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGUIArtPrivate
{
	const TCHAR* const FontNames[] = { TEXT("Text"), TEXT("Bold"), TEXT("Title"), TEXT("Gothic") };
	static_assert(UE_ARRAY_COUNT(FontNames) == static_cast<int32>(ERPGPixelFont::Count), "Every font needs its name in ui_atlas.json");

	/** Box that stands for a letter the font does not have. */
	constexpr int32 UnknownLetter = 0xFFFD;

	int32 ReadInt(const TArray<TSharedPtr<FJsonValue>>& Row, int32 Index)
	{
		return Row.IsValidIndex(Index) && Row[Index].IsValid() ? static_cast<int32>(Row[Index]->AsNumber()) : 0;
	}

	FRPGUIArt::FSprite ReadSprite(const TArray<TSharedPtr<FJsonValue>>& Row, int32 First)
	{
		FRPGUIArt::FSprite Sprite;
		Sprite.X = ReadInt(Row, First);
		Sprite.Y = ReadInt(Row, First + 1);
		Sprite.W = ReadInt(Row, First + 2);
		Sprite.H = ReadInt(Row, First + 3);
		// Zero for most sprites, which have no more numbers.
		Sprite.OffsetX = ReadInt(Row, First + 4);
		Sprite.OffsetY = ReadInt(Row, First + 5);
		return Sprite;
	}

	/** Loads a PNG with hard pixels. Null when it is missing. */
	UTexture2D* LoadPicture(const FString& Path)
	{
		UTexture2D* Loaded = FPaths::FileExists(Path) ? FImageUtils::ImportFileAsTexture2D(Path) : nullptr;
		if (Loaded)
		{
			// Slate reads the filter while drawing. Do not call UpdateResource again: the pixels are gone after the first time.
			Loaded->Filter = TF_Nearest;
			Loaded->NeverStream = true;
		}
		return Loaded;
	}

	void ShowInBrush(FSlateBrush& Brush, UTexture2D* Texture, const FVector2f& Size)
	{
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.Tiling = ESlateBrushTileType::NoTile;
		Brush.SetImageSize(Size);
		Brush.SetResourceObject(Texture);
	}
}

const FRPGUIArt::FGlyph* FRPGUIArt::FFont::Find(TCHAR Letter) const
{
	const FGlyph* Glyph = Glyphs.Find(static_cast<int32>(Letter));
	return Glyph ? Glyph : Glyphs.Find(RPGUIArtPrivate::UnknownLetter);
}

FRPGUIArt& FRPGUIArt::Get()
{
	// Never deleted: a static with a destructor would touch the object system after it is gone.
	static FRPGUIArt* const Instance = new FRPGUIArt();
	return *Instance;
}

FRPGUIArt::FRPGUIArt()
{
	Load();
	FCoreDelegates::OnEnginePreExit.AddRaw(this, &FRPGUIArt::Release);
}

void FRPGUIArt::Load()
{
	const FString Folder = FPaths::ProjectContentDir() / TEXT("UI");
	UTexture2D* Loaded = LoadPlaces(Folder / TEXT("ui_atlas.json")) ? RPGUIArtPrivate::LoadPicture(Folder / TEXT("ui_atlas.png")) : nullptr;
	if (!Loaded)
	{
		UE_LOG(LogRPG, Warning, TEXT("Interface art missing or damaged in %s. Run Tools/UI/make_ui.py."), *Folder);
		Sprites.Empty();
		return;
	}
	Texture = Loaded;
	TextureSize = FVector2f(static_cast<float>(Loaded->GetSizeX()), static_cast<float>(Loaded->GetSizeY()));
	RPGUIArtPrivate::ShowInBrush(Brush, Loaded, TextureSize);
	bReady = true;
}

bool FRPGUIArt::LoadPlaces(const FString& Path)
{
	using namespace RPGUIArtPrivate;

	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *Path)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		return false;
	}

	// Name, x, y, width, height, and an offset for trimmed sprites.
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("Sprites"), Rows))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() >= 5)
		{
			Sprites.Add(FName(*(*Row)[0]->AsString()), ReadSprite(*Row, 1));
		}
	}

	// Name, usual element, and the two halves of its name.
	const TArray<TSharedPtr<FJsonValue>>* Wands = nullptr;
	if (Root->TryGetArrayField(TEXT("Wands"), Wands))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Wands)
		{
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 4)
			{
				FWandDesign Design;
				Design.Name = FName(*(*Row)[0]->AsString());
				const int64 Element = StaticEnum<ERPGElement>()->GetValueByNameString((*Row)[1]->AsString());
				Design.Element = Element == INDEX_NONE ? ERPGElement::Arcane : static_cast<ERPGElement>(Element);
				Design.NameFront = (*Row)[2]->AsString();
				Design.NameBack = (*Row)[3]->AsString();
				WandDesigns.Add(MoveTemp(Design));
			}
		}
	}

	const TSharedPtr<FJsonObject>* FontTable = nullptr;
	if (!Root->TryGetObjectField(TEXT("Fonts"), FontTable))
	{
		return false;
	}
	for (int32 Index = 0; Index < static_cast<int32>(ERPGPixelFont::Count); ++Index)
	{
		const TSharedPtr<FJsonObject>* Entry = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* Glyphs = nullptr;
		if (!(*FontTable)->TryGetObjectField(FontNames[Index], Entry) || !(*Entry)->TryGetArrayField(TEXT("Glyphs"), Glyphs))
		{
			return false;
		}
		FFont& Font = Fonts[Index];
		Font.Rise = (*Entry)->GetIntegerField(TEXT("Rise"));
		Font.Left = (*Entry)->GetIntegerField(TEXT("Left"));
		Font.CapHeight = (*Entry)->GetIntegerField(TEXT("CapHeight"));
		Font.LineHeight = (*Entry)->GetIntegerField(TEXT("LineHeight"));
		// Code point, x, y, width, height, advance.
		for (const TSharedPtr<FJsonValue>& Value : *Glyphs)
		{
			const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
			if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 6)
			{
				FGlyph Glyph;
				Glyph.Sprite = ReadSprite(*Row, 1);
				Glyph.Sprite.OffsetX = 0;  // that number is the advance
				Glyph.Advance = ReadInt(*Row, 5);
				Font.Glyphs.Add(ReadInt(*Row, 0), Glyph);
			}
		}
	}
	return Sprites.Num() > 0;
}

void FRPGUIArt::Release()
{
	bReady = false;
	Sprites.Empty();
	Brush.SetResourceObject(nullptr);
	Texture = nullptr;
	UnregisterGCObject();
}

void FRPGUIArt::AddReferencedObjects(FReferenceCollector& Collector)
{
	Collector.AddReferencedObject(Texture);
}

FString FRPGUIArt::GetReferencerName() const
{
	return TEXT("FRPGUIArt");
}

FRPGHudArt& FRPGHudArt::Get(int32 PixelScale)
{
	// Never deleted, like FRPGUIArt.
	static FRPGHudArt* Instances[3] = {};
	// Whole steps only: 4K shows the pixels of 1080p as squares of two.
	const int32 Wanted = PixelScale % 3 == 0 ? 3 : PixelScale % 2 == 0 ? 2 : 1;
	FRPGHudArt*& Instance = Instances[Wanted - 1];
	if (!Instance)
	{
		Instance = new FRPGHudArt(Wanted);
	}
	return *Instance;
}

FRPGHudArt::FRPGHudArt(int32 InDetail)
	: Detail(InDetail)
{
	Load();
	FCoreDelegates::OnEnginePreExit.AddRaw(this, &FRPGHudArt::Release);
}

void FRPGHudArt::Load()
{
	using namespace RPGUIArtPrivate;

	const FString Folder = FPaths::ProjectContentDir() / TEXT("UI");
	const FString Key = FString::Printf(TEXT("x%d"), Detail);
	FString Text;
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	UTexture2D* Loaded = nullptr;
	if (FFileHelper::LoadFileToString(Text, *(Folder / TEXT("hud.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)
		&& Root.IsValid() && Root->TryGetArrayField(Key, Rows))
	{
		Loaded = LoadPicture(Folder / FString::Printf(TEXT("hud_%s.png"), *Key));
	}
	if (!Loaded)
	{
		UE_LOG(LogRPG, Warning, TEXT("HUD art missing or damaged in %s. Run Tools/UI/make_hud.py."), *Folder);
		return;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 7)
		{
			Sprites.Add(FName(*(*Row)[0]->AsString()), ReadSprite(*Row, 1));
		}
	}
	Texture = Loaded;
	TextureSize = FVector2f(static_cast<float>(Loaded->GetSizeX()), static_cast<float>(Loaded->GetSizeY()));
	ShowInBrush(Brush, Loaded, TextureSize);
	bReady = Sprites.Num() > 0;
}

void FRPGHudArt::Release()
{
	bReady = false;
	Sprites.Empty();
	Brush.SetResourceObject(nullptr);
	Texture = nullptr;
	UnregisterGCObject();
}

void FRPGHudArt::AddReferencedObjects(FReferenceCollector& Collector)
{
	Collector.AddReferencedObject(Texture);
}

FString FRPGHudArt::GetReferencerName() const
{
	return TEXT("FRPGHudArt");
}

FRPGUIPicture::FRPGUIPicture(const FString& FileName)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("UI") / FileName;
	UTexture2D* Loaded = RPGUIArtPrivate::LoadPicture(Path);
	if (!Loaded)
	{
		UE_LOG(LogRPG, Warning, TEXT("Interface picture missing: %s"), *Path);
		return;
	}
	Texture = Loaded;
	Size = FIntPoint(Loaded->GetSizeX(), Loaded->GetSizeY());
	RPGUIArtPrivate::ShowInBrush(Brush, Loaded, FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)));
	bReady = true;
}

void FRPGUIPicture::AddReferencedObjects(FReferenceCollector& Collector)
{
	Collector.AddReferencedObject(Texture);
}

FString FRPGUIPicture::GetReferencerName() const
{
	return TEXT("FRPGUIPicture");
}
