#include "UI/SRPGArtGauge.h"

#include "Components/ActorComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "GameFramework/Pawn.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGHudPaint.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

#define LOCTEXT_NAMESPACE "RPGArtGauge"

/** In units: the screen is 540 of them high, see RPGArtPainter.h. */
namespace RPGArtGaugePrivate
{
	/** The block of the player ends above this. */
	constexpr float Left = 16.f;
	constexpr float Top = 102.f;
	constexpr float NameGap = 8.f;
	constexpr float RowTop = 20.f;
	constexpr float PipStep = 13.f;
	/** Of pip_on and pip_off. */
	constexpr float PipWidth = 9.5f;
	constexpr float PipHeight = 11.f;
	constexpr float BarWidth = 104.f;
	constexpr float BarHeight = 4.f;
	constexpr double RefusedSeconds = 0.5;

	/** Colours of the game glow and may be far above 1. */
	FLinearColor Tame(const FLinearColor& Color)
	{
		const float Peak = FMath::Max3(Color.R, Color.G, FMath::Max(Color.B, 0.01f));
		const FLinearColor Even = Color * (1.f / Peak);
		return FMath::Lerp(Even, FLinearColor::White, 0.12f).CopyWithNewOpacity(1.f);
	}
}

void SRPGArtGauge::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
}

void SRPGArtGauge::DrawGathered(FRPGArtPainter& Painter, const FRPGArtView& View, const FLinearColor& Color, float X, float Y, float Time)
{
	using namespace RPGArtGaugePrivate;
	const float Beat = 0.5f + 0.5f * FMath::Sin(Time * 6.f);
	for (int32 Index = 0; Index < View.Most; ++Index)
	{
		const bool bFull = Index < View.Gathered;
		const float At = X + Index * PipStep;
		const FLinearColor Own = View.Colors.IsValidIndex(Index) ? Tame(View.Colors[Index]) : Color;
		if (!Painter.HasForged())
		{
			Painter.Rect(At, Y, PipWidth, PipWidth, bFull ? Own : RPGArtColor::Shadow);
			continue;
		}
		if (bFull && View.bPrimed)
		{
			Painter.Forged(TEXT("stone_glow"), At + PipWidth * 0.5f - 18.f, Y + PipHeight * 0.5f - 18.f, Own.CopyWithNewOpacity(0.35f + 0.45f * Beat));
		}
		Painter.Forged(bFull ? TEXT("pip_on") : TEXT("pip_off"), At, Y, bFull ? Own : FLinearColor::White);
	}
}

void SRPGArtGauge::DrawCharge(FRPGArtPainter& Painter, const FRPGArtView& View, const FLinearColor& Color, float X, float Y, float Time)
{
	using namespace RPGArtGaugePrivate;
	const float Beat = View.bPrimed ? 0.8f + 0.2f * FMath::Sin(Time * 9.f) : 0.85f;
	Painter.Rect(X - 1.f, Y - 1.f, BarWidth + 2.f, BarHeight + 2.f, RPGArtColor::Shadow.CopyWithNewOpacity(0.8f));
	Painter.Rect(X, Y, BarWidth * FMath::Clamp(View.Charge, 0.f, 1.f), BarHeight, (Color * Beat).CopyWithNewOpacity(1.f));
	// Where each stage begins.
	for (int32 Index = 1; Index < View.Most; ++Index)
	{
		Painter.Rect(X + BarWidth * Index / View.Most, Y - 1.f, 1.f, BarHeight + 2.f, RPGArtColor::Shadow);
	}
}

