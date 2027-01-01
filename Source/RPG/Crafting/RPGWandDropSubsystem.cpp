#include "Crafting/RPGWandDropSubsystem.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Crafting/RPGWandCraft.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Loot/RPGLootSubsystem.h"
#include "RPG.h"
#include "Subsystems/SubsystemCollection.h"

void URPGWandDropSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGWandDropSubsystem::HandleEnemyKilled);
		Events->OnChestOpened.AddUObject(this, &URPGWandDropSubsystem::HandleChestOpened);
	}
}

void URPGWandDropSubsystem::Deinitialize()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnChestOpened.RemoveAll(this);
	}
	Super::Deinitialize();
}

bool URPGWandDropSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

int32 URPGWandDropSubsystem::GetPlayerLevel() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (const APawn* Player = PC ? PC->GetPawn() : nullptr)
	{
		for (UActorComponent* Component : Player->GetComponents())
		{
			if (const IRPGProgressSource* Source = Cast<IRPGProgressSource>(Component))
			{
				return Source->GetProgress().Level;
			}
		}
	}
	return 1;
}

void URPGWandDropSubsystem::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGWandDropRow* Row = Data ? Data->FindWandDrop(Event.EnemyId, Event.LootTableId) : nullptr;
	if (!Row)
	{
		return;
	}

	int32* Left = KillsLeft.Find(Row->Id);
	if (!Left)
	{
		Left = &KillsLeft.Add(Row->Id, FMath::Max(1, Row->FirstKills));
	}
	if (--(*Left) > 0)
	{
		return;
	}
	const int32 MinKills = FMath::Max(1, Row->MinKills);
	*Left = FMath::RandRange(MinKills, FMath::Max(MinKills, Row->MaxKills));

	const FName BaseId = PickBase(*Row);
	if (!BaseId.IsNone())
	{
		DropWand(BaseId, PickRarity(*Row), Event.Location, Event.KillingBlow.Knockback);
	}
}

void URPGWandDropSubsystem::HandleChestOpened(FName LootTableId, const FVector& Location)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGWandDropRow* Row = Data ? Data->FindWandDrop(NAME_None, LootTableId) : nullptr;
	const FName BaseId = Row ? PickBase(*Row) : FName();
	if (!BaseId.IsNone())
	{
		DropWand(BaseId, PickRarity(*Row), Location, FVector(-200.0, 0.0, 0.0));
	}
}

FName URPGWandDropSubsystem::PickBase(const FRPGWandDropRow& Row)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const int32 Level = GetPlayerLevel();
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const TArray<FName> Allowed = Data->ListWandDrops(Row, RPGClasses::GetFamily(PC ? PC->GetPawn() : nullptr))
		.FilterByPredicate([Data, Level](const FName& Id) { return Data->FindItem(Id)->Wand.DropLevel <= Level; });

	TArray<FName> Fresh = Allowed.FilterByPredicate([this](const FName& Id) { return !Seen.Contains(Id); });
	if (Fresh.IsEmpty())
	{
		// Everything has been seen once. Start over, but not with the same one again.
		for (const FName& Id : Allowed)
		{
			Seen.Remove(Id);
		}
		Fresh = Allowed;
		if (Fresh.Num() > 1)
		{
			Fresh.Remove(LastBase);
		}
	}
	if (Fresh.IsEmpty())
	{
		return FName();
	}
	LastBase = Fresh[FMath::RandHelper(Fresh.Num())];
	Seen.Add(LastBase);
	return LastBase;
}

ERPGRarity URPGWandDropSubsystem::PickRarity(const FRPGWandDropRow& Row)
{
	constexpr int32 RarityCount = static_cast<int32>(ERPGRarity::Legendary) + 1;
	const int32 Count = FMath::Min(Row.RarityWeights.Num(), RarityCount);
	float Total = 0.f;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		Total += FMath::Max(0.f, Row.RarityWeights[Index]);
	}
	float Roll = FMath::FRand() * Total;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Weight = FMath::Max(0.f, Row.RarityWeights[Index]);
		if (Weight > 0.f && Roll <= Weight)
		{
			return static_cast<ERPGRarity>(Index);
		}
		Roll -= Weight;
	}
	return ERPGRarity::Common;
}

void URPGWandDropSubsystem::DropWand(FName BaseId, ERPGRarity Rarity, const FVector& Location, const FVector& Direction) const
{
	URPGDataSubsystem* Data = URPGDataSubsystem::GetMutable(this);
	URPGLootSubsystem* Loot = GetWorld()->GetSubsystem<URPGLootSubsystem>();
	const FRPGItemRow* Base = Data ? Data->FindItem(BaseId) : nullptr;
	if (!Base || !Loot || !RPGWandCraft::IsWand(*Base) || Base->Wand.bInstance)
	{
		UE_LOG(LogRPG, Warning, TEXT("'%s' is not a wand that can drop"), *BaseId.ToString());
		return;
	}
	FRPGItemRow Wand = RPGWandCraft::Roll(*Data, *Base, Rarity);
	Wand.Id = RPGWandCraft::MakeId();
	Data->RegisterItem(Wand);
	Loot->SpawnItem(Wand.Id, 1, Location, Direction);
}
