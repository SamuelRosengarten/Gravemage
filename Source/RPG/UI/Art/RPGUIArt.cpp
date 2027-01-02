#include "UI/Art/RPGUIArt.h"

#include "Async/ParallelFor.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "TextureResource.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGUIArtPrivate
{
	int32 ReadInt(const TArray<TSharedPtr<FJsonValue>>& Row, int32 Index)
	{
		return Row.IsValidIndex(Index) && Row[Index].IsValid() ? static_cast<int32>(Row[Index]->AsNumber()) : 0;
	}

	FRPGUIArt::FSprite ReadSprite(const TArray<TSharedPtr<FJsonValue>>& Row, int32 First)
	{
		FRPGUIArt::FSprite Sprite;
		Sprite.X = ReadInt(Row, First);
		Sprite.Y = ReadInt(Row, First + 1);
		Sprite.PixelW = ReadInt(Row, First + 2);
		Sprite.PixelH = ReadInt(Row, First + 3);
		Sprite.W = ReadInt(Row, First + 4);
		Sprite.H = ReadInt(Row, First + 5);
		// Zero for most sprites, which have no more numbers.
		Sprite.OffsetX = ReadInt(Row, First + 6);
		Sprite.OffsetY = ReadInt(Row, First + 7);
		return Sprite;
	}

	/** Half as large. Colours count by how solid they are, so that edges do not get the colour of what is invisible. */
	TArray64<uint8> Halve(const TArray64<uint8>& From, int32 Width, int32 Height, int32 NewWidth, int32 NewHeight)
	{
		TArray64<uint8> To;
		To.SetNumUninitialized(static_cast<int64>(NewWidth) * NewHeight * 4);
		ParallelFor(NewHeight, [&](int32 Row)
		{
			const int64 Top = static_cast<int64>(FMath::Min(Row * 2, Height - 1)) * Width;
			const int64 Low = static_cast<int64>(FMath::Min(Row * 2 + 1, Height - 1)) * Width;
			uint8* Out = To.GetData() + static_cast<int64>(Row) * NewWidth * 4;
			for (int32 Column = 0; Column < NewWidth; ++Column, Out += 4)
			{
				const int32 Left = FMath::Min(Column * 2, Width - 1);
				const int32 Right = FMath::Min(Column * 2 + 1, Width - 1);
				const uint8* const Corners[4] = { &From[(Top + Left) * 4], &From[(Top + Right) * 4], &From[(Low + Left) * 4], &From[(Low + Right) * 4] };
				uint32 Alpha = 0;
				for (const uint8* Corner : Corners)
				{
					Alpha += Corner[3];
				}
				for (int32 Channel = 0; Channel < 3; ++Channel)
				{
					uint32 Sum = 0;
					uint32 Plain = 0;
					for (const uint8* Corner : Corners)
					{
						Sum += static_cast<uint32>(Corner[Channel]) * Corner[3];
						Plain += Corner[Channel];
					}
					Out[Channel] = static_cast<uint8>(Alpha > 0 ? (Sum + Alpha / 2) / Alpha : Plain / 4);
				}
				Out[3] = static_cast<uint8>((Alpha + 2) / 4);
			}
		});
		return To;
	}

	/** Smaller copies than this many halvings are never needed, and sprites would begin to run into each other. */
	constexpr int32 MaxMips = 5;

	/** Loads a PNG or a JPEG together with its smaller copies. Null when it is missing. */
	UTexture2D* LoadPicture(const FString& Path)
	{
		FImage Image;
		if (!FPaths::FileExists(Path) || !FImageUtils::LoadImage(*Path, Image))
		{
			return nullptr;
		}
		if (Image.SizeX <= 0 || Image.SizeY <= 0)
		{
			UE_LOG(LogRPG, Warning, TEXT("%s is damaged."), *Path);
			return nullptr;
		}
		if (Image.Format != ERawImageFormat::BGRA8)
		{
			// A grey picture has one channel. Nothing else is ever made for the interface.
			const int64 Count = static_cast<int64>(Image.SizeX) * Image.SizeY;
			if (Image.Format != ERawImageFormat::G8 || Image.RawData.Num() != Count)
			{
				UE_LOG(LogRPG, Warning, TEXT("%s has colours that the interface cannot read."), *Path);
				return nullptr;
			}
			TArray64<uint8> Wide;
			Wide.SetNumUninitialized(Count * 4);
			for (int64 Index = 0; Index < Count; ++Index)
			{
				const uint8 Grey = Image.RawData[Index];
				Wide[Index * 4] = Wide[Index * 4 + 1] = Wide[Index * 4 + 2] = Grey;
				Wide[Index * 4 + 3] = 255;
			}
			Image.RawData = MoveTemp(Wide);
		}
		UTexture2D* const Made = UTexture2D::CreateTransient(Image.SizeX, Image.SizeY, PF_B8G8R8A8, NAME_None, TConstArrayView64<uint8>(Image.RawData));
		if (!Made)
		{
			return nullptr;
		}
		TArray64<uint8> Pixels = MoveTemp(Image.RawData);
		int32 Width = Image.SizeX;
		int32 Height = Image.SizeY;
		for (int32 Level = 1; Level < MaxMips && Width > 1 && Height > 1; ++Level)
		{
			const int32 NewWidth = Width / 2;
			const int32 NewHeight = Height / 2;
			Pixels = Halve(Pixels, Width, Height, NewWidth, NewHeight);
			Width = NewWidth;
			Height = NewHeight;
			FTexture2DMipMap* const Mip = new FTexture2DMipMap(Width, Height, 1);
			Made->GetPlatformData()->Mips.Add(Mip);
			Mip->BulkData.Lock(LOCK_READ_WRITE);
			FMemory::Memcpy(Mip->BulkData.Realloc(Pixels.Num()), Pixels.GetData(), Pixels.Num());
			Mip->BulkData.Unlock();
		}
		// Slate reads the filter while drawing.
		Made->Filter = TF_Trilinear;
		Made->LODGroup = TEXTUREGROUP_UI;
		Made->SRGB = true;
		Made->NeverStream = true;
		Made->UpdateResource();
		return Made;
	}

	void ShowInBrush(FSlateBrush& Brush, UTexture2D* Texture, const FVector2f& Size)
	{
		Brush.DrawAs = ESlateBrushDrawType::Image;
		Brush.Tiling = ESlateBrushTileType::NoTile;
		Brush.SetImageSize(Size);
		Brush.SetResourceObject(Texture);
	}
}

