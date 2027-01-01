#include "Enemies/RPGEnemyHazard.h"

#include "Components/StaticMeshComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInterface.h"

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
