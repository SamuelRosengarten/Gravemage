#include "Loot/RPGProgressionComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGSaveGame.h"
#include "Player/RPGClassComponent.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGProgressionPrivate
{
	constexpr float SaveDelay = 1.5f;
}

URPGProgressionComponent::URPGProgressionComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	bWantsInitializeComponent = true;
}

void URPGProgressionComponent::InitializeComponent()
{
	Super::InitializeComponent();

	// Before any BeginPlay, so that the toolbar and the HUD never see a wrong level.
	const FName LastClass = URPGSaveGame::GetLastClass();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGClassRow* Row = Data ? Data->FindClass(LastClass) : nullptr;
	ReadSave(Row && Row->bPlayable ? LastClass : RPGClasses::GetDefaultClass());
}

void URPGProgressionComponent::ReadSave(FName ClassId)
{
	PendingLoad = URPGSaveGame::LoadFromDisk(ClassId);
	if (!PendingLoad)
	{
		PendingLoad = NewObject<URPGSaveGame>(this);
	}
	Level = FMath::Clamp(PendingLoad->Level, 1, MaxLevel);
	XP = Level < MaxLevel ? FMath::Clamp(PendingLoad->XP, 0, GetXPToNext(Level) - 1) : 0;
	WorldRecord.Cleared = PendingLoad->ClearedZones;
	WorldRecord.LastZone = PendingLoad->LastZone;
	WorldRecord.Watchfires = PendingLoad->Watchfires;
	WorldRecord.LastWatchfire = PendingLoad->LastWatchfire;
	WorldRecord.Found = PendingLoad->Found;
	WorldRecord.SeenMap = PendingLoad->SeenMap;
	WorldRecord.Grave = { PendingLoad->bGrave, PendingLoad->GraveAt, PendingLoad->GraveWeapon, FMath::Max(0, PendingLoad->GraveGold) };

	// An area is cleared by the death of its boss, also in saves that did not count bosses yet.
	TArray<FName> Bosses = PendingLoad->KilledBosses;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName ZoneId : WorldRecord.Cleared)
	{
		const FRPGZoneRow* Zone = Data ? Data->FindZone(ZoneId) : nullptr;
		if (Zone && !Zone->BossId.IsNone())
		{
			Bosses.AddUnique(Zone->BossId);
		}
	}
	if (URPGClassComponent* Class = FindClassComponent())
	{
		// First, because the upgrades are bought once more with all points.
		Class->SetShrines(CountShrines());
		Class->Restore(ClassId, PendingLoad->Upgrades, Bosses);
	}
	// Only here: a world that ends must not overrule the class that was chosen for the next one.
	URPGSaveGame::SetLastClass(ClassId);
}

void URPGProgressionComponent::HandOverItems()
{
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		Inventory->ImportFrom(*PendingLoad);
		// A new game, or a save from someone who had none left.
		Inventory->GiveStarterWands();
	}
	PendingLoad = nullptr;
}

void URPGProgressionComponent::FillUp()
{
	// Heal does nothing on a dead player, so a late kill cannot cancel the respawn.
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->Heal(Health->GetMaxHealth());
	}
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->RestoreMana(Stats->GetMaxMana());
	}
}

void URPGProgressionComponent::SwitchClass(FName ClassId)
{
	if (!bReadyToSave || !FindClassComponent())
	{
		return;
	}
	SaveNow();
	// Nothing in between may write the new class with the items of the old one.
	bReadyToSave = false;
	ReadSave(ClassId);
	ApplyLevelStats();
	HandOverItems();
	FillUp();
	// The new class begins with its own pool, full or empty.
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->ResetResource();
	}
	bReadyToSave = true;
	RequestSave();
}

URPGClassComponent* URPGProgressionComponent::FindClassComponent() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGClassComponent>() : nullptr;
}

void URPGProgressionComponent::BeginPlay()
{
	Super::BeginPlay();

	ApplyLevelStats();
	HandOverItems();
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		Inventory->OnEquipmentChanged.AddUObject(this, &URPGProgressionComponent::RequestSave);
	}
	if (URPGClassComponent* Class = FindClassComponent())
	{
		Class->OnUpgradesChanged().AddUObject(this, &URPGProgressionComponent::RequestSave);
	}

	// The stats component may already have filled its pool up to the maximum without equipment.
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->ResetResource();
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGProgressionComponent::HandleEnemyKilled);
	}
	bReadyToSave = true;
}

void URPGProgressionComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
	}
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		Inventory->OnEquipmentChanged.RemoveAll(this);
	}
	if (URPGClassComponent* Class = FindClassComponent())
	{
		Class->OnUpgradesChanged().RemoveAll(this);
	}
	SaveNow();
	bReadyToSave = false;

	Super::EndPlay(EndPlayReason);
}

URPGInventoryComponent* URPGProgressionComponent::FindInventory() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

int32 URPGProgressionComponent::GetXPToNext(int32 InLevel)
{
	// Forest enemies give 8 to 14 XP: level 2 after about 5 kills. Level 5 takes 332 XP, reached by killing the first boss.
	const int32 Step = FMath::Clamp(InLevel, 1, MaxLevel) - 1;
	return 50 + 15 * Step + 3 * Step * Step;
}

