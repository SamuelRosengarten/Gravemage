#include "Player/RPGClassComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "GameFramework/Actor.h"
#include "RPG.h"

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

	TMap<ERPGStat, float> Total;
	for (const FName& Id : Owned)
	{
		if (const FRPGUpgradeRow* Row = FindOwnRow(Id))
		{
			for (const TPair<ERPGStat, float>& Stat : Row->Stats)
			{
				Total.FindOrAdd(Stat.Key, 0.f) += Stat.Value;
			}
		}
	}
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
	UpgradesChanged.Broadcast();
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
	// Only blows push. Wounds that burn or bleed and clouds do not.
	if (Pool && !Info.Knockback.IsNearlyZero())
	{
		Pool->Gain(ERPGResourceGain::Blow);
	}
	// Whatever dealt it: a blow, a wound that still bleeds, or a leap of lightning.
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	const float Share = Stats ? Stats->GetStat(ERPGStat::LifeSteal) : 0.f;
	const URPGHealthComponent* VictimHealth = URPGHealthComponent::Find(Victim);
	URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	if (Share > 0.f && VictimHealth && Health)
	{
		// Nobody has more blood in them than their life.
		Health->Heal(FMath::Min(Applied, VictimHealth->GetMaxHealth()) * Share);
	}
}
