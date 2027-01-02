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
#include "Core/RPGTerrain.h"
#include "Core/RPGZoomComponent.h"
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
#include "World/RPGCampEncounterComponent.h"
#include "World/RPGLandmarkComponent.h"
#include "World/RPGNightDirector.h"
#include "World/RPGSceneryComponent.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGPathEncounterComponent.h"
#include "World/RPGTerrainBody.h"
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
	/** Ground around an open world. */
	constexpr double WorldGroundMargin = 6000.0;
	/** The moon only turns in steps, because every shadow has to be drawn anew for it. */
	constexpr float MoonStep = 0.1f;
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

	/** The sun falls where it matters: this wide around a watchfire and in the ring of a boss, in cm. */
	constexpr double FireGlade = 560.0;
	constexpr double BossGlade = 1250.0;
	TAutoConsoleVariable<FString> CVarLook(TEXT("rpg.Look"), TEXT(""), TEXT("Other values for the look of the land, for trying them out: Bloom=2;HazeColor=0.1,0.1,0.2. See FRPGStageLook."));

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
	Answering = CreateDefaultSubobject<URPGSceneryComponent>(TEXT("Answering"));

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
	const TArray<FRPGPlaceRow>* Places = Data ? Data->FindWorld(ZoneId) : nullptr;
	// An area of its own is flat, whatever land was here before. A place of the open land that is shown alone keeps its heights.
	if (URPGTerrainSubsystem* Terrain = GetWorld()->GetSubsystem<URPGTerrainSubsystem>())
	{
		Terrain->Clear();
		const FRPGPlaceRow* Alone = Data && !Places ? Data->FindPlace(ZoneId) : nullptr;
		if (Alone && Alone->At.Num() == 2)
		{
			Terrain->Load(Data->FindWorldOf(ZoneId), FVector2D(Alone->At[0], Alone->At[1]));
		}
	}
	bStage = Places ? BuildWorld(*Places) : BuildStage();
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
	GetWorldTimerManager().ClearTimer(CameraTimer);
	bTravelling = false;
	TravelPoint.Reset();
	PlaceId = NAME_None;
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
	if (Director)
	{
		Director->DestroyComponent();
		Director = nullptr;
	}
	RedMoon = 0.f;
	Weather.Reset(GetWorld());
	if (Landmarks)
	{
		Landmarks->DestroyComponent();
		Landmarks = nullptr;
	}
	if (OpenWorld)
	{
		OpenWorld->Clear();
		OpenWorld->DestroyComponent();
		OpenWorld = nullptr;
	}
	FillLight = nullptr;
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

	CutCamera(*Pawn);
}

