#pragma once

#include "CoreMinimal.h"
#include "FX/RPGFXBlow.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGFXField.generated.h"

class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UPointLightComponent;
class UStaticMesh;
class UTexture2D;

DECLARE_MULTICAST_DELEGATE_TwoParams(FRPGOnSlowMotion, float /*RealSeconds*/, float /*Speed*/);

/**
 * Draws every effect sprite in a world, for spells and enemies alike. Quads are instances of one plane per sheet, so any
 * number of them costs a few draw calls. The camera never turns, so facing it is one constant rotation.
 * Also owns the only effect lights. Pools are fixed: when they are full, dust goes first.
 *
 * The art comes from Tools/FX. Without it HasArt is false, nothing is drawn, and callers show plain shapes instead.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGFXField : public AActor
{
	GENERATED_BODY()

public:
	ARPGFXField();

	/** Finds or spawns the field. Null outside of a running game world. */
	static ARPGFXField* Get(const UObject* WorldContext);

	virtual void Tick(float DeltaSeconds) override;

	bool HasArt() const { return bHasArt; }
	/** Whether the picture of a sheet that may be missing is there. */
	bool HasSheet(ERPGFXSheet Sheet) const { return SheetTextures.IsValidIndex(static_cast<int32>(Sheet)) && SheetTextures[static_cast<int32>(Sheet)] != nullptr; }

	/** Set by Magic while a blow deals its damage, read by whoever shows the wound. Empty at any other time. */
	FRPGBlowLook Blow;
	/** Somebody asks for a moment in slow motion. Heard by Gore, which owns the time. */
	FRPGOnSlowMotion OnSlowMotion;

	// Sprites
	FRPGFXHandle Spawn(const FRPGFXSprite& Sprite);
	/** The living sprite, to be changed in place. Null when it is gone. Do not keep the pointer. */
	FRPGFXSprite* Find(const FRPGFXHandle& Handle);
	/** Ends a sprite within FadeSeconds. */
	void Release(FRPGFXHandle& Handle, float FadeSeconds = 0.f);
	/** Keeps a sprite with a lifetime for at least this much longer. False when it is gone or already fading. */
	bool Extend(const FRPGFXHandle& Handle, float Seconds);

	/** Gives Target a flying or hovering look until it is destroyed or detached. Hides and shows with Target's visible flag. */
	void Attach(USceneComponent* Target, ERPGFXBody Kind, const FRPGFXLook& Look, float Size, bool bSizeFromScale = false);
	void Detach(const USceneComponent* Target);
	/** Gives whatever Host carries a second element. False when it carries nothing that flies or hovers. */
	bool Fuse(const AActor* Host, ERPGElement Second);
	/** Look of whatever Host carries. Null when it carries nothing that flies or hovers. */
	const FRPGFXLook* FindLook(const AActor* Host) const;
	/** Lets the cracks of Host's rocks glow in the colours of Look. */
	void HeatRocks(const AActor* Host, const FRPGFXLook& Look);

	/** Fills an area with drifting embers, fog or dust until ClearAmbient. Returns an id for RemoveAmbient. */
	int32 AddAmbient(const FRPGFXAmbientArea& Area);
	void RemoveAmbient(int32 Id);
	/** False once a new place has cleared the air. */
	bool HasAmbient(int32 Id) const;
	void ClearAmbient();
	/** Every crow that sits in this area flies up. */
	void Startle(const FBox2D& Where);

	/** 1 is a strong hit. Quick repeats are merged, so storms do not become unreadable. */
	void Shake(float Scale);

	// Lights. At most 8 in the whole world, without shadows.
	void FlashLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius, float Lifetime);
	/** Lights Target until it is destroyed or released. Does nothing when too many lights are attached already. */
	void AttachLight(const USceneComponent* Target, const FLinearColor& Color, float Candelas, float Radius);
	void ReleaseLight(const USceneComponent* Target);

	/** Loads an optional asset of Tools/FX/create_fx.py. Null when it has not been made. */
	static UObject* LoadArt(const TCHAR* Name);

protected:
	virtual void PostInitializeComponents() override;

