#include "UI/Art/RPGLetters.h"

#include "Fonts/CompositeFont.h"
#include "Fonts/FontMeasure.h"
#include "Fonts/SlateFontInfo.h"
#include "Framework/Application/SlateApplication.h"
#include "HAL/FileManager.h"
#include "Layout/Geometry.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Rendering/SlateRenderer.h"
#include "Styling/CoreStyle.h"

namespace RPGLettersPrivate
{
	struct FCut
	{
		const TCHAR* File;
		/** Height of the letter square, in units. Tools/UI/letters.py has the same numbers for the mockups. */
		float Em;
		/** Height of the capitals as a part of it. */
		float Caps;
		/** The room for the capitals that all layouts count with. They stand in the middle of it. */
		float Room;
		int32 Line;
	};

	constexpr FCut Cuts[] =
	{
		{ TEXT("CrimsonText-SemiBold.ttf"), 12.f, 0.647f, 8.f, 14 },
		{ TEXT("CrimsonText-Bold.ttf"), 12.f, 0.647f, 8.f, 14 },
		{ TEXT("CrimsonText-SemiBold.ttf"), 10.5f, 0.647f, 7.f, 11 },
		{ TEXT("PirataOne-Regular.ttf"), 21.f, 0.771f, 16.f, 28 },
		{ TEXT("PirataOne-Regular.ttf"), 60.f, 0.771f, 46.f, 62 },
		{ TEXT("CrimsonText-Bold.ttf"), 15.f, 0.647f, 10.f, 18 }
	};
	static_assert(UE_ARRAY_COUNT(Cuts) == static_cast<int32>(ERPGLetters::Count), "Every cut needs its font");

	/** The size of a font is given in points, of which 72 are an inch, while Slate has 96 pixels for one. */
	constexpr float PointsPerPixel = 0.75f;
	/** Letters are laid out in halves of a unit, because their dark edge is a whole number and a whole unit would be too heavy. */
	constexpr float EdgeUnit = 0.5f;
	const FLinearColor EdgeColor(FColor(9, 5, 9));

	float PixelsPerUnit = 2.f;

	const FCut& GetCut(ERPGLetters Cut)
	{
		return Cuts[FMath::Clamp(static_cast<int32>(Cut), 0, static_cast<int32>(ERPGLetters::Count) - 1)];
	}

	/** Null when the file is missing. */
	TSharedPtr<const FCompositeFont> GetTypeface(ERPGLetters Cut)
	{
		// Never deleted: these would touch the object system after it is gone.
		static TMap<FString, TSharedPtr<const FCompositeFont>>* const Loaded = new TMap<FString, TSharedPtr<const FCompositeFont>>();
		const FString File = GetCut(Cut).File;
		if (const TSharedPtr<const FCompositeFont>* Found = Loaded->Find(File))
		{
			return *Found;
		}
		const FString Folder = FPaths::ProjectContentDir() / TEXT("UI/Fonts");
		TSharedPtr<FStandaloneCompositeFont> Font;
		if (FPaths::FileExists(Folder / File))
		{
			Font = MakeShared<FStandaloneCompositeFont>(NAME_None, Folder / File, EFontHinting::AutoLight, EFontLoadingPolicy::LazyLoad);
			// For letters that the font does not have, so that nobody sees a box.
			Font->FallbackTypeface.Typeface.AppendFont(NAME_None, FPaths::EngineContentDir() / TEXT("Slate/Fonts/DroidSansFallback.ttf"), EFontHinting::AutoLight, EFontLoadingPolicy::LazyLoad);
		}
		else
		{
			UE_LOG(LogRPG, Warning, TEXT("Font missing: %s"), *(Folder / File));
		}
		Loaded->Add(File, Font);
		return Font;
	}

