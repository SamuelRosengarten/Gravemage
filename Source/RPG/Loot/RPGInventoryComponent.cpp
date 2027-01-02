#include "Loot/RPGInventoryComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGMerge.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputLibrary.h"
#include "GameFramework/Actor.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Forge/RPGForge.h"
#include "Forge/RPGForgeScene.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGFlaskTuning
{
	constexpr int32 FirstSips = 3;
	constexpr int32 MostSips = 8;
	constexpr int32 FirstPoolSips = 2;
	constexpr int32 MostPoolSips = 5;
	/** So many opened chests hold one more sip of life, and so many one more of the other. */
	constexpr int32 ChestsPerSip = 4;
	constexpr int32 ChestsPerPoolSip = 6;
	/** Of all life, and of the whole pool. */
	constexpr float LifeShare = 0.45f;
	constexpr float PoolShare = 0.5f;
	constexpr float SipSeconds = 0.9f;
	constexpr float SipWalk = 0.35f;
	/** With the upgrade QuickSip. Less than 1, or the hands would be free. */
	constexpr float QuickSeconds = 0.45f;
	constexpr float QuickWalk = 0.95f;
	/** A key that is pressed this many seconds too early is not lost. */
	constexpr double DrinkBuffer = 0.2;
	constexpr int32 KillsPerSip = 8;
}

namespace RPGInventoryPrivate
{
	constexpr int32 MaxGold = 999999999;
	constexpr int32 MaxMarrow = 9999;
	/** After loading, until the screen is there. */
	constexpr float TellAfter = 4.f;
	constexpr double FullMessageInterval = 4.0;

	const TCHAR* const EquipmentSources[URPGInventoryComponent::EquipmentSlotCount] =
	{
		TEXT("Equipment.Hat"), TEXT("Equipment.Robe"), TEXT("Equipment.Ring")
	};

	/** For wands that have forgotten what they were, when their class has no first weapon either. */
	const TCHAR* const PlainWand = TEXT("StaffTwig");

	int32 GetMaxStack(const FRPGItemRow& Row)
	{
		return URPGInventoryComponent::GetEquipmentIndex(Row.Type) == INDEX_NONE ? FMath::Max(1, Row.MaxStack) : 1;
	}
}

URPGInventoryComponent::URPGInventoryComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	Slots.SetNum(SlotCount);
	Equipped.Init(NAME_None, EquipmentSlotCount);
	Belt.Init(NAME_None, RPGWandBelt::SlotCount);
	LifeFlask.Sips = LifeFlask.Most = RPGFlaskTuning::FirstSips;
	PoolFlask.Sips = PoolFlask.Most = RPGFlaskTuning::FirstPoolSips;
}

void URPGInventoryComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.AddWeakLambda(this, [this](const FRPGEnemyKilledEvent& Event)
		{
			const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
			if (Stats && Stats->HasPerk(ERPGPerk::RedRefill) && ++KillsSinceSip >= RPGFlaskTuning::KillsPerSip)
			{
				KillsSinceSip = 0;
				LifeFlask.Sips = FMath::Min(LifeFlask.Most, LifeFlask.Sips + 1);
				OnInventoryChanged.Broadcast();
			}
		});
	}
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->OnRested.AddUObject(this, &URPGInventoryComponent::FillFlasks);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnPostureBroken.AddUObject(this, &URPGInventoryComponent::StopDrinking);
		Health->OnDeath.AddWeakLambda(this, [this](const FRPGDamageInfo&) { StopDrinking(); });
	}
	if (ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner()))
	{
		Player->OnDash.AddUObject(this, &URPGInventoryComponent::StopDrinking);
	}
}

void URPGInventoryComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
	}
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(DrinkTimer);
		World->GetTimerManager().ClearTimer(RulesTimer);
	}
	Super::EndPlay(EndPlayReason);
}

int32 URPGInventoryComponent::GetEquipmentIndex(ERPGItemType Type)
{
	switch (Type)
	{
	case ERPGItemType::Hat: return 0;
	case ERPGItemType::Robe: return 1;
	case ERPGItemType::Ring: return 2;
	case ERPGItemType::Staff: return WandEquipmentIndex;
	default: return INDEX_NONE;
	}
}

void URPGInventoryComponent::SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context)
{
	if (!InventoryAction)
	{
		const auto CreateButton = [this](const TCHAR* ActionName)
		{
			UInputAction* Action = NewObject<UInputAction>(this, ActionName);
			Action->ValueType = EInputActionValueType::Boolean;
			return Action;
		};
		InventoryAction = CreateButton(TEXT("IA_Inventory"));
		CraftingAction = CreateButton(TEXT("IA_Crafting"));
		HealthPotionAction = CreateButton(TEXT("IA_HealthPotion"));
		ManaPotionAction = CreateButton(TEXT("IA_ManaPotion"));
	}
	// The context keeps its keys between possessions.
	if (MappedContext.Get() != &Context)
	{
		MappedContext = &Context;
		RemapKeys();
		RPGKeys::OnChanged().RemoveAll(this);
		RPGKeys::OnChanged().AddUObject(this, &URPGInventoryComponent::RemapKeys);
	}

	Input.BindAction(InventoryAction, ETriggerEvent::Started, this, &URPGInventoryComponent::ToggleInventory);
	Input.BindAction(CraftingAction, ETriggerEvent::Started, this, &URPGInventoryComponent::ToggleCrafting);
	Input.BindAction(HealthPotionAction, ETriggerEvent::Started, this, &URPGInventoryComponent::DrinkHealthPotion);
	Input.BindAction(ManaPotionAction, ETriggerEvent::Started, this, &URPGInventoryComponent::DrinkManaPotion);
}

void URPGInventoryComponent::RemapKeys()
{
	UInputMappingContext* Context = MappedContext.Get();
	if (!Context)
	{
		return;
	}
	const TPair<UInputAction*, ERPGAction> Buttons[] = {
		{ InventoryAction.Get(), ERPGAction::Bag }, { CraftingAction.Get(), ERPGAction::Anvil },
		{ HealthPotionAction.Get(), ERPGAction::HealthPotion }, { ManaPotionAction.Get(), ERPGAction::ManaPotion } };
	for (const TPair<UInputAction*, ERPGAction>& Button : Buttons)
	{
		Context->UnmapAllKeysFromAction(Button.Key);
		for (const FKey& Key : { RPGKeys::GetKey(Button.Value), RPGKeys::GetPad(Button.Value) })
		{
			if (Key.IsValid())
			{
				Context->MapKey(Button.Key, Key);
			}
		}
	}
	UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(Context);
}

void URPGInventoryComponent::ToggleInventory()
{
	bInventoryOpen = !bInventoryOpen;
	bCraftingOpen = false;
	URPGEventSubsystem::PlayCue(this, bInventoryOpen ? TEXT("WingsOpen") : TEXT("MenuClose"));
}

void URPGInventoryComponent::ToggleCrafting()
{
	// The weapon stays as it is until the fight is over.
	if (!bCraftingOpen && !CanChangeWands(true))
	{
		return;
	}
	bCraftingOpen = !bCraftingOpen;
	bInventoryOpen = false;
	URPGEventSubsystem::PlayCue(this, bCraftingOpen ? TEXT("WingsOpen") : TEXT("MenuClose"));
}

