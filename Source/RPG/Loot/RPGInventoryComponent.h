#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGInterfaces.h"
#include "Engine/TimerHandle.h"
#include "Loot/RPGSaveGame.h"
#include "RPGInventoryComponent.generated.h"

class UInputAction;
namespace RPGMerge
{
	struct FPlan;
}

DECLARE_MULTICAST_DELEGATE(FRPGOnInventoryChanged);
DECLARE_MULTICAST_DELEGATE(FRPGOnEquipmentChanged);

/**
 * The player's toolbar of wands, or whatever weapon the class uses (they are all called wands in here), bag, worn items, gold and the two flasks. The only owner of gold.
 * Every wand in here is one of a kind: a crafted row in URPGDataSubsystem whose Id is the item id of its stack. A merged wand
 * names its two originals, which stay registered and are saved with it, so that they can be taken out again.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGInventoryComponent : public UActorComponent, public IRPGPlayerExtension, public IRPGWandSource, public IRPGFlaskSource
{
	GENERATED_BODY()

public:
	static constexpr int32 SlotCount = 40;
	/** Hat, Robe, Ring. Wands go to the toolbar instead. */
	static constexpr int32 EquipmentSlotCount = 3;
	/** What GetEquipmentIndex says about wands. Not a slot of GetEquipped. */
	static constexpr int32 WandEquipmentIndex = EquipmentSlotCount;


	URPGInventoryComponent();

	virtual void SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual const FRPGItemRow* GetBeltWand(int32 SlotIndex) const override;

	/** 0 to 2 for worn items, WandEquipmentIndex for wands, INDEX_NONE for everything that is only carried. */
	static int32 GetEquipmentIndex(ERPGItemType Type);

	/**
	 * Takes as many as fit and returns the rest. Worn items go straight into an empty equipment slot, and wands onto the first
	 * free key of the toolbar. A row of Items.json becomes a wand of its own here, a finished wand is taken as it is.
	 */
	int32 AddItem(FName ItemId, int32 Count);

	/** Default action of a bag slot: wears equipment, puts wands on a free key. Returns false when nothing happened. */
	bool UseSlot(int32 SlotIndex);

	/** Moves worn equipment to the bag. Fails when the bag is full. */
	bool Unequip(int32 EquipmentIndex);

	/** Sells one item or the whole stack and returns the gold earned. The last wand is not for sale. */
	int32 SellSlot(int32 SlotIndex, bool bWholeStack);

	// Wands

	/** Ids of all wands, the toolbar first and then in bag order. */
	TArray<FName> GetWands() const;
	/** By toolbar slot. NAME_None is a free key. */
	FName GetBeltWandId(int32 SlotIndex) const { return Belt.IsValidIndex(SlotIndex) ? Belt[SlotIndex] : FName(); }
	bool IsBeltSlotOpen(int32 SlotIndex) const;
	/** A weapon of the player's class. Others can be carried and sold, but not used. */
	bool CanUse(const FRPGItemRow& Row) const;
	/** Puts an owned wand on an open key. Whatever was there takes the place that the wand came from. */
	bool PlaceOnBelt(FName WandId, int32 SlotIndex);
	/** Moves a wand from the toolbar to the bag. Fails when the bag is full. */
	bool TakeOffBelt(int32 SlotIndex);
	/**
	 * Uses both wands up and makes the one that RPGMerge::Make shows for this plan, or for the fused one that it suggests. It takes the place of
	 * the first. Uses up the catalyst. Returns its id, or None in a fight and when it cannot be done.
	 */
	FName MergeWands(FName First, FName Second, const RPGMerge::FPlan* Plan = nullptr);
	/**
	 * Undoes a merge: both originals come back as they were, and the catalyst. The marrow that went into its ranks comes back, and what the merge
	 * melted is taken back, so that nothing is ever there twice. Needs one free place, two with a catalyst.
	 */
	bool TakeApart(FName WandId);

	// Ranks and marrow, docs/POWER.md

	/** What melted weapons leave. */
	int32 GetMarrow() const { return Marrow; }
	void AddMarrow(int32 Amount);
	/** 1 and one more for each boss whose seal the player has ever broken. */
	int32 GetHighestRank() const;
	/** Pays for the next rank. False without enough marrow, at the highest rank and in a fight. */
	bool RaiseRank(FName WandId);
	/** Turns a weapon that is not in the hand into marrow. */
	bool MeltWand(FName WandId);
	int32 CountItem(FName ItemId) const;

	// The weapon in the hand

	/** The weapon on the first key, or null. */
	const FRPGItemRow* GetSwornWeapon() const { return GetBeltWand(0); }
	/** Fails for an empty name and in a fight. */
	bool RenameWand(FName WandId, const FString& Name);
	/** Changes an owned wand where it is and tells everyone, which also saves it. */
	bool EditWand(FName WandId, TFunctionRef<void(FRPGItemRow&)> Edit);
	/** False in a fight, when nothing about the weapon may change. bExplain says so to the player. */
	bool CanChangeWands(bool bExplain) const;

	// The forge, docs/FORGE.md

	/** How many of this part the player has found, up to RPGForge::MostRank. */
	int32 GetPartRank(FName PartId) const;
	/** Puts a part into an owned weapon, or takes it out again with None. Blow counts from 1 and is only asked for pieces. Fails in a fight. */
	bool SetPart(FName WandId, ERPGPartSlot Slot, int32 Blow, FName PartId);
	/** Writes a reaction into the book. False if it was there. */
	bool LearnReaction(FName Reaction);
	const TArray<FName>& GetReactions() const { return Reactions; }
	/** All parts that the player has, one entry for each that was found. */
	const TArray<FName>& GetTrophies() const { return Trophies; }
	/** A piece or a heart was found, and its place in the weapon in the hand is still empty. */
	bool HasLooseParts() const;
	/** True when it is a new one. */
	bool AddTrophy(FName TrophyId);

	/** Throws all wands away and gives the two of a new game. For test scripts. */
	void ResetWands();
	/** The first weapons of the player's class, by Classes.json. Does nothing for someone who has a wand. */
	void GiveStarterWands();

	void AddGold(int32 Amount);
	int32 GetGold() const { return Gold; }

	/** Always SlotCount entries. Free slots are empty stacks. */
	const TArray<FRPGItemStack>& GetSlots() const { return Slots; }
	/** NAME_None when nothing is worn. */
	FName GetEquipped(int32 EquipmentIndex) const { return Equipped.IsValidIndex(EquipmentIndex) ? Equipped[EquipmentIndex] : NAME_None; }

	// The flasks. Potions are gone: one that is still found fills a sip, and one in an old save is gold.

	virtual FRPGFlaskView GetFlask(bool bHealth) const override;
	/** On the keys that potions had. */
	void DrinkHealthPotion() { Drink(true); }
	void DrinkManaPotion() { Drink(false); }
	/** Sips that are left. */
	int32 CountPotions(bool bHealth) const { return GetFlaskOf(bHealth).Sips; }
	/** 1 when a sip begins, 0 when it is down. */
	float GetPotionCooldownFraction() const;
	/** At a watchfire, and for whoever wakes up again. */
	void FillFlasks();
	/** What the player has found in chests makes the flasks larger. */
	void SetFlaskFinds(int32 Chests);

	/** The bag and the crafting window share the middle of the screen, so only one of them is open. */
	void ToggleInventory();
	void ToggleCrafting();
	/** Closes both windows. */
	void CloseInventory() { bInventoryOpen = false; bCraftingOpen = false; }
	bool IsInventoryOpen() const { return bInventoryOpen; }
	bool IsCraftingOpen() const { return bCraftingOpen; }

	/** The wands in the two sockets of the crafting table. Kept here so that they survive closing the window. */
	FName GetCraftSocket(int32 Index) const { return Index == 0 ? FirstSocket : SecondSocket; }
	void SetCraftSocket(int32 Index, FName Id) { (Index == 0 ? FirstSocket : SecondSocket) = Id; }

	void ExportTo(URPGSaveGame& Save) const;
	/** Replaces everything. Unknown items and impossible counts are dropped. Does not trigger pickup events. */
	void ImportFrom(const URPGSaveGame& Save);

	/** Any change to the bag, the equipment or the gold. */
	FRPGOnInventoryChanged OnInventoryChanged;
	FRPGOnEquipmentChanged OnEquipmentChanged;

