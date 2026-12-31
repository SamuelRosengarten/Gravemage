#include "UI/Art/SRPGSettingsScreen.h"

#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "Graphics/RPGSettings.h"
#include "InputCoreTypes.h"
#include "Kismet/KismetSystemLibrary.h"

#define LOCTEXT_NAMESPACE "RPGSettingsScreen"

/** Everything here is in art pixels, see RPGArtPainter.h. */
namespace RPGSettingsScreenPrivate
{
	constexpr int32 PanelWidth = 440;
	constexpr int32 PanelHeight = 226;
	constexpr int32 RowTop = 38;
	constexpr int32 RowStep = 27;
	constexpr int32 RowHeight = 24;
	constexpr int32 ControlWidth = 190;
	constexpr int32 ArrowWidth = 22;
	constexpr int32 PercentWidth = 40;
	constexpr int32 TabWidth = 88;
	constexpr int32 TabStep = 92;
	constexpr int32 ButtonWidth = 122;
	constexpr int32 ButtonHeight = 24;
	constexpr int32 ButtonStep = ButtonWidth + 10;

	constexpr float FrameLimits[] = { 30.f, 60.f, 90.f, 120.f, 144.f, 165.f, 240.f, 0.f };

	/** Nearest entry of the list. 0 is no limit, the last entry. */
	int32 FindFrameLimit(float Limit)
	{
		int32 Best = static_cast<int32>(UE_ARRAY_COUNT(FrameLimits)) - 1;
		for (int32 Index = 0; Limit > 0.f && Index < static_cast<int32>(UE_ARRAY_COUNT(FrameLimits)) - 1; ++Index)
		{
			if (FrameLimits[Best] <= 0.f || FMath::Abs(FrameLimits[Index] - Limit) < FMath::Abs(FrameLimits[Best] - Limit))
			{
				Best = Index;
			}
		}
		return Best;
	}

	int32 Cycle(int32 Value, int32 Step, int32 Count)
	{
		return Count > 0 ? (Value + Step + Count) % Count : 0;
	}
}

void SRPGSettingsScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnHintsReset = InArgs._OnHintsReset;
	ReadWindow();
	BuildPages();

	TArray<FRPGMenuEntry> Menu;
	Menu.Add({ LOCTEXT("Defaults", "Defaults"), FSimpleDelegate::CreateSP(this, &SRPGSettingsScreen::RestoreDefaults), true });
	Menu.Add({ LOCTEXT("Apply", "Apply"), FSimpleDelegate::CreateSP(this, &SRPGSettingsScreen::ApplyWindow),
		TAttribute<bool>::CreateSP(this, &SRPGSettingsScreen::IsWindowChanged) });
	Menu.Add({ LOCTEXT("Back", "Back"), InArgs._OnBack, true });
	SetupMenu(MoveTemp(Menu), 2);
}

// --- What can be set -------------------------------------------------------------------------------------------------

SRPGSettingsScreen::FRow SRPGSettingsScreen::MakeSlider(const FText& Label, float& Value, float Min, float Max, TFunction<void()> Apply)
{
	// The settings object lives as long as the game, so its values can be bound directly.
	float* const Bound = &Value;
	FRow Slider;
	Slider.Label = Label;
	Slider.GetText = [Bound]() { return FText::FromString(FString::Printf(TEXT("%d%%"), FMath::RoundToInt32(*Bound * 100.f))); };
	Slider.GetFraction = [Bound, Min, Max]() { return (*Bound - Min) / (Max - Min); };
	Slider.SetFraction = [Bound, Min, Max, Apply](float Fraction)
	{
		// Steps of 5 percent.
		const float Wanted = FMath::Clamp(FMath::RoundToFloat(FMath::Lerp(Min, Max, Fraction) * 20.f) / 20.f, Min, Max);
		if (!FMath::IsNearlyEqual(Wanted, *Bound, 0.001f))
		{
			*Bound = Wanted;
			Apply();
		}
	};
	Slider.Change = [Bound, Min, Max, Apply](int32 Step)
	{
		*Bound = FMath::Clamp(FMath::RoundToFloat(*Bound * 20.f + Step) / 20.f, Min, Max);
		Apply();
	};
	return Slider;
}

