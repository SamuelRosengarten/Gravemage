#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Crafting/RPGPanelSkin.h"
#include "Crafting/RPGWandCraft.h"
#include "Widgets/DeclarativeSyntaxSupport.h"
#include "Widgets/SLeafWidget.h"

class ARPGHUD;
class IInputProcessor;
class URPGDataSubsystem;
class URPGInventoryComponent;

/**
 * The crafting table: the toolbar and every wand on the left. On the right two sockets and the exact result, each above its own
 * column of numbers. Click to place or drag and drop. It covers the screen, but only the window itself handles the mouse.
 * This class is layout and behaviour. The look is in RPGPanelSkin.
 *
 * For families with oaths it is the anvil, and the right side has three pages: swear an oath, forge an heir, look at the family.
 * They are in SRPGCraftingAnvil.cpp. Places and sizes of both are in RPGCraftingLayout.h.
 */
class SRPGCraftingPanel : public SLeafWidget
{
public:
	SLATE_BEGIN_ARGS(SRPGCraftingPanel) {}
		SLATE_ARGUMENT(TWeakObjectPtr<ARPGHUD>, Hud)
	SLATE_END_ARGS()

	virtual ~SRPGCraftingPanel() override;

	void Construct(const FArguments& InArgs);

	virtual int32 OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
		FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const override;
	virtual FVector2D ComputeDesiredSize(float LayoutScaleMultiplier) const override;
	/** Finishes a merge when its charge is full. Does not run while the window is closed, which cancels the merge. */
	virtual void Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime) override;

	virtual FReply OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual FReply OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent) override;
	virtual void OnMouseLeave(const FPointerEvent& MouseEvent) override;
	virtual void OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent) override;

	/** Only while a name is being written. Otherwise every click would take the keys away from the game. */
	virtual bool SupportsKeyboardFocus() const override { return bNaming; }
	virtual FReply OnKeyChar(const FGeometry& MyGeometry, const FCharacterEvent& InCharacterEvent) override;
	virtual void OnFocusLost(const FFocusEvent& InFocusEvent) override;
	/** Every key while a name is being written, before the game and the menus hear it. False when nobody writes. */
	bool HandleNameKey(const FKey& Key);

