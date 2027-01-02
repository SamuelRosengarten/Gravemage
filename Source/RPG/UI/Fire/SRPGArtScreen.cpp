#include "UI/Fire/SRPGArtScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGKeys.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGAltar.h"

#define LOCTEXT_NAMESPACE "RPGArtScreen"

/** In units. The window fits a screen of 640 by 350. */
namespace RPGArtScreenPrivate
{
	// In the field of RPGAltar.h.
	constexpr int32 SlipWidth = 232;
	constexpr int32 SlipHeight = 284;
	constexpr int32 SlipGap = 26;
	constexpr int32 SlipY = 172;
	constexpr FRPGArtRect BackButton = { 428, 474, 104, 26 };
	constexpr double FlashSeconds = 0.9;

	FLinearColor Tame(const FLinearColor& Color)
	{
		const float Peak = FMath::Max3(Color.R, Color.G, FMath::Max(Color.B, 0.01f));
		return FMath::Lerp(Color * (1.f / Peak), FLinearColor::White, 0.15f).CopyWithNewOpacity(1.f);
	}
}

IRPGArtSource* SRPGArtScreen::FindSource(const UWorld* InWorld)
{
	const APlayerController* Player = InWorld ? InWorld->GetFirstPlayerController() : nullptr;
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (Pawn)
	{
		for (UActorComponent* Component : Pawn->GetComponents())
		{
			if (IRPGArtSource* Source = Cast<IRPGArtSource>(Component))
			{
				return Source->GetArt().ArtId.IsNone() ? nullptr : Source;
			}
		}
	}
	return nullptr;
}

void SRPGArtScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnBack = InArgs._OnBack;
	bPad = InArgs._UsesPad;
	int32 First = 0;
	TArray<FRPGMenuEntry> Menu;
	const IRPGArtSource* Source = FindSource(World.Get());
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	if (Source && Data)
	{
		const FRPGArtView View = Source->GetArt();
		if (const FRPGArtRow* Row = Data->FindArtRow(View.ArtId))
		{
			Art = *Row;
		}
		for (const FName& Id : Source->GetPaths())
		{
			const FRPGArtRow* Row = Data->FindArtRow(Id);
			if (Row && Ways.Num() < 3)
			{
				First = Id == View.Path ? Ways.Num() : First;
				// Always enabled, so that it can be read. Take decides.
				Menu.Add({ FText::FromString(Row->DisplayName), FSimpleDelegate::CreateSP(this, &SRPGArtScreen::Take, Ways.Num()), true });
				Ways.Add(*Row);
			}
		}
	}
	Menu.Add({ LOCTEXT("Back", "Back"), OnBack, true });
	SetupMenu(MoveTemp(Menu), First);
}

void SRPGArtScreen::Take(int32 Index)
{
	const double Now = FSlateApplication::Get().GetCurrentTime();
	IRPGArtSource* Source = FindSource(World.Get());
	if (Source && Ways.IsValidIndex(Index) && Source->ChoosePath(Ways[Index].Id))
	{
		TakenTime = Now;
		PlayCue(TEXT("WaxSealBreaks"));
	}
	else if (Source && Ways.IsValidIndex(Index) && Source->GetArt().Path != Ways[Index].Id)
	{
		RefusedTime = Now;
		PlayCue(TEXT("Denied"));
	}
}

TArray<FRPGArtRect> SRPGArtScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGArtScreenPrivate;
	TArray<FRPGArtRect> Areas;
	const int32 Wide = Ways.Num() * SlipWidth + FMath::Max(0, Ways.Num() - 1) * SlipGap;
	for (int32 Index = 0; Index < Ways.Num(); ++Index)
	{
		Areas.Add(RPGAltar::ToScreen({ (RPGAltar::Width - Wide) / 2 + Index * (SlipWidth + SlipGap), SlipY, SlipWidth, SlipHeight }, Screen));
	}
	Areas.Add(RPGAltar::ToScreen(BackButton, Screen));
	return Areas;
}

