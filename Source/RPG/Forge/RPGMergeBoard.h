#pragma once

#include "CoreMinimal.h"
#include "Crafting/RPGMerge.h"
#include "UI/Art/RPGAltar.h"

class URPGDataSubsystem;
class URPGInventoryComponent;

/**
 * The decisions of a merge, as the window of the forge shows them: on the left everything that can be chosen, above the weapon what it is going to be,
 * and below it, on parchment, the new one between its two parents. It holds the plan, works the result out again after every click and draws both. SRPGForgePanel owns it and hands it the mouse.
 */
class FRPGMergeBoard
{
public:
	enum class ESpot : uint8
	{
		None,
		Bond,
		Graft,
		Head,
		Trait,
		Heart,
		Grip,
		/** One of the three blows: a click puts the next piece into it. */
		Blow,
		Catalyst,
		/** What the catalyst gives. */
		Gift
	};

	struct FSpot
	{
		FRPGArtRect Area;
		ESpot Kind = ESpot::None;
		FName Id;
		int32 Index = 0;
	};

	/** Begins anew with these two. */
	void Open(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, FName InFirst, FName InSecond);
	void Close() { First = Second = NAME_None; }
	bool IsOpen() const { return !Second.IsNone(); }
	FName GetSecond() const { return Second; }
	/** Nobody else has changed what it was opened for. Otherwise it closes. */
	bool IsStillTrue(const URPGInventoryComponent& Inventory, FName OnAnvil) const;

	bool IsGood() const { return bGood; }
	const RPGMerge::FPlan& GetPlan() const { return Plan; }
	const RPGMerge::FResult& GetResult() const { return Result; }

	/** Left and Right are the plates that it may fill. */
	TArray<FSpot> MakeSpots(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left) const;
	/** True when something was there. */
	bool Click(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left, const FIntPoint& Point);
	void Choose(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, ESpot Kind, FName Id, int32 Index);
	/** For scripts: "bond Chained", "lead WandNail", "trait Frenzy", "heart HeartEmberRime", "graft Kill", "catalyst SoulMalgrave Keen". */
	bool Script(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const TArray<FString>& Words);

	void PaintChoices(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left, const FVector2f& Mouse) const;
	/** What the mouse is on, in plain words. Lies over everything else, so paint it last. */
	void PaintTip(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left, const FVector2f& Mouse) const;
	/** The name of the new one and what it does. */
	void PaintName(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, float CenterX, float Y, int32 Width) const;
	void PaintResult(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Slip) const;

private:
	void WorkOut(const URPGDataSubsystem& Data);

	FName First;
	FName Second;
	RPGMerge::FOffer Offer;
	RPGMerge::FPlan Plan;
	RPGMerge::FResult Result;
	FString Problem;
	bool bGood = false;
};
