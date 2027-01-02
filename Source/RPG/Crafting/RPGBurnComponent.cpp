#include "Crafting/RPGBurnComponent.h"

#include "Core/RPGHealthComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellFXManager.h"

namespace RPGBurnTuning
{
	constexpr double Duration = 3.0;
	constexpr double Interval = 0.5;
}

URPGBurnComponent::URPGBurnComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGBurnComponent::Apply(AActor* Victim, const FRPGDamageInfo& Hit, ERPGElement Element, float TotalDamage)
{
	const UWorld* World = Victim ? Victim->GetWorld() : nullptr;
	const float Damage = TotalDamage * static_cast<float>(RPGBurnTuning::Interval / RPGBurnTuning::Duration);
	// Less than half a point per tick is only noise.
	if (!World || Damage < 0.5f || Victim->IsActorBeingDestroyed())
	{
		return;
	}

	URPGBurnComponent* Burn = Victim->FindComponentByClass<URPGBurnComponent>();
	if (!Burn)
	{
		Burn = NewObject<URPGBurnComponent>(Victim);
		Burn->RegisterComponent();
	}

	const double Now = World->GetTimeSeconds();
	FAilment* Ailment = Burn->Ailments.FindByPredicate([Element](const FAilment& Entry) { return Entry.TickDamage.Element == Element; });
	if (!Ailment)
	{
		Ailment = &Burn->Ailments.AddDefaulted_GetRef();
		Ailment->NextTickTime = Now + RPGBurnTuning::Interval;
	}
	// The worst one of the last few seconds counts.
	const float Previous = Ailment->TickDamage.Amount;
	Ailment->ExpireTime = Now + RPGBurnTuning::Duration;
	Ailment->TickDamage = Hit;
	Ailment->TickDamage.Amount = FMath::Max(Damage, Previous);
	Ailment->TickDamage.Element = Element;
	Ailment->TickDamage.bCritical = false;
	Ailment->TickDamage.Knockback = FVector::ZeroVector;
	// It hurts, but it is no blow: nobody loses their stance to a fire.
	Ailment->TickDamage.Posture = 0.f;
	Ailment->TickDamage.Blow = 0;
}

bool URPGBurnComponent::IsAiling(const AActor* Actor)
{
	const URPGBurnComponent* Burn = Actor ? Actor->FindComponentByClass<URPGBurnComponent>() : nullptr;
	return Burn && Burn->Ailments.Num() > 0;
}

void URPGBurnComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AActor* Victim = GetOwner();
	UWorld* World = GetWorld();
	URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	const double Now = World ? World->GetTimeSeconds() : 0.0;
	Ailments.RemoveAll([Now](const FAilment& Entry) { return Now > Entry.ExpireTime + UE_KINDA_SMALL_NUMBER; });
	if (!World || !Health || !Health->IsAlive() || Ailments.IsEmpty())
	{
		DestroyComponent();
		return;
	}

	TArray<FRPGDamageInfo, TInlineAllocator<3>> Due;
	const FVector Location = Victim->GetActorLocation();
	for (FAilment& Ailment : Ailments)
	{
		if (Now >= Ailment.NextTickTime)
		{
			Ailment.NextTickTime += RPGBurnTuning::Interval;
			Due.Add(Ailment.TickDamage);
			Due.Last().HitLocation = Location;
		}
	}
	if (Due.IsEmpty())
	{
		return;
	}

	const float Size = FMath::Clamp(Victim->GetSimpleCollisionRadius() * 1.2f, 30.f, 110.f);
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Victim);
	for (const FRPGDamageInfo& Info : Due)
	{
		if (Info.Element == ERPGElement::Physical)
		{
			RPGWandFX::BloodBurst(World, Location, Size * 0.7f);
		}
		else if (FX)
		{
			const FLinearColor Color = FRPGFXLook::ElementColor(Info.Element);
			FX->Trail(Location + FVector(0.f, 0.f, 30.f), -FVector::UpVector, Size, Info.Element, Color);
			FX->Trail(Location, -FVector::UpVector, Size, Info.Element, Color);
		}
	}

	// Last, from copies: listeners may destroy the victim or cause the next ailment.
	const TWeakObjectPtr<URPGHealthComponent> WeakHealth(Health);
	for (const FRPGDamageInfo& Info : Due)
	{
		if (WeakHealth.IsValid() && WeakHealth->IsAlive())
		{
			WeakHealth->ApplyDamage(Info);
		}
	}
}