const FRPGItemRow* URPGInventoryComponent::FindRow(FName ItemId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	return Data && !ItemId.IsNone() ? Data->FindItem(ItemId) : nullptr;
}

const TCHAR* URPGInventoryComponent::GetNoun(bool bPlural) const
{
	return RPGClasses::GetWeaponNoun(RPGClasses::GetFamily(GetOwner()), bPlural);
}

bool URPGInventoryComponent::CanUse(const FRPGItemRow& Row) const
{
	return RPGWandCraft::IsWand(Row) && Row.Wand.Family == RPGClasses::GetFamily(GetOwner());
}

void URPGInventoryComponent::Notify(const FString& Message) const
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(FText::FromString(Message));
	}
}

int32 URPGInventoryComponent::AddItem(FName ItemId, int32 Count)
{
	if (Count <= 0)
	{
		return 0;
	}
	const FRPGItemRow* Row = FindRow(ItemId);
	if (!Row)
	{
		UE_LOG(LogRPG, Warning, TEXT("Unknown item '%s'"), *ItemId.ToString());
		return 0;
	}

	int32 Remaining = Count;
	bool bEquipped = false;
	const bool bWand = RPGWandCraft::IsWand(*Row);
	if (bWand)
	{
		Remaining = AddWands(*Row, Count);
	}
	else if (Row->Type == ERPGItemType::Gold)
	{
		AddGold(Count);
		Remaining = 0;
	}
	else if (Row->Type == ERPGItemType::Potion)
	{
		AddGold(FMath::Max(0, Row->GoldValue) * (Count - PourIn(*Row, Count)));
		Remaining = 0;
	}
	else
	{
		const int32 EquipmentIndex = GetEquipmentIndex(Row->Type);
		if (Equipped.IsValidIndex(EquipmentIndex) && Equipped[EquipmentIndex].IsNone())
		{
			Equipped[EquipmentIndex] = ItemId;
			ApplyEquipmentStats(EquipmentIndex);
			--Remaining;
			bEquipped = true;
		}
		Remaining = AddToBag(*Row, Remaining);
	}

	if (Remaining < Count && !bWand)
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnItemPickedUp.Broadcast(ItemId, Count - Remaining);
		}
		OnInventoryChanged.Broadcast();
	}
	if (bEquipped)
	{
		OnEquipmentChanged.Broadcast();
	}

	const UWorld* World = GetWorld();
	if (Remaining > 0 && World && World->GetTimeSeconds() >= NextFullMessageTime)
	{
		NextFullMessageTime = World->GetTimeSeconds() + RPGInventoryPrivate::FullMessageInterval;
		Notify(TEXT("Your bag is full. Something is already leaking."));
	}
	return Remaining;
}

// ---------------------------------------------------------------------------------------------------------------------
// Wands

int32 URPGInventoryComponent::GetPlayerLevel() const
{
	if (!ProgressSource.IsValid() && GetOwner())
	{
		for (UActorComponent* Component : GetOwner()->GetComponents())
		{
			if (Cast<IRPGProgressSource>(Component))
			{
				ProgressSource = Component;
				break;
			}
		}
	}
	const IRPGProgressSource* Source = Cast<IRPGProgressSource>(ProgressSource.Get());
	return Source ? Source->GetProgress().Level : 1;
}

bool URPGInventoryComponent::IsBeltSlotOpen(int32 SlotIndex) const
{
	return Belt.IsValidIndex(SlotIndex) && GetPlayerLevel() >= RPGWandBelt::GetUnlockLevel(SlotIndex);
}


const FRPGItemRow* URPGInventoryComponent::GetBeltWand(int32 SlotIndex) const
{
	return FindRow(GetBeltWandId(SlotIndex));
}

TArray<FName> URPGInventoryComponent::GetWands() const
{
	TArray<FName> Wands;
	for (const FName& WandId : Belt)
	{
		if (!WandId.IsNone())
		{
			Wands.Add(WandId);
		}
	}
	for (const FRPGItemStack& Stack : Slots)
	{
		const FRPGItemRow* Row = Stack.IsEmpty() ? nullptr : FindRow(Stack.ItemId);
		if (Row && RPGWandCraft::IsWand(*Row))
		{
			Wands.Add(Stack.ItemId);
		}
	}
	return Wands;
}

int32 URPGInventoryComponent::FindBagSlot(FName ItemId) const
{
	return Slots.IndexOfByPredicate([ItemId](const FRPGItemStack& Stack) { return !Stack.IsEmpty() && Stack.ItemId == ItemId; });
}

int32 URPGInventoryComponent::FindFreeBagSlot() const
{
	return Slots.IndexOfByPredicate([](const FRPGItemStack& Stack) { return Stack.IsEmpty(); });
}

int32 URPGInventoryComponent::FindFreeBeltSlot() const
{
	for (int32 SlotIndex = 0; SlotIndex < Belt.Num(); ++SlotIndex)
	{
		if (Belt[SlotIndex].IsNone() && IsBeltSlotOpen(SlotIndex))
		{
			return SlotIndex;
		}
	}
	return INDEX_NONE;
}

void URPGInventoryComponent::PutInBag(int32 SlotIndex, FName ItemId)
{
	Slots[SlotIndex].ItemId = ItemId;
	Slots[SlotIndex].Count = ItemId.IsNone() ? 0 : 1;
}

void URPGInventoryComponent::BroadcastWandsChanged()
{
	OnInventoryChanged.Broadcast();
	OnEquipmentChanged.Broadcast();
}

const FRPGItemRow* URPGInventoryComponent::RegisterWand(const FRPGItemRow& Row) const
{
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	if (!Data || !RPGSpellFusion::FindOrBuild(*Data, Row.Wand.SpellId))
	{
		return nullptr;
	}
	FRPGItemRow Wand = Row;
	if (!RPGWandCraft::IsInstanceId(Wand.Id) || GetWands().Contains(Wand.Id))
	{
		Wand.Id = RPGWandCraft::MakeId();
	}
	return Data->RegisterItem(Wand);
}

int32 URPGInventoryComponent::AddWands(const FRPGItemRow& Row, int32 Count)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	while (Data && Count > 0)
	{
		const int32 BeltSlot = CanUse(Row) ? FindFreeBeltSlot() : INDEX_NONE;
		const int32 BagSlot = HasRoomFor(Row) ? FindFreeBagSlot() : INDEX_NONE;
		if (BeltSlot == INDEX_NONE && BagSlot == INDEX_NONE)
		{
			break;
		}
		FRPGItemRow Found = Row.Wand.bInstance ? Row : RPGWandCraft::Roll(*Data, Row, Row.Rarity);
		if (!Found.Wand.IsMerged() && Found.Wand.Fed == 0)
		{
			Found.Wand.Rank = FMath::Max(Found.Wand.Rank, GetFoundRank(Found.Rarity));
			RPGBond::WorkOut(*Data, Found);
		}
		const FRPGItemRow* Wand = RegisterWand(Found);
		if (!Wand)
		{
			UE_LOG(LogRPG, Warning, TEXT("The wand '%s' has no attack"), *Row.Id.ToString());
			break;
		}
		if (BeltSlot != INDEX_NONE)
		{
			Belt[BeltSlot] = Wand->Id;
		}
		else
		{
			PutInBag(BagSlot, Wand->Id);
		}
		--Count;
		// Whoever has held a weapon knows its grip.
		const FName Grip = Wand->Wand.Grip;
		AddTrophy(Grip);

		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnItemPickedUp.Broadcast(Wand->Id, 1);
		}
		if (const FRPGSpellRow* Attack = Data->FindSpell(Wand->Wand.SpellId))
		{
			// The pickup line only has room for the name. The attack is what matters.
			Notify(FString::Printf(TEXT("%s: %s [%s]"), *Wand->DisplayName, *Attack->DisplayName,
				BeltSlot != INDEX_NONE ? TEXT("in your hand") : TEXT("bag")));
		}
		BroadcastWandsChanged();
	}
	return Count;
}