FRPGProgressView URPGProgressionComponent::GetProgress() const
{
	FRPGProgressView View;
	View.Level = Level;
	View.XPToNext = GetXPToNext(Level);
	View.XP = Level < MaxLevel ? XP : View.XPToNext;
	if (const URPGInventoryComponent* Inventory = FindInventory())
	{
		View.Gold = Inventory->GetGold();
	}
	return View;
}

void URPGProgressionComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	AddXP(Event.XP);
	if (Event.bBoss)
	{
		RequestSave();
	}
}

void URPGProgressionComponent::AddXP(int32 Amount)
{
	if (Amount <= 0 || Level >= MaxLevel)
	{
		return;
	}

	const int32 OldLevel = Level;
	int64 Total = static_cast<int64>(XP) + Amount;
	while (Level < MaxLevel && Total >= GetXPToNext(Level))
	{
		Total -= GetXPToNext(Level);
		++Level;
	}
	XP = Level < MaxLevel ? static_cast<int32>(Total) : 0;
	if (Level == OldLevel)
	{
		return;
	}

	ApplyLevelStats();
	FillUp();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		// One broadcast per level: listeners may unlock something at each of them.
		for (int32 Reached = OldLevel + 1; Reached <= Level; ++Reached)
		{
			Events->OnLevelUp.Broadcast(Reached);
		}
	}
	RequestSave();
}

void URPGProgressionComponent::ApplyLevelStats()
{
	URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	if (!Stats)
	{
		return;
	}

	const float Gained = static_cast<float>(Level - 1);
	TMap<ERPGStat, float> Bonus;
	if (Level > 1)
	{
		Bonus.Add(ERPGStat::MaxHealth, 12.f * Gained);
		Bonus.Add(ERPGStat::MaxMana, 6.f * Gained);
		Bonus.Add(ERPGStat::ManaRegen, 0.35f * Gained);
		Bonus.Add(ERPGStat::SpellPower, 0.06f * Gained);
		Bonus.Add(ERPGStat::CritChance, 0.003f * Gained);
		Bonus.Add(ERPGStat::Armor, 1.f * Gained);
	}
	Stats->SetModifiers(TEXT("Level"), Bonus);
}

void URPGProgressionComponent::SetWorldRecord(const FRPGWorldRecord& InRecord, bool bSave)
{
	WorldRecord = InRecord;
	if (URPGClassComponent* Class = FindClassComponent())
	{
		Class->SetShrines(CountShrines());
	}
	if (bSave)
	{
		RequestSave();
	}
}

int32 URPGProgressionComponent::CountShrines() const
{
	int32 Count = 0;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName ZoneId : Data ? Data->GetZoneIds() : TArray<FName>())
	{
		const TArray<FRPGPlaceRow>* Places = Data->FindWorld(ZoneId);
		for (int32 Index = 0; Places && Index < Places->Num(); ++Index)
		{
			for (const FRPGPlaceSpot& Shrine : (*Places)[Index].Shrines)
			{
				Count += WorldRecord.Found.Contains(Shrine.Id) ? 1 : 0;
			}
		}
	}
	return Count;
}

void URPGProgressionComponent::RequestSave()
{
	UWorld* World = GetWorld();
	if (World && bReadyToSave)
	{
		World->GetTimerManager().SetTimer(SaveTimer, this, &URPGProgressionComponent::SaveNow, RPGProgressionPrivate::SaveDelay, false);
	}
}

void URPGProgressionComponent::SaveNow()
{
	const URPGInventoryComponent* Inventory = FindInventory();
	if (!bReadyToSave || !Inventory)
	{
		return;
	}
	if (UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(SaveTimer);
	}

	const URPGClassComponent* Class = FindClassComponent();
	URPGSaveGame* Save = NewObject<URPGSaveGame>(this);
	Save->ClassId = Class ? Class->GetClassId() : RPGClasses::GetDefaultClass();
	if (Class)
	{
		Save->Upgrades = Class->GetOwnedUpgrades();
		Save->KilledBosses = Class->GetKilledBosses();
	}
	Save->Level = Level;
	Save->XP = XP;
	Save->ClearedZones = WorldRecord.Cleared;
	Save->LastZone = WorldRecord.LastZone;
	Save->Watchfires = WorldRecord.Watchfires;
	Save->LastWatchfire = WorldRecord.LastWatchfire;
	Save->Found = WorldRecord.Found;
	Save->SeenMap = WorldRecord.SeenMap;
	Save->bGrave = WorldRecord.Grave.bDug;
	Save->GraveAt = WorldRecord.Grave.At;
	Save->GraveWeapon = WorldRecord.Grave.Weapon;
	Save->GraveGold = WorldRecord.Grave.Gold;
	Inventory->ExportTo(*Save);
	if (!Save->SaveToDisk())
	{
		UE_LOG(LogRPG, Warning, TEXT("Could not write the save"));
	}
}
