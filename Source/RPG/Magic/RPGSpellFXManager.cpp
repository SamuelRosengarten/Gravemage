#include "Magic/RPGSpellFXManager.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "UObject/ConstructorHelpers.h"

namespace RPGSpellFX
{
	/** Tuned on screen: any brighter and area spells wash the fight out to white. */
	constexpr float GlowScale = 0.5f;

	constexpr int32 MaxMeshes = 260;
	constexpr int32 ShapeCount = static_cast<int32>(ERPGFXShape::Count);
	constexpr int32 SurfaceCount = static_cast<int32>(ERPGFXSurface::Count);

	/** The playable ground is flat at Z = 0. Flat effects float just above it. */
	constexpr float GroundZ = 4.f;
	/** Engine shapes are 100 cm wide with a centred pivot. */
	constexpr float ShapeSize = 100.f;
	/** Rune circle under the mage. */
	constexpr float CastCircleSize = 265.f;
	constexpr float CastCircleSeconds = 0.55f;
	/** Casts are recognised by how close they are to the player. */
	constexpr float CasterReach = 160.f;
	constexpr int32 MaxRememberedLooks = 12;

	/** The hue alone. Hot and Bright versions of a colour have the same one. */
	FVector3f GetHue(const FLinearColor& Color)
	{
		const float Peak = FMath::Max3(Color.R, Color.G, Color.B);
		const float Low = FMath::Min3(Color.R, Color.G, Color.B);
		return FVector3f(Color.R - Low, Color.G - Low, Color.B - Low) / FMath::Max(0.001f, Peak - Low);
	}
}

