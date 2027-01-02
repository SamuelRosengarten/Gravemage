#include "Enemies/RPGEnemyCombat.h"

#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXBlow.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "RPG.h"

bool FRPGEnemyTarget::IsValidTarget() const
{
	return Pawn && Health && Health->IsAlive();
}

UStaticMesh* RPGEnemyCombat::LoadShape(ERPGEnemyShape Shape)
{
	const TCHAR* Path = TEXT("/Engine/BasicShapes/Cube.Cube");
	switch (Shape)
	{
	case ERPGEnemyShape::Sphere: Path = TEXT("/Engine/BasicShapes/Sphere.Sphere"); break;
	case ERPGEnemyShape::Cylinder: Path = TEXT("/Engine/BasicShapes/Cylinder.Cylinder"); break;
	case ERPGEnemyShape::Cone: Path = TEXT("/Engine/BasicShapes/Cone.Cone"); break;
	default: break;
	}
	return LoadObject<UStaticMesh>(nullptr, Path);
}

UMaterialInterface* RPGEnemyCombat::LoadShapeMaterial()
{
	return LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
}

UStaticMeshComponent* RPGEnemyCombat::AddShape(AActor* Actor, USceneComponent* Parent, ERPGEnemyShape Shape, const FLinearColor& Color)
{
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(Actor);
	Component->SetupAttachment(Parent);
	Component->SetStaticMesh(LoadShape(Shape));
	Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Component->SetGenerateOverlapEvents(false);
	Component->SetCastShadow(false);
	Component->SetAffectDistanceFieldLighting(false);
	Component->SetVisibleInRayTracing(false);
	Component->RegisterComponent();
	Component->SetMaterial(0, LoadShapeMaterial());
	Component->CreateDynamicMaterialInstance(0);
	SetShapeColor(Component, Color);
	return Component;
}

void RPGEnemyCombat::SetShapeColor(UStaticMeshComponent* Shape, const FLinearColor& Color)
{
	if (UMaterialInstanceDynamic* Material = Shape ? Cast<UMaterialInstanceDynamic>(Shape->GetMaterial(0)) : nullptr)
	{
		Material->SetVectorParameterValue(TEXT("Color"), Color);
	}
}

FRPGEnemyTarget RPGEnemyCombat::FindTarget(const UObject* WorldContext)
{
	FRPGEnemyTarget Target;
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const APlayerController* PlayerController = World ? World->GetFirstPlayerController() : nullptr;
	if (PlayerController)
	{
		Target.Pawn = PlayerController->GetPawn();
	}
	Target.Health = URPGHealthComponent::Find(Target.Pawn);
	return Target;
}

void RPGEnemyCombat::TurnToServant(const AActor& Who, bool bCommitted, TWeakObjectPtr<APawn>& Held, FRPGEnemyTarget& InOutTarget)
{
	/** The player counts as so much closer, and whoever it fights already as well. Someone who stands like a wall draws from further away. */
	constexpr double PlayerShare = 0.85;
	constexpr double HeldShare = 0.7;
	constexpr double BulwarkShare = 0.45;
	constexpr double Furthest = 900.0;
	static const FName Bulwark(TEXT("Bulwark"));

	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(&Who);
	if (!Events || Events->Servants.IsEmpty() || !InOutTarget.IsValidTarget())
	{
		// Without a living player nobody goes on fighting the servants.
		Held = nullptr;
		return;
	}
	const auto Take = [&InOutTarget](APawn* Servant)
	{
		InOutTarget.Pawn = Servant;
		InOutTarget.Health = URPGHealthComponent::Find(Servant);
	};
	APawn* Before = Events->Servants.Contains(Held) ? Held.Get() : nullptr;
	if (bCommitted)
	{
		Held = Before;
		if (Before)
		{
			Take(Before);
		}
		return;
	}
	const FVector Here = Who.GetActorLocation();
	double Best = FVector::Dist2D(Here, InOutTarget.Pawn->GetActorLocation()) * PlayerShare * (Before ? 1.0 : HeldShare);
	APawn* Chosen = nullptr;
	for (const TWeakObjectPtr<APawn>& Each : Events->Servants)
	{
		APawn* Servant = Each.Get();
		const double Distance = Servant ? FVector::Dist2D(Here, Servant->GetActorLocation()) : UE_BIG_NUMBER;
		const double Felt = Servant ? Distance * (Servant == Before ? HeldShare : 1.0) * (Servant->ActorHasTag(Bulwark) ? BulwarkShare : 1.0) : UE_BIG_NUMBER;
		if (Distance < Furthest && Felt < Best)
		{
			Best = Felt;
			Chosen = Servant;
		}
	}
	Held = Chosen;
	if (Chosen)
	{
		Take(Chosen);
	}
}