bool URPGInventoryComponent::PlaceOnBelt(FName WandId, int32 SlotIndex)
{
	const FRPGItemRow* Row = FindRow(WandId);
	if (!Row || !CanUse(*Row) || !IsBeltSlotOpen(SlotIndex))
	{
		return false;
	}
	const int32 FromBelt = Belt.Find(WandId);
	const int32 FromBag = FindBagSlot(WandId);
	if ((SlotIndex == 0 || FromBelt == 0) && !CanChangeWands(true))
	{
		return false;
	}
	if (FromBelt != INDEX_NONE)
	{
		Belt.Swap(FromBelt, SlotIndex);
	}
	else if (FromBag != INDEX_NONE)
	{
		PutInBag(FromBag, Belt[SlotIndex]);
		Belt[SlotIndex] = WandId;
	}
	else
	{
		return false;
	}
	BroadcastWandsChanged();
	return true;
}

bool URPGInventoryComponent::TakeOffBelt(int32 SlotIndex)
{
	if (GetBeltWandId(SlotIndex).IsNone() || (SlotIndex == 0 && !CanChangeWands(true)))
	{
		return false;
	}
	Notify(TEXT("You need something in your hand. Pick another weapon instead."));
	return false;
}

bool URPGInventoryComponent::CanChangeWands(bool bExplain) const
{
	for (const UActorComponent* Component : GetOwner() ? GetOwner()->GetComponents() : TSet<UActorComponent*>())
	{
		const IRPGFightSense* Source = Cast<IRPGFightSense>(Component);
		if (Source && Source->IsInFight())
		{
			if (bExplain)
			{
				Notify(TEXT("Not in a fight."));
			}
			return false;
		}
	}
	return true;
}

bool URPGInventoryComponent::EditWand(FName WandId, TFunctionRef<void(FRPGItemRow&)> Edit)
{
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	const FRPGItemRow* Row = FindRow(WandId);
	if (!Data || !Row || !Row->Wand.bInstance || !GetWands().Contains(WandId))
	{
		return false;
	}
	FRPGItemRow Changed = *Row;
	Edit(Changed);
	Changed.Id = WandId;
	RPGWandCraft::Sanitize(Changed);
	RPGForge::Sanitize(*Data, Changed.Wand);
	RPGBond::WorkOut(*Data, Changed);
	// Another head may lead now.
	RPGSpellFusion::FindOrBuild(*Data, Changed.Wand.SpellId);
	// In place, so that everyone who holds the row sees the change.
	Data->RegisterItem(Changed);
	BroadcastWandsChanged();
	return true;
}

int32 URPGInventoryComponent::GetPartRank(FName PartId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGTrophyRow* Part = Data ? Data->FindTrophy(PartId) : nullptr;
	if (Part && Part->IsMixed())
	{
		// Whoever has both hearts can make one of them.
		return Trophies.Contains(Part->MadeOf[0]) && Trophies.Contains(Part->MadeOf[1]) ? 1 : 0;
	}
	int32 Rank = 0;
	for (const FName& Id : Trophies)
	{
		Rank += Id == PartId ? 1 : 0;
	}
	return Rank;
}

bool URPGInventoryComponent::HasLooseParts() const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = GetSwornWeapon();
	if (!Data || !Weapon)
	{
		return false;
	}
	const FRPGWandProps& Wand = Weapon->Wand;
	const bool bBlowFree = Wand.GetPiece(1).IsNone() || Wand.GetPiece(2).IsNone() || Wand.GetPiece(3).IsNone();
	return Trophies.ContainsByPredicate([&](const FName& Id)
	{
		const FRPGTrophyRow* Part = Data->FindTrophy(Id);
		return Part && (Part->Slot == ERPGPartSlot::Blow ? bBlowFree && !Wand.Pieces.Contains(Id) : Part->Slot == ERPGPartSlot::Heart && Wand.Heart.IsNone());
	});
}

bool URPGInventoryComponent::AddTrophy(FName TrophyId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGTrophyRow* Part = Data ? Data->FindTrophy(TrophyId) : nullptr;
	const int32 Rank = GetPartRank(TrophyId);
	// Mixed hearts are made, not found.
	if (!Part || Part->IsMixed() || Rank >= (Part->Slot == ERPGPartSlot::Blow ? RPGForge::MostRank : 1))
	{
		return false;
	}
	Trophies.Add(TrophyId);
	// The first weapons bring their grips along without a word.
	constexpr int32 FirstWeapons = 2;
	URPGForgeViewComponent* View = URPGForgeViewComponent::Find(GetOwner());
	if (View && (Part->Slot != ERPGPartSlot::Grip || GetWands().Num() > FirstWeapons))
	{
		View->Found(TrophyId, Rank + 1);
	}
	BroadcastWandsChanged();
	return true;
}

bool URPGInventoryComponent::SetPart(FName WandId, ERPGPartSlot Slot, int32 Blow, FName PartId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGTrophyRow* Part = Data && !PartId.IsNone() ? Data->FindTrophy(PartId) : nullptr;
	// A weapon always has a grip.
	if ((!PartId.IsNone() && (!Part || Part->Slot != Slot || GetPartRank(PartId) == 0)) || (PartId.IsNone() && Slot == ERPGPartSlot::Grip) || !CanChangeWands(true))
	{
		return false;
	}
	const FRPGItemRow* Weapon = FindRow(WandId);
	if (Part && Part->IsMixed() && !(Weapon && Weapon->Wand.IsMerged()))
	{
		Notify(TEXT("Only a merged weapon holds two hearts."));
		return false;
	}
	const bool bDone = EditWand(WandId, [Slot, Blow, PartId](FRPGItemRow& Row)
	{
		switch (Slot)
		{
		case ERPGPartSlot::Grip: Row.Wand.Grip = PartId; break;
		case ERPGPartSlot::Heart: Row.Wand.Heart = PartId; break;
		default:
			Row.Wand.Pieces.SetNum(RPGForge::Blows);
			Row.Wand.Pieces[FMath::Clamp(Blow, 1, RPGForge::Blows) - 1] = PartId;
			break;
		}
	});
	if (bDone)
	{
		OnInventoryChanged.Broadcast();
	}
	return bDone;
}