ARPGSpellFXManager::ARPGSpellFXManager()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	// Hard references, so that packaged builds include these engine assets.
	static ConstructorHelpers::FObjectFinder<UStaticMesh> SphereMesh(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CubeMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> ConeMesh(TEXT("/Engine/BasicShapes/Cone.Cone"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> CylinderMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	ShapeMeshes.Add(SphereMesh.Object);
	ShapeMeshes.Add(CubeMesh.Object);
	ShapeMeshes.Add(ConeMesh.Object);
	ShapeMeshes.Add(CylinderMesh.Object);

	// All three expose a vector parameter named Color.
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> GlowMaterial(TEXT("/Engine/EngineMaterials/EmissiveMeshMaterial.EmissiveMeshMaterial"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> CoreMaterial(TEXT("/Engine/EngineDebugMaterials/LevelColorationUnlitMaterial.LevelColorationUnlitMaterial"));
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> SolidMaterial(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	SurfaceMaterials.Add(GlowMaterial.Object);
	SurfaceMaterials.Add(CoreMaterial.Object);
	SurfaceMaterials.Add(SolidMaterial.Object);

	static ConstructorHelpers::FObjectFinder<UTexture2D> WhiteSquare(TEXT("/Engine/EngineResources/WhiteSquareTexture.WhiteSquareTexture"));
	WhiteTexture = WhiteSquare.Object;
}

void ARPGSpellFXManager::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	Field = ARPGFXField::Get(this);
	ShieldMaterial = Cast<UMaterialInterface>(ARPGFXField::LoadArt(TEXT("M_FX_Shield")));
}

bool ARPGSpellFXManager::HasArt() const
{
	return Field && Field->HasArt();
}

ARPGSpellFXManager* ARPGSpellFXManager::Get(const UObject* WorldContext)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !World->IsGameWorld() || World->bIsTearingDown)
	{
		return nullptr;
	}

	TActorIterator<ARPGSpellFXManager> Existing(World);
	if (Existing)
	{
		return *Existing;
	}

	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ARPGSpellFXManager>(FVector::ZeroVector, FRotator::ZeroRotator, Parameters);
}

FLinearColor ARPGSpellFXManager::Bright(const FLinearColor& Color, float Scale)
{
	return FLinearColor(Color.R * Scale, Color.G * Scale, Color.B * Scale, 1.f);
}

FLinearColor ARPGSpellFXManager::Hot(const FLinearColor& Color)
{
	const float Peak = FMath::Max3(Color.R, Color.G, Color.B);
	return FLinearColor(
		FMath::Lerp(Color.R, Peak, 0.55f) * 2.5f,
		FMath::Lerp(Color.G, Peak, 0.55f) * 2.5f,
		FMath::Lerp(Color.B, Peak, 0.55f) * 2.5f,
		1.f);
}

// ---------------------------------------------------------------------------------------------------------------------
// Pools

void ARPGSpellFXManager::PrepareMesh(UStaticMeshComponent& Mesh)
{
	Mesh.SetMobility(EComponentMobility::Movable);
	Mesh.SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh.SetGenerateOverlapEvents(false);
	Mesh.SetCanEverAffectNavigation(false);
	Mesh.SetCastShadow(false);
	Mesh.SetReceivesDecals(false);
	// The lights carry the glow. Keeping hundreds of short-lived shapes out of Lumen's scene is a large saving.
	Mesh.SetVisibleInRayTracing(false);
	Mesh.SetAffectDynamicIndirectLighting(false);
}

UMaterialInstanceDynamic* ARPGSpellFXManager::MakeMaterial(ERPGFXSurface Surface, UObject* MaterialOuter)
{
	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(SurfaceMaterials[static_cast<int32>(Surface)], MaterialOuter);
	if (Material && Surface == ERPGFXSurface::Glow && WhiteTexture)
	{
		// The engine's additive material multiplies Color by a grid texture. Its parameter has this odd name.
		Material->SetTextureParameterValue(TEXT("LinearColor"), WhiteTexture);
	}
	return Material;
}

int32 ARPGSpellFXManager::AcquireShape(ERPGFXShape Shape, ERPGFXSurface Surface)
{
	int32 Free = INDEX_NONE;
	int32 Oldest = INDEX_NONE;
	float OldestProgress = -1.e6f;
	for (int32 Index = 0; Index < ShapeSlots.Num(); ++Index)
	{
		const FShapeSlot& Slot = ShapeSlots[Index];
		if (!Slot.bActive)
		{
			if (Slot.CurrentShape == Shape && Slot.CurrentSurface == Surface)
			{
				return Index;
			}
			Free = Index;
		}
		else
		{
			const float Progress = Slot.Age / Slot.Particle.Lifetime;
			if (Progress > OldestProgress)
			{
				OldestProgress = Progress;
				Oldest = Index;
			}
		}
	}

	if (ShapeSlots.Num() < RPGSpellFX::MaxMeshes)
	{
		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(this);
		PrepareMesh(*Mesh);
		Mesh->SetVisibility(false);
		Mesh->SetupAttachment(RootComponent);
		Mesh->RegisterComponent();
		Meshes.Add(Mesh);
		MeshMaterials.AddDefaulted(RPGSpellFX::SurfaceCount);
		return ShapeSlots.AddDefaulted();
	}
	return Free != INDEX_NONE ? Free : Oldest;
}

void ARPGSpellFXManager::SpawnShape(const FRPGFXParticle& Particle)
{
	// Solid pieces stay solid, light becomes a sprite.
	if (HasArt() && Particle.Surface != ERPGFXSurface::Solid)
	{
		SpawnSprite(Particle);
		return;
	}

	const int32 Index = AcquireShape(Particle.Shape, Particle.Surface);
	if (Index == INDEX_NONE)
	{
		return;
	}

	FShapeSlot& Slot = ShapeSlots[Index];
	UStaticMeshComponent* Mesh = Meshes[Index];
	const int32 SurfaceIndex = static_cast<int32>(Particle.Surface);
	const int32 MaterialIndex = Index * RPGSpellFX::SurfaceCount + SurfaceIndex;

	if (Slot.CurrentShape != Particle.Shape)
	{
		Slot.CurrentShape = Particle.Shape;
		Mesh->SetStaticMesh(ShapeMeshes[static_cast<int32>(Particle.Shape)]);
	}
	if (!MeshMaterials[MaterialIndex])
	{
		MeshMaterials[MaterialIndex] = MakeMaterial(Particle.Surface, this);
	}
	if (Slot.CurrentSurface != Particle.Surface)
	{
		Slot.CurrentSurface = Particle.Surface;
		Mesh->SetMaterial(0, MeshMaterials[MaterialIndex]);
	}
	if (MeshMaterials[MaterialIndex])
	{
		MeshMaterials[MaterialIndex]->SetVectorParameterValue(TEXT("Color"), Particle.Color);
	}

	Slot.Particle = Particle;
	Slot.Particle.Lifetime = FMath::Max(0.02f, Particle.Lifetime);
	Slot.Age = -FMath::Max(0.f, Particle.Delay);
	Slot.bActive = true;

	Slot.LandTime = -1.f;
	if (Particle.Gravity > 0.f)
	{
		// Rubble stops where it lands: solve z + v t - g t^2 / 2 = floor.
		const float Rise = static_cast<float>(Particle.Velocity.Z);
		const float Height = FMath::Max(0.f, static_cast<float>(Particle.Location.Z - RPGTerrain::GetZ(this, FVector2D(Particle.Location), 0.0)) - RPGSpellFX::GroundZ);
		Slot.LandTime = (Rise + FMath::Sqrt(Rise * Rise + 2.f * Particle.Gravity * Height)) / Particle.Gravity;
	}

	UpdateShape(Index);
}

void ARPGSpellFXManager::UpdateShape(int32 Index)
{
	FShapeSlot& Slot = ShapeSlots[Index];
	UStaticMeshComponent* Mesh = Meshes[Index];
	const FRPGFXParticle& Particle = Slot.Particle;

	const bool bShow = Slot.bActive && Slot.Age >= 0.f;
	if (bShow)
	{
		const float Alpha = FMath::Clamp(Slot.Age / Particle.Lifetime, 0.f, 1.f);
		const float Eased = Particle.bEaseIn ? FMath::Pow(Alpha, Particle.Ease) : 1.f - FMath::Pow(1.f - Alpha, Particle.Ease);
		const float MoveTime = Slot.LandTime >= 0.f ? FMath::Min(Slot.Age, Slot.LandTime) : Slot.Age;

		FVector Location = Particle.Location + Particle.Travel * Eased + Particle.Velocity * MoveTime;
		Location.Z -= 0.5f * Particle.Gravity * MoveTime * MoveTime;

		const FQuat Spin(Particle.SpinAxis, FMath::DegreesToRadians(Particle.SpinDegreesPerSecond * MoveTime));

		FVector Size = FMath::Lerp(Particle.SizeStart, Particle.SizeEnd, Eased);
		if (Particle.bShrinkLate && Alpha > 0.7f)
		{
			Size *= (1.f - Alpha) / 0.3f;
		}
		const FVector Scale = (Size / RPGSpellFX::ShapeSize).ComponentMax(FVector(0.001f));
		Mesh->SetWorldTransform(FTransform(Spin * Particle.Rotation, Location, Scale));

		if (Particle.Surface == ERPGFXSurface::Glow)
		{
			const float Fade = Particle.bBrighten ? 0.25f + 0.75f * Alpha : FMath::Square(1.f - Alpha);
			const int32 MaterialIndex = Index * RPGSpellFX::SurfaceCount + static_cast<int32>(ERPGFXSurface::Glow);
			if (UMaterialInstanceDynamic* Material = MeshMaterials[MaterialIndex])
			{
				Material->SetVectorParameterValue(TEXT("Color"), Bright(Particle.Color, Fade * RPGSpellFX::GlowScale));
			}
		}
	}

	if (Slot.bShown != bShow)
	{
		Slot.bShown = bShow;
		Mesh->SetVisibility(bShow);
	}
}

void ARPGSpellFXManager::FlashLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius, float Lifetime)
{
	if (Field)
	{
		Field->FlashLight(Location, Color, Candelas, Radius, Lifetime);
	}
}

void ARPGSpellFXManager::AttachLight(USceneComponent* Target, const FLinearColor& Color, float Candelas, float Radius)
{
	if (Field)
	{
		Field->AttachLight(Target, Color, Candelas, Radius);
	}
}

void ARPGSpellFXManager::ReleaseLight(const USceneComponent* Target)
{
	if (Field)
	{
		Field->ReleaseLight(Target);
	}
}

void ARPGSpellFXManager::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	for (int32 Index = 0; Index < ShapeSlots.Num(); ++Index)
	{
		FShapeSlot& Slot = ShapeSlots[Index];
		if (Slot.bActive)
		{
			Slot.Age += DeltaSeconds;
			Slot.bActive = Slot.Age < Slot.Particle.Lifetime;
			UpdateShape(Index);
		}
	}
}