SRPGSettingsScreen::FRow SRPGSettingsScreen::MakeChoice(const FText& Label, TFunction<FText()> GetText, TFunction<void(int32)> Change)
{
	FRow Choice;
	Choice.Label = Label;
	Choice.GetText = MoveTemp(GetText);
	Choice.Change = MoveTemp(Change);
	return Choice;
}

void SRPGSettingsScreen::BuildPages()
{
	using namespace RPGSettingsScreenPrivate;

	URPGSettings* const Settings = &URPGSettings::Get();
	const TWeakObjectPtr<UWorld> WeakWorld = World;
	const auto SaveSound = [Settings]() { Settings->ApplySound(); Settings->Save(); };
	const auto SaveGame = [Settings, WeakWorld]() { Settings->ApplyGame(WeakWorld.Get()); Settings->Save(); };

	FPage& Sound = Pages.AddDefaulted_GetRef();
	Sound.Name = LOCTEXT("Sound", "Sound");
	Sound.Rows.Add(MakeSlider(LOCTEXT("Master", "Everything"), Settings->MasterVolume, 0.f, 1.f, SaveSound));
	Sound.Rows.Add(MakeSlider(LOCTEXT("Music", "Music"), Settings->MusicVolume, 0.f, 1.f, SaveSound));
	Sound.Rows.Add(MakeSlider(LOCTEXT("Effects", "Effects"), Settings->EffectsVolume, 0.f, 1.f, SaveSound));

	FPage& Picture = Pages.AddDefaulted_GetRef();
	Picture.Name = LOCTEXT("Picture", "Picture");
	Picture.Rows.Add(MakeChoice(LOCTEXT("Preset", "Quality"),
		[Settings]() { return URPGSettings::GetPresetNames()[Settings->Preset]; },
		[Settings](int32 Step)
		{
			Settings->Preset = Cycle(Settings->Preset, Step, URPGSettings::GetPresetNames().Num());
			Settings->ApplyPreset();
			Settings->Save();
		}));
	Picture.Rows.Add(MakeChoice(LOCTEXT("Upscaler", "Upscaler"),
		[Settings]() { return URPGSettings::GetUpscalerNames()[Settings->GetUpscaler()]; },
		[Settings](int32 Step)
		{
			const int32 Count = URPGSettings::GetUpscalerNames().Num();
			int32 Next = Settings->GetUpscaler();
			do
			{
				Next = Cycle(Next, Step, Count);
			}
			while (!URPGSettings::IsUpscalerAvailable(Next));
			Settings->Upscaler = Next;
			Settings->ApplyUpscaler();
			Settings->Save();
		}));
	Picture.Rows.Add(MakeChoice(LOCTEXT("PixelLook", "Pixel look"),
		[Settings]() { return URPGSettings::GetPixelLookNames()[Settings->PixelLook]; },
		[Settings](int32 Step)
		{
			Settings->PixelLook = Cycle(Settings->PixelLook, Step, URPGSettings::GetPixelLookNames().Num());
			Settings->ApplyPixelLook();
			Settings->Save();
		}));
	Picture.Rows.Add(MakeSlider(LOCTEXT("Brightness", "Brightness of effects"), Settings->EffectBrightness, 0.3f, 1.5f, SaveGame));

	FPage& Screen = Pages.AddDefaulted_GetRef();
	Screen.Name = LOCTEXT("Screen", "Screen");
	Screen.Rows.Add(MakeChoice(LOCTEXT("WindowMode", "Window"),
		[this]()
		{
			return WindowMode == EWindowMode::Fullscreen ? LOCTEXT("Fullscreen", "Full screen")
				: WindowMode == EWindowMode::Windowed ? LOCTEXT("Windowed", "Window") : LOCTEXT("Borderless", "Borderless");
		},
		[this](int32 Step) { WindowMode = static_cast<EWindowMode::Type>(Cycle(static_cast<int32>(WindowMode), Step, 3)); }));
	Screen.Rows.Add(MakeChoice(LOCTEXT("Resolution", "Resolution"),
		[this]() { return FText::FromString(FString::Printf(TEXT("%d x %d"), Resolution.X, Resolution.Y)); },
		[this](int32 Step)
		{
			if (Resolutions.Num() > 0)
			{
				Resolution = Resolutions[Cycle(FMath::Max(0, Resolutions.Find(Resolution)), Step, Resolutions.Num())];
			}
		}));
	Screen.Rows.Add(MakeChoice(LOCTEXT("VSync", "Vertical sync"),
		[]()
		{
			const UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings();
			return Engine && Engine->IsVSyncEnabled() ? LOCTEXT("On", "On") : LOCTEXT("Off", "Off");
		},
		[](int32)
		{
			if (UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings())
			{
				Engine->SetVSyncEnabled(!Engine->IsVSyncEnabled());
				Engine->ApplyNonResolutionSettings();
				Engine->SaveSettings();
			}
		}));
	Screen.Rows.Add(MakeChoice(LOCTEXT("FrameLimit", "Frame limit"),
		[]()
		{
			const UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings();
			const float Limit = FrameLimits[FindFrameLimit(Engine ? Engine->GetFrameRateLimit() : 0.f)];
			return Limit > 0.f ? FText::FromString(FString::Printf(TEXT("%d fps"), FMath::RoundToInt32(Limit))) : LOCTEXT("NoLimit", "None");
		},
		[](int32 Step)
		{
			if (UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings())
			{
				const int32 Next = Cycle(FindFrameLimit(Engine->GetFrameRateLimit()), Step, static_cast<int32>(UE_ARRAY_COUNT(FrameLimits)));
				Engine->SetFrameRateLimit(FrameLimits[Next]);
				Engine->ApplyNonResolutionSettings();
				Engine->SaveSettings();
			}
		}));

	FPage& Game = Pages.AddDefaulted_GetRef();
	Game.Name = LOCTEXT("Game", "Game");
	Game.Rows.Add(MakeChoice(LOCTEXT("Gore", "Blood"),
		[Settings]() { return URPGSettings::GetGoreNames()[Settings->Gore]; },
		[Settings, SaveGame](int32 Step)
		{
			Settings->Gore = Cycle(Settings->Gore, Step, URPGSettings::GetGoreNames().Num());
			SaveGame();
		}));
	Game.Rows.Add(MakeSlider(LOCTEXT("Shake", "Screen shake"), Settings->ScreenShake, 0.f, 1.f, SaveGame));
	Game.Rows.Add(MakeChoice(LOCTEXT("Numbers", "Damage numbers"),
		[Settings]() { return URPGSettings::GetDamageNumberNames()[Settings->DamageNumbers]; },
		[Settings](int32 Step)
		{
			Settings->DamageNumbers = Cycle(Settings->DamageNumbers, Step, URPGSettings::GetDamageNumberNames().Num());
			Settings->Save();
		}));
	Game.Rows.Add(MakeChoice(LOCTEXT("Hints", "Hints"),
		[Settings]() { return Settings->bHints ? LOCTEXT("HintsOn", "On") : LOCTEXT("HintsOff", "Off"); },
		[this, Settings](int32)
		{
			Settings->bHints = !Settings->bHints;
			Settings->Save();
			if (Settings->bHints)
			{
				OnHintsReset.ExecuteIfBound();
			}
		}));
}

