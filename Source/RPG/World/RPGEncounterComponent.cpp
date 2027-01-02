#include "World/RPGEncounterComponent.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/PointLightComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/PlayerController.h"
#include "Loot/RPGInventoryComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "RPG.h"

namespace RPGEncounter
{
	constexpr float PauseBetweenWaves = 8.f;
	constexpr float SpawnInterval = 1.2f;
	constexpr float RiseTime = 6.f;
	/** Share of the maximum health that the player gets back for a cleared wave. */
	constexpr float RestHeal = 0.3f;
	constexpr float CircleGlowEmpty = 0.35f;
	constexpr float CircleGlowFull = 2.6f;
	constexpr float CircleLightFull = 26.f;
	/** Attackers do not appear closer to the player than this. */
	constexpr double GateClearance = 650.0;
	/** Free space that the largest attacker needs, and how far from the middle of a gate it may appear. */
	constexpr float SpotRadius = 70.f;
	constexpr double GateWidth = 60.0;
	constexpr int32 SpotTries = 8;
	/** The player counts as present a little before the line that starts the fight. */
	constexpr double Doorstep = 120.0;
	/** After this long without a wound on either side of the wave, whoever is left comes in through a gate again. */
	constexpr float QuietLimit = 40.f;
	/** The boss is wide, and the player should not be inside it. */
	constexpr double CircleRadius = 280.0;
	constexpr float ClearCircleTime = 0.5f;
	constexpr float RetryBossTime = 3.f;
}

FBox2D FRPGEncounterData::ToBox(const TArray<double>& Values, int32 First)
{
	if (!Values.IsValidIndex(First + 3))
	{
		return FBox2D(ForceInit);
	}
	const FVector2D A(Values[First], Values[First + 1]);
	const FVector2D B(Values[First + 2], Values[First + 3]);
	return FBox2D(FVector2D::Min(A, B), FVector2D::Max(A, B));
}

FVector2D FRPGEncounterData::ToPoint(const TArray<double>& Values)
{
	return Values.Num() == 2 ? FVector2D(Values[0], Values[1]) : FVector2D::ZeroVector;
}

URPGEncounterComponent::URPGEncounterComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGEncounterComponent::Start(const FRPGEncounterData& InData, FName InBossId, const FVector2D& InRitual, UMaterialInstanceDynamic* InCircle,
	UPointLightComponent* InCircleLight, FRPGEncounterSpawn InSpawn)
{
	Data = InData;
	BossId = InBossId;
	Ritual = InRitual;
	Circle = InCircle;
	CircleLight = InCircleLight;
	Spawn = InSpawn;
	Wave = INDEX_NONE;
	Charge = 0.f;
	Step = EStep::Waiting;
}

APawn* URPGEncounterComponent::FindPlayer() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC ? PC->GetPawn() : nullptr;
}

bool URPGEncounterComponent::IsPlayerPresent(const APawn* Player) const
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	return Health && Health->IsAlive() && Player->GetActorLocation().Y > Data.StartY - RPGEncounter::Doorstep;
}

bool URPGEncounterComponent::IsPlayerBusy(const APawn* Player)
{
	const URPGInventoryComponent* Inventory = Player ? Player->FindComponentByClass<URPGInventoryComponent>() : nullptr;
	return Inventory && (Inventory->IsCraftingOpen() || Inventory->IsInventoryOpen());
}

bool URPGEncounterComponent::IsBossAlive() const
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Boss.Get());
	return Health && Health->IsAlive();
}

bool URPGEncounterComponent::IsFightRunning() const
{
	// A boss that has lost sight of the player lets them go.
	return IsWaveRunning() || Step == EStep::Rising || (IsBossAlive() && IsPlayerPresent(FindPlayer()));
}

bool URPGEncounterComponent::IsLost(const FVector& Location) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	return Location.Z < -100.0 || (Events && !Events->HasFloor(Location));
}

FText URPGEncounterComponent::GetCallText() const
{
	return NSLOCTEXT("RPGEncounter", "Called", "The circle waits for you in the court.");
}

void URPGEncounterComponent::TickWaiting(const APawn* Player, bool bPresent)
{
	if (bPresent && Player->GetActorLocation().Y > Data.StartY)
	{
		if (Data.Waves.IsEmpty())
		{
			Step = EStep::Rising;
			Timer = RPGEncounter::RiseTime;
		}
		else
		{
			BeginWave();
		}
	}
}

void URPGEncounterComponent::FinishWaves()
{
	Step = EStep::Rising;
	Timer = RPGEncounter::RiseTime;
	Announce(NSLOCTEXT("RPGEncounter", "Rising", "The circle has drunk enough."));
}

void URPGEncounterComponent::Announce(const FText& Text) const
{
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && !Text.IsEmpty())
	{
		Events->OnNotification.Broadcast(Text);
	}
}

