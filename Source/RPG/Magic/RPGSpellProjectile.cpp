#include "Magic/RPGSpellProjectile.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGTerrain.h"
#include "Crafting/RPGWandFX.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "Magic/RPGMeleeComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "GameFramework/Actor.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGSpellProjectileTuning
{
	/** Thin, so that shots slip past prop corners even when the spell looks large. */
	constexpr float WallRadius = 14.f;
	constexpr float EnemyRadius = 26.f;
	/** Spells with a larger radius explode when they run out of range instead of fizzling. */
	constexpr float ExplosiveRadius = 120.f;
	/** Merged wands throw bigger things. */
	constexpr float FusedSize = 1.3f;
	constexpr float PayloadDamage = 0.85f;
	/** Within this many radii of a big blast of their own, the caster is thrown back by it. */
	constexpr float ShockReach = 1.5f;

	constexpr float HomingReach = 620.f;
	constexpr float HomingDegreesPerSecond = 420.f;
	/** For what goes through everything. */
	constexpr int32 PierceAll = 40;

	constexpr float SplitDamage = 0.4f;
	constexpr float SplitRange = 600.f;
	constexpr float SplitDegrees = 32.f;

	constexpr int32 Echoes = 2;
	constexpr float EchoInterval = 0.4f;
	constexpr float EchoDamage = 0.5f;

	/** Caught by the mage. */
	constexpr float CatchDistance = 70.f;
	/** Slows down towards the turning point and speeds up on the way back. */
	constexpr float TurnSpeed = 0.35f;
	constexpr float ReturnSpeed = 1.25f;

	/** Eruptions of a furrow overlap a little. */
	constexpr float FurrowStep = 0.95f;
	constexpr int32 FurrowReleases = 3;

	constexpr float BoneLength = 95.f;
	constexpr float ArmLength = 105.f;
	constexpr float TendonWidth = 9.f;
	/** Knives fly straight, everything larger spins. */
	constexpr float ThrownDegreesPerSecond = 1400.f;
}

int32 ARPGSpellProjectile::LiveCount = 0;

ARPGSpellProjectile::ARPGSpellProjectile()
{
	PrimaryActorTick.bCanEverTick = true;

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(RPGSpellProjectileTuning::EnemyRadius);
	Collision->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Collision->SetCollisionObjectType(ECC_RPGProjectile);
	Collision->SetCollisionResponseToAllChannels(ECR_Ignore);
	Collision->SetGenerateOverlapEvents(false);
	Collision->SetCanEverAffectNavigation(false);
	RootComponent = Collision;
}

void ARPGSpellProjectile::BeginPlay()
{
	Super::BeginPlay();
	++LiveCount;
}

void ARPGSpellProjectile::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LiveCount = FMath::Max(0, LiveCount - 1);
	Super::EndPlay(EndPlayReason);
}

ARPGSpellProjectile* ARPGSpellProjectile::Launch(UWorld* World, const FRPGSpellCast& InSpell, const FVector& Location, const FVector& InDirection,
	AActor* Ignored, bool bSecondary)
{
	if (!World || LiveCount >= (bSecondary ? MaxLiveSecondary : MaxLive))
	{
		return nullptr;
	}

	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGSpellProjectile* Projectile = World->SpawnActor<ARPGSpellProjectile>(Location, InDirection.Rotation(), Parameters);
	if (Projectile)
	{
		if (Ignored)
		{
			Projectile->Passed.Add(Ignored);
		}
		Projectile->bTendon = !bSecondary && InSpell.Row.Body == ERPGSpellBody::Arm;
		Projectile->bSmall = bSecondary;
		Projectile->Path = InSpell.Row.Path;
		// The scattered bolts of the hive hunt, the shot that carries them flies straight. Thrown swords and shields hunt instead of coming back.
		const bool bCanHunt = Projectile->Path == ERPGSpellPath::Straight
			|| (Projectile->Path == ERPGSpellPath::Returning && InSpell.Row.Family != ERPGWeaponFamily::Wand);
		if (bSecondary && bCanHunt && InSpell.Row.Twist == ERPGSpellTwist::HomingShards)
		{
			Projectile->Path = ERPGSpellPath::Homing;
		}
		const bool bPierceAll = Projectile->Path == ERPGSpellPath::Returning || InSpell.Row.Twist == ERPGSpellTwist::Pierce;
		Projectile->PiercesLeft = bPierceAll ? RPGSpellProjectileTuning::PierceAll : InSpell.Row.Pierces + InSpell.Pierces;
		Projectile->ReleasesLeft = Projectile->Path == ERPGSpellPath::Straight || Projectile->Path == ERPGSpellPath::Homing ? 1 + FMath::Min(1, Projectile->PiercesLeft) : 2;
		// Tells the sound which wand it came from.
		Projectile->Tags.Add(InSpell.Row.Id);
		Projectile->Begin(InSpell, InDirection);
	}
	return Projectile;
}

