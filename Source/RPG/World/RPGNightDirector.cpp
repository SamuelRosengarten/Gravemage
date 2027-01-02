#include "World/RPGNightDirector.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Components/PrimitiveComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Enemies/RPGCoffin.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGWandererCharacter.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootSubsystem.h"
#include "Loot/RPGProgressionComponent.h"
#include "RPG.h"
#include "World/RPGCampEncounterComponent.h"
#include "World/RPGCompanion.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGWorldProgressComponent.h"
#include "World/RPGZoneGenerator.h"

#define LOCTEXT_NAMESPACE "RPGNight"

namespace RPGNight
{
	/** Seconds between two events, and after a boss fight. */
	constexpr float ShortestWait = 240.f;
	constexpr float LongestWait = 420.f;
	constexpr float AfterBoss = 90.f;
	/** When nothing could happen where the player was. */
	constexpr float TryAgain = 15.f;
	constexpr int32 MostAwake = 14;

	constexpr int32 WandererCount = 3;
	constexpr double WandererFromCamps = 2500.0;
	constexpr double WandererFromBosses = 6000.0;
	/** The level that the rows of Wanderers are written for, and a third of an area boss at every other one. */
	constexpr float WandererLevel = 5.f;
	constexpr float WandererHealthPerLevel = 1.15f;
	constexpr float WandererDamagePerLevel = 1.07f;

	constexpr double GraveRange = 30000.0;
	constexpr double GraveWakes = 4500.0;
	/** The corpse, by the level of the player. */
	constexpr float DoubleHealth = 500.f;
	constexpr float DoubleHealthPerLevel = 1.17f;
	constexpr float DoubleDamagePerLevel = 1.05f;

	constexpr double CutReach = 210.0;
	constexpr float CutSeconds = 0.7f;
	constexpr int32 Hangmen = 3;

	constexpr double SkullReach = 240.0;
	constexpr int32 WagerKills = 8;
	constexpr int32 WagerBatch = 4;
	constexpr float ChoiceSeconds = 30.f;
	constexpr double RewardReach = 115.0;
	constexpr double SkullHears = 4500.0;
	constexpr float Angrier = 1.3f;

	/** Share of the loser's health that the player has to take to have helped the other one. */
	constexpr float HelpedFrom = 0.08f;
	/** Whoever wounds both of them nearly alike has helped nobody. */
	constexpr float BothAlike = 0.6f;

	constexpr int32 Mourners = 6;
	constexpr double ShortestProcession = 3000.0;
	constexpr double LongestProcession = 11000.0;
	/** Seconds before the end of the clock at which the coffin arrives when nobody stops it. */
	constexpr float ArrivesEarly = 10.f;
	constexpr double LidReach = 190.0;
	constexpr float LidSeconds = 0.8f;
	constexpr float LidWaits = 60.f;
	constexpr float BuriedFor = 3.f;
	const TCHAR* const CoffinLoot = TEXT("Loot_Coffin");

	constexpr float RiseAfter = 1.5f;
	constexpr float MoonSeconds = 4.f;

	const TCHAR* const Meshes[] = { TEXT("Spike1"), TEXT("Gibbet"), TEXT("Crate"), TEXT("Barrel"), TEXT("Crystals"), TEXT("Candles2") };
	const FName Art(TEXT("Courtyard"));

	int32 SessionSeed = 0;

	bool IsPeace()
	{
#if !UE_BUILD_SHIPPING
		static const IConsoleVariable* const Peace = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.Peace"));
		return Peace && Peace->GetBool();
#else
		return false;
#endif
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs GotoWandererCommand(TEXT("rpg.GotoWanderer"), TEXT("rpg.GotoWanderer <Id>. Moves the player close to a Wanderer, and calls it if it is not out tonight"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Player = PC ? PC->GetPawn() : nullptr;
			for (TActorIterator<ARPGZoneGenerator> It(World); Player && It && Args.Num() == 1; ++It)
			{
				FVector2D At;
				if (It->GetDirector() && It->GetOpenWorld() && It->GetDirector()->Meet(FName(*Args[0]), At))
				{
					It->GetOpenWorld()->LoadAround(At);
					const FRPGPlace* Place = It->GetOpenWorld()->FindPlaceAt(At);
					const FVector2D Near = Place ? Place->FindOpen(At - FVector2D(430.0, 0.0), 400.0) : At;
					Player->SetActorLocation(RPGTerrain::Stand(*Player, Near), false, nullptr, ETeleportType::TeleportPhysics);
				}
				UE_LOG(LogRPG, Display, TEXT("Night: %s is at %s"), *Args[0], *At.ToString());
				return;
			}
		}));
#endif

	TSharedRef<FRPGStageData> MakeProp(const TCHAR* Mesh, double Scale, const FLinearColor& Light)
	{
		const TSharedRef<FRPGStageData> Data = MakeShared<FRPGStageData>();
		Data->Look.Crows = 0.f;
		FRPGStageInstance& Instance = Data->Instances.AddDefaulted_GetRef();
		Instance.Mesh = Mesh;
		Instance.At = { 0.0, 0.0, 0.0 };
		Instance.Scale = Scale;
		FRPGStageLight& Lamp = Data->Lights.AddDefaulted_GetRef();
		Lamp.At = { -40.0, 0.0, 170.0 };
		Lamp.Color = { Light.R, Light.G, Light.B };
		Lamp.Candelas = 20.f;
		Lamp.Radius = 800.f;
		Lamp.Flicker = 0.12f;
		return Data;
	}
}

URPGNightDirector::URPGNightDirector()
{
	PrimaryComponentTick.bCanEverTick = true;
}

int32 URPGNightDirector::GetSessionSeed()
{
	if (RPGNight::SessionSeed == 0)
	{
		RPGNight::SessionSeed = FMath::RandRange(1, 999999);
	}
	return RPGNight::SessionSeed;
}

void URPGNightDirector::SetSessionSeed(int32 Seed)
{
	RPGNight::SessionSeed = Seed;
}

