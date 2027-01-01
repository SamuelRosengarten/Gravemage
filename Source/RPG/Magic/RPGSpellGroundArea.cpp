#include "Magic/RPGSpellGroundArea.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "GameFramework/PlayerController.h"
#include "Magic/RPGSpellFXManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace RPGSpellAreaTuning
{
	constexpr float MinTickInterval = 0.05f;
	constexpr float FieldHeight = 95.f;
	constexpr int32 FieldShards = 12;
	constexpr float FieldGrowTime = 0.25f;
	/** The burst when a field closes, relative to one tick. */
	constexpr float FieldBurstDamage = 3.f;
	constexpr float FieldBurstKnockback = 2.f;
	/** Damage ticks only nudge. The smooth pull does the real work. */
	constexpr float FieldTickKnockback = 0.3f;
	constexpr float HeavyPullScale = 0.12f;

	constexpr float FallTime = 0.62f;
	constexpr int32 MaxRocks = 5;
	/** Meteors scatter within this many impact radii. */
	constexpr float Scatter = 1.9f;

	/** Payload damage by what the field releases. */
	constexpr float FieldShotDamage = 0.6f;
	constexpr float FieldPulseDamage = 0.45f;
	constexpr float FieldAreaDamage = 0.75f;
	constexpr float MeteorShardDamage = 0.35f;
	constexpr float MeteorPayloadDamage = 0.55f;

	constexpr float ConvergingScatter = 0.5f;
	/** Stronger collapse for each enemy inside, up to this many. */
	constexpr float ConvergencePerEnemy = 0.3f;
	constexpr int32 ConvergenceEnemies = 6;

	constexpr float AftershockDelay = 0.45f;
	constexpr float AftershockDamage = 0.5f;
}

int32 ARPGSpellGroundArea::LiveCount = 0;

ARPGSpellGroundArea::ARPGSpellGroundArea()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);
}

void ARPGSpellGroundArea::BeginPlay()
{
	Super::BeginPlay();
	++LiveCount;
}

void ARPGSpellGroundArea::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LiveCount = FMath::Max(0, LiveCount - 1);
	Super::EndPlay(EndPlayReason);
}

ARPGSpellGroundArea* ARPGSpellGroundArea::Open(UWorld* World, const FRPGSpellCast& InSpell, const FVector& GroundLocation, bool bSecondary)
{
	if (!World || LiveCount >= (bSecondary ? MaxLiveSecondary : MaxLive))
	{
		return nullptr;
	}

	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGSpellGroundArea* Area = World->SpawnActor<ARPGSpellGroundArea>(GroundLocation, FRotator::ZeroRotator, Parameters);
	if (Area)
	{
		// Tells the sound which wand it came from.
		Area->Tags.Add(InSpell.Row.Id);
		Area->Begin(InSpell);
	}
	return Area;
}

void ARPGSpellGroundArea::Begin(const FRPGSpellCast& InSpell)
{
	Spell = InSpell;
	bBombardment = Spell.Row.Count > 1;
	if (bBombardment)
	{
		BeginBombardment();
	}
	else
	{
		BeginField();
	}
	NextPayload.Init(0.35f, Spell.GetPayloadCount());
	OpenPayloadAreas();
}

void ARPGSpellGroundArea::OpenPayloadAreas()
{
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		if ((*Spell.Payloads)[Index].Shape == ERPGSpellShape::GroundArea)
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), GetActorLocation(), FVector::ForwardVector, RPGSpellAreaTuning::FieldAreaDamage);
		}
	}
}

