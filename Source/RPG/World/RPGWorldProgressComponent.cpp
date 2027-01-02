#include "World/RPGWorldProgressComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGMapGrid.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGProgressionComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Player/RPGClassComponent.h"
#include "RPG.h"
#include "World/RPGLandmarkComponent.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGZoneGenerator.h"

namespace RPGProgress
{
	/** How far the player sees, for the map. */
	constexpr double SightRadius = 2300.0;
	/** Of the blood, with the upgrade ThickBlood, that stays with who dies. Everything else waits at the grave for one try. */
	constexpr float ThickShare = 0.5f;
	constexpr double GraveReach = 170.0;
	constexpr double GraveSeen = 2600.0;

	TAutoConsoleVariable<int32> CVarRoads(TEXT("rpg.OpenRoads"), 0, TEXT("1: one can travel between watchfires before the first boss is dead. For test scripts"));
}

URPGWorldProgressComponent::URPGWorldProgressComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.3f;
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

bool URPGWorldProgressComponent::GetWorldMap(FRPGWorldMapView& OutView) const
{
	const ARPGZoneGenerator* Zones = FindGenerator();
	const URPGOpenWorldComponent* Places = Zones ? Zones->GetOpenWorld() : nullptr;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Places && Data ? Data->FindZone(Zones->GetZoneId()) : nullptr;
	if (!Row)
	{
		return false;
	}
	const FRPGWorldRecord& Record = GetRecord();
	OutView = FRPGWorldMapView();
	OutView.ZoneId = Row->Id;
	OutView.Name = Row->DisplayName;
	OutView.Grid = FRPGMapGrid(Row->MapArea);
	OutView.Seen = Record.SeenMap;
	OutView.Grave = Record.Grave;
	OutView.Player = FVector2D(GetOwner()->GetActorLocation());
	for (const FRPGPlace& Place : Places->GetPlaces())
	{
		OutView.Floors.Append(Place.Floors);
		for (const FRPGPlaceSpot& Spot : Place.Row.Watchfires)
		{
			FRPGMapFire& Fire = OutView.Fires.AddDefaulted_GetRef();
			Fire.Id = Spot.Id;
			Fire.Name = Spot.Name;
			Fire.Place = Place.Row.Name;
			Fire.At = Place.ToWorld(Spot.At);
			Fire.bLit = Record.Watchfires.Contains(Spot.Id);
			Fire.bLast = Record.LastWatchfire == Spot.Id;
		}
		if (!Place.Row.Boss.IsNone())
		{
			const FRPGStageData& Stage = *Place.Stage;
			FRPGMapStronghold& Stronghold = OutView.Strongholds.AddDefaulted_GetRef();
			Stronghold.Name = Place.Row.Name;
			Stronghold.At = Place.ToWorld(Stage.Encounter.IsPath() ? Stage.Encounter.Boss.At : Stage.Ritual);
			Stronghold.bFreed = Record.Cleared.Contains(Place.Row.Id);
			Stronghold.bBig = Place.Row.Boss == Row->BossId;
			OutView.Seals += Stronghold.bBig ? 0 : 1;
			OutView.BrokenSeals += !Stronghold.bBig && Stronghold.bFreed ? 1 : 0;
		}
	}
	return true;
}

bool URPGWorldProgressComponent::TravelToFire(FName FireId)
{
	ARPGZoneGenerator* Zones = FindGenerator();
	FVector2D Point;
	if (!Zones || !Zones->GetOpenWorld() || !IsFireLit(FireId) || !CanTravel() || !URPGLandmarkComponent::FindStand(*Zones->GetOpenWorld(), FireId, Point))
	{
		return false;
	}
	const URPGClassComponent* Class = GetOwner()->FindComponentByClass<URPGClassComponent>();
	if (RPGProgress::CVarRoads.GetValueOnGameThread() <= 0 && (!Class || Class->GetKilledBosses().IsEmpty()))
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnNotification.Broadcast(NSLOCTEXT("RPGProgress", "RoadsShut", "The roads are sewn shut. Cut the first knot."));
		}
		return false;
	}
	// The camps stay as they are: this is a way, not a rest. But whoever dies now wakes up there.
	RestAt(FireId);
	Zones->TravelWithin(Point);
	return true;
}

FName URPGWorldProgressComponent::GetStartZone() const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data)
	{
		return FName();
	}
	// Somebody who was in one of its places alone belongs into the whole world.
	const FName World = Data->FindWorldOf(GetRecord().LastZone);
	if (!World.IsNone())
	{
		return World;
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

void URPGWorldProgressComponent::BeginNextNight(const TArray<FRPGPlaceRow>& Places, FName BigBoss)
{
	URPGProgressionComponent* Progression = FindProgression();
	if (!Progression)
	{
		return;
	}
	FRPGWorldRecord Record = Progression->GetWorldRecord();
	for (const FRPGPlaceRow& Place : Places)
	{
		Record.Cleared.Remove(Place.Id);
		if (Place.Boss == BigBoss)
		{
			// Nobody travels past a closed door.
			for (const FRPGPlaceSpot& Fire : Place.Watchfires)
			{
				Record.Watchfires.Remove(Fire.Id);
			}
		}
	}
	Record.LastWatchfire = NAME_None;
	Progression->SetWorldRecord(Record);
	UE_LOG(LogRPG, Log, TEXT("World: the next night begins, and all bosses are back"));
	ProgressChanged.Broadcast();
}

bool URPGWorldProgressComponent::IsFireLit(FName FireId) const
{
	return GetRecord().Watchfires.Contains(FireId);
}

void URPGWorldProgressComponent::LightFire(FName FireId)
{
	URPGProgressionComponent* Progression = FindProgression();
	if (Progression && !IsFireLit(FireId))
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.Watchfires.Add(FireId);
		Progression->SetWorldRecord(Record);
		ProgressChanged.Broadcast();
	}
}

