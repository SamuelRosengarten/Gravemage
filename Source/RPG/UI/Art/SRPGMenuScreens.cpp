#include "UI/Art/SRPGMenuScreens.h"

#include "Core/RPGEventSubsystem.h"
#include "Framework/Application/SlateApplication.h"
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
	constexpr int32 TaglineOffset = 102;
	constexpr int32 ButtonsOffset = 128;
	constexpr int32 TitleEntries = 5;
	constexpr int32 TitleHeight = ButtonsOffset + TitleEntries * ButtonStep;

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
	constexpr int32 CreditsHeight = 380;

	// End screen, from the top of the heading.
	constexpr int32 MessageOffset = 88;
	constexpr int32 StatsOffset = 122;
	constexpr int32 StatsWidth = 300;
	constexpr int32 MaxStats = 6;
	constexpr int32 EndButtonWidth = 136;
	constexpr int32 EndButtonStep = EndButtonWidth + 10;

	/** The pictures of the title are this much larger than the screen on each side. MARGIN in Tools/UI/backdrop.py. */
	const FIntPoint SceneMargin(12, 6);

	/** The places below are those of title() in Tools/UI/backdrop.py. */
	struct FWindowLight
	{
		int32 X;
		int32 Y;
		int32 HalfWidth;
		int32 HalfHeight;
	};
	constexpr FWindowLight CastleWindows[] =
	{
		{ 772, 158, 3, 8 }, { 772, 200, 3, 8 }, { 858, 214, 3, 7 }, { 706, 196, 3, 8 }, { 706, 236, 3, 8 }, { 616, 244, 3, 7 },
		{ 567, 304, 2, 6 }, { 812, 276, 7, 15 }, { 930, 260, 4, 10 }, { 674, 334, 4, 9 }, { 752, 334, 4, 9 }, { 876, 336, 4, 9 }
	};
	const FIntPoint Lanterns[] = { FIntPoint(352, 378), FIntPoint(412, 372), FIntPoint(492, 370), FIntPoint(552, 374) };
	const FIntPoint StaffLight(462, 357);
	const FIntPoint Fires[] = { FIntPoint(44, 476), FIntPoint(902, 474) };
	/** Middle of the moon's path on the water, and the first row of the water. */
	constexpr int32 GlintX = 652;
	constexpr int32 GlintY = 466;

	int32 GetTitleTop(const FIntPoint& Screen)
	{
		return FMath::Max(8, (Screen.Y - TitleHeight) * 2 / 5);
	}

	/** The name and the buttons share this middle line, in the calm left part of the picture. */
	int32 GetTitleCenter(const FIntPoint& Screen, const FString& Name)
	{
		const FRPGUIArt::FSprite* Logo = FRPGUIArt::Get().Find(TEXT("logo"));
		const int32 Width = Logo ? Logo->W : FMath::Max(216, FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Gothic));
		return FMath::Min(FMath::Max(16, Screen.X / 24) + Width / 2, Screen.X / 2);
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

	/** Soft glow of a wand's head, borrowed for lamps. */
	void DrawLamp(FRPGArtPainter& Painter, FName Glow, const FIntPoint& Point, int32 Step, float Alpha)
	{
		const FIntPoint GlowSize = Painter.GetSpriteSize(Glow);
		Painter.SpriteStretched(Glow, Point.X - GlowSize.X * Step / 2, Point.Y - GlowSize.Y * Step / 2, GlowSize.X * Step, GlowSize.Y * Step,
			FLinearColor(1.f, 1.f, 1.f, Alpha));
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
		const int32 X = FMath::RoundToInt32(Column * Size.X + Sway * FMath::Sin(Progress * 9.f + Start * 20.f));
		const int32 Y = FMath::RoundToInt32(Size.Y * (1.05f - 1.1f * Progress));
		const float Glow = FMath::Sin(Progress * UE_PI) * (0.55f + 0.45f * FMath::Sin(Age * 7.f + Start * 40.f));
		const int32 EmberSize = Index % 4 == 0 ? 2 : 1;
		const FLinearColor Color(Index % 3 == 0 ? FColor(255, 96, 150) : FColor(255, 150, 60));
		Painter.Rect(X, Y, EmberSize, EmberSize, Color.CopyWithNewOpacity(FMath::Clamp(Glow, 0.f, 1.f)));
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
		if (bSelected)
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
	SetupMenu(MoveTemp(Menu), First, { TEXT("title_sky.png"), TEXT("title_castle.png"), TEXT("title_front.png") });
}

