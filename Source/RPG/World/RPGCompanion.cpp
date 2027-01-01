#include "World/RPGCompanion.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"

namespace RPGCompanionTuning
{
	constexpr float HalfHeight = 70.f;
	constexpr float Radius = 34.f;
	constexpr float HangHeight = 95.f;
	constexpr float Speed = 470.f;
	constexpr double Stays = 260.0;
	constexpr double Lost = 2600.0;
	constexpr double Sight = 1000.0;
	constexpr double Reach = 130.0;
	constexpr float StrikeInterval = 1.5f;
	constexpr float StrikeSeconds = 0.55f;
	/** One blow, for each level of the player on top. */
	constexpr float Damage = 16.f;
	constexpr float DamagePerLevel = 5.f;
}

ARPGCompanion::ARPGCompanion()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	bUseControllerRotationYaw = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(RPGCompanionTuning::Radius, RPGCompanionTuning::HalfHeight);
	Capsule->SetCollisionResponseToAllChannels(ECR_Ignore);
	Capsule->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
	// Nobody else bumps into them either.
	Capsule->SetCollisionObjectType(ECC_WorldDynamic);
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->PrimaryComponentTick.bStartWithTickEnabled = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->MaxWalkSpeed = RPGCompanionTuning::Speed;
	Movement->MaxAcceleration = 2600.f;
	Movement->bEnablePhysicsInteraction = false;

	Visual = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Visual"));
	Visual->SetupAttachment(RootComponent);
	Visual->SetRelativeLocation(FVector(0.f, 0.f, -RPGCompanionTuning::HalfHeight));
}

void ARPGCompanion::GiveWeapon(AActor& Holder, FName WeaponId)
{
	URPGVisualComponent* Body = Holder.FindComponentByClass<URPGVisualComponent>();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Holder);
	const FRPGItemRow* Row = Data ? Data->FindItem(WeaponId) : nullptr;
	if (!Body || !Row || Row->Type != ERPGItemType::Staff)
	{
		return;
	}
	for (const bool bLeft : { false, true })
	{
		USceneComponent* Hand = NewObject<USceneComponent>(&Holder);
		Hand->SetMobility(EComponentMobility::Movable);
		Hand->RegisterComponent();
		Body->AttachToHand(*Hand, bLeft);
		if (bLeft)
		{
			RPGWeaponModel::AddOff(Holder, *Hand, Row->GetLookId());
		}
		else
		{
			RPGWeaponModel::AddMain(Holder, *Hand, Row->GetLookId());
		}
	}
}

void ARPGCompanion::Hang(FName VisualId, FName WeaponId)
{
	Step = EStep::Hangs;
	Weapon = WeaponId;
	Visual->InitVisual(VisualId, RPGCompanionTuning::HalfHeight * 2.f, FLinearColor(0.5f, 0.42f, 0.3f));
	GetCharacterMovement()->DisableMovement();
	AddActorWorldOffset(FVector(0.f, 0.f, RPGCompanionTuning::HangHeight));
}

void ARPGCompanion::CutDown()
{
	if (Step == EStep::Hangs)
	{
		Step = EStep::Fights;
		GetCharacterMovement()->SetMovementMode(MOVE_Falling);
		SetActorRotation(FRotator::ZeroRotator);
		GiveWeapon(*this, Weapon);
		NextStrike = Age + 1.f;
	}
}

void ARPGCompanion::Die()
{
	if (Step != EStep::Dead)
	{
		Step = EStep::Dead;
		Visual->PlayAction(TEXT("Death"), 1.2f);
		SetLifeSpan(6.f);
	}
}

AActor* ARPGCompanion::FindFoe(const APawn& Player) const
{
	AActor* Best = nullptr;
	double Closest = RPGCompanionTuning::Sight;
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(*It);
		const IRPGCampMember* Member = Cast<IRPGCampMember>(*It);
		if (!Health || Health->Team != ERPGTeam::Enemy || !Health->IsAlive() || !Member || !Member->IsAwake())
		{
			continue;
		}
		const double Distance = FVector::Dist2D(It->GetActorLocation(), Player.GetActorLocation());
		if (Distance < Closest)
		{
			Closest = Distance;
			Best = *It;
		}
	}
	return Best;
}

void ARPGCompanion::Strike()
{
	URPGHealthComponent* Health = URPGHealthComponent::Find(Foe.Get());
	if (!Health || !Health->IsAlive() || FVector::Dist2D(Foe->GetActorLocation(), GetActorLocation()) > RPGCompanionTuning::Reach + Foe->GetSimpleCollisionRadius() + 80.0)
	{
		return;
	}
	int32 Level = 1;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (const APawn* Player = PC ? PC->GetPawn() : nullptr)
	{
		for (const UActorComponent* Component : Player->GetComponents())
		{
			if (const IRPGProgressSource* Source = Cast<IRPGProgressSource>(Component))
			{
				Level = Source->GetProgress().Level;
			}
		}
	}
	FRPGDamageInfo Info;
	Info.Amount = RPGCompanionTuning::Damage + RPGCompanionTuning::DamagePerLevel * Level;
	Info.Element = ERPGElement::Physical;
	Info.SourceTeam = ERPGTeam::Player;
	Info.SourceId = TEXT("Companion");
	Info.HitLocation = Foe->GetActorLocation();
	Info.Knockback = (Foe->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() * 260.0;
	Info.Instigator = this;
	Health->ApplyDamage(Info);
}

void ARPGCompanion::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (Step == EStep::Hangs)
	{
		// Turns on the rope.
		SetActorRotation(FRotator(0.f, 180.f + 28.f * FMath::Sin(Age * 1.7f), 7.f * FMath::Sin(Age * 2.3f)));
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Player = PC ? PC->GetPawn() : nullptr;
	if (Step == EStep::Dead || !Player)
	{
		return;
	}

	if (Lands >= 0.f)
	{
		Lands -= DeltaSeconds;
		if (Lands < 0.f)
		{
			Strike();
		}
	}
	if (Age >= NextLook)
	{
		NextLook = Age + 0.3f;
		Foe = FindFoe(*Player);
	}
	const FVector Here = GetActorLocation();
	const AActor* Goal = Foe.IsValid() ? Foe.Get() : Player;
	const FVector Way = Goal->GetActorLocation() - Here;
	const double Distance = Way.Size2D();
	const double Wanted = Foe.IsValid() ? RPGCompanionTuning::Reach + Foe->GetSimpleCollisionRadius() : RPGCompanionTuning::Stays;
	if (FVector::Dist2D(Here, Player->GetActorLocation()) > RPGCompanionTuning::Lost)
	{
		// Behind a wall, or the player has travelled.
		SetActorLocation(Player->GetActorLocation() + FVector(-120.0, 90.0, 10.0), false, nullptr, ETeleportType::TeleportPhysics);
		return;
	}
	if (Distance > Wanted)
	{
		AddMovementInput(Way.GetSafeNormal2D());
	}
	else if (Foe.IsValid() && Age >= NextStrike)
	{
		NextStrike = Age + RPGCompanionTuning::StrikeInterval;
		Lands = RPGCompanionTuning::StrikeSeconds * URPGVisualComponent::BlowFraction;
		Visual->PlayAction(TEXT("Attack"), RPGCompanionTuning::StrikeSeconds);
	}
	if (Distance > 20.0)
	{
		SetActorRotation(FRotator(0.0, FMath::FixedTurn(static_cast<float>(GetActorRotation().Yaw), static_cast<float>(Way.Rotation().Yaw), 540.f * DeltaSeconds), 0.0));
	}
}
