#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGSpellFXManager.generated.h"

class ARPGFXField;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UNiagaraSystem;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTexture2D;

enum class ERPGFXShape : uint8
{
	Sphere,
	Cube,
	Cone,
	Cylinder,
	Count
};

enum class ERPGFXSurface : uint8
{
	/** Additive and unlit. Fades by getting darker. */
	Glow,
	/** Opaque, unlit and bright enough to bloom. Leaves by shrinking. */
	Core,
	/** Opaque and lit, for rock, ice and rubble. Leaves by shrinking. */
	Solid,
	Count
};

/** One animated engine shape. Position, size and brightness are closed-form functions of its age. */
struct FRPGFXParticle
{
	ERPGFXShape Shape = ERPGFXShape::Sphere;
	ERPGFXSurface Surface = ERPGFXSurface::Glow;
	FLinearColor Color = FLinearColor::White;

	FVector Location = FVector::ZeroVector;
	/** Eased displacement over the whole lifetime. */
	FVector Travel = FVector::ZeroVector;
	/** Ballistic motion, added to Travel. */
	FVector Velocity = FVector::ZeroVector;
	float Gravity = 0.f;

	FQuat Rotation = FQuat::Identity;
	FVector SpinAxis = FVector::UpVector;
	float SpinDegreesPerSecond = 0.f;

	/** Full size in cm. */
	FVector SizeStart = FVector(10.f);
	FVector SizeEnd = FVector(10.f);

	float Lifetime = 0.3f;
	float Delay = 0.f;
	/** 1 is linear. Higher starts fast and settles, or the reverse with bEaseIn. */
	float Ease = 1.f;
	bool bEaseIn = false;
	/** Glow surfaces: brighten over the lifetime instead of fading. */
	bool bBrighten = false;
	/** Keep the size until the last part of the lifetime, then shrink away. */
	bool bShrinkLate = false;
};

/**
 * Every built-in spell effect in a world. Draws with the sprites of Tools/FX through ARPGFXField. While that art has not been
 * imported it uses a fixed pool of glowing engine shapes instead, see RPGSpellFXManagerBasic.cpp.
 *
 * Functions exist for a row colour and for a look. A colour is matched to an element by its hue. A look knows its element and,
 * for fused spells, the second one. Callers that only pass colours can call RememberLook once per cast to get both.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGSpellFXManager : public AActor
{
	GENERATED_BODY()

public:
	ARPGSpellFXManager();

	/** Finds or spawns the manager. Null outside of a running game world. */
	static ARPGSpellFXManager* Get(const UObject* WorldContext);

	virtual void Tick(float DeltaSeconds) override;

	/** From now on effects in this colour look like these elements. Pass the same element twice for an ordinary spell. */
	void RememberLook(const FLinearColor& Color, ERPGElement Element, ERPGElement Second);

	// Effects by look
	/** Wind-up: rune circle under the caster and power streaming into the staff. */
	void BeginCast(const FVector& Muzzle, const FRPGFXLook& Look, float Duration, float Power = 1.f);
	void CastFlash(const FVector& Location, const FVector& Direction, const FRPGFXLook& Look, float Power);
	void Explosion(const FVector& Location, float Radius, const FRPGFXLook& Look, float Power);
	void FrostNova(const FVector& Location, float Radius, const FRPGFXLook& Look);
	void Lightning(const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width);
	void Beam(const FVector& Start, const FVector& End, const FRPGFXLook& Look, float Width, float Lifetime);
	/** Vanishing at Start, the streak between, and the burst at End. */
	void Blink(const FVector& Start, const FVector& End, float Radius, const FRPGFXLook& Look);

	// Things that follow a component until it is destroyed, hidden or detached. Size is the diameter in cm.
	void AttachProjectile(USceneComponent* Target, const FRPGFXLook& Look, float Size, ERPGFXBody Kind = ERPGFXBody::Auto);
	void AttachMeteor(USceneComponent* Target, const FRPGFXLook& Look, float Size);
	/** Core floats, Ground lies at Z = 0. */
	void AttachRift(USceneComponent* Core, USceneComponent* Ground, const FRPGFXLook& Look, float Radius);
	void Detach(const USceneComponent* Target);
	/** Bubble with a bright rim. Set the vector parameter Color of its material to the look's LightColor times 0.07, or more after a hit. */
	UStaticMeshComponent* AddShield(AActor* Host, const FRPGFXLook& Look, float Diameter);

	// Composite effects. Colours are the row colours and may exceed 1.
	void CastFlash(const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Power);
	void Trail(const FVector& Location, const FVector& Direction, float Size, ERPGElement Element, const FLinearColor& Color);
	void Explosion(const FVector& Location, float Radius, ERPGElement Element, const FLinearColor& Color, float Power);
	void HitBurst(const FVector& Location, const FVector& Direction, const FLinearColor& Color, bool bCritical);
	void FrostNova(const FVector& Location, float Radius, const FLinearColor& Color);
	void FrostShard(const FVector& Location, float Radius, const FLinearColor& Color);
	void Lightning(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width);
	void Beam(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width, float Lifetime);
	void Telegraph(const FVector& Location, float Radius, const FLinearColor& Color, float Lifetime);
	void Implosion(const FVector& Location, float Radius, const FLinearColor& Color, int32 Shards, float Lifetime);
	void Shockwave(const FVector& Location, float Radius, const FLinearColor& Color, float Thickness, float Lifetime, float Delay = 0.f);
	void Sparks(const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FLinearColor& Color);
	void Debris(const FVector& Location, int32 Number, float Speed, float Size, const FLinearColor& Color);

	// Building blocks.
	void SpawnShape(const FRPGFXParticle& Particle);
	void FlashLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius, float Lifetime);
	/** Lights Target until it is destroyed or released. Does nothing when too many lights are attached already. */
	void AttachLight(USceneComponent* Target, const FLinearColor& Color, float Candelas, float Radius);
	void ReleaseLight(const USceneComponent* Target);
	/** 1 is a strong hit. Quick repeats are merged, so storms do not become unreadable. */
	void Shake(float Scale);

	/** Optional art. Does nothing while the asset has not been imported. */
	void SpawnNiagara(const FSoftObjectPath& Path, const FVector& Location, const FRotator& Rotation);
	void AttachNiagara(const FSoftObjectPath& Path, USceneComponent* Target);

	/**
	 * Adds a registered, collision-free shape to an effect actor, attached to its root. Size is in cm.
	 * With the sprite art it is only an invisible handle: sprites that suit its shape and colour follow its position, scale and
	 * visibility. A dim sphere becomes a shield bubble, which stays a visible mesh with the parameter Color.
	 */
	UStaticMeshComponent* AddMesh(AActor* Host, ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size);

	static FLinearColor Bright(const FLinearColor& Color, float Scale);
	/** White-hot version of a colour, for cores. */
	static FLinearColor Hot(const FLinearColor& Color);