void URPGNightDirector::StartWorld(URPGOpenWorldComponent& InWorld, URPGCampEncounterComponent& InCamps, FRPGSetRedMoon InSetRedMoon)
{
	World = &InWorld;
	Camps = &InCamps;
	SetRedMoon = InSetRedMoon;
	Random.Initialize(GetSessionSeed());
	Camps->OnWandererKilled.BindUObject(this, &URPGNightDirector::HandleWanderer);
	Camps->OnRest.AddUObject(this, &URPGNightDirector::HandleRest);
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->MostAwake = RPGNight::MostAwake;
		Events->OnEnemyKilled.AddUObject(this, &URPGNightDirector::HandleEnemyKilled);
		Events->OnDamageDealt.AddUObject(this, &URPGNightDirector::HandleDamage);
		Events->OnBossStateChanged.AddUObject(this, &URPGNightDirector::HandleBoss);
	}
	FRPGStageData Models;
	for (const TCHAR* Mesh : RPGNight::Meshes)
	{
		Models.Instances.AddDefaulted_GetRef().Mesh = Mesh;
	}
	for (const FSoftObjectPath& Path : FRPGStageBuilder::ListAssets(Models, RPGNight::Art))
	{
		Kept.Add(Path.TryLoad());
	}
	ServeThieves();
	PlaceWanderers();
	PlanNext();
}

void URPGNightDirector::ServeThieves()
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (!Spawner)
	{
		return;
	}
	const TWeakObjectPtr<const URPGNightDirector> Self(this);
	const auto FindBag = [Self]()
	{
		const APawn* Player = Self.IsValid() ? Self->FindPlayer() : nullptr;
		return Player ? Player->FindComponentByClass<URPGInventoryComponent>() : nullptr;
	};
	Spawner->Thief.TakeGold = [FindBag](float Share, int32 Least)
	{
		URPGInventoryComponent* Bag = FindBag();
		const int32 Gold = Bag ? Bag->GetGold() : 0;
		const int32 Taken = FMath::Min(Gold, FMath::Max(Least, FMath::RoundToInt32(Gold * Share)));
		if (Taken > 0)
		{
			Bag->AddGold(-Taken);
		}
		return Taken;
	};
	Spawner->Thief.TakePotion = [Self, FindBag]()
	{
		URPGInventoryComponent* Bag = FindBag();
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Self.Get());
		for (int32 Index = 0; Bag && Data && Index < Bag->GetSlots().Num(); ++Index)
		{
			const FRPGItemStack& Stack = Bag->GetSlots()[Index];
			const FName ItemId = Stack.ItemId;
			const FRPGItemRow* Item = Stack.IsEmpty() ? nullptr : Data->FindItem(ItemId);
			if (Item && Item->Type == ERPGItemType::Potion)
			{
				// The only way to take a single thing out of the bag is to sell it. Nobody gets the money.
				Bag->AddGold(-Bag->SellSlot(Index, false));
				return ItemId;
			}
		}
		return FName();
	};
	Spawner->Thief.Drop = [Self](FName ItemId, int32 Count, const FVector& From, const FVector& Way)
	{
		URPGLootSubsystem* Loot = Self.IsValid() ? Self->GetWorld()->GetSubsystem<URPGLootSubsystem>() : nullptr;
		if (Loot)
		{
			Loot->SpawnItem(ItemId, Count, From, Way);
		}
	};
}

void URPGNightDirector::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>())
	{
		Spawner->Thief = FRPGThiefLinks();
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->MostAwake = 0;
		Events->LootRolls = 1;
		Events->NightEvent.Reset();
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnBossStateChanged.RemoveAll(this);
	}
	if (Companion.IsValid())
	{
		Companion->Destroy();
	}
	if (Moon > 0.f)
	{
		SetRedMoon.ExecuteIfBound(0.f);
	}
	ClearProps();
	Super::EndPlay(EndPlayReason);
}

// --- Small things ----------------------------------------------------------------------------------------------------

APawn* URPGNightDirector::FindPlayer() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC ? PC->GetPawn() : nullptr;
}

URPGWorldProgressComponent* URPGNightDirector::FindProgress() const
{
	const APawn* Player = FindPlayer();
	return Player ? Player->FindComponentByClass<URPGWorldProgressComponent>() : nullptr;
}

void URPGNightDirector::Announce(const FText& Text) const
{
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && !Text.IsEmpty())
	{
		Events->OnNotification.Broadcast(Text);
	}
}

void URPGNightDirector::AddProp(const TCHAR* Mesh, const FVector2D& At, double Scale, const FLinearColor& Light, bool bMark)
{
	FRPGStageBuilder& Builder = Builders.AddDefaulted_GetRef();
	FRPGStageSite Site;
	Site.Origin = RPGTerrain::Drop(this, FVector(At, 0.0));
	const int32 First = Props.Num();
	Builder.Begin(*GetOwner(), RPGNight::MakeProp(Mesh, Scale, Light), RPGNight::Art, Site);
	Builder.Advance(Props, UE_DOUBLE_BIG_NUMBER);
	for (int32 Index = First; bMark && Index < Props.Num(); ++Index)
	{
		if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Props[Index]))
		{
			RPGFocus::MarkThing(*Body);
		}
	}
}

void URPGNightDirector::ClearProps()
{
	for (FRPGStageBuilder& Builder : Builders)
	{
		Builder.Reset();
	}
	Builders.Reset();
	for (USceneComponent* Prop : Props)
	{
		if (Prop)
		{
			Prop->DestroyComponent();
		}
	}
	Props.Reset();
}

bool URPGNightDirector::FindStage(double Near, double Far, double Room, FVector2D& OutPoint) const
{
	const APawn* Player = FindPlayer();
	if (!Player)
	{
		return false;
	}
	const FVector2D Eye(Player->GetActorLocation());
	constexpr int32 Tries = 80;
	for (int32 Try = 0; Try < Tries; ++Try)
	{
		const double Angle = FMath::FRandRange(0.0, UE_DOUBLE_TWO_PI);
		const FVector2D Point = Eye + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * FMath::FRandRange(Near, Far);
		const FRPGPlace* Place = World->FindPlaceAt(Point);
		if (Place && Place->State == ERPGPlaceState::Here && Place->IsOpen(Point, Room) && World->GetRoadLength(Eye, Point) < Far * 1.8 && Camps->CanReach(Eye, Point)
			&& !Camps->IsInLair(Point))
		{
			OutPoint = Point;
			return true;
		}
	}
	return false;
}

// --- Wanderers -------------------------------------------------------------------------------------------------------

