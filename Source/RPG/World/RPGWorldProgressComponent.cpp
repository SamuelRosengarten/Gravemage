#include "World/RPGWorldProgressComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "Loot/RPGProgressionComponent.h"
#include "RPG.h"
#include "World/RPGZoneGenerator.h"

URPGWorldProgressComponent::URPGWorldProgressComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void URPGWorldProgressComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnZoneEntered.AddUObject(this, &URPGWorldProgressComponent::HandleZoneEntered);
	}
}

void URPGWorldProgressComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnZoneEntered.RemoveAll(this);
	}
	Super::EndPlay(EndPlayReason);
}

URPGProgressionComponent* URPGWorldProgressComponent::FindProgression() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGProgressionComponent>() : nullptr;
}

const FRPGWorldRecord& URPGWorldProgressComponent::GetRecord() const
{
	static const FRPGWorldRecord Nothing{};
	const URPGProgressionComponent* Progression = FindProgression();
	return Progression ? Progression->GetWorldRecord() : Nothing;
}

ARPGZoneGenerator* URPGWorldProgressComponent::FindGenerator() const
{
	if (!Generator.IsValid() && GetWorld())
	{
		for (TActorIterator<ARPGZoneGenerator> It(GetWorld()); It; ++It)
		{
			Generator = *It;
			break;
		}
	}
	return Generator.Get();
}

bool URPGWorldProgressComponent::IsOnMap(FName ZoneId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Data ? Data->FindZone(ZoneId) : nullptr;
	return Row && !Row->Biome.IsNone() && Data->HasStage(ZoneId);
}

FName URPGWorldProgressComponent::GetCurrentZone() const
{
	const ARPGZoneGenerator* World = FindGenerator();
	return World ? World->GetZoneId() : FName();
}

bool URPGWorldProgressComponent::IsZoneCleared(FName ZoneId) const
{
	return GetRecord().Cleared.Contains(ZoneId);
}

bool URPGWorldProgressComponent::IsBehind(FName ZoneId, int32 Depth) const
{
	if (IsZoneCleared(ZoneId))
	{
		return true;
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Data ? Data->FindZone(ZoneId) : nullptr;
	if (Row && Data->HasStage(ZoneId))
	{
		return false;
	}
	// The depth only matters when rows wait for each other in a circle.
	constexpr int32 MaxDepth = 16;
	return !Row || Depth >= MaxDepth || !Row->OpensAfter.ContainsByPredicate([this, Depth](const FName& Before) { return !IsBehind(Before, Depth + 1); });
}

bool URPGWorldProgressComponent::IsZoneOpen(FName ZoneId) const
{
	if (!IsOnMap(ZoneId))
	{
		return false;
	}
	const FRPGZoneRow* Row = URPGDataSubsystem::Get(this)->FindZone(ZoneId);
	return IsZoneCleared(ZoneId) || !Row->OpensAfter.ContainsByPredicate([this](const FName& Before) { return !IsBehind(Before, 0); });
}

bool URPGWorldProgressComponent::CanTravel() const
{
	const ARPGZoneGenerator* World = FindGenerator();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	return World && Health && Health->IsAlive() && World->CanLeave();
}

bool URPGWorldProgressComponent::TravelTo(FName ZoneId)
{
	if (ZoneId == GetCurrentZone() || !IsZoneOpen(ZoneId) || !CanTravel())
	{
		return false;
	}
	FindGenerator()->Travel(ZoneId);
	ProgressChanged.Broadcast();
	return true;
}

FName URPGWorldProgressComponent::GetStartZone() const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data)
	{
		return FName();
	}
	if (IsOnMap(GetRecord().LastZone))
	{
		return GetRecord().LastZone;
	}
	// A new character, or one whose area is gone: the first area that is still to do.
	FName ZoneId = Data->GetFirstZone();
	while (IsZoneCleared(ZoneId) && IsOnMap(Data->GetNextZone(ZoneId)))
	{
		ZoneId = Data->GetNextZone(ZoneId);
		if (ZoneId == Data->GetFirstZone())
		{
			break;
		}
	}
	return ZoneId;
}

void URPGWorldProgressComponent::MarkCleared(FName ZoneId)
{
	URPGProgressionComponent* Progression = FindProgression();
	if (Progression && IsOnMap(ZoneId) && !IsZoneCleared(ZoneId))
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.Cleared.Add(ZoneId);
		Progression->SetWorldRecord(Record);
		UE_LOG(LogRPG, Log, TEXT("World: %s is cleared"), *ZoneId.ToString());
	}
	ProgressChanged.Broadcast();
}

void URPGWorldProgressComponent::HandleZoneEntered(FName ZoneId)
{
	URPGProgressionComponent* Progression = FindProgression();
	if (Progression && IsOnMap(ZoneId) && Progression->GetWorldRecord().LastZone != ZoneId)
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.LastZone = ZoneId;
		Progression->SetWorldRecord(Record);
	}
	ProgressChanged.Broadcast();
}
