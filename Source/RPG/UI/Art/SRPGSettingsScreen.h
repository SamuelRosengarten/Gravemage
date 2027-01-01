#pragma once

#include "CoreMinimal.h"
#include "GenericPlatform/GenericWindow.h"
#include "Templates/Function.h"
#include "UI/Art/SRPGMenuScreens.h"

class UWorld;

/**
 * Five pages of settings. Everything works at once and is saved when it changes, except for the window mode and the
 * resolution, which wait for Apply. Up and Down choose a row, Left and Right change it, Tab or the shoulder buttons turn the page.
 *
 * The last page, Controls, lists the actions of Core/RPGKeys.h in two columns. A chosen action waits for a key, mouse button or
 * gamepad button: Escape or the menu button cancels, Delete clears what the game can do without.
 */
class SRPGSettingsScreen : public SRPGMenuScreen
{
public:
	SLATE_BEGIN_ARGS(SRPGSettingsScreen) {}
		SLATE_ARGUMENT(TWeakObjectPtr<UWorld>, World)
		SLATE_EVENT(FSimpleDelegate, OnBack)
		/** The player switched the hints on again. */
		SLATE_EVENT(FSimpleDelegate, OnHintsReset)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

	/** 0 to 4, for the console. */
	void ShowPage(int32 Index);

	/** While true, the shell hands the next press here before anything else sees it. */
	bool IsWaitingForKey() const { return bWaiting; }
	void CaptureKey(const FKey& Key);

protected:
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override;
	virtual bool AreButtonsActive() const override { return Row == INDEX_NONE; }

private:
	/** A slider when SetFraction is bound, otherwise a choice between two arrows. */
	struct FRow
	{
		FText Label;
		TFunction<FText()> GetText;
		/** Step is -1 or 1. */
		TFunction<void(int32)> Change;
		TFunction<float()> GetFraction;
		TFunction<void(float)> SetFraction;
	};

	struct FPage
	{
		FText Name;
		TArray<FRow> Rows;
	};

	void BuildPages();
	/** The buttons below, whose first one resets what the page shows. */
	void SetupButtons();
	bool IsControlsPage() const { return Page == Pages.Num() - 1; }
	/** Rows of the page, or actions on the Controls page. */
	int32 GetRowCount() const;
	FRPGArtRect GetActionArea(const FIntPoint& Screen, int32 Index) const;
	void DrawControls(FRPGArtPainter& Painter) const;
	void StartWaiting(int32 Index);
	/** Value goes from Min to Max in steps. */
	static FRow MakeSlider(const FText& Label, float& Value, float Min, float Max, TFunction<void()> Apply);
	static FRow MakeChoice(const FText& Label, TFunction<FText()> GetText, TFunction<void(int32)> Change);
	void ReadWindow();
	void ApplyWindow();
	void RestoreDefaults();
	bool IsWindowChanged() const;

	FRPGArtRect GetPanel(const FIntPoint& Screen) const;
	FRPGArtRect GetTabArea(const FIntPoint& Screen, int32 Index) const;
	FRPGArtRect GetRowArea(const FIntPoint& Screen, int32 Index) const;
	/** The slider, or the value between its arrows. */
	FRPGArtRect GetControlArea(const FRPGArtRect& RowArea) const;
	const TArray<FRow>& GetRows() const { return Pages[Page].Rows; }
	void SelectRow(int32 Index);
	void ChangeRow(int32 Index, int32 Step);
	void DragSlider(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent);

	TWeakObjectPtr<UWorld> World;
	FSimpleDelegate OnHintsReset;
	FSimpleDelegate OnBack;
	/** The action of the chosen row waits for its key. */
	bool bWaiting = false;
	/** What the last change on the Controls page did. */
	FText Message;
	TArray<FPage> Pages;
	int32 Page = 0;
	/** INDEX_NONE while one of the buttons below is selected. */
	int32 Row = 0;
	int32 DraggedRow = INDEX_NONE;

	TArray<FIntPoint> Resolutions;
	EWindowMode::Type WindowMode = EWindowMode::WindowedFullscreen;
	FIntPoint Resolution = FIntPoint(0, 0);
};