void URPGNightDirector::PlaceWanderers()
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	TArray<FRPGWandererRow> Rows = Data ? Data->GetWanderers() : TArray<FRPGWandererRow>();
	TArray<URPGCampEncounterComponent::FSpot> Spots = Camps->ListFreeSpots(RPGNight::WandererFromCamps, RPGNight::WandererFromBosses);
	for (int32 Count = 0; Count < RPGNight::WandererCount && Rows.Num() > 0 && Spots.Num() > 0; ++Count)
	{
		const int32 Who = Random.RandRange(0, Rows.Num() - 1);
		const URPGCampEncounterComponent::FSpot Where = Spots[Random.RandRange(0, Spots.Num() - 1)];
		Camps->AddWanderer(Where.Place, Where.At, FitWanderer(Rows[Who], Where.Place));
		UE_LOG(LogRPG, Log, TEXT("Night: %s walks in %s at %s"), *Rows[Who].Id.ToString(), *World->GetPlaces()[Where.Place].Row.Id.ToString(), *Where.At.ToString());
		Rows.RemoveAt(Who);
		// Each in another part of the world.
		Spots.RemoveAll([&Where](const URPGCampEncounterComponent::FSpot& Spot) { return Spot.Place == Where.Place || FVector2D::Distance(Spot.At, Where.At) < RPGNight::WandererFromBosses; });
	}
}

FRPGWandererRow URPGNightDirector::FitWanderer(const FRPGWandererRow& Row, int32 PlaceIndex) const
{
	FRPGWandererRow Fitted = Row;
	const TArray<int32>& Levels = World->GetPlaces()[PlaceIndex].Row.RowLevels;
	if (ARPGWandererCharacter::FindClass(Row.Enemy) && Levels.Num() == 2)
	{
		// What a level above or below those of the place does is the same for everyone who lives there.
		const float Steps = (Levels[0] + Levels[1]) * 0.5f - RPGNight::WandererLevel;
		Fitted.Health *= FMath::Pow(RPGNight::WandererHealthPerLevel, Steps);
		Fitted.Damage *= FMath::Pow(RPGNight::WandererDamagePerLevel, Steps);
	}
	return Fitted;
}

bool URPGNightDirector::Meet(FName WandererId, FVector2D& OutAt)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGWandererRow* Row = Data ? Data->GetWanderers().FindByPredicate([WandererId](const FRPGWandererRow& Candidate) { return Candidate.Id == WandererId; }) : nullptr;
	if (!Row || !World || !Camps)
	{
		return false;
	}
	if (Camps->FindWanderer(WandererId, OutAt))
	{
		return true;
	}
	const TArray<URPGCampEncounterComponent::FSpot> Spots = Camps->ListFreeSpots(RPGNight::WandererFromCamps, RPGNight::WandererFromBosses);
	if (Spots.IsEmpty())
	{
		return false;
	}
	const URPGCampEncounterComponent::FSpot Where = Spots[Random.RandRange(0, Spots.Num() - 1)];
	Camps->AddWanderer(Where.Place, Where.At, FitWanderer(*Row, Where.Place));
	OutAt = Where.At;
	return true;
}

void URPGNightDirector::HandleWanderer(FName WandererId, const FVector& Location)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGWandererRow* Row = Data ? Data->GetWanderers().FindByPredicate([WandererId](const FRPGWandererRow& Candidate) { return Candidate.Id == WandererId; }) : nullptr;
	URPGWorldProgressComponent* Progress = FindProgress();
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Row || !Progress || !Events)
	{
		return;
	}
	Announce(FText::Format(LOCTEXT("WandererDead", "{0} walks no more."), FText::FromString(Row->Name)));
	if (!Progress->IsFound(WandererId))
	{
		Progress->MarkFound(WandererId);
		Events->OnChestOpened.Broadcast(Row->Loot, RPGTerrain::Drop(this, FVector(Location.X, Location.Y, 0.0)));
	}
}

// --- Course ----------------------------------------------------------------------------------------------------------

void URPGNightDirector::PlanNext()
{
	Wait = FMath::FRandRange(RPGNight::ShortestWait, RPGNight::LongestWait);
}

void URPGNightDirector::HandleBoss(AActor* Boss, FName EnemyId, bool bActive)
{
	bBossFights = bActive;
	SinceBoss = 0.f;
}

void URPGNightDirector::Publish(ERPGNightEventStep Step)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		if (bRunning)
		{
			Events->NightEvent = View;
		}
		else
		{
			Events->NightEvent.Reset();
		}
		Events->OnNightEvent.Broadcast(View, Step);
	}
	if (Step == ERPGNightEventStep::Begins)
	{
		URPGEventSubsystem::PlayCue(this, TEXT("EventBegins"));
	}
	else if (Step == ERPGNightEventStep::Won || Step == ERPGNightEventStep::Lost)
	{
		URPGEventSubsystem::PlayCue(this, Step == ERPGNightEventStep::Won ? TEXT("EventWon") : TEXT("EventLost"));
	}
}

bool URPGNightDirector::Force(FName EventId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGNightEventRow* Row = Data ? Data->GetNightEvents().FindByPredicate([EventId](const FRPGNightEventRow& Candidate) { return Candidate.Id == EventId; }) : nullptr;
	if (!Row || !World)
	{
		return false;
	}
	if (bRunning)
	{
		End(ERPGNightEventStep::Ignored, FText::GetEmpty());
	}
	return Begin(*Row);
}

void URPGNightDirector::DrawEvent()
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	TArray<const FRPGNightEventRow*> Rows;
	for (const FRPGNightEventRow& Row : Data ? Data->GetNightEvents() : TArray<FRPGNightEventRow>())
	{
		if (Row.bDrawn && Row.Id != LastEvent)
		{
			Rows.Add(Data->GetNightEvents().FindByPredicate([&Row](const FRPGNightEventRow& Candidate) { return Candidate.Id == Row.Id; }));
		}
	}
	while (Rows.Num() > 0)
	{
		const int32 Index = FMath::RandHelper(Rows.Num());
		if (Begin(*Rows[Index]))
		{
			return;
		}
		Rows.RemoveAt(Index);
	}
	Wait = RPGNight::TryAgain;
}