TArray<FRPGEnemyTarget, TInlineAllocator<8>> RPGEnemyCombat::FindOthers(const UObject* WorldContext, const APawn* Except)
{
	TArray<FRPGEnemyTarget, TInlineAllocator<8>> Others;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(WorldContext);
	if (!Events || Events->Servants.IsEmpty())
	{
		return Others;
	}
	const FRPGEnemyTarget Player = FindTarget(WorldContext);
	if (Player.IsValidTarget() && Player.Pawn != Except)
	{
		Others.Add(Player);
	}
	for (const TWeakObjectPtr<APawn>& Each : Events->Servants)
	{
		FRPGEnemyTarget Servant;
		Servant.Pawn = Each.Get();
		Servant.Health = URPGHealthComponent::Find(Servant.Pawn);
		if (Servant.IsValidTarget() && Servant.Pawn != Except)
		{
			Others.Add(Servant);
		}
	}
	return Others;
}

float RPGEnemyCombat::GetRadius(const AActor* Actor)
{
	const float Radius = Actor ? Actor->GetSimpleCollisionRadius() : 0.f;
	return Radius > 1.f ? Radius : DefaultPlayerRadius;
}

bool RPGEnemyCombat::SweepObstacles(const UObject* WorldContext, const FVector& Start, const FVector& End, float Radius, FHitResult& OutHit)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World)
	{
		return false;
	}

	// Pawns block the WorldStatic channel by default, so they have to be filtered out here.
	FCollisionResponseParams Responses(ECR_Block);
	Responses.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	Responses.CollisionResponse.SetResponse(ECC_RPGProjectile, ECR_Ignore);
	Responses.CollisionResponse.SetResponse(ECC_RPGPickup, ECR_Ignore);

	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGEnemyObstacle), false);
	return World->SweepSingleByChannel(OutHit, Start, End, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(Radius), Params, Responses);
}

bool RPGEnemyCombat::HoldBack(const FRPGEnemyTarget& Target, float Fraction)
{
	const ACharacter* Character = Cast<ACharacter>(Target.Pawn);
	UCharacterMovementComponent* Movement = Character ? Character->GetCharacterMovement() : nullptr;
	if (!Movement)
	{
		return true;
	}
	const double Speed = Movement->Velocity.Size2D();
	if (Speed > Movement->MaxWalkSpeed * 1.4)
	{
		return false;
	}
	const double Allowed = Movement->MaxWalkSpeed * Fraction;
	if (Speed > Allowed)
	{
		const double Scale = Speed > 1.0 ? Allowed / Speed : 0.0;
		Movement->Velocity.X *= Scale;
		Movement->Velocity.Y *= Scale;
	}
	return true;
}

bool RPGEnemyCombat::DragTarget(const FRPGEnemyTarget& Target, const FVector& Direction, float Fraction)
{
	const ACharacter* Character = Cast<ACharacter>(Target.Pawn);
	UCharacterMovementComponent* Movement = Character ? Character->GetCharacterMovement() : nullptr;
	if (!Movement)
	{
		return true;
	}
	if (Movement->Velocity.Size2D() > Movement->MaxWalkSpeed * 1.4)
	{
		return false;
	}
	const FVector Pull = Direction.GetSafeNormal2D() * Movement->MaxWalkSpeed * Fraction;
	Movement->Velocity.X = Pull.X;
	Movement->Velocity.Y = Pull.Y;
	return true;
}