private:
	int32 GetPlayerLevel() const;
	/** Null before the player is complete. */

	const FRPGItemRow* FindRow(FName ItemId) const;
	/** What the player calls the weapons of the class. */
	const TCHAR* GetNoun(bool bPlural = false) const;
	/** Whether a free slot may be taken for it. */
	bool HasRoomFor(const FRPGItemRow& Row) const;
	int32 AddToBag(const FRPGItemRow& Row, int32 Count);
	int32 AddWands(const FRPGItemRow& Row, int32 Count);
	/** Registers a finished wand under its own id, or under a new one when it has none yet or is owned already. */
	const FRPGItemRow* RegisterWand(const FRPGItemRow& Row) const;
	/** The rank that a weapon has when it is found. */
	int32 GetFoundRank(ERPGRarity Rarity) const;
	/** Says once what loading has changed about the weapons of an older game, when there is somebody to read it. */
	void TellOfRules();
	/** Gives an old or damaged wand of a save a valid attack and valid parents. False when nothing can be done. */
	bool RepairWand(FRPGItemRow& Wand) const;
	/** Finds the item of a save, turning old staves into wands. Null when it has to be dropped. */
	const FRPGItemRow* ImportItem(FName ItemId, TSet<FName>& SeenWands) const;
	int32 FindBagSlot(FName ItemId) const;
	int32 FindFreeBagSlot() const;
	int32 FindFreeBeltSlot() const;
	void PutInBag(int32 SlotIndex, FName ItemId);
	/** Tells everyone. Progression saves after it, so that two used-up wands never come back. */
	void BroadcastWandsChanged();
	bool EquipSlot(int32 SlotIndex, const FRPGItemRow& Row);
	struct FFlask
	{
		int32 Sips = 0;
		int32 Most = 0;
		double RefusedAt = -1000.0;
	};
	const FFlask& GetFlaskOf(bool bHealth) const { return bHealth ? LifeFlask : PoolFlask; }
	void Drink(bool bHealth);
	/** Waits a moment when the hands are still busy. */
	void TryDrink();
	void Swallow();
	void StopDrinking();
	/** Returns how many of them went into the flask. */
	int32 PourIn(const FRPGItemRow& Potion, int32 Count);
	/** What a sip gives, as a multiple. */
	float GetPotionPower() const;
	void RemoveFromSlot(int32 SlotIndex, int32 Count);
	void ApplyEquipmentStats(int32 EquipmentIndex);
	void Notify(const FString& Message) const;

	UPROPERTY(Transient) TArray<FRPGItemStack> Slots;
	UPROPERTY(Transient) TArray<FName> Equipped;
	UPROPERTY(Transient) TArray<FName> Belt;
	UPROPERTY(Transient) TArray<FName> Trophies;
	UPROPERTY(Transient) TArray<FName> Reactions;
	/** Maps the bag, the anvil and the potions to the chosen keys, now and after every change. */
	void RemapKeys();

	TWeakObjectPtr<UInputMappingContext> MappedContext;
	UPROPERTY(Transient) TObjectPtr<UInputAction> InventoryAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> CraftingAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> HealthPotionAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> ManaPotionAction;

	mutable TWeakObjectPtr<UActorComponent> ProgressSource;
	int32 Gold = 0;
	int32 Marrow = 0;
	/** Paid for what the rules took from the weapons of an old save, until the player has been told. */
	int32 Payback = 0;
	FTimerHandle RulesTimer;
	FFlask LifeFlask;
	FFlask PoolFlask;
	FTimerHandle DrinkTimer;
	bool bDrinksLife = true;
	double DrinkBegan = -1000.0;
	double DrinkEnds = -1000.0;
	double DrinkWantedUntil = -1000.0;
	/** Towards the next sip, with the upgrade RedRefill. */
	int32 KillsSinceSip = 0;
	double NextFullMessageTime = 0.0;
	bool bInventoryOpen = false;
	bool bCraftingOpen = false;
	FName FirstSocket;
	FName SecondSocket;
};
