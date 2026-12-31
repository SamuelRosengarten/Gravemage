#include "Loot/RPGProgressionComponent.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGSaveGame.h"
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
	PendingLoad = URPGSaveGame::LoadFromDisk();
	if (PendingLoad)
	{
		Level = FMath::Clamp(PendingLoad->Level, 1, MaxLevel);
		XP = Level < MaxLevel ? FMath::Clamp(PendingLoad->XP, 0, GetXPToNext(Level) - 1) : 0;
	}
}

void URPGProgressionComponent::BeginPlay()
{
	Super::BeginPlay();

	ApplyLevelStats();
	if (URPGInventoryComponent* Inventory = FindInventory())
	{
		if (PendingLoad)
		{
			Inventory->ImportFrom(*PendingLoad);
		}
		// A new game, or a save from someone who had none left.
		Inventory->GiveStarterWands();
		Inventory->OnEquipmentChanged.AddUObject(this, &URPGProgressionComponent::RequestSave);
	}
	PendingLoad = nullptr;

	// The stats component may already have filled mana up to the maximum without equipment.
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->RestoreMana(Stats->GetMaxMana());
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
	// Heal does nothing on a dead player, so a late kill cannot cancel the respawn.
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->Heal(Health->GetMaxHealth());
	}
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->RestoreMana(Stats->GetMaxMana());
	}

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

	URPGSaveGame* Save = NewObject<URPGSaveGame>(this);
	Save->Level = Level;
	Save->XP = XP;
	Inventory->ExportTo(*Save);
	if (!Save->SaveToDisk())
	{
		UE_LOG(LogRPG, Warning, TEXT("Could not write the save"));
	}
}
