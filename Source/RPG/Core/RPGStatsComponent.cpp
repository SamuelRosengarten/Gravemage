#include "Core/RPGStatsComponent.h"

#include "Core/RPGHealthComponent.h"
#include "GameFramework/Actor.h"

URPGStatsComponent::URPGStatsComponent()
{
	PrimaryComponentTick.bCanEverTick = true;

	BaseStats.Add(ERPGStat::MaxHealth, 100.f);
	BaseStats.Add(ERPGStat::MaxMana, 100.f);
	BaseStats.Add(ERPGStat::ManaRegen, 8.f);
	BaseStats.Add(ERPGStat::SpellPower, 1.f);
	BaseStats.Add(ERPGStat::CritChance, 0.05f);
	BaseStats.Add(ERPGStat::CritDamage, 1.75f);
	BaseStats.Add(ERPGStat::CooldownReduction, 0.f);
	BaseStats.Add(ERPGStat::MoveSpeed, 550.f);
	BaseStats.Add(ERPGStat::Armor, 0.f);
	BaseStats.Add(ERPGStat::Luck, 0.f);
}

URPGStatsComponent* URPGStatsComponent::Find(const AActor* Actor)
{
	return Actor ? Actor->FindComponentByClass<URPGStatsComponent>() : nullptr;
}

void URPGStatsComponent::BeginPlay()
{
	Super::BeginPlay();
	RestoreMana(GetMaxMana());
}

void URPGStatsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	RestoreMana(GetStat(ERPGStat::ManaRegen) * DeltaTime);

	// In whole points, so that the health bar is not told about every frame.
	RegenOwed += FMath::Max(0.f, GetStat(ERPGStat::HealthRegen)) * DeltaTime;
	if (RegenOwed >= 1.f)
	{
		const float Grown = FMath::FloorToFloat(RegenOwed);
		RegenOwed -= Grown;
		if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
		{
			Health->Heal(Grown);
		}
	}
}

float URPGStatsComponent::GetStat(ERPGStat Stat) const
{
	float Value = BaseStats.FindRef(Stat);
	for (const TPair<FName, TMap<ERPGStat, float>>& Source : Modifiers)
	{
		Value += Source.Value.FindRef(Stat);
	}
	return Value;
}

void URPGStatsComponent::SetModifiers(FName Source, const TMap<ERPGStat, float>& InModifiers)
{
	if (InModifiers.IsEmpty())
	{
		Modifiers.Remove(Source);
	}
	else
	{
		Modifiers.Add(Source, InModifiers);
	}

	Mana = FMath::Min(Mana, GetMaxMana());
	OnStatsChanged.Broadcast();
	OnManaChanged.Broadcast(Mana, GetMaxMana());
}

bool URPGStatsComponent::TrySpendMana(float Amount)
{
	if (Mana < Amount)
	{
		return false;
	}
	Mana -= Amount;
	OnManaChanged.Broadcast(Mana, GetMaxMana());
	return true;
}

void URPGStatsComponent::RestoreMana(float Amount)
{
	const float MaxMana = GetMaxMana();
	const float NewMana = FMath::Min(MaxMana, Mana + FMath::Max(0.f, Amount));
	if (NewMana != Mana)
	{
		Mana = NewMana;
		OnManaChanged.Broadcast(Mana, MaxMana);
	}
}
