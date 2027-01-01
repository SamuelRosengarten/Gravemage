#pragma once

#include "Camera/CameraModifier.h"
#include "Components/ActorComponent.h"
#include "CoreMinimal.h"
#include "RPGWardrobeComponent.generated.h"

class APawn;
class APlayerCameraManager;
class APlayerController;
class IInputProcessor;
class UMeshComponent;
class UPointLightComponent;
class UPrimitiveComponent;
class USceneComponent;
class URPGInventoryComponent;
class URPGVisualComponent;
class URPGWardrobeComponent;
class USkeletalMeshComponent;
class UStaticMeshComponent;
struct FMinimalViewInfo;
struct FRPGDamageInfo;

/** Carries the camera from wherever the game has it to the figure and back. Everything it does is in URPGWardrobeComponent::ModifyView. */
UCLASS(Transient, NotBlueprintable)
class URPGWardrobeCamera : public UCameraModifier
{
	GENERATED_BODY()

public:
	virtual bool ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV) override;

	TWeakObjectPtr<const URPGWardrobeComponent> Wardrobe;
};

/**
 * What the player wears, and the view in which it is put on.
 *
 * Clothes: whatever the inventory says is worn is shown on the body, in fights as well. Hats and rings are /Game/Wardrobe/SM_Worn_<ItemId>,
 * robes /Game/Wardrobe/SK_Worn_<VisualId>_<ItemId>, made by Tools/Blender/wardrobe.py. Without art nothing changes on the body.
 *
 * The figure: while the bag is open and nobody is hunting the player, the camera flies down to the body, which turns
 * around, breathes and follows the cursor. What is changed then is put on with a short act. Walking, attacking, a wound or an enemy that
 * wakes up send the camera back at once, and the window stays open as it always did. The game never stops for any of it.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGWardrobeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Places on the body: the slots of URPGInventoryComponent::GetEquipped, and then the weapon. */
	static constexpr int32 Hat = 0;
	static constexpr int32 Robe = 1;
	static constexpr int32 Ring = 2;
	static constexpr int32 Weapon = 3;
	static constexpr int32 PlaceCount = 4;

	URPGWardrobeComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	static URPGWardrobeComponent* Find(const AActor* Player);
	/** The camera is at the figure or on its way there. Then the screen belongs to the window: no HUD, and no click reaches the game. */
	static bool IsShown(const AActor* Player);
	bool IsShown() const;
	/** 0 in the game, 1 at the figure. */
	float GetNearness() const;

	// From the open window

	/** In every frame: the figure stands in the middle of what the window leaves free on the left, and looks at the mouse. All in units of the window. */
	static void Arrange(const AActor* Player, float WindowLeft, const FVector2f& Screen, const FVector2f& Mouse);
	/** Lights up the place where something would go, or INDEX_NONE. Strength 1 is under the cursor. */
	void SetTarget(int32 Place, float Strength);
	/** Turns the figure, in degrees. */
	void Spin(float Degrees) { WantedSpin += Degrees; }
	/** Where a place of the body is on the screen, as a share of it. False while the figure is not there. */
	bool GetPlace(int32 Place, FVector2f& OutShare) const;
	/** The bag or the anvil is open. The player stands still for as long. */
	bool IsWindowOpen() const;

	void ModifyView(FMinimalViewInfo& View, APlayerCameraManager& Manager) const;

private:
	struct FAct
	{
		int32 Place = INDEX_NONE;
		/** None to take off. */
		FName To;
		float Elapsed = 0.f;
		float Duration = 1.f;
		bool bShown = false;
		bool bLanded = false;
	};

	APlayerController* GetPlayer() const;
	bool IsHunted() const;
	/** Puts the window away, and the camera goes back to the game with it. */
	void Close();
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);

	void UpdateView(float Delta);
	void BeginView();
	void EndView();
	/** What stands between the camera and the body, or in it, is not drawn for this view. */
	void HideObstacles();
	void ShowObstacles();
	void UpdateLights(float Strength);
	void UpdateFigure(float Delta);
	void HoldStill(bool bHold);

	void UpdateClothes(float Delta);
	/** Puts the look of an item on the body, or takes it off. */
	void SetLook(int32 Place, FName ItemId);
	UMeshComponent* GetPiece(int32 Place) const;
	void StartAct(int32 Place, FName To);
	void UpdateAct(float Delta);
	void FinishAct();
	/** Where a piece is on its way to the body: 1 is in the raised hands, 0 is worn. */
	void PosePiece(int32 Place, float Away);
	void Land(int32 Place, FName ItemId);
	void Dust(int32 Place, int32 Number, float Opacity) const;
	FVector GetPlaceLocation(int32 Place) const;
	void UpdateGlow(float Delta);
	FName GetBodyId() const;

	UPROPERTY(Transient) TObjectPtr<URPGVisualComponent> Visual;
	UPROPERTY(Transient) TObjectPtr<URPGInventoryComponent> Inventory;
	UPROPERTY(Transient) TObjectPtr<URPGWardrobeCamera> Camera;
	/** Key, and the two that draw the edges. They reach nothing but the body. */
	UPROPERTY(Transient) TArray<TObjectPtr<UPointLightComponent>> Lights;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> HatPivot;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> HatMesh;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> RingPivot;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> RingMesh;
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> RobeMesh;

	TSharedPtr<IInputProcessor> Input;
	TArray<TWeakObjectPtr<UPrimitiveComponent>> Obstacles;
	TWeakObjectPtr<APlayerController> Still;

	FName Worn[3];
	float RingYaw = 0.f;
	FName WeaponShown;
	FAct Act;
	int32 BodyNumber = INDEX_NONE;
	double Ticked = 0.0;
	/** Before this moment clothes appear without any fuss: a save is being loaded. */
	double QuietUntil = 0.0;

	/** 0 to 1, straight. GetNearness makes it soft. */
	float Blend = 0.f;
	bool bShown = false;
	bool bWasOpen = false;
	bool bLeft = false;
	bool bHunted = false;
	float Center = 0.2f;
	FVector2f Cursor = FVector2f(0.5f, 0.5f);
	FRotator Look = FRotator::ZeroRotator;
	float FigureYaw = 0.f;
	float CurrentSpin = 0.f;
	float WantedSpin = 0.f;
	/** In cm, dies away by itself. */
	float Nudge = 0.f;
	float NudgeTime = 0.f;

	int32 Target = INDEX_NONE;
	float TargetStrength = 0.f;
	float Glow[PlaceCount] = {};
	float Pulse[PlaceCount] = {};
	FLinearColor PulseColor = FLinearColor::White;
};
