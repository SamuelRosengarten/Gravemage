#include "Magic/RPGFrostSlowComponent.h"

#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellFXManager.h"

namespace RPGFrostSlow
{
	constexpr float NormalFactor = 0.45f;
	/** Bosses keep moving, otherwise frost would trivialise them. */
	constexpr float HeavyFactor = 0.75f;
	/** Not zero: a stopped actor would never tick its way out of a hit reaction. */
	constexpr float FrozenFactor = 0.06f;
	constexpr float SlowAfterFreeze = 1.2f;
	constexpr float HeavyHealth = 400.f;
	/** Longest wait for someone else's hit-stop to finish before the time scale is restored anyway. */
	constexpr double ReleaseGrace = 0.5;
	constexpr double ShardInterval = 0.22;
}

URPGFrostSlowComponent::URPGFrostSlowComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGFrostSlowComponent::Apply(AActor* Victim, float Duration, const FLinearColor& Color)
{
	const UWorld* World = Victim ? Victim->GetWorld() : nullptr;
	if (!World || Duration <= 0.f || Victim->IsActorBeingDestroyed())
	{
		return;
	}

	URPGFrostSlowComponent* Slow = Victim->FindComponentByClass<URPGFrostSlowComponent>();
	if (!Slow)
	{
		Slow = NewObject<URPGFrostSlowComponent>(Victim);
		Slow->RegisterComponent();
	}

	const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	const bool bHeavy = Health && Health->GetMaxHealth() >= RPGFrostSlow::HeavyHealth;
	Slow->SlowFactor = bHeavy ? RPGFrostSlow::HeavyFactor : RPGFrostSlow::NormalFactor;
	Slow->ExpireTime = FMath::Max(Slow->ExpireTime, World->GetTimeSeconds() + Duration);
	Slow->ReleaseDeadline = 0.0;
	Slow->ShardColor = Color;
}

void URPGFrostSlowComponent::Freeze(AActor* Victim, float FreezeDuration, const FLinearColor& Color)
{
	Apply(Victim, FreezeDuration + RPGFrostSlow::SlowAfterFreeze, Color);
	URPGFrostSlowComponent* Slow = Victim ? Victim->FindComponentByClass<URPGFrostSlowComponent>() : nullptr;
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	if (Slow && Health && (Health->GetMaxHealth() < RPGFrostSlow::HeavyHealth || Victim->ActorHasTag(TEXT("Straw"))))
	{
		Slow->FreezeUntil = Victim->GetWorld()->GetTimeSeconds() + FreezeDuration;
	}
}

bool URPGFrostSlowComponent::IsSlowed(const AActor* Actor)
{
	return Actor && Actor->FindComponentByClass<URPGFrostSlowComponent>() != nullptr;
}

float URPGFrostSlowComponent::GetWantedFactor(double Now) const
{
	return Now < FreezeUntil ? FMath::Min(RPGFrostSlow::FrozenFactor, SlowFactor) : SlowFactor;
}

void URPGFrostSlowComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	AActor* Victim = GetOwner();
	if (Victim && FMath::IsNearlyEqual(Victim->CustomTimeDilation, AppliedFactor))
	{
		Victim->CustomTimeDilation = 1.f;
	}
	Super::EndPlay(EndPlayReason);
}

void URPGFrostSlowComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	AActor* Victim = GetOwner();
	const UWorld* World = GetWorld();
	if (!Victim || !World)
	{
		return;
	}

	const double Now = World->GetTimeSeconds();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	const bool bActive = Now < ExpireTime && Health && Health->IsAlive();
	if (bActive)
	{
		const float Wanted = GetWantedFactor(Now);
		const bool bOwnValue = FMath::IsNearlyEqual(Victim->CustomTimeDilation, AppliedFactor);
		if (Victim->CustomTimeDilation > Wanted || (bOwnValue && AppliedFactor < Wanted))
		{
			Victim->CustomTimeDilation = Wanted;
			AppliedFactor = Wanted;
		}
		if (Now >= NextShardTime)
		{
			NextShardTime = Now + RPGFrostSlow::ShardInterval;
			if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(Victim))
			{
				FX->FrostShard(Victim->GetActorLocation(), Victim->GetSimpleCollisionRadius(), ShardColor);
			}
		}
		return;
	}

	// A hit-stop in progress would later restore the slowed value it saved. Wait for it, but never for long.
	if (ReleaseDeadline <= 0.0)
	{
		ReleaseDeadline = Now + RPGFrostSlow::ReleaseGrace;
	}
	if (Victim->CustomTimeDilation < AppliedFactor - UE_KINDA_SMALL_NUMBER && Now < ReleaseDeadline)
	{
		return;
	}

	Victim->CustomTimeDilation = 1.f;
	DestroyComponent();
}
