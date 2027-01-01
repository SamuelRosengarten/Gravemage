#include "World/RPGZoneGenerator.h"

#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Math/RandomStream.h"
#include "Misc/PackageName.h"
#include "RPG.h"
#include "TimerManager.h"
#include "World/RPGBarrierComponent.h"
#include "World/RPGPathEncounterComponent.h"
#include "World/RPGWorldProgressComponent.h"

namespace RPGZoneBuild
{
	using RPGZone::EPlace;
	using RPGZone::EShape;

	constexpr float GroundOverhang = 6000.f;
	constexpr float WallHeight = 3000.f;
	constexpr float WallThickness = 200.f;
	/** Props continue this far behind the walls, so that the camera never sees an edge. */
	constexpr float BorderDepth = 1300.f;
	constexpr float PortalRadius = 130.f;
	constexpr float PortalArmTime = 1.2f;
	constexpr float PortalDelay = 2.5f;
	constexpr float EnterDelay = 0.3f;
	constexpr float FadeOutTime = 0.5f;
	/** In a zone without waves, nobody leaves with an enemy this close. */
	constexpr double EnemyNear = 1500.0;
	/** Half the side length of the invisible slab under a stage, and the ground that a path needs around it. */
	constexpr double StageGround = 6000.0;
	constexpr double StageGroundMargin = 800.0;
	constexpr double GreyWallHeight = 90.0;
	constexpr float SmallPropCullDistance = 6500.f;
	/** Below this height a prop is dressing: it casts no shadow and is culled early. */
	constexpr float SmallPropHeight = 45.f;

	/** Heights of the flat ground layers in cm. They are far enough apart to never flicker. */
	constexpr float PatchHeight = 0.5f;
	constexpr float PathHeight = 1.1f;
	constexpr float ClearingHeight = 1.6f;
	constexpr float StainHeight = 2.2f;

	/** Dark fantasy grading over the brightness and colour that each theme sets. */
	constexpr float MoodExposure = -0.95f;
	constexpr float MoodSaturation = 0.86f;

	/** A thin disc lying on the ground, whose top is at Top. */
	FTransform Disc(const FVector2D& Point, double Width, double Depth, double Top, double Yaw)
	{
		constexpr double Thickness = 2.0;
		return FTransform(FRotator(0.0, Yaw, 0.0), FVector(Point.X, Point.Y, Top - Thickness * 0.5), FVector(Width, Depth, Thickness) / 100.0);
	}

	FTransform PartTransform(const RPGZone::FPart& Part)
	{
		return FTransform(Part.Rotation, Part.Location, Part.Size / 100.0);
	}

	FLinearColor Shade(const FLinearColor& Color, float Scale)
	{
		return FLinearColor(Color.R * Scale, Color.G * Scale, Color.B * Scale, 1.f);
	}

	/** Hue at full brightness, for light colours, which are clamped to 8 bits. */
	FLinearColor Normalized(const FLinearColor& Color)
	{
		const float Largest = FMath::Max(FMath::Max3(Color.R, Color.G, Color.B), 0.001f);
		return Shade(Color, 1.f / Largest);
	}

	/** One draw call: the same shape in the same colour. */
	struct FBatch
	{
		EShape Shape = EShape::Cube;
		FLinearColor Color = FLinearColor::White;
		bool bCollide = false;
		TArray<FTransform> Transforms;
	};

	void AddToBatch(TArray<FBatch>& Batches, EShape Shape, const FLinearColor& Color, bool bCollide, const FTransform& Transform)
	{
		FBatch* Batch = Batches.FindByPredicate([&](const FBatch& Other)
		{
			return Other.Shape == Shape && Other.bCollide == bCollide && Other.Color.Equals(Color, 0.001f);
		});
		if (!Batch)
		{
			Batch = &Batches.AddDefaulted_GetRef();
			Batch->Shape = Shape;
			Batch->Color = Color;
			Batch->bCollide = bCollide;
		}
		Batch->Transforms.Add(Transform);
	}

	void JumpToZone(const TArray<FString>& Args, UWorld* World)
	{
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
		if (!Data)
		{
			return;
		}
		if (Args.Num() == 1 && Data->FindZone(FName(*Args[0])))
		{
			for (TActorIterator<ARPGZoneGenerator> It(World); It; ++It)
			{
				It->LoadZone(FName(*Args[0]));
				return;
			}
		}
		const FString Known = FString::JoinBy(Data->GetZoneIds(), TEXT(", "), [](const FName& Id) { return Id.ToString(); });
		UE_LOG(LogRPG, Display, TEXT("Usage: rpg.Zone <Id>. Zones: %s"), *Known);
	}

	FAutoConsoleCommandWithWorldAndArgs ZoneCommand(
		TEXT("rpg.Zone"),
		TEXT("Jumps to a zone, for testing: rpg.Zone <Id>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&JumpToZone));
}

ARPGZoneGenerator::ARPGZoneGenerator()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	SceneRoot->SetMobility(EComponentMobility::Movable);
	RootComponent = SceneRoot;

	// The player pawn is spawned at Z = 0 before BeginPlay and is not spawned at all if it cannot be fitted there,
	// so nothing may collide until BeginPlay.
	Ground = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Ground"));
	Ground->SetupAttachment(SceneRoot);
	Ground->SetMobility(EComponentMobility::Movable);
	Ground->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Ground->SetCanEverAffectNavigation(false);

	static const TCHAR* const WallNames[] = { TEXT("WallNorth"), TEXT("WallSouth"), TEXT("WallEast"), TEXT("WallWest") };
	for (const TCHAR* WallName : WallNames)
	{
		UBoxComponent* Wall = CreateDefaultSubobject<UBoxComponent>(WallName);
		Wall->SetupAttachment(SceneRoot);
		Wall->SetMobility(EComponentMobility::Movable);
		Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Wall->SetCanEverAffectNavigation(false);
		Walls.Add(Wall);
	}

	Sun = CreateDefaultSubobject<UDirectionalLightComponent>(TEXT("Sun"));
	Sun->SetupAttachment(SceneRoot);
	Sun->SetMobility(EComponentMobility::Movable);
	Sun->bAtmosphereSunLight = true;
	Sun->LightSourceAngle = 1.2f;

	Atmosphere = CreateDefaultSubobject<USkyAtmosphereComponent>(TEXT("Atmosphere"));
	Atmosphere->SetupAttachment(SceneRoot);

	SkyLight = CreateDefaultSubobject<USkyLightComponent>(TEXT("SkyLight"));
	SkyLight->SetupAttachment(SceneRoot);
	SkyLight->SetMobility(EComponentMobility::Movable);
	SkyLight->bRealTimeCapture = true;

	Fog = CreateDefaultSubobject<UExponentialHeightFogComponent>(TEXT("Fog"));
	Fog->SetupAttachment(SceneRoot);

	PostProcess = CreateDefaultSubobject<UPostProcessComponent>(TEXT("PostProcess"));
	PostProcess->SetupAttachment(SceneRoot);
	PostProcess->bUnbound = true;
}

void ARPGZoneGenerator::BeginPlay()
{
	Super::BeginPlay();

	// Same order as RPGZone::EShape.
	for (const TCHAR* Path : {
		TEXT("/Engine/BasicShapes/Cube.Cube"),
		TEXT("/Engine/BasicShapes/Sphere.Sphere"),
		TEXT("/Engine/BasicShapes/Cylinder.Cylinder"),
		TEXT("/Engine/BasicShapes/Cone.Cone") })
	{
		ShapeMeshes.Add(LoadObject<UStaticMesh>(nullptr, Path));
	}
	// Made by Tools/Unreal/create_materials.py, with the same parameters as the engine's material.
	const auto LoadSurface = [](const TCHAR* Name)
	{
		const FString Package = FString(TEXT("/Game/Materials")) / Name;
		return FPackageName::DoesPackageExist(Package)
			? LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, Name))
			: LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	};
	SurfaceBase = LoadSurface(TEXT("M_RPG_Surface"));
	PatchBase = LoadSurface(TEXT("M_RPG_SurfacePatch"));
	StainBase = LoadSurface(TEXT("M_RPG_BloodStain"));
	GlowBase = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineMaterials/Widget3DPassThrough_Opaque.Widget3DPassThrough_Opaque"));

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		EnemyKilledHandle = Events->OnEnemyKilled.AddUObject(this, &ARPGZoneGenerator::HandleEnemyKilled);
	}

	FName FirstZone = StartZoneId;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (FirstZone.IsNone() && Data)
	{
		// The pawn exists and has read its save by now, although it has not begun play.
		const URPGWorldProgressComponent* Progress = FindProgress();
		FirstZone = Progress ? Progress->GetStartZone() : Data->GetFirstZone();
	}
	LoadZone(FirstZone);
}

