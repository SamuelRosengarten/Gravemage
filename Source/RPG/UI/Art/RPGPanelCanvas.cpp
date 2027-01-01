#include "UI/Art/RPGPanelCanvas.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/CoreDelegates.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGPanelCanvasPrivate
{
	/** Room in units that the larger window and the toolbar below it need. Small screens get smaller pixels instead. */
	constexpr float NeededWidth = 690.f;
	constexpr float NeededHeight = 445.f;

	/** Box that stands for a letter the font does not have. */
	constexpr int32 MissingLetter = 0xFFFD;

	int32 ReadNumber(const TArray<TSharedPtr<FJsonValue>>& Row, int32 Index)
	{
		return Row.IsValidIndex(Index) && Row[Index].IsValid() ? static_cast<int32>(Row[Index]->AsNumber()) : 0;
	}

	FRPGUIArt::FSprite ReadPlace(const TArray<TSharedPtr<FJsonValue>>& Row)
	{
		FRPGUIArt::FSprite Place;
		Place.X = ReadNumber(Row, 1);
		Place.Y = ReadNumber(Row, 2);
		Place.W = ReadNumber(Row, 3);
		Place.H = ReadNumber(Row, 4);
		return Place;
	}
}

// --- Art -------------------------------------------------------------------------------------------------------------

FRPGPanelArt& FRPGPanelArt::Get()
{
	// Never deleted: a static with a destructor would touch the object system after it is gone.
	static FRPGPanelArt* const Instance = new FRPGPanelArt();
	return *Instance;
}

FRPGPanelArt::FRPGPanelArt()
{
	if (LoadPlaces(FPaths::ProjectContentDir() / TEXT("UI") / TEXT("panel_atlas.json")))
	{
		Picture = MakeUnique<FRPGUIPicture>(FString(TEXT("panel_atlas.png")));
	}
	if (!IsReady())
	{
		UE_LOG(LogRPG, Warning, TEXT("Panel art missing or damaged. Run Tools/UI/make_panels.py."));
		Sprites.Empty();
	}
	FCoreDelegates::OnEnginePreExit.AddRaw(this, &FRPGPanelArt::Release);
}

bool FRPGPanelArt::LoadPlaces(const FString& Path)
{
	using namespace RPGPanelCanvasPrivate;

	FString Text;
	TSharedPtr<FJsonObject> Root;
	if (!FFileHelper::LoadFileToString(Text, *Path)
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		return false;
	}

	// Name, x, y, width, height.
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("Sprites"), Rows))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 5)
		{
			Sprites.Add(FName(*(*Row)[0]->AsString()), ReadPlace(*Row));
		}
	}

	const TSharedPtr<FJsonObject>* Fonts = nullptr;
	const TSharedPtr<FJsonObject>* Entry = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Glyphs = nullptr;
	if (!Root->TryGetObjectField(TEXT("Fonts"), Fonts) || !(*Fonts)->TryGetObjectField(TEXT("Small"), Entry)
		|| !(*Entry)->TryGetArrayField(TEXT("Glyphs"), Glyphs))
	{
		return false;
	}
	SmallFont.Rise = (*Entry)->GetIntegerField(TEXT("Rise"));
	SmallFont.Left = (*Entry)->GetIntegerField(TEXT("Left"));
	SmallFont.CapHeight = (*Entry)->GetIntegerField(TEXT("CapHeight"));
	SmallFont.LineHeight = (*Entry)->GetIntegerField(TEXT("LineHeight"));
	// Code point, x, y, width, height, advance.
	for (const TSharedPtr<FJsonValue>& Value : *Glyphs)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 6)
		{
			FRPGUIArt::FGlyph Glyph;
			Glyph.Sprite = ReadPlace(*Row);
			Glyph.Advance = ReadNumber(*Row, 5);
			SmallFont.Glyphs.Add(ReadNumber(*Row, 0), Glyph);
		}
	}
	return Sprites.Num() > 0 && SmallFont.Glyphs.Contains(MissingLetter);
}

