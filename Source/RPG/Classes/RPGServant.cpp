#include "Classes/RPGServant.h"

#include "Classes/RPGArtKit.h"
#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Magic/RPGSpellCombat.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGServantTuning
{
	constexpr float LookEvery = 0.16f;
	/** Whom it fights by itself: awake, and this close to its master. */
	constexpr float Guards = 720.f;
	constexpr float Reach = 75.f;
	constexpr float WindUp = 0.45f;
	/** Too weak to shove anybody, or three of them would never let an enemy strike. */
	constexpr float Push = 45.f;
	/** Walks behind its master when it has nothing to do, and comes back at once from further away than the second one. */
	constexpr double Follows = 230.0;
	constexpr double Lost = 1900.0;
	constexpr float PostSeconds = 9.f;
	constexpr float StunSeconds = 0.3f;
	constexpr float StunShare = 0.15f;
	/** One blow that is told twice, by whoever struck and by the world, hurts once. */
	constexpr float Mercy = 0.3f;
	constexpr float LeastForce = 1.8f;
	/** Of its life, for each point of force of a blow that the world tells. */
	constexpr float HarmPerForce = 0.07f;
	constexpr float CorpseSeconds = 2.4f;
	constexpr float Patience = 2.5f;
	constexpr float Tint = 0.55f;
	const FName Bulwark(TEXT("Bulwark"));
	const FName Claws(TEXT("Servant"));
}

ARPGServant::ARPGServant()
{
	PrimaryActorTick.bCanEverTick = true;
	AutoPossessAI = EAutoPossessAI::Disabled;
	bUseControllerRotationYaw = false;

	UCapsuleComponent* Capsule = GetCapsuleComponent();
	Capsule->InitCapsuleSize(34.f, 55.f);
	Capsule->CanCharacterStepUpOn = ECB_No;
	GetMesh()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GetMesh()->PrimaryComponentTick.bStartWithTickEnabled = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bRunPhysicsWithNoController = true;
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.f, 620.f, 0.f);
	Movement->bUseControllerDesiredRotation = false;
	Movement->bEnablePhysicsInteraction = false;
	Movement->MaxAcceleration = 2600.f;
	Movement->BrakingDecelerationWalking = 1600.f;

	Health = CreateDefaultSubobject<URPGHealthComponent>(TEXT("Health"));
	Health->Team = ERPGTeam::Player;
	Visual = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Visual"));
	Visual->SetupAttachment(RootComponent);
}

ARPGServant* ARPGServant::Raise(ARPGMageCharacter& InMaster, const FRPGServantForm& InForm, const FVector& Ground, float Yaw)
{
	const FTransform Place(FRotator(0.f, Yaw, 0.f), RPGTerrain::Drop(&InMaster, Ground) + FVector(0.0, 0.0, InForm.HalfHeight + 3.0));
	ARPGServant* Servant = InMaster.GetWorld()->SpawnActorDeferred<ARPGServant>(ARPGServant::StaticClass(), Place, &InMaster, nullptr,
		ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn);
	if (!Servant)
	{
		return nullptr;
	}
	Servant->Form = InForm;
	Servant->Master = &InMaster;
	Servant->GetCapsuleComponent()->SetCapsuleSize(InForm.Radius, InForm.HalfHeight);
	Servant->Visual->SetRelativeLocation(FVector(0.f, 0.f, -InForm.HalfHeight));
	Servant->GetCharacterMovement()->MaxWalkSpeed = InForm.Speed;
	Servant->Health->InitHealth(InForm.Health);
	if (InForm.bBulwark)
	{
		Servant->Tags.Add(RPGServantTuning::Bulwark);
	}
	Servant->FinishSpawning(Place);
	return Servant;
}

void ARPGServant::BeginPlay()
{
	Super::BeginPlay();
	Visual->InitVisual(Form.VisualId, Form.HalfHeight * 2.f, Form.Color);
	Visual->SetRelativeScale3D(FVector(Form.VisualScale));
	Visual->SetTint(FMath::Lerp(FLinearColor::White, FLinearColor(0.45f, 0.85f, 1.f), RPGServantTuning::Tint));
	// Gets up the way the sleepers among the dead do.
	Visual->PlayAction(TEXT("Hit"), 0.6f);
	StunLeft = 0.6f;
	Side = FMath::RandBool() ? 1.f : -1.f;
	ProgressPoint = GetActorLocation();

	Health->OnFilterDamage.AddUObject(this, &ARPGServant::HandleFilter);
	Health->OnDamaged.AddUObject(this, &ARPGServant::HandleDamaged);
	Health->OnDeath.AddUObject(this, &ARPGServant::HandleDeath);
	if (ARPGMageCharacter* Lord = Master.Get())
	{
		// Nobody stands in the way of their own master.
		GetCapsuleComponent()->IgnoreActorWhenMoving(Lord, true);
		Lord->GetCapsuleComponent()->IgnoreActorWhenMoving(this, true);
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->Servants.Add(this);
		StrikeHandle = Events->OnWorldStruck.AddUObject(this, &ARPGServant::HandleWorldStruck);
	}
}

