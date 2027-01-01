#include "Oaths/RPGOathBlade.h"

#include "Components/SceneComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/World.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGSpellFXManager.h"

namespace RPGOathBladeTuning
{
	constexpr float GhostStrength = 4.5f;

	constexpr float FallHeight = 900.f;
	constexpr float FallSeconds = 0.3f;
	constexpr float FallScale = 2.3f;
	constexpr float StuckSeconds = 0.55f;

	constexpr float SweepSeconds = 0.2f;
	constexpr float BladeHeight = 66.f;
	/** Length of a greatsword at scale 1. */
	constexpr float ModelLength = 115.f;

	constexpr float OrbitRadius = 175.f;
	constexpr float OrbitDegreesPerSecond = 260.f;
	constexpr float OrbitReach = 62.f;
	constexpr float OrbitHitInterval = 0.5f;
	constexpr float OrbitFade = 0.25f;
}

ARPGOathBlade::ARPGOathBlade()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Pivot = CreateDefaultSubobject<USceneComponent>(TEXT("Pivot"));
	Pivot->SetupAttachment(Root);
}

ARPGOathBlade* ARPGOathBlade::Make(UWorld* World, EMode InMode, const FVector& Location, const FRPGGhostLook& Look, float Scale)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGOathBlade* Blade = World->SpawnActor<ARPGOathBlade>(Location, FRotator::ZeroRotator, Params);
	if (Blade)
	{
		Blade->Mode = InMode;
		Blade->Color = Look.Color;
		Blade->Size = Scale;
		Blade->Pivot->SetRelativeScale3D(FVector(Scale));
		RPGWeaponModel::AddMain(*Blade, *Blade->Pivot, Look.LookId);
		RPGWeaponModel::MakeGhost(*Blade->Pivot, Look.Color, RPGOathBladeTuning::GhostStrength);
		if (ARPGSpellFXManager* FX = InMode != EMode::Sweep ? ARPGSpellFXManager::Get(World) : nullptr)
		{
			FX->AttachLight(Blade->Root, Look.Color * 3.f, InMode == EMode::Fall ? 90.f : 25.f, InMode == EMode::Fall ? 700.f : 300.f);
		}
	}
	return Blade;
}

void ARPGOathBlade::Fall(UWorld* World, const FRPGSpellCast& Blow, const FRPGGhostLook& Look, const AActor& Prey)
{
	using namespace RPGOathBladeTuning;
	const FVector Ground = Prey.GetActorLocation() * FVector(1.0, 1.0, 0.0);
	ARPGOathBlade* Blade = Make(World, EMode::Fall, Ground + FVector(0.f, 0.f, FallHeight), Look, FallScale);
	if (!Blade)
	{
		return;
	}
	Blade->Spell = Blow;
	Blade->Target = &Prey;
	// Point first.
	Blade->Pivot->SetRelativeRotation(FRotator(-90.f, 0.f, 0.f));
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
	{
		FX->Telegraph(Ground, Blow.Row.Radius, Look.Color * 4.f, FallSeconds);
	}
}

void ARPGOathBlade::Sweep(UWorld* World, const FVector& Center, const FVector& Direction, float Reach, float Arc, bool bBackhand, const FRPGGhostLook& Look)
{
	using namespace RPGOathBladeTuning;
	ARPGOathBlade* Blade = Make(World, EMode::Sweep, FVector(Center.X, Center.Y, BladeHeight), Look, FMath::Clamp(Reach * 0.75f / ModelLength, 0.8f, 4.f));
	if (!Blade)
	{
		return;
	}
	const float Half = FMath::Min(Arc, 340.f) * 0.5f;
	const float Yaw = static_cast<float>(Direction.Rotation().Yaw);
	Blade->StartYaw = Yaw + (bBackhand ? Half : -Half);
	Blade->EndYaw = Yaw + (bBackhand ? -Half : Half);
	Blade->Pivot->SetRelativeLocation(FVector(Reach * 0.25f, 0.f, 0.f));
	Blade->SetActorRotation(FRotator(0.f, Blade->StartYaw, 0.f));
}