void ARPGZoneGenerator::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.Remove(EnemyKilledHandle);
	}
	GetWorldTimerManager().ClearAllTimersForObject(this);
	Super::EndPlay(EndPlayReason);
}

void ARPGZoneGenerator::LoadZone(FName ZoneId)
{
	ClearZone();

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (const FRPGZoneRow* Row = Data ? Data->FindZone(ZoneId) : nullptr)
	{
		Zone = *Row;
	}
	else
	{
		UE_LOG(LogRPG, Error, TEXT("Zone '%s' is not in Zones.json. Building a default zone."), *ZoneId.ToString());
		Zone = FRPGZoneRow();
		Zone.Id = ZoneId;
	}
	NextZone = Data ? Data->GetNextZone(ZoneId) : FName();
	BossId = Zone.BossId;
	BossDisguise.Reset();

	Theme = RPGZone::MakeTheme(Zone.Theme);
	Layout.Build(Zone.Seed, Zone.HalfExtent);

	ApplyAtmosphere();
	bStage = BuildStage();
	if (!bStage)
	{
		SetCamera(nullptr);
		BuildGround();
		BuildProps();
	}
	SetActorTickEnabled(bStage);
	PlacePlayer();

	// The HUD and the other listeners are created after this actor begins play.
	GetWorldTimerManager().SetTimer(EnterTimer, this, &ARPGZoneGenerator::EnterZone, RPGZoneBuild::EnterDelay, false);
	UE_LOG(LogRPG, Log, TEXT("Built zone %s: %d components, %d glow parts, %d lights"),
		*Zone.Id.ToString(), ZoneComponents.Num(), NumGlowParts, NumAccentLights);
}

void ARPGZoneGenerator::ClearZone()
{
	GetWorldTimerManager().ClearTimer(EnterTimer);
	GetWorldTimerManager().ClearTimer(PortalTimer);
	GetWorldTimerManager().ClearTimer(TravelTimer);
	bTravelling = false;
	SetActorTickEnabled(false);
	bPortalOpen = false;
	bBossDefeated = false;
	PortalRing.Reset();
	Barriers.Reset();
	StartPoint = FVector2D::ZeroVector;
	ExitArea = FBox2D(ForceInit);
	StageBuilder.Reset();
	if (EncounterComponent)
	{
		EncounterComponent->DestroyComponent();
		EncounterComponent = nullptr;
	}
	Encounter = FRPGEncounterData();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->Floors.Reset();
	}
	bStage = false;

	for (USceneComponent* Component : ZoneComponents)
	{
		if (Component)
		{
			Component->DestroyComponent();
		}
	}
	ZoneComponents.Reset();
	Materials.Reset();
	Occupied.Reset();
	NumAccentLights = 0;
	NumGlowParts = 0;

	TSet<AActor*> Leftovers;
	for (const TWeakObjectPtr<AActor>& Enemy : SpawnedEnemies)
	{
		if (Enemy.IsValid())
		{
			Leftovers.Add(Enemy.Get());
		}
	}
	SpawnedEnemies.Reset();

	// Also what others added to this zone: summoned enemies, and pickups and projectiles still lying or flying around.
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* Actor = *It;
		if (Actor == this || Actor->GetAttachParentActor())
		{
			continue;
		}
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Actor);
		bool bLeftover = Health && Health->Team == ERPGTeam::Enemy;
		if (!Health)
		{
			TInlineComponentArray<UPrimitiveComponent*> Bodies(Actor);
			for (const UPrimitiveComponent* Body : Bodies)
			{
				const ECollisionChannel Channel = Body->GetCollisionObjectType();
				bLeftover |= Channel == ECC_RPGPickup || Channel == ECC_RPGProjectile;
			}
		}
		if (bLeftover)
		{
			Leftovers.Add(Actor);
		}
	}
	for (AActor* Actor : Leftovers)
	{
		if (IsValid(Actor))
		{
			Actor->Destroy();
		}
	}
}

void ARPGZoneGenerator::ApplyAtmosphere()
{
	// Light comes from the top left of the screen, so that shadows fall towards the camera.
	Sun->SetWorldRotation(FRotator(FMath::Clamp(Zone.SunPitch, -89.f, -5.f), 130.f, 0.f));
	Sun->SetLightColor(Zone.SunColor);
	Sun->SetIntensity(Zone.SunIntensity);

	SkyLight->SetIntensity(Theme.SkyIntensity);
	SkyLight->SetLightColor(Theme.SkyTint);

	const FLinearColor FogHue = RPGZoneBuild::Normalized(Zone.FogColor);
	Fog->SetFogDensity(Zone.FogDensity);
	Fog->SetFogHeightFalloff(0.25f);
	// Scaled by the sun, because luminance has to follow the brightness of the scene.
	Fog->SetFogInscatteringColor(RPGZoneBuild::Shade(Zone.FogColor, 0.05f * FMath::Max(1.f, Zone.SunIntensity)));
	Fog->SetVolumetricFog(true);
	Fog->SetVolumetricFogDistance(6000.f);
	Fog->SetVolumetricFogScatteringDistribution(0.2f);
	Fog->SetVolumetricFogExtinctionScale(1.f);
	Fog->SetVolumetricFogAlbedo(FogHue.ToFColor(true));

	FPostProcessSettings& Settings = PostProcess->Settings;
	Settings.bOverride_BloomIntensity = true;
	Settings.BloomIntensity = Theme.Bloom;
	Settings.bOverride_LensFlareIntensity = true;
	Settings.LensFlareIntensity = Theme.LensFlare;
	// Enough to feel fast, not enough to smear a fight.
	Settings.bOverride_MotionBlurAmount = true;
	Settings.MotionBlurAmount = 0.12f;
	Settings.bOverride_VignetteIntensity = true;
	Settings.VignetteIntensity = Theme.Vignette;
	Settings.bOverride_ColorSaturation = true;
	Settings.ColorSaturation = FVector4(1.0, 1.0, 1.0, Theme.Saturation * RPGZoneBuild::MoodSaturation);
	Settings.bOverride_ColorContrast = true;
	Settings.ColorContrast = FVector4(1.0, 1.0, 1.0, Theme.Contrast);
	Settings.bOverride_ColorGain = true;
	Settings.ColorGain = FVector4(Theme.Gain.R, Theme.Gain.G, Theme.Gain.B, 1.0);
	// In EV100, because the project extends the default luminance range.
	Settings.bOverride_AutoExposureMinBrightness = true;
	Settings.AutoExposureMinBrightness = Theme.MinEV;
	Settings.bOverride_AutoExposureMaxBrightness = true;
	Settings.AutoExposureMaxBrightness = Theme.MaxEV;
	Settings.bOverride_AutoExposureBias = true;
	Settings.AutoExposureBias = Theme.ExposureBias + RPGZoneBuild::MoodExposure;
}

