#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/SRPGMenuScreens.h"

class FRPGPanelCanvas;
class IRPGClassSource;
class UActorComponent;
class UWorld;

/**
 * The upgrade tree of the player's class: the tree on the left, a panel about the chosen node on the right. The nodes are the
 * rows of Upgrades.json with the ClassId of the class. What is owned comes from IRPGClassSource on the player, and the start
 * counts as owned. Without that component the screen only says that there is no class yet.
 * Mouse: point to choose, click to buy, drag to move, wheel to zoom. Keys, WASD and gamepad: directions choose, Enter buys,
 * R or the top face button resets, plus, minus or the shoulder buttons zoom, U closes.
 * Tools/UI/tree_mockup.py draws it without the engine, with the same layout.
 */
class SRPGUpgradeScreen : public SRPGMenuScreen
{
public:
	/** Ask the player, and run the delegate when the answer is yes. */
	DECLARE_DELEGATE_OneParam(FOnAskReset, FSimpleDelegate);

	SLATE_BEGIN_ARGS(SRPGUpgradeScreen) : _World(nullptr) {}
		SLATE_ARGUMENT(UWorld*, World)
		/** Close button and U. */
		SLATE_EVENT(FSimpleDelegate, OnBack)
		/** The Reset button stays grey without it. */
		SLATE_EVENT(FOnAskReset, OnAskReset)
	SLATE_END_ARGS()

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

protected:
	/** The screen finds its own buttons, because it draws with the units of FRPGPanelCanvas. */
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override { return TArray<FRPGArtRect>(); }

private:
	struct FNode
	{
		FName Id;
		FString Name;
		ERPGUpgradeKind Kind = ERPGUpgradeKind::Small;
		/** 0 to 3 for Life, Damage, Class and Speed. */
		int32 Branch = 0;
		/** Whole steps from the start, down is positive. */
		FIntPoint Place = FIntPoint(0, 0);
		/** Both directions. */
		TArray<int32> Links;
		TArray<TPair<ERPGStat, float>> Stats;
	};

	/** How far every node is from what the player owns. Worked out when needed. */
	struct FReach
	{
		TArray<bool> Owned;
		/** Points to own the node, 0 for owned ones. */
		TArray<int32> Cost;
		/** The node before on the cheapest way, or none. */
		TArray<int32> From;
		int32 Points = 0;
	};

	struct FLayout
	{
		FRPGArtRect Tree;
		FRPGArtRect Panel;
		/** Distance of neighbouring nodes. */
		int32 Unit = 24;
		/** Of the node pictures. */
		int32 Scale = 1;
		/** Where the start is. */
		FIntPoint Origin = FIntPoint(0, 0);
	};

	void ReadTree();
	IRPGClassSource* GetSource() const;
	FReach GetReach() const;
	FLayout GetLayout(const FIntPoint& Screen) const;
	static FIntPoint GetPoint(const FLayout& Layout, const FNode& Node);
	int32 FindNodeAt(const FLayout& Layout, const FIntPoint& Mouse) const;
	int32 FindNeighbour(int32 From, const FVector2f& Direction) const;

	/** The nearest big upgrades that are not owned, at most three. */
	TArray<int32> GetGoals(const FReach& Reach) const;
	static FRPGArtRect GetGoalRow(const FLayout& Layout, int32 Index);
	static FRPGArtRect GetResetButton(const FLayout& Layout);
	static FRPGArtRect GetCloseButton(const FLayout& Layout);
	bool CanReset(const FReach& Reach) const;

	void SetChosen(int32 Index);
	void Buy(int32 Index);
	void AskReset();
	void ResetTree();
	void Close();
	/** Zooms by whole steps and keeps the point under Anchor where it is. */
	void ZoomBy(int32 Step, const FIntPoint& Screen, const FIntPoint& Anchor);
	/** Moves the view until the chosen node is inside it. */
	void Follow(const FIntPoint& Screen);
	void ClampPan();

	void DrawLinks(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach) const;
	void DrawNodes(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FLayout& Layout, const FReach& Reach) const;
	void DrawNames(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach) const;
	void DrawHeader(FRPGPanelCanvas& Canvas, int32 Width) const;
	/** Also says where the stat icons of the panel go. */
	void DrawPanel(FRPGPanelCanvas& Canvas, const FLayout& Layout, const FReach& Reach, TArray<TPair<int32, FIntPoint>>& OutIcons) const;

	TWeakObjectPtr<UWorld> World;
	/** Looked up once, when the screen is opened. */
	TWeakObjectPtr<UActorComponent> SourceComponent;
	FSimpleDelegate OnBack;
	FOnAskReset OnAskReset;

	TArray<FNode> Nodes;
	FString ClassName;
	FLinearColor ClassColor = FLinearColor::White;
	FString BranchNames[4];
	/** Largest step from the start, across or down. */
	int32 Extent = 1;

	/** The node of the panel. */
	int32 Chosen = INDEX_NONE;
	int32 Zoom = 0;
	/** The point of the tree, in steps, that sits in the middle of the view. */
	FVector2f Pan = FVector2f(0.f, 0.f);
	/** The size at the last paint or input, for the keys. */
	mutable FIntPoint LastScreen = FIntPoint(960, 540);
	/** The mouse, in units of the canvas. */
	FIntPoint Mouse = FIntPoint(-1, -1);
	FIntPoint DownAt = FIntPoint(0, 0);
	FVector2f PanAtDown = FVector2f(0.f, 0.f);
	bool bHeld = false;
	bool bDragged = false;
};
