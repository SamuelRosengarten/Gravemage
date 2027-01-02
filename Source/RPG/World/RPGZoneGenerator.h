#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "GameFramework/Actor.h"
#include "World/RPGZoneLayout.h"
#include "World/RPGStage.h"
#include "World/RPGWeather.h"
#include "World/RPGZoneTheme.h"
#include "RPGZoneGenerator.generated.h"

class UBoxComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UPostProcessComponent;
class USkyAtmosphereComponent;
class USkyLightComponent;
class USpringArmComponent;
class UStaticMesh;
class UStaticMeshComponent;
class URPGBarrierComponent;
class URPGHealthComponent;
class URPGLandmarkComponent;
class URPGNightDirector;
class URPGSceneryComponent;
class URPGOpenWorldComponent;
class URPGWorldProgressComponent;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * Builds the current zone from its Zones.json row and moves the player through the journey.
 * Ground, walls, lighting and post process live as long as the actor. Everything else is rebuilt for each zone.
 * A zone with a file World_<Id>.json is an open world: its places come and go around the player, see URPGOpenWorldComponent.
 */
UCLASS(Config = Game)
class RPG_API ARPGZoneGenerator : public AActor
{
	GENERATED_BODY()

public:
	ARPGZoneGenerator();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Replaces the current zone and moves the player to the start. Falls back to a default zone if the id is unknown. */
	void LoadZone(FName ZoneId);
	/** The same behind a fade to black. Does nothing while already on the way. */
	void Travel(FName ZoneId);
	/** False during a fight and on the way to another zone. */
	bool CanLeave() const;

	/** False in the last area of the journey, which has no way out. */
	bool HasExit() const { return !NextZone.IsNone(); }
	bool IsPortalOpen() const { return bPortalOpen; }
	const FVector& GetPortalLocation() const { return PortalLocation; }

	FName GetZoneId() const { return Zone.Id; }
	URPGEncounterComponent* GetEncounter() const { return EncounterComponent; }
	/** Null in a zone that is a single area. */
	URPGOpenWorldComponent* GetOpenWorld() const { return OpenWorld; }
	/** Null before the world has begun. */
	URPGLandmarkComponent* GetLandmarks() const { return Landmarks; }
	URPGNightDirector* GetDirector() const { return Director; }
	/** Where the player is in an open world. */
	FName GetPlaceId() const { return PlaceId; }

	/** Behind a fade to black, to another point of the same open world. */
	void TravelWithin(const FVector2D& Point);

private:
	void ClearZone();
	void ApplyAtmosphere();
	void PlacePlayer();
	void FinishTravel();
	/** To a point on the ground, looking up the screen. */
	void MovePlayer(APawn& Pawn, const FVector2D& Point) const;
	APawn* FindPlayer() const;
	URPGWorldProgressComponent* FindProgress() const;
	/** The player's own respawn point is the start of the first zone. This moves them to the right one. */
	void WatchPlayer();
	void HandlePlayerDeath(const FRPGDamageInfo& Info);
	void HandlePlayerHealth(float Health, float MaxHealth);

	// Construction
	/** For zones that were composed by hand. False if this one was not. */
	bool BuildStage();
	/** What the fights along a path need: start, barriers, exit and enough ground. */
	void BuildPath(const FRPGStageData& Stage);
	void AddBarrier(const FBox2D& Area, int32 Fight);
	void BuildGreyStage(const FRPGStageData& Stage);
	void ApplyStageLook(const FRPGStageData& Stage);
	/** Whatever may change while the player walks from one place into the next. */
	void ApplyLook(const FRPGStageLook& Look, bool bTurnMoon);

