#include "World/RPGGoalComponent.h"

#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "RPG.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGZoneGenerator.h"

namespace RPGGoal
{
	constexpr float LookSeconds = 0.4f;
	/** So close to a fire it is no goal any more. */
	constexpr double ArrivedAtFire = 300.0;
}

URPGGoalComponent::URPGGoalComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGGoalComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	Goal = FRPGGoalView();
	Super::EndPlay(Reason);
}

void URPGGoalComponent::FollowGoal(const FVector2D& At, const FString& Name)
{
	Chosen = At;
	ChosenName = Name;
	SinceLook = 100.f;
}

void URPGGoalComponent::Choose()
{
	Goal = FRPGGoalView();
	if (!Zone.IsValid())
	{
		for (TActorIterator<ARPGZoneGenerator> It(GetWorld()); It; ++It)
		{
			Zone = *It;
			break;
		}
	}
	const URPGOpenWorldComponent* World = Zone.IsValid() ? Zone->GetOpenWorld() : nullptr;
	const IRPGWorldProgress* Progress = nullptr;
	for (const UActorComponent* Component : GetOwner()->GetComponents())
	{
		Progress = Progress ? Progress : Cast<IRPGWorldProgress>(Component);
	}
	FRPGWorldMapView Map;
	if (!World || !Progress || !Progress->GetWorldMap(Map))
	{
		return;
	}
	const FVector2D Me(GetOwner()->GetActorLocation());
	if (Chosen.IsSet())
	{
		const bool bFire = Map.Fires.ContainsByPredicate([this](const FRPGMapFire& Fire) { return Fire.At.Equals(Chosen.GetValue(), 1.0); });
		const bool bFreed = Map.Strongholds.ContainsByPredicate([this](const FRPGMapStronghold& Hold) { return Hold.bFreed && Hold.At.Equals(Chosen.GetValue(), 1.0); });
		if (bFreed || (bFire && FVector2D::Distance(Me, Chosen.GetValue()) < RPGGoal::ArrivedAtFire))
		{
			Chosen.Reset();
		}
	}
	// Strongholds are in the order of their strength, and the big one only counts when its door is open.
	const FRPGMapStronghold* Next = Map.Strongholds.FindByPredicate([](const FRPGMapStronghold& Hold) { return !Hold.bFreed && !Hold.bBig; });
	Next = Next ? Next : Map.Strongholds.FindByPredicate([](const FRPGMapStronghold& Hold) { return !Hold.bFreed; });
	if (!Chosen.IsSet() && !Next)
	{
		return;
	}
	Goal.bThere = true;
	Goal.bChosen = Chosen.IsSet();
	Goal.At = Chosen.IsSet() ? Chosen.GetValue() : Next->At;
	Goal.Name = Chosen.IsSet() ? ChosenName : Next->Name;
	const FRPGPlace* Place = World->FindPlaceAt(Goal.At);
	Goal.Level = Place ? Place->Row.LevelMin : 0;
	Goal.Metres = World->GetRoadLength(Me, Goal.At) / 100.0;
}

void URPGGoalComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	SinceLook += DeltaTime;
	if (SinceLook >= RPGGoal::LookSeconds)
	{
		SinceLook = 0.f;
		Choose();
	}
}