int32 SRPGArtGauge::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGArtGaugePrivate;
	const ARPGHUD* Hud = HudPtr.Get();
	if (!Hud)
	{
		return LayerId;
	}
	const APawn* Pawn = Hud->GetOwningPawn();
	const IRPGArtSource* Source = nullptr;
	for (UActorComponent* Component : Pawn ? Pawn->GetComponents() : TSet<UActorComponent*>())
	{
		Source = Source ? Source : Cast<IRPGArtSource>(Component);
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Hud);
	const FRPGArtView View = Source ? Source->GetArt() : FRPGArtView();
	const FRPGArtRow* Art = Data ? Data->FindArtRow(View.ArtId) : nullptr;
	if (!Art)
	{
		return LayerId;
	}
	const FRPGArtRow* Way = Data->FindArtRow(View.Path);
	const FLinearColor Color = Tame(Way ? Way->Color : Art->Color);
	const double Now = Hud->GetRealTime();
	const float Time = static_cast<float>(FMath::Fmod(Now, 1000.0));
	const float Refused = static_cast<float>(FMath::Clamp(1.0 - (Now - View.RefusedAt) / RefusedSeconds, 0.0, 1.0));

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	if (Painter.HasCarved())
	{
		// The seal of the block shows the key, the charge and the rest. Here stands only what the key would do now, and where to choose a path.
		constexpr float WordsTop = 84.f;
		const bool bChoose = View.bPathsOpen && View.Path.IsNone() && Source->GetPaths().Num() > 0;
		const FString Said = Refused > 0.f || (View.bPrimed && View.Words.IsEmpty()) ? Art->DisplayName : View.Words;
		float Line = WordsTop;
		if (!Said.IsEmpty())
		{
			const float Wide = static_cast<float>(FRPGArtPainter::MeasureText(Said, ERPGPixelFont::Bold));
			RPGAltar::Soot(Painter, Left + Wide * 0.5f, Line, Wide + 60.f, 0.8f);
			Painter.Text(Said, Left + FMath::Sin(Time * 70.f) * 2.f * Refused, Line, ERPGPixelFont::Bold,
				FMath::Lerp(View.Cooldown > 0.f ? RPGArtColor::Disabled : View.bPrimed ? RPGArtColor::Gold : RPGArtColor::Cream, RPGArtColor::Red, Refused));
			Line += 15.f;
		}
		if (bChoose)
		{
			const FString Hint = LOCTEXT("Choose", "Choose its path at a watchfire").ToString();
			const float Wide = static_cast<float>(FRPGArtPainter::MeasureText(Hint));
			RPGAltar::Soot(Painter, Left + Wide * 0.5f, Line, Wide + 60.f, 0.7f);
			Painter.Text(Hint, Left, Line, ERPGPixelFont::Text, RPGArtColor::Gold.CopyWithNewOpacity(0.85f));
		}
		return Painter.GetLayer();
	}
	const bool bPad = Hud->GetShell() && Hud->GetShell()->IsUsingGamepad();
	const FString Key = bPad ? RPGKeys::GetPadLabel(ERPGAction::Art) : RPGKeys::GetCapLabel(ERPGAction::Art);
	const float KeyWidth = static_cast<float>(FRPGArtPainter::MeasureKey(Key));
	const float X = Left + FMath::Sin(Time * 70.f) * 2.f * Refused;
	const FString Words = View.Words.IsEmpty() ? Art->DisplayName : View.Words;
	const float NameX = X + KeyWidth + NameGap;
	const float NameWidth = static_cast<float>(FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Bold));

	RPGHudPaint::DrawSmear(Painter, FMath::RoundToInt32(X + 0.5f * (KeyWidth + NameGap + NameWidth)), FMath::RoundToInt32(Top) - 6, FMath::RoundToInt32(KeyWidth + NameGap + NameWidth) + 60);
	Painter.KeyPlate(Key, X + KeyWidth * 0.5f, Top);
	if (View.Cooldown > 0.f || View.bHeld)
	{
		// The shade over the key runs out upwards.
		const float Share = View.bHeld && View.Cooldown <= 0.f ? 0.25f : View.Cooldown;
		Painter.Rect(X, Top, KeyWidth, 14.f * Share, RPGArtColor::Shadow.CopyWithNewOpacity(0.7f));
	}
	const FLinearColor Ready = View.Cooldown > 0.f ? RPGArtColor::Disabled : View.bPrimed ? RPGArtColor::Gold : View.Words.IsEmpty() ? RPGArtColor::Muted : RPGArtColor::Cream;
	Painter.Text(Words, NameX, Top + 3.f, ERPGPixelFont::Bold, FMath::Lerp(Ready, RPGArtColor::Red, Refused));

	float Y = Top + RowTop;
	if (View.Most > 0)
	{
		DrawGathered(Painter, View, Color, X, Y, Time);
		Y += PipHeight + 5.f;
	}
	if (View.Charge >= 0.f)
	{
		DrawCharge(Painter, View, Color, X, Y, Time);
		Y += BarHeight + 6.f;
	}
	if (View.bPathsOpen && View.Path.IsNone() && Source->GetPaths().Num() > 0)
	{
		Painter.Text(LOCTEXT("Choose", "Choose its path at a watchfire").ToString(), X, Y + 2.f, ERPGPixelFont::Text, RPGArtColor::Gold.CopyWithNewOpacity(0.85f));
	}
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