void ARPGSpellProjectile::Begin(const FRPGSpellCast& InSpell, const FVector& InDirection)
{
	Spell = InSpell;
	Direction = InDirection.GetSafeNormal2D();
	const float Fused = Spell.GetPayloadCount() > 0 ? RPGSpellProjectileTuning::FusedSize : 1.f;
	BodySize = FMath::Clamp(Spell.Row.Radius * 0.32f, 24.f, 150.f) * Fused;
	// Safety net. The range normally ends the flight long before this.
	SetLifeSpan(8.f);
	BuildVisual();
}

void ARPGSpellProjectile::BuildThrownWeapon(float Scale)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = Data ? Data->FindItem(Spell.WandId) : nullptr;
	Thrown = NewObject<USceneComponent>(this);
	Thrown->SetMobility(EComponentMobility::Movable);
	Thrown->SetupAttachment(RootComponent);
	Thrown->SetRelativeScale3D(FVector(Scale));
	Thrown->RegisterComponent();
	// A merged weapon throws the look of the whole. Splinters, and echoes that no weapon threw, are plain.
	RPGWeaponModel::AddThrown(*this, *Thrown, Weapon ? Weapon->GetLookId() : FName(), Spell.Row.Family, bSmall || !Weapon);
}

void ARPGSpellProjectile::BuildVisual()
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	if (!FX)
	{
		return;
	}

	const bool bFused = Spell.GetPayloadCount() > 0;
	const float Scale = bFused ? RPGSpellProjectileTuning::FusedSize : 1.f;
	const bool bHeavy = Spell.Row.Radius >= RPGSpellProjectileTuning::ExplosiveRadius;
	if (Path == ERPGSpellPath::Furrow)
	{
		// Only dirt and flames that run ahead of the eruptions.
		FX->AttachProjectile(RootComponent, Spell.Look, FMath::Clamp(Spell.Row.Radius * 0.7f, 40.f, 120.f), ERPGFXBody::Rush);
		FX->AttachLight(RootComponent, Spell.Look.LightColor(), 120.f, 700.f);
		return;
	}

	switch (Spell.Row.Body)
	{
	case ERPGSpellBody::Nail:
		FX->AttachProjectile(RootComponent, Spell.Look, 17.f * Scale, ERPGFXBody::IceShard);
		break;
	case ERPGSpellBody::Fly:
		FX->AttachProjectile(RootComponent, Spell.Look, 9.f * Scale, ERPGFXBody::Dart);
		break;
	case ERPGSpellBody::Bone:
		Model = RPGWandFX::AddGore(this, TEXT("SM_Gore_Bone"), RPGSpellProjectileTuning::BoneLength * Scale);
		FX->AttachProjectile(RootComponent, Spell.Look, BodySize, Model ? ERPGFXBody::Halo : ERPGFXBody::IceShard);
		break;
	case ERPGSpellBody::Arm:
		Model = RPGWandFX::AddGore(this, TEXT("SM_Gore_Arm"), RPGSpellProjectileTuning::ArmLength * Scale);
		FX->AttachProjectile(RootComponent, Spell.Look, BodySize, Model ? ERPGFXBody::Halo : ERPGFXBody::Skull);
		break;
	case ERPGSpellBody::Arrow:
		FX->AttachProjectile(RootComponent, Spell.Look, 30.f * Scale, ERPGFXBody::Arrow);
		break;
	case ERPGSpellBody::Sword:
	case ERPGSpellBody::Shield:
	case ERPGSpellBody::Knife:
		BuildThrownWeapon(Scale);
		FX->AttachProjectile(RootComponent, Spell.Look, BodySize * 0.8f, ERPGFXBody::Halo);
		break;
	default:
		FX->AttachProjectile(RootComponent, Spell.Look, BodySize);
		break;
	}
	if (bFused && !Model)
	{
		// The other half burns around the first, so that both can be read in flight.
		FX->AttachProjectile(RootComponent, FRPGFXLook(Spell.Look.Second), BodySize * 0.9f, ERPGFXBody::Halo);
	}
	const bool bDim = !bHeavy && !bFused;
	FX->AttachLight(RootComponent, Spell.Look.LightColor(), bDim ? 45.f : 240.f, bDim ? 500.f : 1100.f);
	FX->AttachNiagara(Spell.Row.TravelFX, RootComponent);
}