protected:
	virtual void PostInitializeComponents() override;

private:
	struct FShapeSlot
	{
		FRPGFXParticle Particle;
		float Age = 0.f;
		/** Seconds until ballistic motion reaches the ground. Negative when it never does. */
		float LandTime = -1.f;
		bool bActive = false;
		bool bShown = false;
		ERPGFXShape CurrentShape = ERPGFXShape::Count;
		ERPGFXSurface CurrentSurface = ERPGFXSurface::Count;
	};

	struct FRememberedLook
	{
		FVector3f Hue = FVector3f::ZeroVector;
		FRPGFXLook Look;
	};

	static void PrepareMesh(UStaticMeshComponent& Mesh);
	UMaterialInstanceDynamic* MakeMaterial(ERPGFXSurface Surface, UObject* MaterialOuter);
	int32 AcquireShape(ERPGFXShape Shape, ERPGFXSurface Surface);
	void UpdateShape(int32 Index);

	bool HasArt() const;
	FRPGFXLook Resolve(const FLinearColor& Color) const;
	FRPGFXLook Resolve(ERPGElement Element, const FLinearColor& Color) const;
	void ShowCastCircle(const FVector& Location, const FRPGFXLook& Look, float Size, float Seconds);
	void SpawnSprite(const FRPGFXParticle& Particle);
	bool IsShield(ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size) const;
	UMaterialInstanceDynamic* MakeShieldMaterial(const FRPGFXLook& Look, UObject* MaterialOuter);
	void DressMesh(UStaticMeshComponent& Mesh, AActor& Host, ERPGFXShape Shape, ERPGFXSurface Surface, const FLinearColor& Color, const FVector& Size);
	void AttachBody(USceneComponent* Target, ERPGFXBody Kind, const FRPGFXLook& Look, float Size);
	static ERPGFXBody GetFlyingBody(const FRPGFXLook& Look, double Size);

	// Engine shapes only
	void BasicCastFlash(const FVector& Location, const FVector& Direction, const FLinearColor& Color, float Power);
	void BasicTrail(const FVector& Location, const FVector& Direction, float Size, ERPGElement Element, const FLinearColor& Color);
	void BasicExplosion(const FVector& Location, float Radius, ERPGElement Element, const FLinearColor& Color, float Power);
	void BasicHitBurst(const FVector& Location, const FVector& Direction, const FLinearColor& Color, bool bCritical);
	void BasicFrostNova(const FVector& Location, float Radius, const FLinearColor& Color);
	void BasicFrostShard(const FVector& Location, float Radius, const FLinearColor& Color);
	void BasicLightning(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width);
	void BasicBeam(const FVector& Start, const FVector& End, const FLinearColor& Color, float Width, float Lifetime);
	void BasicTelegraph(const FVector& Location, float Radius, const FLinearColor& Color, float Lifetime);
	void BasicImplosion(const FVector& Location, float Radius, const FLinearColor& Color, int32 Shards, float Lifetime);
	void BasicShockwave(const FVector& Location, float Radius, const FLinearColor& Color, float Thickness, float Lifetime, float Delay);
	void BasicSparks(const FVector& Location, const FVector& Direction, float SpreadDegrees, int32 Number, float Speed, const FLinearColor& Color);
	void BasicDebris(const FVector& Location, int32 Number, float Speed, float Size, const FLinearColor& Color);

	UNiagaraSystem* FindNiagara(const FSoftObjectPath& Path);

	UPROPERTY() TArray<TObjectPtr<UStaticMesh>> ShapeMeshes;
	UPROPERTY() TArray<TObjectPtr<UMaterialInterface>> SurfaceMaterials;
	UPROPERTY() TObjectPtr<UTexture2D> WhiteTexture;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Meshes;
	/** One per surface for each mesh, created on first use. */
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> MeshMaterials;
	/** Sprites and lights, shared with the enemies. */
	UPROPERTY(Transient) TObjectPtr<ARPGFXField> Field;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> ShieldMaterial;
	/** Includes misses as null. */
	UPROPERTY(Transient) TMap<FSoftObjectPath, TObjectPtr<UNiagaraSystem>> NiagaraCache;

	TArray<FShapeSlot> ShapeSlots;
	TArray<FRememberedLook> RememberedLooks;
	FRPGFXHandle CastCircle;
};