void ARPGSpellGroundArea::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (bBombardment)
	{
		TickBombardment(DeltaSeconds);
	}
	else
	{
		TickField(DeltaSeconds);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Field

void ARPGSpellGroundArea::BeginField()
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (!FX)
	{
		return;
	}

	const float Radius = Spell.Row.Radius;
	RPGSpellCombat::RememberLook(Spell, GetWorld());
	const FLinearColor& Color = Spell.Row.Color;
	const FLinearColor CoreColor = Spell.Row.Element == ERPGElement::Void ? FLinearColor(0.f, 0.f, 0.f) : ARPGSpellFXManager::Hot(Color);

	VoidCore = FX->AddMesh(this, ERPGFXShape::Sphere, ERPGFXSurface::Core, CoreColor, FVector(1.f));
	VoidShell = FX->AddMesh(this, ERPGFXShape::Sphere, ERPGFXSurface::Glow, ARPGSpellFXManager::Bright(Color, 0.7f), FVector(1.f));
	GroundDisc = FX->AddMesh(this, ERPGFXShape::Cylinder, ERPGFXSurface::Glow, ARPGSpellFXManager::Bright(Color, 0.12f), FVector(1.f));
	GroundDisc->SetRelativeLocation(FVector(0.f, 0.f, 3.f));
	for (int32 Index = 0; Index < RPGSpellAreaTuning::FieldShards; ++Index)
	{
		const float Size = FMath::FRandRange(14.f, 30.f);
		const bool bGlowing = Index % 3 != 0;
		Shards.Add(FX->AddMesh(this, ERPGFXShape::Cube, bGlowing ? ERPGFXSurface::Core : ERPGFXSurface::Solid,
			bGlowing ? ARPGSpellFXManager::Hot(Color) : FLinearColor(0.02f, 0.01f, 0.03f), FVector(Size * 2.4f, Size * 0.6f, Size * 0.6f)));
	}

	if (Spell.Look.IsFused())
	{
		if (ARPGFXField* Field = ARPGFXField::Get(this))
		{
			Field->Fuse(this, Spell.Look.Second);
		}
	}

	FX->AttachLight(VoidCore, Color, 420.f, Radius * 3.f);
	FX->AttachNiagara(Spell.Row.TravelFX, RootComponent);
	FX->Shockwave(GetActorLocation(), Radius, Color, 40.f, 0.4f);
	FX->Shake(0.5f);
}

void ARPGSpellGroundArea::TickField(float DeltaSeconds)
{
	if (Age >= Spell.Row.Duration)
	{
		EndField();
		return;
	}

	PullTargets(DeltaSeconds);
	TickPayloads();

	// Catches up after a long frame without ever running away.
	const float Interval = FMath::Max(RPGSpellAreaTuning::MinTickInterval, Spell.Row.TickInterval);
	for (int32 Guard = 0; Guard < 4 && Age >= NextTick; ++Guard)
	{
		NextTick += Interval;
		RPGSpellCombat::HitArea(Spell, GetWorld(), GetActorLocation(), Spell.Row.Radius, FVector::ForwardVector, nullptr, 1.f,
			RPGSpellAreaTuning::FieldTickKnockback);
		if (Spell.Row.Element == ERPGElement::Nature)
		{
			// Roots grope around for whoever is inside.
			const FVector2D Offset = FMath::RandPointInCircle(Spell.Row.Radius * 0.85f);
			RPGWandFX::Eruption(GetWorld(), GetActorLocation() + FVector(Offset.X, Offset.Y, 0.0), 75.f, Spell.Look, 0.f);
		}
	}

	const float Radius = Spell.Row.Radius;
	const float Grow = FMath::InterpEaseOut(0.f, 1.f, FMath::Clamp(Age / RPGSpellAreaTuning::FieldGrowTime, 0.f, 1.f), 3.f);
	const float Pulse = 1.f + 0.07f * FMath::Sin(Age * 21.f);
	const float CoreSize = Radius * 0.34f * Grow * Pulse;
	const FVector CoreLocation(0.f, 0.f, RPGSpellAreaTuning::FieldHeight);
	if (VoidCore && VoidShell && GroundDisc)
	{
		VoidCore->SetRelativeLocation(CoreLocation);
		VoidCore->SetRelativeScale3D(FVector(FMath::Max(1.f, CoreSize) / 100.f));
		VoidShell->SetRelativeLocation(CoreLocation);
		VoidShell->SetRelativeScale3D(FVector(FMath::Max(1.f, CoreSize * 1.35f) / 100.f));
		const float DiscSize = FMath::Max(1.f, Radius * 2.f * Grow) / 100.f;
		GroundDisc->SetRelativeScale3D(FVector(DiscSize, DiscSize, 0.02f));
	}

	// Rubble spirals inwards: each shard repeats its own trip from the rim to the core.
	for (int32 Index = 0; Index < Shards.Num(); ++Index)
	{
		const float Trip = FMath::Frac(Age * 0.75f + static_cast<float>(Index) / Shards.Num());
		const float Distance = Radius * FMath::Lerp(1.f, 0.16f, Trip * Trip) * Grow;
		const float Degrees = 137.5f * Index + Age * 220.f + Trip * 260.f;
		const float Radians = FMath::DegreesToRadians(Degrees);
		const FVector Offset(FMath::Cos(Radians) * Distance, FMath::Sin(Radians) * Distance, FMath::Lerp(15.f, RPGSpellAreaTuning::FieldHeight, Trip));
		Shards[Index]->SetRelativeLocationAndRotation(Offset, FRotator(20.f * Trip, Degrees + 90.f, Age * 300.f));
	}

	if (Age >= NextPulse)
	{
		NextPulse = Age + 0.16f;
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			const FLinearColor PulseColor = ++Pulses % 2 == 0 ? FRPGFXLook::ElementColor(Spell.Look.Second) : Spell.Row.Color;
			FX->Implosion(GetActorLocation() + CoreLocation, Radius, PulseColor, Spell.GetPayloadCount() > 0 ? 8 : 5, 0.32f);
		}
	}
}