bool URPGInventoryComponent::LearnReaction(FName Reaction)
{
	const RPGForge::FReaction* Row = RPGForge::FindReactionRow(Reaction);
	if (!Row || Reactions.Contains(Reaction))
	{
		return false;
	}
	Reactions.Add(Reaction);
	Notify(FString::Printf(TEXT("%s! %s"), Row->Name, Row->Text));
	return true;
}

bool URPGInventoryComponent::RenameWand(FName WandId, const FString& Name)
{
	const FString Clean = Name.TrimStartAndEnd();
	return !Clean.IsEmpty() && CanChangeWands(true) && EditWand(WandId, [&Clean](FRPGItemRow& Wand) { Wand.DisplayName = Clean; });
}

FName URPGInventoryComponent::MergeWands(FName First, FName Second, const RPGMerge::FPlan* Plan)
{
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	const TArray<FName> Owned = GetWands();
	const FRPGItemRow* FirstRow = FindRow(First);
	const FRPGItemRow* SecondRow = FindRow(Second);
	if (!Data || First == Second || !FirstRow || !SecondRow || !Owned.Contains(First) || !Owned.Contains(Second) || !CanChangeWands(true))
	{
		return FName();
	}
	const RPGMerge::FPlan Chosen = Plan ? *Plan : RPGMerge::Suggest(*Data, *FirstRow, *SecondRow, RPGBond::Fused);
	if (!Chosen.Catalyst.IsNone() && CountItem(Chosen.Catalyst) == 0)
	{
		return FName();
	}
	RPGMerge::FResult Result;
	FString Problem;
	if (!RPGMerge::Make(*Data, *FirstRow, *SecondRow, Chosen, Result, &Problem))
	{
		UE_LOG(LogRPG, Log, TEXT("Forge: no merge. %s"), *Problem);
		return FName();
	}
	Data->RegisterSpell(Result.Attack);
	const FRPGItemRow* Merged = RegisterWand(Result.Weapon);
	if (!Merged)
	{
		return FName();
	}

	// Remembers where both were. The new one stays on the toolbar when any of them was there.
	const int32 FirstBelt = Belt.Find(First);
	const int32 SecondBelt = Belt.Find(Second);
	const int32 FirstBag = FindBagSlot(First);
	for (const int32 BagSlot : { FirstBag, FindBagSlot(Second) })
	{
		if (BagSlot != INDEX_NONE)
		{
			PutInBag(BagSlot, NAME_None);
		}
	}
	for (const int32 BeltSlot : { FirstBelt, SecondBelt })
	{
		if (BeltSlot != INDEX_NONE)
		{
			Belt[BeltSlot] = NAME_None;
		}
	}
	const int32 Target = FirstBelt != INDEX_NONE ? FirstBelt : SecondBelt;
	if (Target != INDEX_NONE)
	{
		Belt[Target] = Merged->Id;
	}
	else
	{
		PutInBag(FirstBag, Merged->Id);
	}
	if (const int32 Catalyst = FindBagSlot(Merged->Wand.Catalyst); Catalyst != INDEX_NONE)
	{
		RemoveFromSlot(Catalyst, 1);
	}
	Marrow = FMath::Clamp(Marrow + Merged->Wand.Melted, 0, RPGInventoryPrivate::MaxMarrow);
	UE_LOG(LogRPG, Log, TEXT("Forge: %s, %s, rank %d, strain %d of %d, measure %.2f, %d marrow melted, curse %s"), *Merged->DisplayName, *Merged->Wand.SpellId.ToString(),
		Merged->Wand.Rank, Result.Strain, Result.Bears, Merged->Wand.Measure, Merged->Wand.Melted, *Merged->Wand.Curse.ToString());
	BroadcastWandsChanged();
	return Merged->Id;
}

bool URPGInventoryComponent::TakeApart(FName WandId)
{
	const FRPGItemRow* Row = FindRow(WandId);
	if (!Row || !Row->Wand.IsMerged() || !GetWands().Contains(WandId) || !FindRow(Row->Wand.Parents[0]) || !FindRow(Row->Wand.Parents[1]) || !CanChangeWands(true))
	{
		return false;
	}
	const FName First = Row->Wand.Parents[0];
	const FName Second = Row->Wand.Parents[1];
	const FName Catalyst = FindRow(Row->Wand.Catalyst) ? Row->Wand.Catalyst : FName();
	// What melted has to be there again, or both originals and the marrow of their merging would be.
	const int32 Left = Marrow + Row->Wand.Fed - Row->Wand.Melted;
	if (Left < 0)
	{
		Notify(FString::Printf(TEXT("What melted in the merge has been used. %d marrow more, and it can be undone."), -Left));
		return false;
	}
	const int32 BeltSlot = CanUse(*Row) ? FindFreeBeltSlot() : INDEX_NONE;
	int32 Free = 0;
	for (const FRPGItemStack& Stack : Slots)
	{
		Free += Stack.IsEmpty() ? 1 : 0;
	}
	if (Free < (BeltSlot == INDEX_NONE ? 1 : 0) + (Catalyst.IsNone() ? 0 : 1))
	{
		Notify(FString::Printf(TEXT("Two %s need two places%s. Make some room first."), GetNoun(true), Catalyst.IsNone() ? TEXT("") : TEXT(", and the catalyst one more")));
		return false;
	}

	const int32 OldBelt = Belt.Find(WandId);
	if (OldBelt != INDEX_NONE)
	{
		Belt[OldBelt] = First;
	}
	else
	{
		PutInBag(FindBagSlot(WandId), First);
	}
	if (BeltSlot != INDEX_NONE)
	{
		Belt[BeltSlot] = Second;
	}
	else
	{
		PutInBag(FindFreeBagSlot(), Second);
	}
	if (!Catalyst.IsNone())
	{
		PutInBag(FindFreeBagSlot(), Catalyst);
	}
	Marrow = FMath::Min(Left, RPGInventoryPrivate::MaxMarrow);
	BroadcastWandsChanged();
	return true;
}

void URPGInventoryComponent::AddMarrow(int32 Amount)
{
	Marrow = FMath::Clamp(Marrow + Amount, 0, RPGInventoryPrivate::MaxMarrow);
	BroadcastWandsChanged();
}

int32 URPGInventoryComponent::CountItem(FName ItemId) const
{
	int32 Count = 0;
	for (const FRPGItemStack& Stack : Slots)
	{
		Count += !Stack.IsEmpty() && Stack.ItemId == ItemId ? Stack.Count : 0;
	}
	return Count;
}

int32 URPGInventoryComponent::GetHighestRank() const
{
	// Not the seals of the map: those are whole again in the next night, but what somebody has done stays done.
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const URPGClassComponent* Class = GetOwner() ? GetOwner()->FindComponentByClass<URPGClassComponent>() : nullptr;
	const int32 Most = FMath::RoundToInt(RPGBond::Rule(TEXT("MostRank")));
	TSet<FName> Broken;
	for (const FName ZoneId : Data && Class ? Data->GetZoneIds() : TArray<FName>())
	{
		const FRPGZoneRow* Zone = Data->FindZone(ZoneId);
		const TArray<FRPGPlaceRow>* Places = Data->FindWorld(ZoneId);
		for (int32 Index = 0; Zone && Places && Index < Places->Num(); ++Index)
		{
			const FName Boss = (*Places)[Index].Boss;
			if (!Boss.IsNone() && Boss != Zone->BossId && Class->GetKilledBosses().Contains(Boss))
			{
				Broken.Add(Boss);
			}
		}
	}
	return FMath::Clamp(1 + Broken.Num(), 1, FMath::Max(1, Most));
}