void ARPGZoneGenerator::CutCamera(const APawn& Pawn)
{
	// Without this the camera would glide across the whole zone. Lag comes back in RestoreCameraLag.
	USpringArmComponent* Boom = Pawn.FindComponentByClass<USpringArmComponent>();
	if (Boom && Boom->bEnableCameraLag)
	{
		Boom->bEnableCameraLag = false;
		LaggedBoom = Boom;
	}
	const APlayerController* PC = Cast<APlayerController>(Pawn.GetController());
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
	Pawn.SetActorLocationAndRotation(FVector(Point, RPGTerrain::GetZ(this, Point, 0.0) + Pawn.GetSimpleCollisionHalfHeight() + 2.0), FRotator::ZeroRotator,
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
	const APawn* Pawn = FindPlayer();
	URPGWorldProgressComponent* Progress = FindProgress();
	if (OpenWorld && Pawn && Progress)
	{
		const FVector2D Point(Pawn->GetActorLocation());
		const FRPGPlace* Place = OpenWorld->FindPlaceAt(Point, PlaceId);
		Progress->DigGrave(Place ? Place->FindOpen(Point, 400.0) : Point);
	}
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
	if (Pawn && OpenWorld)
	{
		JumpTo(Point);
	}
	else if (Pawn && FVector2D::Distance(FVector2D(Pawn->GetActorLocation()), Point) > 150.0)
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

void ARPGZoneGenerator::TravelWithin(const FVector2D& Point)
{
	if (OpenWorld && !bTravelling)
	{
		TravelPoint = Point;
		Travel(Zone.Id);
	}
}

void ARPGZoneGenerator::FinishTravel()
{
	if (OpenWorld && TravelPoint.IsSet())
	{
		const FVector2D Point = TravelPoint.GetValue();
		TravelPoint.Reset();
		bTravelling = false;
		if (URPGCampEncounterComponent* Camps = Cast<URPGCampEncounterComponent>(EncounterComponent))
		{
			Camps->SetCheckpoint(Point);
		}
		JumpTo(Point);
		return;
	}
	LoadZone(FName(TravelZone));
}

void ARPGZoneGenerator::JumpTo(const FVector2D& Point)
{
	APawn* Pawn = FindPlayer();
	if (!Pawn || !OpenWorld)
	{
		return;
	}
	OpenWorld->LoadAround(Point);
	MovePlayer(*Pawn, Point);
	UpdateLook(Point, true);
	UpdatePlace(Point);
	CutCamera(*Pawn);
	GetWorldTimerManager().SetTimer(CameraTimer, this, &ARPGZoneGenerator::RestoreCameraLag, RPGZoneBuild::EnterDelay, false);
}

// Open world

bool ARPGZoneGenerator::BuildTerrain()
{
	const URPGTerrainSubsystem* Terrain = GetWorld()->GetSubsystem<URPGTerrainSubsystem>();
	if (!Terrain || !Terrain->IsThere())
	{
		return false;
	}
	URPGTerrainBody* Land = NewObject<URPGTerrainBody>(this);
	Land->SetupAttachment(RootComponent);
	Land->RegisterComponent();
	Land->Build();
	ZoneComponents.Add(Land);
	return true;
}

bool ARPGZoneGenerator::BuildWorld(const TArray<FRPGPlaceRow>& Rows)
{
	URPGTerrainSubsystem* Terrain = GetWorld()->GetSubsystem<URPGTerrainSubsystem>();
	const bool bHeights = Terrain && Terrain->Load(Zone.Id);
	OpenWorld = NewObject<URPGOpenWorldComponent>(this);
	OpenWorld->RegisterComponent();
	if (!OpenWorld->Build(Rows, ZoneComponents))
	{
		OpenWorld->DestroyComponent();
		OpenWorld = nullptr;
		return false;
	}

	// One slab under all of it. Nobody can run ahead of the ground.
	const FBox2D Extent = OpenWorld->GetBounds().ExpandBy(RPGZoneBuild::WorldGroundMargin);
	Ground->SetStaticMesh(GetShape(RPGZone::EShape::Cube));
	// With heights it only lies far below, for whoever would fall out of the land.
	Ground->SetWorldLocation(FVector(Extent.GetCenter(), bHeights ? -1500.0 : -50.0));
	Ground->SetWorldScale3D(FVector(Extent.GetSize().X / 100.0, Extent.GetSize().Y / 100.0, 1.0));
	Ground->SetCollisionObjectType(ECC_WorldStatic);
	Ground->SetCollisionResponseToAllChannels(ECR_Block);
	Ground->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Ground->SetVisibility(false);
	BuildTerrain();
	for (UBoxComponent* Wall : Walls)
	{
		Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	// A new character wakes up in the first place, everyone else at the last watchfire.
	StartPoint = OpenWorld->GetStart();
	if (URPGWorldProgressComponent* Progress = FindProgress())
	{
		const FRPGPlaceRow* Last = Rows.FindByPredicate([this](const FRPGPlaceRow& Row) { return Row.Boss == Zone.BossId; });
		if (Last && Progress->IsZoneCleared(Last->Id))
		{
			Progress->BeginNextNight(Rows, Zone.BossId);
		}
		URPGLandmarkComponent::FindStand(*OpenWorld, Progress->GetLastFire(), StartPoint);
	}
	OpenWorld->LoadAround(StartPoint);
	UpdateLook(StartPoint, true);
	return true;
}

void ARPGZoneGenerator::UpdateLook(const FVector2D& Eye, bool bAtOnce)
{
	const URPGOpenWorldComponent::FMix Mix = OpenWorld->GetMix(Eye);
	if (!Mix.Main)
	{
		return;
	}
	const FName Main = Mix.Main->Row.Id;
	const FName Other = Mix.Share > 0.f ? Mix.Other->Row.Id : NAME_None;
	bool bSame = Main == LookMain && Other == LookOther;
#if !UE_BUILD_SHIPPING
	static FString Tried;
	const FString Trying = RPGZoneBuild::CVarLook.GetValueOnGameThread();
	bSame &= Trying == Tried;
	Tried = Trying;
#endif
	if (!bAtOnce && bSame && !Weather.IsMoving() && FMath::IsNearlyEqual(Mix.Share, LookShare, 0.005f))
	{
		return;
	}
	if (bAtOnce)
	{
		ApplyStageLook(*Mix.Main->Stage);
	}
	if (bAtOnce || Main != LookMain)
	{
		SetCamera(&Mix.Main->Stage->Camera);
	}
	// On the border both sides give the same light, so changing them over there is not seen.
	const bool bTurnMoon = bAtOnce || FMath::Abs(Mix.Share - MoonShare) >= RPGZoneBuild::MoonStep || (!bSame && Other.IsNone());
	MoonShare = bTurnMoon ? Mix.Share : MoonShare;
	LookMain = Main;
	LookOther = Other;
	LookShare = Mix.Share;
	FRPGStageLook Look = FRPGStageLook::Mix(Mix.Main->Stage->Look, Mix.Other ? Mix.Other->Stage->Look : Mix.Main->Stage->Look, Mix.Share);
	// Without leaves above there is a roof
	bOpenSky = Look.Canopy > 0.f;
	if (bOpenSky)
	{
		Weather.Change(Look);
	}
	if (RedMoon > 0.f)
	{
		FRPGStageLook Red = Look;
		Red.MoonColor = { 1.0, 0.1, 0.06 };
		Red.Moon = Look.Moon * 1.2f;
		Red.HazeColor = { 0.085, 0.008, 0.008 };
		Red.ShadowTint = { 1.12, 0.92, 0.95 };
		Look = FRPGStageLook::Mix(Look, Red, RedMoon);
	}
	ApplyLook(Look, bTurnMoon);
}

void ARPGZoneGenerator::UpdateGlades(const FVector2D& Eye)
{
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Canopy || Now < NextGlades)
	{
		return;
	}
	NextGlades = Now + 0.2;
	struct FGlade
	{
		FVector2D At;
		double Radius;
		double Distance;
	};
	TArray<FGlade> Found;
	const auto Add = [&Found, &Eye](const FVector2D& At, double Radius) { Found.Add({ At, Radius, FVector2D::Distance(At, Eye) }); };
	for (const FRPGPlace& Place : OpenWorld->GetPlaces())
	{
		for (const FRPGPlaceSpot& Fire : Place.Row.Watchfires)
		{
			Add(Place.ToWorld(Fire.At), RPGZoneBuild::FireGlade);
		}
		if (!Place.Row.Boss.IsNone())
		{
			const FRPGStageData& Stage = *Place.Stage;
			Add(Stage.Ritual.Num() == 2 ? Place.ToWorld(Stage.Ritual) : Place.ToWorld(Stage.Encounter.Boss.At), RPGZoneBuild::BossGlade);
		}
	}
	Found.Sort([](const FGlade& A, const FGlade& B) { return A.Distance < B.Distance; });
	const FVector Along = Sun->GetForwardVector();
	static const FName Names[] = { TEXT("Glade0"), TEXT("Glade1"), TEXT("Glade2") };
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(Names); ++Index)
	{
		FLinearColor Glade(0.f, 0.f, 1.f, 0.f);
		if (Found.IsValidIndex(Index))
		{
			// On the plane that the pattern is made on: along the light down to a height of 0.
			const double Z = RPGTerrain::GetZ(this, Found[Index].At, 0.0);
			const FVector2D Flat = Found[Index].At - FVector2D(Along) / FMath::Min(Along.Z, -0.05) * Z;
			// It opens and closes far out of sight
			const float Share = static_cast<float>(1.0 - FMath::SmoothStep(4500.0, 6500.0, Found[Index].Distance));
			Glade = FLinearColor(static_cast<float>(Flat.X), static_cast<float>(Flat.Y), static_cast<float>(Found[Index].Radius), Share);
		}
		Canopy->SetVectorParameterValue(Names[Index], Glade);
	}
}

void ARPGZoneGenerator::SetRedMoon(float Share)
{
	RedMoon = Share;
	// The next look at the light is a new one.
	LookShare = -1.f;
}

void ARPGZoneGenerator::UpdatePlace(const FVector2D& Eye)
{
	const FRPGPlace* Place = OpenWorld->FindPlaceAt(Eye, PlaceId);
	if (Place && Place->Row.Id != PlaceId)
	{
		PlaceId = Place->Row.Id;
		UE_LOG(LogRPG, Log, TEXT("World: the player enters %s"), *PlaceId.ToString());
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnPlaceEntered.Broadcast(PlaceId);
		}
	}
}

