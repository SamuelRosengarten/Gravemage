#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "GameFramework/Actor.h"
#include "RPGPickup.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UStaticMeshComponent;

/**
 * An item on the ground: tumbles out of the corpse, bounces, hovers in the light of its rarity, then flies to the player.
 * Movement is simulated and there is no collision, so it costs little and never pushes anything.
 */
UCLASS(NotBlueprintable)
class RPG_API ARPGPickup : public AActor
{
	GENERATED_BODY()

public:
	ARPGPickup();

	/** Call once, right after spawning at the corpse. The landing point is on the ground. */
	void InitPickup(const FRPGItemRow& Row, int32 InCount, const FVector& InLandingPoint);

	virtual void Tick(float DeltaSeconds) override;

	FName GetItemId() const { return ItemId; }
	ERPGItemType GetItemType() const { return ItemType; }
	ERPGRarity GetRarity() const { return Rarity; }
	/** Where it lies, or will lie once it has landed. */
	const FVector& GetLandingPoint() const { return LandingPoint; }
	/** More of the same. Gold grows from a coin into a heap. */
	void AddCount(int32 Amount);

	/** The loot subsystem gives the few lights there are to the best items. */
	bool WantsLight() const { return Rarity >= ERPGRarity::Uncommon; }
	void SetLit(bool bLit);

	/** Puts it in the player's bag now. Destroys itself and returns true when nothing is left. */
	bool TryCollect();

	/** Loads everything that drops can look like, so that the first one does not make the game stutter. */
	static void Preload(TArray<TObjectPtr<UObject>>& OutAssets);

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	enum class EPhase : uint8
	{
		Burst,
		Ground,
		Homing
	};

	struct FSpark
	{
		float Phase;
		float Speed;
		float Angle;
		float Radius;
		float Size;
	};

	void BuildModel(const FRPGItemRow& Row);
	void BuildGlow();
	/** Stand-ins made of engine shapes, for models and effects that are not imported yet. */
	void BuildShapes();
	void BuildShapeGlow();
	UStaticMeshComponent* AddShape(USceneComponent* Parent, UStaticMesh* Mesh, UMaterialInterface* Material,
		const FVector& Location, const FVector& Scale, const FLinearColor& Color, const FRotator& Rotation = FRotator::ZeroRotator);
	/** A piece of additive light in the colour of the rarity. Null when it is not imported. */
	UStaticMeshComponent* AddLight(USceneComponent* Parent, const TCHAR* Name, float Strength, const FVector& Location,
		const FVector& Scale, const FRotator& Rotation = FRotator::ZeroRotator, UClass* Class = nullptr);

	void StartBurst(const FVector& From, const FVector& To);
	void TickBurst();
	void TickGround();
	void TickHoming(APawn& Player, float DeltaSeconds);
	void EnterGround(const FVector& Location);
	/** Ends the flight to the player: on the spot if there is ground, otherwise it is thrown back to where it was. */
	void Drop();
	void SetBodyHeight(float Height);
	/** 0 is dark and hidden, 1 is normal, more is the flash of the landing. */
	void SetGlowLevel(float Level);
	void TickSparks();
	APawn* FindLivingPlayer() const;

	UPROPERTY(VisibleAnywhere, Category = "Pickup") TObjectPtr<USceneComponent> SceneRoot;
	/** Tumbles, turns and bobs. */
	UPROPERTY(VisibleAnywhere, Category = "Pickup") TObjectPtr<USceneComponent> Body;
	/** Everything that stands on the ground. Shown once landed. */
	UPROPERTY(VisibleAnywhere, Category = "Pickup") TObjectPtr<USceneComponent> Glow;

	/** Null while the item is made of shapes. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Model;
	/** The soft light behind the item, also in the air. */
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Aura;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> Ring;
	UPROPERTY() TObjectPtr<UStaticMeshComponent> InnerRing;
	UPROPERTY() TObjectPtr<UInstancedStaticMeshComponent> Sparks;
	UPROPERTY() TObjectPtr<UPointLightComponent> Lamp;
	UPROPERTY() TArray<TObjectPtr<UMaterialInstanceDynamic>> GlowMaterials;
	TArray<FSpark> SparkStates;
	TArray<FTransform> SparkTransforms;

	FName ItemId;
	ERPGItemType ItemType = ERPGItemType::Material;
	ERPGRarity Rarity = ERPGRarity::Common;
	int32 Count = 1;
	bool bManaPotion = false;
	bool bBeats = false;

	EPhase Phase = EPhase::Burst;
	FVector BurstStart = FVector::ZeroVector;
	/** Where it first touches the ground, a little before the landing point. */
	FVector BouncePoint = FVector::ZeroVector;
	FVector LandingPoint = FVector::ZeroVector;
	FVector TumbleAxis = FVector::RightVector;
	float TumbleDegrees = 0.f;
	float BurstDuration = 0.6f;
	float BurstHeight = 200.f;
	float StartHeight = 0.f;
	/** From the ground to the middle of the model when it touches the ground. */
	float RestHeight = 16.f;
	float BodyHeight = 0.f;
	/** Height of the body when it entered the ground phase. */
	float SettleHeight = 0.f;
	float RingScale = 1.f;
	float SparkHeight = 120.f;
	float Age = 0.f;
	float Yaw = 0.f;
	float PhaseTime = 0.f;
	float HomingDelay = 0.3f;
	float HomingRadius = 450.f;
	float HomingSpeed = 0.f;
};