void ARPGZoneGenerator::PlacePlayer()
{
	APawn* Pawn = FindPlayer();
	if (!Pawn)
	{
		return;
	}

	// The first time, this runs before the pawn begins play and so sets its respawn point.
	const bool bInGame = Pawn->HasActorBegunPlay();
	MovePlayer(*Pawn, StartPoint);
	if (!bInGame)
	{
		return;
	}

	// Without this the camera would glide across the whole zone. Lag comes back in EnterZone.
	USpringArmComponent* Boom = Pawn->FindComponentByClass<USpringArmComponent>();
	if (Boom && Boom->bEnableCameraLag)
	{
		Boom->bEnableCameraLag = false;
		LaggedBoom = Boom;
	}
	const APlayerController* PC = Cast<APlayerController>(Pawn->GetController());
	if (PC && PC->PlayerCameraManager)
	{
		PC->PlayerCameraManager->SetGameCameraCutThisFrame();
		PC->PlayerCameraManager->StartCameraFade(1.f, 0.f, 1.2f, FLinearColor::Black);
	}
}

APawn* ARPGZoneGenerator::FindPlayer() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	return PC ? PC->GetPawn() : nullptr;
}

URPGWorldProgressComponent* ARPGZoneGenerator::FindProgress() const
{
	const APawn* Pawn = FindPlayer();
	return Pawn ? Pawn->FindComponentByClass<URPGWorldProgressComponent>() : nullptr;
}

void ARPGZoneGenerator::MovePlayer(APawn& Pawn, const FVector2D& Point) const
{
	if (UPawnMovementComponent* Movement = Pawn.GetMovementComponent())
	{
		Movement->StopMovementImmediately();
	}
	if (ACharacter* Character = Cast<ACharacter>(&Pawn))
	{
		// The slab under the player has another size and place in each area. Whoever still stands on it is carried along.
		Character->SetBase(static_cast<UPrimitiveComponent*>(nullptr));
	}
	Pawn.SetActorLocationAndRotation(FVector(Point, Pawn.GetSimpleCollisionHalfHeight() + 2.0), FRotator::ZeroRotator,
		false, nullptr, ETeleportType::TeleportPhysics);
}

void ARPGZoneGenerator::WatchPlayer()
{
	URPGHealthComponent* Health = URPGHealthComponent::Find(FindPlayer());
	if (Health && WatchedHealth.Get() != Health)
	{
		WatchedHealth = Health;
		Health->OnDeath.AddUObject(this, &ARPGZoneGenerator::HandlePlayerDeath);
		Health->OnHealthChanged.AddUObject(this, &ARPGZoneGenerator::HandlePlayerHealth);
	}
}

void ARPGZoneGenerator::HandlePlayerDeath(const FRPGDamageInfo& Info)
{
	bPlayerDead = true;
}

void ARPGZoneGenerator::HandlePlayerHealth(float Health, float MaxHealth)
{
	if (!bPlayerDead || Health <= 0.f)
	{
		return;
	}
	// The mage has just moved to its own respawn point and filled its health. Still the same frame, so nobody sees it there.
	bPlayerDead = false;
	FVector2D Point = StartPoint;
	if (EncounterComponent)
	{
		EncounterComponent->HandlePlayerRespawn();
		EncounterComponent->GetCheckpoint(Point);
	}
	APawn* Pawn = FindPlayer();
	if (Pawn && FVector2D::Distance(FVector2D(Pawn->GetActorLocation()), Point) > 150.0)
	{
		MovePlayer(*Pawn, Point);
	}
}

bool ARPGZoneGenerator::CanLeave() const
{
	if (bTravelling)
	{
		return false;
	}
	if (EncounterComponent)
	{
		return !EncounterComponent->IsFightRunning();
	}
	const APawn* Player = FindPlayer();
	for (TActorIterator<APawn> It(GetWorld()); Player && It; ++It)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(*It);
		if (Health && Health->Team == ERPGTeam::Enemy && Health->IsAlive()
			&& FVector::Dist2D(It->GetActorLocation(), Player->GetActorLocation()) < RPGZoneBuild::EnemyNear)
		{
			return false;
		}
	}
	return true;
}

void ARPGZoneGenerator::Travel(FName ZoneId)
{
	if (bTravelling)
	{
		return;
	}
	bTravelling = true;
	TravelZone = ZoneId;
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager)
	{
		// Stays black until PlacePlayer fades in again.
		PC->PlayerCameraManager->StartCameraFade(0.f, 1.f, RPGZoneBuild::FadeOutTime, FLinearColor::Black, false, true);
	}
	GetWorldTimerManager().SetTimer(TravelTimer, this, &ARPGZoneGenerator::FinishTravel, RPGZoneBuild::FadeOutTime + 0.05f, false);
}

void ARPGZoneGenerator::FinishTravel()
{
	LoadZone(FName(TravelZone));
}

// Construction

UStaticMesh* ARPGZoneGenerator::GetShape(RPGZone::EShape Shape) const
{
	const int32 Index = int32(Shape);
	return ShapeMeshes.IsValidIndex(Index) ? ShapeMeshes[Index].Get() : nullptr;
}

UMaterialInstanceDynamic* ARPGZoneGenerator::GetMaterial(const FLinearColor& Color, bool bGlow, float Roughness, UMaterialInterface* Base)
{
	if (!Base)
	{
		Base = bGlow ? GlowBase : SurfaceBase;
	}
	const FString Key = FString::Printf(TEXT("%s_%.3f_%.3f_%.3f_%.2f"), *GetNameSafe(Base), Color.R, Color.G, Color.B, Roughness);
	if (const TObjectPtr<UMaterialInstanceDynamic>* Existing = Materials.Find(Key))
	{
		return *Existing;
	}

	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(Base, this);
	if (Material)
	{
		const FLinearColor Opaque(Color.R, Color.G, Color.B, 1.f);
		if (bGlow)
		{
			// Unlit widget material: white texture times this tint, which may exceed 1.
			Material->SetVectorParameterValue(TEXT("TintColorAndOpacity"), Opaque);
		}
		else
		{
			Material->SetVectorParameterValue(TEXT("Color"), Opaque);
			Material->SetScalarParameterValue(TEXT("Roughness"), Roughness);
		}
	}
	Materials.Add(Key, Material);
	return Material;
}

UHierarchicalInstancedStaticMeshComponent* ARPGZoneGenerator::AddInstances(UStaticMesh* Mesh, UMaterialInterface* Material,
	const TArray<FTransform>& Transforms, bool bBlocks, bool bCastShadow)
{
	if (!Mesh || Transforms.IsEmpty())
	{
		return nullptr;
	}

	UHierarchicalInstancedStaticMeshComponent* Instances = NewObject<UHierarchicalInstancedStaticMeshComponent>(this);
	Instances->SetMobility(EComponentMobility::Movable);
	Instances->SetupAttachment(SceneRoot);
	Instances->SetStaticMesh(Mesh);
	if (Material)
	{
		Instances->SetMaterial(0, Material);
	}
	Instances->SetCanEverAffectNavigation(false);
	Instances->SetCastShadow(bCastShadow);
	if (bBlocks)
	{
		Instances->SetCollisionObjectType(ECC_WorldStatic);
		Instances->SetCollisionResponseToAllChannels(ECR_Block);
		Instances->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}
	else
	{
		Instances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Instances->RegisterComponent();
	Instances->AddInstances(Transforms, /*bShouldReturnIndices*/ false, /*bWorldSpace*/ true, /*bUpdateNavigation*/ false);
	ZoneComponents.Add(Instances);
	return Instances;
}

UStaticMeshComponent* ARPGZoneGenerator::AddGlow(RPGZone::EShape Shape, const FTransform& Transform, const FLinearColor& Color)
{
	UStaticMeshComponent* Glow = NewObject<UStaticMeshComponent>(this);
	Glow->SetMobility(EComponentMobility::Movable);
	Glow->SetupAttachment(SceneRoot);
	Glow->SetStaticMesh(GetShape(Shape));
	Glow->SetMaterial(0, GetMaterial(Color, true, 1.f));
	Glow->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Glow->SetCanEverAffectNavigation(false);
	Glow->SetCastShadow(false);
	Glow->SetRelativeTransform(Transform);
	Glow->RegisterComponent();
	ZoneComponents.Add(Glow);
	return Glow;
}

UPointLightComponent* ARPGZoneGenerator::AddLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius)
{
	UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetupAttachment(SceneRoot);
	Light->SetRelativeLocation(Location);
	Light->SetCastShadows(false);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(Candelas);
	Light->SetLightColor(RPGZoneBuild::Normalized(Color));
	Light->SetAttenuationRadius(Radius);
	Light->SetMaxDrawDistance(7000.f);
	Light->SetMaxDistanceFadeRange(1000.f);
	Light->RegisterComponent();
	ZoneComponents.Add(Light);
	return Light;
}