void URPGWorldProgressComponent::RestAt(FName FireId)
{
	if (URPGProgressionComponent* Progression = FindProgression())
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.LastWatchfire = FireId;
		Progression->SetWorldRecord(Record);
	}
}

FName URPGWorldProgressComponent::GetLastFire() const
{
	return GetRecord().LastWatchfire;
}

const FRPGGrave& URPGWorldProgressComponent::GetGrave() const
{
	return GetRecord().Grave;
}

void URPGWorldProgressComponent::DigGrave(const FVector2D& At)
{
	URPGProgressionComponent* Progression = FindProgression();
	URPGInventoryComponent* Inventory = GetOwner()->FindComponentByClass<URPGInventoryComponent>();
	if (!Progression || !Inventory)
	{
		return;
	}
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	const int32 Carried = Progression->TakeBlood();
	const int32 Kept = Stats && Stats->HasPerk(ERPGPerk::ThickBlood) ? FMath::FloorToInt32(Carried * RPGProgress::ThickShare) : 0;
	Progression->AddBlood(Kept);
	const FRPGItemRow* Weapon = Inventory->GetSwornWeapon();
	FRPGWorldRecord Record = Progression->GetWorldRecord();
	Record.Grave.bDug = true;
	Record.Grave.At = At;
	Record.Grave.Weapon = Weapon ? Weapon->Id : FName();
	UE_LOG(LogRPG, Log, TEXT("Blood: %d stay at the grave at X %.0f Y %.0f, %d are kept, and %d of the grave before are lost"), Carried - Kept, At.X, At.Y, Kept, Record.Grave.Blood);
	Record.Grave.Gold = 0;
	Record.Grave.Blood = Carried - Kept;
	Progression->SetWorldRecord(Record);
}

void URPGWorldProgressComponent::SetFire(FName FireId)
{
	if (URPGProgressionComponent* Progression = FindProgression())
	{
		Progression->SetFire(FireId);
	}
}

void URPGWorldProgressComponent::TickGrave()
{
	const FRPGGrave Grave = GetGrave();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	// On some nights somebody rises from it, and has to be beaten first. See URPGNightDirector.
	static const FName Rises(TEXT("YourGrave"));
	if (!Grave.bDug || Grave.Blood + Grave.Gold <= 0 || !Health || !Health->IsAlive() || !Events || (Events->NightEvent.IsSet() && Events->NightEvent->Id == Rises))
	{
		return;
	}
	const double Distance = FVector2D::Distance(FVector2D(GetOwner()->GetActorLocation()), Grave.At);
	ARPGFXField* Field = Distance < RPGProgress::GraveSeen ? ARPGFXField::Get(this) : nullptr;
	const FRPGFXLook Red(ERPGElement::Physical, FLinearColor(4.f, 0.15f, 0.2f));
	if (Field && Field->HasArt())
	{
		RPGFX::Glitter(*Field, FVector(Grave.At, 45.0), FVector(45.0, 45.0, 45.0), 5, Red, 0.9f);
	}
	if (Distance > RPGProgress::GraveReach)
	{
		return;
	}
	if (Field && Field->HasArt())
	{
		RPGFX::Shockwave(*Field, FVector(Grave.At, 0.0), 220.f, Red, 0.45f);
	}
	if (URPGInventoryComponent* Inventory = GetOwner()->FindComponentByClass<URPGInventoryComponent>(); Inventory && Grave.Gold > 0)
	{
		Inventory->AddGold(Grave.Gold);
	}
	CloseGrave();
	Events->OnNotification.Broadcast(FText::Format(NSLOCTEXT("RPGProgress", "GraveFound", "You take {0} blood back from your grave."), Grave.Blood));
}

void URPGWorldProgressComponent::CloseGrave()
{
	if (URPGProgressionComponent* Progression = FindProgression())
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		const int32 Waiting = Record.Grave.bDug ? Record.Grave.Blood : 0;
		Record.Grave = FRPGGrave();
		Progression->SetWorldRecord(Record);
		Progression->AddBlood(Waiting);
		UE_LOG(LogRPG, Log, TEXT("Blood: %d come back from the grave"), Waiting);
	}
}

bool URPGWorldProgressComponent::IsFound(FName Id) const
{
	return GetRecord().Found.Contains(Id);
}

void URPGWorldProgressComponent::MarkFound(FName Id)
{
	URPGProgressionComponent* Progression = FindProgression();
	if (Progression && !IsFound(Id))
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.Found.Add(Id);
		Progression->SetWorldRecord(Record);
	}
}

void URPGWorldProgressComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	URPGProgressionComponent* Progression = FindProgression();
	const ARPGZoneGenerator* Zones = FindGenerator();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Data && Zones && Zones->GetOpenWorld() ? Data->FindZone(Zones->GetZoneId()) : nullptr;
	if (!Progression || !Row)
	{
		return;
	}
	TickGrave();
	TArray<uint8> Seen = Progression->GetWorldRecord().SeenMap;
	if (FRPGMapGrid(Row->MapArea).See(Seen, FVector2D(GetOwner()->GetActorLocation()), RPGProgress::SightRadius))
	{
		FRPGWorldRecord Record = Progression->GetWorldRecord();
		Record.SeenMap = MoveTemp(Seen);
		// Written together with something that matters more.
		Progression->SetWorldRecord(Record, false);
	}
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