void SRPGSettingsScreen::ReadWindow()
{
	const UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings();
	if (Engine)
	{
		WindowMode = Engine->GetFullscreenMode();
		Resolution = Engine->GetScreenResolution();
	}
	UKismetSystemLibrary::GetSupportedFullscreenResolutions(Resolutions);
	// The interface needs 640 by 360 art pixels.
	Resolutions.RemoveAll([](const FIntPoint& Size) { return Size.X < 1280 || Size.Y < 720; });
	if (Resolution.X > 0 && Resolution.Y > 0)
	{
		Resolutions.AddUnique(Resolution);
	}
	Resolutions.Sort([](const FIntPoint& A, const FIntPoint& B) { return A.X != B.X ? A.X < B.X : A.Y < B.Y; });
}

bool SRPGSettingsScreen::IsWindowChanged() const
{
	const UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings();
	return Engine && (Engine->GetFullscreenMode() != WindowMode || Engine->GetScreenResolution() != Resolution);
}

void SRPGSettingsScreen::ApplyWindow()
{
	if (UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings())
	{
		Engine->SetFullscreenMode(WindowMode);
		Engine->SetScreenResolution(Resolution);
		Engine->ApplyResolutionSettings(false);
		Engine->ConfirmVideoMode();
		Engine->SaveSettings();
	}
}