bool ARPGZoneGenerator::BuildStage()
{
	FRPGStageData Stage;
	if (!FRPGStageData::Load(Zone.Id, Stage))
	{
		return false;
	}

	// An invisible slab carries everyone. The painted floor lies on it, and blockers keep everyone on the painted floor.
	const double Size = 12000.0;
	Ground->SetStaticMesh(GetShape(RPGZone::EShape::Cube));
	Ground->SetWorldLocation(FVector(0.0, 1000.0, -50.0));
	Ground->SetWorldScale3D(FVector(Size / 100.0, Size / 100.0, 1.0));
	Ground->SetCollisionObjectType(ECC_WorldStatic);
	Ground->SetCollisionResponseToAllChannels(ECR_Block);
	Ground->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Ground->SetVisibility(false);
	for (UBoxComponent* Wall : Walls)
	{
		Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	StageBuilder.Build(*this, Stage, Zone.Id, ZoneComponents);
	ApplyStageLook(Stage);
	SetCamera(&Stage.Camera);

	Encounter = Stage.Encounter;
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		for (int32 Index = 0; Index + 3 < Stage.Floors.Num(); Index += 4)
		{
			Events->Floors.Emplace(FVector2D(Stage.Floors[Index], Stage.Floors[Index + 1]), FVector2D(Stage.Floors[Index + 2], Stage.Floors[Index + 3]));
		}
	}
	Layout.Camps.Reset();
	if (Stage.Ritual.Num() == 2)
	{
		Layout.Arena = FVector2D(Stage.Ritual[0], Stage.Ritual[1]);
		Layout.ArenaRadius = 520.f;
		RPGZone::FCamp Camp;
		Camp.Centre = Layout.Arena - FVector2D(150.0, 650.0);
		Camp.Radius = 380.f;
		Layout.Camps.Add(Camp);
	}
	if (Encounter.IsPath())
	{
		BuildPath(Stage);
	}
	if (Stage.Grey)
	{
		BuildGreyStage(Stage);
	}
	return true;
}

void ARPGZoneGenerator::BuildPath(const FRPGStageData& Stage)
{
	StartPoint = FRPGEncounterData::ToPoint(Encounter.Start);
	ExitArea = FRPGEncounterData::ToBox(Encounter.Exit);
	BossId = Encounter.Boss.Enemy.IsNone() ? Zone.BossId : Encounter.Boss.Enemy;
	BossDisguise = Encounter.Boss.Hides;
	Layout.Arena = FRPGEncounterData::ToPoint(Encounter.Boss.At);
	Layout.ArenaRadius = 520.f;

	// A path may be longer than the usual slab.
	FBox2D Extent(FVector2D(-RPGZoneBuild::StageGround, 1000.0 - RPGZoneBuild::StageGround), FVector2D(RPGZoneBuild::StageGround, 1000.0 + RPGZoneBuild::StageGround));
	const auto Include = [&Extent](const FBox2D& Area)
	{
		if (Area.bIsValid)
		{
			Extent += Area.ExpandBy(RPGZoneBuild::StageGroundMargin);
		}
	};
	Include(FBox2D(StartPoint, StartPoint));
	Include(ExitArea);
	for (int32 Index = 0; Index <= Encounter.Fights.Num(); ++Index)
	{
		Include(FRPGEncounterData::ToBox(Encounter.GetFight(Index).Court));
	}
	for (const FRPGStageBlocker& Blocker : Stage.Blockers)
	{
		if (Blocker.Min.Num() == 2 && Blocker.Max.Num() == 2)
		{
			Include(FBox2D(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max)));
		}
	}
	Ground->SetWorldLocation(FVector(Extent.GetCenter(), -50.0));
	Ground->SetWorldScale3D(FVector(Extent.GetSize().X / 100.0, Extent.GetSize().Y / 100.0, 1.0));

	for (int32 Index = 0; Index <= Encounter.Fights.Num(); ++Index)
	{
		const TArray<double>& Areas = Encounter.GetFight(Index).Barriers;
		for (int32 First = 0; First + 3 < Areas.Num(); First += 4)
		{
			AddBarrier(FRPGEncounterData::ToBox(Areas, First), Index);
		}
	}
	if (ExitArea.bIsValid)
	{
		AddBarrier(ExitArea, INDEX_NONE);
		Barriers.Last()->SetClosed(true);
	}
}

void ARPGZoneGenerator::AddBarrier(const FBox2D& Area, int32 Fight)
{
	URPGBarrierComponent* Barrier = NewObject<URPGBarrierComponent>(this);
	Barrier->SetMobility(EComponentMobility::Movable);
	Barrier->SetupAttachment(SceneRoot);
	Barrier->RegisterComponent();
	ZoneComponents.Add(Barrier);
	Barrier->Setup(Area, Fight, ZoneComponents);
	Barriers.Add(Barrier);
}

void ARPGZoneGenerator::BuildGreyStage(const FRPGStageData& Stage)
{
	Ground->SetVisibility(true);
	Ground->SetMaterial(0, GetMaterial(FLinearColor(0.16f, 0.16f, 0.17f), false, 0.95f));
	TArray<FTransform> Boxes;
	for (const FRPGStageBlocker& Blocker : Stage.Blockers)
	{
		if (Blocker.Min.Num() == 2 && Blocker.Max.Num() == 2)
		{
			const FBox2D Area(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max));
			Boxes.Emplace(FRotator::ZeroRotator, FVector(Area.GetCenter(), RPGZoneBuild::GreyWallHeight * 0.5),
				FVector(Area.GetSize().X, Area.GetSize().Y, RPGZoneBuild::GreyWallHeight) / 100.0);
		}
	}
	AddInstances(GetShape(RPGZone::EShape::Cube), GetMaterial(FLinearColor(0.4f, 0.4f, 0.42f), false, 0.9f), Boxes, false, true);
}

