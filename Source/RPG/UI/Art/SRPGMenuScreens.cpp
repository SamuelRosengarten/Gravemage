#include "UI/Art/SRPGMenuScreens.h"

#include "Core/RPGEventSubsystem.h"
#include "Framework/Application/SlateApplication.h"
#include "Graphics/RPGSettings.h"
#include "InputCoreTypes.h"
#include "Math/RandomStream.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

#define LOCTEXT_NAMESPACE "RPGMenuScreens"

/** Everything here is in art pixels, see RPGArtPainter.h. */
namespace RPGMenuPrivate
{
	constexpr int32 ButtonWidth = 168;
	constexpr int32 ButtonHeight = 24;
	constexpr int32 ButtonStep = 30;

	// Title screen, from the top of the lettering.
	constexpr float LogoScale = 0.8f;
	constexpr int32 TaglineOffset = 128;
	constexpr int32 ButtonsOffset = 160;
	constexpr int32 TitleEntries = 5;
	constexpr int32 TitleButtonWidth = 190;
	constexpr int32 TitleButtonHeight = 29;
	constexpr int32 TitleButtonStep = 40;
	constexpr int32 TitleHeight = ButtonsOffset + TitleEntries * TitleButtonStep;

	// Pause menu.
	constexpr int32 PauseWidth = 232;
	constexpr int32 PauseEntries = 6;
	constexpr int32 PauseHeight = PauseEntries * ButtonStep + 48;

	// Questions.
	constexpr int32 ConfirmWidth = 320;
	constexpr int32 ConfirmHeight = 132;
	constexpr int32 ConfirmButton = 128;

	// Credits.
	constexpr int32 CreditsWidth = 660;
	constexpr int32 CreditsHeight = 470;

	// End screen, from the top of the heading.
	constexpr int32 MessageOffset = 88;
	constexpr int32 StatsOffset = 122;
	constexpr int32 StatsWidth = 300;
	constexpr int32 MaxStats = 6;
	constexpr int32 EndButtonWidth = 136;
	constexpr int32 EndButtonStep = EndButtonWidth + 10;

	/** The picture of the title was composed in a field of this size, see title() in Tools/UI/mock_work.py. It is shown a little larger, so that its layers can move. */
	constexpr float SceneWidth = 960.f;
	constexpr float SceneHeight = 540.f;
	constexpr float SceneZoom = 1.035f;

	int32 GetTitleTop(const FIntPoint& Screen)
	{
		return FMath::Clamp((Screen.Y - TitleHeight) / 5, 8, 44);
	}

	/** The name and the buttons share this middle line, in the calm left part of the picture. */
	int32 GetTitleCenter(const FIntPoint& Screen)
	{
		return FMath::Min(216, Screen.X / 2);
	}

	FRPGArtRect GetPausePanel(const FIntPoint& Screen)
	{
		return FRPGArtRect::Centered(Screen, PauseWidth, PauseHeight);
	}

	FRPGArtRect GetConfirmPanel(const FIntPoint& Screen)
	{
		return FRPGArtRect::Centered(Screen, ConfirmWidth, ConfirmHeight);
	}

	FRPGArtRect GetCreditsPanel(const FIntPoint& Screen)
	{
		return FRPGArtRect::Centered(Screen, FMath::Min(CreditsWidth, Screen.X - 16), FMath::Min(CreditsHeight, Screen.Y - 16));
	}

	int32 GetStatsHeight(int32 Lines)
	{
		return Lines > 0 ? Lines * 16 + 30 : 0;
	}

	int32 GetEndTop(const FIntPoint& Screen, int32 Lines)
	{
		return FMath::Max(12, (Screen.Y - StatsOffset - GetStatsHeight(Lines) - 40) * 2 / 5);
	}

	/** Large gothic letters, or smaller ones when the text is too long for the screen. */
	void DrawHeading(FRPGArtPainter& Painter, const FString& Text, int32 CenterX, int32 Y)
	{
		if (FRPGArtPainter::MeasureText(Text, ERPGPixelFont::Gothic) <= Painter.GetSize().X - 32)
		{
			Painter.Text(Text, CenterX, Y, ERPGPixelFont::Gothic, RPGArtColor::White, ERPGTextAlign::Center);
		}
		else
		{
			Painter.Text(Text, CenterX, Y + 14, ERPGPixelFont::Title, RPGArtColor::Gold, ERPGTextAlign::Center);
		}
	}