FBox2f FRPGUIArt::FSprite::GetRegion(const FVector2f& Texture, float FromX, float FromY, float FromW, float FromH) const
{
	const FVector2f Fine(static_cast<float>(PixelW) / FMath::Max(1, W), static_cast<float>(PixelH) / FMath::Max(1, H));
	const FVector2f Corner(X + FromX * Fine.X, Y + FromY * Fine.Y);
	return FBox2f(Corner / Texture, (Corner + FVector2f(FromW, FromH) * Fine) / Texture);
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

	// Name, x, y, width and height in pixels, width and height in units, and an offset for trimmed sprites.
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("Sprites"), Rows))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() >= 7)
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

FRPGHudArt& FRPGHudArt::Get()
{
	// Never deleted, like FRPGUIArt.
	static FRPGHudArt* const Instance = new FRPGHudArt();
	return *Instance;
}

FRPGHudArt::FRPGHudArt()
{
	Load();
	FCoreDelegates::OnEnginePreExit.AddRaw(this, &FRPGHudArt::Release);
}

void FRPGHudArt::Load()
{
	using namespace RPGUIArtPrivate;

	const FString Folder = FPaths::ProjectContentDir() / TEXT("UI");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	UTexture2D* Loaded = nullptr;
	if (FFileHelper::LoadFileToString(Text, *(Folder / TEXT("hud.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)
		&& Root.IsValid() && Root->TryGetNumberField(TEXT("Detail"), Detail) && Detail > 0 && Root->TryGetArrayField(TEXT("Sprites"), Rows))
	{
		Loaded = LoadPicture(Folder / TEXT("hud.png"));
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
			// Name, x, y, width, height and the offset, all in pixels.
			FRPGUIArt::FSprite Sprite;
			Sprite.X = ReadInt(*Row, 1);
			Sprite.Y = ReadInt(*Row, 2);
			Sprite.W = Sprite.PixelW = ReadInt(*Row, 3);
			Sprite.H = Sprite.PixelH = ReadInt(*Row, 4);
			Sprite.OffsetX = ReadInt(*Row, 5);
			Sprite.OffsetY = ReadInt(*Row, 6);
			Sprites.Add(FName(*(*Row)[0]->AsString()), Sprite);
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

FRPGAltarArt& FRPGAltarArt::Get()
{
	// Never deleted, like FRPGUIArt.
	static FRPGAltarArt* const Instance = new FRPGAltarArt();
	return *Instance;
}

FRPGAltarArt::FRPGAltarArt()
{
	Load();
	FCoreDelegates::OnEnginePreExit.AddRaw(this, &FRPGAltarArt::Release);
}

void FRPGAltarArt::Load()
{
	using namespace RPGUIArtPrivate;

	const FString Folder = FPaths::ProjectContentDir() / TEXT("UI");
	FString Text;
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	int32 SheetCount = 0;
	double Fine = 0.0;
	const bool bRead = FFileHelper::LoadFileToString(Text, *(Folder / TEXT("altar.json"))) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root)
		&& Root.IsValid() && Root->TryGetNumberField(TEXT("Detail"), Fine) && Fine > 0.0 && Root->TryGetNumberField(TEXT("Sheets"), SheetCount) && Root->TryGetArrayField(TEXT("Sprites"), Rows);
	for (int32 Index = 0; bRead && Index < SheetCount; ++Index)
	{
		UTexture2D* const Loaded = LoadPicture(Folder / FString::Printf(TEXT("altar_%d.png"), Index));
		if (!Loaded)
		{
			break;
		}
		Textures.Add(Loaded);
		Sizes.Add(FVector2f(static_cast<float>(Loaded->GetSizeX()), static_cast<float>(Loaded->GetSizeY())));
		ShowInBrush(Brushes.AddDefaulted_GetRef(), Loaded, Sizes.Last());
	}
	if (!bRead || Textures.Num() != SheetCount || SheetCount == 0)
	{
		UE_LOG(LogRPG, Warning, TEXT("The altarpiece is missing or damaged in %s. Run Tools/UI/make_altar.py."), *Folder);
		return;
	}
	Detail = static_cast<float>(Fine);
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 6 && Brushes.IsValidIndex(ReadInt(*Row, 1)))
		{
			// Name, sheet, x, y, width and height, all in pixels.
			FPart Part;
			Part.Sheet = ReadInt(*Row, 1);
			const FVector2f Corner(static_cast<float>(ReadInt(*Row, 2)), static_cast<float>(ReadInt(*Row, 3)));
			Part.Place = FBox2f(Corner, Corner + FVector2f(static_cast<float>(ReadInt(*Row, 4)), static_cast<float>(ReadInt(*Row, 5))));
			Parts.Add(FName(*(*Row)[0]->AsString()), Part);
		}
	}
	bReady = Parts.Num() > 0;
}

void FRPGAltarArt::Release()
{
	bReady = false;
	Parts.Empty();
	for (FSlateBrush& Brush : Brushes)
	{
		Brush.SetResourceObject(nullptr);
	}
	Textures.Empty();
	UnregisterGCObject();
}

FVector2f FRPGAltarArt::GetSize(FName Name) const
{
	const FPart* Found = Parts.Find(Name);
	return Found ? Found->Place.GetSize() / Detail : FVector2f::ZeroVector;
}

void FRPGAltarArt::AddReferencedObjects(FReferenceCollector& Collector)
{
	Collector.AddReferencedObjects(Textures);
}

FString FRPGAltarArt::GetReferencerName() const
{
	return TEXT("FRPGAltarArt");
}

FRPGUIPicture::FRPGUIPicture(const FString& FileName)
{
	constexpr int32 Fine = 4;
	const FString Path = FPaths::ProjectContentDir() / TEXT("UI") / FileName;
	UTexture2D* Loaded = FPaths::GetExtension(Path) == TEXT("png") ? RPGUIArtPrivate::LoadPicture(FPaths::GetBaseFilename(Path, false) + TEXT("_x4.png")) : nullptr;
	const int32 PixelsPerUnit = Loaded ? Fine : 1;
	if (!Loaded)
	{
		Loaded = RPGUIArtPrivate::LoadPicture(Path);
	}
	if (!Loaded)
	{
		UE_LOG(LogRPG, Warning, TEXT("Interface picture missing: %s"), *Path);
		return;
	}
	Texture = Loaded;
	Size = FIntPoint(Loaded->GetSizeX(), Loaded->GetSizeY()) / PixelsPerUnit;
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