void ARPGZoneGenerator::ApplyStageLook(const FRPGStageData& Stage)
{
	// Moonlight from behind the castle on the left. It draws edges and long shadows, the fires do the rest.
	const FRPGStageLook& Look = Stage.Look;
	const auto ToColor = [](const TArray<double>& Values) { return Values.Num() == 3 ? FLinearColor(Values[0], Values[1], Values[2]) : FLinearColor::White; };
	Sun->SetWorldRotation(FRotator(Look.MoonPitch, Look.MoonYaw, 0.f));
	Sun->SetLightColor(ToColor(Look.MoonColor));
	Sun->SetIntensity(Look.Moon);
	Sun->SetForwardShadingPriority(1);
	Sun->SetVolumetricScatteringIntensity(Look.MoonShafts);
	SkyLight->SetIntensity(Look.Sky);
	SkyLight->SetLightColor(FLinearColor(0.7f, 0.8f, 1.f));

	// Skylight that reaches every corner, without shadows: what is dark stays blue and readable instead of black.
	UDirectionalLightComponent* Fill = NewObject<UDirectionalLightComponent>(this);
	Fill->SetMobility(EComponentMobility::Movable);
	Fill->SetupAttachment(SceneRoot);
	Fill->SetWorldRotation(FRotator(-58.f, 25.f, 0.f));
	Fill->SetLightColor(FLinearColor(0.6f, 0.7f, 1.f));
	Fill->SetIntensity(Look.Fill);
	Fill->SetCastShadows(false);
	Fill->bAtmosphereSunLight = false;
	Fill->SetSpecularScale(0.25f);
	Fill->RegisterComponent();
	ZoneComponents.Add(Fill);

	Fog->SetFogDensity(Look.Haze);
	Fog->SetFogHeightFalloff(0.35f);
	Fog->SetFogInscatteringColor(ToColor(Look.HazeColor));
	Fog->SetVolumetricFogDistance(5500.f);
	Fog->SetVolumetricFogExtinctionScale(1.3f);
	Fog->SetVolumetricFogAlbedo(FColor(150, 170, 215));

	FPostProcessSettings& Settings = PostProcess->Settings;
	// Many small lights with shadows are what makes the place. MegaLights keeps their cost flat.
	Settings.bOverride_bMegaLights = true;
	Settings.bMegaLights = true;
	// The night stays night: no adaptation.
	Settings.AutoExposureMinBrightness = 0.f;
	Settings.AutoExposureMaxBrightness = 0.f;
	Settings.AutoExposureBias = Look.Exposure;
	Settings.BloomIntensity = Look.Bloom;
	if (Look.Glare)
	{
		// Bloom in the shape of real glare, with rays, instead of a soft disc.
		Settings.bOverride_BloomMethod = true;
		Settings.BloomMethod = BM_FFT;
	}
	Settings.VignetteIntensity = Look.Vignette;
	Settings.LensFlareIntensity = Look.LensFlare;
	if (Look.Blur > 0.f)
	{
		Settings.bOverride_DepthOfFieldFocalDistance = true;
		Settings.DepthOfFieldFocalDistance = Stage.Camera.Arm;
		Settings.bOverride_DepthOfFieldFstop = true;
		Settings.DepthOfFieldFstop = 1.4f / Look.Blur;
		Settings.bOverride_DepthOfFieldSensorWidth = true;
		Settings.DepthOfFieldSensorWidth = 60.f;
	}
	const FLinearColor Dark = ToColor(Look.ShadowTint);
	const FLinearColor Bright = ToColor(Look.LightTint);
	Settings.bOverride_ColorGainShadows = true;
	Settings.ColorGainShadows = FVector4(Dark.R, Dark.G, Dark.B, 1.0);
	Settings.bOverride_ColorGainHighlights = true;
	Settings.ColorGainHighlights = FVector4(Bright.R, Bright.G, Bright.B, 1.0);
	Settings.ColorSaturation = FVector4(1.0, 1.0, 1.0, 1.02);
	Settings.ColorContrast = FVector4(1.0, 1.0, 1.0, 1.1);
	Settings.ColorGain = FVector4(1.0, 1.0, 1.0, 1.0);
}

void ARPGZoneGenerator::SetCamera(const FRPGStageCamera* Look)
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
	USpringArmComponent* Boom = Pawn ? Pawn->FindComponentByClass<USpringArmComponent>() : nullptr;
	UCameraComponent* Camera = Pawn ? Pawn->FindComponentByClass<UCameraComponent>() : nullptr;
	if (!Boom || !Camera)
	{
		return;
	}
	if (!UsualCamera)
	{
		FRPGStageCamera Usual;
		Usual.Pitch = -Boom->GetRelativeRotation().Pitch;
		Usual.Fov = Camera->FieldOfView;
		Usual.Arm = Boom->TargetArmLength;
		Usual.Ahead = Boom->TargetOffset.X;
		UsualCamera = Usual;
	}
	const FRPGStageCamera& Chosen = Look ? *Look : *UsualCamera;
	Boom->SetRelativeRotation(FRotator(-Chosen.Pitch, 0.f, 0.f));
	Boom->TargetArmLength = Chosen.Arm;
	Boom->TargetOffset = FVector(Chosen.Ahead, 0.f, 0.f);
	Camera->SetFieldOfView(Chosen.Fov);
}

void ARPGZoneGenerator::BuildGround()
{
	using RPGZone::EShape;
	using RPGZone::FCamp;
	using RPGZone::FLayout;

	const double GroundSize = (Layout.HalfExtent + RPGZoneBuild::GroundOverhang) * 2.0;
	Ground->SetVisibility(true);
	Ground->SetStaticMesh(GetShape(EShape::Cube));
	Ground->SetMaterial(0, GetMaterial(Zone.GroundColor, false, 0.95f));
	Ground->SetWorldLocation(FVector(Layout.Centre, -50.0));
	Ground->SetWorldScale3D(FVector(GroundSize / 100.0, GroundSize / 100.0, 1.0));
	Ground->SetCollisionObjectType(ECC_WorldStatic);
	Ground->SetCollisionResponseToAllChannels(ECR_Block);
	Ground->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);

	const double Half = Layout.HalfExtent;
	const double Offset = Half + RPGZoneBuild::WallThickness * 0.5;
	const FVector2D WallOffsets[] = { FVector2D(Offset, 0.0), FVector2D(-Offset, 0.0), FVector2D(0.0, Offset), FVector2D(0.0, -Offset) };
	for (int32 Index = 0; Index < Walls.Num(); ++Index)
	{
		UBoxComponent* Wall = Walls[Index];
		const bool bAcrossX = Index < 2;
		const double Thin = RPGZoneBuild::WallThickness * 0.5;
		const double Long = Half + RPGZoneBuild::WallThickness;
		Wall->SetBoxExtent(FVector(bAcrossX ? Thin : Long, bAcrossX ? Long : Thin, RPGZoneBuild::WallHeight * 0.5));
		Wall->SetWorldLocation(FVector(Layout.Centre + WallOffsets[Index], RPGZoneBuild::WallHeight * 0.5 - 100.0));
		Wall->SetCollisionObjectType(ECC_WorldStatic);
		Wall->SetCollisionResponseToAllChannels(ECR_Block);
		Wall->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Wall->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Wall->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	}

	// Everything below is flat dressing made of thin discs.
	FRandomStream Random(int32(HashCombine(uint32(Zone.Seed), 101u)));
	UStaticMesh* DiscMesh = GetShape(EShape::Cylinder);
	const auto AddDiscs = [&](const TArray<FTransform>& Discs, const FLinearColor& Color, float Roughness, UMaterialInterface* Base = nullptr)
	{
		AddInstances(DiscMesh, GetMaterial(Color, false, Roughness, Base ? Base : PatchBase.Get()), Discs, false, false);
	};

	TArray<FTransform> LightPatches;
	TArray<FTransform> DarkPatches;
	for (int32 Index = 0; Index < 260; ++Index)
	{
		const double Reach = Half + 800.0;
		const FVector2D Point = Layout.Centre + FVector2D(Random.FRandRange(-Reach, Reach), Random.FRandRange(-Reach, Reach));
		const double Width = Random.FRandRange(220.0, 620.0);
		// The two colours get slightly different heights, because they overlap.
		const bool bLight = Index % 2 == 0;
		(bLight ? LightPatches : DarkPatches).Add(RPGZoneBuild::Disc(Point, Width, Width * Random.FRandRange(0.6, 1.0),
			RPGZoneBuild::PatchHeight - (bLight ? 0.0 : 0.25), Random.FRandRange(0.0, 360.0)));
	}
	AddDiscs(LightPatches, RPGZoneBuild::Shade(Zone.GroundColor, 1.22f), 0.95f);
	AddDiscs(DarkPatches, RPGZoneBuild::Shade(Zone.GroundColor, 0.8f), 0.95f);

	TArray<FTransform> PathDiscs;
	for (const FVector2D& Sample : Layout.Path)
	{
		const FVector2D Jitter(Random.FRandRange(-25.0, 25.0), Random.FRandRange(-25.0, 25.0));
		const double Width = FLayout::PathHalfWidth * Random.FRandRange(1.45, 1.95);
		PathDiscs.Add(RPGZoneBuild::Disc(Sample + Jitter, Width, Width * Random.FRandRange(0.85, 1.0), RPGZoneBuild::PathHeight, Random.FRandRange(0.0, 360.0)));
	}
	for (const FCamp& Camp : Layout.Camps)
	{
		const int32 Steps = FMath::Max(2, FMath::CeilToInt32((Camp.Centre - Camp.Entrance).Size() / 90.0));
		for (int32 Step = 0; Step <= Steps; ++Step)
		{
			const FVector2D Point = FMath::Lerp(Camp.Entrance, Camp.Centre, double(Step) / Steps);
			PathDiscs.Add(RPGZoneBuild::Disc(Point, FLayout::TrailHalfWidth * Random.FRandRange(1.3, 1.8), FLayout::TrailHalfWidth * 1.5,
				RPGZoneBuild::PathHeight, Random.FRandRange(0.0, 360.0)));
		}
	}
	PathDiscs.Add(RPGZoneBuild::Disc(FVector2D::ZeroVector, FLayout::StartRadius * 1.5, FLayout::StartRadius * 1.35, RPGZoneBuild::PathHeight, 20.0));
	AddDiscs(PathDiscs, Zone.AccentColor, 0.9f);

	TArray<FTransform> Clearings;
	Clearings.Add(RPGZoneBuild::Disc(Layout.Arena, Layout.ArenaRadius * 2.0, Layout.ArenaRadius * 1.94, RPGZoneBuild::ClearingHeight, 0.0));
	for (const FCamp& Camp : Layout.Camps)
	{
		Clearings.Add(RPGZoneBuild::Disc(Camp.Centre, Camp.Radius * 1.7, Camp.Radius * 1.55, RPGZoneBuild::ClearingHeight, Random.FRandRange(0.0, 360.0)));
	}
	AddDiscs(Clearings, RPGZoneBuild::Shade(Zone.AccentColor, 0.72f), 0.95f);

	// Old blood. Thick around the camps and in the arena, with a few hints along the way.
	TArray<FTransform> Stains;
	const auto AddStains = [&](const FVector2D& Around, double Reach, int32 Count)
	{
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const double Angle = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
			const double Distance = FMath::Sqrt(double(Random.FRand())) * Reach;
			const FVector2D Point = Around + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Distance;
			const double Width = Random.FRandRange(35.0, 170.0);
			Stains.Add(RPGZoneBuild::Disc(Point, Width, Width * Random.FRandRange(0.45, 0.9), RPGZoneBuild::StainHeight, Random.FRandRange(0.0, 360.0)));
		}
	};
	for (const FCamp& Camp : Layout.Camps)
	{
		AddStains(Camp.Centre, Camp.Radius * 0.85, 9);
	}
	AddStains(Layout.Arena, Layout.ArenaRadius * 0.9, 34);
	for (int32 Index = 18; Index < Layout.Path.Num(); Index += 14)
	{
		AddStains(Layout.Path[Index], 150.0, 2);
	}
	AddDiscs(Stains, FLinearColor(0.075f, 0.006f, 0.006f), 0.5f, StainBase);

	const FTransform Pond = RPGZoneBuild::Disc(Layout.Pond, Layout.PondRadius * 2.0, Layout.PondRadius * 1.7, RPGZoneBuild::ClearingHeight, 0.0);
	if (Theme.bPondGlows)
	{
		AddGlow(EShape::Cylinder, Pond, Theme.PondColor);
		AddLight(FVector(Layout.Pond, 140.0), Theme.PondColor, 25.f, 900.f);
	}
	else
	{
		AddDiscs({ Pond }, Theme.PondColor, 0.06f);
	}
}

