#include "Magic/RPGMarkComponent.h"

#include "Components/SceneComponent.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGSpellFXManager.h"
#include "TimerManager.h"

namespace RPGMarkTuning
{
	constexpr float StoredShare = 0.35f;
	/** Never more than this many times its own damage. */
	constexpr float MaxStored = 5.f;
	/** The prick that puts it there. */
	constexpr float PrickDamage = 0.2f;
	constexpr float BurstDelay = 0.08f;
	constexpr float SignSize = 44.f;
	constexpr float SignHeight = 70.f;
	constexpr float PayloadDamage = 0.9f;
	constexpr int32 Echoes = 2;
	constexpr float EchoInterval = 0.35f;
	constexpr float EchoDamage = 0.5f;
}

URPGMarkComponent::URPGMarkComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGMarkComponent::Apply(AActor* Victim, const FRPGSpellCast& Spell)
{
	if (!RPGSpellCombat::IsTarget(Victim))
	{
		return;
	}
	URPGMarkComponent* Mark = Victim->FindComponentByClass<URPGMarkComponent>();
	if (!Mark || Mark->bFinished)
	{
		Mark = NewObject<URPGMarkComponent>(Victim);
		Mark->RegisterComponent();
	}
	Mark->Begin(Spell);
	// Last, because it may already be too much for the victim.
	RPGSpellCombat::Hit(Spell, Victim, Victim->GetActorLocation(), FVector::ZeroVector, RPGMarkTuning::PrickDamage);
}

void URPGMarkComponent::Begin(const FRPGSpellCast& InSpell)
{
	Spell = InSpell;
	ExpireTime = GetWorld()->GetTimeSeconds() + FMath::Max(0.5f, Spell.Row.Duration);
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (!Sign)
	{
		URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
		Health->OnDamaged.AddUObject(this, &URPGMarkComponent::HandleDamaged);
		Health->OnDeath.AddUObject(this, &URPGMarkComponent::HandleDeath);

		Sign = NewObject<USceneComponent>(GetOwner());
		Sign->SetMobility(EComponentMobility::Movable);
		Sign->SetupAttachment(GetOwner()->GetRootComponent());
		Sign->SetRelativeLocation(FVector(0.f, 0.f, GetOwner()->GetSimpleCollisionHalfHeight() + RPGMarkTuning::SignHeight));
		Sign->RegisterComponent();
		if (FX)
		{
			FX->AttachProjectile(Sign, Spell.Look, RPGMarkTuning::SignSize, ERPGFXBody::Skull);
			FX->AttachLight(Sign, Spell.Look.LightColor(), 60.f, 500.f);
		}
	}
	if (FX)
	{
		FX->Implosion(GetOwner()->GetActorLocation(), 150.f, Spell.Look.LightColor(), 10, 0.22f);
	}
}

void URPGMarkComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDamaged.RemoveAll(this);
		Health->OnDeath.RemoveAll(this);
	}
	if (Sign)
	{
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Detach(Sign);
			FX->ReleaseLight(Sign);
		}
		Sign->DestroyComponent();
		Sign = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

void URPGMarkComponent::HandleDamaged(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Player)
	{
		Stored = FMath::Min(Stored + Applied * RPGMarkTuning::StoredShare, Spell.Row.Damage * Spell.SpellPower * RPGMarkTuning::MaxStored);
	}
}

void URPGMarkComponent::HandleDeath(const FRPGDamageInfo& Info)
{
	Finish();
}

void URPGMarkComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (GetWorld()->GetTimeSeconds() >= ExpireTime)
	{
		Finish();
	}
}

void URPGMarkComponent::Finish()
{
	if (bFinished)
	{
		return;
	}
	bFinished = true;
	const TWeakObjectPtr<UWorld> WeakWorld(GetWorld());
	const FVector Location = GetOwner()->GetActorLocation();
	FTimerHandle Handle;
	GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakWorld, Cast = Spell, Remembered = Stored, Location]()
	{
		if (UWorld* World = WeakWorld.Get())
		{
			Burst(Cast, World, Location, Remembered);
		}
	}), RPGMarkTuning::BurstDelay, false);
	DestroyComponent();
}

void URPGMarkComponent::Burst(const FRPGSpellCast& Spell, UWorld* World, const FVector& Location, float Stored)
{
	const auto Explode = [Location](const FRPGSpellCast& Blast, UWorld* Where, float Remembered, float Scale)
	{
		RPGSpellCombat::RememberLook(Blast, Where);
		RPGSpellCombat::ShowBlast(Blast, Where, Location, Blast.Row.Radius, 1.25f);
		FRPGSpellCast Full = Blast;
		Full.Row.Damage += Remembered / FMath::Max(0.01f, Blast.SpellPower);
		if (RPGSpellCombat::HitArea(Full, Where, Location, Blast.Row.Radius, FVector::UpVector, nullptr, Scale) > 0)
		{
			RPGMeleeCombat::HitStop(Where, 0.05f);
		}
		RPGMeleeCombat::ReleasePayloads(Blast, Where, Location, FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector(), RPGMarkTuning::PayloadDamage * Scale, nullptr);
	};
	Explode(Spell, World, Stored, 1.f);

	const TWeakObjectPtr<UWorld> WeakWorld(World);
	for (int32 Index = 1; Spell.Row.Twist == ERPGSpellTwist::Echo && Index <= RPGMarkTuning::Echoes; ++Index)
	{
		FTimerHandle Handle;
		World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakWorld, Spell, Explode]()
		{
			if (UWorld* Living = WeakWorld.Get())
			{
				Explode(Spell, Living, 0.f, RPGMarkTuning::EchoDamage);
			}
		}), RPGMarkTuning::EchoInterval * Index, false);
	}
}
