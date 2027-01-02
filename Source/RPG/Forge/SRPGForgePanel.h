#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Forge/RPGForgeAnvil.h"
#include "Forge/RPGMergeBoard.h"
#include "UI/Art/RPGAltar.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class URPGDataSubsystem;
class URPGForgeViewComponent;
class URPGInventoryComponent;

/**
 * The wings Forge and Book of the altarpiece, around the weapon that ARPGForgeScene shows. Six sockets with threads to their places on the weapon, below
 * them the parts that fit into the chosen one, and on the right what the weapon does in plain words. Hovering a part shows it on the weapon
 * and in the words before anything is decided; a click or a drag presses it in. A merge has a page of its own: FRPGMergeBoard holds what is
 * decided and FRPGForgeAnvil the work of the hands after it. The book is the other wing. Rules in docs/FORGE.md. All places are in the field of RPGAltar.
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

	/**
	 * For test scripts: "socket 3", "hover Fang", "press Fang", "merge", "pick 1", everything that FRPGMergeBoard::Script knows, "heat [0-1]",
	 * "strike [hold]" (the third one quenches in water as well, unless it holds), "quench Oil", "rank", "melt 1", "apart", "book", "try".
	 */
	static void Script(const TArray<FString>& Words);

	/** The wing Book is a page of this window. Turns to it or away from it, or remembers it for when the window opens. */
	static void ShowBook(bool bBook);
	/** True while the window shows the book, or will when it opens. */
	static bool IsBookShown();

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
		Apart,
		/** Pays for the next rank. */
		Rank,
		/** One of the choices of a merge, which the board finds by itself. */
		Board,
		/** To the fire, when everything is decided. */
		Begin,
		/** Water, blood, oil. */
		Finish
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
		FRPGArtRect Words;
		FRPGArtRect Tray;
		FRPGArtRect TryButton;
		FRPGArtRect MergeButton;
		/** What is decided about a merge. */
		FRPGArtRect Board;
		/** The new weapon between its parents. */
		FRPGArtRect Compared;
		FRPGArtRect BeginButton;
		FRPGArtRect RankButton;
		FRPGArtRect Finishes[3];
		FVector2f Sockets[6];
		/** Where the lines end. */
		FVector2f Points[6];
		bool bPoints = false;
		/** The cells of the tray. */
		FIntPoint Cells;
		int32 CellSize = 48;
		int32 CellStep = 56;
		int32 Columns = 1;
	};

	bool BuildModel(FModel& Out) const;
	FLayout MakeLayout(const FModel& Model) const;
	FHit HitTest(const FModel& Model, const FLayout& Layout, const FVector2f& Point) const;
	FName GetTrayId(const FModel& Model, const FHit& Hit) const;
	/** The weapon with the part under the mouse in it. */
	FRPGItemRow GetPreview(const FModel& Model) const;
	void Press(const FModel& Model, int32 Socket, FName Id);
	void ClickCell(const FModel& Model, FName Id);
	/** One blow of the three. */
	void StrikeMerge(const FModel& Model);
	/** The last step: the two become one. */
	void QuenchMerge(const FModel& Model, FName Finish);
	void RaiseRank(const FModel& Model);
	/** Asks first: the same weapon has to be chosen twice. */
	void Melt(const FModel& Model, FName Id);
	bool IsWorking() const { return Anvil.GetStep() != FRPGForgeAnvil::EStep::Idle; }
	void TakeApart(const FModel& Model);
	void OpenPage(EPage Wanted);
	void Track(const FGeometry& Geometry, const FPointerEvent& Event);
	/** Where the middle of the weapon belongs, in the field. */
	FVector2f GetMiddle() const;

	void PaintParts(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintSocket(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview, int32 Socket) const;
	void PaintTray(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintWords(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout, const FRPGItemRow& Preview) const;
	void PaintMerge(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintWork(FRPGArtPainter& Painter, const FLayout& Layout) const;
	void PaintBook(FRPGArtPainter& Painter, const FModel& Model) const;
	/** Weapons are only melted after a second click. */
	void PaintQuestion(FRPGArtPainter& Painter, const FModel& Model, const FLayout& Layout) const;
	void PaintWeapon(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float X, float Y, float Size, float Opacity = 1.f) const;
	ERPGButtonState GetState(EArea Area, bool bEnabled = true) const;
	TArray<RPGAltar::FHint> GetHints() const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	EPage Page = EPage::Parts;
	/** The chosen place, in the order of RPGForgeModel::EPlace. */
	int32 Chosen = 3;
	int32 Scroll = 0;
	FVector2f Mouse = FVector2f(-1000.f, -1000.f);
	FVector2f PressedAt = FVector2f::ZeroVector;
	/** The whole screen, in units. */
	FIntPoint ScreenSize = FIntPoint(960, 540);
	/** Where the weapon is now, on its way to GetMiddle. */
	FVector2f Middle = FVector2f::ZeroVector;
	FHit Hovered;
	FHit PressedOn;
	FName Dragged;
	bool bTurning = false;
	FRPGMergeBoard Board;
	FRPGForgeAnvil Anvil;
	/** The button is down over the weapon while it is heated. */
	bool bHeating = false;
	/** Chosen once to be melted. */
	FName MeltAsked;
	double LastPaint = -10.0;
	uint64 LastFrame = 0;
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
