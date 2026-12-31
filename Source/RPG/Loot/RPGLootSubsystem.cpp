#include "Loot/RPGLootSubsystem.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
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
}

void URPGLootSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGLootSubsystem::HandleEnemyKilled);
	}
}

void URPGLootSubsystem::Deinitialize()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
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

	const float Luck = GetPlayerLuck();
	int32 GoldCount = 0;
	FName GoldId;
	bool bWandDropped = false;
	for (const FRPGLootEntry& Entry : Table->Entries)
	{
		const FRPGItemRow* Item = Data->FindItem(Entry.ItemId);
		if (!Item)
		{
			UE_LOG(LogRPG, Warning, TEXT("Loot table '%s' has an unknown item '%s'"), *Table->Id.ToString(), *Entry.ItemId.ToString());
			continue;
		}

		const float Chance = Item->Rarity >= ERPGRarity::Rare ? Entry.Chance * (1.f + Luck) : Entry.Chance;
		// FRand can return exactly 1, which must not fail a guaranteed drop.
		if (Chance < 1.f && FMath::FRand() >= Chance)
		{
			continue;
		}

		const int32 MinCount = FMath::Max(1, Entry.MinCount);
		const int32 Count = FMath::RandRange(MinCount, FMath::Max(MinCount, Entry.MaxCount));
		if (Item->Type == ERPGItemType::Gold)
		{
			GoldCount += Count;
			GoldId = Item->Id;
		}
		else
		{
			if (Item->Type == ERPGItemType::Staff)
			{
				bWandDropped = true;
				LastWandId = Item->Id;
			}
			SpawnItem(Item->Id, Count, Event.Location, Event.KillingBlow.Knockback);
		}
	}

	KillsWithoutWand = bWandDropped ? 0 : KillsWithoutWand + 1;
	if (Table->WandPity > 0 && KillsWithoutWand >= Table->WandPity)
	{
		const FName WandId = PickWand(*Table);
		if (!WandId.IsNone())
		{
			KillsWithoutWand = 0;
			LastWandId = WandId;
			SpawnItem(WandId, 1, Event.Location, Event.KillingBlow.Knockback);
		}
	}

	if (GoldCount > 0 && !TryMergeGold(GoldCount, Event.Location))
	{
		SpawnItem(GoldId, GoldCount, Event.Location, Event.KillingBlow.Knockback);
	}
}

FName URPGLootSubsystem::PickWand(const FRPGLootTableRow& Table) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	TArray<const FRPGLootEntry*> Wands;
	float TotalChance = 0.f;
	for (const FRPGLootEntry& Entry : Table.Entries)
	{
		const FRPGItemRow* Item = Data ? Data->FindItem(Entry.ItemId) : nullptr;
		if (Item && Item->Type == ERPGItemType::Staff && Entry.Chance > 0.f && Entry.ItemId != LastWandId)
		{
			Wands.Add(&Entry);
			TotalChance += Entry.Chance;
		}
	}
	float Roll = FMath::FRand() * TotalChance;
	for (const FRPGLootEntry* Entry : Wands)
	{
		Roll -= Entry->Chance;
		if (Roll <= 0.f)
		{
			return Entry->ItemId;
		}
	}
	return Wands.Num() > 0 ? Wands.Last()->ItemId : LastWandId;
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
	return !GetWorld()->OverlapAnyTestByObjectType(FVector(Point.X, Point.Y, SpawnHeight), FQuat::Identity,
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
	const FVector Start(Origin.X, Origin.Y, RPGLootPrivate::SpawnHeight);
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
		// The playable ground is flat at zero.
		End.Z = 0.f;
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
				return Point;
			}
		}
		if (!Events || Events->HasFloor(Best))
		{
			return Best;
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
	return Nearest;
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
	const FVector Start(Origin.X, Origin.Y, RPGLootPrivate::SpawnHeight);
	if (ARPGPickup* Pickup = GetWorld()->SpawnActor<ARPGPickup>(ARPGPickup::StaticClass(), Start, FRotator::ZeroRotator, Params))
	{
		Pickup->InitPickup(*Row, Count, ChooseLandingPoint(Origin, ThrowDirection));
		Pickups.Add(Pickup);
		ShareLights();
	}
}