UStaticMeshComponent* ARPGSpellFXManager::AddMesh(AActor* Host, ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size)
{
	UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(Host);
	PrepareMesh(*Mesh);
	Mesh->SetStaticMesh(ShapeMeshes[static_cast<int32>(Shape)]);

	// A dim round glow around someone is a shield. It stays a real sphere, because its owner animates size and colour.
	const bool bShield = IsShield(Shape, Surface, Color, Size);
	if (UMaterialInstanceDynamic* Material = bShield ? MakeShieldMaterial(Resolve(Color), Mesh) : MakeMaterial(Surface, Mesh))
	{
		Material->SetVectorParameterValue(TEXT("Color"), Color);
		Mesh->SetMaterial(0, Material);
	}
	Mesh->SetupAttachment(Host->GetRootComponent());
	Mesh->SetRelativeScale3D(Size / RPGSpellFX::ShapeSize);
	if (bShield)
	{
		Mesh->SetTranslucentSortPriority(6);
	}
	else if (HasArt())
	{
		// Invisible from now on: it only tells the field where the sprites belong.
		Mesh->SetHiddenInGame(true);
	}
	Mesh->RegisterComponent();
	if (HasArt() && !bShield)
	{
		DressMesh(*Mesh, *Host, Shape, Surface, Color, Size);
	}
	return Mesh;
}