void ARPGServant::EndPlay(const EEndPlayReason::Type Reason)
{
	Leave();
	Super::EndPlay(Reason);
}

void ARPGServant::Leave()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->Servants.Remove(this);
		Events->OnWorldStruck.Remove(StrikeHandle);
	}
	if (ARPGMageCharacter* Lord = Master.Get())
	{
		Lord->GetCapsuleComponent()->IgnoreActorWhenMoving(this, false);
	}
}

bool ARPGServant::IsStanding() const
{
	return !bFallen && !IsActorBeingDestroyed() && Health->IsAlive();
}

float ARPGServant::GetLifeShare() const
{
	return Health->GetHealthFraction();
}

void ARPGServant::SendAt(AActor* InPrey)
{
	Prey = InPrey;
	bSent = InPrey != nullptr;
	PostLeft = 0.f;
	NextLook = 0.f;
}

void ARPGServant::SendTo(const FVector& Place)
{
	Prey = nullptr;
	bSent = false;
	Post = Place;
	PostLeft = RPGServantTuning::PostSeconds;
	NextLook = 0.f;
}

void ARPGServant::Hurry()
{
	NextBlow = 0.f;
	StunLeft = 0.f;
}

// --- Life ------------------------------------------------------------------------------------------------------------

void ARPGServant::HandleFilter(const FRPGDamageInfo& Info, float& Amount)
{
	Amount = Age < MercyUntil ? 0.f : Amount;
}

void ARPGServant::HandleDamaged(const FRPGDamageInfo& Info, float Applied)
{
	MercyUntil = Age + RPGServantTuning::Mercy;
	Visual->HitFlash(0.6f);
	if (Applied >= Form.Health * RPGServantTuning::StunShare && !Form.bBulwark)
	{
		StunLeft = RPGServantTuning::StunSeconds;
		FallsIn = -1.f;
		Visual->PlayAction(TEXT("Hit"), RPGServantTuning::StunSeconds);
	}
}

void ARPGServant::HandleDeath(const FRPGDamageInfo& Info)
{
	bUnseenFall = true;
	Fall(false);
}

bool ARPGServant::TakeFallen(FVector& OutPlace)
{
	const bool bNews = bUnseenFall;
	bUnseenFall = false;
	OutPlace = GetActorLocation();
	return bNews;
}

void ARPGServant::Fall(bool bBurst)
{
	if (bFallen)
	{
		return;
	}
	bFallen = true;
	FallsIn = -1.f;
	Leave();
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	SetActorEnableCollision(false);
	if (bBurst)
	{
		SetActorHiddenInGame(true);
	}
	else
	{
		Visual->PlayAction(TEXT("Death"), 0.5f);
		if (ARPGFXField* Field = RPGArtKit::GetField(this))
		{
			RPGFX::Smoke(*Field, RPGArtKit::GetGround(*this) + FVector(0.0, 0.0, 30.0), 70.f, 4, ERPGFXRamp::Frost, 0.4f);
		}
	}
	// Not at once: enemies may still look at it in this frame.
	SetLifeSpan(RPGServantTuning::CorpseSeconds);
}

void ARPGServant::HandleWorldStruck(const FRPGWorldStrike& Blow)
{
	using namespace RPGServantTuning;
	const AActor* Striker = Blow.Instigator.Get();
	const URPGHealthComponent* StrikerHealth = URPGHealthComponent::Find(Striker);
	if (!IsStanding() || !Striker || Striker == Master.Get() || Blow.Force < LeastForce || Blow.bDirect
		|| (StrikerHealth && StrikerHealth->Team == ERPGTeam::Player))
	{
		return;
	}
	const FVector Away = (GetActorLocation() - Blow.Location) * FVector(1.0, 1.0, 0.0);
	const double Distance = Away.Size2D();
	const bool bAround = Blow.Arc >= 359.f || Blow.Direction.IsNearlyZero() || Distance < 1.0;
	if (Distance > Blow.Radius + Form.Radius * 0.5f
		|| (!bAround && FVector::DotProduct(Away / Distance, Blow.Direction.GetSafeNormal2D()) < FMath::Cos(FMath::DegreesToRadians(Blow.Arc * 0.5f))))
	{
		return;
	}
	FRPGDamageInfo Info;
	Info.Amount = Form.Health * HarmPerForce * Blow.Force;
	Info.Element = Blow.Element;
	Info.SourceTeam = ERPGTeam::Enemy;
	Info.SourceId = TEXT("WorldStrike");
	Info.HitLocation = GetActorLocation();
	Info.Knockback = Away.GetSafeNormal2D() * 200.0;
	Info.Instigator = Blow.Instigator;
	Health->ApplyDamage(Info);
}