void SRPGArtScreen::DrawCard(FRPGArtPainter& Painter, const FRPGArtRect& Area, int32 Index, const FRPGArtView& View) const
{
	using namespace RPGArtScreenPrivate;
	const FRPGArtRow& Way = Ways[Index];
	const bool bChosen = GetSelected() == Index;
	const bool bMine = View.Path == Way.Id;
	const FLinearColor Color = Tame(Way.Color);
	const float Middle = Area.X + Area.W * 0.5f;
	const float Flash = bMine ? FMath::Clamp(1.f - static_cast<float>((FSlateApplication::Get().GetCurrentTime() - TakenTime) / FlashSeconds), 0.f, 1.f) : 0.f;

	// The one that is meant comes closer, and the one that is walked has a light behind it.
	const float Top = Area.Y - (bChosen ? 5.f : 0.f);
	if (bMine || bChosen)
	{
		Painter.Light(Middle, Top + Area.H * 0.5f, 210.f, bMine ? Color : FLinearColor(FColor(255, 150, 60)), (bMine ? 0.3f : 0.16f) + 0.5f * Flash);
	}
	RPGAltar::Slip(Painter, static_cast<float>(Area.X), Top, static_cast<float>(Area.W), static_cast<float>(Area.H));
	Painter.CarvedCentered(bMine ? TEXT("node_Keystone_own") : View.bPathsOpen ? TEXT("node_Keystone_near") : TEXT("node_Keystone_far"), Middle, Top + 44.f, 1.15f);
	Painter.CarvedCentered(TEXT("bough_Class"), Middle, Top + 44.f, 38.f / 64.f, View.bPathsOpen ? FLinearColor::White : FLinearColor(0.3f, 0.27f, 0.29f));

	const int32 Wide = Area.W - 48;
	const ERPGPixelFont Font = FRPGArtPainter::MeasureText(Way.DisplayName, ERPGPixelFont::Title) > Wide ? ERPGPixelFont::Name : ERPGPixelFont::Title;
	Painter.Ink(Way.DisplayName, Middle, Top + 80.f, Font, RPGInk::Black, ERPGTextAlign::Center);
	RPGAltar::InkLine(Painter, Area.X + 34.f, Top + 104.f, Area.W - 68.f);
	const float Y = Painter.InkParagraph(Way.Words, Middle, Top + 112.f, Wide, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Center) + 6.f;
	Painter.InkParagraph(Way.Text, Middle, Y, Wide, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);
	const FText State = bMine ? LOCTEXT("Mine", "You walk this path") : !View.bPathsOpen ? LOCTEXT("Sealed", "Sealed") : LOCTEXT("Take", "Take this path");
	Painter.Ink(State.ToString(), Middle, Top + Area.H - 32.f, ERPGPixelFont::Name, bMine ? RPGInk::Good : !View.bPathsOpen ? RPGInk::Pale : bChosen ? RPGInk::Gold : RPGInk::Pale, ERPGTextAlign::Center);
	if (bMine)
	{
		RPGAltar::Seal(Painter, static_cast<float>(Area.Right()) - 20.f, Top + 16.f, ERPGRarity::Common, 1.f, FMath::Lerp(Color, FLinearColor::White, 0.3f));
	}
}

int32 SRPGArtScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGArtScreenPrivate;
	RPGLetters::FKeepScale KeepScale;
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	RPGAltar::Back(Painter, 0.7f * FMath::Min(1.f, GetAge() * 4.f));
	DrawEmbers(Painter, 26);
	if (IsCovered())
	{
		return Painter.GetLayer();
	}
	const IRPGArtSource* Source = FindSource(World.Get());
	const FRPGArtView View = Source ? Source->GetArt() : FRPGArtView();
	const float Middle = RPGAltar::Width * 0.5f;
	const double Now = FSlateApplication::Get().GetCurrentTime();
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	Painter.SetOpacity(RPGAltar::GetOpening(GetAge()));

	// What the art is, and its key.
	const FString Key = bPad ? RPGKeys::GetPadLabel(ERPGAction::Art) : RPGKeys::GetCapLabel(ERPGAction::Art);
	const float KeyWidth = static_cast<float>(FRPGArtPainter::MeasureKey(Key));
	const float TitleWidth = static_cast<float>(FRPGArtPainter::MeasureText(Art.DisplayName, ERPGPixelFont::Title));
	const float TitleLeft = Middle - 0.5f * (KeyWidth + 10.f + TitleWidth);
	RPGAltar::Soot(Painter, Middle, 88.f, 420.f);
	Painter.KeyPlate(Key, TitleLeft + KeyWidth * 0.5f, 81.f);
	Painter.Text(Art.DisplayName, TitleLeft + KeyWidth + 10.f, 80.f, ERPGPixelFont::Title, RPGArtColor::Title);
	Painter.Paragraph(Art.Text, Middle, 108.f, 560, RPGArtColor::Cream, ERPGPixelFont::Text, ERPGTextAlign::Center);

	const TArray<FRPGArtRect> Areas = GetButtonAreas(Painter.GetSize());
	for (int32 Index = 0; Index < Ways.Num(); ++Index)
	{
		DrawCard(Painter, Areas[Index], Index, View);
	}

	const float Refused = FMath::Clamp(1.f - static_cast<float>(Now - RefusedTime) / 1.6f, 0.f, 1.f);
	const FText Words = Ways.IsEmpty() ? LOCTEXT("None", "This art has no paths yet.")
		: !View.bPathsOpen ? LOCTEXT("Closed", "The paths open when your first boss is dead.") : LOCTEXT("Free", "You can change your mind at any watchfire. It costs nothing.");
	Painter.Text(Words.ToString(), Middle, 148.f, ERPGPixelFont::Text, FMath::Lerp(RPGArtColor::Muted, RPGArtColor::Red, Refused), ERPGTextAlign::Center);
	const int32 Leave = Ways.Num();
	RPGAltar::Button(Painter, Areas[Leave], LOCTEXT("Back", "Back").ToString(), IsHeld(Leave) ? ERPGButtonState::Pressed : GetSelected() == Leave ? ERPGButtonState::Hover : ERPGButtonState::Normal);
	Painter.SetOpacity(1.f);
	RPGAltar::FView Frame;
	Frame.Age = GetAge();
	Frame.Title = LOCTEXT("Title", "The art of your class").ToString();
	RPGAltar::Frame(Painter, Frame);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
