#include "Gore/RPGGoreSubsystem.h"

#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "Gore/RPGGoreField.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

namespace RPGGore
{
	static TAutoConsoleVariable<int32> CVarGore(
		TEXT("rpg.Gore"), 2,
		TEXT("0: none, 1: blood, 2: extreme (dismemberment on every kill)"));

	/** A killing hit at least this large, relative to the victim's maximum health, tears it apart at level 1. */
	constexpr float OverkillFraction = 0.4f;

	/** The blow that is landing now. */
	FRPGBlowLook GetBlow(const UObject* WorldContext)
	{
		const ARPGFXField* Effects = ARPGFXField::Get(WorldContext);
		return Effects ? Effects->Blow : FRPGBlowLook();
	}

	/** Beasts have no arms and no human skull to lose. */
	bool IsHuman(FName EnemyId)
	{
		static const FName Beasts[] = { TEXT("CrowSwarm"), TEXT("Broodling"), TEXT("BroodEgg"), TEXT("CarrionHound") };
		return !MakeArrayView(Beasts).Contains(EnemyId);
	}

	FVector HitDirection(const AActor* Victim, const FRPGDamageInfo& Info)
	{
		const FRPGBlowLook Blow = GetBlow(Victim);
		if (Blow.Kind != ERPGBlowKind::None && !Blow.Way.IsNearlyZero())
		{
			return Blow.Way;
		}
		if (!Info.Knockback.IsNearlyZero())
		{
			return Info.Knockback.GetSafeNormal2D();
		}
		if (const AActor* Attacker = Info.Instigator.Get(); Attacker && Victim)
		{
			return (Victim->GetActorLocation() - Attacker->GetActorLocation()).GetSafeNormal2D();
		}
		return FVector::ZeroVector;
	}
}

bool URPGGoreSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void URPGGoreSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->OnDamageDealt.AddUObject(this, &URPGGoreSubsystem::HandleDamage);
		Events->OnEnemyKilled.AddUObject(this, &URPGGoreSubsystem::HandleKill);
		Events->OnZoneEntered.AddUObject(this, &URPGGoreSubsystem::HandleZoneEntered);
		Events->OnHitStop.AddWeakLambda(this, [this](float Seconds)
		{
			if (Field)
			{
				Field->HitStop(Seconds);
			}
		});
	}
}

void URPGGoreSubsystem::Deinitialize()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnZoneEntered.RemoveAll(this);
		Events->OnHitStop.RemoveAll(this);
	}
	Super::Deinitialize();
}

void URPGGoreSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	Field = InWorld.SpawnActor<ARPGGoreField>();
}

void URPGGoreSubsystem::HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	const int32 Level = RPGGore::CVarGore.GetValueOnGameThread();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	// There is no blood in straw.
	if (Level <= 0 || !Field || !Health || Victim->ActorHasTag(TEXT("Straw")))
	{
		return;
	}

	const FVector Location = Info.HitLocation.IsZero() ? Victim->GetActorLocation() : Info.HitLocation;
	const FVector Direction = RPGGore::HitDirection(Victim, Info);
	const float Severity = FMath::Clamp(Applied / FMath::Max(1.f, Health->GetMaxHealth()), 0.02f, 1.f);

	Field->Spray(Location, Direction, FMath::CeilToInt((6.f + 40.f * Severity) * Level * (Info.bCritical ? 1.5f : 1.f) * (0.8f + 0.25f * static_cast<int32>(RPGGore::GetBlow(Victim).Weight))), 1.f + Severity);
	if (Info.bCritical)
	{
		Field->HitStop(0.035f);
	}
	if (Level >= 2 && (Info.bCritical || Severity > 0.25f))
	{
		Field->ThrowChunks(Location, Direction, 2, ERPGGoreChunk::Meat, 0.6f);
	}
}