	/** Restless light, 0 to 1. */
	float Flicker(float Time, int32 Seed)
	{
		return FMath::Clamp(0.5f + 0.7f * FMath::PerlinNoise1D(Time + Seed * 17.3f), 0.f, 1.f);
	}
}

// --- Shared ----------------------------------------------------------------------------------------------------------

void SRPGMenuScreen::SetupMenu(TArray<FRPGMenuEntry>&& InEntries, int32 InSelected, const TArray<FString>& PictureFiles)
{
	Entries = MoveTemp(InEntries);
	Selected = InSelected;
	for (const FString& File : PictureFiles)
	{
		Pictures.Add(MakeUnique<FRPGUIPicture>(File));
	}
	StartTime = FSlateApplication::Get().GetCurrentTime();
	// Embers and lights move all the time.
	ForceVolatile(true);
}

void SRPGMenuScreen::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SLeafWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	Gaze += (GazeTarget - Gaze) * FMath::Clamp(InDeltaTime * 2.5f, 0.f, 1.f);
}

FVector2D SRPGMenuScreen::ComputeDesiredSize(float LayoutScaleMultiplier) const
{
	return FVector2D::ZeroVector;
}

float SRPGMenuScreen::GetAge() const
{
	return static_cast<float>(FSlateApplication::Get().GetCurrentTime() - StartTime);
}

void SRPGMenuScreen::DrawEmbers(FRPGArtPainter& Painter, int32 Count) const
{
	// Each one repeats its own path.
	const FIntPoint Size = Painter.GetSize();
	const float Age = GetAge();
	const FRandomStream Random(7);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Start = Random.FRand();
		const float Speed = 0.04f + 0.07f * Random.FRand();
		const float Column = Random.FRand();
		const float Sway = 4.f + 10.f * Random.FRand();
		const float Progress = FMath::Frac(Start + Age * Speed);
		const float X = Column * Size.X + Sway * FMath::Sin(Progress * 9.f + Start * 20.f);
		const float Y = Size.Y * (1.05f - 1.1f * Progress);
		const float Glow = FMath::Sin(Progress * UE_PI) * (0.55f + 0.45f * FMath::Sin(Age * 7.f + Start * 40.f));
		const float EmberSize = Index % 4 == 0 ? 6.f : 3.5f;
		const FLinearColor Color(Index % 3 == 0 ? FColor(255, 96, 150) : FColor(255, 150, 60));
		Painter.SpriteStretched(TEXT("halo"), X - EmberSize * 0.5f, Y - EmberSize * 0.5f, EmberSize, EmberSize, Color.CopyWithNewOpacity(FMath::Clamp(Glow, 0.f, 1.f)));
	}
}

void SRPGMenuScreen::DrawFog(FRPGArtPainter& Painter, FName Sprite, int32 Y, float Speed, float Alpha, int32 Scale) const
{
	const FIntPoint Strip = Painter.GetSpriteSize(Sprite) * Scale;
	if (Strip.X <= 0)
	{
		return;
	}
	int32 Shift = FMath::FloorToInt32(GetAge() * Speed) % Strip.X;
	if (Shift > 0)
	{
		Shift -= Strip.X;
	}
	for (int32 X = Shift; X < Painter.GetSize().X; X += Strip.X)
	{
		Painter.SpriteStretched(Sprite, X, Y, Strip.X, Strip.Y, FLinearColor(1.f, 1.f, 1.f, Alpha));
	}
}

void SRPGMenuScreen::DrawButtons(FRPGArtPainter& Painter) const
{
	const TArray<FRPGArtRect> Areas = GetButtonAreas(Painter.GetSize());
	for (int32 Index = 0; Index < FMath::Min(Areas.Num(), Entries.Num()); ++Index)
	{
		const FRPGArtRect& Area = Areas[Index];
		const bool bEnabled = Entries[Index].IsEnabled();
		const bool bSelected = bEnabled && Index == Selected && AreButtonsActive();
		const ERPGButtonState State = !bEnabled ? ERPGButtonState::Disabled
			: bSelected && Index == Pressed ? ERPGButtonState::Pressed
			: bSelected ? ERPGButtonState::Hover : ERPGButtonState::Normal;
		Painter.Button(Area, Entries[Index].Label.ToString(), State);
		if (bSelected && !Painter.HasCarved())
		{
			Painter.SpriteCentered(TEXT("arrow"), Area.X + 13, Area.Y + Area.H / 2);
		}
	}
}

