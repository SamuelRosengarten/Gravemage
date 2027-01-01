#include "Core/RPGHealthComponent.h"

#include "Core/RPGEventSubsystem.h"
#include "GameFramework/Actor.h"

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
	OnHealthChanged.Broadcast(Health, MaxHealth);
}

void URPGHealthComponent::SetMaxHealth(float InMaxHealth)
{
	const float Fraction = GetHealthFraction();
	MaxHealth = FMath::Max(1.f, InMaxHealth);
	Health = MaxHealth * Fraction;
	OnHealthChanged.Broadcast(Health, MaxHealth);
}

float URPGHealthComponent::ApplyDamage(const FRPGDamageInfo& Info)
{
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
	const float Applied = Amount * (1.f - Resistance) * ArmorScale;
	if (Applied <= 0.f)
	{
		return 0.f;
	}

	const float Absorbed = FMath::Min(Shield, Applied);
	Shield -= Absorbed;
	Health = FMath::Max(0.f, Health - (Applied - Absorbed));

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