bool URPGEncounterComponent::IsSpotFree(const FVector2D& Point) const
{
	// Above the ground, which is a wall like any other to this test.
	const FVector Center(Point, RPGEncounter::SpotRadius + 20.0);
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGEncounterSpot), false);
	return !GetWorld()->OverlapAnyTestByObjectType(Center, FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
		FCollisionShape::MakeSphere(RPGEncounter::SpotRadius), Params);
}

FVector2D URPGEncounterComponent::ChooseGate()
{
	const int32 NumGates = Data.Gates.Num() / 2;
	const APawn* Player = FindPlayer();
	FVector2D Gate = Ritual;
	double Furthest = -1.0;
	for (int32 Try = 0; Try < NumGates; ++Try)
	{
		const int32 Index = NextGate++ % NumGates;
		const FVector2D Point(Data.Gates[Index * 2], Data.Gates[Index * 2 + 1]);
		const double Distance = Player ? FVector2D::Distance(Point, FVector2D(Player->GetActorLocation())) : RPGEncounter::GateClearance;
		if (Distance > Furthest)
		{
			Furthest = Distance;
			Gate = Point;
		}
		if (Distance >= RPGEncounter::GateClearance)
		{
			Gate = Point;
			break;
		}
	}
	// Some gates are tight. Nobody may appear inside a wall or a grave.
	for (int32 Try = 0; Try < RPGEncounter::SpotTries; ++Try)
	{
		const FVector2D Spot = Gate + FVector2D(FMath::FRandRange(-RPGEncounter::GateWidth, RPGEncounter::GateWidth),
			FMath::FRandRange(-RPGEncounter::GateWidth, RPGEncounter::GateWidth));
		if (IsSpotFree(Spot))
		{
			return Spot;
		}
	}
	return Gate;
}

void URPGEncounterComponent::BeginWave()
{
	++Wave;
	Attackers.Reset();
	Queue.Reset();
	for (const FRPGWaveGroup& Group : Data.Waves[Wave].Groups)
	{
		for (int32 Index = 0; Index < Group.Count; ++Index)
		{
			Queue.Insert(Group.Enemy, FMath::RandRange(0, Queue.Num()));
		}
	}
	// Not always the same way in.
	NextGate = FMath::RandRange(0, FMath::Max(0, Data.Gates.Num() / 2 - 1));
	Announce(FText::FromString(Data.Waves[Wave].Text));
	UE_LOG(LogRPG, Log, TEXT("Encounter: wave %d of %d begins with %d enemies"), Wave + 1, Data.Waves.Num(), Queue.Num());
	Step = EStep::Spawning;
	Timer = 0.f;
	WaveTime = 0.f;
	QuietTime = 0.f;
	LastHealth = 0.f;
	NextLostCheck = 1.f;
}

void URPGEncounterComponent::SpawnNext()
{
	const FName Enemy = Queue.Pop();
	if (AActor* Attacker = Spawn.IsBound() ? Spawn.Execute(Enemy, ChooseGate()) : nullptr)
	{
		Attackers.Add(Attacker);
	}
	else
	{
		UE_LOG(LogRPG, Warning, TEXT("Encounter: '%s' could not be spawned. Wave %d goes on without it."), *Enemy.ToString(), Wave + 1);
	}
}

int32 URPGEncounterComponent::CountAlive() const
{
	int32 Alive = 0;
	for (const TWeakObjectPtr<AActor>& Attacker : Attackers)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Attacker.Get());
		Alive += Health && Health->IsAlive() ? 1 : 0;
	}
	return Alive;
}

