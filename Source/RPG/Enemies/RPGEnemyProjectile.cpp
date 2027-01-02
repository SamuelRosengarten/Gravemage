#include "Enemies/RPGEnemyProjectile.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "RPG.h"

ARPGEnemyProjectile::ARPGEnemyProjectile()
{
	PrimaryActorTick.bCanEverTick = true;

	// Moved and tested by Tick. The sphere only makes the shot visible to queries on the projectile channel.
	Sphere = CreateDefaultSubobject<USphereComponent>(TEXT("Sphere"));
	Sphere->InitSphereRadius(20.f);
	Sphere->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Sphere->SetCollisionObjectType(ECC_RPGProjectile);
	Sphere->SetCollisionResponseToAllChannels(ECR_Ignore);
	Sphere->SetGenerateOverlapEvents(false);
	Sphere->SetCanEverAffectNavigation(false);
	RootComponent = Sphere;
}

ARPGEnemyProjectile* ARPGEnemyProjectile::Fire(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location, const FVector& InDirection,
	float InSpeed, float InRadius, float InRange)
{
	const FVector FlatDirection = InDirection.GetSafeNormal2D();
	if (!World || FlatDirection.IsNearlyZero())
	{
		return nullptr;
	}

	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGEnemyProjectile* Projectile = World->SpawnActor<ARPGEnemyProjectile>(Location, FlatDirection.Rotation(), SpawnParameters);
	if (!Projectile)
	{
		return nullptr;
	}

	Projectile->Attack = InAttack;
	Projectile->Direction = FlatDirection;
	Projectile->Speed = InSpeed;
	Projectile->HitRadius = InRadius;
	Projectile->RemainingRange = InRange;
	Projectile->Sphere->SetSphereRadius(InRadius, false);
	Projectile->BuildVisual();
	return Projectile;
}

void ARPGEnemyProjectile::BuildVisual()
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		ERPGFXBody Body = ERPGFXBody::Auto;
		if (Attack.Element == ERPGElement::Physical)
		{
			// Archers shoot arrows. What bosses hurl has a will of its own.
			Body = Attack.SourceId.ToString().EndsWith(TEXT("_Shot")) ? ERPGFXBody::Arrow : ERPGFXBody::Skull;
		}
		else if (Attack.Element == ERPGElement::Arcane)
		{
			Body = ERPGFXBody::Skull;
		}
		Field->Attach(Sphere, Body, FRPGFXLook(Attack.Element), HitRadius * 2.f);
		return;
	}

	// A glowing ball with a tail pointing backwards.
	const float Unit = HitRadius / 50.f;
	UStaticMeshComponent* Ball = RPGEnemyCombat::AddShape(this, Sphere, ERPGEnemyShape::Sphere, Attack.Color * 1.5f);
	Ball->SetRelativeScale3D(FVector(Unit));
	UStaticMeshComponent* Tail = RPGEnemyCombat::AddShape(this, Sphere, ERPGEnemyShape::Cone, Attack.Color);
	Tail->SetRelativeLocationAndRotation(FVector(-HitRadius * 1.6f, 0.f, 0.f), FRotator(90.f, 0.f, 0.f));
	Tail->SetRelativeScale3D(FVector(Unit * 0.8f, Unit * 0.8f, Unit * 1.5f));
}

void ARPGEnemyProjectile::Break()
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		RPGFX::ShotBreaks(*Field, GetActorLocation(), Direction, Attack.Element, HitRadius * 2.f);
	}
}

void ARPGEnemyProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const float Step = FMath::Min(Speed * DeltaSeconds, RemainingRange);
	const FVector Start = GetActorLocation();
	FVector End = RPGTerrain::Follow(this, Start, Start + Direction * Step);

	FHitResult Hit;
	const bool bBlocked = RPGEnemyCombat::SweepObstacles(this, Start, End, HitRadius * 0.6f, Hit);
	if (bBlocked)
	{
		End = FMath::Lerp(Start, End, static_cast<double>(Hit.Time));
	}

	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	if (!bDodged && Target.IsValidTarget())
	{
		const float Reach = HitRadius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.8f;
		if (RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Start, End) <= Reach)
		{
			if (RPGEnemyCombat::HitTarget(Target, Attack, Direction) > 0.f)
			{
				SetActorLocation(End);
				Break();
				Destroy();
				return;
			}
			bDodged = true;
		}
	}
	for (const FRPGEnemyTarget& Other : RPGEnemyCombat::FindOthers(this, Target.Pawn))
	{
		const float Reach = HitRadius + RPGEnemyCombat::GetRadius(Other.Pawn) * 0.8f;
		if (RPGEnemyCombat::DistanceToSegment2D(Other.Pawn->GetActorLocation(), Start, End) <= Reach && RPGEnemyCombat::HitTarget(Other, Attack, Direction) > 0.f)
		{
			SetActorLocation(End);
			Break();
			Destroy();
			return;
		}
	}

	SetActorLocation(End);
	RemainingRange -= Step;
	if (bBlocked || RemainingRange <= 0.f)
	{
		if (bBlocked)
		{
			Break();
		}
		Destroy();
	}
}