int32 URPGInventoryComponent::GetFoundRank(ERPGRarity Rarity) const
{
	// What a boss leaves is as good as it gets, and everything else a step behind, so that the one in the hand is not thrown away for it.
	return Rarity >= ERPGRarity::Epic ? GetHighestRank() : FMath::Max(1, GetHighestRank() - 1);
}

bool URPGInventoryComponent::RaiseRank(FName WandId)
{
	const FRPGItemRow* Row = FindRow(WandId);
	if (!Row || !CanChangeWands(true))
	{
		return false;
	}
	const int32 Next = Row->Wand.Rank + 1;
	const int32 Price = RPGBond::GetRankPrice(Next);
	if (Price <= 0 || Next > GetHighestRank())
	{
		Notify(Price <= 0 ? TEXT("It cannot become any better.") : TEXT("The fire is not hot enough. Every seal that breaks makes it hotter."));
		return false;
	}
	if (Marrow < Price)
	{
		Notify(FString::Printf(TEXT("%d marrow more. Melt what you do not need."), Price - Marrow));
		return false;
	}
	Marrow -= Price;
	return EditWand(WandId, [Next, Price](FRPGItemRow& Wand)
	{
		Wand.Wand.Rank = Next;
		Wand.Wand.Fed += Price;
	});
}

bool URPGInventoryComponent::MeltWand(FName WandId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = FindRow(WandId);
	const int32 BagSlot = FindBagSlot(WandId);
	if (!Data || !Row || !RPGWandCraft::IsWand(*Row) || BagSlot == INDEX_NONE || !CanChangeWands(true))
	{
		return false;
	}
	const int32 Worth = RPGBond::GetMeltWorth(*Data, *Row);
	RemoveFromSlot(BagSlot, 1);
	AddMarrow(Worth);
	return true;
}

void URPGInventoryComponent::GiveStarterWands()
{
	if (GetWands().Num() > 0)
	{
		return;
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGClassRow* Class = RPGClasses::FindRow(GetOwner());
	const TArray<FName> Starters = Class ? Class->StartWeapons : TArray<FName>{ RPGInventoryPrivate::PlainWand };
	// The last one is the first with an attack of its own. The others wait in the bag to be forged into it.
	for (int32 Index = Starters.Num() - 1; Index >= 0; --Index)
	{
		const FRPGItemRow* Base = Data ? FindRow(Starters[Index]) : nullptr;
		const FRPGItemRow* Wand = Base ? RegisterWand(RPGWandCraft::Make(*Data, *Base)) : nullptr;
		if (Wand && Belt[0].IsNone())
		{
			Belt[0] = Wand->Id;
		}
		else if (const int32 BagSlot = Wand ? FindFreeBagSlot() : INDEX_NONE; BagSlot != INDEX_NONE)
		{
			PutInBag(BagSlot, Wand->Id);
		}
	}
	BroadcastWandsChanged();
}

void URPGInventoryComponent::ResetWands()
{
	for (FRPGItemStack& Stack : Slots)
	{
		const FRPGItemRow* Row = Stack.IsEmpty() ? nullptr : FindRow(Stack.ItemId);
		if (Row && RPGWandCraft::IsWand(*Row))
		{
			Stack = FRPGItemStack();
		}
	}
	Belt.Init(NAME_None, RPGWandBelt::SlotCount);
	GiveStarterWands();
}

// ---------------------------------------------------------------------------------------------------------------------
// Bag

bool URPGInventoryComponent::HasRoomFor(const FRPGItemRow& Row) const
{
	int32 Free = 0;
	for (const FRPGItemStack& Stack : Slots)
	{
		Free += Stack.IsEmpty() ? 1 : 0;
	}
	return Free > 0;
}

int32 URPGInventoryComponent::AddToBag(const FRPGItemRow& Row, int32 Count)
{
	const int32 MaxStack = RPGInventoryPrivate::GetMaxStack(Row);
	for (FRPGItemStack& Stack : Slots)
	{
		if (Count > 0 && !Stack.IsEmpty() && Stack.ItemId == Row.Id && Stack.Count < MaxStack)
		{
			const int32 Added = FMath::Min(Count, MaxStack - Stack.Count);
			Stack.Count += Added;
			Count -= Added;
		}
	}
	for (FRPGItemStack& Stack : Slots)
	{
		if (Count > 0 && Stack.IsEmpty() && HasRoomFor(Row))
		{
			Stack.ItemId = Row.Id;
			Stack.Count = FMath::Min(Count, MaxStack);
			Count -= Stack.Count;
		}
	}
	return Count;
}

void URPGInventoryComponent::RemoveFromSlot(int32 SlotIndex, int32 Count)
{
	FRPGItemStack& Stack = Slots[SlotIndex];
	Stack.Count -= Count;
	if (Stack.Count <= 0)
	{
		Stack = FRPGItemStack();
	}
}

bool URPGInventoryComponent::UseSlot(int32 SlotIndex)
{
	if (!Slots.IsValidIndex(SlotIndex) || Slots[SlotIndex].IsEmpty())
	{
		return false;
	}
	const FRPGItemRow* Row = FindRow(Slots[SlotIndex].ItemId);
	if (!Row)
	{
		return false;
	}
	if (RPGWandCraft::IsWand(*Row))
	{
		if (!CanUse(*Row))
		{
			Notify(FString::Printf(TEXT("Nobody ever showed you how to hold a %s. It can still be sold."), RPGClasses::GetWeaponNoun(Row->Wand.Family)));
			return false;
		}
		const int32 BeltSlot = FindFreeBeltSlot();
		if (BeltSlot == INDEX_NONE)
		{
			Notify(FString::Printf(TEXT("Every open key has a %s. Drag this one onto the key you want."), GetNoun()));
			return false;
		}
		return PlaceOnBelt(Row->Id, BeltSlot);
	}
	return EquipSlot(SlotIndex, *Row);
}

bool URPGInventoryComponent::EquipSlot(int32 SlotIndex, const FRPGItemRow& Row)
{
	const int32 EquipmentIndex = GetEquipmentIndex(Row.Type);
	if (!Equipped.IsValidIndex(EquipmentIndex))
	{
		return false;
	}

	// Equipment never stacks, so the previous item always fits in the slot that was just emptied.
	const FName Previous = Equipped[EquipmentIndex];
	Equipped[EquipmentIndex] = Row.Id;
	Slots[SlotIndex] = FRPGItemStack();
	if (!Previous.IsNone())
	{
		Slots[SlotIndex].ItemId = Previous;
		Slots[SlotIndex].Count = 1;
	}

	ApplyEquipmentStats(EquipmentIndex);
	OnInventoryChanged.Broadcast();
	OnEquipmentChanged.Broadcast();
	return true;
}

bool URPGInventoryComponent::Unequip(int32 EquipmentIndex)
{
	if (GetEquipped(EquipmentIndex).IsNone())
	{
		return false;
	}
	FRPGItemStack* FreeSlot = Slots.FindByPredicate([](const FRPGItemStack& Stack) { return Stack.IsEmpty(); });
	if (!FreeSlot)
	{
		Notify(TEXT("No room in the bag."));
		return false;
	}

	FreeSlot->ItemId = Equipped[EquipmentIndex];
	FreeSlot->Count = 1;
	Equipped[EquipmentIndex] = NAME_None;
	ApplyEquipmentStats(EquipmentIndex);
	OnInventoryChanged.Broadcast();
	OnEquipmentChanged.Broadcast();
	return true;
}

void URPGInventoryComponent::ApplyEquipmentStats(int32 EquipmentIndex)
{
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		const FRPGItemRow* Row = FindRow(Equipped[EquipmentIndex]);
		Stats->SetModifiers(RPGInventoryPrivate::EquipmentSources[EquipmentIndex], Row ? Row->Stats : TMap<ERPGStat, float>());
	}
}