void ARPGZoneGenerator::BuildProps()
{
	// Each prop has its own random stream, so importing art for one leaves the others where they were.
	for (int32 Index = 0; Index < Theme.Props.Num(); ++Index)
	{
		BuildProp(Theme.Props[Index], Index);
	}
}

void ARPGZoneGenerator::BuildProp(const RPGZone::FProp& Prop, int32 PropIndex)
{
	FRandomStream Random(int32(HashCombine(uint32(Zone.Seed), uint32(PropIndex + 1) * 7919u)));
	const TArray<FTransform> Placed = PlaceProp(Prop, Random);
	if (Placed.IsEmpty())
	{
		return;
	}

	const bool bSmall = Prop.Height <= RPGZoneBuild::SmallPropHeight;
	const auto Finish = [bSmall](UHierarchicalInstancedStaticMeshComponent* Instances)
	{
		if (Instances && bSmall)
		{
			Instances->SetCullDistances(int32(RPGZoneBuild::SmallPropCullDistance * 0.85f), int32(RPGZoneBuild::SmallPropCullDistance));
		}
	};

	const FString ThemeName = RPGZone::GetThemeName(Zone.Theme);
	const FString AssetName = FString::Printf(TEXT("SM_%s_%s"), *ThemeName, Prop.Name);
	const FString Package = FString::Printf(TEXT("/Game/Environment/%s/%s"), *ThemeName, *AssetName);
	UStaticMesh* Imported = FPackageName::DoesPackageExist(Package)
		? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *AssetName))
		: nullptr;

	if (Imported)
	{
		Finish(AddInstances(Imported, nullptr, Placed, Prop.bBlocks, !bSmall));
	}
	else
	{
		TArray<RPGZoneBuild::FBatch> Batches;
		for (const FTransform& Transform : Placed)
		{
			const bool bAlternate = Random.FRand() < 0.5f;
			const bool bGlowAllowed = NumGlowParts < MaxGlowParts;
			for (const RPGZone::FPart& Part : Prop.Parts)
			{
				const FTransform World = RPGZoneBuild::PartTransform(Part) * Transform;
				const FLinearColor& Color = bAlternate ? Part.AltColor : Part.Color;
				if (Part.bGlow && bGlowAllowed)
				{
					AddGlow(Part.Shape, World, Color);
					++NumGlowParts;
				}
				else
				{
					RPGZoneBuild::AddToBatch(Batches, Part.Shape, Color, Prop.bBlocks && Part.bCollide, World);
				}
			}
		}
		for (const RPGZoneBuild::FBatch& Batch : Batches)
		{
			Finish(AddInstances(GetShape(Batch.Shape), GetMaterial(Batch.Color, false, 0.85f), Batch.Transforms, Batch.bCollide, !bSmall));
		}
	}

	if (Prop.LightIntensity > 0.f)
	{
		for (const FTransform& Transform : Placed)
		{
			if (NumAccentLights >= MaxAccentLights)
			{
				break;
			}
			AddLight(Transform.TransformPosition(FVector(0.0, 0.0, Prop.LightHeight)), Prop.LightColor, Prop.LightIntensity, 650.f);
			++NumAccentLights;
		}
	}
}

bool ARPGZoneGenerator::IsSpotFree(const FVector2D& Point, float Radius) const
{
	for (const FVector& Other : Occupied)
	{
		const double Space = Other.Z + Radius;
		if (FVector2D::DistSquared(Point, FVector2D(Other.X, Other.Y)) < Space * Space)
		{
			return false;
		}
	}
	return true;
}