bool ARPGSpellFXManager::IsShield(ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size) const
{
	return HasArt() && ShieldMaterial && Shape == ERPGFXShape::Sphere && Surface == ERPGFXSurface::Glow
		&& Size.GetMin() > 60.0 && FMath::Max3(Color.R, Color.G, Color.B) < 0.9f;
}

UMaterialInstanceDynamic* ARPGSpellFXManager::MakeShieldMaterial(const FRPGFXLook& Look, UObject* MaterialOuter)
{
	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(ShieldMaterial, MaterialOuter);
	if (Look.IsFused())
	{
		Material->SetVectorParameterValue(TEXT("SecondColor"), FRPGFXLook::ElementColor(Look.Second));
	}
	return Material;
}

void ARPGSpellFXManager::DressMesh(UStaticMeshComponent& Mesh, AActor& Host, ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size)
{
	const FRPGFXLook Look = Resolve(Color);
	const double Slenderness = Size.X / FMath::Max(1.0, Size.Y);
	switch (Shape)
	{
	case ERPGFXShape::Sphere:
		if (Surface == ERPGFXSurface::Core)
		{
			// Bolts are drawn long, heavy spells round. Fields start without any size and grow.
			if (Size.X <= 2.0)
			{
				Field->Attach(&Mesh, ERPGFXBody::VoidHeart, Look, 1.f, true);
			}
			else
			{
				Field->Attach(&Mesh, GetFlyingBody(Look, Size.Y), Look, static_cast<float>(Slenderness > 2.0 ? Size.Y * 1.7 : Size.Y));
			}
		}
		else if (Slenderness > 1.2 && Slenderness < 2.0)
		{
			// The flames around a falling meteor
			Field->Attach(&Mesh, ERPGFXBody::Flames, Look, 0.62f, true);
			Field->HeatRocks(&Host, Look);
		}
		else if (!Field->Fuse(&Host, Look.Element))
		{
			Field->Attach(&Mesh, ERPGFXBody::Halo, Look, 1.f, true);
		}
		break;

	case ERPGFXShape::Cylinder:
		Field->Attach(&Mesh, ERPGFXBody::GroundDisc, Look, 1.f, true);
		break;

	case ERPGFXShape::Cube:
		if (Surface == ERPGFXSurface::Solid && Size.GetMax() > 38.0)
		{
			// Rubble around a rift glows like the rift. Meteors get their colour from the flames that follow.
			const FRPGFXLook* Carried = Field->FindLook(&Host);
			Field->Attach(&Mesh, ERPGFXBody::Rock, Carried ? FRPGFXLook(*Carried) : FRPGFXLook(ERPGElement::Fire), 1.f, true);
			break;
		}
		Field->Attach(&Mesh, ERPGFXBody::Splinter, Look, 1.f, true);
		break;

	default:
		Field->Attach(&Mesh, ERPGFXBody::Splinter, Look, 1.f, true);
		break;
	}
}

ERPGFXBody ARPGSpellFXManager::GetFlyingBody(const FRPGFXLook& Look, double Size)
{
	switch (Look.Element)
	{
	case ERPGElement::Fire: return ERPGFXBody::Comet;
	case ERPGElement::Frost: return ERPGFXBody::IceShard;
	case ERPGElement::Lightning: return ERPGFXBody::Orb;
	case ERPGElement::Nature: return ERPGFXBody::Blob;
	// A dart for quick shots, a sphere for heavy ones.
	case ERPGElement::Arcane: return Size < 45.0 ? ERPGFXBody::Dart : ERPGFXBody::Orb;
	case ERPGElement::Void: return ERPGFXBody::Skull;
	default: return ERPGFXBody::Comet;
	}
}