private:
	enum class EArea : uint8
	{
		None,
		Wand,
		Belt,
		Socket,
		/** What a merge would give. Only for its tooltip. */
		Result,
		Action,

		// Of the anvil
		Tab,
		Oath,
		Attack,
		Honour,
		Ancestor
	};

	struct FHit
	{
		bool bInWindow = false;
		EArea Area = EArea::None;
		int32 Index = INDEX_NONE;
		/** The wand there. NAME_None for an empty place. */
		FName Id;
	};

	enum class EAction : uint8
	{
		None,
		Merge,
		TakeApart,
		Swear,
		Rename
	};

	/** What the window shows, read again for every frame and every click so that it can never be out of date. */
	struct FModel
	{
		URPGInventoryComponent* Inventory = nullptr;
		const URPGDataSubsystem* Data = nullptr;
		/** The toolbar first. */
		TArray<FName> Wands;
		/** Wands that the player no longer has are left out. */
		FName Sockets[2];
		EAction Action = EAction::None;
		/** Why the two sockets cannot be merged. */
		FString Problem;
		/** The exact result of a merge. */
		FRPGItemRow ResultWand;
		FRPGSpellRow ResultAttack;

		// Of the anvil
		bool bOaths = false;
		bool bFight = false;
		int32 Page = 0;
		/** Everything that the heir could carry on, for two weapons that can have one. */
		RPGWandCraft::FHeir Heir;
		/** The weapon whose family is shown. */
		FName Root;
	};

	/** One place in the picture of a family. */
	struct FAncestor
	{
		FName Id;
		FVector2f Corner = FVector2f::ZeroVector;
		float Size = 0.f;
		/** Of the child in the same list. */
		int32 Child = INDEX_NONE;
	};

	/** One line of a description or a tooltip. */
	struct FLine
	{
		FString Text;
		FString RightText;
		RPGPanelSkin::EText Style = RPGPanelSkin::EText::Body;
		RPGPanelSkin::ETone Tone = RPGPanelSkin::ETone::Normal;
		/** Instead of the tone. */
		TOptional<FLinearColor> Color;
		/** Room above. */
		float Gap = 0.f;
	};

	bool BuildModel(FModel& OutModel) const;
	FHit HitTest(const FModel& Model, const FVector2f& Point, const FVector2f& ScreenSize) const;
	/** Updates MousePoint and returns the size of the screen in units of the canvas. */
	FVector2f TrackMouse(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent);
	static const FRPGSpellRow* FindAttack(const URPGDataSubsystem& Data, const FRPGItemRow* Wand);

	// Behaviour
	void PlaceInSocket(const FModel& Model, FName Id, int32 SocketIndex);
	void PlaceInNextSocket(const FModel& Model, FName Id);
	void RunAction(const FModel& Model);
	void FinishMerge();
	void Click(const FModel& Model, const FHit& Hit);
	void RightClick(const FModel& Model, const FHit& Hit);
	void Drop(const FModel& Model, const FHit& Target);
	bool IsDragging() const;
	bool IsMerging() const { return MergeEnd > 0.0; }

	// Text
	/** What the attack does and the traits of the wand. */
	static void AddDescription(TArray<FLine>& Lines, ERPGResource Resource, const FRPGItemRow& Wand, const FRPGSpellRow& Attack, float Width);
	static bool IsWorthALine(const RPGWandCraft::FWandLine& Number);
	static float GetHeight(const TArray<FLine>& Lines);
	static void DrawLines(RPGPanelSkin::FCanvas& Painter, const TArray<FLine>& Lines, float X, float Y, float Width, float Bottom);

	// Painting
	void DrawBelt(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	void DrawWands(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	void DrawRecipes(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin) const;
	/** The two sockets, the result and the button. */
	void DrawMerge(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	/** The table below them, and what the attack does. */
	void DrawNumbers(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin) const;
	void DrawTooltip(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FHit& Hover) const;
	/** In a slot of Size. Draws nothing without a wand. */
	static void DrawWand(RPGPanelSkin::FCanvas& Painter, const URPGDataSubsystem& Data, const FRPGItemRow* Wand, float X, float Y, float Size, float Opacity = 1.f);

	// The anvil
	void BuildAnvil(FModel& OutModel) const;
	/** False when nothing of the page is there. */
	bool HitTestAnvil(const FModel& Model, const FVector2f& Local, FHit& OutHit) const;
	static bool IsOfAnvil(EArea Area) { return Area >= EArea::Tab; }
	void ClickAnvil(const FModel& Model, const FHit& Hit);
	/** What the player has decided for these two parents. */
	RPGWandCraft::FHeirPlan GetPlan(const FModel& Model) const;
	/** The oath that is explained: the one under the mouse, the picked one, or the one that is sworn. */
	const FRPGOathRow* FindShownOath(const FModel& Model, const FHit& Hover) const;
	static TArray<FAncestor> ListFamily(const FModel& Model);
	void BeginNaming(const FModel& Model);
	void EndNaming(bool bKeep);
	/** Oath, honours and shames of a weapon. */
	static void AddDeeds(TArray<FLine>& Lines, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Width);

	void DrawAnvil(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	void DrawOaths(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	/** What the heir carries on, below the sockets. */
	void DrawHeir(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	/** What an attack or an honour in the lists does. False when the mouse is not on one. */
	bool DrawChoiceTooltip(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FHit& Hover) const;
	void DrawFamily(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const;
	void DrawButton(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover, const FString& Label) const;

	TWeakObjectPtr<ARPGHUD> HudPtr;
	/** In units of the canvas. Far outside while the mouse is elsewhere. */
	FVector2f MousePoint = FVector2f(-1000.f, -1000.f);

	/** Left button held on something that can be dragged. */
	FHit Pressed;
	FVector2f PressPoint = FVector2f::ZeroVector;
	int32 WandScroll = 0;
	/** Slate time when the charge is full, or 0. */
	double MergeEnd = 0.0;
	/** The wands that were in the sockets when it began. */
	FName Merging[2];

	// Of the anvil
	FName PickedOath;
	FName FamilyRoot;
	/** Only counts for the two weapons it was made for. */
	RPGWandCraft::FHeirPlan HeirPlan;
	FName PlannedFor[2];
	bool bNaming = false;
	FName NamedWeapon;
	FString NewName;
	/** Listens to the keys while a name is being written. */
	TSharedPtr<IInputProcessor> NameInput;
};
