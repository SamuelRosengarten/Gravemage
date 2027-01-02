#pragma once

#include "CoreMinimal.h"
#include "UI/Art/SRPGMenuScreens.h"

class UWorld;

/**
 * The choice of a class: one card for each row of Classes.json, four to a row, with emblem, colour, one sentence and the kind of
 * weapon. A class with a save says its level and Continue. Sealed classes are dimmed and cannot be chosen.
 * Mouse: click a card. Keys, WASD and gamepad: directions choose a card, Enter takes it.
 * Tools/UI/mock_altar.py draws it without the engine, with the same layout.
 */
class SRPGClassScreen : public SRPGMenuScreen
{
public:
	/** The id of the row in Classes.json. */
	DECLARE_DELEGATE_OneParam(FOnClassChosen, FName);
	/** The level of the character of each class that has a save. */
	using FSavedLevels = TMap<FName, int32>;

	SLATE_BEGIN_ARGS(SRPGClassScreen) : _World(nullptr) {}
		SLATE_ARGUMENT(UWorld*, World)
		SLATE_ARGUMENT(FSavedLevels, SavedLevels)
		/** For new and saved characters alike: the caller knows which has a save. */
		SLATE_EVENT(FOnClassChosen, OnChosen)
		/** The Back button, which is missing without it. */
		SLATE_EVENT(FSimpleDelegate, OnBack)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

protected:
	/** The screen finds its own buttons. */
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override { return TArray<FRPGArtRect>(); }

private:
	struct FCard
	{
		FName Id;
		FString Name;
		FString Sentence;
		FString Weapons;
		FLinearColor Color = FLinearColor::White;
		/** 0 without a save. */
		int32 Level = 0;
		bool bPlayable = false;
	};

	/** In the field of RPGAltar.h. */
	static FRPGArtRect GetCard(int32 Index);
	int32 FindCardAt(const FVector2f& Point) const;
	void DrawNiche(FRPGArtPainter& Painter, int32 Index) const;
	/** The marked class: its saint, large, and what there is to know on parchment. */
	void DrawMarked(FRPGArtPainter& Painter) const;
	void Mark(int32 Index);
	/** Runs the delegate last, because it may remove this widget. */
	void Take(int32 Index);

	TArray<FCard> Cards;
	FOnClassChosen OnChosen;
	FSimpleDelegate OnBack;
	/** The card under the mouse or the keys. */
	int32 Marked = 0;
	/** The card on which the mouse button went down. */
	int32 HeldCard = INDEX_NONE;
	bool bHeldBack = false;
	bool bHeldBegin = false;
	/** In the field. */
	FVector2f Mouse = FVector2f(-1000.f, -1000.f);
};
