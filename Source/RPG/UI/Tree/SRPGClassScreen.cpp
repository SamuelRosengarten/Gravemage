#include "UI/Tree/SRPGClassScreen.h"

#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGPanelSkin.h"
#include "Engine/World.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "UI/Art/RPGPanelCanvas.h"
#include "UI/Tree/RPGTreeArt.h"

#define LOCTEXT_NAMESPACE "RPGClassScreen"

/** Everything here is in units of FRPGPanelCanvas. Tools/UI/tree_mockup.py has the same numbers. */
namespace RPGClassScreenPrivate
{
	constexpr int32 Columns = 4;
	constexpr int32 Gap = 8;
	constexpr int32 MaxCardWidth = 200;
	constexpr int32 MaxCardHeight = 192;
	/** Above and below the cards. */
	constexpr int32 Head = 50;
	constexpr int32 Foot = 34;
	constexpr int32 SentenceLines = 3;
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
	SetupMenu(TArray<FRPGMenuEntry>(), 0, { TEXT("class_emblems.png") });
}

FRPGArtRect SRPGClassScreen::GetCard(const FIntPoint& Screen, int32 Index)
{
	using namespace RPGClassScreenPrivate;
	const int32 Width = FMath::Min(MaxCardWidth, (Screen.X - 16 - (Columns - 1) * Gap) / Columns);
	const int32 Height = FMath::Min(MaxCardHeight, (Screen.Y - Head - Foot - Gap) / 2);
	const int32 Left = (Screen.X - Columns * Width - (Columns - 1) * Gap) / 2;
	const int32 Top = Head + FMath::Max(0, (Screen.Y - Head - Foot - 2 * Height - Gap) / 2);
	return { Left + Index % Columns * (Width + Gap), Top + Index / Columns * (Height + Gap), Width, Height };
}

FRPGArtRect SRPGClassScreen::GetBackButton(const FIntPoint& Screen)
{
	return { GetCard(Screen, 0).X, Screen.Y - 28, 94, 22 };
}

int32 SRPGClassScreen::FindCardAt(const FIntPoint& Screen, const FIntPoint& Point) const
{
	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		if (GetCard(Screen, Index).Contains(Point))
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
	Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
	if (!IsCovered())
	{
		Mark(FindCardAt(RPGTreeArt::GetCanvasSize(MyGeometry), Mouse));
	}
	return FReply::Handled();
}

FReply SRPGClassScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		const FIntPoint Screen = RPGTreeArt::GetCanvasSize(MyGeometry);
		Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
		HeldCard = FindCardAt(Screen, Mouse);
		bHeldBack = OnBack.IsBound() && GetBackButton(Screen).Contains(Mouse);
		Mark(HeldCard);
	}
	// The screen covers the game, so nothing goes through. A click gives it the keyboard back.
	return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
}