void ARPGSpellProjectile::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFinished)
	{
		return;
	}
	if (Path == ERPGSpellPath::Furrow)
	{
		TickFurrow(DeltaSeconds);
	}
	else
	{
		TickFlight(DeltaSeconds);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// In the air

void ARPGSpellProjectile::TickFlight(float DeltaSeconds)
{
	if (Path == ERPGSpellPath::Homing)
	{
		Steer(DeltaSeconds);
	}

	const FVector Start = GetActorLocation();
	const AActor* Thrower = Spell.Caster.Get();
	float Speed = Spell.Row.Speed;
	float Remaining = Spell.Row.Range - Travelled;
	if (bComingBack)
	{
		if (!Thrower)
		{
			bFinished = true;
			Destroy();
			return;
		}
		const FVector Home = Thrower->GetActorLocation() - Start;
		Remaining = static_cast<float>(Home.Size2D());
		if (Remaining <= RPGSpellProjectileTuning::CatchDistance)
		{
			bFinished = true;
			Destroy();
			return;
		}
		Direction = Home.GetSafeNormal2D();
		Speed *= RPGSpellProjectileTuning::ReturnSpeed;
	}
	else if (Path == ERPGSpellPath::Returning)
	{
		const float Progress = FMath::Clamp(Travelled / FMath::Max(1.f, Spell.Row.Range), 0.f, 1.f);
		Speed *= FMath::Lerp(1.f, RPGSpellProjectileTuning::TurnSpeed, Progress * Progress);
	}
	const float Step = FMath::Max(0.f, FMath::Min(Speed * DeltaSeconds, Remaining));
	FVector End = RPGTerrain::Follow(this, Start, Start + Direction * Step);

	// On the way back it slips past the props, or it could get stuck behind one.
	FHitResult Wall;
	const bool bWall = !bComingBack && RPGSpellCombat::SweepWorld(GetWorld(), Start, End,
		FCollisionShape::MakeSphere(RPGSpellProjectileTuning::WallRadius), Thrower, Wall);
	if (bWall)
	{
		End = Wall.Location;
		RPGSpellCombat::StrikeWorld(Spell, GetWorld(), End, Direction, 40.f, 90.f, RPGSpellCombat::GetForce(Spell, 0.f), &Wall);
	}

	for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargetsOnLine(GetWorld(), Start, End, RPGSpellProjectileTuning::EnemyRadius))
	{
		AActor* Victim = Target.Get();
		if (!Victim || Passed.Contains(Target))
		{
			continue;
		}
		// Burst on the near side of the body, at flight height.
		FVector Contact = RPGSpellCombat::HitPoint(Start, *Victim);
		Contact.Z = Start.Z;
		if (PiercesLeft <= 0)
		{
			Explode(Contact, Victim);
			return;
		}
		--PiercesLeft;
		// Whoever stands in the blast has had its share of this projectile.
		Passed.Append(RPGSpellCombat::FindTargets(GetWorld(), Contact, Spell.Row.Radius));
		Passed.AddUnique(Victim);
		Impact(Contact, Victim);
	}

	if (bWall && Path == ERPGSpellPath::Returning)
	{
		SetActorLocation(End);
		TurnBack();
		return;
	}
	if (bWall)
	{
		Explode(End, nullptr);
		return;
	}

	SetActorLocation(End);
	Travelled += Step;
	if (Model)
	{
		if (Spell.Row.Body == ERPGSpellBody::Bone)
		{
			Model->AddLocalRotation(FRotator(0.f, 1100.f * DeltaSeconds, 0.f));
		}
		else if (Thrower && bTendon)
		{
			RPGWandFX::BloodStream(GetWorld(), Thrower->GetActorLocation() + FVector(0.f, 0.f, 15.f), End, RPGSpellProjectileTuning::TendonWidth, 0.05f);
		}
	}

	if (Thrown && Spell.Row.Body != ERPGSpellBody::Knife)
	{
		Thrown->AddRelativeRotation(FRotator(0.f, RPGSpellProjectileTuning::ThrownDegreesPerSecond * DeltaSeconds, 0.f));
	}

	if (!bComingBack && Travelled >= Spell.Row.Range - 1.f)
	{
		if (Path == ERPGSpellPath::Returning)
		{
			TurnBack();
		}
		else
		{
			Explode(End, nullptr);
		}
	}
}

