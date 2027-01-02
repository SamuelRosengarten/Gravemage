#include "Core/RPGHealthComponent.h"

#include "Core/RPGEventSubsystem.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

namespace RPGPostureTuning
{
	/** Nothing recovers for this long after the last blow. */
	constexpr double PosturePause = 2.0;
	/** The same blow must not break and execute. */
	constexpr double ExecuteAfter = 0.25;
}

URPGHealthComponent::URPGHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

URPGHealthComponent* URPGHealthComponent::Find(const AActor* Actor)
{
	return Actor ? Actor->FindComponentByClass<URPGHealthComponent>() : nullptr;
}

void URPGHealthComponent::InitHealth(float InMaxHealth)
{
	MaxHealth = FMath::Max(1.f, InMaxHealth);
	Health = MaxHealth;
	Shield = 0.f;
	EndBreak();
	OnHealthChanged.Broadcast(Health, MaxHealth);
}

double URPGHealthComponent::Now() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

void URPGHealthComponent::InitPosture(float InMaxPosture, float InRecoverySeconds)
{
	MaxPosture = FMath::Max(0.f, InMaxPosture);
	PostureRecovery = FMath::Max(0.1f, InRecoverySeconds);
	EndBreak();
}

float URPGHealthComponent::GetWorn() const
{
	const double Rested = FMath::Max(0.0, Now() - WornAt - RPGPostureTuning::PosturePause);
	return bWornOut ? MaxPosture : FMath::Max(0.f, Worn - MaxPosture * static_cast<float>(Rested) / PostureRecovery);
}

void URPGHealthComponent::WearPosture(float Amount)
{
	if (MaxPosture <= 0.f || Amount <= 0.f || !IsAlive() || bWornOut || IsBroken())
	{
		return;
	}
	Worn = GetWorn() + Amount;
	WornAt = Now();
	if (Worn >= MaxPosture)
	{
		bWornOut = true;
		OnPostureBroken.Broadcast();
	}
}

void URPGHealthComponent::Break(float Seconds)
{
	bWornOut = false;
	Worn = 0.f;
	BrokenAt = Now();
	BrokenUntil = BrokenAt + Seconds;
}

void URPGHealthComponent::EndBreak()
{
	bWornOut = false;
	Worn = 0.f;
	BrokenUntil = -1000.0;
}

bool URPGHealthComponent::IsBroken() const
{
	return IsAlive() && Now() < BrokenUntil;
}

float URPGHealthComponent::GetPostureShare() const
{
	return MaxPosture <= 0.f ? 1.f : IsBroken() ? 0.f : FMath::Clamp(1.f - GetWorn() / MaxPosture, 0.f, 1.f);
}

void URPGHealthComponent::SetMaxHealth(float InMaxHealth)
{
	const float Fraction = GetHealthFraction();
	MaxHealth = FMath::Max(1.f, InMaxHealth);
	Health = MaxHealth * Fraction;
	OnHealthChanged.Broadcast(Health, MaxHealth);
}

float URPGHealthComponent::ApplyDamage(const FRPGDamageInfo& InInfo)
{
	FRPGDamageInfo Info = InInfo;
	const bool bFriendly = Info.SourceTeam == Team && Team != ERPGTeam::Neutral;
	if (!IsAlive() || bInvulnerable || bFriendly || Info.Amount <= 0.f)
	{
		return 0.f;
	}

	float Amount = Info.Amount;
	OnFilterDamage.Broadcast(Info, Amount);
	if (Amount <= 0.f)
	{
		return 0.f;
	}

	const float Resistance = FMath::Clamp(Resistances.FindRef(Info.Element), -1.f, 1.f);
	const float ArmorScale = 100.f / (100.f + FMath::Max(0.f, Armor));
	Info.bExecution = IsBroken() && Now() - BrokenAt >= RPGPostureTuning::ExecuteAfter && (Info.bHeavy || (bAnyBlowExecutes && Info.SourceTeam == ERPGTeam::Enemy));
	const float Applied = Amount * (1.f - Resistance) * ArmorScale * (Info.bExecution ? ExecutionScale : 1.f);
	if (Applied <= 0.f)
	{
		return 0.f;
	}

	const float Absorbed = FMath::Min(Shield, Applied);
	Shield -= Absorbed;
	Health = FMath::Max(0.f, Health - (Applied - Absorbed));
	if (Info.bExecution)
	{
		EndBreak();
		Health = bSurvivesExecution ? FMath::Max(1.f, Health) : Health < MaxHealth * ExecutionKills ? 0.f : Health;
	}
	if (Health <= 0.f && OnDeathsDoor.IsBound() && OnDeathsDoor.Execute(Info))
	{
		Health = 1.f;
	}

	OnHealthChanged.Broadcast(Health, MaxHealth);
	OnDamaged.Broadcast(Info, Applied);

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.Broadcast(GetOwner(), Info, Applied);
	}

	if (!IsAlive())
	{
		OnDeath.Broadcast(Info);
	}
	else
	{
		// After whoever was hit has reacted to it, or a light stagger would end the fall to the knees.
		WearPosture(Info.Posture);
	}
	return Applied;
}

void URPGHealthComponent::Heal(float Amount)
{
	if (IsAlive() && Amount > 0.f)
	{
		OnFilterHealing.Broadcast(Amount);
		Health = FMath::Min(MaxHealth, Health + FMath::Max(0.f, Amount));
		OnHealthChanged.Broadcast(Health, MaxHealth);
	}
}