// --- What it does ----------------------------------------------------------------------------------------------------

double ARPGServant::GetGap(const AActor& Other) const
{
	return FVector::Dist2D(Other.GetActorLocation(), GetActorLocation()) - Other.GetSimpleCollisionRadius() - Form.Radius;
}

void ARPGServant::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (!IsStanding())
	{
		return;
	}
	const ARPGMageCharacter* Lord = Master.Get();
	if (!Lord || !Lord->GetHealth()->IsAlive() || Age >= Form.Seconds)
	{
		Fall(false);
		return;
	}
	if (StunLeft > 0.f)
	{
		StunLeft -= DeltaSeconds;
		return;
	}
	PostLeft -= DeltaSeconds;
	if (FallsIn >= 0.f)
	{
		FallsIn -= DeltaSeconds;
		if (FallsIn < 0.f)
		{
			Strike();
		}
		return;
	}
	if (Age >= NextLook)
	{
		NextLook = Age + RPGServantTuning::LookEvery * FMath::FRandRange(0.85f, 1.15f);
		Look();
		Walk();
	}
	const AActor* Foe = Prey.Get();
	if (Foe && GetGap(*Foe) <= RPGServantTuning::Reach)
	{
		const FVector Way = (Foe->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		const float Yaw = FMath::FixedTurn(static_cast<float>(GetActorRotation().Yaw), static_cast<float>(Way.Rotation().Yaw), 620.f * DeltaSeconds);
		SetActorRotation(FRotator(0.f, Yaw, 0.f));
		if (Age >= NextBlow)
		{
			NextBlow = Age + Form.Interval * FMath::FRandRange(0.92f, 1.08f);
			FallsIn = RPGServantTuning::WindUp;
			Visual->PlayAction(TEXT("Attack"), RPGServantTuning::WindUp / URPGVisualComponent::BlowFraction);
		}
		return;
	}
	if (!Heading.IsNearlyZero())
	{
		AddMovementInput(Heading, 1.f);
	}
}

void ARPGServant::Look()
{
	using namespace RPGServantTuning;
	if (!RPGSpellCombat::IsTarget(Prey.Get()))
	{
		Prey = nullptr;
		bSent = false;
	}
	if (bSent)
	{
		return;
	}
	// Who was sent to a place strikes whoever comes there.
	const FVector Middle = PostLeft > 0.f ? Post : Master->GetActorLocation();
	AActor* Nearest = nullptr;
	double Best = UE_BIG_NUMBER;
	for (const TWeakObjectPtr<AActor>& Each : RPGSpellCombat::FindTargets(GetWorld(), Middle, Guards))
	{
		AActor* Foe = Each.Get();
		const IRPGCampMember* Member = Cast<IRPGCampMember>(Foe);
		// Sleepers and straw are left alone until the master points at them.
		if (!Foe || !Member || !Member->IsAwake())
		{
			continue;
		}
		const double Gap = GetGap(*Foe) * (Foe == Prey.Get() ? 0.7 : 1.0);
		if (Gap < Best)
		{
			Best = Gap;
			Nearest = Foe;
		}
	}
	Prey = Nearest;
}