void ARPGSpellFXManager::SpawnSprite(const FRPGFXParticle& Particle)
{
	const FRPGFXLook Look = Resolve(Particle.Color);
	const float Start = static_cast<float>(Particle.SizeStart.GetMax());
	const float End = static_cast<float>(Particle.SizeEnd.GetMax());
	const bool bLong = Particle.SizeStart.X > Particle.SizeStart.Y * 1.8 || Particle.SizeEnd.X > Particle.SizeEnd.Y * 1.8;

	FRPGFXSprite Sprite;
	Sprite.SetLook(Look);
	Sprite.Location = Particle.Location;
	Sprite.Travel = Particle.Travel;
	Sprite.Velocity = Particle.Velocity;
	Sprite.Gravity = Particle.Gravity;
	Sprite.Ease = Particle.Ease;
	Sprite.bEaseIn = Particle.bEaseIn;
	Sprite.SetSize(Start, End);
	Sprite.Lifetime = FMath::Max(0.03f, Particle.Lifetime);
	Sprite.Delay = FMath::Max(0.f, Particle.Delay);
	Sprite.Glow = 1.4f;
	Sprite.Cover = 0.2f;
	if (Particle.bBrighten)
	{
		Sprite.FadeIn = Sprite.Lifetime;
	}
	else
	{
		Sprite.FadeOut = Sprite.Lifetime * 0.5f;
	}

	if (Particle.Shape == ERPGFXShape::Cylinder)
	{
		Sprite.Sheet = ERPGFXSheet::Glow;
		Sprite.SetFrames(0, 1);
		Sprite.bFlat = true;
		Sprite.Location.Z = RPGTerrain::GetZ(this, FVector2D(Sprite.Location), 0.0);
		Sprite.Opacity = 0.5f;
	}
	else if (Particle.Shape == ERPGFXShape::Cone)
	{
		Sprite.Sheet = ERPGFXSheet::Shard;
		Sprite.SetFrames(4 * FMath::RandHelper(4), 4);
		Sprite.Heading = Particle.Rotation.GetUpVector();
		Sprite.RollSpeed = Particle.SpinDegreesPerSecond;
		Sprite.Cover = 0.9f;
	}
	else if (bLong)
	{
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(4, Particle.bBrighten ? 1 : 4);
		Sprite.Heading = Particle.Rotation.GetForwardVector();
	}
	else
	{
		Sprite.Sheet = Particle.Surface == ERPGFXSurface::Core ? ERPGFXSheet::Impact : ERPGFXSheet::Glow;
		Sprite.SetFrames(0, Particle.Surface == ERPGFXSurface::Core ? 8 : 1);
	}
	Field->Spawn(Sprite);
}

// ---------------------------------------------------------------------------------------------------------------------
// Niagara

void ARPGSpellFXManager::Shake(float Scale)
{
	if (Field)
	{
		Field->Shake(Scale);
	}
}

UNiagaraSystem* ARPGSpellFXManager::FindNiagara(const FSoftObjectPath& Path)
{
	if (Path.IsNull())
	{
		return nullptr;
	}
	if (const TObjectPtr<UNiagaraSystem>* Cached = NiagaraCache.Find(Path))
	{
		return *Cached;
	}

	// Rows may hold a bare package path, so the object name is derived from it.
	UNiagaraSystem* System = nullptr;
	const FString Package = Path.GetLongPackageName();
	if (FPackageName::DoesPackageExist(Package))
	{
		System = LoadObject<UNiagaraSystem>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *FPackageName::GetShortName(Package)));
	}
	NiagaraCache.Add(Path, System);
	return System;
}

void ARPGSpellFXManager::SpawnNiagara(const FSoftObjectPath& Path, const FVector& Location, const FRotator& Rotation)
{
	if (UNiagaraSystem* System = FindNiagara(Path))
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(this, System, Location, Rotation);
	}
}

