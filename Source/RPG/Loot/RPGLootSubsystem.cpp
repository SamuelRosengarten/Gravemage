#include "Loot/RPGLootSubsystem.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Crafting/RPGBond.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGPickup.h"
#include "RPG.h"
#include "Subsystems/SubsystemCollection.h"

namespace RPGLootPrivate
{
	constexpr float GoldMergeRadius = 350.f;
	constexpr float SpawnHeight = 60.f;
	/** Free ground around every item. Enough for its bounce, and it keeps the model out of the walls. */
	constexpr float GroundMargin = 45.f;
	constexpr float BodyRadius = 30.f;
	constexpr float ItemSpacing = 55.f;
	/** Few drops, each worth a step. Kills between two things to wear. */
	const FIntPoint WornEvery(22, 32);

	/** Chance that somebody with a name on the list of the rich leaves something to wear. */
	constexpr float RichWorn = 0.35f;
	/** Kills between two catalysts, and how many of one kind are worth a step. What is more than that is gold. */
	const FIntPoint CatalystEvery(55, 80);
	constexpr int32 MostCatalysts = 2;
	constexpr int32 GoldPile = 25;
}

void URPGLootSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGLootSubsystem::HandleEnemyKilled);
		Events->OnChestOpened.AddUObject(this, &URPGLootSubsystem::HandleChestOpened);
	}
}

void URPGLootSubsystem::Deinitialize()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnChestOpened.RemoveAll(this);
	}
	Pickups.Reset();
	LoadedArt.Reset();
	Super::Deinitialize();
}

void URPGLootSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	ARPGPickup::Preload(LoadedArt);
}

bool URPGLootSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

float URPGLootSubsystem::GetPlayerLuck() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(PC ? PC->GetPawn() : nullptr);
	return Stats ? FMath::Max(0.f, Stats->GetStat(ERPGStat::Luck)) : 0.f;
}

void URPGLootSubsystem::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data)
	{
		return;
	}
	const FRPGLootTableRow* Table = Data->FindLootTableForEnemy(Event.EnemyId, Event.LootTableId);
	if (!Table)
	{
		if (!Event.LootTableId.IsNone())
		{
			UE_LOG(LogRPG, Warning, TEXT("Unknown loot table '%s'"), *Event.LootTableId.ToString());
		}
		return;
	}

	// Under the red moon every death counts twice.
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const int32 Worth = Events ? FMath::Max(1, Events->LootRolls) : 1;

	KillsSinceWorn += Worth;
	KillsSinceCatalyst += Worth;
	DropTable(*Table, Event.Location, Event.KillingBlow.Knockback, Event.bBoss, Worth);
}

void URPGLootSubsystem::HandleChestOpened(FName LootTableId, const FVector& Location)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (const FRPGLootTableRow* Table = Data ? Data->FindLootTable(LootTableId) : nullptr)
	{
		// Somebody walked a long way for it.
		DropTable(*Table, Location, FVector(-200.0, 0.0, 0.0), true, 1);
	}
	else
	{
		UE_LOG(LogRPG, Warning, TEXT("A chest has the unknown loot table '%s'"), *LootTableId.ToString());
	}
}