void ARPGServant::Walk()
{
	using namespace RPGServantTuning;
	const ARPGMageCharacter* Lord = Master.Get();
	const FVector Here = GetActorLocation();
	const double FromLord = FVector::Dist2D(Here, Lord->GetActorLocation());
	Heading = FVector::ZeroVector;
	if (FromLord > Lost)
	{
		ReturnToMaster();
		return;
	}
	FVector Goal;
	double Enough;
	if (const AActor* Foe = Prey.Get())
	{
		Goal = Foe->GetActorLocation();
		Enough = Foe->GetSimpleCollisionRadius() + Form.Radius + Reach * 0.7;
	}
	else if (PostLeft > 0.f)
	{
		Goal = Post;
		Enough = 60.0;
	}
	else
	{
		Goal = Lord->GetActorLocation();
		Enough = Follows;
	}
	const double Distance = FVector::Dist2D(Here, Goal);
	if (Distance <= Enough)
	{
		ProgressPoint = Here;
		NextProgress = Age + Patience;
		return;
	}
	FVector Way = (Goal - Here).GetSafeNormal2D();
	if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		for (const TWeakObjectPtr<APawn>& Each : Events->Servants)
		{
			const APawn* Other = Each.Get();
			const FVector Apart = Other && Other != this ? (Here - Other->GetActorLocation()) * FVector(1.0, 1.0, 0.0) : FVector::ZeroVector;
			const double Close = Apart.Size();
			Way += Close > 1.0 && Close < 110.0 ? Apart / Close * (1.0 - Close / 110.0) : FVector::ZeroVector;
		}
	}
	Heading = FindWay(Way.GetSafeNormal2D(), static_cast<float>(FMath::Min(Distance, 170.0)));

	if (Age >= NextProgress)
	{
		// Stuck behind something: back to the master, from where the way is free.
		if (NextProgress > 0.f && FVector::Dist2D(Here, ProgressPoint) < 60.0)
		{
			Side = -Side;
			if (FromLord > Follows * 1.6)
			{
				ReturnToMaster();
			}
		}
		ProgressPoint = Here;
		NextProgress = Age + Patience;
	}
}

bool ARPGServant::IsFree(const FVector& Direction, float Distance) const
{
	const FVector Start = GetActorLocation();
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	FHitResult Wall;
	return (!Events || Events->HasFloor(Start + Direction * Distance))
		&& !RPGSpellCombat::SweepWorld(GetWorld(), Start, Start + Direction * Distance, FCollisionShape::MakeSphere(Form.Radius * 0.8f), this, Wall);
}

FVector ARPGServant::FindWay(const FVector& Direction, float Distance) const
{
	const float Ahead = FMath::Max(40.f, Distance);
	if (IsFree(Direction, Ahead))
	{
		return Direction;
	}
	for (const float Angle : { 40.f, 80.f, 120.f })
	{
		for (const float Hand : { Side, -Side })
		{
			const FVector Candidate = Direction.RotateAngleAxis(Angle * Hand, FVector::UpVector);
			if (IsFree(Candidate, Ahead))
			{
				return Candidate;
			}
		}
	}
	return Direction;
}

void ARPGServant::ReturnToMaster()
{
	const ARPGMageCharacter* Lord = Master.Get();
	const FVector Behind = Lord->GetActorLocation() - Lord->GetAimDirection().RotateAngleAxis(50.f * Side, FVector::UpVector) * 110.0;
	const FVector Ground = RPGTerrain::Drop(this, FVector(Behind.X, Behind.Y, RPGArtKit::GetGround(*Lord).Z));
	if (TeleportTo(Ground + FVector(0.0, 0.0, Form.HalfHeight + 3.0), GetActorRotation()))
	{
		GetCharacterMovement()->StopMovementImmediately();
		Prey = nullptr;
		bSent = false;
		PostLeft = 0.f;
		if (ARPGFXField* Field = RPGArtKit::GetField(this))
		{
			RPGFX::Smoke(*Field, Ground + FVector(0.0, 0.0, 40.0), 60.f, 4, ERPGFXRamp::Frost, 0.45f);
		}
	}
}

void ARPGServant::Strike()
{
	using namespace RPGServantTuning;
	const ARPGMageCharacter* Lord = Master.Get();
	AActor* Foe = Prey.Get();
	// A little further than it begins, or whoever steps back would never be hit.
	if (!Lord || !RPGSpellCombat::IsTarget(Foe) || GetGap(*Foe) > Reach * 1.5)
	{
		return;
	}
	const FVector Way = (Foe->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	FRPGSpellCast Blow = RPGArtKit::MakeBlow(*Lord, ERPGElement::Physical, Form.Strikes, Push, ERPGBlowWeight::Light);
	Blow.WandId = Claws;
	Blow.Caster = this;
	Blow.Kind = ERPGBlowKind::Cut;
	Blow.CritChance = 0.f;
	// What the tree gives to servants is in Strikes already.
	const float Share = RPGSpellCombat::IsHeavy(Foe) ? Form.BossShare : 1.f;
	RPGSpellCombat::Hit(Blow, Foe, RPGSpellCombat::HitPoint(GetActorLocation(), *Foe), Way * Push, Share);
}
