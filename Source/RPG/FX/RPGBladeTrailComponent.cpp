#include "FX/RPGBladeTrailComponent.h"

#include "Core/RPGVisualComponent.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"

URPGBladeTrailComponent::URPGBladeTrailComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	// After the bodies have moved, and before ARPGFXField draws.
	PrimaryComponentTick.TickGroup = TG_PostPhysics;
}

URPGBladeTrailComponent* URPGBladeTrailComponent::FindOrAdd(AActor& Actor)
{
	URPGBladeTrailComponent* Trail = Actor.FindComponentByClass<URPGBladeTrailComponent>();
	if (!Trail)
	{
		Trail = NewObject<URPGBladeTrailComponent>(&Actor);
		Trail->RegisterComponent();
	}
	return Trail;
}

const URPGVisualComponent* URPGBladeTrailComponent::FindBody() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGVisualComponent>() : nullptr;
}

bool URPGBladeTrailComponent::Begin(const FRPGTrailPlan& InPlan)
{
	const ARPGFXField* Field = ARPGFXField::Get(this);
	const URPGVisualComponent* Body = FindBody();
	FVector Hilt;
	FVector Tip;
	if (!Field || !Field->HasArt() || !Body || !Body->GetWeaponLine(!InPlan.bRight, InPlan.Length, Hilt, Tip))
	{
		Stop();
		return false;
	}
	Plan = InPlan;
	Elapsed = 0.f;
	Right = FHand();
	Left = FHand();
	SetComponentTickEnabled(true);
	return true;
}

void URPGBladeTrailComponent::Stop()
{
	SetComponentTickEnabled(false);
}

void URPGBladeTrailComponent::Follow(const URPGVisualComponent& Body, bool bLeft, FHand& Hand) const
{
	FHand Now;
	Now.bKnown = Body.GetWeaponLine(bLeft, Plan.Length * Plan.Stretch, Now.Hilt, Now.Tip);
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Now.bKnown && Hand.bKnown)
	{
		RPGFX::TrailStep(*Field, Hand.Hilt, Hand.Tip, Now.Hilt, Now.Tip, Plan.Style);
	}
	Hand = Now;
}

void URPGBladeTrailComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	Elapsed += DeltaTime;
	const URPGVisualComponent* Body = FindBody();
	if (!Body || Elapsed > Plan.Delay + Plan.Seconds)
	{
		Stop();
		return;
	}
	if (Elapsed < Plan.Delay)
	{
		return;
	}
	if (Plan.bRight)
	{
		Follow(*Body, false, Right);
	}
	if (Plan.bLeft)
	{
		Follow(*Body, true, Left);
	}
}
