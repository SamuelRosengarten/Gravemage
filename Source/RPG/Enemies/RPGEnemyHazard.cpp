#include "Enemies/RPGEnemyHazard.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace RPGEnemyHazardTuning
{
	constexpr float FallTime = 0.5f;
	constexpr float FallHeight = 1500.f;
	constexpr float RiseTime = 0.08f;
	constexpr float HoldTime = 0.35f;
	constexpr float SinkTime = 0.25f;
	constexpr int32 SpikeCount = 5;
	constexpr int32 RingSegments = 28;
	constexpr float RingHeight = 45.f;
	constexpr float RingHalfWidth = 22.f;
	/** Of something thrown. It hangs in the air for long enough to be seen coming. */
	constexpr float FlightTime = 0.95f;
	constexpr float FlightHeight = 380.f;
	constexpr float BodyHeight = 110.f;
	/** Thorns bite this often, and for the first time only after this long. */
	constexpr float ThornBite = 0.7f;
	constexpr float SproutInterval = 0.07f;
	constexpr float WebFlight = 0.7f;
	constexpr float WebHeight = 260.f;
	constexpr float WebFade = 0.6f;
	/** Share of the walking speed that is left inside. */
	constexpr float WebSpeed = 0.42f;
	const FLinearColor Silk(0.75f, 0.72f, 0.82f);
	constexpr int32 WebSpokes = 13;
	constexpr int32 WebRings = 6;
	constexpr float WebThread = 3.2f;
	/** Above the ground, so that the grass does not swallow it. */
	constexpr float WebLift = 15.f;
	/** Of a falling gallows: share of its warning in which it rises, how long it falls, how long it lies there and how long it sinks. */
	constexpr float GallowsRise = 0.4f;
	constexpr float GallowsFall = 0.42f;
	constexpr float GallowsLies = 1.6f;
	constexpr float GallowsSinks = 0.6f;
	/** The arm of the model reaches to one side. This brings its middle onto the lane. */
	constexpr float GallowsAside = -58.f;
	constexpr int32 GallowsKinds = 3;
	/** A chain is out at once and takes longer to come back. */
	constexpr float HookReturns = 0.4f;
	constexpr float HookHeight = 55.f;
}

