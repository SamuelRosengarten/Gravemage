#include "Player/RPGClassComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

/** What the nodes of the tree do that change how one plays. Those of blows are in RPGWandBeltComponent.cpp, of the roll in RPGMageCharacter.cpp. */
namespace RPGPerkTuning
{
	constexpr float ThiefStamina = 6.f;
	constexpr float FinisherStamina = 26.f;
	constexpr int32 FinisherBlow = 3;
	constexpr float HeadsmanStamina = 45.f;
	constexpr float HeadsmanLife = 0.15f;
	constexpr float LastStandSeconds = 1.5f;
	/** Hits closer together than this belong to one blow. */
	constexpr double OneBlow = 0.12;

	// docs/POWER.md, rule 6
	constexpr float MostStolen = 0.03f;
	constexpr float MostStolenPerSecond = 0.02f;
}

URPGClassComponent::URPGClassComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
	ClassId = RPGClasses::GetDefaultClass();
}

void URPGClassComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnLevelUp.AddUObject(this, &URPGClassComponent::HandleLevelUp);
		Events->OnEnemyKilled.AddUObject(this, &URPGClassComponent::HandleEnemyKilled);
		Events->OnDamageDealt.AddUObject(this, &URPGClassComponent::HandleDamageDealt);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDeathsDoor.BindUObject(this, &URPGClassComponent::HandleDeathsDoor);
	}
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->OnRested.AddWeakLambda(this, [this]() { bStood = false; });
	}
}

void URPGClassComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnLevelUp.RemoveAll(this);
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnDamageDealt.RemoveAll(this);
	}
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------------------------------------------------
// The tree

const FRPGUpgradeRow* URPGClassComponent::FindOwnRow(FName UpgradeId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGUpgradeRow* Row = Data ? Data->FindUpgrade(UpgradeId) : nullptr;
	return Row && Row->ClassId == ClassId ? Row : nullptr;
}

int32 URPGClassComponent::GetEarnedPoints() const
{
	int32 Level = 1;
	for (UActorComponent* Component : GetOwner()->GetComponents())
	{
		if (const IRPGProgressSource* Progress = Cast<IRPGProgressSource>(Component))
		{
			Level = Progress->GetProgress().Level;
			break;
		}
	}
	return Level - 1 + Bosses.Num() + Shrines;
}

void URPGClassComponent::SetShrines(int32 Count)
{
	if (Shrines != Count)
	{
		Shrines = Count;
		UpgradesChanged.Broadcast();
	}
}

int32 URPGClassComponent::GetUpgradePoints() const
{
	// Below zero only after BuyEverything.
	return FMath::Max(0, GetEarnedPoints() - Owned.Num());
}

bool URPGClassComponent::OwnsUpgrade(FName UpgradeId) const
{
	if (Owned.Contains(UpgradeId))
	{
		return true;
	}
	const FRPGUpgradeRow* Row = FindOwnRow(UpgradeId);
	return Row && Row->Kind == ERPGUpgradeKind::Start;
}

bool URPGClassComponent::IsReached(const FRPGUpgradeRow& Row) const
{
	if (Row.Links.ContainsByPredicate([this](const FName& Link) { return OwnsUpgrade(Link); }))
	{
		return true;
	}
	// Links count in both directions, and only one end has to name the other.
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName& Id : Data->GetUpgradeIds())
	{
		const FRPGUpgradeRow* Other = FindOwnRow(Id);
		if (Other && Other->Links.Contains(Row.Id) && OwnsUpgrade(Id))
		{
			return true;
		}
	}
	return false;
}

bool URPGClassComponent::CanBuyUpgrade(FName UpgradeId) const
{
	const FRPGUpgradeRow* Row = FindOwnRow(UpgradeId);
	return Row && !OwnsUpgrade(UpgradeId) && GetUpgradePoints() > 0 && IsReached(*Row);
}

bool URPGClassComponent::BuyUpgrade(FName UpgradeId)
{
	if (!CanBuyUpgrade(UpgradeId))
	{
		return false;
	}
	Owned.Add(UpgradeId);
	ApplyStats();
	UpgradesChanged.Broadcast();
	return true;
}