int32 URPGInventoryComponent::SellSlot(int32 SlotIndex, bool bWholeStack)
{
	if (!Slots.IsValidIndex(SlotIndex) || Slots[SlotIndex].IsEmpty())
	{
		return 0;
	}
	const FRPGItemRow* Row = FindRow(Slots[SlotIndex].ItemId);
	if (Row && RPGWandCraft::IsWand(*Row) && GetWands().Num() <= 1)
	{
		Notify(FString::Printf(TEXT("Your last %s. The merchant is not that cruel."), GetNoun()));
		return 0;
	}
	const int32 Count = bWholeStack ? Slots[SlotIndex].Count : 1;
	const int32 Earned = Row ? FMath::Max(0, Row->GoldValue) * Count : 0;
	RemoveFromSlot(SlotIndex, Count);
	AddGold(Earned);
	OnInventoryChanged.Broadcast();
	return Earned;
}

void URPGInventoryComponent::AddGold(int32 Amount)
{
	const int64 Total = static_cast<int64>(Gold) + Amount;
	Gold = static_cast<int32>(FMath::Clamp<int64>(Total, 0, RPGInventoryPrivate::MaxGold));
	OnInventoryChanged.Broadcast();
}

float URPGInventoryComponent::GetPotionPower() const
{
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	return Stats ? FMath::Max(0.f, 1.f + Stats->GetStat(ERPGStat::PotionPower)) : 1.f;
}

FRPGFlaskView URPGInventoryComponent::GetFlask(bool bHealth) const
{
	const FFlask& Flask = GetFlaskOf(bHealth);
	FRPGFlaskView View;
	View.Sips = Flask.Sips;
	View.MostSips = Flask.Most;
	View.Drinking = bDrinksLife == bHealth && GetPotionCooldownFraction() > 0.f ? 1.f - GetPotionCooldownFraction() : 0.f;
	View.RefusedAt = Flask.RefusedAt;
	return View;
}

float URPGInventoryComponent::GetPotionCooldownFraction() const
{
	const UWorld* World = GetWorld();
	return World && DrinkEnds > DrinkBegan ? FMath::Clamp(static_cast<float>((DrinkEnds - World->GetTimeSeconds()) / (DrinkEnds - DrinkBegan)), 0.f, 1.f) : 0.f;
}

void URPGInventoryComponent::FillFlasks()
{
	LifeFlask.Sips = LifeFlask.Most;
	PoolFlask.Sips = PoolFlask.Most;
	OnInventoryChanged.Broadcast();
	UE_LOG(LogRPG, Log, TEXT("Flask: filled, %d and %d sips"), LifeFlask.Sips, PoolFlask.Sips);
}

void URPGInventoryComponent::SetFlaskFinds(int32 Chests)
{
	using namespace RPGFlaskTuning;

	const int32 Life = FMath::Min(MostSips, FirstSips + Chests / ChestsPerSip);
	const int32 Pool = FMath::Min(MostPoolSips, FirstPoolSips + Chests / ChestsPerPoolSip);
	if (Life == LifeFlask.Most && Pool == PoolFlask.Most)
	{
		return;
	}
	// A new sip is full. Another character may have found less.
	const bool bMore = Life > LifeFlask.Most || Pool > PoolFlask.Most;
	LifeFlask.Sips = FMath::Clamp(LifeFlask.Sips + Life - LifeFlask.Most, 0, Life);
	PoolFlask.Sips = FMath::Clamp(PoolFlask.Sips + Pool - PoolFlask.Most, 0, Pool);
	LifeFlask.Most = Life;
	PoolFlask.Most = Pool;
	OnInventoryChanged.Broadcast();
	if (bMore && HasBegunPlay())
	{
		Notify(TEXT("Old glass in the chest: your flask holds one more sip."));
	}
}

int32 URPGInventoryComponent::PourIn(const FRPGItemRow& Potion, int32 Count)
{
	FFlask& Flask = Potion.HealAmount >= Potion.ManaAmount ? LifeFlask : PoolFlask;
	const int32 Poured = FMath::Clamp(Flask.Most - Flask.Sips, 0, Count);
	Flask.Sips += Poured;
	return Poured;
}

void URPGInventoryComponent::Drink(bool bHealth)
{
	const UWorld* World = GetWorld();
	if (!World || GetPotionCooldownFraction() > 0.f)
	{
		return;
	}
	bDrinksLife = bHealth;
	DrinkWantedUntil = World->GetTimeSeconds() + RPGFlaskTuning::DrinkBuffer;
	TryDrink();
}

void URPGInventoryComponent::TryDrink()
{
	using namespace RPGFlaskTuning;

	ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner());
	const UWorld* World = GetWorld();
	if (!Player || !World || !Player->GetHealth()->IsAlive())
	{
		return;
	}
	const double Now = World->GetTimeSeconds();
	FFlask& Flask = bDrinksLife ? LifeFlask : PoolFlask;
	URPGStatsComponent* Stats = Player->GetStats();
	if (Flask.Sips <= 0)
	{
		Flask.RefusedAt = Now;
		Notify(bDrinksLife ? FString(TEXT("The flask is empty. Only a watchfire fills it."))
			: RPGClasses::NameResource(TEXT("No mana left in the flask. Only a watchfire fills it."), Stats->GetResource()));
		return;
	}
	if (bDrinksLife ? Player->GetHealth()->GetHealthFraction() >= 1.f : Stats->GetMana() >= Stats->GetMaxMana())
	{
		return;
	}
	if (Player->IsStriking() || Player->IsRolling() || Player->IsHindered())
	{
		if (Now < DrinkWantedUntil)
		{
			World->GetTimerManager().SetTimer(DrinkTimer, this, &URPGInventoryComponent::TryDrink, 0.03f, false);
		}
		return;
	}
	const bool bQuick = Stats->HasPerk(ERPGPerk::QuickSip);
	const float Seconds = bQuick ? QuickSeconds : SipSeconds;
	DrinkBegan = Now;
	DrinkEnds = Now + Seconds;
	Player->SetDrinkScale(bQuick ? QuickWalk : SipWalk);
	static const FName Sip(TEXT("Drink"));
	Player->GetVisual()->PlayAction(Player->GetVisual()->HasAction(Sip) ? Sip : FName(TEXT("Cast")), Seconds);
	World->GetTimerManager().SetTimer(DrinkTimer, this, &URPGInventoryComponent::Swallow, Seconds, false);
	UE_LOG(LogRPG, Log, TEXT("Flask: a sip of %s begins, %.2f s"), bDrinksLife ? TEXT("life") : TEXT("the pool"), Seconds);
}