TArray<FRPGArtRect> SRPGTitleScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGMenuPrivate;
	const int32 Left = GetTitleCenter(Screen, GameName) - ButtonWidth / 2;
	const int32 Top = GetTitleTop(Screen) + ButtonsOffset;
	TArray<FRPGArtRect> Areas;
	for (int32 Index = 0; Index < TitleEntries; ++Index)
	{
		Areas.Add({ Left, Top + Index * ButtonStep, ButtonWidth, ButtonHeight });
	}
	return Areas;
}

void SRPGTitleScreen::DrawScene(FRPGArtPainter& Painter) const
{
	using namespace RPGMenuPrivate;

	const FIntPoint Size = Painter.GetSize();
	const float Time = GetAge();
	Painter.Rect(0, 0, Size.X, Size.Y, RPGArtColor::Shadow);
	const FRPGUIPicture* const Sky = GetPicture(0);
	const FRPGUIPicture* const Castle = GetPicture(1);
	const FRPGUIPicture* const Front = GetPicture(2);
	if (!Sky || !Castle || !Front || !Sky->IsReady())
	{
		Painter.Tile(TEXT("panel_fill"), 0, 0, Size.X, Size.Y);
		return;
	}

	// Near things move more than far ones, with the mouse and by themselves.
	const FVector2f Look = GetGaze() * 0.75f + FVector2f(0.25f * FMath::Sin(Time * 0.13f), 0.25f * FMath::Sin(Time * 0.17f));
	const auto Slide = [&Look](float X, float Y) { return FIntPoint(FMath::RoundToInt32(-Look.X * X), FMath::RoundToInt32(-Look.Y * Y)); };
	const FVector2f Focus(0.6f, 0.5f);
	const auto At = [](const FRPGPicturePlace& Place, const FIntPoint& Point) { return Place.At(Point.X + SceneMargin.X, Point.Y + SceneMargin.Y); };

	const FRPGPicturePlace SkyPlace = Painter.Picture(*Sky, Focus, Slide(2.f, 1.f));

	// Bats circle in front of the moon.
	static const FName Bats[] = { TEXT("title_bat_0"), TEXT("title_bat_1"), TEXT("title_bat_2"), TEXT("title_bat_1") };
	for (int32 Index = 0; Index < 7; ++Index)
	{
		const float Turn = Time * (0.16f + 0.03f * (Index % 3)) + Index * 1.7f;
		const float Reach = 110.f + 34.f * (Index % 4);
		const FIntPoint Point(FMath::RoundToInt32(640.f + Reach * FMath::Cos(Turn)), FMath::RoundToInt32(130.f + Index * 9.f + (26.f + 6.f * (Index % 3)) * FMath::Sin(Turn * 1.7f)));
		// A few beats, then a glide.
		const float Beat = FMath::Frac(Time * 0.45f + Index * 0.37f);
		const int32 Frame = Beat < 0.7f ? FMath::FloorToInt32(Time * 11.f + Index) & 3 : 1;
		const FIntPoint Where = At(SkyPlace, Point);
		Painter.SpriteScaled(Bats[Frame], Where.X - 10 * SkyPlace.Step, Where.Y - 5 * SkyPlace.Step, SkyPlace.Step);
	}
	DrawFog(Painter, TEXT("fog_b"), At(SkyPlace, FIntPoint(0, 338)).Y, 5.f, 0.5f, SkyPlace.Step);

	const FRPGPicturePlace Place = Painter.Picture(*Castle, Focus, Slide(5.f, 2.f));
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(CastleWindows)); ++Index)
	{
		// Candles behind the glass: mostly bright, sometimes low.
		const FWindowLight& Window = CastleWindows[Index];
		const float Dim = FMath::Square(Flicker(Time * (1.1f + 0.2f * (Index % 4)), Index)) * 0.6f;
		const FIntPoint Corner = At(Place, FIntPoint(Window.X - Window.HalfWidth, Window.Y - Window.HalfHeight));
		Painter.Rect(Corner.X, Corner.Y, Window.HalfWidth * 2 * Place.Step, Window.HalfHeight * 2 * Place.Step, RPGArtColor::Shadow.CopyWithNewOpacity(Dim));
	}
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(Lanterns)); ++Index)
	{
		DrawLamp(Painter, TEXT("glow_Fire_32"), At(Place, Lanterns[Index]), Place.Step, 0.25f + 0.5f * Flicker(Time * 2.3f, Index + 20));
	}
	DrawLamp(Painter, TEXT("glow_Frost_40"), At(Place, StaffLight), Place.Step, 0.45f + 0.25f * FMath::Sin(Time * 1.9f));

	// Glints where the moon falls on the water.
	const FRandomStream Random(19);
	for (int32 Index = 0; Index < 34; ++Index)
	{
		const float Depth = Random.FRand();
		const float Spread = 30.f + 64.f * Depth;
		const float Phase = Random.FRand() * 9.f;
		const int32 Length = 2 + Random.RandRange(0, 2 + FMath::RoundToInt32(4.f * Depth));
		const FIntPoint Point(GlintX + FMath::RoundToInt32((Random.FRand() * 2.f - 1.f) * Spread + 3.f * FMath::Sin(Time * 0.7f + Phase)),
			GlintY + FMath::RoundToInt32(Depth * 68.f));
		const float Shine = FMath::Square(FMath::Max(0.f, FMath::Sin(Time * (1.1f + 0.5f * Depth) + Phase)));
		const FIntPoint Where = At(Place, Point);
		Painter.Rect(Where.X, Where.Y, Length * Place.Step, Place.Step, FLinearColor(FColor(255, 168, 128)).CopyWithNewOpacity(0.75f * Shine));
	}
	DrawFog(Painter, TEXT("fog_a"), At(Place, FIntPoint(0, 424)).Y, -7.f, 0.8f, Place.Step);

	const FRPGPicturePlace Near = Painter.Picture(*Front, Focus, Slide(11.f, 5.f));
	static const FName Flames[2][4] =
	{
		{ TEXT("title_fire_l_0"), TEXT("title_fire_l_1"), TEXT("title_fire_l_2"), TEXT("title_fire_l_3") },
		{ TEXT("title_fire_r_0"), TEXT("title_fire_r_1"), TEXT("title_fire_r_2"), TEXT("title_fire_r_3") }
	};
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const FIntPoint Foot = At(Near, Fires[Side]);
		const FName Flame = Flames[Side][(FMath::FloorToInt32(Time * 8.f) + Side) & 3];
		const FIntPoint FlameSize = Painter.GetSpriteSize(Flame);
		DrawLamp(Painter, TEXT("glow_Void_80"), FIntPoint(Foot.X, Foot.Y - 22 * Near.Step), Near.Step, 0.5f + 0.3f * Flicker(Time * 3.f, Side + 40));
		Painter.SpriteScaled(Flame, Foot.X - FlameSize.X / 2 * Near.Step, Foot.Y - FlameSize.Y * Near.Step, Near.Step);
		// Sparks from the bowl.
		const FRandomStream Sparks(31 + Side);
		for (int32 Index = 0; Index < 12; ++Index)
		{
			const float Start = Sparks.FRand();
			const float Drift = Sparks.FRand() * 2.f - 1.f;
			const float Progress = FMath::Frac(Start + Time * (0.16f + 0.16f * Sparks.FRand()));
			const int32 X = FMath::RoundToInt32(Drift * (8.f + 26.f * Progress) + 5.f * FMath::Sin(Progress * 11.f + Start * 30.f));
			const int32 Y = -FMath::RoundToInt32(20.f + 130.f * Progress);
			Painter.Rect(Foot.X + X * Near.Step, Foot.Y + Y * Near.Step, Near.Step, Near.Step,
				FLinearColor(Index % 2 ? FColor(255, 130, 190) : FColor(255, 190, 200)).CopyWithNewOpacity((1.f - Progress) * 0.95f));
		}
	}
	DrawFog(Painter, TEXT("fog_b"), At(Near, FIntPoint(0, 500)).Y, 11.f, 0.55f, Near.Step);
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

	const int32 Middle = GetTitleCenter(Size, GameName);
	const int32 Top = GetTitleTop(Size);
	Painter.SetOpacity((Age - 0.7f) * 1.1f);
	const FIntPoint Logo = Painter.GetSpriteSize(TEXT("logo"));
	if (Logo.X > 0)
	{
		Painter.Sprite(TEXT("logo"), Middle - Logo.X / 2, Top);
	}
	else
	{
		DrawHeading(Painter, GameName, Middle, Top + 20);
	}
	Painter.Text(Tagline, Middle, Top + TaglineOffset, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);

	Painter.SetOpacity((Age - 1.4f) * 2.f);
	DrawButtons(Painter);
	Painter.Text(Version, Size.X - 8, Size.Y - 15, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Right);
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