void ARPGSpellGroundArea::TickPayloads()
{
	const FVector Center = GetActorLocation() + FVector(0.f, 0.f, RPGSpellAreaTuning::FieldHeight);
	for (int32 Index = 0; Index < NextPayload.Num(); ++Index)
	{
		const FRPGSpellRow& Payload = (*Spell.Payloads)[Index];
		if (Age < NextPayload[Index] || Payload.Shape == ERPGSpellShape::GroundArea)
		{
			continue;
		}
		NextPayload[Index] = Age + RPGSpellCombat::GetPayloadInterval(Payload);
		if (Payload.Shape == ERPGSpellShape::Projectile || Payload.Shape == ERPGSpellShape::Beam)
		{
			RPGSpellCombat::ShootPayload(Spell, Index, GetWorld(), Center, Spell.Row.Radius * 2.2f, RPGSpellAreaTuning::FieldShotDamage);
		}
		else
		{
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, FVector::ForwardVector, RPGSpellAreaTuning::FieldPulseDamage);
		}
	}
}

void ARPGSpellGroundArea::PullTargets(float DeltaSeconds)
{
	const float PullSpeed = -Spell.Row.Knockback;
	if (PullSpeed <= 0.f)
	{
		return;
	}

	const FVector Center = GetActorLocation();
	const float Reach = Spell.Row.Radius * 1.25f;
	for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(GetWorld(), Center, Reach))
	{
		AActor* Victim = Target.Get();
		if (!Victim)
		{
			continue;
		}
		FVector Inward = Center - Victim->GetActorLocation();
		Inward.Z = 0.0;
		const float Distance = static_cast<float>(Inward.Size());
		const float Stop = 50.f;
		if (Distance <= Stop)
		{
			continue;
		}
		// Stronger near the core, and swept so that nobody is dragged through walls.
		const float Closeness = 1.f - FMath::Clamp(Distance / Reach, 0.f, 1.f);
		const float Heavy = RPGSpellCombat::IsHeavy(Victim) ? RPGSpellAreaTuning::HeavyPullScale : 1.f;
		const float Move = FMath::Min(PullSpeed * (0.45f + 0.55f * Closeness) * Heavy * DeltaSeconds, Distance - Stop);
		Victim->AddActorWorldOffset(Inward / Distance * Move, true);
	}
}