private:
	struct FSlot
	{
		FRPGFXSprite Sprite;
		float Age = 0.f;
		/** Seconds until ballistic motion reaches the ground. Negative when it never does. */
		float LandTime = -1.f;
		/** Where Follow was last seen. */
		FVector Anchor = FVector::ZeroVector;
		uint32 Serial = 0;
		bool bActive = false;
	};

	struct FDrawn
	{
		FTransform Transform;
		float Data[12];
		/** Larger is farther away. */
		float Depth = 0.f;
	};

	struct FBatch
	{
		TArray<FDrawn> Drawn;
		TArray<int32> Order;
		TArray<FTransform> Transforms;
		TArray<float> Data;
		/** Instances that were visible in the last update. */
		int32 Shown = 0;
	};

	struct FBody
	{
		TWeakObjectPtr<const USceneComponent> Target;
		ERPGFXBody Kind = ERPGFXBody::Comet;
		FRPGFXLook Look;
		float Size = 50.f;
		bool bSizeFromScale = false;
		TArray<FRPGFXHandle, TInlineAllocator<4>> Sprites;
		FVector LastLocation = FVector::ZeroVector;
		FVector Heading = FVector::ForwardVector;
		float Age = 0.f;
		/** Travelled distance or time until the next puff of the trail. */
		float NextPuff = 0.f;
		FVector PuffLocation = FVector::ZeroVector;
		int32 Puffs = 0;
	};

	struct FLight
	{
		TWeakObjectPtr<const USceneComponent> Target;
		float Candelas = 0.f;
		float Age = 0.f;
		float Lifetime = 0.f;
		bool bActive = false;
		bool bAttached = false;
	};

	struct FCrow
	{
		FRPGFXHandle Sprite;
		FVector Place = FVector::ZeroVector;
		/** Seconds until it flies up. Negative while nothing has scared it. */
		float FlyIn = -1.f;
	};

	struct FAmbient
	{
		FRPGFXAmbientArea Area;
		int32 Id = 0;
		float Owed = 0.f;
		/** Around the view it can only be filled once the camera is known. */
		bool bFilled = false;
		TArray<FCrow> Crows;
	};

	int32 AcquireSlot(ERPGFXImportance Importance);
	void EndSlot(int32 Index);
	void TickSprites(float DeltaSeconds);
	void ReadCamera();
	void DrawSprite(const FSlot& Slot);
	void FlushBatch(int32 Index);
	UInstancedStaticMeshComponent* AddBatchMesh(int32 Index);

	void TickBodies(float DeltaSeconds);
	void BuildBody(FBody& Body);
	void UpdateBody(FBody& Body, float DeltaSeconds);
	void PuffBody(FBody& Body, float Size);
	void TickAmbient(float DeltaSeconds);
	void SpawnAmbient(const FRPGFXAmbientArea& Area, bool bPartWay);
	void SpawnDrip(const FRPGFXSprite& Base, const FRPGFXAmbientArea& Area);
	void PlaceCrows(FAmbient& Ambient);
	void TickCrows(FAmbient& Ambient, float DeltaSeconds);
	void FlyUp(const FCrow& Crow);
	void ReleaseCrows(FAmbient& Ambient);

	int32 AcquireLight(bool bForAttachment);
	void StartLight(int32 Index, const FVector& Location, const FLinearColor& Color, float Candelas, float Radius);
	void TickLights(float DeltaSeconds);

	UPROPERTY() TObjectPtr<UStaticMesh> PlaneMesh;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> SpriteMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> GroundMaterial;
	UPROPERTY(Transient) TObjectPtr<UMaterialInterface> TelegraphMaterial;
	UPROPERTY(Transient) TArray<TObjectPtr<UTexture2D>> SheetTextures;
	/** One per sheet, then one per sheet for flat sprites. Created on first use. */
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> BatchMeshes;
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;

	TArray<FBatch> Batches;
	TArray<FSlot> Slots;
	TArray<int32> FreeSlots;
	TArray<FBody> Bodies;
	TArray<FLight> LightSlots;
	TArray<FAmbient> Ambients;
	int32 NextAmbientId = 1;
	uint32 NextSerial = 1;

	/** The camera never turns while playing, but every stage chooses its own angle. */
	FVector ViewLocation = FVector(-2000.f, 0.f, 1500.f);
	FVector ScreenRight = FVector::RightVector;
	FVector ScreenUp = FVector::UpVector;
	FVector TowardsCamera = FVector::BackwardVector;
	/** Far away while there is no player. */
	FVector PlayerLocation = FVector(0.f, 0.f, -100000.f);

	double NextShakeTime = 0.0;
	float LastShakeScale = 0.f;
	float Brightness = 1.f;
	bool bHasArt = false;
};