void URPGClassComponent::ResetUpgrades()
{
	Owned.Reset();
	ApplyStats();
	UpgradesChanged.Broadcast();
}

void URPGClassComponent::BuyEverything()
{
	Owned.Reset();
	if (const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this))
	{
		for (const FName& Id : Data->GetUpgradeIds())
		{
			if (FindOwnRow(Id) && !OwnsUpgrade(Id))
			{
				Owned.Add(Id);
			}
		}
	}
	ApplyStats();
	UpgradesChanged.Broadcast();
}

void URPGClassComponent::Restore(FName InClassId, const TArray<FName>& SavedUpgrades, const TArray<FName>& SavedBosses)
{
	ClassId = InClassId;
	Bosses.Reset();
	for (const FName& Boss : SavedBosses)
	{
		Bosses.AddUnique(Boss);
	}

	// Bought once more, in any order that the tree allows. A save lists them in the order in which they were bought, but the tree
	// may have changed since then.
	Owned.Reset();
	TArray<FName> Waiting = SavedUpgrades;
	bool bFoundOne = true;
	while (bFoundOne)
	{
		bFoundOne = false;
		for (int32 Index = 0; Index < Waiting.Num(); ++Index)
		{
			if (CanBuyUpgrade(Waiting[Index]))
			{
				Owned.Add(Waiting[Index]);
				Waiting.RemoveAt(Index--);
				bFoundOne = true;
			}
		}
	}
	if (Waiting.Num() > 0)
	{
		UE_LOG(LogRPG, Log, TEXT("%d upgrades of the save fit nowhere and gave their points back"), Waiting.Num());
	}
	ApplyStats();
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->SetResource(RPGClasses::GetResource(GetOwner()));
	}
	OnClassChanged.Broadcast();
	UpgradesChanged.Broadcast();
}

void URPGClassComponent::ApplyStats()
{
	URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	if (!Stats)
	{
		return;
	}
	const FRPGClassRow* Class = RPGClasses::FindRow(GetOwner());
	Stats->SetModifiers(TEXT("Class"), Class ? Class->Stats : TMap<ERPGStat, float>());

	TSet<ERPGPerk> Perks;
	TMap<ERPGStat, float> Total;
	ArtNumbers.Reset();
	for (const FName& Id : Owned)
	{
		if (const FRPGUpgradeRow* Row = FindOwnRow(Id))
		{
			if (Row->Perk != ERPGPerk::None)
			{
				Perks.Add(Row->Perk);
			}
			for (const TPair<ERPGStat, float>& Stat : Row->Stats)
			{
				Total.FindOrAdd(Stat.Key, 0.f) += Stat.Value;
			}
			for (const TPair<FName, float>& Number : Row->Art)
			{
				ArtNumbers.FindOrAdd(Number.Key, 0.f) += Number.Value;
			}
		}
	}
	// First, because whoever hears of the modifiers may ask for them.
	Stats->SetPerks(Perks);
	Stats->SetModifiers(TEXT("Upgrades"), Total);
}

// ---------------------------------------------------------------------------------------------------------------------
// Events

void URPGClassComponent::HandleLevelUp(int32 NewLevel)
{
	// There is a new point to spend.
	UpgradesChanged.Broadcast();
}

void URPGClassComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	if (!Event.bBoss || Bosses.Contains(Event.EnemyId))
	{
		return;
	}
	Bosses.Add(Event.EnemyId);
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGClass", "BossPoint", "Its first death teaches you something: one more upgrade point"));
	}
	OpenArtPaths();
	UpgradesChanged.Broadcast();
}

// ---------------------------------------------------------------------------------------------------------------------
// The art

void URPGClassComponent::RestoreArt(FName PathId, bool bOpen)
{
	ArtPath = PathId;
	// Old saves know the bosses, but not the paths.
	bArtPathsOpen = bOpen || Bosses.Num() > 0;
}

void URPGClassComponent::SetArtPath(FName PathId)
{
	if (ArtPath != PathId)
	{
		ArtPath = PathId;
		// Progression saves when it hears this.
		UpgradesChanged.Broadcast();
	}
}

void URPGClassComponent::OpenArtPaths()
{
	if (bArtPathsOpen)
	{
		return;
	}
	bArtPathsOpen = true;
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGClass", "PathsOpen", "Three paths open for your art. Choose one at a watchfire"));
	}
	UpgradesChanged.Broadcast();
}