void ARPGSpellGroundArea::EndField()
{
	const FVector Center = GetActorLocation() + FVector(0.f, 0.f, RPGSpellAreaTuning::FieldHeight);
	RPGSpellCombat::RememberLook(Spell, GetWorld());
	RPGSpellCombat::ShowBlast(Spell, GetWorld(), Center, Spell.Row.Radius, 1.2f);

	// The burst always throws outwards, whatever the field did before.
	FRPGSpellCast Burst = Spell;
	Burst.Row.Knockback = FMath::Abs(Spell.Row.Knockback);
	float BurstDamage = RPGSpellAreaTuning::FieldBurstDamage;
	if (Spell.Row.Twist == ERPGSpellTwist::Convergence)
	{
		const int32 Inside = RPGSpellCombat::FindTargets(GetWorld(), GetActorLocation(), Spell.Row.Radius).Num();
		BurstDamage *= 1.f + RPGSpellAreaTuning::ConvergencePerEnemy * FMath::Min(Inside, RPGSpellAreaTuning::ConvergenceEnemies);
	}
	RPGSpellCombat::HitArea(Burst, GetWorld(), GetActorLocation(), Spell.Row.Radius, FVector::ForwardVector, nullptr,
		BurstDamage, RPGSpellAreaTuning::FieldBurstKnockback);
	Destroy();
}

// ---------------------------------------------------------------------------------------------------------------------
// Bombardment

UStaticMeshComponent* ARPGSpellGroundArea::AddBeam(const FVector& Size)
{
	UStaticMeshComponent* Beam = NewObject<UStaticMeshComponent>(this);
	Beam->SetMobility(EComponentMobility::Movable);
	Beam->SetupAttachment(RootComponent);
	Beam->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Beam->SetGenerateOverlapEvents(false);
	Beam->SetCanEverAffectNavigation(false);
	Beam->SetVisibleInRayTracing(false);
	if (!Size.IsNearlyZero())
	{
		// The effects and the gore have loaded all of this long ago.
		Beam->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
		Beam->SetRelativeScale3D(Size / 100.0);
		const TCHAR* const Package = TEXT("/Game/Materials/M_RPG_Surface");
		Beam->SetMaterial(0, FPackageName::DoesPackageExist(Package) ? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_RPG_Surface.M_RPG_Surface"))
			: LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")));
	}
	Beam->RegisterComponent();
	if (UMaterialInstanceDynamic* Wood = Size.IsNearlyZero() ? nullptr : Beam->CreateDynamicMaterialInstance(0))
	{
		Wood->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.15f, 0.075f, 0.035f));
	}
	return Beam;
}

void ARPGSpellGroundArea::BeginBombardment()
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (!FX)
	{
		return;
	}

	RPGSpellCombat::RememberLook(Spell, GetWorld());
	const float RockSize = FMath::Clamp(Spell.Row.Radius * 0.42f, 40.f, 190.f);
	for (int32 Index = 0; Index < RPGSpellAreaTuning::MaxRocks; ++Index)
	{
		// Without an element it is old timber that comes down, and nothing burns.
		const bool bTimber = Spell.Row.Element == ERPGElement::Physical && !Spell.Look.IsFused();
		UStaticMeshComponent* Rock = bTimber ? AddBeam(FVector(RockSize * 2.9f, RockSize * 0.4f, RockSize * 0.4f))
			: FX->AddMesh(this, ERPGFXShape::Cube, ERPGFXSurface::Solid, FLinearColor(0.06f, 0.03f, 0.02f), FVector(RockSize, RockSize * 0.8f, RockSize * 0.9f));
		UStaticMeshComponent* Flame = bTimber ? AddBeam(FVector::ZeroVector) : FX->AddMesh(this, ERPGFXShape::Sphere, ERPGFXSurface::Glow, ARPGSpellFXManager::Bright(Spell.Row.Color, 0.9f),
			FVector(RockSize * 2.6f, RockSize * 1.8f, RockSize * 1.8f));
		Rock->SetVisibility(false);
		Flame->SetVisibility(false);
		Rocks.Add(Rock);
		RockFlames.Add(Flame);
		RockInUse.Add(false);
	}

	FX->AttachNiagara(Spell.Row.TravelFX, RootComponent);
	FX->Telegraph(GetActorLocation(), Spell.Row.Radius * (RPGSpellAreaTuning::Scatter + 0.6f), Spell.Row.Color, RPGSpellAreaTuning::FallTime);
}