void SRPGSettingsScreen::RestoreDefaults()
{
	URPGSettings& Settings = URPGSettings::Get();
	Settings.SetDefaults();
	Settings.ApplyAll(World.Get());
	Settings.Save();
	if (UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings())
	{
		Engine->SetVSyncEnabled(false);
		Engine->SetFrameRateLimit(0.f);
		Engine->ApplyNonResolutionSettings();
		Engine->SaveSettings();
	}
}

// --- Layout ----------------------------------------------------------------------------------------------------------

FRPGArtRect SRPGSettingsScreen::GetPanel(const FIntPoint& Screen) const
{
	using namespace RPGSettingsScreenPrivate;
	FRPGArtRect Panel = FRPGArtRect::Centered(Screen, PanelWidth, PanelHeight);
	// The tabs stick out above.
	Panel.Y += 8;
	return Panel;
}

FRPGArtRect SRPGSettingsScreen::GetTabArea(const FIntPoint& Screen, int32 Index) const
{
	using namespace RPGSettingsScreenPrivate;
	const FRPGArtRect Panel = GetPanel(Screen);
	return { Panel.X + 38 + Index * TabStep, Panel.Y - 18, TabWidth, 20 };
}

FRPGArtRect SRPGSettingsScreen::GetRowArea(const FIntPoint& Screen, int32 Index) const
{
	using namespace RPGSettingsScreenPrivate;
	const FRPGArtRect Panel = GetPanel(Screen);
	return { Panel.X + 20, Panel.Y + RowTop + Index * RowStep, Panel.W - 40, RowHeight };
}

FRPGArtRect SRPGSettingsScreen::GetControlArea(const FRPGArtRect& RowArea) const
{
	using namespace RPGSettingsScreenPrivate;
	return { RowArea.Right() - ControlWidth - 8, RowArea.Y, ControlWidth, RowArea.H };
}

TArray<FRPGArtRect> SRPGSettingsScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGSettingsScreenPrivate;
	const FRPGArtRect Panel = GetPanel(Screen);
	TArray<FRPGArtRect> Areas;
	for (int32 Index = 0; Index < 3; ++Index)
	{
		Areas.Add({ Panel.CenterX() - (ButtonStep * 3 - 10) / 2 + Index * ButtonStep, Panel.Bottom() - ButtonHeight - 18, ButtonWidth, ButtonHeight });
	}
	return Areas;
}