TArray<FTransform> ARPGZoneGenerator::PlaceProp(const RPGZone::FProp& Prop, FRandomStream& Random)
{
	using RPGZone::EPlace;
	using RPGZone::FCamp;
	using RPGZone::FLayout;

	TArray<FTransform> Result;
	const auto Place = [&](const FVector2D& Point, double Yaw)
	{
		const double Scale = Random.FRandRange(Prop.MinScale, Prop.MaxScale);
		Result.Emplace(FRotator(0.0, Yaw, 0.0), FVector(Point, 0.0), FVector(Scale));
		if (Prop.Radius > 0.f)
		{
			Occupied.Add(FVector(Point, Prop.Radius * Scale * 0.5));
		}
	};
	const auto RandomYaw = [&]()
	{
		return Prop.bFacesCamera ? Random.FRandRange(-28.0, 28.0) : Random.FRandRange(0.0, 360.0);
	};
	/** Half of the spacing belongs to each neighbour. */
	const auto IsFree = [&](const FVector2D& Point) { return Prop.Radius <= 0.f || IsSpotFree(Point, Prop.Radius * 0.5f); };

	/** Evenly around a circle, facing outwards, skipping spots on a path or in front of the view. */
	const auto PlaceRing = [&](const FVector2D& Centre, double Radius, int32 Count, float MinClearance)
	{
		const double First = Random.FRandRange(0.0, 360.0);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const double Yaw = First + 360.0 * Index / Count;
			const FVector2D Point = Centre + FVector2D(FRotator(0.0, Yaw, 0.0).Vector()) * (Radius + Random.FRandRange(-20.0, 40.0));
			if (Layout.GetClearance(Point) >= MinClearance && Layout.KeepsViewOpen(Point, Prop.Height) && IsFree(Point))
			{
				Place(Point, Yaw);
			}
		}
	};

	switch (Prop.Place)
	{
	case EPlace::ArenaCentre:
		Place(Layout.Arena, 0.0);
		break;

	case EPlace::ArenaRim:
		PlaceRing(Layout.Arena, Layout.ArenaRadius + 80.0, Prop.Count, 30.f);
		break;

	case EPlace::PondRim:
		PlaceRing(Layout.Pond, Layout.PondRadius, Prop.Count, -60.f);
		break;

	case EPlace::CampCentre:
		for (const FCamp& Camp : Layout.Camps)
		{
			Place(Camp.Centre, RandomYaw());
		}
		break;

	case EPlace::CampRim:
		for (const FCamp& Camp : Layout.Camps)
		{
			// Around the far side from the entrance. Tall ones only where they do not hide the camp.
			for (int32 Index = 0; Index < Prop.Count; ++Index)
			{
				for (int32 Try = 0; Try < 14; ++Try)
				{
					const double Yaw = Random.FRandRange(0.0, 360.0);
					const FVector2D Direction(FRotator(0.0, Yaw, 0.0).Vector());
					const FVector2D Point = Camp.Centre + Direction * (Camp.Radius + 40.0);
					if (Layout.GetClearance(Point) > 10.f && Layout.KeepsViewOpen(Point, Prop.Height) && IsFree(Point))
					{
						Place(Point, Prop.bFacesCamera ? RandomYaw() : Yaw);
						break;
					}
				}
			}
		}
		break;

	case EPlace::PathSide:
	{
		// Runs of a few panels on one side. A panel is two metres long and path samples are one metre apart.
		double Side = 1.0;
		for (int32 Start = Random.RandRange(8, 14); Start + 2 < Layout.Path.Num() && Result.Num() < Prop.Count; Start += Random.RandRange(3, 9))
		{
			Side = -Side;
			const int32 Panels = Random.RandRange(2, 5);
			for (int32 Panel = 0; Panel < Panels && Start + 2 < Layout.Path.Num(); ++Panel, Start += 2)
			{
				const FVector2D Tangent = (Layout.Path[Start + 2] - Layout.Path[Start]).GetSafeNormal();
				const FVector2D Normal(-Tangent.Y, Tangent.X);
				const FVector2D Point = Layout.Path[Start + 1] + Normal * Side * (FLayout::PathHalfWidth + 45.0);
				const bool bClear = Layout.GetClearance(Point) > 25.f
					&& Layout.GetClearance(Point + Tangent * 95.0) > 15.f
					&& Layout.GetClearance(Point - Tangent * 95.0) > 15.f;
				if (bClear && Result.Num() < Prop.Count)
				{
					Place(Point, FMath::RadiansToDegrees(FMath::Atan2(Tangent.Y, Tangent.X)));
					Occupied.Add(FVector(Point, 85.0));
				}
			}
		}
		break;
	}

	default:
	{
		const bool bOpen = Prop.Place == EPlace::Open;
		const bool bWild = Prop.Place == EPlace::Wild;
		const float MinClearance = bOpen ? -170.f : Prop.Radius * 0.6f + 20.f;
		const float MaxClearance = bOpen ? 420.f : bWild ? TNumericLimits<float>::Max() : 480.f;
		const double Reach = Layout.HalfExtent + (bWild ? RPGZoneBuild::BorderDepth : -80.f);

		const int32 MaxTries = Prop.Count * 40;
		for (int32 Try = 0; Try < MaxTries && Result.Num() < Prop.Count; ++Try)
		{
			FVector2D Point;
			// Most of the budget goes where the camera looks: along the path and its clearings.
			if (!bWild || Random.FRand() < 0.62f)
			{
				const FVector2D Anchor = Random.FRand() < 0.6f || Layout.Camps.IsEmpty()
					? Layout.Path[Random.RandRange(0, Layout.Path.Num() - 1)]
					: Layout.Camps[Random.RandRange(0, Layout.Camps.Num() - 1)].Centre;
				const double Spread = bWild ? 1700.0 : 950.0;
				Point = Anchor + FVector2D(Random.FRandRange(-Spread, Spread), Random.FRandRange(-Spread, Spread));
			}
			else
			{
				Point = Layout.Centre + FVector2D(Random.FRandRange(-Reach, Reach), Random.FRandRange(-Reach, Reach));
			}
			if (!Layout.IsInside(Point, float(Layout.HalfExtent - Reach)))
			{
				continue;
			}
			const float Clearance = Layout.GetClearance(Point);
			if (Clearance < MinClearance || Clearance > MaxClearance || !Layout.KeepsViewOpen(Point, Prop.Height) || !IsFree(Point))
			{
				continue;
			}
			// Nothing grows in the pond, on the ritual circle or in a campfire.
			if (bOpen && ((Point - Layout.Pond).Size() < Layout.PondRadius + 30.0 || (Point - Layout.Arena).Size() < 560.0))
			{
				continue;
			}
			Place(Point, RandomYaw());
		}
		break;
	}
	}
	return Result;
}

// Flow

void ARPGZoneGenerator::EnterZone()
{
	if (USpringArmComponent* Boom = LaggedBoom.Get())
	{
		Boom->bEnableCameraLag = true;
	}
	LaggedBoom.Reset();
	WatchPlayer();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnZoneEntered.Broadcast(Zone.Id);
	}
	SpawnEnemies();
}

AActor* ARPGZoneGenerator::SpawnEnemyAt(FName EnemyId, const FVector2D& Point)
{
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events || !Events->SpawnEnemy.IsBound() || EnemyId.IsNone())
	{
		return nullptr;
	}

	// On the ground and facing back down the path, towards the player.
	AActor* Enemy = Events->SpawnEnemy.Execute(EnemyId, FTransform(FRotator(0.0, 180.0, 0.0), FVector(Point, 0.0)));
	if (Enemy)
	{
		SpawnedEnemies.Add(Enemy);
		if (EnemyId == BossId)
		{
			StageBuilder.HidePart(BossDisguise);
		}
	}
	return Enemy;
}

void ARPGZoneGenerator::SpawnEnemies()
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events || !Events->SpawnEnemy.IsBound())
	{
		UE_LOG(LogRPG, Warning, TEXT("Nothing is bound to SpawnEnemy, so %s has no enemies and its portal opens at once."), *Zone.Id.ToString());
		HandleBossMissing();
		return;
	}

	if (Encounter.IsPath())
	{
		URPGPathEncounterComponent* PathEncounter = NewObject<URPGPathEncounterComponent>(this);
		EncounterComponent = PathEncounter;
		PathEncounter->RegisterComponent();
		PathEncounter->OnBossMissing.BindUObject(this, &ARPGZoneGenerator::HandleBossMissing);
		PathEncounter->StartPath(Encounter, BossId, Barriers, FRPGEncounterSpawn::CreateUObject(this, &ARPGZoneGenerator::SpawnEnemyAt));
		return;
	}
	if (Encounter.Waves.Num() > 0)
	{
		EncounterComponent = NewObject<URPGEncounterComponent>(this);
		EncounterComponent->RegisterComponent();
		EncounterComponent->Start(Encounter, Zone.BossId, Layout.Arena, StageBuilder.GetCircle(), StageBuilder.GetCircleLight(),
			FRPGEncounterSpawn::CreateUObject(this, &ARPGZoneGenerator::SpawnEnemyAt));
		return;
	}

	FRandomStream Random(int32(HashCombine(uint32(Zone.Seed), 202u)));
	const int32 NumCamps = Layout.Camps.Num();
	if (NumCamps > 0 && Zone.EnemyIds.Num() > 0)
	{
		// Groups are a ring around the campfire. Each is led by one kind, with a few others mixed in.
		for (int32 CampIndex = 0; CampIndex < NumCamps; ++CampIndex)
		{
			const RPGZone::FCamp& Camp = Layout.Camps[CampIndex];
			const int32 GroupSize = Zone.EnemyCount / NumCamps + (CampIndex < Zone.EnemyCount % NumCamps ? 1 : 0);
			const FName Leader = Zone.EnemyIds[CampIndex % Zone.EnemyIds.Num()];
			const double FirstAngle = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
			for (int32 Index = 0; Index < GroupSize; ++Index)
			{
				const FName EnemyId = Random.FRand() < 0.6f ? Leader : Zone.EnemyIds[Random.RandRange(0, Zone.EnemyIds.Num() - 1)];
				const double Angle = FirstAngle + UE_DOUBLE_TWO_PI * Index / GroupSize;
				// Two rings, so that large groups do not overlap.
				const double Distance = Camp.Radius * (Index % 2 == 0 ? 0.72 : 0.42);
				SpawnEnemyAt(EnemyId, Camp.Centre + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Distance);
			}
		}
	}

	if (!SpawnEnemyAt(Zone.BossId, Layout.Arena + FVector2D(250.0, 0.0)))
	{
		UE_LOG(LogRPG, Warning, TEXT("Boss '%s' of %s was not spawned. Opening the portal."), *Zone.BossId.ToString(), *Zone.Id.ToString());
		HandleBossMissing();
	}
}