void ARPGSpellGroundArea::TickBombardment(float DeltaSeconds)
{
	const float Interval = Spell.Row.Duration / Spell.Row.Count;
	while (MeteorsDropped < Spell.Row.Count && Age >= Interval * MeteorsDropped)
	{
		DropMeteor();
	}

	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	for (int32 Index = Meteors.Num() - 1; Index >= 0; --Index)
	{
		FMeteor& Meteor = Meteors[Index];
		Meteor.Age += DeltaSeconds;
		if (Meteor.Age >= RPGSpellAreaTuning::FallTime)
		{
			const FMeteor Landed = Meteor;
			Meteors.RemoveAt(Index);
			LandMeteor(Landed);
			continue;
		}
		if (Meteor.Rock == INDEX_NONE)
		{
			continue;
		}

		const FVector Path = Meteor.Impact - Meteor.Start;
		const FVector Location = Meteor.Start + Path * (Meteor.Age / RPGSpellAreaTuning::FallTime);
		Rocks[Meteor.Rock]->SetWorldLocationAndRotation(Location, FRotator(Meteor.Age * 620.f, Meteor.Age * 410.f, 0.f));
		RockFlames[Meteor.Rock]->SetWorldLocationAndRotation(Location, Path.Rotation());
		if (FX && Meteor.Age >= Meteor.NextTrail)
		{
			Meteor.NextTrail = Meteor.Age + 0.05f;
			FX->Trail(Location, Path.GetSafeNormal(), Spell.Row.Radius * 0.55f, Spell.Row.Element, Spell.Row.Color);
		}
	}

	TickAftershocks();

	if (MeteorsDropped >= Spell.Row.Count && Meteors.IsEmpty() && Aftershocks.IsEmpty())
	{
		Destroy();
	}
}

FVector ARPGSpellGroundArea::PickImpact() const
{
	const FVector Center = GetActorLocation();
	if (MeteorsDropped == 0)
	{
		return Center;
	}

	const float ScatterRadius = Spell.Row.Radius
		* (Spell.Row.Twist == ERPGSpellTwist::Convergence ? RPGSpellAreaTuning::ConvergingScatter : RPGSpellAreaTuning::Scatter);
	// Half of them hunt, so the storm feels cruel instead of random.
	if (FMath::RandBool())
	{
		const RPGSpellCombat::FTargets Targets = RPGSpellCombat::FindTargets(GetWorld(), Center, ScatterRadius);
		if (Targets.Num() > 0)
		{
			if (const AActor* Victim = Targets[FMath::RandHelper(Targets.Num())].Get())
			{
				const FVector Location = Victim->GetActorLocation();
				return FVector(Location.X, Location.Y, Center.Z);
			}
		}
	}

	const FVector2D Offset = FMath::RandPointInCircle(ScatterRadius);
	return Center + FVector(Offset.X, Offset.Y, 0.0);
}

