#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/SRPGMenuScreens.h"

class IRPGArtSource;
class IRPGClassSource;
class UActorComponent;
class UWorld;

/**
 * The wing of the altarpiece with the upgrades of the class: a tree of bone, carved by Tools/UI/altar_tree.py, whose channels fill with
 * blood as it grows. The places of its nodes and the lines of its boughs are in Content/UI/altar_tree.json. The art of the class grows at
 * the top, with its three paths as the last boughs, life is in the roots. Units are those of RPGAltar.h.
 * Mouse: a click grows what lies under it. Keys and gamepad: directions choose, Enter grows, R cuts the tree back.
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
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual FReply OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent) override;

protected:
	/** The screen finds its own buttons. */
	virtual TArray<FRPGArtRect> GetButtonAreas(const FIntPoint& Screen) const override { return TArray<FRPGArtRect>(); }

private:
	struct FNode
	{
		FName Id;
		FString Name;
		ERPGUpgradeKind Kind = ERPGUpgradeKind::Small;
		/** 0 to 3 for Life, Damage, Class and Speed. */
		int32 Branch = 0;
		/** In the field. */
		FVector2f Place = FVector2f(0.f, 0.f);
		/** Both directions. */
		TArray<int32> Links;
		TArray<TPair<ERPGStat, float>> Stats;
		/** What it changes about the way one plays, in one sentence. Most nodes have none. */
		FString Text;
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

	/** The line of a bough between two nodes, in the field. */
	struct FBough
	{
		int32 From = INDEX_NONE;
		int32 To = INDEX_NONE;
		TArray<FVector2f> Line;
	};

	void ReadTree();
	/** Where everything was carved. Ids are names of nodes without their class. */
	void ReadPlaces(const TMap<FString, int32>& Ids);
	IRPGClassSource* GetSource() const;
	FReach GetReach() const;
	static float GetHalf(ERPGUpgradeKind Kind);
	int32 FindNodeAt(const FVector2f& Point) const;
	/** Of the three paths of the art, or none. */
	int32 FindPathAt(const FVector2f& Point) const;
	int32 FindNeighbour(int32 From, const FVector2f& Direction) const;

	/** The nearest big upgrades that are not owned, at most three. */
	TArray<int32> GetGoals(const FReach& Reach) const;
	static FRPGArtRect GetGoalRow(int32 Index);
	bool CanReset(const FReach& Reach) const;

	void SetChosen(int32 Index);
	void Buy(int32 Index);
	void AskReset();
	void ResetTree();
	void Close();
	const IRPGArtSource* GetArt() const;

	/** Blood in every channel between two nodes that are owned, and a light along the way to the chosen one. */
	void DrawSap(FRPGArtPainter& Painter, const FReach& Reach) const;
	void DrawNodes(FRPGArtPainter& Painter, const FReach& Reach) const;
	void DrawPaths(FRPGArtPainter& Painter) const;
	void DrawNames(FRPGArtPainter& Painter, const FReach& Reach) const;
	/** The chosen node on parchment. */
	void DrawSlip(FRPGArtPainter& Painter, const FReach& Reach) const;
	/** Points, and the nearest great nodes. */
	void DrawPage(FRPGArtPainter& Painter, const FReach& Reach) const;
	ERPGButtonState GetState(const FRPGArtRect& Area, bool bEnabled) const;

	TWeakObjectPtr<UWorld> World;
	/** Looked up once, when the screen is opened. */
	TWeakObjectPtr<UActorComponent> SourceComponent;
	FSimpleDelegate OnBack;
	FOnAskReset OnAskReset;

	TArray<FNode> Nodes;
	FString ClassName;
	FLinearColor ClassColor = FLinearColor::White;
	FString BranchNames[4];
	TArray<FBough> Boughs;
	/** Of the three paths, in the field. */
	TArray<FVector2f> PathPlaces;
	TArray<FName> PathIds;
	/** Place of the class in Classes.json, for its emblem. */
	int32 ClassIndex = INDEX_NONE;

	/** The node on the parchment. */
	int32 Chosen = INDEX_NONE;
	/** A path of the art instead of it. */
	int32 ChosenPath = INDEX_NONE;
	/** What was grown last, and when: blood runs into it. */
	int32 Fresh = INDEX_NONE;
	float FreshAge = -100.f;
	/** In the field. */
	FVector2f Mouse = FVector2f(-1000.f, -1000.f);
	FVector2f DownAt = FVector2f(-1000.f, -1000.f);
	bool bHeld = false;
};
