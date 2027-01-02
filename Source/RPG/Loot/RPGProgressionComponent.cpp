#include "Loot/RPGProgressionComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGSaveGame.h"
#include "Player/RPGClassComponent.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGProgressionPrivate
{
	constexpr float SaveDelay = 1.5f;
	constexpr int32 MostBlood = 99999999;

#if !UE_BUILD_SHIPPING
	static URPGProgressionComponent* FindOnPlayer(const UWorld* World)
	{
		const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		const APawn* Player = PC ? PC->GetPawn() : nullptr;
		return Player ? Player->FindComponentByClass<URPGProgressionComponent>() : nullptr;
	}

	static void Report(const URPGProgressionComponent& Progression)
	{
		const FRPGFireView View = Progression.GetFireView();
		UE_LOG(LogRPG, Display, TEXT("Blood: %d, level %d, the next costs %d, %s, at the fire %s, %d at the grave"), View.Blood, View.Level, View.Price,
			View.bHighest ? TEXT("the highest") : View.bCanAfford ? TEXT("affordable") : TEXT("too dear"), *View.Fire.ToString(), View.BloodAtGrave);
	}

	static FAutoConsoleCommandWithWorldAndArgs BloodCommand(TEXT("rpg.Blood"), TEXT("rpg.Blood [Amount]. Gives the player blood, and says how much there is"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGProgressionComponent* Progression = FindOnPlayer(World))
			{
				Progression->AddBlood(Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0);
				Report(*Progression);
			}
		}));

	static FAutoConsoleCommandWithWorldAndArgs FireCommand(TEXT("rpg.Fire"), TEXT("rpg.Fire [Levels]. Buys so many levels at the watchfire where the player stands, and says what the next one costs"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGProgressionComponent* Progression = FindOnPlayer(World))
			{
				for (int32 Left = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0; Left > 0; --Left)
				{
					UE_LOG(LogRPG, Display, TEXT("Blood: %s"), Progression->BuyLevel() ? TEXT("a level was bought") : TEXT("no level, not here or not enough"));
				}
				Report(*Progression);
			}
		}));
#endif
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
	Blood = FMath::Clamp(PendingLoad->Blood, 0, RPGProgressionPrivate::MostBlood);
	WorldRecord.Cleared = PendingLoad->ClearedZones;
	WorldRecord.LastZone = PendingLoad->LastZone;
	WorldRecord.Watchfires = PendingLoad->Watchfires;
	WorldRecord.LastWatchfire = PendingLoad->LastWatchfire;
	WorldRecord.Found = PendingLoad->Found;
	WorldRecord.SeenMap = PendingLoad->SeenMap;
	WorldRecord.Grave = { PendingLoad->bGrave, PendingLoad->GraveAt, PendingLoad->GraveWeapon, FMath::Max(0, PendingLoad->GraveGold), FMath::Max(0, PendingLoad->GraveBlood) };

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
		Class->RestoreArt(PendingLoad->ArtPath, PendingLoad->bArtPathsOpen);
	}
	// Only here: a world that ends must not overrule the class that was chosen for the next one.
	URPGSaveGame::SetLastClass(ClassId);
}

void URPGProgressionComponent::HandOverItems()
{
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		Inventory->SetFlaskFinds(CountChests());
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
	View.XP = Level < MaxLevel ? FMath::Min(Blood, View.XPToNext) : View.XPToNext;
	View.Blood = Blood;
	if (const URPGInventoryComponent* Inventory = FindInventory())
	{
		View.Gold = Inventory->GetGold();
	}
	return View;
}

void URPGProgressionComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	AddBlood(Event.XP);
	if (Event.bBoss)
	{
		RequestSave();
	}
}

void URPGProgressionComponent::AddBlood(int32 Amount)
{
	if (Amount > 0)
	{
		Blood = static_cast<int32>(FMath::Min<int64>(static_cast<int64>(Blood) + Amount, RPGProgressionPrivate::MostBlood));
		FireChanged.Broadcast();
	}
}

int32 URPGProgressionComponent::TakeBlood()
{
	const int32 Taken = Blood;
	Blood = 0;
	FireChanged.Broadcast();
	return Taken;
}

bool URPGProgressionComponent::GainLevel()
{
	const int32 Price = GetXPToNext(Level);
	if (Level >= MaxLevel || Blood < Price)
	{
		return false;
	}
	Blood -= Price;
	++Level;
	ApplyLevelStats();
	FillUp();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnLevelUp.Broadcast(Level);
	}
	FireChanged.Broadcast();
	RequestSave();
	return true;
}

void URPGProgressionComponent::AddXP(int32 Amount)
{
	AddBlood(Amount);
	while (GainLevel())
	{
	}
}

bool URPGProgressionComponent::BuyLevel()
{
	return GetFireView().bAtFire && GainLevel();
}

void URPGProgressionComponent::SetFire(FName FireId)
{
	if (Fire != FireId)
	{
		Fire = FireId;
		FireChanged.Broadcast();
	}
}

FRPGFireView URPGProgressionComponent::GetFireView() const
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	FRPGFireView View;
	View.bAtFire = !Fire.IsNone() && Health && Health->IsAlive();
	View.Fire = Fire;
	View.Blood = Blood;
	View.Level = Level;
	View.bHighest = Level >= MaxLevel;
	View.Price = View.bHighest ? 0 : GetXPToNext(Level);
	View.bCanAfford = !View.bHighest && Blood >= View.Price;
	View.BloodAtGrave = WorldRecord.Grave.bDug ? WorldRecord.Grave.Blood : 0;
	return View;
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
		// Half of the strength is meant to come from the tree, so the levels themselves give little harm.
		Bonus.Add(ERPGStat::MaxHealth, 10.f * Gained);
		Bonus.Add(ERPGStat::MaxMana, 6.f * Gained);
		Bonus.Add(ERPGStat::ManaRegen, 0.35f * Gained);
		Bonus.Add(ERPGStat::SpellPower, 0.03f * Gained);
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
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		Inventory->SetFlaskFinds(CountChests());
	}
	if (bSave)
	{
		RequestSave();
	}
}

int32 URPGProgressionComponent::CountShrines() const
{
	return CountFound(&FRPGPlaceRow::Shrines);
}

int32 URPGProgressionComponent::CountChests() const
{
	return CountFound(&FRPGPlaceRow::Chests);
}

int32 URPGProgressionComponent::CountFound(TArray<FRPGPlaceSpot> FRPGPlaceRow::* Kind) const
{
	int32 Count = 0;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName ZoneId : Data ? Data->GetZoneIds() : TArray<FName>())
	{
		const TArray<FRPGPlaceRow>* Places = Data->FindWorld(ZoneId);
		for (int32 Index = 0; Places && Index < Places->Num(); ++Index)
		{
			for (const FRPGPlaceSpot& Spot : (*Places)[Index].*Kind)
			{
				Count += WorldRecord.Found.Contains(Spot.Id) ? 1 : 0;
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
		Save->ArtPath = Class->GetArtPath();
		Save->bArtPathsOpen = Class->AreArtPathsOpen();
	}
	Save->Level = Level;
	Save->Blood = Blood;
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
	Save->GraveBlood = WorldRecord.Grave.Blood;
	Inventory->ExportTo(*Save);
	if (!Save->SaveToDisk())
	{
		UE_LOG(LogRPG, Warning, TEXT("Could not write the save"));
	}
}