void SRPGMenuScreen::PlayCue(FName Cue) const
{
	if (const UObject* Context = SoundContext.Get())
	{
		URPGEventSubsystem::PlayCue(Context, Cue);
	}
}

void SRPGMenuScreen::Select(int32 Index)
{
	if (Index != Selected || !AreButtonsActive())
	{
		PlayCue(TEXT("Hover"));
	}
	Selected = Index;
}

int32 SRPGMenuScreen::FindButton(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const
{
	const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const TArray<FRPGArtRect> Areas = GetButtonAreas(FRPGArtPainter::GetArtSize(MyGeometry));
	for (int32 Index = 0; Index < FMath::Min(Areas.Num(), Entries.Num()); ++Index)
	{
		if (Areas[Index].Contains(Mouse) && Entries[Index].IsEnabled())
		{
			return Index;
		}
	}
	return INDEX_NONE;
}

void SRPGMenuScreen::MoveSelection(int32 Step)
{
	int32 Next = Selected;
	for (int32 Tries = 0; Tries < Entries.Num(); ++Tries)
	{
		Next = (Next + Step + Entries.Num()) % Entries.Num();
		if (Entries[Next].IsEnabled())
		{
			Select(Next);
			return;
		}
	}
}

void SRPGMenuScreen::Choose(int32 Index)
{
	if (Entries.IsValidIndex(Index) && Entries[Index].IsEnabled())
	{
		PlayCue(TEXT("Click"));
		// A copy, because the delegate may destroy this widget.
		const FSimpleDelegate OnChosen = Entries[Index].OnChosen;
		OnChosen.ExecuteIfBound();
	}
}

SRPGMenuScreen::ENavigation SRPGMenuScreen::GetNavigation(const FKey& Key)
{
	if (Key == EKeys::Up || Key == EKeys::W || Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_LeftStick_Up)
	{
		return ENavigation::Up;
	}
	if (Key == EKeys::Down || Key == EKeys::S || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_LeftStick_Down)
	{
		return ENavigation::Down;
	}
	if (Key == EKeys::Left || Key == EKeys::A || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_LeftStick_Left)
	{
		return ENavigation::Left;
	}
	if (Key == EKeys::Right || Key == EKeys::D || Key == EKeys::Gamepad_DPad_Right || Key == EKeys::Gamepad_LeftStick_Right)
	{
		return ENavigation::Right;
	}
	if (Key == EKeys::Enter || Key == EKeys::SpaceBar || Key == EKeys::Gamepad_FaceButton_Bottom)
	{
		return ENavigation::Accept;
	}
	return ENavigation::None;
}

FReply SRPGMenuScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition())) / FVector2f(MyGeometry.GetLocalSize()).ComponentMax(FVector2f(1.f, 1.f));
	GazeTarget = FVector2f(FMath::Clamp(Local.X * 2.f - 1.f, -1.f, 1.f), FMath::Clamp(Local.Y * 2.f - 1.f, -1.f, 1.f));

	const int32 Index = bCovered ? INDEX_NONE : FindButton(MyGeometry, MouseEvent);
	if (Index != INDEX_NONE)
	{
		Select(Index);
	}
	return FReply::Handled();
}

FReply SRPGMenuScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Pressed = FindButton(MyGeometry, MouseEvent);
		if (Pressed != INDEX_NONE)
		{
			Select(Pressed);
		}
	}
	// The menu covers the game, so nothing goes through. A click gives the keyboard back to the menu.
	return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
}

FReply SRPGMenuScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		const int32 Released = FindButton(MyGeometry, MouseEvent);
		const bool bChosen = Released != INDEX_NONE && Released == Pressed;
		Pressed = INDEX_NONE;
		if (bChosen)
		{
			Choose(Released);
		}
	}
	return FReply::Handled();
}