void ARPGZoneGenerator::HandleBossMissing()
{
	FinishArea();
	if (!NextZone.IsNone())
	{
		OpenPortal();
	}
}

void ARPGZoneGenerator::FinishArea()
{
	if (EncounterComponent)
	{
		EncounterComponent->HandleBossDefeated();
	}
	if (URPGWorldProgressComponent* Progress = FindProgress())
	{
		Progress->MarkCleared(Zone.Id);
	}
}

void ARPGZoneGenerator::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	if (!Event.bBoss || bBossDefeated || Event.EnemyId != BossId)
	{
		return;
	}
	bBossDefeated = true;
	FinishArea();

	// Leaves a moment for the kill. This also keeps the zone untouched while the event is still being broadcast.
	if (NextZone.IsNone())
	{
		GetWorldTimerManager().SetTimer(PortalTimer, this, &ARPGZoneGenerator::Celebrate, RPGZoneBuild::PortalDelay, false);
	}
	else
	{
		GetWorldTimerManager().SetTimer(PortalTimer, this, &ARPGZoneGenerator::OpenPortal, RPGZoneBuild::PortalDelay, false);
	}
}

void ARPGZoneGenerator::OpenPortal()
{
	using RPGZone::EShape;

	if (bPortalOpen)
	{
		return;
	}
	bPortalOpen = true;
	PortalAge = 0.f;
	// At the back of the arena, away from the loot of the boss.
	PortalLocation = FVector(Layout.Arena + FVector2D(Layout.ArenaRadius * 0.68, 0.0), 0.0);
	if (ExitArea.bIsValid)
	{
		PortalLocation = FVector(ExitArea.GetCenter(), 0.0);
		for (URPGBarrierComponent* Barrier : Barriers)
		{
			if (Barrier && Barrier->GetFight() == INDEX_NONE)
			{
				Barrier->SetClosed(false);
			}
		}
	}

	const FLinearColor& Glow = Theme.Glow;
	AddGlow(EShape::Cylinder, RPGZoneBuild::Disc(FVector2D(PortalLocation), 330.0, 300.0, 5.0, 0.0), RPGZoneBuild::Shade(Glow, 0.35f));
	AddGlow(EShape::Sphere, FTransform(FRotator::ZeroRotator, PortalLocation + FVector(12.0, 0.0, 165.0), FVector(0.12, 1.75, 2.35)), RPGZoneBuild::Shade(Glow, 0.7f));

	constexpr int32 NumStones = 16;
	for (int32 Index = 0; Index < NumStones; ++Index)
	{
		PortalRing.Add(AddGlow(Index % 2 == 0 ? EShape::Cube : EShape::Sphere, FTransform(PortalLocation), RPGZoneBuild::Shade(Glow, 1.5f)));
	}
	AddLight(PortalLocation + FVector(-90.0, 0.0, 170.0), Glow, 45.f, 1300.f);
	SetActorTickEnabled(true);

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGZone", "PortalOpen", "A portal has opened"));
	}
}

void ARPGZoneGenerator::Celebrate()
{
	if (bStage)
	{
		// A composed area ends quietly: the ritual is broken, and the end screen takes over.
		AddLight(FVector(Layout.Arena, 260.0), FLinearColor(1.f, 0.72f, 0.38f), 40.f, 1500.f);
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnNotification.Broadcast(Encounter.IsPath()
				? FText::Format(NSLOCTEXT("RPGZone", "AreaFree", "{0} is silent at last."), FText::FromString(Zone.DisplayName))
				: NSLOCTEXT("RPGZone", "CourtyardFree", "The ritual is broken. The courtyard is silent at last."));
		}
		return;
	}

	// The last boss is dead: light up the arena.
	constexpr int32 NumBeacons = 12;
	for (int32 Index = 0; Index < NumBeacons; ++Index)
	{
		const double Yaw = 360.0 * Index / NumBeacons;
		const FVector Direction = FRotator(0.0, Yaw, 0.0).Vector();
		const FLinearColor Hue = FLinearColor(float(Yaw), 0.85f, 1.f).HSVToLinearRGB();
		const FVector Location = FVector(Layout.Arena, 0.0) + Direction * (Layout.ArenaRadius * 0.75);
		AddGlow(RPGZone::EShape::Cylinder, FTransform(FRotator::ZeroRotator, Location + FVector(0.0, 0.0, 120.0), FVector(0.14, 0.14, 2.4)), RPGZoneBuild::Shade(Hue, 4.f));
		if (Index % 3 == 0)
		{
			AddLight(Location + FVector(0.0, 0.0, 160.0), Hue, 25.f, 1100.f);
		}
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGZone", "JourneyComplete", "The last tyrant has fallen. The six lands are free!"));
	}
}

void ARPGZoneGenerator::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	StageBuilder.Tick(GetWorld()->GetTimeSeconds());
	if (!bPortalOpen)
	{
		return;
	}
	PortalAge += DeltaSeconds;

	// The ring grows out of the ground, then keeps turning.
	const double Grow = FMath::InterpEaseOut(0.0, 1.0, FMath::Clamp(PortalAge / 0.8f, 0.f, 1.f), 3.f);
	for (int32 Index = 0; Index < PortalRing.Num(); ++Index)
	{
		if (UStaticMeshComponent* Stone = PortalRing[Index])
		{
			const double Angle = UE_DOUBLE_TWO_PI * Index / PortalRing.Num() + PortalAge * 0.7;
			const FVector Offset(0.0, FMath::Cos(Angle) * 112.0 * Grow, 165.0 * Grow + FMath::Sin(Angle) * 145.0 * Grow);
			const double Size = (Index % 2 == 0 ? 0.24 : 0.16) * Grow;
			Stone->SetWorldTransform(FTransform(FRotator(PortalAge * 60.0, PortalAge * 45.0, 0.0), PortalLocation + Offset, FVector(FMath::Max(Size, 0.01))));
		}
	}

	// A distance check instead of an overlap: it also works for a player who is already standing there,
	// and the zone is not torn down inside a collision callback.
	const APawn* Pawn = FindPlayer();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Pawn);
	const bool bAlive = !Health || Health->IsAlive();
	if (Pawn && bAlive && PortalAge > RPGZoneBuild::PortalArmTime)
	{
		const FVector Location = Pawn->GetActorLocation();
		const bool bInExit = ExitArea.bIsValid && ExitArea.IsInsideOrOn(FVector2D(Location));
		if (bInExit || FVector::DistSquared2D(Location, PortalLocation) < FMath::Square(RPGZoneBuild::PortalRadius))
		{
			Travel(NextZone);
		}
	}
}