void URPGInventoryComponent::Swallow()
{
	ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner());
	FFlask& Flask = bDrinksLife ? LifeFlask : PoolFlask;
	if (Player && Player->GetHealth()->IsAlive() && Flask.Sips > 0)
	{
		--Flask.Sips;
		URPGHealthComponent* Health = Player->GetHealth();
		URPGStatsComponent* Stats = Player->GetStats();
		if (bDrinksLife)
		{
			Health->Heal(Health->GetMaxHealth() * RPGFlaskTuning::LifeShare * GetPotionPower());
		}
		else
		{
			Stats->RestoreMana(Stats->GetMaxMana() * RPGFlaskTuning::PoolShare * GetPotionPower());
		}
		UE_LOG(LogRPG, Log, TEXT("Flask: swallowed, %d of %d left, life %.0f%%"), Flask.Sips, Flask.Most, 100.f * Health->GetHealthFraction());
	}
	StopDrinking();
	OnInventoryChanged.Broadcast();
}

void URPGInventoryComponent::StopDrinking()
{
	// Nothing of a sip that is broken off is lost.
	DrinkEnds = DrinkBegan;
	DrinkWantedUntil = -1000.0;
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(DrinkTimer);
	}
	if (ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner()))
	{
		Player->SetDrinkScale(1.f);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Save

void URPGInventoryComponent::ExportTo(URPGSaveGame& Save) const
{
	Save.Gold = Gold;
	Save.LifeSips = LifeFlask.Sips;
	Save.PoolSips = PoolFlask.Sips;
	Save.Items = Slots;
	Save.Equipment = Equipped;
	Save.Belt = Belt;
	Save.Trophies = Trophies;
	Save.Reactions = Reactions;
	Save.Wands.Reset();
	// Merged wands bring their originals, and those may be merged as well.
	TArray<FName> Pending = GetWands();
	TSet<FName> Saved;
	while (Pending.Num() > 0)
	{
		const FName WandId = Pending.Pop();
		const FRPGItemRow* Row = Saved.Contains(WandId) ? nullptr : FindRow(WandId);
		if (Row)
		{
			Saved.Add(WandId);
			Save.Wands.Add(*Row);
			Pending.Append(Row->Wand.Parents);
		}
	}
	Save.Marrow = Marrow;
}

bool URPGInventoryComponent::RepairWand(FRPGItemRow& Wand) const
{
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	if (!Data)
	{
		return false;
	}
	// Wands from before version 3 had no attack of their own. They get the one of the wand they look like.
	if (!RPGSpellFusion::FindOrBuild(*Data, Wand.Wand.SpellId))
	{
		const FRPGItemRow* Look = Data->FindItem(Wand.Wand.LookId);
		if (!Look || Look->Wand.bInstance || !Data->FindSpell(Look->Wand.SpellId))
		{
			const FRPGClassRow* Class = RPGClasses::FindRow(GetOwner());
			Look = Data->FindItem(Class && Class->StartWeapons.Num() > 0 ? Class->StartWeapons[0] : FName(RPGInventoryPrivate::PlainWand));
		}
		if (!Look)
		{
			return false;
		}
		Wand.Wand.LookId = Look->Id;
		Wand.Wand.SpellId = Look->Wand.SpellId;
		Wand.Wand.Family = Look->Wand.Family;
		Wand.Wand.Parents.Reset();
	}
	// What was quenched before there were pieces has its trophy in the last blow now, and every weapon has a grip.
	if (Wand.Wand.Pieces.IsEmpty() && !Wand.Wand.Quench.IsNone())
	{
		Wand.Wand.Pieces = { FName(), FName(), Wand.Wand.Quench };
	}
	Wand.Wand.Quench = FName();
	if (const FRPGItemRow* Look = Wand.Wand.Grip.IsNone() ? Data->FindItem(Wand.Wand.LookId) : nullptr)
	{
		Wand.Wand.Grip = Look->Wand.Grip;
	}
	RPGForge::Sanitize(*Data, Wand.Wand);
	return true;
}

void URPGInventoryComponent::TellOfRules()
{
	Notify(FString::Printf(TEXT("Your weapons have been forged anew: how hard they hit is a matter of their rank now. %d marrow was left over. It pays for ranks at the anvil."), Payback));
	Payback = 0;
	// This also saves, and then nobody hears of it again.
	BroadcastWandsChanged();
}

const FRPGItemRow* URPGInventoryComponent::ImportItem(FName ItemId, TSet<FName>& SeenWands) const
{
	const FRPGItemRow* Row = FindRow(ItemId);
	if (!Row || !RPGWandCraft::IsWand(*Row))
	{
		return Row;
	}
	if (!Row->Wand.bInstance)
	{
		// A plain staff of version 1.
		return RegisterWand(RPGWandCraft::Make(*URPGDataSubsystem::Get(this), *Row));
	}
	// The same wand cannot be in two places.
	bool bSeen = false;
	SeenWands.Add(ItemId, &bSeen);
	return bSeen ? nullptr : Row;
}

void URPGInventoryComponent::ImportFrom(const URPGSaveGame& Save)
{
	Gold = FMath::Clamp(Save.Gold, 0, RPGInventoryPrivate::MaxGold);
	// Progression has told how large they are before this.
	LifeFlask.Sips = Save.LifeSips < 0 ? LifeFlask.Most : FMath::Min(Save.LifeSips, LifeFlask.Most);
	PoolFlask.Sips = Save.PoolSips < 0 ? PoolFlask.Most : FMath::Min(Save.PoolSips, PoolFlask.Most);
	Trophies.Reset();
	Reactions = Save.Reactions;
	for (const FName& Id : Save.Trophies)
	{
		const URPGDataSubsystem* Known = URPGDataSubsystem::Get(this);
		if (Known && Known->FindTrophy(Id))
		{
			Trophies.Add(Id);
		}
	}

	// First, because the bag, the toolbar and other wands name them.
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	TMap<FName, FRPGItemRow> Loaded;
	Marrow = FMath::Clamp(Save.Marrow, 0, RPGInventoryPrivate::MaxMarrow);
	Payback = 0;
	for (const FRPGItemRow& Saved : Save.Wands)
	{
		// Before it had a field of its own
		Marrow = Save.Marrow >= 0 ? Marrow : FMath::Clamp(Marrow + FMath::Max(0, Saved.Wand.Marrow), 0, RPGInventoryPrivate::MaxMarrow);
		FRPGItemRow Wand = Saved;
		Wand.Wand.Marrow = 0;
		if (RPGWandCraft::IsInstanceId(Wand.Id) && RepairWand(Wand))
		{
			RPGWandCraft::Sanitize(Wand);
			Loaded.Add(Wand.Id, Wand);
		}
	}
	TSet<FName> SeenWands;
	for (TPair<FName, FRPGItemRow>& Entry : Loaded)
	{
		TArray<FName>& Parents = Entry.Value.Wand.Parents;
		if (Parents.Num() != 2 || Parents[0] == Parents[1] || !Loaded.Contains(Parents[0]) || !Loaded.Contains(Parents[1]))
		{
			Parents.Reset();
		}
	}
	// Generations are counted anew every time, because weapons that were merged before there were heirs have none. 0 is a wand that is
	// being counted right now, so whoever meets one has found a circle.
	TMap<FName, int32> Generations;
	TFunction<int32(FName)> CountGeneration = [&Loaded, &Generations, &CountGeneration](FName WandId)
	{
		if (const int32* Known = Generations.Find(WandId))
		{
			return *Known;
		}
		Generations.Add(WandId, 0);
		FRPGWandProps& Wand = Loaded.FindChecked(WandId).Wand;
		int32 Generation = 1;
		if (Wand.Parents.Num() == 2)
		{
			const int32 First = CountGeneration(Wand.Parents[0]);
			const int32 Second = CountGeneration(Wand.Parents[1]);
			if (First == 0 || Second == 0)
			{
				Wand.Parents.Reset();
			}
			else
			{
				Generation = FMath::Max(First, Second) + 1;
			}
		}
		Wand.Generation = Generation;
		Generations.Add(WandId, Generation);
		return Generation;
	};
	for (TPair<FName, FRPGItemRow>& Entry : Loaded)
	{
		CountGeneration(Entry.Key);
		// Whatever is tied into another wand cannot lie in the bag at the same time.
		SeenWands.Append(Entry.Value.Wand.Parents);
	}
	// All of them, before any is changed: an old one finds its heads in those that are tied into it.
	const TMap<FName, FRPGItemRow> AsSaved = Loaded;
	for (TPair<FName, FRPGItemRow>& Entry : Loaded)
	{
		FRPGItemRow& Wand = Entry.Value;
		if (!Data)
		{
			continue;
		}
		if (Wand.Wand.Rank <= 0)
		{
			const int32 Paid = RPGBond::BringUnderRules(*Data, Wand, GetHighestRank(), [&AsSaved](FName Id) { return AsSaved.Find(Id); });
			// Only for what the player holds. What is tied into it comes back by the rules, but it was never lost.
			Payback += SeenWands.Contains(Entry.Key) ? 0 : Paid;
			UE_LOG(LogRPG, Log, TEXT("Forge: %s is under the rules now, rank %d, %d heads, %d marrow back"), *Wand.DisplayName, Wand.Wand.Rank, FMath::Max(1, Wand.Wand.Heads.Num()), Paid);
		}
		RPGBond::WorkOut(*Data, Wand);
		RPGSpellFusion::FindOrBuild(*Data, Wand.Wand.SpellId);
		Data->RegisterItem(Wand);
	}
	if (UWorld* World = Payback > 0 ? GetWorld() : nullptr)
	{
		Marrow = FMath::Clamp(Marrow + Payback, 0, RPGInventoryPrivate::MaxMarrow);
		World->GetTimerManager().SetTimer(RulesTimer, this, &URPGInventoryComponent::TellOfRules, RPGInventoryPrivate::TellAfter, false);
	}

	Slots.Reset();
	Slots.SetNum(SlotCount);
	Belt.Init(NAME_None, RPGWandBelt::SlotCount);
	for (int32 Index = 0; Index < FMath::Min(Save.Belt.Num(), Belt.Num()); ++Index)
	{
		const FRPGItemRow* Row = Save.Belt[Index].IsNone() ? nullptr : ImportItem(Save.Belt[Index], SeenWands);
		if (Row && RPGWandCraft::IsWand(*Row))
		{
			Belt[Index] = Row->Id;
		}
	}
	TArray<FName> Spare;
	for (int32 Index = Belt.Num(); Index < Save.Belt.Num(); ++Index)
	{
		// From the time of the toolbar
		const FRPGItemRow* Row = Save.Belt[Index].IsNone() ? nullptr : ImportItem(Save.Belt[Index], SeenWands);
		if (Row && RPGWandCraft::IsWand(*Row))
		{
			Spare.Add(Row->Id);
		}
	}
	for (int32 Index = 0; Index < FMath::Min(Save.Items.Num(), Slots.Num()); ++Index)
	{
		const FRPGItemStack& Saved = Save.Items[Index];
		const FRPGItemRow* Row = Saved.IsEmpty() ? nullptr : ImportItem(Saved.ItemId, SeenWands);
		if (Row && Row->Type == ERPGItemType::Potion)
		{
			// From the time when one carried them by the dozen
			Gold = FMath::Min(Gold + FMath::Max(0, Row->GoldValue) * FMath::Clamp(Saved.Count, 0, 99), RPGInventoryPrivate::MaxGold);
			UE_LOG(LogRPG, Log, TEXT("Flask: %d of %s in the save became gold"), Saved.Count, *Row->Id.ToString());
		}
		else if (Row && Row->Type != ERPGItemType::Gold)
		{
			Slots[Index].ItemId = Row->Id;
			Slots[Index].Count = FMath::Min(Saved.Count, RPGInventoryPrivate::GetMaxStack(*Row));
		}
	}

	for (const FName& WandId : Spare)
	{
		const int32 BagSlot = FindFreeBagSlot();
		if (Belt[0].IsNone())
		{
			Belt[0] = WandId;
		}
		else if (BagSlot != INDEX_NONE)
		{
			PutInBag(BagSlot, WandId);
		}
	}

	Equipped.Init(NAME_None, EquipmentSlotCount);
	for (const FName& ItemId : Save.Equipment)
	{
		const FRPGItemRow* Row = ImportItem(ItemId, SeenWands);
		const int32 EquipmentIndex = Row ? GetEquipmentIndex(Row->Type) : INDEX_NONE;
		if (Equipped.IsValidIndex(EquipmentIndex))
		{
			Equipped[EquipmentIndex] = Row->Id;
		}
		else if (EquipmentIndex == WandEquipmentIndex && Belt[0].IsNone())
		{
			// Before version 3 one wand was worn like a hat.
			Belt[0] = Row->Id;
		}
	}
	for (int32 Index = 0; Index < EquipmentSlotCount; ++Index)
	{
		ApplyEquipmentStats(Index);
	}

	// Old saves have wands in the bag and free keys. New ones only when the player wanted it that way.
	if (Save.Belt.IsEmpty())
	{
		for (int32 BeltSlot = FindFreeBeltSlot(); BeltSlot != INDEX_NONE; BeltSlot = FindFreeBeltSlot())
		{
			const int32 BagSlot = Slots.IndexOfByPredicate([this](const FRPGItemStack& Stack)
			{
				const FRPGItemRow* Row = Stack.IsEmpty() ? nullptr : FindRow(Stack.ItemId);
				return Row && RPGWandCraft::IsWand(*Row);
			});
			if (BagSlot == INDEX_NONE)
			{
				break;
			}
			Belt[BeltSlot] = Slots[BagSlot].ItemId;
			PutInBag(BagSlot, NAME_None);
		}
	}
	OnInventoryChanged.Broadcast();
}
