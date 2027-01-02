#include "UI/Art/RPGNightPaint.h"

#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGHudPaint.h"

namespace RPGNightPaintPrivate
{
	// Sizes and cells as in Tools/UI/hud_layout.py.
	constexpr int32 BellWidth = 64;
	constexpr int32 BellSwings = 5;
	constexpr float BellStep = 13.f;
	constexpr int32 ClockWidth = 232;
	constexpr FRPGArtRect Fuse = { 32, 27, 168, 7 };
	constexpr int32 LockSize = 58;
	constexpr int32 BrazierWidth = 44;
	constexpr int32 FlourishWidth = 240;
	constexpr int32 PointerSize = 40;
	constexpr int32 PointerWays = 16;
	constexpr int32 GlowWidth = 320;
	constexpr int32 GlowHeight = 130;

	constexpr int32 WordsWidth = 340;
	/** More than this many are written as a number. */
	constexpr int32 MostPips = 12;
	constexpr int32 PipStep = 13;
	/** The seal trembles this long before it breaks. */
	constexpr float SealBreaks = 0.8f;
	constexpr float ShardTime = 1.f;
	const FLinearColor Smoke(0.f, 0.f, 0.f, 0.8f);

	FLinearColor Glow(const FLinearColor& Color, float Strength)
	{
		return FLinearColor(FMath::Min(Color.R, 1.f), FMath::Min(Color.G, 1.f), FMath::Min(Color.B, 1.f), FMath::Clamp(Strength, 0.f, 1.f));
	}

	/** For letters: the colour of something, bright enough to be read at night. */
	FLinearColor Bright(const FLinearColor& Color)
	{
		return FMath::Lerp(Glow(Color, 1.f), FLinearColor::White, 0.4f);
	}

	/** Comes within In seconds and goes in the last Out seconds. */
	float Fade(float Age, float Life, float In, float Out)
	{
		return Age < 0.f || Age >= Life ? 0.f : FMath::Clamp(FMath::Min(Age / In, (Life - Age) / Out), 0.f, 1.f);
	}

	void DrawGlow(FRPGArtPainter& Painter, int32 Middle, int32 CenterY, const FLinearColor& Color)
	{
		Painter.Forged(TEXT("moment_glow"), static_cast<float>(Middle - GlowWidth / 2), static_cast<float>(CenterY - GlowHeight / 2), Color);
	}

	/** Returns the height. */
	int32 DrawWords(FRPGArtPainter& Painter, const FString& Words, int32 Middle, int32 Y, const FLinearColor& Color)
	{
		const int32 LineHeight = FRPGArtPainter::GetLineHeight(ERPGPixelFont::Text) + 1;
		const TArray<FString> Lines = Words.IsEmpty() ? TArray<FString>() : FRPGArtPainter::WrapText(Words, FMath::Min(WordsWidth, Painter.GetSize().X - 40));
		// All strokes first, so that none lies over the letters of the line before.
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			RPGHudPaint::DrawSmear(Painter, Middle, Y + Index * LineHeight - 9, FRPGArtPainter::MeasureText(Lines[Index]) + 90);
		}
		for (int32 Index = 0; Index < Lines.Num(); ++Index)
		{
			Painter.Text(Lines[Index], Middle, Y + Index * LineHeight, ERPGPixelFont::Text, Color, ERPGTextAlign::Center);
		}
		return Lines.Num() * LineHeight;
	}
}

void RPGNightPaint::DrawName(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, const FLinearColor& Color)
{
	using namespace RPGNightPaintPrivate;

	if (Painter.HasCarved())
	{
		RPGAltar::Divide(Painter, static_cast<float>(Middle), Y + 30.f, 240.f);
	}
	else
	{
		Painter.Forged(TEXT("flourish"), static_cast<float>(Middle - FlourishWidth / 2), static_cast<float>(Y + 20));
	}
	Painter.Text(Name, Middle, Y, ERPGPixelFont::Title, Color, ERPGTextAlign::Center);
}

// ---------------------------------------------------------------------------------------------------------------------
// Events