bool URPGNightDirector::Begin(const FRPGNightEventRow& Row)
{
	View = FRPGNightEventView();
	View.Id = Row.Id;
	View.Name = Row.Name;
	View.Task = FText::FromString(Row.Task);
	View.Color = Row.Color;
	View.Seconds = Row.Seconds;
	View.SecondsLeft = Row.Seconds;
	Phase = 0;
	PhaseTime = 0.f;

	bool bBegun = false;
	if (Row.Id == FName(TEXT("YourGrave")))
	{
		bBegun = BeginGrave();
	}
	else if (Row.Id == FName(TEXT("Gallows")))
	{
		bBegun = BeginGallows();
	}
	else if (Row.Id == FName(TEXT("Wager")))
	{
		bBegun = BeginWager();
	}
	else if (Row.Id == FName(TEXT("RedMoon")))
	{
		View.bEverywhere = true;
		bBegun = true;
	}
	else if (Row.Id == FName(TEXT("Quarrel")))
	{
		bBegun = BeginQuarrel();
	}
	else if (Row.Id == FName(TEXT("Procession")))
	{
		bBegun = BeginProcession();
	}
	if (!bBegun)
	{
		return false;
	}
	bRunning = true;
	LastEvent = Row.Id;
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && Row.Id == FName(TEXT("RedMoon")))
	{
		Events->LootRolls = 2;
	}
	UE_LOG(LogRPG, Log, TEXT("Night: %s begins at %s"), *Row.Id.ToString(), *View.At.ToString());
	Announce(FText::Format(LOCTEXT("Begins", "{0}. {1}"), FText::FromString(Row.Name), View.Task));
	Publish(ERPGNightEventStep::Begins);
	return true;
}

void URPGNightDirector::End(ERPGNightEventStep Result, const FText& Words)
{
	if (!bRunning)
	{
		return;
	}
	const TCHAR* const Results[] = { TEXT("begins"), TEXT("changes"), TEXT("won"), TEXT("lost"), TEXT("ignored") };
	UE_LOG(LogRPG, Log, TEXT("Night: %s ends, %s"), *View.Id.ToString(), Results[static_cast<int32>(Result)]);
	bRunning = false;
	Risers.Reset();
	Risen.Reset();
	Rewards.Reset();
	Double.Reset();
	for (const FQuarreller& Side : Quarrellers)
	{
		// Something else has come in between. They part as friends.
		if (Side.Body.IsValid() && Side.Body->IsQuarrelling())
		{
			Side.Body->EndQuarrel(true);
		}
	}
	Quarrellers.Reset();
	if (Coffin.IsValid() && Coffin->GetLifeSpan() <= 0.f)
	{
		Coffin->SetLifeSpan(20.f);
	}
	Coffin.Reset();
	ClearProps();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->LootRolls = 1;
	}
	Announce(Words);
	Publish(Result);
	PlanNext();
}

void URPGNightDirector::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	APawn* Player = FindPlayer();
	if (!World || !Camps || !Player)
	{
		return;
	}
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	const bool bAlive = Health && Health->IsAlive();
	TickMoon(DeltaTime);
	for (FRPGStageBuilder& Builder : Builders)
	{
		Builder.Tick(GetWorld()->GetTimeSeconds());
	}

	if (bRunning && bBossFights)
	{
		// Nothing else matters now.
		if (Companion.IsValid() && Companion->IsHanging())
		{
			Companion->Die();
		}
		End(ERPGNightEventStep::Ignored, FText::GetEmpty());
	}
	else if (bRunning)
	{
		TickEvent(DeltaTime, *Player);
		return;
	}
	SinceBoss += bBossFights ? 0.f : DeltaTime;
	Wait -= bAlive && !bBossFights ? DeltaTime : 0.f;
	if (Wait <= 0.f && SinceBoss >= RPGNight::AfterBoss && bAlive && !RPGNight::IsPeace())
	{
		DrawEvent();
	}
}

void URPGNightDirector::TickEvent(float DeltaTime, APawn& Player)
{
	PhaseTime += DeltaTime;
	if (!View.bPaused)
	{
		View.SecondsLeft = FMath::Max(0.f, View.SecondsLeft - DeltaTime);
	}
	if (IsRunning(TEXT("YourGrave")))
	{
		TickGrave(Player);
	}
	else if (IsRunning(TEXT("Gallows")))
	{
		TickGallows(DeltaTime, Player);
	}
	else if (IsRunning(TEXT("Wager")))
	{
		TickWager(DeltaTime, Player);
	}
	else if (IsRunning(TEXT("Quarrel")))
	{
		TickQuarrel();
	}
	else if (IsRunning(TEXT("Procession")))
	{
		TickProcession(Player);
	}
	else if (View.SecondsLeft <= 0.f)
	{
		End(ERPGNightEventStep::Won, LOCTEXT("MoonEnds", "The moon lets go of them."));
	}
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (bRunning && Events)
	{
		Events->NightEvent = View;
	}
}

void URPGNightDirector::HandleRest()
{
	if (Companion.IsValid() && !Companion->IsHanging())
	{
		Companion->Destroy();
		Companion.Reset();
		Announce(LOCTEXT("CompanionStays", "Your companion stays behind and sleeps."));
	}
}

// --- YourGrave -------------------------------------------------------------------------------------------------------

bool URPGNightDirector::BeginGrave()
{
	const URPGWorldProgressComponent* Progress = FindProgress();
	const APawn* Player = FindPlayer();
	const FRPGGrave Grave = Progress ? Progress->GetGrave() : FRPGGrave();
	if (!Grave.bDug || !Player)
	{
		return false;
	}
	const FVector2D Eye(Player->GetActorLocation());
	if (World->GetRoadLength(Eye, Grave.At) > RPGNight::GraveRange || !Camps->CanReach(Eye, Grave.At))
	{
		return false;
	}
	View.At = Grave.At;
	AddProp(TEXT("Candles2"), Grave.At + FVector2D(70.0, 0.0), 1.2, View.Color, true);
	return true;
}

