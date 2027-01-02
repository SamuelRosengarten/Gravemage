#pragma once

#include "CoreMinimal.h"
#include "Templates/UniquePtr.h"
#include "UI/Art/RPGArtPainter.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

/**
 * Full-screen menus: title, pause, questions and the end of the demo. They only draw and call delegates. URPGShellComponent
 * shows them, gives them the keyboard with FInputModeUIOnly, and handles Escape and the gamepad's back button.
 * Mouse, arrow keys, WASD, Enter, Space and the gamepad work. A button without a delegate is greyed out.
 * The settings screen has files of its own: SRPGSettingsScreen.h.
 */

/** One button of a menu. */
struct FRPGMenuEntry
{
	FText Label;
	FSimpleDelegate OnChosen;
	TAttribute<bool> Enabled = true;

	bool IsEnabled() const { return OnChosen.IsBound() && Enabled.Get(); }
};

/** Shared input, buttons, sounds, background picture and embers. */
class SRPGMenuScreen : public SLeafWidget
{
public:
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override;
	virtual bool SupportsKeyboardFocus() const override { return true; }
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

	/** Anything of the world, for the sounds. */
	void SetSoundContext(const UObject* Context) { SoundContext = Context; }
	/** While another menu lies on top, only the scenery is drawn. */
	void SetCovered(bool bInCovered) { bCovered = bInCovered; }

protected:
	enum class ENavigation : uint8
	{
		None,
		Up,
		Down,
		Left,
		Right,
		Accept
	};
	static ENavigation GetNavigation(const FKey& Key);

	/** Pictures are files in Content/UI, from back to front. */
	void SetupMenu(TArray<FRPGMenuEntry>&& InEntries, int32 InSelected, const TArray<FString>& PictureFiles = TArray<FString>());

	/** One area for each entry, in art pixels. */
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const = 0;
	/** False while the keys are somewhere else on the screen, as on a row of the settings. */
	virtual bool AreButtonsActive() const { return true; }

	/** Seconds since the screen appeared, unaffected by pause and slow motion. */
	float GetAge() const;
	bool IsCovered() const { return bCovered; }
	const FRPGUIPicture* GetPicture(int32 Index) const { return Pictures.IsValidIndex(Index) ? Pictures[Index].Get() : nullptr; }
	/** Follows the mouse lazily, from -1 to 1 in both directions. */
	const FVector2f& GetGaze() const { return Gaze; }

	void DrawButtons(FRPGArtPainter& Painter) const;
	/** Glowing motes that rise over the whole screen. */
	void DrawEmbers(FRPGArtPainter& Painter, int32 Count) const;
	/** A strip of fog that drifts sideways. Speed is in art pixels per second. */
	void DrawFog(FRPGArtPainter& Painter, FName Sprite, int32 Y, float Speed, float Alpha, int32 Scale = 1) const;

	int32 GetSelected() const { return Selected; }
	/** Held down with the mouse. */
	bool IsHeld(int32 Index) const { return Pressed == Index && Selected == Index; }
	void PlayCue(FName Cue) const;
	void Select(int32 Index);
	int32 FindButton(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) const;
	/** Runs the delegate last, because it may remove this widget. */
	void Choose(int32 Index);

private:
	void MoveSelection(int32 Step);

	TArray<FRPGMenuEntry> Entries;
	TArray<TUniquePtr<FRPGUIPicture>> Pictures;
	TWeakObjectPtr<const UObject> SoundContext;
	double StartTime = 0.0;
	FVector2f Gaze = FVector2f(0.f, 0.f);
	FVector2f GazeTarget = FVector2f(0.f, 0.f);
	/** Highlighted by the mouse or the keys. */
	int32 Selected = 0;
	/** Held down with the mouse. */
	int32 Pressed = INDEX_NONE;
	bool bCovered = false;
};

/** The name of the game over the castle at night, with New game, Continue, Settings and Quit. */
class SRPGTitleScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGTitleScreen) : _HasSave(false) {}
		/** Only used when the painted lettering is missing. */
		SLATE_ARGUMENT(FString, GameName)
		SLATE_ARGUMENT(FString, Tagline)
		/** Small, in the lower right corner. */
		SLATE_ARGUMENT(FString, Version)
		/** Continue is greyed out without a save. */
		SLATE_ATTRIBUTE(bool, HasSave)
		SLATE_EVENT(FSimpleDelegate, OnNewGame)
		SLATE_EVENT(FSimpleDelegate, OnContinue)
		SLATE_EVENT(FSimpleDelegate, OnSettings)
		SLATE_EVENT(FSimpleDelegate, OnCredits)
		SLATE_EVENT(FSimpleDelegate, OnQuit)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	void DrawScene(FRPGArtPainter& Painter) const;

	FString GameName;
	FString Tagline;
	FString Version;
};

/** Over the paused game: Resume, Settings, Title screen and Quit. */
class SRPGPauseMenu : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGPauseMenu) {}
		SLATE_EVENT(FSimpleDelegate, OnResume)
		SLATE_EVENT(FSimpleDelegate, OnMap)
		SLATE_EVENT(FSimpleDelegate, OnUpgrades)
		SLATE_EVENT(FSimpleDelegate, OnSettings)
		SLATE_EVENT(FSimpleDelegate, OnTitleScreen)
		SLATE_EVENT(FSimpleDelegate, OnQuit)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;
};

/** A question with two answers. The harmless one is selected first. */
class SRPGConfirmMenu : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGConfirmMenu) {}
		SLATE_ARGUMENT(FText, Title)
		SLATE_ARGUMENT(FText, Message)
		SLATE_ARGUMENT(FText, ConfirmLabel)
		SLATE_ARGUMENT(FText, CancelLabel)
		SLATE_EVENT(FSimpleDelegate, OnConfirm)
		SLATE_EVENT(FSimpleDelegate, OnCancel)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	FString Title;
	FString Message;
};

/** The names that the licences of the music and the sounds ask for, from Content/Data/Credits.txt. */
class SRPGCreditsScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGCreditsScreen) {}
		SLATE_EVENT(FSimpleDelegate, OnBack)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	TArray<FString> Lines;
};

/** Shown when the last boss of the demo is dead. Lists what the player achieved. */
class SRPGDemoEndScreen : public SRPGMenuScreen
{
public:
	/** What is counted, and how much. */
	using FStatLine = TPair<FText, FText>;

	SLATE_BEGIN_ARGS(SRPGDemoEndScreen) {}
		/** Large gothic capitals: letters, ' and - only. */
		SLATE_ARGUMENT(FText, Heading)
		SLATE_ARGUMENT(FText, Message)
		/** Up to 6 lines, for example time, level and kills. */
		SLATE_ARGUMENT(TArray<FStatLine>, Stats)
		SLATE_EVENT(FSimpleDelegate, OnKeepPlaying)
		SLATE_EVENT(FSimpleDelegate, OnTitleScreen)
		SLATE_EVENT(FSimpleDelegate, OnQuit)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;

private:
	FString Heading;
	FString Message;
	TArray<FStatLine> Stats;
};