void RPGNightPaint::DrawMoment(FRPGArtPainter& Painter, const FRPGNightEventView& Event, int32 Middle, int32 Y, float Age)
{
	using namespace RPGNightPaintPrivate;

	const float Shown = Fade(Age, MomentLife, 0.2f, 0.6f);
	if (Shown <= 0.f)
	{
		return;
	}
	// The bell tolls and comes to rest. Each toll throws the colour of the event into the night.
	const float Swing = 26.f * FMath::Sin(Age * 5.4f) * FMath::Exp(-Age * 0.45f);
	const int32 Picture = FMath::Clamp(FMath::RoundToInt32(Swing / BellStep) + BellSwings / 2, 0, BellSwings - 1);
	const float Toll = FMath::Abs(FMath::Sin(Age * 5.4f)) * FMath::Exp(-Age * 0.9f);
	const int32 Drop = FMath::RoundToInt32(-30.f * FMath::Square(1.f - FMath::Clamp(Age / 0.25f, 0.f, 1.f)));

	Painter.SetOpacity(Shown);
	DrawGlow(Painter, Middle, Y + 78, Smoke);
	DrawGlow(Painter, Middle, Y + 40, Glow(Event.Color, 0.45f + 0.55f * Toll));
	Painter.Forged(FName(TEXT("bell"), Picture + 1), static_cast<float>(Middle - BellWidth / 2), static_cast<float>(Y + Drop));
	Painter.SetOpacity(Shown * FMath::Clamp((Age - 0.25f) / 0.3f, 0.f, 1.f));
	DrawName(Painter, Event.Name, Middle, Y + 66, Bright(Event.Color));
	Painter.SetOpacity(Shown * FMath::Clamp((Age - 0.6f) / 0.3f, 0.f, 1.f));
	DrawWords(Painter, Event.Task.ToString(), Middle, Y + 114, RPGArtColor::Cream);
	Painter.SetOpacity(1.f);
}

void RPGNightPaint::DrawEnd(FRPGArtPainter& Painter, const FRPGNightEventView& Event, bool bWon, const FString& Words, int32 Middle, int32 Y, float Age)
{
	using namespace RPGNightPaintPrivate;

	const float Shown = Fade(Age, EndLife, 0.2f, 0.7f);
	if (Shown <= 0.f)
	{
		return;
	}
	const float Flash = FMath::Exp(-Age * 2.2f);
	const FLinearColor Tone = bWon ? RPGArtColor::Gold : FLinearColor(FColor(198, 84, 74));
	Painter.SetOpacity(Shown);
	DrawGlow(Painter, Middle, Y + 78, Smoke);
	DrawGlow(Painter, Middle, Y + 40, Glow(bWon ? RPGArtColor::Gold : RPGArtColor::Red, bWon ? 0.4f + 0.6f * Flash : 0.18f + 0.5f * Flash));
	if (bWon)
	{
		const int32 Picture = FMath::Clamp(FMath::RoundToInt32(2.f * FMath::Sin(Age * 9.f) * FMath::Exp(-Age * 0.8f)) + BellSwings / 2, 0, BellSwings - 1);
		Painter.Forged(FName(TEXT("bell"), Picture + 1), static_cast<float>(Middle - BellWidth / 2), static_cast<float>(Y));
	}
	else
	{
		// It has no voice any more.
		Painter.Forged(TEXT("bell_cold"), static_cast<float>(Middle - BellWidth / 2), static_cast<float>(Y));
	}
	DrawName(Painter, FString::Printf(TEXT("%s: %s"), *Event.Name, bWon ? TEXT("won") : TEXT("lost")), Middle, Y + 66, Tone);
	DrawWords(Painter, Words, Middle, Y + 114, bWon ? RPGArtColor::Cream : RPGArtColor::Muted);
	Painter.SetOpacity(1.f);
}