void FRPGPanelArt::Release()
{
	Picture.Reset();
	Sprites.Empty();
}

// --- Canvas ----------------------------------------------------------------------------------------------------------

int32 FRPGPanelCanvas::GetPixelScale(const FGeometry& AllottedGeometry)
{
	const FVector2f DeviceSize = FVector2f(AllottedGeometry.GetLocalSize()) * FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const int32 ByWidth = FMath::FloorToInt32(DeviceSize.X / RPGPanelCanvasPrivate::NeededWidth);
	const int32 ByHeight = FMath::FloorToInt32(DeviceSize.Y / RPGPanelCanvasPrivate::NeededHeight);
	return FMath::Max(1, FMath::Min3(FRPGArtPainter::GetPixelScale(DeviceSize), ByWidth, ByHeight));
}

float FRPGPanelCanvas::GetDesignScale(const FGeometry& AllottedGeometry)
{
	return GetPixelScale(AllottedGeometry) / FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
}

FRPGPanelCanvas::FRPGPanelCanvas(FSlateWindowElementList& InElements, const FGeometry& AllottedGeometry, int32 InLayer)
	: Elements(InElements)
	, Art(FRPGPanelArt::Get())
	, Layer(InLayer)
{
	if (Art.IsReady())
	{
		Brush = Art.GetBrush();
	}
	const float Scale = GetDesignScale(AllottedGeometry);
	Size = FVector2f(AllottedGeometry.GetLocalSize()) / Scale;
	Geometry = AllottedGeometry.MakeChild(Size, FSlateLayoutTransform(Scale));
	// The painter of the HUD picks its pixels by the size of the screen. A screen of 700 by 500 units always gives it ours.
	KitGeometry = AllottedGeometry.MakeChild(FVector2f(700.f, 500.f) * Scale, FSlateLayoutTransform());
}

void FRPGPanelCanvas::Raise()
{
	Layer = GetLayer() + 1;
	KitPainter.Reset();
}

FRPGArtPainter& FRPGPanelCanvas::Kit()
{
	if (!KitPainter.IsValid())
	{
		KitPainter = MakeUnique<FRPGArtPainter>(Elements, KitGeometry, Layer + 1);
	}
	return *KitPainter;
}

void FRPGPanelCanvas::Quad(const FIntRect& From, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	if (!Art.IsReady() || From.Width() <= 0 || From.Height() <= 0 || Width <= 0 || Height <= 0)
	{
		return;
	}
	const FVector2f Texture(Art.GetTextureSize());
	Brush.SetUVRegion(FBox2f(FVector2f(From.Min) / Texture, FVector2f(From.Max) / Texture));
	// The element copies what it needs, so the brush may change right after.
	FSlateDrawElement::MakeBox(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Width), static_cast<float>(Height)),
			FSlateLayoutTransform(FVector2f(static_cast<float>(X), static_cast<float>(Y)))),
		&Brush, ESlateDrawEffect::None, Tint);
}

void FRPGPanelCanvas::Rect(int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Color)
{
	static const FName WhiteSprite(TEXT("white"));
	if (const FRPGUIArt::FSprite* White = Art.IsReady() ? Art.Find(WhiteSprite) : nullptr)
	{
		Quad(FIntRect(White->X + 1, White->Y + 1, White->X + 2, White->Y + 2), X, Y, Width, Height, Color);
	}
	else
	{
		Kit().Rect(X, Y, Width, Height, Color);
	}
}

void FRPGPanelCanvas::Sprite(FName Name, int32 X, int32 Y, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Quad(FIntRect(Found->X, Found->Y, Found->X + Found->W, Found->Y + Found->H), X, Y, Found->W, Found->H, Tint);
	}
}

bool FRPGPanelCanvas::Picture(FName Name, int32 X, int32 Y, int32 Width, int32 Height, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* Found = Art.Find(Name);
	if (Found)
	{
		Quad(FIntRect(Found->X, Found->Y, Found->X + Found->W, Found->Y + Found->H), X, Y, Width, Height, Tint);
	}
	return Found != nullptr;
}