void ARPGSpellGroundArea::DropMeteor()
{
	FMeteor Meteor;
	Meteor.Impact = PickImpact();
	// The long lens only sees about 20 degrees vertically, so a rock dropped from straight above would be off screen for most
	// of its fall. Starting partway to the camera keeps it in view, looming and slanting in from the upper left or right.
	FVector ViewLocation = Meteor.Impact + FVector(-1350.f, 0.f, 1730.f);
	if (const APlayerController* PC = GetWorld()->GetFirstPlayerController())
	{
		FRotator ViewRotation;
		PC->GetPlayerViewPoint(ViewLocation, ViewRotation);
	}
	const float Side = FMath::FRandRange(130.f, 260.f) * (FMath::RandBool() ? 1.f : -1.f);
	Meteor.Start = Meteor.Impact + (ViewLocation - Meteor.Impact) * 0.45f + FVector(0.f, Side, 130.f);
	++MeteorsDropped;

	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	Meteor.Rock = RockInUse.IndexOfByKey(false);
	if (Meteor.Rock != INDEX_NONE)
	{
		RockInUse[Meteor.Rock] = true;
		Rocks[Meteor.Rock]->SetWorldLocation(Meteor.Start);
		RockFlames[Meteor.Rock]->SetWorldLocation(Meteor.Start);
		Rocks[Meteor.Rock]->SetVisibility(true);
		RockFlames[Meteor.Rock]->SetVisibility(true);
		if (FX)
		{
			FX->AttachLight(RockFlames[Meteor.Rock], Spell.Row.Color, 300.f, 1100.f);
		}
	}
	if (FX)
	{
		FX->Telegraph(Meteor.Impact, Spell.Row.Radius, Spell.Row.Color, RPGSpellAreaTuning::FallTime);
	}
	Meteors.Add(Meteor);
}

void ARPGSpellGroundArea::LandMeteor(const FMeteor& Meteor)
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (Meteor.Rock != INDEX_NONE)
	{
		RockInUse[Meteor.Rock] = false;
		Rocks[Meteor.Rock]->SetVisibility(false);
		RockFlames[Meteor.Rock]->SetVisibility(false);
		if (FX)
		{
			FX->ReleaseLight(RockFlames[Meteor.Rock]);
		}
	}
	RPGSpellCombat::RememberLook(Spell, GetWorld());
	RPGSpellCombat::ShowBlast(Spell, GetWorld(), Meteor.Impact + FVector(0.f, 0.f, 40.f), Spell.Row.Radius, 1.1f);
	RPGSpellCombat::HitArea(Spell, GetWorld(), Meteor.Impact, Spell.Row.Radius, Meteor.Impact - Meteor.Start);

	ReleaseMeteorPayloads(Meteor.Impact);
	if (Spell.Row.Twist == ERPGSpellTwist::Aftershock)
	{
		FAftershock Aftershock;
		Aftershock.Location = Meteor.Impact;
		Aftershock.Time = Age + RPGSpellAreaTuning::AftershockDelay;
		Aftershocks.Add(Aftershock);
	}
}

void ARPGSpellGroundArea::ReleaseMeteorPayloads(const FVector& Location)
{
	const int32 Landed = MeteorsLanded++;
	const FVector Direction = FVector::ForwardVector.RotateAngleAxis(FMath::FRandRange(0.f, 360.f), FVector::UpVector);
	const FVector Center = Location + FVector(0.f, 0.f, 60.f);
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		switch ((*Spell.Payloads)[Index].Shape)
		{
		case ERPGSpellShape::GroundArea:
			// Opened once, with the storm itself.
			break;
		case ERPGSpellShape::Projectile:
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, Direction, RPGSpellAreaTuning::MeteorShardDamage, nullptr, 3);
			break;
		case ERPGSpellShape::Chain:
			if (Landed % 2 == 0)
			{
				RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, Direction, RPGSpellAreaTuning::MeteorPayloadDamage);
			}
			break;
		default:
			if (Landed % 3 == 0)
			{
				RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Location, Direction, RPGSpellAreaTuning::MeteorPayloadDamage);
			}
			break;
		}
	}
}

void ARPGSpellGroundArea::TickAftershocks()
{
	for (int32 Index = Aftershocks.Num() - 1; Index >= 0; --Index)
	{
		if (Age < Aftershocks[Index].Time)
		{
			continue;
		}
		const FVector Location = Aftershocks[Index].Location;
		Aftershocks.RemoveAt(Index);
		const float Radius = Spell.Row.Radius * 0.8f;
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Explosion(Location + FVector(0.f, 0.f, 40.f), Radius, Spell.Look, 0.9f);
		}
		RPGSpellCombat::HitArea(Spell, GetWorld(), Location, Radius, FVector::UpVector, nullptr, RPGSpellAreaTuning::AftershockDamage);
	}
}