int32 RPGNightPaint::DrawClock(FRPGArtPainter& Painter, const FRPGNightClockView& View, int32 Middle)
{
	using namespace RPGNightPaintPrivate;

	const FRPGNightEventView& Event = View.Event;
	const int32 X = Middle - ClockWidth / 2;
	const int32 Y = FMath::RoundToInt32(-100.f * FMath::Square(1.f - FMath::Clamp(View.Shown, 0.f, 1.f)));
	const float Left = FMath::Clamp(Event.SecondsLeft / FMath::Max(1.f, Event.Seconds), 0.f, 1.f);
	const bool bLate = Event.SecondsLeft <= 10.f && !Event.bPaused;
	const float FuseX = static_cast<float>(X + Fuse.X);
	const float FuseY = static_cast<float>(Y + Fuse.Y);
	const float End = Fuse.W * Left;

	Painter.SetOpacity(View.Shown);
	Painter.Forged(TEXT("fuse_back"), FuseX, FuseY);
	// Nothing burns while the clock stands still.
	FLinearColor Cord = Glow(Event.Color, 1.f);
	if (Event.bPaused)
	{
		Cord = Glow(FMath::Lerp(Event.Color, FLinearColor(0.2f, 0.2f, 0.22f), 0.6f), 1.f);
	}
	Painter.ForgedLoop(TEXT("fuse"), FuseX, FuseY, View.Time, Event.bPaused ? 0.f : 5.f, Cord, FRPGForgedCut::Across(0.f, End), 4);
	Painter.Forged(TEXT("clock"), static_cast<float>(X), static_cast<float>(Y));
	if (!Event.bPaused && Left > 0.f)
	{
		Painter.ForgedLoop(TEXT("spark"), FuseX + End - 12.f, FuseY + 0.5f * Fuse.H - 12.f, View.Time, 9.f, FLinearColor::White, FRPGForgedCut(), 4);
	}
	const int32 Seconds = FMath::CeilToInt32(Event.SecondsLeft);
	Painter.Text(FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60), Middle, Y + Fuse.Y, ERPGPixelFont::Bold,
		Event.bPaused ? RPGArtColor::Muted : bLate && FMath::Fmod(View.Time, 0.5f) < 0.25f ? RPGArtColor::Red : RPGArtColor::Cream, ERPGTextAlign::Center);

	int32 Below = Y + 51;
	Below += DrawWords(Painter, Event.Task.ToString(), Middle, Below, RPGArtColor::Cream);
	if (Event.Goal > MostPips)
	{
		Painter.Text(FString::Printf(TEXT("%d / %d"), Event.Count, Event.Goal), Middle, Below + 1, ERPGPixelFont::Bold, Bright(Event.Color), ERPGTextAlign::Center);
		Below += 15;
	}
	else if (Event.Goal > 0)
	{
		const int32 First = Middle - (Event.Goal * PipStep) / 2 + 1;
		for (int32 Index = 0; Index < Event.Goal; ++Index)
		{
			// The newest one jumps into its place.
			const bool bDone = Index < Event.Count;
			const float Jump = Index == Event.Count - 1 ? 6.f * FMath::Square(1.f - FMath::Clamp(View.SinceCount / 0.3f, 0.f, 1.f)) : 0.f;
			Painter.Forged(bDone ? TEXT("pip_on") : TEXT("pip_off"), static_cast<float>(First + Index * PipStep), Below - 1.f - Jump);
		}
		Below += 15;
	}
	Painter.SetOpacity(1.f);
	return Below;
}

