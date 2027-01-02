#include "Magic/RPGSpellShelter.h"

#include "Components/SceneComponent.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"

namespace RPGShelterTuning
{
	constexpr float PuffInterval = 0.14f;
	constexpr float RingInterval = 0.9f;
	constexpr float ShotReach = 850.f;
	constexpr float ShotDamage = 0.65f;
	constexpr float LashDamage = 0.55f;
	constexpr float EndDamage = 1.1f;
	constexpr float MissInterval = 0.2f;
}

ARPGSpellShelter::ARPGSpellShelter()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

ARPGSpellShelter* ARPGSpellShelter::Open(UWorld* World, const FRPGSpellCast& InSpell, const FVector& Location, bool bSecondary)
{
	if (!World)
	{
		return nullptr;
	}
	TArray<ARPGSpellShelter*> Old;
	for (TActorIterator<ARPGSpellShelter> It(World); It; ++It)
	{
		if (!It->bFinished && It->bLoose == bSecondary)
		{
			Old.Add(*It);
		}
	}
	for (ARPGSpellShelter* Shelter : Old)
	{
		// Quietly. What it holds is only let go when it has stood its time.
		Shelter->bFinished = true;
		Shelter->Destroy();
	}

	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGSpellShelter* Shelter = World->SpawnActor<ARPGSpellShelter>(RPGTerrain::Drop(World, FVector(Location.X, Location.Y, 0.0)), FRotator::ZeroRotator, Parameters);
	if (Shelter)
	{
		Shelter->bLoose = bSecondary;
		// Tells the sound which weapon it came from.
		Shelter->Tags.Add(InSpell.Row.Id);
		Shelter->Begin(InSpell);
	}
	return Shelter;
}

void ARPGSpellShelter::Begin(const FRPGSpellCast& InSpell)
{
	Spell = InSpell;
	NextPayload.Init(0.4f, Spell.GetPayloadCount());
	AActor* Caster = Spell.Caster.Get();
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(Caster))
	{
		Health->OnFilterDamage.AddUObject(this, &ARPGSpellShelter::HandleFilter);
	}

	const FVector Ground = GetActorLocation();
	if (Spell.Row.Body == ERPGSpellBody::Banner)
	{
		RPGWeaponModel::AddBanner(*this, *RootComponent, Spell.Look.LightColor());
	}
	else
	{
		RPGMeleeFX::SmokePuff(GetWorld(), Ground, Spell.Row.Radius, Spell.Look, 9);
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		FX->Shockwave(Ground + FVector(0.f, 0.f, 10.f), Spell.Row.Radius, Spell.Look.LightColor(), 34.f, 0.35f);
		FX->AttachLight(RootComponent, Spell.Look.LightColor(), IsSmoke() ? 40.f : 130.f, Spell.Row.Radius * 2.5f);
		FX->Shake(0.35f);
	}
	if (IsSmoke())
	{
		if (URPGMeleeComponent* Melee = Caster ? Caster->FindComponentByClass<URPGMeleeComponent>() : nullptr)
		{
			Melee->GrantAmbush(Spell.Row.Duration + 1.f);
		}
	}
}

void ARPGSpellShelter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(Spell.Caster.Get()))
	{
		Health->OnFilterDamage.RemoveAll(this);
	}
	Super::EndPlay(EndPlayReason);
}

bool ARPGSpellShelter::IsInside(const AActor* Actor) const
{
	return Actor && FVector::DistSquared2D(Actor->GetActorLocation(), GetActorLocation()) < FMath::Square(static_cast<double>(Spell.Row.Radius));
}

void ARPGSpellShelter::HandleFilter(const FRPGDamageInfo& Info, float& Amount)
{
	const AActor* Caster = Spell.Caster.Get();
	if (bFinished || Amount <= 0.f || Info.SourceTeam != ERPGTeam::Enemy || !IsInside(Caster))
	{
		return;
	}
	Amount *= 1.f - FMath::Clamp(Spell.Row.Ward, 0.f, 1.f);
	if (Amount <= 0.f && Age >= NextMiss)
	{
		NextMiss = Age + RPGShelterTuning::MissInterval;
		RPGMeleeFX::SmokePuff(GetWorld(), Caster->GetActorLocation(), 90.f, Spell.Look, 2);
	}
}

void ARPGSpellShelter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished)
	{
		return;
	}
	Age += DeltaSeconds;
	if (Age >= Spell.Row.Duration)
	{
		Finish();
		return;
	}

	if (Age >= NextTick)
	{
		NextTick = Age + FMath::Max(0.1f, Spell.Row.TickInterval);
		if (Spell.Row.Damage > 0.f)
		{
			RPGSpellCombat::HitArea(Spell, GetWorld(), GetActorLocation(), Spell.Row.Radius, FVector::ForwardVector, nullptr, 1.f, 0.f);
		}
	}
	TickPayloads();

	if (Age >= NextPuff)
	{
		if (Spell.Row.Body != ERPGSpellBody::Banner)
		{
			NextPuff = Age + RPGShelterTuning::PuffInterval;
			RPGMeleeFX::SmokePuff(GetWorld(), GetActorLocation(), Spell.Row.Radius, Spell.Look, 2);
		}
		else if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			// Shows how far it reaches.
			NextPuff = Age + RPGShelterTuning::RingInterval;
			FX->Telegraph(GetActorLocation(), Spell.Row.Radius, Spell.Row.Color, RPGShelterTuning::RingInterval);
		}
	}
}

void ARPGSpellShelter::TickPayloads()
{
	for (int32 Index = 0; Index < NextPayload.Num(); ++Index)
	{
		if (Age < NextPayload[Index])
		{
			continue;
		}
		const FRPGSpellRow& Payload = (*Spell.Payloads)[Index];
		NextPayload[Index] = Age + FMath::Max(0.5f, RPGSpellCombat::GetPayloadInterval(Payload));
		const FVector Center = GetActorLocation() + FVector(0.f, 0.f, 70.f);
		if (RPGSpellCombat::FindTargets(GetWorld(), Center, RPGShelterTuning::ShotReach).IsEmpty())
		{
			// Saves its shots until there is someone.
			continue;
		}
		if (Payload.Shape == ERPGSpellShape::Projectile)
		{
			RPGSpellCombat::ShootPayload(Spell, Index, GetWorld(), Center, RPGShelterTuning::ShotReach, RPGShelterTuning::ShotDamage);
		}
		else if (Payload.Shape == ERPGSpellShape::Lunge || Payload.Shape == ERPGSpellShape::Swing)
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, FVector::ForwardVector, RPGShelterTuning::LashDamage);
		}
	}
}

void ARPGSpellShelter::Finish()
{
	bFinished = true;
	const FVector Center = GetActorLocation();
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		// The others were sent out while it stood.
		const ERPGSpellShape Shape = (*Spell.Payloads)[Index].Shape;
		if (Shape != ERPGSpellShape::Projectile && Shape != ERPGSpellShape::Lunge && Shape != ERPGSpellShape::Swing)
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, FVector::ForwardVector, RPGShelterTuning::EndDamage);
		}
	}
	Destroy();
}