void ARPGSpellProjectile::Steer(float DeltaSeconds)
{
	TArray<const AActor*> Ignored;
	for (const TWeakObjectPtr<AActor>& Known : Passed)
	{
		Ignored.Add(Known.Get());
	}
	const AActor* Prey = RPGSpellCombat::FindNearest(GetWorld(), GetActorLocation(), RPGSpellProjectileTuning::HomingReach, Ignored);
	const FVector Wanted = Prey ? (Prey->GetActorLocation() - GetActorLocation()).GetSafeNormal2D() : FVector::ZeroVector;
	if (Wanted.IsNearlyZero())
	{
		return;
	}
	const FRotator Turned = FMath::RInterpConstantTo(Direction.Rotation(), Wanted.Rotation(), DeltaSeconds, RPGSpellProjectileTuning::HomingDegreesPerSecond);
	Direction = Turned.Vector().GetSafeNormal2D();
	SetActorRotation(Direction.Rotation());
}

void ARPGSpellProjectile::TurnBack()
{
	bComingBack = true;
	Passed.Reset();
	PiercesLeft = RPGSpellProjectileTuning::PierceAll;
	ReleasePayloads(GetActorLocation(), nullptr);
}

void ARPGSpellProjectile::Impact(const FVector& Location, AActor* DirectHit)
{
	RPGSpellCombat::ShowBlast(Spell, GetWorld(), Location, Spell.Row.Radius, Spell.GetPayloadCount() > 0 ? 1.35f : 1.f);
	if (DirectHit && Spell.Row.Radius < RPGSpellProjectileTuning::ExplosiveRadius)
	{
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Shake(0.18f);
		}
	}
	const AActor* Thrower = Spell.Caster.Get();
	if (!bSmall && Thrower && Spell.Row.Recoil > 0.f && FVector::Dist2D(Thrower->GetActorLocation(), Location) < Spell.Row.Radius * RPGSpellProjectileTuning::ShockReach)
	{
		if (URPGMeleeComponent* Body = Thrower->FindComponentByClass<URPGMeleeComponent>())
		{
			Body->ThrowBack(Spell, &Location);
		}
	}
	// The hit may destroy the enemy.
	const TWeakObjectPtr<AActor> WeakHit(DirectHit);
	RPGSpellCombat::HitArea(Spell, GetWorld(), Location, Spell.Row.Radius, Direction, DirectHit);
	ReleasePayloads(Location, WeakHit.Get());
}

void ARPGSpellProjectile::ReleasePayloads(const FVector& Location, AActor* DirectHit)
{
	if (Spell.GetPayloadCount() == 0 || ReleasesLeft <= 0)
	{
		return;
	}
	--ReleasesLeft;
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Location, Direction, RPGSpellProjectileTuning::PayloadDamage, DirectHit, 6);
	}
	// The payloads had colours of their own.
	RPGSpellCombat::RememberLook(Spell, GetWorld());
}

void ARPGSpellProjectile::Explode(const FVector& Location, AActor* DirectHit)
{
	bFinished = true;
	const TWeakObjectPtr<AActor> WeakHit(DirectHit);
	// The end always releases them, whatever was flown through before.
	ReleasesLeft = FMath::Max(1, ReleasesLeft);
	Impact(Location, DirectHit);
	if (Spell.bSplits)
	{
		Split(Location, WeakHit.Get());
	}
	if (Spell.Row.Twist == ERPGSpellTwist::Echo && Spell.GetPayloadCount() > 0)
	{
		ScheduleEchoes(Location);
	}
	Destroy();
}

void ARPGSpellProjectile::Split(const FVector& Location, AActor* DirectHit)
{
	FRPGSpellCast Shard = Spell;
	Shard.Payloads.Reset();
	Shard.bSplits = false;
	Shard.Pierces = 0;
	Shard.SpellPower *= RPGSpellProjectileTuning::SplitDamage;
	Shard.Row.Radius *= 0.6f;
	Shard.Row.Range = RPGSpellProjectileTuning::SplitRange;
	for (const float Side : { -1.f, 1.f })
	{
		if (RPGSpellCombat::SpendBudget(GetWorld(), 1.f))
		{
			Launch(GetWorld(), Shard, Location, Direction.RotateAngleAxis(Side * RPGSpellProjectileTuning::SplitDegrees, FVector::UpVector), DirectHit, true);
		}
	}
}