void RPGNightPaint::DrawPointer(FRPGArtPainter& Painter, const FLinearColor& Color, const FVector2f& At, const FVector2f& Way, int32 Meters, float Time)
{
	using namespace RPGNightPaintPrivate;

	const float Turn = FMath::Atan2(Way.Y, Way.X) / (2.f * UE_PI) * PointerWays;
	const int32 Picture = (FMath::RoundToInt32(Turn) + PointerWays) % PointerWays;
	const float Beat = 0.5f + 0.5f * FMath::Sin(Time * 4.f);
	// It leans towards the place with each beat.
	const float X = At.X + 2.f * Beat * Way.X;
	const float Y = At.Y + 2.f * Beat * Way.Y;
	Painter.Forged(TEXT("stone_glow"), X - 20.f, Y - 20.f, Glow(Color, 0.35f + 0.45f * Beat));
	Painter.Forged(TEXT("pointer_stone"), X - 8.f, Y - 8.f, Glow(Color, 1.f));
	Painter.Forged(FName(TEXT("pointer"), Picture + 1), X - PointerSize / 2, Y - PointerSize / 2);
	Painter.Text(FString::Printf(TEXT("%d m"), Meters), FMath::RoundToInt32(At.X - 30.f * Way.X), FMath::RoundToInt32(At.Y - 22.f * Way.Y) - 4, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
}

// ---------------------------------------------------------------------------------------------------------------------
// Signs

float RPGNightPaint::GetLife(ERPGSign Kind)
{
	return Kind == ERPGSign::None ? 0.f : Kind == ERPGSign::Seal ? SealLife : SmallSignLife;
}

int32 RPGNightPaint::GetHeight(ERPGSign Kind)
{
	return Kind == ERPGSign::None ? 0 : Kind == ERPGSign::Seal ? 138 : 86;
}

void RPGNightPaint::DrawSign(FRPGArtPainter& Painter, const FRPGSignView& Sign, int32 Middle, int32 Y, float Age, float Time)
{
	using namespace RPGNightPaintPrivate;

	const float Shown = Fade(Age, GetLife(Sign.Kind), 0.25f, 0.7f);
	if (Shown <= 0.f)
	{
		return;
	}
	Painter.SetOpacity(Shown);
	if (Sign.Kind != ERPGSign::Seal)
	{
		const bool bRest = Sign.Kind == ERPGSign::Rest;
		const float Left = static_cast<float>(Middle - BrazierWidth / 2);
		const float Grown = FMath::Clamp((Age - 0.15f) / 0.5f, 0.f, 1.f);
		Painter.Forged(TEXT("lock_glow"), Middle - 45.f, Y - 24.f, FLinearColor(1.f, 0.36f, 0.08f, (bRest ? 0.35f : 0.7f) * Grown * (0.85f + 0.15f * FMath::Sin(Time * 9.f))));
		// The flames rise out of the basket.
		Painter.ForgedLoop(bRest ? TEXT("embers") : TEXT("flame"), Left, static_cast<float>(Y), Time, bRest ? 5.f : 9.f, FLinearColor::White, FRPGForgedCut::Down(26.f * (1.f - Grown), 46.f));
		Painter.Forged(TEXT("brazier"), Left, static_cast<float>(Y));
		RPGHudPaint::DrawSmear(Painter, Middle, Y + 42, FRPGArtPainter::MeasureText(Sign.Title, ERPGPixelFont::Bold) + 100);
		Painter.Text(Sign.Title, Middle, Y + 51, ERPGPixelFont::Bold, RPGArtColor::Gold, ERPGTextAlign::Center);
		DrawWords(Painter, Sign.Line, Middle, Y + 66, RPGArtColor::Cream);
		Painter.SetOpacity(1.f);
		return;
	}

	// The locks on the door of the castle. One trembles, glows and bursts.
	const int32 First = Middle - Sign.Seals * LockSize / 2;
	const int32 Breaking = Sign.BrokenSeals - 1;
	const float Since = Age - SealBreaks;
	const FLinearColor Red(1.f, 0.06f, 0.03f);
	DrawGlow(Painter, Middle, Y + 84, Smoke);
	DrawGlow(Painter, Middle, Y + 29, Smoke);
	DrawGlow(Painter, Middle, Y + 29, Glow(Red, Since < 0.f ? 0.3f * Age / SealBreaks : 0.25f + 0.75f * FMath::Exp(-Since * 2.5f)));
	for (int32 Index = 0; Index < Sign.Seals; ++Index)
	{
		const bool bNow = Index == Breaking;
		const float Tremble = bNow && Since < 0.f ? 1.6f * FMath::Clamp(Age / SealBreaks, 0.f, 1.f) * FMath::Sin(Time * 71.f) : 0.f;
		const float Left = First + Index * LockSize + Tremble;
		const float Top = static_cast<float>(Y);
		const bool bBroken = Index < Breaking || (bNow && Since >= 0.f);
		if (!bBroken || bNow)
		{
			const float Heat = bNow ? (Since < 0.f ? 0.4f + 0.6f * Age / SealBreaks : FMath::Exp(-Since * 1.8f)) : 0.28f;
			Painter.Forged(TEXT("lock_glow"), Left + LockSize / 2 - 45.f, Top + LockSize / 2 - 45.f, Glow(Red, Heat));
		}
		Painter.Forged(TEXT("lock"), Left, Top);
		Painter.Forged(bBroken ? TEXT("lock_broken") : TEXT("lock_seal"), Left, Top);
		if (bNow)
		{
			Painter.Forged(TEXT("lock_light"), Left, Top, FLinearColor(1.f, 1.f, 1.f, Since < 0.f ? FMath::Clamp(Age / SealBreaks, 0.f, 1.f) : FMath::Exp(-Since * 1.5f)));
		}
	}
	if (Since >= 0.f && Since < ShardTime && Breaking >= 0)
	{
		const float CenterX = First + (Breaking + 0.5f) * LockSize;
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const float Angle = Index * 1.26f - 2.2f;
			Painter.Forged(FName(TEXT("wax"), Index + 1), CenterX - 7.f + FMath::Cos(Angle) * (8.f + 110.f * Since), Y + LockSize / 2 - 7.f + FMath::Sin(Angle) * (8.f + 90.f * Since) + 190.f * Since * Since,
				FLinearColor(1.f, 1.f, 1.f, FMath::Min(1.f, 1.6f * (1.f - Since / ShardTime))));
		}
	}
	Painter.SetOpacity(Shown * FMath::Clamp((Since + 0.1f) / 0.3f, 0.f, 1.f));
	DrawName(Painter, Sign.Title, Middle, Y + 70, FLinearColor(FColor(255, 128, 104)));
	DrawWords(Painter, Sign.Line, Middle, Y + 118, RPGArtColor::Cream);
	Painter.SetOpacity(1.f);
}