void URPGNightDirector::TickGrave(APawn& Player)
{
	URPGWorldProgressComponent* Progress = FindProgress();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Player);
	if (!Progress || !Health || !Health->IsAlive())
	{
		End(ERPGNightEventStep::Lost, LOCTEXT("GraveLost", "There are two graves of yours now, and only one of them counts."));
		return;
	}
	if (Phase == 1)
	{
		// Beaten, see HandleEnemyKilled.
		const FRPGGrave Grave = Progress->GetGrave();
		if (URPGInventoryComponent* Inventory = Player.FindComponentByClass<URPGInventoryComponent>())
		{
			Inventory->AddGold(Grave.Gold);
		}
		Progress->CloseGrave();
		End(ERPGNightEventStep::Won, FText::Format(LOCTEXT("GraveWon", "You were not good enough. You take {0} blood back from yourself."), Grave.Blood));
		return;
	}

	const FRPGPlace* Place = World->FindPlaceAt(View.At);
	if (!Double.IsValid() && Place && Place->State == ERPGPlaceState::Here && FVector2D::Distance(FVector2D(Player.GetActorLocation()), View.At) < RPGNight::GraveWakes)
	{
		const FRPGClassRow* Class = RPGClasses::FindRow(&Player);
		const FName Enemy(*FString::Printf(TEXT("Grave%s"), Class ? *Class->VisualId.ToString() : TEXT("Mage")));
		AActor* Body = Camps->SpawnGuest(Enemy, View.At, View.At - FVector2D(300.0, 0.0), false);
		const URPGHealthComponent* Life = URPGHealthComponent::Find(Body);
		if (!Life)
		{
			End(ERPGNightEventStep::Ignored, FText::GetEmpty());
			return;
		}
		Double = Body;
		ARPGCompanion::GiveWeapon(*Body, Progress->GetGrave().Weapon);
		const URPGProgressionComponent* Progression = Player.FindComponentByClass<URPGProgressionComponent>();
		const float Levels = Progression ? static_cast<float>(Progression->GetProgress().Level - 1) : 0.f;
		if (IRPGCampMember* Member = Cast<IRPGCampMember>(Body))
		{
			Member->Strengthen(RPGNight::DoubleHealth * FMath::Pow(RPGNight::DoubleHealthPerLevel, Levels) / FMath::Max(1.f, Life->GetMaxHealth()),
				FMath::Pow(RPGNight::DoubleDamagePerLevel, Levels), 1.f);
		}
	}
	const IRPGCampMember* Awake = Cast<IRPGCampMember>(Double.Get());
	View.bPaused = Awake && Awake->IsAwake();
	if (View.SecondsLeft <= 0.f)
	{
		Camps->DismissGuests();
		End(ERPGNightEventStep::Ignored, LOCTEXT("GraveIgnored", "Your corpse lies down again."));
	}
}

// --- Gallows ---------------------------------------------------------------------------------------------------------

bool URPGNightDirector::BeginGallows()
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data || Companion.IsValid() || !FindStage(2200.0, 4800.0, 160.0, View.At))
	{
		return false;
	}
	// One of the other classes, whoever can swing a weapon.
	TArray<const FRPGClassRow*> Classes;
	for (const FName ClassId : Data->GetClassIds())
	{
		const FRPGClassRow* Row = Data->FindClass(ClassId);
		if (Row && Row->bPlayable && Row->Family != ERPGWeaponFamily::Wand && Row->StartWeapons.Num() > 0)
		{
			Classes.Add(Row);
		}
	}
	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGCompanion* Body = Classes.Num() > 0 ? GetWorld()->SpawnActor<ARPGCompanion>(RPGTerrain::Drop(this, FVector(View.At - FVector2D(45.0, 0.0), 0.0)) + FVector(0.0, 0.0, 75.0), FRotator::ZeroRotator, Parameters) : nullptr;
	if (!Body)
	{
		return false;
	}
	const FRPGClassRow* Class = Classes[FMath::RandHelper(Classes.Num())];
	Body->Hang(Class->VisualId, Class->StartWeapons[0]);
	Companion = Body;
	AddProp(TEXT("Gibbet"), View.At, 1.0, View.Color, true);

	const FRPGPlace* Place = World->FindPlaceAt(View.At);
	const int32 PlaceIndex = World->GetPlaces().IndexOfByPredicate([Place](const FRPGPlace& Candidate) { return &Candidate == Place; });
	const TArray<FName> Pack = Camps->DrawPack(PlaceIndex, RPGNight::Hangmen, Random);
	for (int32 Index = 0; Index < Pack.Num(); ++Index)
	{
		const double Angle = UE_DOUBLE_TWO_PI * Index / Pack.Num();
		Camps->SpawnGuest(Pack[Index], Place->FindOpen(View.At + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 300.0, 300.0), View.At, false);
	}
	return true;
}

void URPGNightDirector::TickGallows(float DeltaTime, APawn& Player)
{
	if (!Companion.IsValid())
	{
		End(ERPGNightEventStep::Ignored, FText::GetEmpty());
		return;
	}
	if (View.SecondsLeft <= 0.f)
	{
		Companion->Die();
		Companion.Reset();
		End(ERPGNightEventStep::Lost, LOCTEXT("GallowsLost", "The rope has stopped moving."));
		return;
	}
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Player);
	const bool bThere = Health && Health->IsAlive() && FVector2D::Distance(FVector2D(Player.GetActorLocation()), View.At) < RPGNight::CutReach;
	PhaseTime = bThere ? PhaseTime : 0.f;
	if (PhaseTime >= RPGNight::CutSeconds)
	{
		Companion->CutDown();
		End(ERPGNightEventStep::Won, LOCTEXT("GallowsWon", "You cut the rope. Whoever that is, they fight for you until you rest."));
	}
}

// --- Wager -----------------------------------------------------------------------------------------------------------

bool URPGNightDirector::BeginWager()
{
	if (!FindStage(1200.0, 3400.0, 320.0, View.At))
	{
		return false;
	}
	AddProp(TEXT("Spike1"), View.At, 1.5, View.Color, true);
	return true;
}

void URPGNightDirector::TickWager(float DeltaTime, APawn& Player)
{
	const FVector2D Eye(Player.GetActorLocation());
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Player);
	const bool bAlive = Health && Health->IsAlive();
	switch (Phase)
	{
	case 0:
		if (View.SecondsLeft <= 0.f)
		{
			End(ERPGNightEventStep::Ignored, LOCTEXT("WagerIgnored", "The skull bets with somebody else."));
		}
		else if (bAlive && FVector2D::Distance(Eye, View.At) < RPGNight::SkullReach)
		{
			Phase = 1;
			PhaseTime = 0.f;
			View.Goal = RPGNight::WagerKills;
			View.SecondsLeft = View.Seconds;
			View.Task = FText::Format(LOCTEXT("WagerTask", "Kill {0} without a wound."), RPGNight::WagerKills);
			Announce(FText::Format(LOCTEXT("WagerBet", "\"I bet that you cannot kill {0} of them without a wound.\""), RPGNight::WagerKills));
			Publish(ERPGNightEventStep::Changes);
		}
		break;

	case 1:
	{
		if (View.Count >= View.Goal)
		{
			ShowRewards();
			break;
		}
		if (!bAlive || View.SecondsLeft <= 0.f)
		{
			LoseWager();
			break;
		}
		// The skull sees to it that there is somebody to kill.
		const int32 Left = Camps->ListBodies(View.At, 3000.0).Num();
		if (Left < 2 && View.Count + Left < View.Goal && PhaseTime > 1.f)
		{
			PhaseTime = 0.f;
			const FRPGPlace* Place = World->FindPlaceAt(View.At);
			const int32 PlaceIndex = World->GetPlaces().IndexOfByPredicate([Place](const FRPGPlace& Candidate) { return &Candidate == Place; });
			const TArray<FName> Pack = Camps->DrawPack(PlaceIndex, RPGNight::WagerBatch, Random);
			for (int32 Index = 0; Index < Pack.Num(); ++Index)
			{
				const double Angle = UE_DOUBLE_TWO_PI * (Index + 0.5) / Pack.Num();
				Camps->SpawnGuest(Pack[Index], Place->FindOpen(View.At + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * 620.0, 400.0), Eye, true);
			}
		}
		break;
	}

	case 2:
		for (int32 Index = 0; Index < Rewards.Num(); ++Index)
		{
			if (bAlive && FVector2D::Distance(Eye, Rewards[Index]) < RPGNight::RewardReach)
			{
				TakeReward(Index, Player);
				return;
			}
		}
		if (View.SecondsLeft <= 0.f)
		{
			End(ERPGNightEventStep::Won, LOCTEXT("WagerNothing", "You wanted none of it. The skull is offended."));
		}
		break;

	default:
		// Hurt, see HandleDamage.
		LoseWager();
		break;
	}
}