FReply SRPGClassScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton)
	{
		return FReply::Handled();
	}
	const FIntPoint Screen = RPGTreeArt::GetCanvasSize(MyGeometry);
	Mouse = RPGTreeArt::GetMouse(MyGeometry, MouseEvent);
	const int32 Card = HeldCard;
	const bool bBack = bHeldBack && GetBackButton(Screen).Contains(Mouse);
	HeldCard = INDEX_NONE;
	bHeldBack = false;
	if (bBack)
	{
		PlayCue(TEXT("Click"));
		const FSimpleDelegate Back = OnBack;
		Back.ExecuteIfBound();
	}
	else if (Card != INDEX_NONE && Card == FindCardAt(Screen, Mouse))
	{
		Take(Card);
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

int32 SRPGClassScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGClassScreenPrivate;
	using RPGPanelSkin::EText;
	using RPGPanelSkin::ETone;
	FRPGPanelCanvas Canvas(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Screen = RPGTreeArt::GetCanvasSize(AllottedGeometry);
	const float Appear = FMath::Clamp(GetAge() * 7.f, 0.f, 1.f);
	const auto Write = [&Canvas](const FString& String, int32 X, int32 Y, EText Style, const FLinearColor& Color)
	{
		RPGPanelSkin::Text(Canvas, String, static_cast<float>(X), static_cast<float>(Y), Style, Color, ERPGTextAlign::Center);
	};
	const FLinearColor Dim = RPGPanelSkin::GetToneColor(ETone::Dim);
	const FLinearColor Off = RPGPanelSkin::GetToneColor(ETone::Off);

	Canvas.Rect(0, 0, Screen.X + 1, Screen.Y + 1, FLinearColor(FColor(12, 11, 18)).CopyWithNewOpacity(0.96f * Appear));
	Write(LOCTEXT("Title", "Choose your class").ToString(), Screen.X / 2, 14, EText::Title, RPGArtColor::Cream);
	Write(LOCTEXT("Rule", "Your class decides your weapons. Each class has a save of its own.").ToString(), Screen.X / 2, 36, EText::Small, Dim);

	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		const FCard& Card = Cards[Index];
		const FRPGArtRect Area = GetCard(Screen, Index);
		const bool bMarked = Index == Marked;
		const FLinearColor Color = Card.bPlayable ? Card.Color : Off;

		// The marked card has a frame in the colour of its class.
		if (bMarked)
		{
			Canvas.Rect(Area.X - 2, Area.Y - 2, Area.W + 4, Area.H + 4, Color);
		}
		Canvas.NineSlice(TEXT("tooltip"), Area.X, Area.Y, Area.W, Area.H, 8);
		Canvas.Rect(Area.X + 3, Area.Y + 3, Area.W - 6, 72, Color.CopyWithNewOpacity(Card.bPlayable ? bMarked ? 0.22f : 0.12f : 0.05f));
		Canvas.Rect(Area.X + 1, Area.Y + 1, Area.W - 2, 2, Color);

		Write(Card.Name, Area.CenterX(), Area.Y + 80, EText::Title, Card.bPlayable ? RPGArtColor::Cream : Off);
		Write(Card.Weapons, Area.CenterX(), Area.Y + 101, EText::Small, Color);
		int32 Y = Area.Y + 116;
		TArray<FString> Lines = RPGPanelSkin::Wrap(Card.Sentence, EText::Body, static_cast<float>(Area.W - 16));
		if (Lines.Num() > SentenceLines)
		{
			Lines.SetNum(SentenceLines);
		}
		for (const FString& Line : Lines)
		{
			Write(Line, Area.CenterX(), Y, EText::Body, Card.bPlayable ? Dim : Off);
			Y += 13;
		}

		const FText Label = !Card.bPlayable ? LOCTEXT("Sealed", "Sealed")
			: Card.Level > 0 ? FText::Format(LOCTEXT("Continue", "Continue, level {0}"), Card.Level) : LOCTEXT("Begin", "Begin");
		RPGPanelSkin::Button(Canvas, static_cast<float>(Area.X + 8), static_cast<float>(Area.Bottom() - 26), static_cast<float>(Area.W - 16), 20.f,
			Label.ToString(), !Card.bPlayable ? RPGPanelSkin::EButton::Disabled
				: bMarked ? RPGPanelSkin::EButton::Hovered : RPGPanelSkin::EButton::Ready);
	}
	if (OnBack.IsBound())
	{
		const FRPGArtRect Back = GetBackButton(Screen);
		RPGPanelSkin::Button(Canvas, static_cast<float>(Back.X), static_cast<float>(Back.Y), static_cast<float>(Back.W), static_cast<float>(Back.H),
			LOCTEXT("Back", "Back").ToString(), Back.Contains(Mouse) ? RPGPanelSkin::EButton::Hovered : RPGPanelSkin::EButton::Ready);
	}

	// The emblems are a picture of their own, over the cards.
	Canvas.Raise();
	for (int32 Index = 0; Index < Cards.Num(); ++Index)
	{
		const FRPGArtRect Area = GetCard(Screen, Index);
		const bool bPlayable = Cards[Index].bPlayable;
		RPGTreeArt::DrawEmblem(OutDrawElements, AllottedGeometry, Canvas.GetLayer(), GetPicture(0), Index,
			FIntPoint(Area.CenterX(), Area.Y + 40), bPlayable ? FLinearColor::White : FLinearColor(0.09f, 0.085f, 0.11f, 1.f));
	}
	return Canvas.GetLayer();
}

#undef LOCTEXT_NAMESPACE