FVector RPGEnemyCombat::GetBonePlace(const USceneComponent* Body, FName Bone, const FVector& Fallback)
{
	TArray<USceneComponent*> Parts;
	Body->GetChildrenComponents(true, Parts);
	for (const USceneComponent* Part : Parts)
	{
		const USkeletalMeshComponent* Model = Cast<USkeletalMeshComponent>(Part);
		if (Model && Model->GetBoneIndex(Bone) != INDEX_NONE)
		{
			return Model->GetBoneLocation(Bone);
		}
	}
	return Fallback;
}

void RPGEnemyCombat::ShowBone(const USceneComponent* Body, FName Bone, bool bShow)
{
	TArray<USceneComponent*> Parts;
	Body->GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts)
	{
		USkeletalMeshComponent* Model = Cast<USkeletalMeshComponent>(Part);
		if (!Model || Model->GetBoneIndex(Bone) == INDEX_NONE || Model->IsBoneHiddenByName(Bone) != bShow)
		{
			continue;
		}
		if (bShow)
		{
			Model->UnHideBoneByName(Bone);
		}
		else
		{
			Model->HideBoneByName(Bone, PBO_None);
		}
	}
}

bool RPGEnemyCombat::IsDashing(const FRPGEnemyTarget& Target)
{
	const ACharacter* Character = Cast<ACharacter>(Target.Pawn);
	const UCharacterMovementComponent* Movement = Character ? Character->GetCharacterMovement() : nullptr;
	return Movement && Movement->Velocity.Size2D() > Movement->MaxWalkSpeed * 1.4;
}

void RPGEnemyCombat::MarkHostile(const USceneComponent* Body)
{
	// The number of enemies in RPGFocus::Mark, which goes by the health of the owner.
	constexpr int32 Enemy = 2;
	TArray<USceneComponent*> Parts;
	Body->GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts)
	{
		if (UPrimitiveComponent* Shape = Cast<UPrimitiveComponent>(Part))
		{
			RPGFocus::Mark(*Shape);
			Shape->SetCustomDepthStencilValue(Enemy);
		}
	}
}

void RPGEnemyCombat::StrikeWorld(AActor& Source, const FVector& Place, float Radius, ERPGElement Element, float Force, const FVector& Direction, float Arc,
	const FHitResult* Direct)
{
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the world is struck by %s, %s, radius %.0f, arc %.0f, force %.1f"), *Source.GetName(),
		Direct ? TEXT("direct") : TEXT("around"), Radius, Arc, Force);
	URPGEventSubsystem::StrikeWorld(&Source, Place, Direction, Radius, Arc, Element, TConstArrayView<ERPGElement>(), Force, &Source, Direct);
}

UMaterialInterface* RPGEnemyCombat::LoadStageMaterial(const TCHAR* Name)
{
	const FString Package = FString(TEXT("/Game/Environment/Courtyard/Materials")) / Name;
	return FPackageName::DoesPackageExist(Package) ? LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, Name)) : nullptr;
}

float RPGEnemyCombat::DistanceToSegment2D(const FVector& Point, const FVector& Start, const FVector& End)
{
	const FVector2D Flat(Point);
	const FVector2D Closest = FMath::ClosestPointOnSegment2D(Flat, FVector2D(Start), FVector2D(End));
	return static_cast<float>(FVector2D::Distance(Flat, Closest));
}

float RPGEnemyCombat::HitTarget(const FRPGEnemyTarget& Target, const FRPGEnemyAttack& Attack, const FVector& Direction)
{
	if (!Target.IsValidTarget())
	{
		return 0.f;
	}

	const FVector Push = Direction.GetSafeNormal2D();
	FRPGDamageInfo Info;
	Info.Amount = Attack.Damage;
	Info.Element = Attack.Element;
	Info.SourceTeam = ERPGTeam::Enemy;
	Info.SourceId = Attack.SourceId;
	Info.Posture = Attack.Posture;
	Info.HitLocation = Target.Pawn->GetActorLocation() - Push * GetRadius(Target.Pawn);
	// Barely lifted: the player must be able to walk again almost at once.
	Info.Knockback = Push * Attack.Knockback + FVector(0.f, 0.f, 60.f);
	Info.Instigator = Attack.Source;
	return Target.Health->ApplyDamage(Info);
}