void URPGGoreSubsystem::HandleKill(const FRPGEnemyKilledEvent& Event)
{
	const int32 Level = RPGGore::CVarGore.GetValueOnGameThread();
	if (Level <= 0 || !Field)
	{
		return;
	}

	AActor* Enemy = Event.Enemy.Get();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Enemy);
	const float MaxHealth = Health ? Health->GetMaxHealth() : 1.f;
	const FVector Direction = RPGGore::HitDirection(Enemy, Event.KillingBlow);

	const bool bExecution = Event.KillingBlow.bExecution;
	if (bExecution && Level >= 2)
	{
		// The goriest death there is, whatever else happens to the body: a fountain that lasts, everything that was inside, and a moment to look at it.
		const FVector Chest = Event.Location + FVector(0.f, 0.f, 95.f);
		Field->AddFountain(Chest, FVector::UpVector, 3.2f);
		Field->AddFountain(Chest, Direction, 2.4f);
		Field->Spray(Chest, Direction, 46, 1150.f);
		Field->Spray(Chest, -Direction, 22, 700.f);
		Field->ThrowChunks(Chest, Direction, 6, ERPGGoreChunk::Meat, 820.f);
		Field->ThrowChunks(Chest, Direction, 4, ERPGGoreChunk::Guts, 620.f, 1.2f);
		Field->ThrowChunks(Chest, FVector::UpVector, 3, ERPGGoreChunk::Ribs, 760.f);
		Field->AddPool(Event.Location, 260.f);
		Field->AddPool(Event.Location + Direction * 150.f, 170.f);
		Field->HitStop(0.14f);
		Field->SlowDown(0.5f, 0.3f);
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s is executed"), *Event.EnemyId.ToString());
	}
	const bool bTearApart = Level >= 2 || Event.bBoss || bExecution || Event.KillingBlow.bCritical
		|| Event.KillingBlow.Amount >= MaxHealth * RPGGore::OverkillFraction;
	if (bTearApart && Enemy && Finish(Event, *Enemy, Direction))
	{
		Field->AddPool(Event.Location, 150.f);
		Field->HitStop(0.09f);
		return;
	}
	if (bTearApart)
	{
		if (Enemy)
		{
			// The corpse actor stays alive for its own cleanup. Only its body disappears.
			Enemy->SetActorHiddenInGame(true);
		}
		const bool bHuman = RPGGore::IsHuman(Event.EnemyId);
		Field->Dismember(Event.Location, Direction, Event.KillingBlow.Element, Event.bBoss ? 3.f : bHuman ? 1.f : 0.55f, bHuman);
	}
	else
	{
		Field->AddFountain(Event.Location + FVector(0.f, 0.f, 60.f), Direction, 2.f);
	}
	Field->AddPool(Event.Location, Event.bBoss ? 420.f : 130.f);
	Field->HitStop(Event.bBoss ? 0.25f : 0.05f);
}

bool URPGGoreSubsystem::Finish(const FRPGEnemyKilledEvent& Event, AActor& Enemy, const FVector& Direction)
{
	ERPGBlowDeath Death = RPGGore::GetBlow(this).Death;
	if (Death == ERPGBlowDeath::None && Event.KillingBlow.bExecution)
	{
		Death = FMath::RandBool() ? ERPGBlowDeath::Head : ERPGBlowDeath::Halves;
	}
	// Bosses and those with a name over their health die in ways of their own.
	const IRPGCampMember* Member = Cast<IRPGCampMember>(&Enemy);
	if (Death == ERPGBlowDeath::None || Event.bBoss || !RPGGore::IsHuman(Event.EnemyId) || (Member && !Member->GetTitle().IsEmpty()))
	{
		return false;
	}
	const TCHAR* What = TEXT("is crushed");
	bool bDone = false;
	switch (Death)
	{
	case ERPGBlowDeath::Halves:
		What = TEXT("is cut in two");
		bDone = Field->CutInTwo(Enemy, Direction);
		break;
	case ERPGBlowDeath::Head:
		What = TEXT("loses its head");
		bDone = Field->Behead(Enemy, Direction);
		break;
	default:
		bDone = Field->Crush(Enemy, Direction);
		break;
	}
	if (bDone)
	{
		// What is left stays where the blow met it, instead of being thrown like a whole corpse. The body still moves by itself.
		Enemy.SetActorTickEnabled(false);
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s %s"), *Event.EnemyId.ToString(), What);
	}
	return bDone;
}

void URPGGoreSubsystem::HandleZoneEntered(FName ZoneId)
{
	if (Field)
	{
		Field->Clear();
	}
}