float URPGClassComponent::StealLife(float Applied, float Share)
{
	using namespace RPGPerkTuning;

	URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	if (!Health || !Health->IsAlive() || Applied <= 0.f || Share <= 0.f)
	{
		return 0.f;
	}
	// A vessel that holds what may be stolen in one second, and fills up again in one.
	const double Now = GetWorld()->GetTimeSeconds();
	Thirst = FMath::Min(MostStolenPerSecond, Thirst + MostStolenPerSecond * static_cast<float>(FMath::Max(0.0, Now - ThirstAt)));
	ThirstAt = Now;
	const float Most = Thirst * Health->GetMaxHealth();
	const float Stolen = FMath::Min(Applied * FMath::Min(Share, MostStolen), Most);
	if (Stolen <= 0.f)
	{
		return 0.f;
	}
	Thirst -= Stolen / Health->GetMaxHealth();
	Health->Heal(Stolen);
	return Stolen;
}

float URPGClassComponent::StealLife(AActor* Thief, float Applied, float Share)
{
	URPGClassComponent* Class = Thief ? Thief->FindComponentByClass<URPGClassComponent>() : nullptr;
	return Class ? Class->StealLife(Applied, Share) : 0.f;
}

void URPGClassComponent::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	URPGStatsComponent* Pool = URPGStatsComponent::Find(GetOwner());
	if (Victim == GetOwner() && Info.SourceTeam == ERPGTeam::Enemy && Pool)
	{
		const URPGHealthComponent* Own = URPGHealthComponent::Find(Victim);
		Pool->Gain(ERPGResourceGain::Wound, Own ? Applied / FMath::Max(1.f, Own->GetMaxHealth()) : 0.f);
	}
	if (Victim == GetOwner() || Info.SourceTeam != ERPGTeam::Player || Info.Instigator != GetOwner())
	{
		return;
	}
	RewardBlow(Info);
	// Only blows push. Wounds that burn or bleed and clouds do not.
	if (Pool && !Info.Knockback.IsNearlyZero())
	{
		Pool->Gain(ERPGResourceGain::Blow);
	}
	// Whatever dealt it: a blow, a wound that still bleeds, or a leap of lightning.
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	const float Share = Stats ? Stats->GetStat(ERPGStat::LifeSteal) : 0.f;
	const URPGHealthComponent* VictimHealth = URPGHealthComponent::Find(Victim);
	if (Share > 0.f && VictimHealth)
	{
		// Nobody has more blood in them than their life.
		StealLife(FMath::Min(Applied, VictimHealth->GetMaxHealth()), Share);
	}
}

void URPGClassComponent::RewardBlow(const FRPGDamageInfo& Info)
{
	using namespace RPGPerkTuning;

	URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	// Posture is what only real blows wear down.
	if (!Stats || !Health || Info.Posture <= 0.f)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Info.Blow > 0 && Now >= NextThief && Stats->HasPerk(ERPGPerk::StaminaThief))
	{
		NextThief = Now + OneBlow;
		Stats->RestoreStamina(ThiefStamina);
	}
	if (Info.Blow == FinisherBlow && Now >= NextBreath && Stats->HasPerk(ERPGPerk::FinishersBreath))
	{
		NextBreath = Now + 3.0 * OneBlow;
		Stats->RestoreStamina(FinisherStamina);
	}
	if (Info.bExecution && Stats->HasPerk(ERPGPerk::Headsman))
	{
		Stats->RestoreStamina(HeadsmanStamina);
		Health->Heal(Health->GetMaxHealth() * HeadsmanLife);
	}
}

bool URPGClassComponent::HandleDeathsDoor(const FRPGDamageInfo& Info)
{
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner());
	if (bStood || !Player || !Stats || !Stats->HasPerk(ERPGPerk::LastStand))
	{
		return false;
	}
	bStood = true;
	Player->Protect(RPGPerkTuning::LastStandSeconds);
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGClass", "LastStand", "Not yet."));
	}
	UE_LOG(LogRPG, Log, TEXT("Perk: the last stand, against %s"), *Info.SourceId.ToString());
	return true;
}
