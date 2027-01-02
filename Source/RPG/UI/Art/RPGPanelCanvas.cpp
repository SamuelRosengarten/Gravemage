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
	/** Room in units that the larger window needs. Narrow screens get a smaller interface instead. */
	constexpr float NeededWidth = 690.f;

	int32 ReadNumber(const TArray<TSharedPtr<FJsonValue>>& Row, int32 Index)
	{
		return Row.IsValidIndex(Index) && Row[Index].IsValid() ? static_cast<int32>(Row[Index]->AsNumber()) : 0;
	}

	FRPGUIArt::FSprite ReadPlace(const TArray<TSharedPtr<FJsonValue>>& Row)
	{
		FRPGUIArt::FSprite Place;
		Place.X = ReadNumber(Row, 1);
		Place.Y = ReadNumber(Row, 2);
		Place.PixelW = ReadNumber(Row, 3);
		Place.PixelH = ReadNumber(Row, 4);
		Place.W = ReadNumber(Row, 5);
		Place.H = ReadNumber(Row, 6);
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

	// Name, x, y, width and height in pixels, width and height in units.
	const TArray<TSharedPtr<FJsonValue>>* Rows = nullptr;
	if (!Root->TryGetArrayField(TEXT("Sprites"), Rows))
	{
		return false;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Rows)
	{
		const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
		if (Value.IsValid() && Value->TryGetArray(Row) && Row->Num() == 7)
		{
			Sprites.Add(FName(*(*Row)[0]->AsString()), ReadPlace(*Row));
		}
	}

	return Sprites.Num() > 0;
}

void FRPGPanelArt::Release()
{
	Picture.Reset();
	Sprites.Empty();
}

// --- Canvas ----------------------------------------------------------------------------------------------------------

float FRPGPanelCanvas::GetDesignScale(const FGeometry& AllottedGeometry)
{
	const float LayoutScale = FMath::Max(AllottedGeometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f DeviceSize = FVector2f(AllottedGeometry.GetLocalSize()) * LayoutScale;
	return FMath::Min(FRPGArtPainter::GetPixelScale(DeviceSize), DeviceSize.X / RPGPanelCanvasPrivate::NeededWidth) / LayoutScale;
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
	// The painter of the HUD picks its scale by the size of the screen. One of 960 by 540 units always gives it ours.
	KitGeometry = AllottedGeometry.MakeChild(FVector2f(960.f, 540.f) * Scale, FSlateLayoutTransform());
	RPGLetters::SetScale(Scale * AllottedGeometry.GetAccumulatedLayoutTransform().GetScale());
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

void FRPGPanelCanvas::Quad(const FBox2f& Region, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	if (!Art.IsReady() || Width <= 0.f || Height <= 0.f)
	{
		return;
	}
	Brush.SetUVRegion(Region);
	// The element copies what it needs, so the brush may change right after.
	FSlateDrawElement::MakeBox(Elements, Layer, Geometry.ToPaintGeometry(FVector2f(Width, Height), FSlateLayoutTransform(FVector2f(X, Y))),
		&Brush, ESlateDrawEffect::None, Tint);
}

void FRPGPanelCanvas::Rect(float X, float Y, float Width, float Height, const FLinearColor& Color)
{
	static const FName WhiteSprite(TEXT("white"));
	if (const FRPGUIArt::FSprite* White = Art.IsReady() ? Art.Find(WhiteSprite) : nullptr)
	{
		Quad(White->GetRegion(Art.GetTextureSize(), White->W * 0.5f, White->H * 0.5f, 0.01f, 0.01f), X, Y, Width, Height, Color);
	}
	else
	{
		Kit().Rect(X, Y, Width, Height, Color);
	}
}

void FRPGPanelCanvas::Sprite(FName Name, float X, float Y, const FLinearColor& Tint)
{
	if (const FRPGUIArt::FSprite* Found = Art.Find(Name))
	{
		Picture(Name, X, Y, Found->W, Found->H, Tint);
	}
}

bool FRPGPanelCanvas::Picture(FName Name, float X, float Y, float Width, float Height, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* Found = Art.IsReady() ? Art.Find(Name) : nullptr;
	if (Found)
	{
		Quad(Found->GetRegion(Art.GetTextureSize(), 0.f, 0.f, Found->W, Found->H), X, Y, Width, Height, Tint);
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

void FRPGPanelCanvas::NineSlice(FName Name, float X, float Y, float Width, float Height, float Border, const FLinearColor& Tint)
{
	const FRPGUIArt::FSprite* Found = Art.IsReady() ? Art.Find(Name) : nullptr;
	if (!Found)
	{
		return;
	}
	// Start and size of the three columns and rows, in the sprite and on the screen.
	const float FromX[3] = { 0.f, Border, Found->W - Border };
	const float FromY[3] = { 0.f, Border, Found->H - Border };
	const float FromWidth[3] = { Border, Found->W - Border * 2.f, Border };
	const float FromHeight[3] = { Border, Found->H - Border * 2.f, Border };
	const float ToX[3] = { X, X + Border, X + Width - Border };
	const float ToY[3] = { Y, Y + Border, Y + Height - Border };
	const float ToWidth[3] = { Border, Width - Border * 2.f, Border };
	const float ToHeight[3] = { Border, Height - Border * 2.f, Border };
	for (int32 Row = 0; Row < 3; ++Row)
	{
		for (int32 Column = 0; Column < 3; ++Column)
		{
			Quad(Found->GetRegion(Art.GetTextureSize(), FromX[Column], FromY[Row], FromWidth[Column], FromHeight[Row]),
				ToX[Column], ToY[Row], ToWidth[Column], ToHeight[Row], Tint);
		}
	}
}

int32 FRPGPanelCanvas::MeasureSmallText(const FString& String)
{
	return FMath::CeilToInt32(RPGLetters::Measure(String, ERPGLetters::Small));
}

void FRPGPanelCanvas::SmallText(const FString& String, float X, float Y, const FLinearColor& Color, ERPGTextAlign Align)
{
	Kit().Text(String, X, Y, ERPGLetters::Small, Color, Align);
}

TArray<FString> FRPGPanelCanvas::WrapSmallText(const FString& String, int32 MaxWidth)
{
	return RPGLetters::Wrap(String, ERPGLetters::Small, static_cast<float>(MaxWidth));
}