FReply SRPGMenuScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

void SRPGMenuScreen::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	Pressed = INDEX_NONE;
}

FReply SRPGMenuScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	switch (GetNavigation(InKeyEvent.GetKey()))
	{
	case ENavigation::Up:
	case ENavigation::Left:
		MoveSelection(-1);
		return FReply::Handled();
	case ENavigation::Down:
	case ENavigation::Right:
		MoveSelection(1);
		return FReply::Handled();
	case ENavigation::Accept:
		if (!InKeyEvent.IsRepeat())
		{
			Choose(Selected);
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
}

// --- Title screen ----------------------------------------------------------------------------------------------------

void SRPGTitleScreen::Construct(const FArguments& InArgs)
{
	GameName = InArgs._GameName;
	Tagline = InArgs._Tagline;
	Version = InArgs._Version;

	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("NewGame", "New game"), InArgs._OnNewGame, true });
	Menu.Add({ LOCTEXT("Continue", "Continue"), InArgs._OnContinue, InArgs._HasSave });
	Menu.Add({ LOCTEXT("Settings", "Settings"), InArgs._OnSettings, true });
	Menu.Add({ LOCTEXT("Credits", "Credits"), InArgs._OnCredits, true });
	Menu.Add({ LOCTEXT("Quit", "Quit"), InArgs._OnQuit, true });
	const int32 First = Menu[1].IsEnabled() ? 1 : 0;
	SetupMenu(MoveTemp(Menu), First, { TEXT("title_sky.jpg"), TEXT("title_lady.png"), TEXT("title_castle.png"), TEXT("title_front.png") });
}

TArray<FRPGArtRect> SRPGTitleScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const int32 Left = GetTitleCenter(Screen) - TitleButtonWidth / 2;
	const int32 Top = GetTitleTop(Screen) + ButtonsOffset;
	TArray<FRPGArtRect> Areas;
	for (int32 Index = 0; Index < TitleEntries; ++Index)
	{
		Areas.Add({ Left, Top + Index * TitleButtonStep, TitleButtonWidth, TitleButtonHeight });
	}
	return Areas;
}

