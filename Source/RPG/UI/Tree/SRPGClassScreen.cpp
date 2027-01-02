#include "UI/Tree/SRPGClassScreen.h"

#include "Core/RPGDataSubsystem.h"
#include "Engine/World.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Tree/RPGTreeArt.h"

#define LOCTEXT_NAMESPACE "RPGClassScreen"

/** Everything here is in units of the field, see RPGAltar.h. Tools/UI/mock_altar.py has the same numbers. */
namespace RPGClassScreenPrivate
{
	constexpr int32 Columns = 4;
	/** Eight niches, in two rows. */
	constexpr float NicheScale = 1.12f;
	constexpr int32 NicheX = 44;
	constexpr int32 NicheY = 74;
	constexpr int32 StepX = 134;
	constexpr int32 StepY = 210;
	constexpr int32 NicheWidth = 116;
	/** With the name below. */
	constexpr int32 NicheHeight = 198;
	/** The marked one, large. */
	constexpr float SaintX = 770.f;
	constexpr float SaintY = 62.f;
	constexpr float SaintScale = 1.75f;
	constexpr FRPGArtRect Slip = { 612, 312, 316, 196 };
	constexpr FRPGArtRect BeginButton = { 680, 466, 180, 28 };
	constexpr FRPGArtRect BackButton = { 44, 484, 96, 24 };

	bool IsIn(const FRPGArtRect& Area, const FVector2f& Point)
	{
		return Area.Contains(FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y)));
	}
}

void SRPGClassScreen::Construct(const FArguments& InArgs)
{
	OnChosen = InArgs._OnChosen;
	OnBack = InArgs._OnBack;

	if (const URPGDataSubsystem* Data = URPGDataSubsystem::Get(InArgs._World))
	{
		for (const FName Id : Data->GetClassIds())
		{
			const FRPGClassRow* Row = Data->FindClass(Id);
			if (!Row)
			{
				continue;
			}
			FCard Card;
			Card.Id = Id;
			Card.Name = Row->DisplayName;
			Card.Sentence = Row->Description;
			Card.Weapons = RPGTreeArt::GetWeaponKind(Row->Family);
			Card.Color = Row->Color;
			Card.Level = InArgs._SavedLevels.FindRef(Id);
			Card.bPlayable = Row->bPlayable;
			Cards.Add(MoveTemp(Card));
		}
	}
	// The character that was played last is the likely choice.
	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		if (Cards[Index].Level > 0 && Cards[Index].bPlayable)
		{
			Marked = Index;
			break;
		}
	}
	SetupMenu(TArray<FRPGMenuEntry>(), 0);
}

FRPGArtRect SRPGClassScreen::GetCard(int32 Index)
{
	using namespace RPGClassScreenPrivate;
	return { NicheX + Index % Columns * StepX, NicheY + Index / Columns * StepY, NicheWidth, NicheHeight };
}

int32 SRPGClassScreen::FindCardAt(const FVector2f& Point) const
{
	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		if (RPGClassScreenPrivate::IsIn(GetCard(Index), Point))
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

void SRPGClassScreen::Mark(int32 Index)
{
	if (Cards.IsValidIndex(Index) && Index != Marked)
	{
		Marked = Index;
		PlayCue(TEXT("Hover"));
	}
}

void SRPGClassScreen::Take(int32 Index)
{
	if (Cards.IsValidIndex(Index) && Cards[Index].bPlayable && OnChosen.IsBound())
	{
		PlayCue(TEXT("Click"));
		// Copies, because the delegate may destroy this widget.
		const FName Id = Cards[Index].Id;
		const FOnClassChosen Chosen = OnChosen;
		Chosen.ExecuteIfBound(Id);
	}
}

// --- Input -----------------------------------------------------------------------------------------------------------

FReply SRPGClassScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	return FReply::Handled();
}

FReply SRPGClassScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGClassScreenPrivate;
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
		HeldCard = FindCardAt(Mouse);
		bHeldBack = OnBack.IsBound() && IsIn(BackButton, Mouse);
		bHeldBegin = IsIn(BeginButton, Mouse);
	}
	// The screen covers the game, so nothing goes through. A click gives it the keyboard back.
	return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
}

FReply SRPGClassScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGClassScreenPrivate;
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const int32 Card = HeldCard;
	const bool bBack = bHeldBack && IsIn(BackButton, Mouse);
	const bool bBegin = bHeldBegin && IsIn(BeginButton, Mouse);
	HeldCard = INDEX_NONE;
	bHeldBack = false;
	bHeldBegin = false;
	if (bBack)
	{
		PlayCue(TEXT("Click"));
		const FSimpleDelegate Back = OnBack;
		Back.ExecuteIfBound();
	}
	else if (bBegin)
	{
		Take(Marked);
	}
	else if (Card != INDEX_NONE && Card == FindCardAt(Mouse))
	{
		// The first click shows who it is, and a second one on the same begins.
		if (Card == Marked)
		{
			Take(Card);
		}
		else
		{
			Mark(Card);
		}
	}
	return FReply::Handled();
}

