#include "Magic/RPGSpellShield.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGSpellFXManager.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace RPGSpellShieldTuning
{
	constexpr int32 ShardCount = 8;
	constexpr float OrbitRadius = 92.f;
	constexpr float BubbleSize = 185.f;
	/** Low, so that the mage stays readable inside. */
	constexpr float BubbleBrightness = 0.07f;
	/** The Radius of a shield row that looks like the sizes above. */
	constexpr float NormalRadius = 95.f;

	constexpr float ShotReach = 900.f;
	constexpr float ShotDamage = 0.6f;
	constexpr float RevengeInterval = 0.45f;
	constexpr float RevengeDamage = 0.7f;
	constexpr float EndDamage = 1.25f;

	constexpr float FreezeRadius = 520.f;
	constexpr float FreezeDuration = 2.f;
	constexpr float VengeanceRadius = 420.f;
	constexpr float VengeanceShare = 1.5f;
}

ARPGSpellShield::ARPGSpellShield()
{
	PrimaryActorTick.bCanEverTick = true;
	// After character movement, so the shield never trails behind.
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

ARPGSpellShield* ARPGSpellShield::Raise(AActor* InBearer, const FRPGSpellCast& InSpell, float Amount)
{
	UWorld* World = InBearer ? InBearer->GetWorld() : nullptr;
	if (!World)
	{
		return nullptr;
	}

	ARPGSpellShield* Shield = nullptr;
	TArray<ARPGSpellShield*> Replaced;
	for (TActorIterator<ARPGSpellShield> It(World); It; ++It)
	{
		if (It->Bearer.Get() != InBearer || It->bFinished)
		{
			continue;
		}
		if (It->Spell.WandId == InSpell.WandId && It->Spell.Row.Id == InSpell.Row.Id && !Shield)
		{
			Shield = *It;
		}
		else
		{
			Replaced.Add(*It);
		}
	}
	for (ARPGSpellShield* Old : Replaced)
	{
		Old->Dismiss();
	}

	if (!Shield)
	{
		FActorSpawnParameters Parameters;
		Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		Shield = World->SpawnActor<ARPGSpellShield>(InBearer->GetActorLocation(), FRotator::ZeroRotator, Parameters);
		if (!Shield)
		{
			return nullptr;
		}
		Shield->Bearer = InBearer;
		Shield->SizeScale = FMath::Clamp(InSpell.Row.Radius / RPGSpellShieldTuning::NormalRadius, 0.8f, 2.f);
		Shield->BuildVisual(InSpell);
	}
	Shield->Spell = InSpell;
	Shield->NextPayload.Init(Shield->Age + 0.3f, InSpell.GetPayloadCount());
	Shield->Absorbed = 0.f;
	Shield->Restart(Amount, InSpell.Row.Duration);
	return Shield;
}

void ARPGSpellShield::Dismiss()
{
	bFinished = true;
	Destroy();
}

void ARPGSpellShield::Restart(float Amount, float Duration)
{
	Remaining = Duration;
	HitPulse = 1.f;
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(Bearer.Get()))
	{
		Health->SetShield(Amount);
		LastAmount = Health->GetShield();
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		FX->Implosion(GetActorLocation(), 260.f, ShieldColor, 14, 0.2f);
		FX->Shockwave(GetActorLocation(), 260.f, ShieldColor, 26.f, 0.35f, 0.12f);
		FX->FlashLight(GetActorLocation(), ShieldColor, 420.f, 1000.f, 0.35f);
		FX->Shake(0.3f);
	}
}

void ARPGSpellShield::BuildVisual(const FRPGSpellCast& InSpell)
{
	ShieldColor = InSpell.Look.LightColor();
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (!FX)
	{
		return;
	}

	Bubble = FX->AddShield(this, InSpell.Look, RPGSpellShieldTuning::BubbleSize * SizeScale);
	for (int32 Index = 0; Index < RPGSpellShieldTuning::ShardCount; ++Index)
	{
		Shards.Add(FX->AddMesh(this, ERPGFXShape::Cone, ERPGFXSurface::Core, ARPGSpellFXManager::Hot(ShieldColor), FVector(15.f, 7.f, 44.f)));
	}
	FX->AttachLight(RootComponent, ShieldColor, 60.f, 600.f);
	FX->AttachNiagara(InSpell.Row.TravelFX, RootComponent);
}