ARPGEnemyHazard::ARPGEnemyHazard()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Telegraph = CreateDefaultSubobject<URPGEnemyTelegraphComponent>(TEXT("Telegraph"));
	Telegraph->SetupAttachment(Root);
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnHazard(UWorld* World, const FVector& Location)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters SpawnParameters;
	SpawnParameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ARPGEnemyHazard>(Location, FRotator::ZeroRotator, SpawnParameters);
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnCircle(UWorld* World, ERPGEnemyHazardStyle InStyle, const FRPGEnemyAttack& InAttack,
	const FVector& Location, float InRadius, float InDelay)
{
	ARPGEnemyHazard* Hazard = SpawnHazard(World, Location);
	if (Hazard)
	{
		Hazard->Style = InStyle;
		Hazard->Attack = InAttack;
		Hazard->Radius = InRadius;
		Hazard->Delay = InDelay;
		Hazard->Telegraph->ShowCircle(Location, InRadius, InDelay, InAttack.Color);
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnShockwave(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location,
	float StartRadius, float InMaxRadius, float InSpeed)
{
	ARPGEnemyHazard* Hazard = SpawnHazard(World, Location);
	if (Hazard)
	{
		Hazard->Style = ERPGEnemyHazardStyle::Shockwave;
		Hazard->Attack = InAttack;
		Hazard->Radius = StartRadius;
		Hazard->MaxRadius = InMaxRadius;
		Hazard->RingSpeed = InSpeed;
		if (ARPGFXField* Field = Hazard->GetArt())
		{
			Hazard->AddFront(*Field);
			Hazard->PlaceFront(*Field);
			return Hazard;
		}
		for (int32 Index = 0; Index < RPGEnemyHazardTuning::RingSegments; ++Index)
		{
			// Alternating brightness makes the motion of the ring readable.
			const FLinearColor Color = InAttack.Color * (Index % 2 == 0 ? 1.5f : 0.7f);
			Hazard->Shapes.Add(RPGEnemyCombat::AddShape(Hazard, Hazard->Root, ERPGEnemyShape::Cube, Color));
		}
		Hazard->PlaceRing();
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnBlow(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
	float InRadius, float InDelay, const TSharedRef<bool>& Contact)
{
	ARPGEnemyHazard* Hazard = SpawnCircle(World, ERPGEnemyHazardStyle::Blow, InAttack, Location, InRadius, InDelay);
	if (Hazard)
	{
		Hazard->Origin = InOrigin;
		Hazard->SharedContact = Contact;
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnThrown(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
	float InRadius, float InDelay, FName InVisualId)
{
	ARPGEnemyHazard* Hazard = SpawnCircle(World, ERPGEnemyHazardStyle::Thrown, InAttack, Location, InRadius, InDelay);
	if (Hazard)
	{
		Hazard->Origin = InOrigin;
		Hazard->VisualId = InVisualId;
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnWeb(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
	float InRadius, float InDelay, float Seconds)
{
	ARPGEnemyHazard* Hazard = SpawnCircle(World, ERPGEnemyHazardStyle::Web, InAttack, Location, InRadius, InDelay);
	if (Hazard)
	{
		Hazard->Origin = InOrigin;
		Hazard->StayTime = Seconds;
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnLane(UWorld* World, ERPGEnemyHazardStyle InStyle, const FRPGEnemyAttack& InAttack, const FVector& Location,
	const FVector& InDirection, float InLength, float InHalfWidth, float InDelay, const TSharedRef<bool>& Contact, const TSharedPtr<bool>& InCaught)
{
	ARPGEnemyHazard* Hazard = SpawnHazard(World, Location);
	if (Hazard)
	{
		Hazard->Style = InStyle;
		Hazard->Attack = InAttack;
		Hazard->LaneDirection = InDirection.GetSafeNormal2D();
		Hazard->LaneLength = InLength;
		Hazard->Radius = InHalfWidth;
		Hazard->Delay = InDelay;
		Hazard->SharedContact = Contact;
		Hazard->Caught = InCaught;
		Hazard->Telegraph->ShowLane(Location, Hazard->LaneDirection, InLength, InHalfWidth, InDelay, InAttack.Color);
	}
	return Hazard;
}

ARPGEnemyHazard* ARPGEnemyHazard::SpawnThorns(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location,
	float InStartRadius, float EndRadius, float Seconds)
{
	ARPGEnemyHazard* Hazard = SpawnHazard(World, Location);
	if (Hazard)
	{
		Hazard->Style = ERPGEnemyHazardStyle::Thorns;
		Hazard->Attack = InAttack;
		Hazard->Radius = Hazard->ThornsFrom = InStartRadius;
		Hazard->MaxRadius = EndRadius;
		Hazard->Delay = FMath::Max(0.1f, Seconds);
		if (ARPGFXField* Field = Hazard->GetArt())
		{
			Hazard->AddFront(*Field);
			return Hazard;
		}
		for (int32 Index = 0; Index < RPGEnemyHazardTuning::RingSegments; ++Index)
		{
			Hazard->Shapes.Add(RPGEnemyCombat::AddShape(Hazard, Hazard->Root, ERPGEnemyShape::Cube, InAttack.Color * (Index % 2 == 0 ? 1.f : 0.5f)));
		}
		Hazard->PlaceRing();
	}
	return Hazard;
}

ARPGFXField* ARPGEnemyHazard::GetArt() const
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	return Field && Field->HasArt() ? Field : nullptr;
}

void ARPGEnemyHazard::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Elapsed += DeltaSeconds;
	if (Style == ERPGEnemyHazardStyle::Shockwave)
	{
		TickShockwave(DeltaSeconds);
	}
	else if (Style == ERPGEnemyHazardStyle::Thorns)
	{
		TickThorns(DeltaSeconds);
	}
	else if (Style == ERPGEnemyHazardStyle::Web)
	{
		TickWeb();
	}
	else if (IsLane())
	{
		TickLane();
	}
	else
	{
		TickCircle();
	}
}

void ARPGEnemyHazard::BeginStrike()
{
	bStruck = true;

	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	if (Target.IsValidTarget() && !(SharedContact && *SharedContact))
	{
		// Forgiving: the player's centre has to be inside, give or take a third of the body.
		const FVector Away = Target.Pawn->GetActorLocation() - GetActorLocation();
		if (Away.Size2D() <= Radius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f)
		{
			if (SharedContact)
			{
				*SharedContact = true;
			}
			// An arm pushes away from the one it belongs to.
			RPGEnemyCombat::HitTarget(Target, Attack, Style == ERPGEnemyHazardStyle::Blow ? Target.Pawn->GetActorLocation() - Origin : Away);
		}
	}
	if (Style == ERPGEnemyHazardStyle::Thrown && Faller)
	{
		// The body is a tree of components, which goes with the actor a moment later.
		Faller->SetVisibility(false, true);
	}

	if (ARPGFXField* Field = GetArt())
	{
		const float StandTime = RPGEnemyHazardTuning::RiseTime + RPGEnemyHazardTuning::HoldTime;
		if (Style == ERPGEnemyHazardStyle::Eruption)
		{
			RPGFX::Eruption(*Field, GetActorLocation(), Radius, Attack.Element, StandTime);
		}
		else if (Style == ERPGEnemyHazardStyle::Blow)
		{
			RPGFX::Cut(*Field, Origin, GetActorLocation(), Radius, Attack.Element);
			Field->Shake(0.25f);
		}
		else if (Style == ERPGEnemyHazardStyle::Thrown)
		{
			RPGFX::Crash(*Field, GetActorLocation(), Radius, Attack.Element);
		}
		else
		{
			if (Faller)
			{
				Faller->DestroyComponent();
				Faller = nullptr;
			}
			RPGFX::Crash(*Field, GetActorLocation(), Radius, Attack.Element);
		}
		return;
	}

	if (Style == ERPGEnemyHazardStyle::Eruption)
	{
		const FLinearColor Dark = Attack.Color * 0.6f;
		for (int32 Index = 0; Index < RPGEnemyHazardTuning::SpikeCount; ++Index)
		{
			UStaticMeshComponent* Spike = RPGEnemyCombat::AddShape(this, Root, ERPGEnemyShape::Cone, Index == 0 ? Attack.Color : Dark);
			const float Angle = 360.f * Index / (RPGEnemyHazardTuning::SpikeCount - 1) + FMath::FRandRange(-20.f, 20.f);
			const FVector Offset = Index == 0 ? FVector::ZeroVector : FRotator(0.f, Angle, 0.f).Vector() * (Radius * 0.55f);
			Spike->SetRelativeLocationAndRotation(Offset, FRotator(0.f, Angle, 0.f));
			Spike->SetRelativeScale3D(FVector(0.01f));
			Shapes.Add(Spike);
		}
	}
}

void ARPGEnemyHazard::TickFaller()
{
	namespace Tuning = RPGEnemyHazardTuning;

	ARPGFXField* Field = GetArt();
	if (!Field)
	{
		return;
	}
	if (!Faller)
	{
		UStaticMesh* Crystal = nullptr;
		UMaterialInterface* Ice = nullptr;
		if (Attack.Element == ERPGElement::Frost)
		{
			Crystal = Cast<UStaticMesh>(ARPGFXField::LoadArt(TEXT("SM_FX_Crystal")));
			Ice = Cast<UMaterialInterface>(ARPGFXField::LoadArt(TEXT("M_FX_Ice")));
		}
		if (Ice)
		{
			// An icicle, point first. Lit and solid, so it catches the lights of the place.
			UStaticMeshComponent* Icicle = RPGEnemyCombat::AddShape(this, Root, ERPGEnemyShape::Cone, Attack.Color);
			if (Crystal)
			{
				Icicle->SetStaticMesh(Crystal);
			}
			Icicle->SetMaterial(0, Ice);
			Icicle->SetRelativeRotation(FRotator(180.f, 0.f, 0.f));
			Icicle->SetRelativeScale3D(FVector(Radius * 0.7f, Radius * 0.7f, Radius * 1.9f) / 100.f);
			Faller = Icicle;
			Field->Attach(Faller, ERPGFXBody::Halo, FRPGFXLook(Attack.Element), Radius);
		}
		else
		{
			Faller = NewObject<USceneComponent>(this);
			Faller->SetupAttachment(Root);
			Faller->RegisterComponent();
			Field->Attach(Faller, Attack.Element == ERPGElement::Nature ? ERPGFXBody::Blob : ERPGFXBody::Boulder, FRPGFXLook(Attack.Element), Radius * 0.9f);
		}
	}

	// Slants in a little, because a drop along the line of sight would look like standing still.
	const float Remaining = FMath::Clamp((Delay - Elapsed) / Tuning::FallTime, 0.f, 1.f);
	Faller->SetRelativeLocation(FVector(0.f, Remaining * Tuning::FallHeight * 0.22f, Remaining * Tuning::FallHeight + Radius * 0.45f));
}

void ARPGEnemyHazard::TickThrown()
{
	namespace Tuning = RPGEnemyHazardTuning;

	const float Flight = FMath::Min(Tuning::FlightTime, Delay);
	const float Alpha = (Elapsed - (Delay - Flight)) / Flight;
	if (Alpha < 0.f)
	{
		return;
	}
	if (!Faller)
	{
		Faller = NewObject<USceneComponent>(this);
		Faller->SetupAttachment(Root);
		Faller->RegisterComponent();
		Body = NewObject<URPGVisualComponent>(this);
		Body->SetupAttachment(Faller);
		// Turns around its middle, not around its feet.
		Body->SetRelativeLocation(FVector(0.f, 0.f, -Tuning::BodyHeight * 0.5f));
		Body->RegisterComponent();
		Body->InitVisual(VisualId, Tuning::BodyHeight, Attack.Color);
	}
	const float Along = FMath::Min(Alpha, 1.f);
	FVector Offset = FMath::Lerp(Origin - GetActorLocation(), FVector(0.f, 0.f, Tuning::BodyHeight * 0.4f), Along);
	Offset.Z += 4.f * Tuning::FlightHeight * Along * (1.f - Along);
	Faller->SetRelativeLocationAndRotation(Offset, FRotator(-540.f * Along, static_cast<float>((GetActorLocation() - Origin).Rotation().Yaw), 0.f));
}

void ARPGEnemyHazard::StrikeLane()
{
	bStruck = true;

	const FVector Start = GetActorLocation();
	const FVector End = Start + LaneDirection * LaneLength;
	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	if (Target.IsValidTarget() && !(SharedContact && *SharedContact)
		&& RPGEnemyCombat::DistanceToSegment2D(Target.Pawn->GetActorLocation(), Start, End) <= Radius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f)
	{
		if (SharedContact)
		{
			*SharedContact = true;
		}
		// Out of the lane by the shorter way, and a little along it.
		const FVector Across(-LaneDirection.Y, LaneDirection.X, 0.0);
		const double Side = FVector::DotProduct(Target.Pawn->GetActorLocation() - Start, Across) >= 0.0 ? 1.0 : -1.0;
		const float Applied = RPGEnemyCombat::HitTarget(Target, Attack, LaneDirection * 0.6 + Across * Side);
		if (Caught && Applied > 0.f)
		{
			*Caught = true;
		}
	}

	ARPGFXField* Field = GetArt();
	if (!Field || Style == ERPGEnemyHazardStyle::Hook)
	{
		return;
	}
	const int32 Steps = FMath::Max(2, FMath::RoundToInt32(LaneLength / (Radius * 1.7f)));
	for (int32 Index = 0; Index < Steps; ++Index)
	{
		const FVector Spot = Start + LaneDirection * LaneLength * (Index + 0.5f) / Steps;
		if (Style == ERPGEnemyHazardStyle::Cleave && Index == Steps / 2)
		{
			RPGFX::Slam(*Field, Spot, Radius * 1.25f, Attack.Element);
			continue;
		}
		RPGFX::Smoke(*Field, Spot + FVector(0.f, 0.f, 25.f), Radius * 0.9f, 3, ERPGFXRamp::Smoke, 0.65f);
		RPGFX::Debris(*Field, Spot, 5, 950.f, 19.f, Style == ERPGEnemyHazardStyle::Gallows ? ERPGFXRamp::Bark : ERPGFXRamp::Rock);
		RPGFX::Debris(*Field, Spot, 3, 800.f, 13.f, ERPGFXRamp::Blood);
	}
	if (Style == ERPGEnemyHazardStyle::Gallows)
	{
		// The head of it lands hardest.
		RPGFX::Crash(*Field, Start + LaneDirection * LaneLength * 0.85f, Radius * 0.9f, Attack.Element);
	}
}

void ARPGEnemyHazard::TickLane()
{
	namespace Tuning = RPGEnemyHazardTuning;

	if (!bStruck && Elapsed >= Delay)
	{
		StrikeLane();
	}
	const float Since = Elapsed - Delay;
	if (Style == ERPGEnemyHazardStyle::Gallows)
	{
		TickGallows();
		if (Since >= Tuning::GallowsLies + Tuning::GallowsSinks)
		{
			Destroy();
		}
		return;
	}
	if (Style == ERPGEnemyHazardStyle::Hook && bStruck)
	{
		// Whoever caught somebody draws the chain from now on.
		const float Out = 1.f - Since / Tuning::HookReturns;
		if (Out <= 0.f || (Caught && *Caught))
		{
			Destroy();
			return;
		}
		if (!Chain)
		{
			Chain = NewObject<URPGEnemyRopeComponent>(this);
			Chain->SetupAttachment(Root);
			Chain->RegisterComponent();
			Chain->SetChain(true);
		}
		const FVector Lift(0.f, 0.f, Tuning::HookHeight);
		Chain->Draw(GetActorLocation() + Lift * 2.4f, GetActorLocation() + Lift * Out + LaneDirection * LaneLength * Out, 45.f * (1.f - Out));
		return;
	}
	if (Since >= 0.5f)
	{
		Destroy();
	}
}

void ARPGEnemyHazard::TickGallows()
{
	namespace Tuning = RPGEnemyHazardTuning;

	if (!Faller)
	{
		Faller = NewObject<USceneComponent>(this);
		Faller->SetupAttachment(Root);
		Faller->RegisterComponent();
		UStaticMeshComponent* Frame = RPGEnemyCombat::AddShape(this, Faller, ERPGEnemyShape::Cube, Attack.Color * 0.4f);
		const FString Name = FString::Printf(TEXT("SM_GallowsGate_GallowsArm%d"), FMath::RandRange(1, Tuning::GallowsKinds));
		const FString Package = TEXT("/Game/Environment/GallowsGate") / Name;
		UStaticMesh* Model = FPackageName::DoesPackageExist(Package) ? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name)) : nullptr;
		if (Model)
		{
			Frame->SetStaticMesh(Model);
			for (int32 Slot = 0; Slot < Model->GetStaticMaterials().Num(); ++Slot)
			{
				Frame->SetMaterial(Slot, Model->GetMaterial(Slot));
			}
			Frame->SetCastShadow(true);
			const float Scale = LaneLength / FMath::Max(100.f, static_cast<float>(Model->GetBoundingBox().Max.Z));
			Frame->SetRelativeScale3D(FVector(Scale));
			Frame->SetRelativeLocation(FVector(0.f, Tuning::GallowsAside * Scale, 0.f));
		}
		else
		{
			Frame->SetRelativeScale3D(FVector(0.35f, Radius * 1.4f / 100.f, LaneLength / 100.f));
			Frame->SetRelativeLocation(FVector(0.f, 0.f, LaneLength * 0.5f));
		}
		if (ARPGFXField* Field = GetArt())
		{
			RPGFX::Smoke(*Field, GetActorLocation() + FVector(0.f, 0.f, 20.f), 80.f, 4, ERPGFXRamp::Smoke, 0.6f);
			RPGFX::Debris(*Field, GetActorLocation(), 7, 700.f, 17.f, ERPGFXRamp::Rock);
		}
	}

	const float Fall = FMath::Min(Tuning::GallowsFall, Delay * 0.4f);
	const float Rise = FMath::Clamp(Elapsed / FMath::Max(0.05f, Delay * Tuning::GallowsRise), 0.f, 1.f);
	const float Down = FMath::Clamp((Elapsed - (Delay - Fall)) / Fall, 0.f, 1.f);
	const float Since = Elapsed - Delay;
	float Height = -LaneLength * FMath::Square(1.f - Rise);
	// It creaks backwards before it goes. Once it is down it springs up again a little.
	float Angle = 88.f * Down * Down - 5.f * FMath::Sin(Rise * UE_PI) * (1.f - Down);
	if (Since > 0.f)
	{
		Angle -= 5.f * FMath::Max(0.f, 1.f - Since / 0.3f) * FMath::Abs(FMath::Sin(Since * 21.f));
		Height = -160.f * FMath::Clamp((Since - Tuning::GallowsLies) / Tuning::GallowsSinks, 0.f, 1.f);
	}
	Faller->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Height), FRotator(-Angle, LaneDirection.Rotation().Yaw, 0.f));
}

void ARPGEnemyHazard::TickWeb()
{
	namespace Tuning = RPGEnemyHazardTuning;

	if (Elapsed < Delay)
	{
		const float Flight = FMath::Min(Tuning::WebFlight, Delay);
		const float Alpha = (Elapsed - (Delay - Flight)) / Flight;
		if (Alpha < 0.f)
		{
			return;
		}
		if (!Faller)
		{
			Faller = NewObject<USceneComponent>(this);
			Faller->SetupAttachment(Root);
			Faller->RegisterComponent();
			// A ball of silk with loose threads around it
			UMaterialInterface* Sheet = RPGEnemyCombat::LoadStageMaterial(TEXT("MI_web"));
			for (int32 Index = 0; Index < (Sheet ? 2 : 1); ++Index)
			{
				UStaticMeshComponent* Ball = RPGEnemyCombat::AddShape(this, Faller, ERPGEnemyShape::Sphere, Tuning::Silk * 0.6f);
				Ball->SetRelativeScale3D(FVector(1.25f, 1.f, 1.f) * Radius * (Index == 0 ? 0.3f : 0.42f) / 100.f);
				if (Index == 1)
				{
					Ball->SetMaterial(0, Sheet);
				}
			}
		}
		Faller->SetRelativeRotation(FRotator(-720.f * Alpha, (GetActorLocation() - Origin).Rotation().Yaw, 0.f));
		FVector Offset = FMath::Lerp(Origin - GetActorLocation(), FVector(0.f, 0.f, 20.f), Alpha);
		Offset.Z += 4.f * Tuning::WebHeight * Alpha * (1.f - Alpha);
		Faller->SetRelativeLocation(Offset);
		return;
	}
	if (!bStruck)
	{
		bStruck = true;
		SpreadWeb();
	}

	const float Left = Delay + StayTime - Elapsed;
	if (Left <= 0.f)
	{
		Destroy();
		return;
	}
	if (Left < Tuning::WebFade)
	{
		// Shrinks into itself
		Root->SetWorldScale3D(FVector(FMath::Max(0.05f, Left / Tuning::WebFade), FMath::Max(0.05f, Left / Tuning::WebFade), 1.f));
	}
	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	if (Target.IsValidTarget() && FVector::Dist2D(Target.Pawn->GetActorLocation(), GetActorLocation()) < Radius * 0.92f)
	{
		RPGEnemyCombat::HoldBack(Target, Tuning::WebSpeed);
	}
}

void ARPGEnemyHazard::SpreadWeb()
{
	if (Faller)
	{
		// Destroying the parent alone would leave the ball lying here
		TArray<USceneComponent*> Parts;
		Faller->GetChildrenComponents(true, Parts);
		for (USceneComponent* Part : Parts)
		{
			Part->DestroyComponent();
		}
		Faller->DestroyComponent();
		Faller = nullptr;
	}
	Telegraph->HideTelegraph();
	if (ARPGFXField* Field = GetArt())
	{
		RPGFX::Smoke(*Field, GetActorLocation() + FVector(0.f, 0.f, 20.f), Radius * 0.7f, 5, ERPGFXRamp::White, 0.35f);
	}
	// Threads from a centre and rings that sag between them. No two webs are the same.
	namespace Tuning = RPGEnemyHazardTuning;
	UInstancedStaticMeshComponent* Web = NewObject<UInstancedStaticMeshComponent>(this);
	Web->SetupAttachment(Root);
	Web->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Web->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Web->SetCastShadow(false);
	Web->SetAffectDistanceFieldLighting(false);
	Web->SetVisibleInRayTracing(false);
	Web->RegisterComponent();
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/MI_Prop.MI_Prop")))
	{
		UMaterialInstanceDynamic* Thread = UMaterialInstanceDynamic::Create(Paint, this);
		Thread->SetVectorParameterValue(TEXT("Tint"), Tuning::Silk);
		Web->SetMaterial(0, Thread);
	}

	const auto AddThread = [Web](const FVector& From, const FVector& To, float Width)
	{
		const FVector Way = To - From;
		Web->AddInstance(FTransform(Way.Rotation(), (From + To) * 0.5f, FVector(Way.Size() + Width, Width, Width * 0.5f) / 100.f));
	};
	TArray<FVector, TInlineAllocator<Tuning::WebSpokes>> Ends;
	const float Turn = FMath::FRandRange(0.f, 360.f);
	for (int32 Spoke = 0; Spoke < Tuning::WebSpokes; ++Spoke)
	{
		const float Yaw = Turn + (Spoke + FMath::FRandRange(-0.25f, 0.25f)) * 360.f / Tuning::WebSpokes;
		Ends.Add(FRotator(0.f, Yaw, 0.f).Vector() * Radius * FMath::FRandRange(0.88f, 1.1f));
	}
	const FVector Lift(0.f, 0.f, Tuning::WebLift);
	for (int32 Spoke = 0; Spoke < Tuning::WebSpokes; ++Spoke)
	{
		const FVector& End = Ends[Spoke];
		const FVector& Next = Ends[(Spoke + 1) % Tuning::WebSpokes];
		AddThread(Lift, FVector(End.X, End.Y, 3.f), Tuning::WebThread);
		for (int32 Ring = 1; Ring <= Tuning::WebRings; ++Ring)
		{
			// Some threads have torn
			if (Ring > 2 && FMath::FRand() < 0.1f)
			{
				continue;
			}
			const float Out = 0.9f * Ring / Tuning::WebRings;
			const FVector Middle = (End + Next) * 0.5f * Out * 0.9f + Lift;
			AddThread(End * Out + Lift, Middle, Tuning::WebThread * 0.75f);
			AddThread(Middle, Next * Out + Lift, Tuning::WebThread * 0.75f);
		}
	}
}

void ARPGEnemyHazard::TickCircle()
{
	namespace Tuning = RPGEnemyHazardTuning;

	if (Style == ERPGEnemyHazardStyle::Thrown && !bStruck)
	{
		TickThrown();
	}
	if (Style == ERPGEnemyHazardStyle::Falling && !bStruck && Elapsed >= Delay - Tuning::FallTime)
	{
		TickFaller();
	}
	if (!Faller && Style == ERPGEnemyHazardStyle::Falling && !bStruck && Elapsed >= Delay - Tuning::FallTime)
	{
		if (Shapes.IsEmpty())
		{
			Shapes.Add(RPGEnemyCombat::AddShape(this, Root, ERPGEnemyShape::Sphere, Attack.Color * 1.5f));
		}
		const float Remaining = FMath::Clamp((Delay - Elapsed) / Tuning::FallTime, 0.f, 1.f);
		Shapes[0]->SetRelativeLocation(FVector(0.f, 0.f, Remaining * Tuning::FallHeight + Radius * 0.3f));
		Shapes[0]->SetRelativeScale3D(FVector(Radius * 0.9f / 100.f));
	}

	if (!bStruck)
	{
		if (Elapsed >= Delay)
		{
			BeginStrike();
		}
		return;
	}

	const float Since = Elapsed - Delay;
	if (Since >= Tuning::RiseTime + Tuning::HoldTime + Tuning::SinkTime)
	{
		Destroy();
		return;
	}

	if (Style != ERPGEnemyHazardStyle::Eruption)
	{
		// Splashes outwards and flattens.
		if (!Shapes.IsEmpty())
		{
			const float Alpha = Since / (Tuning::RiseTime + Tuning::HoldTime + Tuning::SinkTime);
			const float Width = Radius * 2.f / 100.f * FMath::Min(1.f, 0.5f + Alpha * 2.f);
			Shapes[0]->SetRelativeLocation(FVector::ZeroVector);
			Shapes[0]->SetRelativeScale3D(FVector(Width, Width, FMath::Max(0.02f, 0.5f * (1.f - Alpha))));
		}
		return;
	}

	const float Rise = Since < Tuning::RiseTime + Tuning::HoldTime
		? FMath::Min(1.f, Since / Tuning::RiseTime)
		: 1.f - (Since - Tuning::RiseTime - Tuning::HoldTime) / Tuning::SinkTime;
	for (int32 Index = 0; Index < Shapes.Num(); ++Index)
	{
		const float Height = (Index == 0 ? 2.2f : 1.4f) * Radius * FMath::Max(Rise, 0.02f);
		const float Width = (Index == 0 ? 0.7f : 0.5f) * Radius / 100.f;
		const FVector Location = Shapes[Index]->GetRelativeLocation();
		Shapes[Index]->SetRelativeLocation(FVector(Location.X, Location.Y, Height * 0.5f));
		Shapes[Index]->SetRelativeScale3D(FVector(Width, Width, Height / 100.f));
	}
}

void ARPGEnemyHazard::AddFront(ARPGFXField& Field)
{
	const ERPGFXRamp Ramp = RPGFX::GetHostileRamp(Attack.Element);
	FRPGFXSprite Ring;
	Ring.Sheet = ERPGFXSheet::Telegraph;
	Ring.SetFrames(static_cast<int32>(ERPGFXMark::ShockFront), 1);
	Ring.SetRamps(Ramp, Ramp);
	Ring.bFlat = true;
	Ring.Lifetime = 0.f;
	// Gone as soon as the hazard is.
	Ring.Follow = Root.Get();
	Ring.Glow = 1.15f;
	Ring.Cover = 0.75f;
	Ring.Importance = ERPGFXImportance::Key;
	Front = Field.Spawn(Ring);
}

void ARPGEnemyHazard::PlaceFront(ARPGFXField& Field)
{
	if (FRPGFXSprite* Ring = Field.Find(Front))
	{
		// Room for the crest outside of the radius
		Ring->SetSize((Radius + RPGEnemyHazardTuning::RingHalfWidth + 6.f) * 2.f);
		Ring->ProgressStart = Ring->ProgressEnd = Radius;
		Ring->Opacity = FMath::Clamp((MaxRadius - Radius) / 200.f, 0.05f, 1.f);
	}
	if (Elapsed >= NextFlames)
	{
		// More of them as the ring grows, but never enough to hide the way through.
		NextFlames = Elapsed + 0.05f;
		RPGFX::FrontFlames(Field, GetActorLocation(), Radius, RingSpeed, Attack.Element, FMath::Clamp(FMath::RoundToInt32(Radius / 170.f), 2, 7));
	}
}

void ARPGEnemyHazard::PlaceRing()
{
	namespace Tuning = RPGEnemyHazardTuning;

	const float Fade = IsThorns() ? 1.f : FMath::Clamp((MaxRadius - Radius) / 200.f, 0.05f, 1.f);
	const float SegmentLength = UE_TWO_PI * Radius / Tuning::RingSegments;
	for (int32 Index = 0; Index < Shapes.Num(); ++Index)
	{
		const float Angle = 360.f * Index / Tuning::RingSegments;
		const FRotator Facing(0.f, Angle, 0.f);
		const FVector Scale(Tuning::RingHalfWidth * 2.f / 100.f, SegmentLength / 100.f, Tuning::RingHeight * Fade / 100.f);
		Shapes[Index]->SetRelativeTransform(FTransform(Facing, Facing.Vector() * Radius + FVector(0.f, 0.f, Tuning::RingHeight * Fade * 0.5f), Scale));
	}
}

void ARPGEnemyHazard::TickThorns(float DeltaSeconds)
{
	namespace Tuning = RPGEnemyHazardTuning;

	Radius = FMath::Lerp(ThornsFrom, MaxRadius, FMath::Min(1.f, Elapsed / Delay));

	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	const FVector Inwards = Target.Pawn ? GetActorLocation() - Target.Pawn->GetActorLocation() : FVector::ZeroVector;
	if (Target.IsValidTarget() && Inwards.Size2D() > Radius + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f)
	{
		TimeOutside += DeltaSeconds;
		if (TimeOutside >= Tuning::ThornBite)
		{
			TimeOutside = 0.f;
			RPGEnemyCombat::HitTarget(Target, Attack, Inwards);
		}
	}
	else
	{
		TimeOutside = 0.f;
	}

	ARPGFXField* Field = GetArt();
	if (!Field)
	{
		PlaceRing();
		return;
	}
	if (FRPGFXSprite* Ring = Field->Find(Front))
	{
		Ring->SetSize((Radius + Tuning::RingHalfWidth + 6.f) * 2.f);
		Ring->ProgressStart = Ring->ProgressEnd = Radius;
	}
	if (Elapsed >= NextFlames)
	{
		NextFlames = Elapsed + Tuning::SproutInterval;
		// Steps of the golden angle fill the ring evenly, however long it stands.
		const FVector Direction = FRotator(0.f, FMath::Fmod(137.508f * Sprouts++, 360.f), 0.f).Vector();
		RPGFX::Sprout(*Field, ERPGFXSheet::Roots, GetActorLocation() + Direction * (Radius + FMath::FRandRange(70.f, 150.f)),
			FMath::FRandRange(180.f, 250.f), ERPGFXRamp::Bark, RPGFX::GetHostileRamp(Attack.Element), 0.f, 2.4f);
	}
}

void ARPGEnemyHazard::TickShockwave(float DeltaSeconds)
{
	const float PreviousRadius = Radius;
	Radius += RingSpeed * DeltaSeconds;

	const FRPGEnemyTarget Target = RPGEnemyCombat::FindTarget(this);
	if (!bContactUsed && Target.IsValidTarget())
	{
		const FVector Away = Target.Pawn->GetActorLocation() - GetActorLocation();
		const float Distance = static_cast<float>(Away.Size2D());
		const float Reach = RPGEnemyHazardTuning::RingHalfWidth + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.4f;
		if (Distance >= PreviousRadius - Reach && Distance <= Radius + Reach)
		{
			// Dashing through the front counts as dodged, even if the dash ends on top of it.
			bContactUsed = true;
			RPGEnemyCombat::HitTarget(Target, Attack, Away);
		}
	}

	if (Radius >= MaxRadius)
	{
		Destroy();
		return;
	}
	if (ARPGFXField* Field = GetArt())
	{
		PlaceFront(*Field);
		return;
	}
	PlaceRing();
}