void URPGLootSubsystem::DropTable(const FRPGLootTableRow& Table, const FVector& Location, const FVector& Throw, bool bFull, int32 Worth)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	// What the table holds, by kind. Every chance is a weight among things of its kind, and how often anything falls is decided below.
	const float Luck = GetPlayerLuck();
	const URPGInventoryComponent* Bag = FindBag();
	TArray<TPair<FName, float>> Worn;
	TArray<TPair<FName, float>> Catalysts;

	FName GoldId;
	bool bRich = bFull;
	for (const FRPGLootEntry& Entry : Table.Entries)
	{
		const FRPGItemRow* Item = Data->FindItem(Entry.ItemId);
		if (!Item)
		{
			UE_LOG(LogRPG, Warning, TEXT("Loot table '%s' has an unknown item '%s'"), *Table.Id.ToString(), *Entry.ItemId.ToString());
			continue;
		}
		const int32 MinCount = FMath::Max(1, Entry.MinCount);
		const int32 Count = FMath::RandRange(MinCount, FMath::Max(MinCount, Entry.MaxCount));
		switch (Item->Type)
		{
		case ERPGItemType::Gold:
			GoldId = Item->Id;
			bRich |= Entry.Chance >= 1.f;
			GoldOwed += FMath::FRand() < Entry.Chance ? Count * Worth : 0;
			break;
		case ERPGItemType::Material:
			// The soul of a boss is worth nothing in gold, and there is only one of each.
			if (Item->GoldValue <= 0)
			{
				if (!Bag || !Owns(*Bag, Item->Id))
				{
					SpawnItem(Item->Id, 1, Location, Throw);
				}
				break;
			}
			// What can go into a merge is kept, when it is time for one.
			if (RPGBond::FindCatalyst(Item->Id) && Bag && Bag->CountItem(Item->Id) < RPGLootPrivate::MostCatalysts)
			{
				Catalysts.Emplace(Item->Id, Entry.Chance);
			}
			// Nobody wants to pick up a tongue. It is worth what it would have been sold for.
			GoldOwed += FMath::FRand() < Entry.Chance ? Count * Item->GoldValue : 0;
			break;

		case ERPGItemType::Hat:
		case ERPGItemType::Robe:
		case ERPGItemType::Ring:
			if (!Bag || !Owns(*Bag, Item->Id))
			{
				Worn.Emplace(Item->Id, Item->Rarity >= ERPGRarity::Rare ? Entry.Chance * (1.f + Luck) : Entry.Chance);
			}
			break;
		default:
			break;
		}
	}

	const auto Drop = [this, &Location, &Throw](const TArray<TPair<FName, float>>& From)
	{
		const FName Id = PickWeighted(From);
		if (!Id.IsNone())
		{
			SpawnItem(Id, 1, Location, Throw);
		}
		return !Id.IsNone();
	};

	if (bFull)
	{
		// A boss or a chest leaves something to wear.
		KillsSinceWorn = Drop(Worn) ? 0 : KillsSinceWorn;

	}
	else if ((bRich && FMath::FRand() < RPGLootPrivate::RichWorn) || KillsSinceWorn >= NextWorn)
	{
		if (Drop(Worn))
		{
			KillsSinceWorn = 0;
			NextWorn = FMath::RandRange(RPGLootPrivate::WornEvery.X, RPGLootPrivate::WornEvery.Y);
		}
	}

	// A table without one leaves the waiting to the next. Bosses and chests give no more of them than anybody else.
	if (Catalysts.Num() > 0 && KillsSinceCatalyst >= NextCatalyst && Drop(Catalysts))
	{
		KillsSinceCatalyst = 0;
		NextCatalyst = FMath::RandRange(RPGLootPrivate::CatalystEvery.X, RPGLootPrivate::CatalystEvery.Y);
	}

	// Gold comes in piles that are worth a step, not in a coin for every corpse.
	if (GoldOwed > 0 && !GoldId.IsNone() && (bRich || GoldOwed >= RPGLootPrivate::GoldPile))
	{
		if (!TryMergeGold(GoldOwed, Location))
		{
			SpawnItem(GoldId, GoldOwed, Location, Throw);
		}
		GoldOwed = 0;
	}
}

const URPGInventoryComponent* URPGLootSubsystem::FindBag() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Player = PC ? PC->GetPawn() : nullptr;
	return Player ? Player->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

bool URPGLootSubsystem::Owns(const URPGInventoryComponent& Bag, FName ItemId)
{
	for (int32 Index = 0; Index < URPGInventoryComponent::EquipmentSlotCount; ++Index)
	{
		if (Bag.GetEquipped(Index) == ItemId)
		{
			return true;
		}
	}
	return Bag.GetSlots().ContainsByPredicate([ItemId](const FRPGItemStack& Stack) { return !Stack.IsEmpty() && Stack.ItemId == ItemId; });
}



FName URPGLootSubsystem::PickWeighted(const TArray<TPair<FName, float>>& From)
{
	float Total = 0.f;
	for (const TPair<FName, float>& Entry : From)
	{
		Total += FMath::Max(0.f, Entry.Value);
	}
	float Roll = FMath::FRand() * Total;
	for (const TPair<FName, float>& Entry : From)
	{
		Roll -= FMath::Max(0.f, Entry.Value);
		if (Roll <= 0.f)
		{
			return Entry.Key;
		}
	}
	return From.Num() > 0 ? From.Last().Key : FName();
}