void SRPGTitleScreen::DrawScene(FRPGArtPainter& Painter) const
{
	using namespace RPGMenuPrivate;

	const FIntPoint Size = Painter.GetSize();
	const float Time = GetAge();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow);

	// The field covers the whole screen, whatever its shape. Near things move more than far ones, with the mouse and by themselves.
	const float Scale = FMath::Max(Size.X / SceneWidth, Size.Y / SceneHeight) * SceneZoom;
	const FVector2f Look = GetGaze() * 0.7f + FVector2f(0.3f * FMath::Sin(Time * 0.13f), 0.3f * FMath::Sin(Time * 0.17f));
	const auto At = [&](float X, float Y, float Depth)
	{
		return FVector2f(Size) * 0.5f + FVector2f(X - SceneWidth * 0.5f, Y - SceneHeight * 0.5f) * Scale - FVector2f(Look.X, Look.Y * 0.45f) * (Depth * Scale);
	};
	const auto Draw = [&](int32 Which, float X, float Y, float Width, float Height, float Depth)
	{
		if (const FRPGUIPicture* const Layer = GetPicture(Which))
		{
			const FVector2f Corner = At(X, Y, Depth);
			Painter.Sheet(*Layer, Corner.X, Corner.Y, Width * Scale, Height * Scale);
		}
	};
	const auto Glow = [&](float X, float Y, float Depth, float Radius, const FColor& Color, float Strength)
	{
		const FVector2f Point = At(X, Y, Depth);
		Painter.Light(Point.X, Point.Y, Radius * Scale, FLinearColor(Color), Strength);
	};
	/** Mist that drifts past between two layers. */
	const auto Mist = [&](float Y, float Depth, float Speed, const FColor& Color, float Strength, int32 Seed)
	{
		const FRandomStream Random(Seed);
		constexpr float Path = SceneWidth + 400.f;
		for (int32 Index = 0; Index < 8; ++Index)
		{
			const float X = FMath::Frac(Random.FRand() * 0.06f + Index / 8.f + Time * Speed / Path) * Path - 200.f;
			Glow(X, Y + Random.FRandRange(-16.f, 16.f) + 5.f * FMath::Sin(Time * 0.21f + Index), Depth, Random.FRandRange(90.f, 150.f), Color, Strength * Random.FRandRange(0.6f, 1.f));
		}
	};

	Draw(0, 0.f, 0.f, SceneWidth, SceneHeight, 2.f);
	Glow(640.f, 176.f, 2.f, 330.f, FColor(255, 60, 30), 0.07f + 0.05f * FMath::Sin(Time * 0.5f));
	// She breathes, and her halo with her.
	const float Breath = FMath::Sin(Time * 0.62f);
	Draw(1, 320.f - 1.6f * Breath, 14.f - 2.5f * Breath, 640.f + 3.2f * Breath, 500.f + 2.5f * Breath, 4.f);
	Glow(634.f, 168.f, 4.f, 120.f, FColor(255, 90, 40), 0.10f + 0.07f * Breath);
	Glow(640.f, 430.f, 5.f, 330.f, FColor(92, 18, 14), 0.8f);
	Mist(404.f, 5.f, 5.f, FColor(120, 28, 24), 0.22f, 11);
	Draw(2, 0.f, 262.f, SceneWidth, 260.f, 6.5f);
	for (int32 Index = 0; Index < 5; ++Index)
	{
		// Somebody is at home.
		const float X = 498.f + Index * 74.f;
		Glow(X, 384.f - 22.f * (Index % 2), 6.5f, 30.f, FColor(255, 150, 60), 0.10f + 0.16f * Flicker(Time * 1.7f, Index));
	}
	Mist(478.f, 8.f, -8.f, FColor(74, 18, 24), 0.34f, 23);
	Draw(3, 0.f, 110.f, SceneWidth, 440.f, 11.f);
	Glow(467.f, 373.f, 11.f, 46.f, FColor(214, 110, 255), 0.36f + 0.12f * FMath::Sin(Time * 1.9f));
	Glow(553.f, 441.f, 11.f, 34.f, FColor(255, 160, 70), 0.18f + 0.26f * Flicker(Time * 2.3f, 30));
	Mist(536.f, 13.f, 13.f, FColor(20, 8, 14), 0.5f, 37);
	// Calm behind the name and the buttons
	Painter.Light(150.f, Size.Y * 0.46f, 480.f, FLinearColor(FColor(4, 3, 8)), 0.85f);
	DrawEmbers(Painter, 30);
}

int32 SRPGTitleScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGMenuPrivate;

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	const float Age = GetAge();
	DrawScene(Painter);
	if (IsCovered())
	{
		return Painter.GetLayer();
	}

	const int32 Middle = GetTitleCenter(Size);
	const int32 Top = GetTitleTop(Size);
	Painter.SetOpacity((Age - 0.7f) * 1.1f);
	if (Painter.HasCarved())
	{
		const float Scale = FMath::Min(LogoScale, 2.f * (Middle - 8) / FRPGAltarArt::Get().GetSize(TEXT("logo")).X);
		Painter.CarvedCentered(TEXT("logo"), static_cast<float>(Middle), Top + 60.f, Scale);
	}
	else
	{
		DrawHeading(Painter, GameName, Middle, Top + 20);
	}
	if (!Tagline.IsEmpty())
	{
		Painter.Text(Tagline, Middle, Top + TaglineOffset, ERPGPixelFont::Text, RPGArtColor::Title, ERPGTextAlign::Center);
	}

	Painter.SetOpacity((Age - 1.4f) * 2.f);
	DrawButtons(Painter);
	Painter.Text(Version, Size.X - 8, Size.Y - 15, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Right);
	if (URPGSettings::HasDlss())
	{
		Painter.Text(LOCTEXT("Nvidia", "NVIDIA RTX").ToString(), 8, Size.Y - 15, ERPGPixelFont::Text, RPGArtColor::Muted);
	}
	Painter.SetOpacity(1.f);
	return Painter.GetLayer();
}

// --- Pause -----------------------------------------------------------------------------------------------------------