int32 SRPGSettingsScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGSettingsScreenPrivate;

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FIntPoint Size = Painter.GetSize();
	for (int32 Index = 0; Index < Pages.Num(); ++Index)
	{
		Painter.Tab(GetTabArea(Size, Index), Pages[Index].Name.ToString(), Index == Page);
	}
	Painter.Panel(GetPanel(Size));

	const TArray<FRow>& Rows = GetRows();
	for (int32 Index = 0; Index < Rows.Num(); ++Index)
	{
		const FRow& Entry = Rows[Index];
		const FRPGArtRect Area = GetRowArea(Size, Index);
		const FRPGArtRect Control = GetControlArea(Area);
		const bool bActive = Index == Row;
		const int32 TextY = Area.Y + 8;
		if (bActive)
		{
			Painter.Rect(Area.X, Area.Y, Area.W, Area.H, FLinearColor(FColor(94, 34, 48)).CopyWithNewOpacity(0.55f));
			Painter.Rect(Area.X, Area.Y, 2, Area.H, RPGArtColor::Gold);
		}
		Painter.Text(Entry.Label.ToString(), Area.X + 12, TextY, ERPGPixelFont::Bold, bActive ? RPGArtColor::Cream : RPGArtColor::Muted);

		const FString Value = Entry.GetText().ToString();
		if (Entry.SetFraction)
		{
			Painter.Slider(Control.X, Area.Y + 6, Control.W - PercentWidth, Entry.GetFraction(), bActive);
			Painter.Text(Value, Control.Right(), TextY, ERPGPixelFont::Bold, bActive ? RPGArtColor::Gold : RPGArtColor::Key, ERPGTextAlign::Right);
		}
		else
		{
			const FLinearColor ArrowTint = bActive ? FLinearColor::White : FLinearColor(0.35f, 0.35f, 0.35f, 1.f);
			Painter.SpriteCentered(TEXT("arrow_back"), Control.X + ArrowWidth / 2, Area.Y + Area.H / 2, ArrowTint);
			Painter.SpriteCentered(TEXT("arrow"), Control.Right() - ArrowWidth / 2, Area.Y + Area.H / 2, ArrowTint);
			Painter.Text(Value, Control.CenterX(), TextY, ERPGPixelFont::Bold, bActive ? RPGArtColor::Gold : RPGArtColor::Key, ERPGTextAlign::Center);
		}
	}
	DrawButtons(Painter);
	return Painter.GetLayer();
}

// --- Input -----------------------------------------------------------------------------------------------------------

void SRPGSettingsScreen::ShowPage(int32 Index)
{
	const int32 Next = RPGSettingsScreenPrivate::Cycle(Index, 0, Pages.Num());
	if (Next != Page)
	{
		PlayCue(TEXT("Click"));
	}
	Page = Next;
	Row = 0;
	DraggedRow = INDEX_NONE;
}

void SRPGSettingsScreen::SelectRow(int32 Index)
{
	if (Index != Row)
	{
		PlayCue(TEXT("Hover"));
		Row = Index;
	}
}

void SRPGSettingsScreen::ChangeRow(int32 Index, int32 Step)
{
	if (GetRows().IsValidIndex(Index))
	{
		GetRows()[Index].Change(Step);
		PlayCue(TEXT("Click"));
	}
}

void SRPGSettingsScreen::DragSlider(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (!GetRows().IsValidIndex(DraggedRow) || !GetRows()[DraggedRow].SetFraction)
	{
		return;
	}
	const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const FRPGArtRect Control = GetControlArea(GetRowArea(FRPGArtPainter::GetArtSize(MyGeometry), DraggedRow));
	const int32 Width = Control.W - RPGSettingsScreenPrivate::PercentWidth - 6;
	GetRows()[DraggedRow].SetFraction(FMath::Clamp(static_cast<float>(Mouse.X - Control.X - 3) / Width, 0.f, 1.f));
}