void ARPGSpellProjectile::ScheduleEchoes(const FVector& Location) const
{
	FRPGSpellCast Echo = Spell;
	Echo.SpellPower *= RPGSpellProjectileTuning::EchoDamage;
	const TWeakObjectPtr<UWorld> WeakWorld(GetWorld());
	const FVector Forward = Direction;
	for (int32 Index = 1; Index <= RPGSpellProjectileTuning::Echoes; ++Index)
	{
		FTimerHandle Handle;
		GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakWorld, Echo, Location, Forward]()
		{
			UWorld* World = WeakWorld.Get();
			if (!World)
			{
				return;
			}
			RPGSpellCombat::RememberLook(Echo, World);
			RPGSpellCombat::ShowBlast(Echo, World, Location, Echo.Row.Radius, 1.f);
			RPGSpellCombat::HitArea(Echo, World, Location, Echo.Row.Radius, Forward);
			for (int32 Payload = 0; Payload < Echo.GetPayloadCount(); ++Payload)
			{
				RPGSpellCombat::CastPayload(Echo, Payload, World, Location, Forward, RPGSpellProjectileTuning::PayloadDamage);
			}
		}), RPGSpellProjectileTuning::EchoInterval * Index, false);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Along the ground

void ARPGSpellProjectile::TickFurrow(float DeltaSeconds)
{
	const FVector Start = GetActorLocation();
	const float Step = FMath::Min(Spell.Row.Speed * DeltaSeconds, Spell.Row.Range - Travelled);
	FVector End = RPGTerrain::Follow(this, Start, Start + Direction * FMath::Max(0.f, Step));

	FHitResult Wall;
	const bool bWall = RPGSpellCombat::SweepWorld(GetWorld(), Start, End, FCollisionShape::MakeSphere(RPGSpellProjectileTuning::WallRadius),
		Spell.Caster.Get(), Wall);
	if (bWall)
	{
		End = Wall.Location;
		RPGSpellCombat::StrikeWorld(Spell, GetWorld(), End, Direction, 40.f, 90.f, RPGSpellCombat::GetForce(Spell, 0.f), &Wall);
	}
	SetActorLocation(End);
	Travelled += Step;

	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const bool bGround = !Events || Events->HasFloor(End);
	const float Spacing = FMath::Max(40.f, Spell.Row.Radius * RPGSpellProjectileTuning::FurrowStep);
	// Never more than a few in one frame, however long that frame was.
	for (int32 Guard = 0; bGround && Guard < 3 && Travelled >= NextEruption; ++Guard)
	{
		// Each at its own place, also when one step covers two of them.
		const FVector Spot = End - Direction * FMath::Max(0.f, Travelled - NextEruption);
		NextEruption += Spacing;
		Erupt(RPGTerrain::Drop(this, FVector(Spot.X, Spot.Y, 0.0)));
	}

	if (bWall || !bGround || Travelled >= Spell.Row.Range - 1.f)
	{
		bFinished = true;
		Destroy();
	}
}

void ARPGSpellProjectile::Erupt(const FVector& Ground)
{
	RPGSpellCombat::StrikeWorld(Spell, GetWorld(), Ground, FVector::ZeroVector, Spell.Row.Radius, 360.f, RPGSpellCombat::GetForce(Spell, Spell.Row.Radius));
	if (Spell.Row.Element == ERPGElement::Physical && Spell.Look.Element == ERPGElement::Physical && Spell.Row.Body != ERPGSpellBody::Blood)
	{
		// Steel does not make crystals grow. It splits the road.
		RPGMeleeFX::Split(GetWorld(), Ground - Direction * Spell.Row.Radius * 0.5f, Direction, Spell.Row.Radius * 1.1f, Spell.Row.Radius * 1.5f, Spell.Look);
	}
	else
	{
		RPGWandFX::Eruption(GetWorld(), Ground, Spell.Row.Radius, Spell.Look);
	}
	for (const TWeakObjectPtr<AActor>& Target : RPGSpellCombat::FindTargets(GetWorld(), Ground, Spell.Row.Radius))
	{
		AActor* Victim = Target.Get();
		// One furrow hurts everyone once, although its eruptions overlap.
		if (!Victim || Passed.Contains(Target))
		{
			continue;
		}
		Passed.Add(Target);
		RPGSpellCombat::Hit(Spell, Victim, RPGSpellCombat::HitPoint(Ground, *Victim), RPGSpellCombat::MakeKnockback(Ground, *Victim, Spell.Row.Knockback, Direction));
	}

	// The payloads come out at the first, the middle and the last third.
	const float Spacing = FMath::Max(40.f, Spell.Row.Radius * RPGSpellProjectileTuning::FurrowStep);
	const int32 Expected = FMath::Max(1, FMath::FloorToInt(Spell.Row.Range / Spacing));
	const int32 Every = FMath::Max(1, Expected / RPGSpellProjectileTuning::FurrowReleases);
	if (Eruptions++ % Every == Every / 2)
	{
		ReleasesLeft = 1;
		ReleasePayloads(Ground + FVector(0.f, 0.f, 60.f), nullptr);
	}
}