void SRPGPauseMenu::Construct(const FArguments& InArgs)
{
	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("Resume", "Resume"), InArgs._OnResume, true });
	Menu.Add({ LOCTEXT("PauseMap", "Map"), InArgs._OnMap, true });
	Menu.Add({ LOCTEXT("PauseUpgrades", "Upgrades"), InArgs._OnUpgrades, true });
	Menu.Add({ LOCTEXT("PauseSettings", "Settings"), InArgs._OnSettings, true });
	Menu.Add({ LOCTEXT("PauseTitle", "Title screen"), InArgs._OnTitleScreen, true });
	Menu.Add({ LOCTEXT("PauseQuit", "Quit"), InArgs._OnQuit, true });
	SetupMenu(MoveTemp(Menu), 0);
}

TArray<FRPGArtRect> SRPGPauseMenu::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const FRPGArtRect Panel = GetPausePanel(Screen);
	TArray<FRPGArtRect> Areas;
	for (int32 Index = 0; Index < PauseEntries; ++Index)
	{
		Areas.Add({ Panel.CenterX() - ButtonWidth / 2, Panel.Y + 30 + Index * ButtonStep, ButtonWidth, ButtonHeight });
	}
	return Areas;
}

int32 SRPGPauseMenu::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.62f * FMath::Clamp(GetAge() * 7.f, 0.f, 1.f)));
	if (!IsCovered())
	{
		Painter.Window(RPGMenuPrivate::GetPausePanel(Size), LOCTEXT("PausePlate", "Paused").ToString());
		DrawButtons(Painter);
	}
	return Painter.GetLayer();
}

// --- Questions -------------------------------------------------------------------------------------------------------

void SRPGConfirmMenu::Construct(const FArguments& InArgs)
{
	Title = InArgs._Title.ToString();
	Message = InArgs._Message.ToString();
	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ InArgs._ConfirmLabel, InArgs._OnConfirm, true });
	Menu.Add({ InArgs._CancelLabel, InArgs._OnCancel, true });
	SetupMenu(MoveTemp(Menu), 1);
}

TArray<FRPGArtRect> SRPGConfirmMenu::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const FRPGArtRect Panel = GetConfirmPanel(Screen);
	const int32 Y = Panel.Bottom() - ButtonHeight - 18;
	return { { Panel.CenterX() - ConfirmButton - 6, Y, ConfirmButton, ButtonHeight }, { Panel.CenterX() + 6, Y, ConfirmButton, ButtonHeight } };
}

int32 SRPGConfirmMenu::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.45f));
	const FRPGArtRect Page = Painter.Window(RPGMenuPrivate::GetConfirmPanel(Size), Title);
	Painter.Paragraph(Message, Page.CenterX(), Page.Y + 10, Page.W - 20, RPGArtColor::Cream, ERPGPixelFont::Text, ERPGTextAlign::Center);
	DrawButtons(Painter);
	return Painter.GetLayer();
}

// --- Credits ---------------------------------------------------------------------------------------------------------

void SRPGCreditsScreen::Construct(const FArguments& InArgs)
{
	FFileHelper::LoadFileToStringArray(Lines, *(FPaths::ProjectContentDir() / TEXT("Data/Credits.txt")));
	if (URPGSettings::HasDlss())
	{
		Lines.Insert({
			LOCTEXT("NvidiaPart", "This copy includes NVIDIA DLSS. \u00A9 2026 NVIDIA Corporation. All rights reserved.").ToString(),
			LOCTEXT("NvidiaMarks", "NVIDIA, NVIDIA RTX and DLSS are trademarks of NVIDIA Corporation, which does not sponsor or endorse this game.").ToString(),
			FString() }, 0);
	}
	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("CreditsBack", "Back"), InArgs._OnBack, true });
	SetupMenu(MoveTemp(Menu), 0);
}

TArray<FRPGArtRect> SRPGCreditsScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const FRPGArtRect Panel = GetCreditsPanel(Screen);
	return { { Panel.CenterX() - ConfirmButton / 2, Panel.Bottom() - ButtonHeight - 18, ConfirmButton, ButtonHeight } };
}

int32 SRPGCreditsScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.45f));
	const FRPGArtRect Page = Painter.Window(RPGMenuPrivate::GetCreditsPanel(Size), LOCTEXT("CreditsTitle", "Credits").ToString());
	int32 Y = Page.Y + 10;
	for (const FString& Line : Lines)
	{
		Y += Line.IsEmpty() ? 10
			: Painter.Paragraph(Line, Page.CenterX(), Y, Page.W - 20, RPGArtColor::Cream, ERPGPixelFont::Text, ERPGTextAlign::Center);
	}
	DrawButtons(Painter);
	return Painter.GetLayer();
}

