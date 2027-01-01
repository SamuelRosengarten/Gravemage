#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Crafting/RPGPanelSkin.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class URPGDataSubsystem;
class URPGForgeViewComponent;
class URPGInventoryComponent;

/**
 * The window of the forge, around the weapon that ARPGForgeScene shows. Six sockets with lines to their places on the weapon, below them
 * the parts that fit into the chosen one, and on the right what the weapon does in plain words. Hovering a part shows it on the weapon
 * and in the words before anything is decided; a click or a drag presses it in. Rules in docs/FORGE.md.
 */
class SRPGForgePanel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGForgePanel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override { return FVector2D::ZeroVector; }
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override { return OnMouseButtonDown(MyGeometry, MouseEvent); }
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;

	/** For test scripts: "socket 3", "hover Fang", "press Fang", "merge", "pick 1", "strike", "book", "try". */
	static void Script(const TArray<FString>& Words);

private:
	enum class EPage : uint8
	{
		Parts,
		Merge,
		Book
	};

	enum class EArea : uint8
	{
		None,
		/** One of the six places. */
		Socket,
		/** Something in the tray. */
		Cell,
		Weapon,
		Try,
		Merge,
		Book,
		Apart
	};

	struct FHit
	{
		EArea Area = EArea::None;
		int32 Index = INDEX_NONE;
		bool operator==(const FHit& Other) const { return Area == Other.Area && Index == Other.Index; }
	};

	struct FModel
	{
		URPGInventoryComponent* Inventory = nullptr;
		const URPGDataSubsystem* Data = nullptr;
		URPGForgeViewComponent* View = nullptr;
		const FRPGItemRow* Weapon = nullptr;
		/** What fits into the chosen place. None means to take out what is there. Weapons for the head and for merging. */
		TArray<FName> Tray;
	};

	struct FLayout
	{
		FVector2f Screen;
		FRPGArtRect Words;
		FRPGArtRect Tray;
		FRPGArtRect TryButton;
		FRPGArtRect MergeButton;
		FRPGArtRect BookButton;
		FVector2f Sockets[6];
		/** Where the lines end. */
		FVector2f Points[6];
		bool bPoints = false;
		int32 Columns = 1;
	};

	bool BuildModel(FModel& Out) const;
	FLayout MakeLayout(const FModel& Model, const FVector2f& Screen) const;
	FHit HitTest(const FModel& Model, const FLayout& Layout, const FVector2f& Point) const;
	FName GetTrayId(const FModel& Model, const FHit& Hit) const;
	/** The weapon with the part under the mouse in it. */
	FRPGItemRow GetPreview(const FModel& Model) const;
	/** The weapon that two become. False with a reason when they do not fit. */
	bool PreviewMerge(const FModel& Model, FName Second, FRPGItemRow& OutWeapon, FRPGSpellRow& OutAttack, FString& OutProblem) const;

	void Press(const FModel& Model, int32 Socket, FName Id);
	void ClickCell(const FModel& Model, FName Id);
	void StrikeMerge(const FModel& Model);
	void TakeApart(const FModel& Model);
	void OpenPage(EPage Wanted);
	FVector2f Track(const FGeometry& Geometry, const FPointerEvent& Event);

	void PaintSocket(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview, int32 Socket) const;
	void PaintTray(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintWords(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview) const;
	void PaintMerge(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintBook(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintButtons(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintWeapon(RPGPanelSkin::FCanvas& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float X, float Y, float Size, float Opacity = 1.f) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	EPage Page = EPage::Parts;
	/** The chosen place, in the order of RPGForgeModel::EPlace. */
	int32 Chosen = 3;
	int32 Scroll = 0;
	FVector2f Mouse = FVector2f(-1000.f, -1000.f);
	FVector2f PressedAt = FVector2f::ZeroVector;
	FVector2f ScreenSize = FVector2f(960.f, 540.f);
	FHit Hovered;
	FHit PressedOn;
	FName Dragged;
	bool bTurning = false;
	/** The weapon that goes into the one on the anvil, and how often the hammer has fallen. */
	FName Second;
	int32 Strikes = 0;
	double StruckAt = -10.0;
	double LastPaint = -10.0;
	/** Set by a script, because nobody holds the mouse. */
	FName ForcedHover;
};

/** Over the game: a part that was just found, and while straw men stand there, what a chain has done and how to get back. */
class SRPGTryPanel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGTryPanel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);
	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override { return FVector2D::ZeroVector; }

private:
	TWeakObjectPtr<ARPGHUD> HudPtr;
};