void URPGNightDirector::ShowRewards()
{
	Phase = 2;
	PhaseTime = 0.f;
	View.Goal = 0;
	View.Count = 0;
	View.Seconds = RPGNight::ChoiceSeconds;
	View.SecondsLeft = RPGNight::ChoiceSeconds;
	View.Task = LOCTEXT("WagerChoose", "Take one: a weapon, full flasks, or blood.");
	const FRPGPlace* Place = World->FindPlaceAt(View.At);
	const TCHAR* const Models[] = { TEXT("Crate"), TEXT("Barrel"), TEXT("Crystals") };
	const double Scales[] = { 0.8, 0.8, 0.7 };
	const FLinearColor Colors[] = { FLinearColor(1.f, 0.72f, 0.25f), FLinearColor(1.f, 0.2f, 0.15f), FLinearColor(0.4f, 0.6f, 1.f) };
	for (int32 Index = 0; Index < 3; ++Index)
	{
		// Side by side below the skull, in the order of the sentence.
		Rewards.Add(Place->FindOpen(View.At + FVector2D(-230.0, (Index - 1) * 290.0), 120.0));
		AddProp(Models[Index], Rewards.Last(), Scales[Index], Colors[Index], true);
	}
	Announce(FText::Format(LOCTEXT("WagerWon", "\"Luck.\" {0}"), View.Task));
	Publish(ERPGNightEventStep::Changes);
}

void URPGNightDirector::TakeReward(int32 Index, APawn& Player)
{
	const FVector Ground = RPGTerrain::Drop(this, FVector(Rewards[Index], 0.0));
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	URPGProgressionComponent* Progression = Player.FindComponentByClass<URPGProgressionComponent>();
	if (Index == 0 && Events)
	{
		Events->OnChestOpened.Broadcast(TEXT("Loot_Elite"), Ground);
	}
	else if (Index == 1)
	{
		if (URPGInventoryComponent* Inventory = Player.FindComponentByClass<URPGInventoryComponent>())
		{
			Inventory->FillFlasks();
		}
	}
	else if (Index == 2 && Progression)
	{
		Progression->AddBlood(Progression->GetProgress().XPToNext / 2);
	}
	End(ERPGNightEventStep::Won, LOCTEXT("WagerPaid", "The skull pays its debts."));
}

void URPGNightDirector::LoseWager()
{
	for (AActor* Body : Camps->ListBodies(View.At, RPGNight::SkullHears))
	{
		if (IRPGCampMember* Member = Cast<IRPGCampMember>(Body))
		{
			Member->Strengthen(RPGNight::Angrier, RPGNight::Angrier, RPGNight::Angrier);
		}
	}
	URPGEventSubsystem::PlayCue(this, TEXT("SpotWhisper"));
	End(ERPGNightEventStep::Lost, LOCTEXT("WagerLost", "The skull laughs, and everything near it grows stronger."));
}

// --- RedMoon ---------------------------------------------------------------------------------------------------------

void URPGNightDirector::TickMoon(float DeltaTime)
{
	const bool bRed = IsRunning(TEXT("RedMoon"));
	const float Wanted = bRed ? 1.f : 0.f;
	if (Moon != Wanted)
	{
		Moon = FMath::FInterpConstantTo(Moon, Wanted, DeltaTime, 1.f / RPGNight::MoonSeconds);
		SetRedMoon.ExecuteIfBound(Moon);
	}
	for (int32 Index = Risers.Num() - 1; bRed && Index >= 0; --Index)
	{
		Risers[Index].In -= DeltaTime;
		if (Risers[Index].In > 0.f)
		{
			continue;
		}
		const FRiser Riser = Risers[Index];
		Risers.RemoveAt(Index);
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Slam(*Field, RPGTerrain::Drop(this, FVector(Riser.At, 0.0)), 90.f, ERPGElement::Void);
		}
		if (const AActor* Body = Camps->SpawnGuest(Riser.Enemy, Riser.At, Riser.At, true))
		{
			Risen.Add(Body);
		}
	}
}

// --- Wanderers of events ----------------------------------------------------------------------------------------------

TArray<FRPGWandererRow> URPGNightDirector::ListMadeWanderers(bool bForQuarrel) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	TArray<FRPGWandererRow> Rows = Data ? Data->GetWanderers() : TArray<FRPGWandererRow>();
	Rows.RemoveAll([bForQuarrel](const FRPGWandererRow& Row) { return bForQuarrel ? !ARPGWandererCharacter::CanQuarrel(Row.Enemy) : !ARPGWandererCharacter::FindClass(Row.Enemy); });
	for (int32 Index = Rows.Num() - 1; Index > 0; --Index)
	{
		Rows.Swap(Index, FMath::RandRange(0, Index));
	}
	// Those who are not out tonight come first.
	Rows.StableSort([this](const FRPGWandererRow& A, const FRPGWandererRow& B)
	{
		FVector2D Where;
		const bool bOutA = Camps->FindWanderer(A.Id, Where);
		const bool bOutB = Camps->FindWanderer(B.Id, Where);
		return !bOutA && bOutB;
	});
	return Rows;
}