bool URPGLootSubsystem::TryMergeGold(int32 Count, const FVector& Origin)
{
	for (const TWeakObjectPtr<ARPGPickup>& Weak : Pickups)
	{
		ARPGPickup* Pickup = Weak.Get();
		if (Pickup && !Pickup->IsActorBeingDestroyed() && Pickup->GetItemType() == ERPGItemType::Gold
			&& FVector::Dist2D(Pickup->GetActorLocation(), Origin) < RPGLootPrivate::GoldMergeRadius)
		{
			Pickup->AddCount(Count);
			return true;
		}
	}
	return false;
}

void URPGLootSubsystem::MakeRoom()
{
	Pickups.RemoveAll([](const TWeakObjectPtr<ARPGPickup>& Weak)
	{
		return !Weak.IsValid() || Weak->IsActorBeingDestroyed();
	});
	if (Pickups.Num() < MaxLivePickups)
	{
		return;
	}

	// Oldest of the lowest rarity: pickups are in spawn order and only a strictly lower rarity replaces the choice.
	ARPGPickup* Victim = nullptr;
	for (const TWeakObjectPtr<ARPGPickup>& Weak : Pickups)
	{
		ARPGPickup* Pickup = Weak.Get();
		if (!Victim || Pickup->GetRarity() < Victim->GetRarity())
		{
			Victim = Pickup;
		}
	}
	// Rare items are never thrown away, even when that means going over the limit.
	if (Victim && !Victim->TryCollect() && Victim->GetRarity() < ERPGRarity::Rare)
	{
		Victim->Destroy();
	}
}

void URPGLootSubsystem::ShareLights()
{
	// Newest first, so that among equals the last drop is lit.
	TArray<ARPGPickup*> Best;
	for (int32 Index = Pickups.Num() - 1; Index >= 0; --Index)
	{
		ARPGPickup* Pickup = Pickups[Index].Get();
		if (Pickup && !Pickup->IsActorBeingDestroyed() && Pickup->WantsLight())
		{
			Best.Add(Pickup);
		}
	}
	Best.StableSort([](const ARPGPickup& A, const ARPGPickup& B) { return A.GetRarity() > B.GetRarity(); });
	for (int32 Index = 0; Index < Best.Num(); ++Index)
	{
		Best[Index]->SetLit(Index < MaxLights);
	}
}

bool URPGLootSubsystem::CanLandAt(const FVector& Point) const
{
	using namespace RPGLootPrivate;

	if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		const FVector Offsets[] = { FVector::ZeroVector, FVector(GroundMargin, 0.0, 0.0), FVector(-GroundMargin, 0.0, 0.0), FVector(0.0, GroundMargin, 0.0), FVector(0.0, -GroundMargin, 0.0) };
		for (const FVector& Offset : Offsets)
		{
			if (!Events->HasFloor(Point + Offset))
			{
				return false;
			}
		}
	}
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGLootSpace), false);
	return !GetWorld()->OverlapAnyTestByObjectType(FVector(Point.X, Point.Y, RPGTerrain::GetZ(this, FVector2D(Point), 0.0) + SpawnHeight), FQuat::Identity,
		FCollisionObjectQueryParams(ECC_WorldStatic), FCollisionShape::MakeSphere(BodyRadius), Params);
}

bool URPGLootSubsystem::IsTaken(const FVector& Point) const
{
	return Pickups.ContainsByPredicate([&Point](const TWeakObjectPtr<ARPGPickup>& Weak)
	{
		const ARPGPickup* Pickup = Weak.Get();
		return Pickup && FVector::Dist2D(Pickup->GetLandingPoint(), Point) < RPGLootPrivate::ItemSpacing;
	});
}