	// Open world
	bool BuildWorld(const TArray<FRPGPlaceRow>& Rows);
	/** The ground that carries everyone, where the land has heights. */
	bool BuildTerrain();
	void TickWorld();
	/** The light where the player is. At once, or only when it has changed enough to be seen. */
	void UpdateLook(const FVector2D& Eye, bool bAtOnce);
	/** Opens the crowns over watchfires and bosses, so that the light leads there. */
	void UpdateGlades(const FVector2D& Eye);
	double NextGlades = 0.0;
	FRPGWeather Weather;
	bool bOpenSky = true;
	/** Tells everyone when the player has walked into another place. */
	void UpdatePlace(const FVector2D& Eye);
	/** For a black screen: the player is there, and so is everything around them. */
	void JumpTo(const FVector2D& Point);
	void CutCamera(const APawn& Pawn);
	void RestoreCameraLag();
	void SetRedMoon(float Share);
	/** Its boss is dead. */
	void HandlePlaceFreed(FName FreedPlace);
	/** Gives the camera of the player back its usual settings, or those of a stage. */
	void SetCamera(const FRPGStageCamera* Look);
	void BuildGround();
	void BuildProps();
	void BuildProp(const RPGZone::FProp& Prop, int32 PropIndex);
	TArray<FTransform> PlaceProp(const RPGZone::FProp& Prop, FRandomStream& Random);
	bool IsSpotFree(const FVector2D& Point, float Radius) const;
	UHierarchicalInstancedStaticMeshComponent* AddInstances(UStaticMesh* Mesh, UMaterialInterface* Material, const TArray<FTransform>& Transforms, bool bBlocks, bool bCastShadow);
	UStaticMeshComponent* AddGlow(RPGZone::EShape Shape, const FTransform& Transform, const FLinearColor& Color);
	UPointLightComponent* AddLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius);
	UMaterialInstanceDynamic* GetMaterial(const FLinearColor& Color, bool bGlow, float Roughness, UMaterialInterface* Base = nullptr);
	UStaticMesh* GetShape(RPGZone::EShape Shape) const;

	// Flow
	void EnterZone();
	void SpawnEnemies();
	AActor* SpawnEnemyAt(FName EnemyId, const FVector2D& Point);
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	/** Keeps the journey playable when a boss could not be spawned. */
	void HandleBossMissing();
	/** The boss is dead, or there is none: remembers that the area is cleared. */
	void FinishArea();
	void OpenPortal();
	void Celebrate();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> SceneRoot;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UStaticMeshComponent> Ground;
	UPROPERTY(VisibleAnywhere, Category = "Components") TArray<TObjectPtr<UBoxComponent>> Walls;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UDirectionalLightComponent> Sun;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USkyAtmosphereComponent> Atmosphere;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USkyLightComponent> SkyLight;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UExponentialHeightFogComponent> Fog;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPostProcessComponent> PostProcess;

	/** Zone to start in. Empty means where the character left off, or the first area for a new one. */
	UPROPERTY(Config) FName StartZoneId;

	/** Point lights are shadowless, but still limited to the ones that matter. */
	UPROPERTY(Config) int32 MaxAccentLights = 28;
	/** Glowing placeholder parts cannot be instanced, because no engine emissive material supports it. */
	UPROPERTY(Config) int32 MaxGlowParts = 170;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMesh>> ShapeMeshes;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> SurfaceBase;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GlowBase;
	/** For flat discs on the ground: ragged edges, and dried blood. */
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> PatchBase;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> StainBase;

	// Rebuilt for each zone
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> ZoneComponents;
	UPROPERTY(Transient) TMap<FString, TObjectPtr<UMaterialInstanceDynamic>> Materials;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> PortalRing;
	UPROPERTY(Transient) FRPGZoneRow Zone;
	UPROPERTY(Transient) TArray<TObjectPtr<URPGBarrierComponent>> Barriers;

	UPROPERTY(Transient) TObjectPtr<UDirectionalLightComponent> FillLight;
	/** What lets the great light fall in patches. */
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Canopy;
	UPROPERTY(Transient) TObjectPtr<URPGOpenWorldComponent> OpenWorld;
	UPROPERTY(Transient) TObjectPtr<URPGLandmarkComponent> Landmarks;
	UPROPERTY(Transient) TObjectPtr<URPGNightDirector> Director;
	/** Lets trees fall and burn. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGSceneryComponent> Answering;
	/** 1 under a red moon. */
	float RedMoon = 0.f;
	FName PlaceId;
	/** Where the moon and the colours were last set: the two places and the share of the second one. */
	FName LookMain;
	FName LookOther;
	float LookShare = 0.f;
	float MoonShare = 0.f;
	TOptional<FVector2D> TravelPoint;

	FRPGStageBuilder StageBuilder;
	bool bStage = false;
	FRPGEncounterData Encounter;
	UPROPERTY(Transient) TObjectPtr<URPGEncounterComponent> EncounterComponent;

	RPGZone::FTheme Theme;
	RPGZone::FLayout Layout;
	/** X, Y and radius of everything that keeps space around it. */
	TArray<FVector> Occupied;
	TArray<TWeakObjectPtr<AActor>> SpawnedEnemies;
	int32 NumAccentLights = 0;
	int32 NumGlowParts = 0;

	FTimerHandle EnterTimer;
	FTimerHandle PortalTimer;
	FTimerHandle TravelTimer;
	FTimerHandle CameraTimer;
	FName TravelZone;
	/** Where the exit leads. None when the journey ends here. */
	FName NextZone;
	/** The boss of the stage, or of the row. */
	FName BossId;
	/** Part of the stage that the boss was until it moved. */
	FString BossDisguise;
	FVector2D StartPoint = FVector2D::ZeroVector;
	/** Only in areas with a path. */
	FBox2D ExitArea = FBox2D(ForceInit);
	TWeakObjectPtr<URPGHealthComponent> WatchedHealth;
	FDelegateHandle EnemyKilledHandle;
	TWeakObjectPtr<USpringArmComponent> LaggedBoom;

	FVector PortalLocation = FVector::ZeroVector;
	float PortalAge = 0.f;
	bool bPortalOpen = false;
	bool bBossDefeated = false;
	bool bTravelling = false;
	bool bPlayerDead = false;
};