void ARPGSpellShield::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished)
	{
		return;
	}

	const URPGHealthComponent* Health = URPGHealthComponent::Find(Bearer.Get());
	if (!Health)
	{
		Destroy();
		return;
	}

	Age += DeltaSeconds;
	Remaining -= DeltaSeconds;
	SetActorLocation(Bearer->GetActorLocation());

	const float Amount = Health->GetShield();
	const bool bWasHit = Amount < LastAmount - 0.01f;
	if (bWasHit)
	{
		HitPulse = 1.f;
		Absorbed += LastAmount - Amount;
	}
	LastAmount = Amount;
	HitPulse = FMath::Max(0.f, HitPulse - DeltaSeconds * 4.f);

	if (Amount <= 0.f || Remaining <= 0.f || !Health->IsAlive())
	{
		Finish(Amount <= 0.f || !Health->IsAlive());
		return;
	}
	TickPayloads(bWasHit);

	if (Bubble)
	{
		Bubble->SetRelativeScale3D(FVector(RPGSpellShieldTuning::BubbleSize * SizeScale * (1.f + 0.03f * FMath::Sin(Age * 5.f) + 0.12f * HitPulse) / 100.f));
		if (UMaterialInstanceDynamic* Material = Cast<UMaterialInstanceDynamic>(Bubble->GetMaterial(0)))
		{
			// Flickers when it is about to run out.
			const float Warning = Remaining < 1.2f ? 0.5f + 0.5f * FMath::Sin(Age * 30.f) : 1.f;
			Material->SetVectorParameterValue(TEXT("Color"),
				ARPGSpellFXManager::Bright(ShieldColor, RPGSpellShieldTuning::BubbleBrightness * Warning + 0.45f * HitPulse));
		}
	}
	for (int32 Index = 0; Index < Shards.Num(); ++Index)
	{
		const float Degrees = 360.f * Index / Shards.Num() + Age * (150.f + 300.f * HitPulse);
		const float Radians = FMath::DegreesToRadians(Degrees);
		const float Radius = RPGSpellShieldTuning::OrbitRadius * SizeScale * (1.f + 0.3f * HitPulse);
		Shards[Index]->SetRelativeLocationAndRotation(
			FVector(FMath::Cos(Radians) * Radius, FMath::Sin(Radians) * Radius, FMath::Sin(Age * 3.f + Index * 1.7f) * 22.f),
			FRotator(0.f, Degrees, 14.f));
	}
}

void ARPGSpellShield::Finish(bool bBroken)
{
	bFinished = true;
	URPGHealthComponent* Health = URPGHealthComponent::Find(Bearer.Get());
	if (Health)
	{
		Health->ClearShield();
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		FX->Sparks(GetActorLocation(), FVector::UpVector, 100.f, bBroken ? 18 : 8, bBroken ? 1300.f : 500.f, ShieldColor);
		if (bBroken)
		{
			FX->Shockwave(GetActorLocation(), 300.f, ShieldColor, 34.f, 0.3f);
			FX->FlashLight(GetActorLocation(), ShieldColor, 500.f, 1000.f, 0.25f);
			FX->Shake(0.55f);
		}
	}
	// A dead mage does not strike back.
	if (Health && Health->IsAlive())
	{
		ReleaseEndPayloads();
	}
	Destroy();
}

void ARPGSpellShield::TickPayloads(bool bWasHit)
{
	for (int32 Index = 0; Index < NextPayload.Num(); ++Index)
	{
		if (Age < NextPayload[Index])
		{
			continue;
		}
		const FRPGSpellRow& Payload = (*Spell.Payloads)[Index];
		if (Payload.Shape == ERPGSpellShape::Projectile || Payload.Shape == ERPGSpellShape::Beam)
		{
			// Saves its shots until there is someone to shoot.
			const bool bEnemyNear = RPGSpellCombat::FindTargets(GetWorld(), GetActorLocation(), RPGSpellShieldTuning::ShotReach).Num() > 0;
			NextPayload[Index] = Age + FMath::Max(0.35f, RPGSpellCombat::GetPayloadInterval(Payload));
			if (bEnemyNear)
			{
				RPGSpellCombat::ShootPayload(Spell, Index, GetWorld(), GetActorLocation(), RPGSpellShieldTuning::ShotReach, RPGSpellShieldTuning::ShotDamage);
			}
		}
		else if (Payload.Shape == ERPGSpellShape::Chain && bWasHit)
		{
			NextPayload[Index] = Age + RPGSpellShieldTuning::RevengeInterval;
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), GetActorLocation(), FVector::ForwardVector, RPGSpellShieldTuning::RevengeDamage);
		}
	}
}

void ARPGSpellShield::ReleaseEndPayloads()
{
	const FVector Center = GetActorLocation();
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		// Shots were fired while it held.
		const ERPGSpellShape Shape = (*Spell.Payloads)[Index].Shape;
		if (Shape != ERPGSpellShape::Projectile && Shape != ERPGSpellShape::Beam)
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, FVector::ForwardVector, RPGSpellShieldTuning::EndDamage);
		}
	}

	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (Spell.Row.Twist == ERPGSpellTwist::DeepFreeze)
	{
		for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(GetWorld(), Center, RPGSpellShieldTuning::FreezeRadius))
		{
			URPGFrostSlowComponent::Freeze(Target.Get(), RPGSpellShieldTuning::FreezeDuration, FLinearColor(0.7f, 2.6f, 5.f));
		}
		if (FX)
		{
			FX->Shockwave(Center, RPGSpellShieldTuning::FreezeRadius, FLinearColor(0.7f, 2.6f, 5.f), 50.f, 0.5f);
		}
	}
	else if (Spell.Row.Twist == ERPGSpellTwist::Vengeance && Absorbed >= 1.f)
	{
		FRPGSpellCast Blast = Spell;
		Blast.Payloads.Reset();
		Blast.SpellPower = 1.f;
		Blast.Row.Shape = ERPGSpellShape::Nova;
		Blast.Row.Element = ERPGElement::Fire;
		Blast.Row.Damage = Absorbed * RPGSpellShieldTuning::VengeanceShare;
		Blast.Row.Knockback = 1000.f;
		if (FX)
		{
			FX->Explosion(Center, RPGSpellShieldTuning::VengeanceRadius, Spell.Look, 1.4f);
		}
		RPGSpellCombat::HitArea(Blast, GetWorld(), Center, RPGSpellShieldTuning::VengeanceRadius, FVector::ForwardVector);
	}
}