FVector URPGLootSubsystem::ChooseLandingPoint(const FVector& Origin, const FVector& ThrowDirection) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && !Events->HasFloor(Origin))
	{
		// It died over the river or behind the wall.
		return PullTowardsPlayer(Origin);
	}

	// Mostly around the corpse, leaning the way the enemy was hit. Every try turns by the golden angle.
	constexpr int32 Tries = 16;
	const float FirstAngle = FMath::FRandRange(0.f, UE_TWO_PI);
	const FVector Lean = ThrowDirection.GetSafeNormal2D();
	const FVector Start(Origin.X, Origin.Y, RPGTerrain::GetZ(this, FVector2D(Origin), 0.0) + RPGLootPrivate::SpawnHeight);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGLootLanding), false);
	for (int32 Try = 0; Try < Tries; ++Try)
	{
		const float Angle = FirstAngle + Try * 2.4f;
		const FVector Around(FMath::Cos(Angle), FMath::Sin(Angle), 0.f);
		const FVector Offset = Around * FMath::FRandRange(70.f, 190.f) + Lean * FMath::FRandRange(20.f, 90.f);
		FVector End = Start + Offset;
		FHitResult Hit;
		if (GetWorld()->LineTraceSingleByObjectType(Hit, Start, End, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
		{
			End = Start + Offset * FMath::Max(0.f, Hit.Time - 0.2f);
		}
		End = RPGTerrain::Drop(this, FVector(End.X, End.Y, 0.0));
		// The last tries accept a crowded place.
		if (CanLandAt(End) && (Try >= Tries / 2 || !IsTaken(End)))
		{
			return End;
		}
	}
	return PullTowardsPlayer(Origin);
}

FVector URPGLootSubsystem::PullTowardsPlayer(const FVector& Origin) const
{
	const FVector Corpse(Origin.X, Origin.Y, 0.f);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Player = PC ? PC->GetPawn() : nullptr;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Player)
	{
		// Walking from the player's feet guarantees that nothing lies between the two.
		constexpr float Step = 40.f;
		const FVector Feet(Player->GetActorLocation().X, Player->GetActorLocation().Y, 0.f);
		const FVector Direction = (Corpse - Feet).GetSafeNormal2D();
		const float Distance = FVector::Dist2D(Corpse, Feet);
		FVector Best = Feet;
		float Reached = 0.f;
		for (float Walked = Step; Walked <= Distance; Walked += Step)
		{
			const FVector Point = Feet + Direction * Walked;
			if (!CanLandAt(Point))
			{
				break;
			}
			Best = Point;
			Reached = Walked;
		}
		// Several items of one corpse spread out a little.
		const FVector Side(-Direction.Y, Direction.X, 0.f);
		for (int32 Try = 0; Try < 8; ++Try)
		{
			const FVector Point = Best - Direction * FMath::FRandRange(0.f, FMath::Min(150.f, Reached)) + Side * FMath::FRandRange(-90.f, 90.f);
			if (CanLandAt(Point) && !IsTaken(Point))
			{
				return RPGTerrain::Drop(this, Point);
			}
		}
		if (!Events || Events->HasFloor(Best))
		{
			return RPGTerrain::Drop(this, Best);
		}
	}

	// Nobody to pull it to: the nearest ground there is.
	FVector Nearest = Corpse;
	double Closest = TNumericLimits<double>::Max();
	if (Events)
	{
		for (const FBox2D& Floor : Events->Floors)
		{
			const FVector2D Point = Floor.ExpandBy(-RPGLootPrivate::GroundMargin).GetClosestPointTo(FVector2D(Corpse));
			const double Distance = FVector2D::DistSquared(Point, FVector2D(Corpse));
			if (Distance < Closest)
			{
				Closest = Distance;
				Nearest = FVector(Point.X, Point.Y, 0.0);
			}
		}
	}
	return RPGTerrain::Drop(this, FVector(Nearest.X, Nearest.Y, 0.0));
}

void URPGLootSubsystem::SpawnItem(FName ItemId, int32 Count, const FVector& Origin, const FVector& ThrowDirection)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(ItemId) : nullptr;
	if (!Row || Count <= 0)
	{
		return;
	}

	MakeRoom();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	const FVector Start(Origin.X, Origin.Y, RPGTerrain::GetZ(this, FVector2D(Origin), 0.0) + RPGLootPrivate::SpawnHeight);
	if (ARPGPickup* Pickup = GetWorld()->SpawnActor<ARPGPickup>(ARPGPickup::StaticClass(), Start, FRotator::ZeroRotator, Params))
	{
		Pickup->InitPickup(*Row, Count, ChooseLandingPoint(Origin, ThrowDirection));
		Pickups.Add(Pickup);
		ShareLights();
	}
}
