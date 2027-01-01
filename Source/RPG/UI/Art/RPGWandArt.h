#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/RPGArtPainter.h"

/**
 * Wands, drawn with FRPGArtPainter wherever they appear: the toolbar, the bag, tooltips and the crafting table.
 *
 *     const FRPGWandLook Look = FRPGWandLook::FromItem(ItemRow, SpellRow, Data); // any wand, merged ones too
 *     RPGWandArt::DrawWand(Painter, Look, X, Y, 40);                             // any size of 16 or more
 *     const FRPGWandCard Card = FRPGWandCard::FromItem(ItemRow, SpellRow, Data); // then fill in Traits
 *     RPGWandArt::DrawCard(Painter, Card, FRPGArtPainter::PlaceTooltip(Screen, Mouse, RPGWandArt::CardWidth, RPGWandArt::MeasureCard(Card)));
 *
 * Designs are painted in Tools/UI/wands.py under the ids of Items.json. An unknown id gets one of the known designs.
 */

class URPGDataSubsystem;

/** What a wand looks like. Two designs mean a merged wand: both heads, bound together with wire. */
struct FRPGWandLook
{
	/** Id of the wand in Items.json. */
	FName Design;
	/** None for a simple wand. The same as Design when a wand was merged with its like. */
	FName SecondDesign;
	/** Colour of the glowing head, and of the second one. */
	ERPGElement Element = ERPGElement::Arcane;
	ERPGElement SecondElement = ERPGElement::Arcane;
	ERPGRarity Rarity = ERPGRarity::Common;

	bool IsMerged() const { return !SecondDesign.IsNone(); }

	/** Colours the heads. Of two elements, each head gets the one that is its own. */
	void SetElements(ERPGElement Primary, ERPGElement Secondary);

	/**
	 * The design is that of FRPGItemRow::GetLookId. A merged wand also shows the design of its other parent, which Data finds.
	 * Without Data the two halves of its name have to do. Without the spell, every head has the usual colour of its design.
	 */
	static FRPGWandLook FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell = nullptr, const URPGDataSubsystem* Data = nullptr);
};

/** One slot of the toolbar, as the gameplay describes it. */
struct FRPGWandSlotView
{
	bool bLocked = false;
	/** Shown on a locked slot. */
	int32 UnlockLevel = 0;
	/** False for an open slot without a wand. */
	bool bHasWand = false;
	FName ItemId;
	FRPGWandLook Look;
	/** The attack. Only read while drawing. */
	const FRPGSpellRow* Spell = nullptr;
	/** False also for a blow that would be plain. */
	bool bEnoughMana = true;
	/** Without enough the blow is plain instead of refused. */
	bool bPlainBlows = false;
	/** What the attack costs, and of what. 0 shows nothing. */
	int32 Cost = 0;
	FLinearColor CostColor = FLinearColor::White;
	float CooldownRemaining = 0.f;
	float CooldownTotal = 0.f;
};

/** Everything a tooltip says about a wand. */
struct FRPGWandCard
{
	FRPGWandLook Look;
	FString Name;
	FString AttackName;
	/** One line. It wraps when it is longer. */
	FString AttackText;
	const FRPGSpellRow* Spell = nullptr;
	float Damage = 0.f;
	float ManaCost = 0.f;
	float Cooldown = 0.f;
	TArray<FString> Traits;

	static FRPGWandCard FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell, const URPGDataSubsystem* Data = nullptr);
};

/** Where the crafting table has its parts, for the mouse. */
struct FRPGTableLayout
{
	FRPGArtRect First;
	FRPGArtRect Second;
	FRPGArtRect Result;
};

namespace RPGWandArt
{
	/** A toolbar slot with its frame. The picture of 40 starts at 5. */
	constexpr int32 SlotSize = 50;
	constexpr int32 CardWidth = 204;
	constexpr int32 TableWidth = 364;
	constexpr int32 TableHeight = 134;

	/** Light colour of an element, for tints and text. */
	FLinearColor GetElementColor(ERPGElement Element);

	/**
	 * Any wand in a square of Size. Whole multiples of 16, 32, 40, 56 and 80 are used, centred in the square, so that pixels stay
	 * square. Glow is the light of the head: 1 when it is ready, 0 when it is burnt out.
	 */
	void DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, int32 X, int32 Y, int32 Size, float Glow = 1.f,
		const FLinearColor& Tint = FLinearColor::White);

	/** Time makes the head breathe. SinceReady is how long ago the cooldown ended, in seconds, for the flare. */
	void DrawSlot(FRPGArtPainter& Painter, const FRPGWandSlotView& View, int32 X, int32 Y, float Time, float SinceReady);
	/** The cost of an attack, or that it would be plain, against a right edge. */
	void DrawPrice(FRPGArtPainter& Painter, const FRPGWandSlotView& View, int32 Right, int32 Y);

	/** Height of the tooltip. Its width is CardWidth. */
	int32 MeasureCard(const FRPGWandCard& Card);
	void DrawCard(FRPGArtPainter& Painter, const FRPGWandCard& Card, const FRPGArtRect& Area);

	/** Two sockets and between them the ritual circle for the finished wand, TableWidth by TableHeight. */
	FRPGTableLayout GetTableLayout(int32 X, int32 Y);
	/** Null looks are empty places. Fire burns in the circle while both sockets are full and dims behind the result. */
	void DrawTable(FRPGArtPainter& Painter, int32 X, int32 Y, const FRPGWandLook* First, const FRPGWandLook* Second,
		const FRPGWandLook* Result, float Time);
}