ARPGOathBlade* ARPGOathBlade::Orbit(const FRPGSpellCast& Blow, const FRPGGhostLook& Look, AActor& InBearer, int32 Index, int32 Count)
{
	ARPGOathBlade* Blade = Make(InBearer.GetWorld(), EMode::Orbit, InBearer.GetActorLocation(), Look, 0.95f);
	if (Blade)
	{
		Blade->Spell = Blow;
		Blade->Bearer = &InBearer;
		Blade->StartYaw = 360.f * Index / FMath::Max(1, Count);
		// Out on the circle and lying along it.
		Blade->Pivot->SetRelativeLocation(FVector(RPGOathBladeTuning::OrbitRadius, -RPGOathBladeTuning::ModelLength * 0.45f, 0.f));
		Blade->Pivot->SetRelativeRotation(FRotator(0.f, 90.f, 0.f));
	}
	return Blade;
}

void ARPGOathBlade::Keep(const FRPGSpellCast& Blow, float Seconds)
{
	Spell = Blow;
	Until = FMath::Max(Until, Age + Seconds);
}

void ARPGOathBlade::Tick(float DeltaSeconds)
{
	using namespace RPGOathBladeTuning;
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	switch (Mode)
	{
	case EMode::Fall:
		TickFall(DeltaSeconds);
		break;
	case EMode::Orbit:
		TickOrbit(DeltaSeconds);
		break;
	case EMode::Stuck:
		Pivot->SetRelativeScale3D(FVector(Size * FMath::Clamp((StuckSeconds - Age) / (StuckSeconds * 0.4f), 0.01f, 1.f)));
		if (Age >= StuckSeconds)
		{
			Destroy();
		}
		break;
	default:
	{
		const float Alpha = FMath::Clamp(Age / SweepSeconds, 0.f, 1.f);
		SetActorRotation(FRotator(0.f, FMath::Lerp(StartYaw, EndYaw, FMath::InterpEaseOut(0.f, 1.f, Alpha, 2.f)), 0.f));
		if (Age >= SweepSeconds + 0.06f)
		{
			Destroy();
		}
		break;
	}
	}
}

void ARPGOathBlade::TickFall(float DeltaSeconds)
{
	using namespace RPGOathBladeTuning;
	const float Alpha = FMath::Clamp(Age / FallSeconds, 0.f, 1.f);
	FVector Location = GetActorLocation();
	if (const AActor* Prey = Target.Get())
	{
		Location.X = Prey->GetActorLocation().X;
		Location.Y = Prey->GetActorLocation().Y;
	}
	// The grip stops as high as the blade is long, less the part that goes into the ground.
	const float Rest = ModelLength * Size * 0.85f;
	Location.Z = FMath::Lerp(FallHeight, Rest, Alpha * Alpha);
	SetActorLocation(Location);
	if (Alpha < 1.f)
	{
		return;
	}
	Mode = EMode::Stuck;
	Age = 0.f;
	const FVector Ground(Location.X, Location.Y, 0.0);
	URPGEventSubsystem::PlayCue(this, TEXT("BossSlam"));
	RPGMeleeCombat::Slam(Spell, GetWorld(), Ground, FVector::ForwardVector);
}

void ARPGOathBlade::TickOrbit(float DeltaSeconds)
{
	using namespace RPGOathBladeTuning;
	AActor* Center = Bearer.Get();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Center);
	if (!Health || !Health->IsAlive() || Age >= Until)
	{
		Destroy();
		return;
	}
	const FVector Middle = Center->GetActorLocation();
	SetActorLocationAndRotation(FVector(Middle.X, Middle.Y, BladeHeight), FRotator(0.f, StartYaw + OrbitDegreesPerSecond * Age, 0.f));
	Pivot->SetRelativeScale3D(FVector(Size * FMath::Clamp(FMath::Min(Age, Until - Age) / OrbitFade, 0.01f, 1.f)));

	const FVector Blade = FVector(Middle.X, Middle.Y, BladeHeight) + GetActorForwardVector() * OrbitRadius;
	for (const TWeakObjectPtr<AActor>& Found : RPGSpellCombat::FindTargets(GetWorld(), Blade, OrbitReach))
	{
		AActor* Victim = Found.Get();
		float& Ready = NextHit.FindOrAdd(Found, 0.f);
		if (Victim && Age >= Ready)
		{
			Ready = Age + OrbitHitInterval;
			RPGSpellCombat::Hit(Spell, Victim, RPGSpellCombat::HitPoint(Blade, *Victim), RPGSpellCombat::MakeKnockback(Middle, *Victim, Spell.Row.Knockback, GetActorRightVector()));
		}
	}
}