ARPGWandererCharacter* URPGNightDirector::SpawnWanderer(const FRPGWandererRow& Row, const FVector2D& At, const FVector2D& Middle, bool bAlert)
{
	const FRPGPlace* Place = World->FindPlaceAt(At);
	const int32 PlaceIndex = World->GetPlaces().IndexOfByPredicate([Place](const FRPGPlace& Candidate) { return &Candidate == Place; });
	ARPGWandererCharacter* Body = PlaceIndex == INDEX_NONE ? nullptr : Cast<ARPGWandererCharacter>(Camps->SpawnGuest(Row.Enemy, At, Middle, bAlert));
	if (Body)
	{
		const FRPGWandererRow Fitted = FitWanderer(Row, PlaceIndex);
		Body->Strengthen(Fitted.Health, Fitted.Damage, Fitted.XP);
	}
	return Body;
}

// --- Quarrel ---------------------------------------------------------------------------------------------------------

bool URPGNightDirector::BeginQuarrel()
{
	const TArray<FRPGWandererRow> Rows = ListMadeWanderers(true);
	if (Rows.Num() < 2 || !FindStage(1700.0, 4200.0, 340.0, View.At))
	{
		return false;
	}
	const FRPGPlace* Place = World->FindPlaceAt(View.At);
	Quarrellers.Reset();
	for (int32 Index = 0; Index < 2; ++Index)
	{
		const FVector2D Side(0.0, Index == 0 ? -210.0 : 210.0);
		FQuarreller& Quarreller = Quarrellers.AddDefaulted_GetRef();
		Quarreller.Row = Rows[Index];
		Quarreller.Body = SpawnWanderer(Rows[Index], Place->FindOpen(View.At + Side, 300.0), View.At, false);
	}
	if (!Quarrellers[0].Body.IsValid() || !Quarrellers[1].Body.IsValid())
	{
		for (const FQuarreller& Side : Quarrellers)
		{
			if (Side.Body.IsValid())
			{
				Side.Body->Destroy();
			}
		}
		Quarrellers.Reset();
		return false;
	}
	Quarrellers[0].Body->StartQuarrel(*Quarrellers[1].Body);
	Quarrellers[1].Body->StartQuarrel(*Quarrellers[0].Body);
	View.Task = FText::Format(LOCTEXT("QuarrelTask", "{0} and {1} have met. Help one of them."), FText::FromString(Rows[0].Name), FText::FromString(Rows[1].Name));
	return true;
}

void URPGNightDirector::TickQuarrel()
{
	for (FQuarreller& Side : Quarrellers)
	{
		if (!Side.bDead && !Side.Body.IsValid())
		{
			End(ERPGNightEventStep::Ignored, FText::GetEmpty());
			return;
		}
	}
	const int32 Lost = Quarrellers.IndexOfByPredicate([](const FQuarreller& Side) { return Side.bDead; });
	if (Lost == INDEX_NONE)
	{
		View.At = (FVector2D(Quarrellers[0].Body->GetActorLocation()) + FVector2D(Quarrellers[1].Body->GetActorLocation())) * 0.5;
		if (View.SecondsLeft <= 0.f)
		{
			// End lets both of them bow.
			End(ERPGNightEventStep::Ignored, LOCTEXT("QuarrelPeace", "They shake hands. Neither remembers what it was about."));
		}
		return;
	}
	const FQuarreller Loser = Quarrellers[Lost];
	const FQuarreller Winner = Quarrellers[1 - Lost];
	if (Winner.bDead)
	{
		End(ERPGNightEventStep::Lost, LOCTEXT("QuarrelBoth", "Nobody has won. Nobody is left to say so."));
		return;
	}
	const float Betrayal = Winner.Body->GetPlayerShare();
	UE_LOG(LogRPG, Log, TEXT("Night: %s wins against %s. The player took %.0f%% of the loser and %.0f%% of the winner"), *Winner.Row.Id.ToString(), *Loser.Row.Id.ToString(), Loser.Share * 100.f, Betrayal * 100.f);
	const FText Name = FText::FromString(Winner.Row.Name);
	if (Loser.Share < RPGNight::HelpedFrom)
	{
		End(ERPGNightEventStep::Ignored, FText::Format(LOCTEXT("QuarrelAlone", "{0} has won without you, and does not look back."), Name));
	}
	else if (Betrayal > Loser.Share * RPGNight::BothAlike)
	{
		Strays.Add(Winner.Body.Get(), Winner.Row.Id);
		Winner.Body->EndQuarrel(false);
		End(ERPGNightEventStep::Lost, FText::Format(LOCTEXT("QuarrelBetrayed", "{0} has noticed that you hit both of them."), Name));
	}
	else
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnChestOpened.Broadcast(Loser.Row.Loot, RPGTerrain::Drop(this, FVector(Loser.At, 0.0)));
		}
		Winner.Body->EndQuarrel(true);
		End(ERPGNightEventStep::Won, FText::Format(LOCTEXT("QuarrelWon", "{0} bows to you. What the other one carried is yours."), Name));
	}
}

// --- Procession ------------------------------------------------------------------------------------------------------

bool URPGNightDirector::BeginProcession()
{
	FVector2D Start;
	if (!FindStage(1500.0, 3200.0, 190.0, Start))
	{
		return false;
	}
	FVector2D Grave = Start;
	double Length = 0.0;
	constexpr int32 Tries = 8;
	for (int32 Try = 0; Try < Tries && Length <= 0.0; ++Try)
	{
		FVector2D Candidate;
		if (FindStage(1500.0, 7000.0, 230.0, Candidate) && Camps->CanReach(Start, Candidate))
		{
			const double Way = World->GetRoadLength(Start, Candidate);
			if (Way > RPGNight::ShortestProcession && Way < RPGNight::LongestProcession)
			{
				Grave = Candidate;
				Length = Way;
			}
		}
	}
	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGCoffin* Body = Length > 0.0 ? GetWorld()->SpawnActor<ARPGCoffin>(RPGTerrain::Drop(this, FVector(Start, 0.0)), FRotator::ZeroRotator, Parameters) : nullptr;
	if (!Body)
	{
		return false;
	}
	TArray<FVector> Road = { RPGTerrain::Drop(this, FVector(Start, 0.0)) };
	for (const FVector2D& Corner : World->FindRoad(Start, Grave))
	{
		Road.Add(RPGTerrain::Drop(this, FVector(Corner, 0.0)));
	}
	Body->Begin(Road, View.Seconds - RPGNight::ArrivesEarly);
	for (int32 Index = 0; Index < RPGNight::Mourners; ++Index)
	{
		if (ARPGMourner* Bearer = Cast<ARPGMourner>(Camps->SpawnGuest(TEXT("Mourner"), FVector2D(Body->GetBearerPlace(Index)), Grave, false)))
		{
			Body->AddBearer(*Bearer);
		}
	}
	Coffin = Body;
	View.At = Start;
	UE_LOG(LogRPG, Log, TEXT("Night: the procession has %.0f m to go to %s"), Length / 100.0, *Grave.ToString());
	return true;
}