FReply SRPGClassScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGClassScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const int32 Count = Cards.Num();
	int32 Step = 0;
	switch (GetNavigation(InKeyEvent.GetKey()))
	{
	case ENavigation::Up: Step = -RPGClassScreenPrivate::Columns; break;
	case ENavigation::Down: Step = RPGClassScreenPrivate::Columns; break;
	case ENavigation::Left: Step = -1; break;
	case ENavigation::Right: Step = 1; break;
	case ENavigation::Accept:
		if (!InKeyEvent.IsRepeat())
		{
			Take(Marked);
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
	if (Count > 0)
	{
		Mark(((Marked + Step) % Count + Count) % Count);
	}
	return FReply::Handled();
}

// --- Picture ---------------------------------------------------------------------------------------------------------

void SRPGClassScreen::DrawNiche(FRPGArtPainter& Painter, int32 Index) const
{
	using namespace RPGClassScreenPrivate;
	const FCard& Card = Cards[Index];
	const FRPGArtRect Area = GetCard(Index);
	const float Middle = static_cast<float>(Area.CenterX());
	const bool bMarked = Index == Marked;
	const bool bHovered = IsIn(Area, Mouse);
	if (bMarked)
	{
		Painter.Light(Middle, Area.Y + 90.f, 104.f, FLinearColor(FColor(255, 120, 40)), 0.26f);
	}
	RPGAltar::Door(Painter, static_cast<float>(Area.X), static_cast<float>(Area.Y), !Card.bPlayable ? RPGAltar::EDoor::Shut : bMarked ? RPGAltar::EDoor::Lit : RPGAltar::EDoor::Cold, NicheScale);
	const float Light = !Card.bPlayable ? 0.12f : bMarked || bHovered ? 1.f : 0.72f;
	Painter.CarvedCentered(FName(*(TEXT("emblem_") + Card.Id.ToString())), Middle, Area.Y + 92.f, bMarked || bHovered ? 1.5f : 1.42f, FLinearColor(Light, Light, Light, 1.f));
	Painter.Text(Card.Name, Middle, Area.Y + 170.f, ERPGPixelFont::Name, !Card.bPlayable ? RPGArtColor::Disabled : bMarked ? RPGArtColor::Title : RPGArtColor::Cream, ERPGTextAlign::Center);
	if (Card.Level > 0)
	{
		Painter.Text(FText::Format(LOCTEXT("Level", "level {0}"), Card.Level).ToString(), Middle, Area.Y + 185.f, ERPGPixelFont::Text, RPGArtColor::Gold, ERPGTextAlign::Center);
	}
}

void SRPGClassScreen::DrawMarked(FRPGArtPainter& Painter) const
{
	using namespace RPGClassScreenPrivate;
	if (!Cards.IsValidIndex(Marked))
	{
		return;
	}
	const FCard& Card = Cards[Marked];
	const float Middle = static_cast<float>(Slip.CenterX());
	Painter.Light(SaintX, SaintY + 140.f, 210.f, Card.Color.GetClamped(), 0.22f);
	RPGAltar::Door(Painter, SaintX - 52.f * SaintScale, SaintY, Card.bPlayable ? RPGAltar::EDoor::Lit : RPGAltar::EDoor::Shut, SaintScale);
	// Painted from the model where there is one, otherwise its emblem.
	const FName Saint(*(TEXT("saint_") + Card.Id.ToString()));
	const bool bSaint = FRPGAltarArt::Get().Find(Saint) != nullptr;
	const float Light = Card.bPlayable ? 1.f : 0.15f;
	Painter.Light(SaintX, SaintY + 150.f, 84.f, FLinearColor(FColor(255, 170, 90)), 0.3f);
	Painter.CarvedCentered(bSaint ? Saint : FName(*(TEXT("emblem_") + Card.Id.ToString())), SaintX, SaintY + (bSaint ? 178.f : 148.f), bSaint ? 1.3f : 2.3f, FLinearColor(Light, Light, Light, 1.f));

	RPGAltar::Slip(Painter, static_cast<float>(Slip.X), static_cast<float>(Slip.Y), static_cast<float>(Slip.W), static_cast<float>(Slip.H));
	Painter.Ink(Card.Name, Middle, Slip.Y + 24.f, ERPGPixelFont::Title, RPGInk::Black, ERPGTextAlign::Center);
	Painter.Ink(Card.Weapons, Middle, Slip.Y + 47.f, ERPGPixelFont::Bold, RPGInk::Pale, ERPGTextAlign::Center);
	RPGAltar::InkLine(Painter, Slip.X + 40.f, Slip.Y + 62.f, Slip.W - 80.f);
	Painter.InkParagraph(Card.Sentence, Middle, Slip.Y + 72.f, Slip.W - 64, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);
	const FText Label = !Card.bPlayable ? LOCTEXT("Sealed", "Sealed") : Card.Level > 0 ? FText::Format(LOCTEXT("Continue", "Continue, level {0}"), Card.Level) : LOCTEXT("Begin", "Begin");
	// It is what Enter does, so it burns even when the mouse is elsewhere.
	RPGAltar::Button(Painter, BeginButton, Label.ToString(), !Card.bPlayable ? ERPGButtonState::Disabled : bHeldBegin ? ERPGButtonState::Pressed : ERPGButtonState::Hover);
}

int32 SRPGClassScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGClassScreenPrivate;
	RPGLetters::FKeepScale KeepScale;
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const float Open = RPGAltar::GetOpening(GetAge());
	RPGAltar::Back(Painter, Open);
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	Painter.SetOpacity(Open);
	RPGAltar::Boards(Painter, 0.f, 0.f, RPGAltar::Width, RPGAltar::Height);
	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		DrawNiche(Painter, Index);
	}
	DrawMarked(Painter);
	if (OnBack.IsBound())
	{
		RPGAltar::Button(Painter, BackButton, LOCTEXT("Back", "Back").ToString(), IsIn(BackButton, Mouse) ? bHeldBack ? ERPGButtonState::Pressed : ERPGButtonState::Hover : ERPGButtonState::Normal);
	}
	Painter.SetOpacity(1.f);
	RPGAltar::FView Frame;
	Frame.Age = GetAge();
	Frame.Title = LOCTEXT("Title", "Choose your class").ToString();
	Painter.Text(LOCTEXT("Rule", "Your class decides your weapons. Each class has a save of its own.").ToString(), 306.f, 491.f, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
	RPGAltar::Frame(Painter, Frame);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