void ARPGZoneGenerator::TickWorld()
{
	const APawn* Player = FindPlayer();
	if (!Player)
	{
		return;
	}
	const FVector2D Eye(Player->GetActorLocation());
	FVector2D Checkpoint = StartPoint;
	if (EncounterComponent)
	{
		EncounterComponent->GetCheckpoint(Checkpoint);
	}
	OpenWorld->Stream(Eye, bPlayerDead ? &Checkpoint : nullptr);
	Weather.Tick(*GetWorld(), Eye, bOpenSky, GetWorld()->GetDeltaSeconds());
	UpdateLook(Eye, false);
	UpdateGlades(Eye);
	// Nobody has heard of the zone itself before EnterZone.
	if (!PlaceId.IsNone())
	{
		UpdatePlace(Eye);
	}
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
	const TSharedRef<FRPGStageData> Loaded = MakeShared<FRPGStageData>();
	if (!FRPGStageData::Load(Zone.Id, *Loaded))
	{
		return false;
	}
	const FRPGStageData& Stage = *Loaded;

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

	const bool bHeights = BuildTerrain();

	StageBuilder.Build(*this, Loaded, Zone.Id, ZoneComponents);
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
	if (bHeights)
	{
		// As in the open world: far below, for whoever would fall out of the land
		Ground->AddWorldOffset(FVector(0.0, 0.0, -1450.0));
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
	Sun->SetForwardShadingPriority(1);
	// Skylight that reaches every corner, without shadows: what is dark stays blue and readable instead of black.
	if (!FillLight)
	{
		FillLight = NewObject<UDirectionalLightComponent>(this);
		FillLight->SetMobility(EComponentMobility::Movable);
		FillLight->SetupAttachment(SceneRoot);
		FillLight->SetWorldRotation(FRotator(-58.f, 25.f, 0.f));
		FillLight->SetCastShadows(false);
		FillLight->bAtmosphereSunLight = false;
		FillLight->SetSpecularScale(0.25f);
		FillLight->RegisterComponent();
		ZoneComponents.Add(FillLight);
	}

	Fog->SetFogHeightFalloff(0.35f);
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
	if (Look.Glare)
	{
		// Bloom in the shape of real glare, with rays, instead of a soft disc.
		Settings.bOverride_BloomMethod = true;
		Settings.BloomMethod = BM_FFT;
	}
	// No depth of field while playing: 0.7 ms at 4K for what hardly shows. The bag and the forge bring their own.
	Settings.bOverride_ColorGainShadows = true;
	Settings.bOverride_ColorGainHighlights = true;
	Settings.ColorGain = FVector4(1.0, 1.0, 1.0, 1.0);
	ApplyLook(Look, true);
}

void ARPGZoneGenerator::ApplyLook(const FRPGStageLook& Wanted, bool bTurnMoon)
{
	FRPGStageLook Look = Wanted;
#if !UE_BUILD_SHIPPING
	// Bloom=2;Haze=0.02;HazeColor=0.1,0.1,0.2
	TArray<FString> Changes;
	RPGZoneBuild::CVarLook.GetValueOnGameThread().ParseIntoArray(Changes, TEXT(";"));
	for (const FString& Change : Changes)
	{
		FString Name;
		FString Value;
		const FProperty* Property = Change.Split(TEXT("="), &Name, &Value) ? FRPGStageLook::StaticStruct()->FindPropertyByName(FName(*Name)) : nullptr;
		if (const FFloatProperty* Number = CastField<FFloatProperty>(Property))
		{
			Number->SetPropertyValue_InContainer(&Look, FCString::Atof(*Value));
		}
		else if (CastField<FArrayProperty>(Property))
		{
			TArray<FString> Parts;
			Value.ParseIntoArray(Parts, TEXT(","));
			TArray<double>* Numbers = Property->ContainerPtrToValuePtr<TArray<double>>(&Look);
			Numbers->Reset();
			Algo::Transform(Parts, *Numbers, [](const FString& Part) { return FCString::Atod(*Part); });
		}
	}
#endif
	const auto ToColor = [](const TArray<double>& Values) { return Values.Num() == 3 ? FLinearColor(Values[0], Values[1], Values[2]) : FLinearColor::White; };
	if (bTurnMoon)
	{
		Sun->SetWorldRotation(FRotator(Look.MoonPitch, Look.MoonYaw, 0.f));
	}
	Sun->SetLightColor(ToColor(Look.MoonColor));
	Sun->SetIntensity(Look.Moon);
	Sun->SetVolumetricScatteringIntensity(Look.MoonShafts);
	SkyLight->SetIntensity(Look.Sky);
	SkyLight->SetLightColor(ToColor(Look.SkyColor));
	if (Look.Canopy > 0.f && !Canopy)
	{
		if (UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_RPG_Canopy.M_RPG_Canopy"), nullptr, LOAD_Quiet | LOAD_NoWarn))
		{
			Canopy = UMaterialInstanceDynamic::Create(Base, this);
			Sun->SetLightFunctionMaterial(Canopy);
		}
	}
	if (Canopy)
	{
		Canopy->SetScalarParameterValue(TEXT("Strength"), Look.Canopy);
		Canopy->SetScalarParameterValue(TEXT("Size"), Look.CanopySize);
		Canopy->SetScalarParameterValue(TEXT("Open"), Look.CanopyOpen);
		Canopy->SetVectorParameterValue(TEXT("Along"), FLinearColor(Sun->GetForwardVector()));
	}
	if (FillLight)
	{
		FillLight->SetLightColor(ToColor(Look.FillColor));
		FillLight->SetIntensity(Look.Fill);
	}
	Fog->SetFogDensity(Look.Haze);
	Fog->SetFogInscatteringColor(ToColor(Look.HazeColor));

	FPostProcessSettings& Settings = PostProcess->Settings;
	Settings.AutoExposureBias = Look.Exposure;
	Settings.BloomIntensity = Look.Bloom;
	Settings.VignetteIntensity = Look.Vignette;
	Settings.LensFlareIntensity = Look.LensFlare;
	const FLinearColor Dark = ToColor(Look.ShadowTint);
	const FLinearColor Bright = ToColor(Look.LightTint);
	Settings.ColorSaturation = FVector4(1.0, 1.0, 1.0, Look.Saturation);
	Settings.ColorContrast = FVector4(1.0, 1.0, 1.0, Look.Contrast);
	Settings.ColorGainShadows = FVector4(Dark.R, Dark.G, Dark.B, 1.0);
	Settings.ColorGainHighlights = FVector4(Bright.R, Bright.G, Bright.B, 1.0);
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
	const FRPGStageCamera Chosen = Look ? *Look : FRPGStageCamera();
	Boom->TargetOffset = FVector(Chosen.Ahead, 0.f, 0.f);
	Camera->SetFieldOfView(Chosen.Fov);
	if (URPGZoomComponent* Zoom = Pawn->FindComponentByClass<URPGZoomComponent>())
	{
		Zoom->SetBase(Chosen.Arm, Chosen.Pitch);
	}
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

void ARPGZoneGenerator::RestoreCameraLag()
{
	if (USpringArmComponent* Boom = LaggedBoom.Get())
	{
		Boom->bEnableCameraLag = true;
	}
	LaggedBoom.Reset();
}

void ARPGZoneGenerator::EnterZone()
{
	RestoreCameraLag();
	WatchPlayer();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnZoneEntered.Broadcast(Zone.Id);
	}
	if (const APawn* Player = OpenWorld ? FindPlayer() : nullptr)
	{
		UpdatePlace(FVector2D(Player->GetActorLocation()));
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
	if (OpenWorld)
	{
		URPGCampEncounterComponent* Camps = NewObject<URPGCampEncounterComponent>(this);
		EncounterComponent = Camps;
		Camps->RegisterComponent();
		TSet<FName> Freed;
		for (const FRPGPlace& Place : OpenWorld->GetPlaces())
		{
			const URPGWorldProgressComponent* Progress = FindProgress();
			if (Progress && Progress->IsZoneCleared(Place.Row.Id))
			{
				Freed.Add(Place.Row.Id);
			}
		}
		Camps->StartWorld(*OpenWorld, URPGNightDirector::GetSessionSeed(), Freed, Zone.BossId, ZoneComponents, FRPGEncounterSpawn::CreateUObject(this, &ARPGZoneGenerator::SpawnEnemyAt));
		Camps->SetCheckpoint(StartPoint);
		Camps->OnPlaceFreed.BindUObject(this, &ARPGZoneGenerator::HandlePlaceFreed);
		Landmarks = NewObject<URPGLandmarkComponent>(this);
		Landmarks->RegisterComponent();
		Landmarks->StartWorld(*OpenWorld, *Camps);
		Director = NewObject<URPGNightDirector>(this);
		Director->RegisterComponent();
		Director->StartWorld(*OpenWorld, *Camps, FRPGSetRedMoon::CreateUObject(this, &ARPGZoneGenerator::SetRedMoon));
		return;
	}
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

void ARPGZoneGenerator::HandlePlaceFreed(FName FreedPlace)
{
	if (URPGWorldProgressComponent* Progress = FindProgress())
	{
		Progress->MarkCleared(FreedPlace);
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
	// An open world keeps its own account of the dead.
	if (OpenWorld || !Event.bBoss || bBossDefeated || Event.EnemyId != BossId)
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
	if (OpenWorld)
	{
		TickWorld();
	}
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
