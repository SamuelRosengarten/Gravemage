#include "Core/RPGStatsComponent.h"

#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

/** Read by Tools/Balance/simulate.py. */
namespace RPGResourceTuning
{
	/** Energy stands still this long after an attack that took a fifth of it or more, and shorter after a cheaper one. Then an empty pool is full after EnergySeconds. */
	constexpr float EnergyPause = 0.35f;
	constexpr float EnergyPauseShare = 0.2f;
	constexpr float EnergySeconds = 3.f;
	/** In parts of ManaRegen, which for fury and resolve is the gain of the class. */
	constexpr float FuryPerBlow = 1.4f;
	constexpr float ResolvePerBlow = 0.75f;
	constexpr float ResolvePerBlock = 3.5f;
	constexpr float ResolvePerParry = 5.f;
	/** Each further enemy in the same blow adds this part, up to MaxExtraHits of them. Whirls and flurries count as one blow per BlowInterval. */
	constexpr float ExtraHitShare = 0.25f;
	constexpr int32 MaxExtraHits = 3;
	constexpr float BlowInterval = 0.45f;
	/** Losing a tenth of all health gives this many tenths of the fury, within limits. */
	constexpr float FuryPerWound = 1.2f;
	constexpr float MinWoundFury = 0.08f;
	constexpr float MaxWoundFury = 0.25f;
	/** Fury and resolve stay this long after the last blow, then a full pool is empty after FadeSeconds. */
	constexpr float FadeAfter = 6.f;
	constexpr float FadeSeconds = 12.f;
}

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
	SetResource(Resource);
}

void URPGStatsComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Quiet += DeltaTime;
	const float Regen = GetStat(ERPGStat::ManaRegen);
	switch (Resource)
	{
	case ERPGResource::Mana:
		RestoreMana(Regen * DeltaTime);
		break;
	case ERPGResource::Energy:
		if (Quiet > Pause)
		{
			RestoreMana((GetMaxMana() / RPGResourceTuning::EnergySeconds + Regen) * DeltaTime);
		}
		break;
	default:
		if (Mana > 0.f && Quiet > RPGResourceTuning::FadeAfter)
		{
			Mana = FMath::Max(0.f, Mana - GetMaxMana() / RPGResourceTuning::FadeSeconds * DeltaTime);
			OnManaChanged.Broadcast(Mana, GetMaxMana());
		}
		break;
	}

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
	Quiet = 0.f;
	Pause = RPGResourceTuning::EnergyPause * FMath::Min(1.f, Amount / (GetMaxMana() * RPGResourceTuning::EnergyPauseShare));
	OnManaChanged.Broadcast(Mana, GetMaxMana());
	return true;
}

void URPGStatsComponent::RestoreMana(float Amount)
{
	if (AllowsPlainBlows())
	{
		// Only a fight or a potion gives these, and either keeps them from fading for a while.
		Quiet = 0.f;
	}
	const float MaxMana = GetMaxMana();
	const float NewMana = FMath::Min(MaxMana, Mana + FMath::Max(0.f, Amount));
	if (NewMana != Mana)
	{
		Mana = NewMana;
		OnManaChanged.Broadcast(Mana, MaxMana);
	}
}

void URPGStatsComponent::SetResource(ERPGResource InResource)
{
	Resource = InResource;
	ResetResource();
}

void URPGStatsComponent::ResetResource()
{
	Quiet = 0.f;
	Pause = 0.f;
	Mana = AllowsPlainBlows() ? 0.f : GetMaxMana();
	OnManaChanged.Broadcast(Mana, GetMaxMana());
}

void URPGStatsComponent::BuildResource(float Amount)
{
	if (AllowsPlainBlows())
	{
		RestoreMana(Amount);
	}
}

void URPGStatsComponent::Gain(ERPGResourceGain From, float Share)
{
	using namespace RPGResourceTuning;

	const UWorld* World = GetWorld();
	if (!AllowsPlainBlows() || !World)
	{
		return;
	}
	const bool bFury = Resource == ERPGResource::Fury;
	const float Whole = FMath::Max(0.f, GetStat(ERPGStat::ManaRegen));
	switch (From)
	{
	case ERPGResourceGain::Blow:
	{
		const float Blow = Whole * (bFury ? FuryPerBlow : ResolvePerBlow);
		const double Now = World->GetTimeSeconds();
		if (Now - LastBlow >= BlowInterval)
		{
			LastBlow = Now;
			ExtraHits = MaxExtraHits;
			BuildResource(Blow);
		}
		else if (ExtraHits > 0)
		{
			--ExtraHits;
			BuildResource(Blow * ExtraHitShare);
		}
		break;
	}
	case ERPGResourceGain::Wound:
		if (bFury)
		{
			BuildResource(GetMaxMana() * FMath::Clamp(Share * FuryPerWound, MinWoundFury, MaxWoundFury));
		}
		break;
	case ERPGResourceGain::Block:
	case ERPGResourceGain::Parry:
		if (!bFury)
		{
			BuildResource(Whole * (From == ERPGResourceGain::Parry ? ResolvePerParry : ResolvePerBlock));
		}
		break;
	}
}
