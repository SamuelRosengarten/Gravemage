#pragma once

#include "Camera/CameraModifier.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataRows.h"
#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Forge/RPGForgeModel.h"
#include "GameFramework/Actor.h"
#include "RPGForgeScene.generated.h"

class APlayerController;
class IInputProcessor;
class UPointLightComponent;
class URPGForgeViewComponent;
class URPGInventoryComponent;
class UStaticMeshComponent;

/** A smithy far above the world, where nothing of the area can be seen: the anvil, the weapon and its light. */
UCLASS(NotBlueprintable, Transient)
class RPG_API ARPGForgeScene : public AActor
{
	GENERATED_BODY()

public:
	ARPGForgeScene();
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;

	/** What lies on the anvil, with parts that may only be tried on. Second is a weapon that is to be merged into it. Cheap when nothing has changed. */
	void Show(const FRPGItemRow& Weapon, const FRPGItemRow* Second);
	/** The hammer falls on one of the places, or on the middle with INDEX_NONE. */
	void Strike(int32 Place, bool bHard);
	/** How hot what lies there is, 0 to 1. */
	void SetHeat(float Share);
	/** Turns the weapon, in degrees. */
	void Turn(const FVector2f& Degrees);
	/** The place of the weapon that the mouse is at, or INDEX_NONE. */
	void SetHot(int32 Place) { Hot = Place; }
	FVector GetPoint(int32 Place) const;
	/** Share is where on the screen the middle of the weapon belongs. */
	void Frame(FMinimalViewInfo& View, APlayerCameraManager& Manager, const FVector2f& Share) const;

private:
	void AddProp(const TCHAR* Path, const FVector& Foot, float Yaw, float Height);
	UPointLightComponent* AddLight(const FVector& Place, const FLinearColor& Color, float Candelas, float Radius, bool bShadows);
	void Lighten(USceneComponent& Parent) const;
	void Place();

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Workpiece;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Other;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Shield;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Hammer;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> Fire;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> HeartLight;
	UPROPERTY(Transient) TObjectPtr<UPointLightComponent> HotLight;

	RPGForgeModel::FPlaces Places;
	FString Shown;
	FString ShownOther;
	FVector Middle = FVector::ZeroVector;
	FVector OtherMiddle = FVector::ZeroVector;
	FVector StruckAt = FVector::ZeroVector;
	float Size = 1.f;
	float OtherSize = 1.f;
	float Clock = 0.f;
	float SinceStrike = 100.f;
	float Force = 0.f;
	float Heat = 0.f;
	FVector2f Turned = FVector2f::ZeroVector;
	FVector2f WantedTurn = FVector2f::ZeroVector;
	int32 Hot = INDEX_NONE;
	double Ticked = 0.0;
};

/** Takes the eye of the player into the smithy. */
UCLASS(Transient, NotBlueprintable)
class URPGForgeCamera : public UCameraModifier
{
	GENERATED_BODY()

public:
	virtual bool ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV) override;
	TWeakObjectPtr<const URPGForgeViewComponent> View;
};

/** Somebody's old armour on a stake. It can be struck for ever, and every effect works on it, but it fights nobody. */
UCLASS(NotBlueprintable, Transient)
class RPG_API ARPGStrawMan : public ARPGEnemyCharacter
{
	GENERATED_BODY()

public:
	static ARPGStrawMan* Set(UWorld& World, const FVector& Ground, float Yaw);
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void Alert() override {}

protected:
	virtual void OnFightStarted() override;
	virtual bool TickRest(float DeltaSeconds) override { return true; }
	virtual bool CallsOthers() const override { return false; }
	virtual void ReactToHit(const FRPGDamageInfo& Info, float Applied) override;

private:
	void Wear(int32 Step);

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Body;
	FVector Foot = FVector::ZeroVector;
	float Rock = 0.f;
	float RockTime = 0.f;
	FVector RockWay = FVector::ForwardVector;
	float SinceHit = 100.f;
	int32 Hits = 0;
	int32 Worn = INDEX_NONE;
};

/**
 * The forge as the player sees it: goes to the smithy while its window is open, and sets up straw men when a weapon is to be tried.
 * The window is SRPGForgePanel. Named in Config/DefaultGame.ini and added to the player.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGForgeViewComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGForgeViewComponent();
	static URPGForgeViewComponent* Find(const AActor* Player);

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Null until the eye has arrived. */
	ARPGForgeScene* GetScene() const { return bInside ? Scene.Get() : nullptr; }
	/** From the window, in every frame, as a share of the screen. */
	void SetMiddle(const FVector2f& Share) { MiddleShare = Share; }
	/** Where a place of the weapon is on the screen, as a share of it. */
	bool GetPlace(int32 Place, FVector2f& OutShare) const;
	void ModifyView(FMinimalViewInfo& View, APlayerCameraManager& Manager) const;

	bool IsForgeOpen() const;
	/** Leaves the smithy and sets up three straw men in front of the player. */
	void TryIt();
	bool IsTrying() const { return StrawMen.Num() > 0; }
	/** Harm since the last pause, and the most so far. */
	float GetChain() const { return Chain; }
	float GetBestChain() const { return BestChain; }

	/** A part was found: it is shown large for a moment, one after the other. */
	void Found(FName Part, int32 Rank);
	/** What is shown now and for how long it has been, or None. */
	FName GetFound(float& OutAge, int32& OutRank) const;
	static constexpr float FoundSeconds = 5.5f;

private:
	void SetInside(bool bWanted);
	void PutAway();
	APlayerController* GetPlayer() const;
	void HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied);

	UPROPERTY(Transient) TObjectPtr<ARPGForgeScene> Scene;
	UPROPERTY(Transient) TObjectPtr<URPGForgeCamera> Camera;
	UPROPERTY(Transient) TObjectPtr<URPGInventoryComponent> Inventory;
	UPROPERTY(Transient) TArray<TObjectPtr<ARPGStrawMan>> StrawMen;
	TSharedPtr<IInputProcessor> Input;
	FVector2f MiddleShare = FVector2f(0.36f, 0.42f);
	FVector TriedAt = FVector::ZeroVector;
	float Dark = 0.f;
	bool bInside = false;
	float Chain = 0.f;
	float BestChain = 0.f;
	double LastHit = -1000.0;
	float Total = 0.f;
	/** What was tried, for the log. */
	FString Tried;
	double FirstHit = 0.0;
	struct FFind
	{
		FName Part;
		int32 Rank = 1;
	};
	TArray<FFind> Finds;
	double FoundAt = 0.0;
	double Ticked = 0.0;
	FDelegateHandle DamageHandle;
};