// --- End of the demo -------------------------------------------------------------------------------------------------

void SRPGDemoEndScreen::Construct(const FArguments& InArgs)
{
	Heading = (InArgs._Heading.IsEmpty() ? LOCTEXT("EndHeading", "The demo ends") : InArgs._Heading).ToString();
	Message = (InArgs._Message.IsEmpty() ? LOCTEXT("EndMessage", "The castle is quiet. Most of its owner is still in the courtyard.") : InArgs._Message).ToString();
	Stats = InArgs._Stats;
	if (Stats.Num() > RPGMenuPrivate::MaxStats)
	{
		Stats.SetNum(RPGMenuPrivate::MaxStats);
	}

	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("KeepPlaying", "Keep playing"), InArgs._OnKeepPlaying, true });
	Menu.Add({ LOCTEXT("TitleScreen", "Title screen"), InArgs._OnTitleScreen, true });
	Menu.Add({ LOCTEXT("QuitDemo", "Quit"), InArgs._OnQuit, true });
	const int32 First = Menu[0].IsEnabled() ? 0 : 1;
	SetupMenu(MoveTemp(Menu), First, { TEXT("end_back.png") });
}

TArray<FRPGArtRect> SRPGDemoEndScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const int32 Left = Screen.X / 2 - (EndButtonStep * 3 - 10) / 2;
	const int32 Top = GetEndTop(Screen, Stats.Num()) + StatsOffset + GetStatsHeight(Stats.Num()) + 14;
	TArray<FRPGArtRect> Areas;
	for (int32 Index = 0; Index < 3; ++Index)
	{
		Areas.Add({ Left + Index * EndButtonStep, Top, EndButtonWidth, ButtonHeight });
	}
	return Areas;
}

int32 SRPGDemoEndScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGMenuPrivate;

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	const int32 Middle = Size.X / 2;
	const int32 Top = GetEndTop(Size, Stats.Num());
	const float Age = GetAge();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow);
	if (const FRPGUIPicture* Courtyard = GetPicture(0))
	{
		Painter.Picture(*Courtyard);
	}
	DrawFog(Painter, TEXT("fog_a"), Size.Y - 120, 5.f, 0.45f);
	DrawFog(Painter, TEXT("fog_b"), Size.Y - 60, -8.f, 0.55f);
	DrawEmbers(Painter, 34);
	if (IsCovered())
	{
		return Painter.GetLayer();
	}
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow.CopyWithNewOpacity(0.3f));

	Painter.SetOpacity((Age - 0.4f) * 1.2f);
	DrawHeading(Painter, Heading, Middle, Top);
	Painter.Flourish(Middle, Top + 58);
	Painter.Paragraph(Message, Middle, Top + MessageOffset, FMath::Min(420, Size.X - 32), RPGArtColor::Cream, ERPGPixelFont::Text, ERPGTextAlign::Center);

	if (Stats.Num() > 0)
	{
		const FRPGArtRect Page = { Middle - StatsWidth / 2, Top + StatsOffset, StatsWidth, GetStatsHeight(Stats.Num()) };
		Painter.SetOpacity((Age - 0.9f) * 1.6f);
		Painter.Panel(Page);
		for (int32 Index = 0; Index < Stats.Num(); ++Index)
		{
			// One line after the other.
			Painter.SetOpacity((Age - 1.3f - Index * 0.2f) * 4.f);
			const int32 Y = Page.Y + 19 + Index * 16;
			Painter.Text(Stats[Index].Key.ToString(), Page.X + 20, Y, ERPGPixelFont::Text, RPGArtColor::Muted);
			Painter.Text(Stats[Index].Value.ToString(), Page.Right() - 20, Y, ERPGPixelFont::Bold, RPGArtColor::Gold, ERPGTextAlign::Right);
		}
	}

	Painter.SetOpacity((Age - 1.2f) * 2.f);
	DrawButtons(Painter);
	Painter.SetOpacity(1.f);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