void FRPGPanelCanvas::Line(const FVector2f& From, const FVector2f& To, const FLinearColor& Color, float Thickness)
{
	TArray<FVector2f> Points;
	Points.Add(From);
	Points.Add(To);
	FSlateDrawElement::MakeLines(Elements, Layer, Geometry.ToPaintGeometry(), MoveTemp(Points), ESlateDrawEffect::None, Color, true, Thickness);
}

void FRPGPanelCanvas::NineSlice(FName Name, int32 X, int32 Y, int32 Width, int32 Height, int32 Border)
{
	const FRPGUIArt::FSprite* Found = Art.Find(Name);
	if (!Found)
	{
		return;
	}
	// Start, middle and end of the sprite and of the target, across and down.
	const int32 FromX[3] = { Found->X, Found->X + Found->W / 2, Found->X + Found->W - Border };
	const int32 FromY[3] = { Found->Y, Found->Y + Found->H / 2, Found->Y + Found->H - Border };
	const int32 FromSize[3] = { Border, 1, Border };
	const int32 ToX[3] = { X, X + Border, X + Width - Border };
	const int32 ToY[3] = { Y, Y + Border, Y + Height - Border };
	const int32 ToWidth[3] = { Border, Width - Border * 2, Border };
	const int32 ToHeight[3] = { Border, Height - Border * 2, Border };
	for (int32 Row = 0; Row < 3; ++Row)
	{
		for (int32 Column = 0; Column < 3; ++Column)
		{
			Quad(FIntRect(FromX[Column], FromY[Row], FromX[Column] + FromSize[Column], FromY[Row] + FromSize[Row]),
				ToX[Column], ToY[Row], ToWidth[Column], ToHeight[Row], FLinearColor::White);
		}
	}
}

int32 FRPGPanelCanvas::MeasureSmallText(const FString& String)
{
	const FRPGPanelArt& Loaded = FRPGPanelArt::Get();
	if (!Loaded.IsReady())
	{
		return FRPGArtPainter::MeasureText(String);
	}
	int32 Width = 0;
	for (const TCHAR Letter : String)
	{
		const FRPGUIArt::FGlyph* Glyph = Loaded.GetSmallFont().Find(Letter);
		Width += Glyph ? Glyph->Advance : 0;
	}
	// The gap after the last letter does not count.
	return FMath::Max(0, Width - 1);
}

void FRPGPanelCanvas::SmallText(const FString& String, int32 X, int32 Y, const FLinearColor& Color, ERPGTextAlign Align)
{
	if (!Art.IsReady())
	{
		Kit().Text(String, X, Y, ERPGPixelFont::Text, Color, Align);
		return;
	}
	if (Align != ERPGTextAlign::Left)
	{
		const int32 Width = MeasureSmallText(String);
		X -= Align == ERPGTextAlign::Center ? Width / 2 : Width;
	}
	const FRPGUIArt::FFont& Letters = Art.GetSmallFont();
	for (const TCHAR Letter : String)
	{
		if (const FRPGUIArt::FGlyph* Glyph = Letters.Find(Letter))
		{
			// The sprite holds the outline too, so it starts left of the pen.
			const FRPGUIArt::FSprite& From = Glyph->Sprite;
			Quad(FIntRect(From.X, From.Y, From.X + From.W, From.Y + From.H), X - Letters.Left, Y - Letters.Rise, From.W, From.H, Color);
			X += Glyph->Advance;
		}
	}
}

TArray<FString> FRPGPanelCanvas::WrapSmallText(const FString& String, int32 MaxWidth)
{
	TArray<FString> Words;
	String.ParseIntoArrayWS(Words);
	TArray<FString> Lines;
	for (const FString& Word : Words)
	{
		if (Lines.Num() > 0 && MeasureSmallText(Lines.Last() + TEXT(" ") + Word) <= MaxWidth)
		{
			Lines.Last() += TEXT(" ") + Word;
		}
		else
		{
			Lines.Add(Word);
		}
	}
	return Lines;
}
