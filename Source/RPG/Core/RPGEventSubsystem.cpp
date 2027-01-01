#include "Core/RPGEventSubsystem.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

URPGEventSubsystem* URPGEventSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<URPGEventSubsystem>() : nullptr;
}

void URPGEventSubsystem::StrikeWorld(const UObject* WorldContext, const FVector& Location, const FVector& Direction, float Radius, float Arc, ERPGElement Element,
	TConstArrayView<ERPGElement> Infusions, float Force, AActor* Instigator, const FHitResult* Direct)
{
	const URPGEventSubsystem* Events = Get(WorldContext);
	if (!Events || !Events->OnWorldStruck.IsBound())
	{
		return;
	}
	// Blows on the ground say where the ground is, and what stands on it is meant.
	constexpr double BodyHeight = 60.0;
	FRPGWorldStrike Strike;
	Strike.Location = FVector(Location.X, Location.Y, FMath::Max(Location.Z, BodyHeight));
	Strike.Direction = Direction.GetSafeNormal2D();
	Strike.Radius = Radius;
	Strike.Arc = Strike.Direction.IsNearlyZero() ? 360.f : Arc;
	Strike.Element = Element;
	Strike.Infusions.Append(Infusions.GetData(), Infusions.Num());
	Strike.Force = FMath::Clamp(Force, 0.1f, 6.f);
	Strike.Instigator = Instigator;
	if (Direct)
	{
		Strike.bDirect = true;
		Strike.Location = Direct->ImpactPoint;
		Strike.Component = Direct->GetComponent();
		Strike.Instance = Direct->Item;
		Strike.Normal = Direct->ImpactNormal;
	}
	Events->OnWorldStruck.Broadcast(Strike);
}

void URPGEventSubsystem::PlayCue(const UObject* WorldContext, FName Cue)
{
	if (const URPGEventSubsystem* Events = Get(WorldContext))
	{
		Events->OnSoundCue.Broadcast(Cue);
	}
}

void URPGEventSubsystem::PlayCueAt(const UObject* WorldContext, FName Cue, const FVector& Location)
{
	if (const URPGEventSubsystem* Events = Get(WorldContext))
	{
		Events->OnSoundCueAt.Broadcast(Cue, Location);
	}
}