void URPGNightDirector::TickProcession(APawn& Player)
{
	if (!Coffin.IsValid())
	{
		End(ERPGNightEventStep::Ignored, FText::GetEmpty());
		return;
	}
	const FVector2D Eye(Player.GetActorLocation());
	const URPGHealthComponent* Health = URPGHealthComponent::Find(&Player);
	const bool bAlive = Health && Health->IsAlive();
	View.At = FVector2D(Coffin->GetActorLocation());
	switch (Phase)
	{
	case 0:
		View.bPaused = Coffin->IsFoughtOver();
		if (Coffin->IsFree())
		{
			Phase = 1;
			PhaseTime = 0.f;
			View.Seconds = View.SecondsLeft = RPGNight::LidWaits;
			View.bPaused = false;
			View.Task = LOCTEXT("ProcessionOpen", "Nobody mourns any more. Open the coffin.");
			Publish(ERPGNightEventStep::Changes);
		}
		else if (Coffin->HasArrived())
		{
			Phase = 2;
			PhaseTime = 0.f;
			View.Task = LOCTEXT("ProcessionBuried", "They let it down. Something knocks against the lid.");
			URPGEventSubsystem::PlayCue(this, TEXT("SpotWhisper"));
			Coffin->Bury();
			Publish(ERPGNightEventStep::Changes);
		}
		else if (View.SecondsLeft <= 0.f && !Coffin->IsCarried())
		{
			End(ERPGNightEventStep::Ignored, LOCTEXT("ProcessionLost", "The coffin is left at the roadside. Nobody is buried tonight."));
		}
		break;

	case 1:
	{
		const bool bThere = bAlive && FVector2D::Distance(Eye, View.At) < RPGNight::LidReach;
		PhaseTime = bThere ? PhaseTime : 0.f;
		if (PhaseTime >= RPGNight::LidSeconds)
		{
			Coffin->Open();
			if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
			{
				Events->OnChestOpened.Broadcast(RPGNight::CoffinLoot, RPGTerrain::Drop(this, FVector(View.At, 0.0)));
			}
			End(ERPGNightEventStep::Won, LOCTEXT("ProcessionWon", "There is nobody in it. Only what he wanted to keep from his heirs."));
		}
		else if (View.SecondsLeft <= 0.f)
		{
			End(ERPGNightEventStep::Ignored, LOCTEXT("ProcessionLost", "The coffin is left at the roadside. Nobody is buried tonight."));
		}
		break;
	}

	default:
		if (PhaseTime >= RPGNight::BuriedFor)
		{
			RaiseBuried();
		}
		break;
	}
}

void URPGNightDirector::RaiseBuried()
{
	const FVector2D Grave(Coffin->GetGrave());
	const FRPGPlace* Place = World->FindPlaceAt(Grave);
	const TArray<FRPGWandererRow> Rows = ListMadeWanderers(false);
	ARPGWandererCharacter* Body = Place && Rows.Num() > 0 ? SpawnWanderer(Rows[0], Place->FindOpen(Grave - FVector2D(170.0, 0.0), 300.0), Grave, true) : nullptr;
	if (!Body)
	{
		End(ERPGNightEventStep::Ignored, LOCTEXT("ProcessionRests", "He stays down. That is not to be expected every night."));
		return;
	}
	Strays.Add(Body, Rows[0].Id);
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Slam(*Field, RPGTerrain::Drop(this, FVector(Grave, 0.0)), 180.f, ERPGElement::Void);
		RPGFX::Debris(*Field, RPGTerrain::Drop(this, FVector(Grave, 0.0)), 18, 700.f, 18.f, ERPGFXRamp::Rock);
		Field->Shake(0.9f);
	}
	UE_LOG(LogRPG, Log, TEXT("Night: %s comes out of the grave"), *Rows[0].Id.ToString());
	End(ERPGNightEventStep::Lost, FText::Format(LOCTEXT("ProcessionLostIt", "They have buried {0}. It was the wrong one, and not dead."), FText::FromString(Rows[0].Name)));
}

// --- What the others tell --------------------------------------------------------------------------------------------

void URPGNightDirector::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	FName Stray;
	if (Event.Enemy.IsValid() && Strays.RemoveAndCopyValue(Event.Enemy.Get(), Stray))
	{
		HandleWanderer(Stray, Event.Location);
	}
	if (!bRunning || Event.bBoss)
	{
		return;
	}
	const AActor* Body = Event.Enemy.Get();
	for (FQuarreller& Side : Quarrellers)
	{
		// The rest happens on the next tick, when everyone has heard of it.
		if (Body && Side.Body.Get() == Body)
		{
			Side.Share = Side.Body->GetPlayerShare();
			Side.At = FVector2D(Event.Location);
			Side.bDead = true;
		}
	}
	if (IsRunning(TEXT("YourGrave")) && Body && Body == Double.Get())
	{
		// The rest happens on the next tick, when everyone has heard of it.
		Phase = 1;
	}
	else if (IsRunning(TEXT("Wager")) && Phase == 1)
	{
		++View.Count;
		Publish(ERPGNightEventStep::Changes);
	}
	else if (IsRunning(TEXT("RedMoon")))
	{
		++View.Count;
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
		const FRPGEnemyRow* Row = Data ? Data->FindEnemy(Event.EnemyId) : nullptr;
		if (Body && Row && Row->MoveSpeed > 0.f && !Risen.Contains(Body))
		{
			Risers.Add({ Event.EnemyId, FVector2D(Event.Location), RPGNight::RiseAfter });
		}
	}
}

void URPGNightDirector::HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	if (IsRunning(TEXT("Wager")) && Phase == 1 && Applied > 0.f && Info.SourceTeam == ERPGTeam::Enemy && Victim && Victim == FindPlayer())
	{
		Phase = 3;
	}
}

#undef LOCTEXT_NAMESPACE