FReply SRPGSettingsScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (DraggedRow != INDEX_NONE)
	{
		DragSlider(MyGeometry, MouseEvent);
		return FReply::Handled();
	}

	const FIntPoint Screen = FRPGArtPainter::GetArtSize(MyGeometry);
	const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	for (int32 Index = 0; Index < GetRows().Num(); ++Index)
	{
		if (GetRowArea(Screen, Index).Contains(Mouse))
		{
			SelectRow(Index);
			return FReply::Handled();
		}
	}
	const int32 Button = FindButton(MyGeometry, MouseEvent);
	if (Button != INDEX_NONE)
	{
		Select(Button);
		Row = INDEX_NONE;
	}
	return FReply::Handled();
}

FReply SRPGSettingsScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		const FIntPoint Screen = FRPGArtPainter::GetArtSize(MyGeometry);
		const FIntPoint Mouse = FRPGArtPainter::ToArt(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
		for (int32 Index = 0; Index < Pages.Num(); ++Index)
		{
			if (GetTabArea(Screen, Index).Contains(Mouse))
			{
				ShowPage(Index);
				return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
			}
		}
		for (int32 Index = 0; Index < GetRows().Num(); ++Index)
		{
			const FRPGArtRect Area = GetRowArea(Screen, Index);
			const FRPGArtRect Control = GetControlArea(Area);
			if (!Area.Contains(Mouse))
			{
				continue;
			}
			SelectRow(Index);
			if (GetRows()[Index].SetFraction)
			{
				if (Mouse.X >= Control.X - 6)
				{
					DraggedRow = Index;
					DragSlider(MyGeometry, MouseEvent);
					return FReply::Handled().CaptureMouse(AsShared()).SetUserFocus(AsShared(), EFocusCause::Mouse);
				}
			}
			else if (Control.Contains(Mouse))
			{
				ChangeRow(Index, Mouse.X < Control.X + Control.W / 3 ? -1 : 1);
			}
			return FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
		}
	}
	return SRPGMenuScreen::OnMouseButtonDown(MyGeometry, MouseEvent);
}

FReply SRPGSettingsScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	if (DraggedRow != INDEX_NONE)
	{
		DraggedRow = INDEX_NONE;
		PlayCue(TEXT("Click"));
		return FReply::Handled().ReleaseMouseCapture();
	}
	return SRPGMenuScreen::OnMouseButtonUp(MyGeometry, MouseEvent);
}

FReply SRPGSettingsScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	const bool bBackward = Key == EKeys::Gamepad_LeftShoulder || Key == EKeys::Q || (Key == EKeys::Tab && InKeyEvent.IsShiftDown());
	if (bBackward || Key == EKeys::Gamepad_RightShoulder || Key == EKeys::E || Key == EKeys::Tab)
	{
		ShowPage(RPGSettingsScreenPrivate::Cycle(Page, bBackward ? -1 : 1, Pages.Num()));
		return FReply::Handled();
	}

	const ENavigation Direction = GetNavigation(Key);
	const int32 Last = GetRows().Num() - 1;
	if (Row == INDEX_NONE)
	{
		if (Direction == ENavigation::Up || Direction == ENavigation::Down)
		{
			SelectRow(Direction == ENavigation::Up ? Last : 0);
			return FReply::Handled();
		}
		return SRPGMenuScreen::OnKeyDown(MyGeometry, InKeyEvent);
	}

	switch (Direction)
	{
	case ENavigation::Up:
	case ENavigation::Down:
	{
		const int32 Next = Row + (Direction == ENavigation::Up ? -1 : 1);
		// Past either end are the buttons.
		SelectRow(Next < 0 || Next > Last ? INDEX_NONE : Next);
		return FReply::Handled();
	}
	case ENavigation::Left:
		ChangeRow(Row, -1);
		return FReply::Handled();
	case ENavigation::Right:
		ChangeRow(Row, 1);
		return FReply::Handled();
	case ENavigation::Accept:
		// Choices move on. A slider has nothing to confirm.
		if (!GetRows()[Row].SetFraction && !InKeyEvent.IsRepeat())
		{
			ChangeRow(Row, 1);
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
}

#undef LOCTEXT_NAMESPACE