void URPGEncounterComponent::ReturnToGate(AActor& Attacker)
{
	const FVector From = Attacker.GetActorLocation();
	const FVector To = RPGTerrain::Stand(Attacker, ChooseGate());
	UE_LOG(LogRPG, Warning, TEXT("Encounter: %s was lost at %s and comes in again at %s"), *Attacker.GetName(), *From.ToCompactString(), *To.ToCompactString());
	if (!Attacker.TeleportTo(To, Attacker.GetActorRotation()))
	{
		Attacker.SetActorLocation(To, false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void URPGEncounterComponent::RescueLost(float DeltaTime)
{
	QuietTime += DeltaTime;
	if (WaveTime < NextLostCheck)
	{
		return;
	}
	NextLostCheck = WaveTime + 1.f;

	float TotalHealth = 0.f;
	TArray<AActor*, TInlineAllocator<16>> Alive;
	for (const TWeakObjectPtr<AActor>& Weak : Attackers)
	{
		AActor* Attacker = Weak.Get();
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Attacker);
		if (!Health || !Health->IsAlive())
		{
			continue;
		}
		if (IsLost(Attacker->GetActorLocation()))
		{
			ReturnToGate(*Attacker);
		}
		TotalHealth += Health->GetHealth();
		Alive.Add(Attacker);
	}

	if (!FMath::IsNearlyEqual(TotalHealth, LastHealth, 0.5f))
	{
		LastHealth = TotalHealth;
		QuietTime = 0.f;
	}
	else if (QuietTime >= RPGEncounter::QuietLimit)
	{
		QuietTime = 0.f;
		for (AActor* Attacker : Alive)
		{
			ReturnToGate(*Attacker);
		}
	}
}

void URPGEncounterComponent::ClearCircle(APawn* Player) const
{
	ACharacter* Character = Cast<ACharacter>(Player);
	const FVector2D Away = Character ? FVector2D(Character->GetActorLocation()) - Ritual : FVector2D::ZeroVector;
	if (Character && Away.Size() < RPGEncounter::CircleRadius)
	{
		// Down the screen when they stand in the very middle.
		const FVector2D Direction = Away.IsNearlyZero(1.0) ? FVector2D(-1.0, 0.0) : Away.GetSafeNormal();
		Character->LaunchCharacter(FVector(Direction * 1500.0, 220.0), true, true);
	}
}

void URPGEncounterComponent::SkipToBoss()
{
	if (Step != EStep::Done && Step != EStep::Rising)
	{
		Wave = Data.Waves.Num() - 1;
		Queue.Reset();
		Step = EStep::Rising;
		Timer = RPGEncounter::RiseTime;
	}
}

void URPGEncounterComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	APawn* Player = FindPlayer();
	const bool bPresent = IsPlayerPresent(Player);
	const bool bResting = Step == EStep::Pause || Step == EStep::Rising;
	// Nothing new comes while the player is dead, away, or busy at the crafting table or the bag between two waves.
	if (bPresent && !(bResting && IsPlayerBusy(Player)))
	{
		Timer -= DeltaTime;
	}
	else if (bResting && !bPresent && !bCalledPlayer && URPGHealthComponent::Find(Player) && URPGHealthComponent::Find(Player)->IsAlive())
	{
		bCalledPlayer = true;
		Announce(GetCallText());
	}
	if (IsWaveRunning())
	{
		WaveTime += DeltaTime;
		if (bPresent)
		{
			RescueLost(DeltaTime);
		}
	}

	switch (Step)
	{
	case EStep::Waiting:
		TickWaiting(Player, bPresent);
		break;

	case EStep::Pause:
		if (Timer <= 0.f && bPresent)
		{
			BeginWave();
		}
		break;

	case EStep::Spawning:
		if (Queue.IsEmpty())
		{
			Step = EStep::Fighting;
		}
		else if (Timer <= 0.f && bPresent && (Data.Waves[Wave].AtOnce <= 0 || CountAlive() < Data.Waves[Wave].AtOnce))
		{
			SpawnNext();
			Timer = RPGEncounter::SpawnInterval;
		}
		break;

	case EStep::Fighting:
		if (CountAlive() == 0)
		{
			UE_LOG(LogRPG, Log, TEXT("Encounter: wave %d of %d cleared after %.1f s"), Wave + 1, Data.Waves.Num(), WaveTime);
			if (URPGHealthComponent* Health = URPGHealthComponent::Find(Player))
			{
				Health->Heal(Health->GetMaxHealth() * RPGEncounter::RestHeal);
			}
			bCalledPlayer = false;
			if (Wave + 1 >= Data.Waves.Num())
			{
				FinishWaves();
			}
			else
			{
				Step = EStep::Pause;
				Timer = RPGEncounter::PauseBetweenWaves;
			}
		}
		break;

	case EStep::Rising:
		if (Timer <= RPGEncounter::ClearCircleTime && bPresent && !bCircleCleared)
		{
			bCircleCleared = true;
			ClearCircle(Player);
		}
		if (Timer <= 0.f && bPresent)
		{
			Boss = Spawn.IsBound() ? Spawn.Execute(BossId, Ritual) : nullptr;
			if (Boss.IsValid())
			{
				UE_LOG(LogRPG, Log, TEXT("Encounter: %s rises"), *BossId.ToString());
				Step = EStep::Done;
			}
			else
			{
				UE_LOG(LogRPG, Error, TEXT("Encounter: the boss '%s' could not be spawned. Trying again."), *BossId.ToString());
				Timer = RPGEncounter::RetryBossTime;
				HandleBossFailed();
			}
		}
		break;

	case EStep::Done:
		break;
	}

	// Every fallen wave lights the circle further. While the boss rises it flares.
	const float Waves = FMath::Max(1, Data.Waves.Num());
	const float Cleared = Step == EStep::Rising || Step == EStep::Done ? Waves : FMath::Max(0, Wave + (Step == EStep::Pause ? 1 : 0));
	const float Flare = Step == EStep::Rising ? 1.f + 1.6f * FMath::Square(1.f - FMath::Clamp(Timer / RPGEncounter::RiseTime, 0.f, 1.f)) : 1.f;
	Charge = FMath::FInterpTo(Charge, Cleared / Waves * Flare, DeltaTime, 1.8f);
	if (Circle)
	{
		Circle->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(RPGEncounter::CircleGlowEmpty, RPGEncounter::CircleGlowFull, Charge));
	}
	if (UPointLightComponent* Light = CircleLight.Get())
	{
		Light->SetIntensity(RPGEncounter::CircleLightFull * Charge);
	}
}
