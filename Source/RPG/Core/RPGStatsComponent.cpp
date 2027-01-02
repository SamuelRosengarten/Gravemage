#include "Core/RPGStatsComponent.h"

#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"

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

/** What a blow costs is in Content/Data/Combos.json, a roll in RPGMageCharacter.cpp, a block in RPGMeleeComponent.cpp. */
namespace RPGStaminaTuning
{
	constexpr float MostStamina = 100.f;
	constexpr float StaminaPerSecond = 45.f;
	/** Nothing comes back for this long after it was last used. */
	constexpr float StaminaPause = 0.6f;
	constexpr float LongBreathPause = 0.25f;
	/** Who used up everything waits until so much is back, and it comes more slowly. */
	constexpr float ExhaustedUntil = 25.f;
	constexpr float ExhaustedShare = 0.6f;
	constexpr float GuardingShare = 0.35f;
	/** Cornered: below this share of life. */
	constexpr float CorneredLife = 0.35f;
	constexpr float CorneredShare = 2.f;
	/** Blood price: share of all life for each point of stamina that is not there. */
	constexpr float LifePerStamina = 0.002f;

	/** A measurement of weapons must not measure the breath of whoever swings them. */
	static bool IsMeasuring()
	{
		static const IConsoleVariable* const Steady = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.Steady"));
		return Steady && Steady->GetInt() > 0;
	}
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
	TickStamina(DeltaTime);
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
	Stamina = FMath::Min(Stamina, GetMaxStamina());
	OnStatsChanged.Broadcast();
	OnManaChanged.Broadcast(Mana, GetMaxMana());
}

float URPGStatsComponent::GetMaxStamina() const
{
	return FMath::Max(10.f, RPGStaminaTuning::MostStamina * (1.f + GetStat(ERPGStat::MaxStamina)));
}

bool URPGStatsComponent::IsCornered() const
{
	const URPGHealthComponent* Health = HasPerk(ERPGPerk::Cornered) ? URPGHealthComponent::Find(GetOwner()) : nullptr;
	return Health && Health->IsAlive() && Health->GetHealthFraction() < RPGStaminaTuning::CorneredLife;
}

void URPGStatsComponent::TickStamina(float DeltaTime)
{
	using namespace RPGStaminaTuning;

	Breath += DeltaTime;
	if (Stamina >= GetMaxStamina() || Breath < (HasPerk(ERPGPerk::LongBreath) ? LongBreathPause : StaminaPause))
	{
		return;
	}
	const float Share = (bExhausted ? ExhaustedShare : 1.f) * (bGuarding ? GuardingShare : 1.f) * (IsCornered() ? CorneredShare : 1.f);
	RestoreStamina(StaminaPerSecond * FMath::Max(0.1f, 1.f + GetStat(ERPGStat::StaminaRegen)) * Share * DeltaTime);
}

bool URPGStatsComponent::CanSpendStamina(float Amount) const
{
	return Amount <= 0.f || (!bExhausted && Stamina > 0.f) || RPGStaminaTuning::IsMeasuring();
}

bool URPGStatsComponent::TrySpendStamina(float Amount, bool bPressed)
{
	if (CanSpendStamina(Amount))
	{
		DrainStamina(Amount);
		return true;
	}
	URPGHealthComponent* Health = bPressed && HasPerk(ERPGPerk::BloodPrice) ? URPGHealthComponent::Find(GetOwner()) : nullptr;
	const float Price = Health ? Health->GetMaxHealth() * RPGStaminaTuning::LifePerStamina * Amount : 0.f;
	if (Health && Health->GetHealth() > Price + 1.f)
	{
		FRPGDamageInfo Wound;
		Wound.Amount = Price;
		Wound.SourceTeam = ERPGTeam::Neutral;
		Wound.SourceId = TEXT("BloodPrice");
		Wound.HitLocation = GetOwner()->GetActorLocation();
		Wound.Instigator = GetOwner();
		Health->ApplyDamage(Wound);
		return Health->IsAlive();
	}
	if (bPressed)
	{
		RefuseStamina();
	}
	return false;
}

bool URPGStatsComponent::DrainStamina(float Amount)
{
	if (Amount <= 0.f || RPGStaminaTuning::IsMeasuring())
	{
		return true;
	}
	const bool bEnough = Stamina >= Amount;
	Stamina = FMath::Max(0.f, Stamina - Amount);
	bExhausted |= Stamina <= 0.f;
	Breath = 0.f;
	return bEnough;
}

void URPGStatsComponent::RestoreStamina(float Amount)
{
	Stamina = FMath::Min(GetMaxStamina(), Stamina + FMath::Max(0.f, Amount));
	bExhausted = bExhausted && Stamina < RPGStaminaTuning::ExhaustedUntil;
}

void URPGStatsComponent::RefuseStamina()
{
	StaminaRefusedAt = GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
	OnStaminaRefused.Broadcast();
}

FRPGBodyView URPGStatsComponent::GetBodyView() const
{
	FRPGBodyView View;
	View.Stamina = GetStaminaShare();
	View.bExhausted = bExhausted;
	View.RefusedAt = StaminaRefusedAt;
	if (const URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		View.Posture = Health->GetPostureShare();
		View.bBroken = Health->IsBroken();
	}
	return View;
}

void URPGStatsComponent::Rest()
{
	Stamina = GetMaxStamina();
	bExhausted = false;
	OnRested.Broadcast();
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