	/** In halves of a unit, see EdgeUnit. */
	FSlateFontInfo GetFont(ERPGLetters Cut, float Scale = 1.f, float EdgeOpacity = 0.f)
	{
		const float Size = GetCut(Cut).Em * Scale * PointsPerPixel / EdgeUnit;
		const FFontOutlineSettings Edge = EdgeOpacity > 0.f ? FFontOutlineSettings(1, EdgeColor.CopyWithNewOpacity(EdgeOpacity)) : FFontOutlineSettings::NoOutline;
		const TSharedPtr<const FCompositeFont> Typeface = GetTypeface(Cut);
		return Typeface.IsValid() ? FSlateFontInfo(Typeface, Size, NAME_None, Edge) : FCoreStyle::GetDefaultFontStyle("Bold", Size * 0.8f, Edge);
	}

	TSharedRef<FSlateFontMeasure> GetMeasure()
	{
		return FSlateApplication::Get().GetRenderer()->GetFontMeasureService();
	}
}

void RPGLetters::SetScale(float PixelsPerUnit)
{
	RPGLettersPrivate::PixelsPerUnit = FMath::Max(PixelsPerUnit, 0.25f);
}

float RPGLetters::GetScale()
{
	return RPGLettersPrivate::PixelsPerUnit;
}

int32 RPGLetters::GetLineHeight(ERPGLetters Cut)
{
	return RPGLettersPrivate::GetCut(Cut).Line;
}

float RPGLetters::Measure(const FString& String, ERPGLetters Cut)
{
	using namespace RPGLettersPrivate;
	if (String.IsEmpty() || !FSlateApplication::IsInitialized())
	{
		return 0.f;
	}
	return static_cast<float>(FVector2f(GetMeasure()->Measure(FStringView(String), GetFont(Cut), PixelsPerUnit * EdgeUnit)).X) / PixelsPerUnit;
}

TArray<FString> RPGLetters::Wrap(const FString& String, ERPGLetters Cut, float MaxWidth)
{
	TArray<FString> Words;
	String.ParseIntoArrayWS(Words);
	TArray<FString> Lines;
	for (const FString& Word : Words)
	{
		if (Lines.Num() > 0 && Measure(Lines.Last() + TEXT(" ") + Word, Cut) <= MaxWidth)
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

void RPGLetters::Draw(FSlateWindowElementList& Elements, int32 Layer, const FGeometry& Geometry, const FString& String, float X, float Y, ERPGLetters Cut,
	const FLinearColor& Color, ERPGTextAlign Align, float Scale, bool bEdge)
{
	using namespace RPGLettersPrivate;
	if (String.IsEmpty() || Color.A <= 0.f)
	{
		return;
	}
	if (Align != ERPGTextAlign::Left)
	{
		X -= Measure(String, Cut) * Scale * (Align == ERPGTextAlign::Center ? 0.5f : 1.f);
	}
	const FSlateFontInfo Font = GetFont(Cut, Scale, bEdge ? 0.8f * FMath::Min(Color.A, 1.f) : 0.f);
	// The picture of a line begins above its tallest letter. Its foot is known in pixels of the screen.
	const TSharedRef<FSlateFontMeasure> Service = GetMeasure();
	const float FontScale = PixelsPerUnit * EdgeUnit;
	const float Foot = static_cast<float>(Service->GetMaxCharacterHeight(Font, FontScale) + Service->GetBaseline(Font, FontScale)) / PixelsPerUnit;
	const FCut& Look = GetCut(Cut);
	const float Top = Y + Scale * 0.5f * (Look.Room + Look.Em * Look.Caps) - Foot;
	// The edge moves the letters to the right by its own width.
	const float Left = bEdge ? X - EdgeUnit : X;
	// On whole pixels of the screen: letters are made for them, and would get soft in between.
	const auto Snap = [](float Value) { return FMath::RoundToFloat(Value * PixelsPerUnit) / PixelsPerUnit; };
	FSlateDrawElement::MakeText(Elements, Layer,
		Geometry.ToPaintGeometry(FVector2f(1000.f, 100.f), FSlateLayoutTransform(EdgeUnit, FVector2f(Snap(Left), Snap(Top)))),
		String, Font, ESlateDrawEffect::None, Color);
}