void ARPGSpellFXManager::AttachNiagara(const FSoftObjectPath& Path, USceneComponent* Target)
{
	UNiagaraSystem* System = Target ? FindNiagara(Path) : nullptr;
	if (System)
	{
		UNiagaraFunctionLibrary::SpawnSystemAttached(System, Target, NAME_None, FVector::ZeroVector, FRotator::ZeroRotator,
			EAttachLocation::SnapToTarget, true);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Looks

void ARPGSpellFXManager::RememberLook(const FLinearColor& Color, ERPGElement Element, ERPGElement Second)
{
	const FVector3f Hue = RPGSpellFX::GetHue(Color);
	RememberedLooks.RemoveAll([&Hue](const FRememberedLook& Entry) { return Entry.Hue.Equals(Hue, 0.02f); });
	if (RememberedLooks.Num() >= RPGSpellFX::MaxRememberedLooks)
	{
		RememberedLooks.RemoveAt(0);
	}
	FRememberedLook& Entry = RememberedLooks.AddDefaulted_GetRef();
	Entry.Hue = Hue;
	Entry.Look = Element == Second ? FRPGFXLook(Element, Color) : FRPGFXLook(Element, Second);
}

FRPGFXLook ARPGSpellFXManager::Resolve(const FLinearColor& Color) const
{
	if (FMath::Max3(Color.R, Color.G, Color.B) > 0.02f)
	{
		const FVector3f Hue = RPGSpellFX::GetHue(Color);
		for (const FRememberedLook& Entry : RememberedLooks)
		{
			if (Entry.Hue.Equals(Hue, 0.02f))
			{
				return Entry.Look;
			}
		}
	}
	return FRPGFXLook::FromColor(Color);
}

FRPGFXLook ARPGSpellFXManager::Resolve(ERPGElement Element, const FLinearColor& Color) const
{
	const FRPGFXLook Remembered = Resolve(Color);
	if (Remembered.IsFused() && Remembered.Has(Element))
	{
		return FRPGFXLook(Element, Remembered.Element == Element ? Remembered.Second : Remembered.Element);
	}
	return FRPGFXLook(Element, Color);
}

// ---------------------------------------------------------------------------------------------------------------------
// Composite effects. Callers that only know a colour get the element that suits it.

void ARPGSpellFXManager::ShowCastCircle(const FVector& Location, const FRPGFXLook& Look, float Size, float Seconds)
{
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const APawn* Mage = Player ? Player->GetPawn() : nullptr;
	if (Mage && FVector::Dist2D(Mage->GetActorLocation(), Location) < RPGSpellFX::CasterReach)
	{
		RPGFX::CastCircle(*Field, CastCircle, Mage->GetRootComponent(), Look, Size, Seconds);
	}
}

void ARPGSpellFXManager::BeginCast(const FVector& Muzzle, const FRPGFXLook& Look, float Duration, float Power)
{
	if (HasArt())
	{
		ShowCastCircle(Muzzle, Look, RPGSpellFX::CastCircleSize * FMath::Clamp(Power, 0.8f, 1.5f), Duration + RPGSpellFX::CastCircleSeconds);
		RPGFX::Gather(*Field, Muzzle, Look, 130.f, FMath::RoundToInt32(12.f * Power), Duration);
		return;
	}
	BasicImplosion(Muzzle, 130.f, Look.LightColor(), 8, Duration);
}

void ARPGSpellFXManager::CastFlash(const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Power)
{
	if (HasArt())
	{
		CastFlash(Location, Direction, Resolve(Color), Power);
		return;
	}
	BasicCastFlash(Location, Direction, Color, Power);
}

void ARPGSpellFXManager::CastFlash(const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, float Power)
{
	if (HasArt())
	{
		ShowCastCircle(Location, Look, RPGSpellFX::CastCircleSize * (Power > 1.2f ? 1.2f : 1.f), RPGSpellFX::CastCircleSeconds);
		RPGFX::Release(*Field, Location, Direction, Look, Power);
		return;
	}
	BasicCastFlash(Location, Direction, Look.LightColor(), Power);
}

void ARPGSpellFXManager::Trail(const FVector& Location, const FVector& Direction, float Size, ERPGElement Element, const FLinearColor& Color)
{
	if (HasArt())
	{
		RPGFX::Trail(*Field, Location, Direction, Size, Resolve(Element, Color));
		return;
	}
	BasicTrail(Location, Direction, Size, Element, Color);
}

void ARPGSpellFXManager::Explosion(const FVector& Location, float Radius, ERPGElement Element, const FLinearColor& Color, float Power)
{
	if (HasArt())
	{
		RPGFX::Explosion(*Field, Location, Radius, Resolve(Element, Color), Power);
		return;
	}
	BasicExplosion(Location, Radius, Element, Color, Power);
}

void ARPGSpellFXManager::Explosion(const FVector& Location, float Radius, const FRPGFXLook& Look, float Power)
{
	if (HasArt())
	{
		RPGFX::Explosion(*Field, Location, Radius, Look, Power);
		return;
	}
	BasicExplosion(Location, Radius, Look.Element, Look.LightColor(), Power);
}

void ARPGSpellFXManager::HitBurst(const FVector& Location, const FVector& Direction, const FLinearColor& Color, bool bCritical)
{
	if (HasArt())
	{
		RPGFX::Hit(*Field, Location, Direction, Resolve(Color), bCritical);
		return;
	}
	BasicHitBurst(Location, Direction, Color, bCritical);
}

void ARPGSpellFXManager::FrostNova(const FVector& Location, float Radius, const FLinearColor& Color)
{
	if (HasArt())
	{
		FrostNova(Location, Radius, Resolve(ERPGElement::Frost, Color));
		return;
	}
	BasicFrostNova(Location, Radius, Color);
}

void ARPGSpellFXManager::FrostNova(const FVector& Location, float Radius, const FRPGFXLook& Look)
{
	if (HasArt())
	{
		RPGFX::FrostNova(*Field, Location, Radius, Look);
		return;
	}
	BasicFrostNova(Location, Radius, Look.LightColor());
}

void ARPGSpellFXManager::FrostShard(const FVector& Location, float Radius, const FLinearColor& Color)
{
	if (HasArt())
	{
		RPGFX::Glitter(*Field, Location, FVector(Radius, Radius, 55.f), 1, FRPGFXLook(ERPGElement::Frost), 0.f);
		return;
	}
	BasicFrostShard(Location, Radius, Color);
}

void ARPGSpellFXManager::Lightning(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width)
{
	if (HasArt())
	{
		RPGFX::Lightning(*Field, Start, End, Resolve(Color), Width);
		return;
	}
	BasicLightning(Start, End, Color, Width);
}

void ARPGSpellFXManager::Lightning(const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width)
{
	if (HasArt())
	{
		RPGFX::Lightning(*Field, Start, End, Look, Width);
		return;
	}
	BasicLightning(Start, End, Look.LightColor(), Width);
}

void ARPGSpellFXManager::Beam(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width, float Lifetime)
{
	if (HasArt())
	{
		RPGFX::Beam(*Field, Start, End, Resolve(Color), Width, Lifetime);
		return;
	}
	BasicBeam(Start, End, Color, Width, Lifetime);
}

void ARPGSpellFXManager::Beam(const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width, float Lifetime)
{
	if (HasArt())
	{
		RPGFX::Beam(*Field, Start, End, Look, Width, Lifetime);
		return;
	}
	BasicBeam(Start, End, Look.LightColor(), Width, Lifetime);
}

void ARPGSpellFXManager::Telegraph(const FVector& Location, float Radius, const FLinearColor& Color, float Lifetime)
{
	if (HasArt())
	{
		RPGFX::SpellMark(*Field, Location, Radius, Resolve(Color), Lifetime);
		return;
	}
	BasicTelegraph(Location, Radius, Color, Lifetime);
}

void ARPGSpellFXManager::Implosion(const FVector& Location, float Radius, const FLinearColor& Color, int32 Shards, float Lifetime)
{
	if (HasArt())
	{
		const FRPGFXLook Look = Resolve(Color);
		if (Radius <= 200.f)
		{
			// Small ones happen at the staff, where a spell is being cast.
			ShowCastCircle(Location, Look, RPGSpellFX::CastCircleSize, Lifetime + RPGSpellFX::CastCircleSeconds);
		}
		RPGFX::Gather(*Field, Location, Look, Radius, Shards, Lifetime);
		return;
	}
	BasicImplosion(Location, Radius, Color, Shards, Lifetime);
}

void ARPGSpellFXManager::Shockwave(const FVector& Location, float Radius, const FLinearColor& Color, float Thickness, float Lifetime, float Delay)
{
	if (HasArt())
	{
		RPGFX::Shockwave(*Field, Location, Radius, Resolve(Color), Lifetime, Delay);
		return;
	}
	BasicShockwave(Location, Radius, Color, Thickness, Lifetime, Delay);
}

void ARPGSpellFXManager::Sparks(const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FLinearColor& Color)
{
	if (HasArt())
	{
		RPGFX::Sparks(*Field, Location, Direction, SpreadDegrees, Number, Speed, Resolve(Color));
		return;
	}
	BasicSparks(Location, Direction, SpreadDegrees, Number, Speed, Color);
}

void ARPGSpellFXManager::Debris(const FVector& Location, int32 Number, float Speed, float Size, const FLinearColor& Color)
{
	if (HasArt())
	{
		// Blue chunks are ice, everything else is stone.
		const bool bIce = Color.B > 0.4f && Color.B > Color.R * 1.3f;
		RPGFX::Debris(*Field, Location, Number, Speed, Size, bIce ? ERPGFXRamp::Ice : ERPGFXRamp::Rock);
		return;
	}
	BasicDebris(Location, Number, Speed, Size, Color);
}

void ARPGSpellFXManager::Blink(const FVector& Start, const FVector& End, float Radius, const FRPGFXLook& Look)
{
	if (!HasArt())
	{
		const FLinearColor Color = Look.LightColor();
		BasicImplosion(Start, 170.f, Color, 14, 0.18f);
		BasicLightning(Start, End, Color, 8.f);
		BasicExplosion(End, Radius, Look.Element, Color, 0.8f);
		return;
	}

	// The mage folds into a hole, races along as a streak of after-images and steps out of a burst.
	RPGFX::Gather(*Field, Start, Look, 170.f, 14, 0.18f);
	FRPGFXSprite Hole;
	Hole.Sheet = ERPGFXSheet::Void;
	Hole.SetLook(Look);
	Hole.SetFrames(0, 16, 26.f);
	Hole.Location = Start;
	Hole.SetSize(190.f, 20.f);
	Hole.bEaseIn = true;
	Hole.Ease = 2.f;
	Hole.Lifetime = 0.34f;
	Hole.Glow = 1.4f;
	Hole.Cover = 0.9f;
	Hole.Pull = 60.f;
	Field->Spawn(Hole);

	constexpr int32 Images = 7;
	for (int32 Index = 0; Index < Images; ++Index)
	{
		const float Share = (Index + 0.5f) / Images;
		FRPGFXSprite Image;
		Image.Sheet = ERPGFXSheet::Flame;
		Image.SetLook(Look);
		Image.SetFrames(FMath::RandHelper(8), 8);
		Image.Location = FMath::Lerp(Start, End, Share);
		Image.Travel = (End - Start).GetSafeNormal() * 60.0;
		Image.SetSize(150.f, 70.f);
		Image.Delay = 0.012f * Index;
		Image.Lifetime = 0.2f + 0.16f * Share;
		Image.FadeOut = 0.15f;
		Image.Opacity = 0.75f;
		Image.Glow = 1.3f;
		Image.Cover = 0.4f;
		Field->Spawn(Image);
	}
	RPGFX::Lightning(*Field, Start, End, Look, 6.f);
	RPGFX::Explosion(*Field, End, Radius, Look, 0.8f);
}

// ---------------------------------------------------------------------------------------------------------------------
// Things that spells carry along

void ARPGSpellFXManager::AttachProjectile(USceneComponent* Target, const FRPGFXLook& Look, float Size, ERPGFXBody Kind)
{
	AttachBody(Target, Kind == ERPGFXBody::Auto ? GetFlyingBody(Look, Size) : Kind, Look, Size);
}

void ARPGSpellFXManager::AttachMeteor(USceneComponent* Target, const FRPGFXLook& Look, float Size)
{
	AttachBody(Target, ERPGFXBody::Boulder, Look, Size);
}

void ARPGSpellFXManager::AttachRift(USceneComponent* Core, USceneComponent* Ground, const FRPGFXLook& Look, float Radius)
{
	AttachBody(Core, ERPGFXBody::VoidHeart, Look, Radius * 0.36f);
	AttachBody(Ground, ERPGFXBody::GroundDisc, Look, Radius * 2.f);
}

void ARPGSpellFXManager::AttachBody(USceneComponent* Target, ERPGFXBody Kind, const FRPGFXLook& Look, float Size)
{
	if (!Target)
	{
		return;
	}
	if (HasArt())
	{
		Field->Attach(Target, Kind, Look, Size);
	}
	else if (AActor* Host = Target->GetOwner())
	{
		const bool bFlat = Kind == ERPGFXBody::GroundDisc;
		UStaticMeshComponent* Mesh = AddMesh(Host, bFlat ? ERPGFXShape::Cylinder : ERPGFXShape::Sphere, bFlat ? ERPGFXSurface::Glow : ERPGFXSurface::Core,
			bFlat ? Bright(Look.LightColor(), 0.12f) : Hot(Look.LightColor()), bFlat ? FVector(Size, Size, 2.f) : FVector(Size));
		Mesh->AttachToComponent(Target, FAttachmentTransformRules::KeepRelativeTransform);
	}
}

void ARPGSpellFXManager::Detach(const USceneComponent* Target)
{
	if (Field)
	{
		Field->Detach(Target);
	}
}

UStaticMeshComponent* ARPGSpellFXManager::AddShield(AActor* Host, const FRPGFXLook& Look, float Diameter)
{
	constexpr float RestBrightness = 0.07f;
	RememberLook(Look.LightColor(), Look.Element, Look.Second);
	return AddMesh(Host, ERPGFXShape::Sphere, ERPGFXSurface::Glow, Bright(Look.LightColor(), RestBrightness), FVector(Diameter));
}
