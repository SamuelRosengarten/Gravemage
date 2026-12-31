#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "GameFramework/Character.h"
#include "RPGMageCharacter.generated.h"

class UCameraComponent;
class UInputAction;
class UInputMappingContext;
class URPGHealthComponent;
class URPGStatsComponent;
class URPGVisualComponent;
class UPointLightComponent;
class USpringArmComponent;
struct FInputActionValue;

/** The player. Moves, aims and dashes. Spells, inventory and levelling are extension components added from config. */
UCLASS(Config = Game)
class RPG_API ARPGMageCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	ARPGMageCharacter();

	virtual void PostInitializeComponents() override;
	virtual void BeginPlay() override;
	virtual void Tick(float DeltaSeconds) override;
	virtual void SetupPlayerInputComponent(UInputComponent* PlayerInputComponent) override;

	/** World point under the cursor, on the horizontal plane through the character's centre. */
	FVector GetAimPoint() const { return AimPoint; }

	/** Horizontal unit vector from the character to the aim point. */
	FVector GetAimDirection() const;

	/** Turns to the aim point and keeps facing it for Duration seconds, for casting while moving. */
	void FaceAim(float Duration);

	URPGHealthComponent* GetHealth() const { return Health; }
	URPGStatsComponent* GetStats() const { return Stats; }
	URPGVisualComponent* GetVisual() const { return Visual; }
	UCameraComponent* GetCamera() const { return Camera; }
	/** Every key and what it does. Null before the first possession. */
	const UInputMappingContext* GetInputContext() const { return InputContext; }
	bool IsDashReady() const;

private:
	void BuildInput();
	void Move(const FInputActionValue& Value);
	void StickAim(const FInputActionValue& Value);
	void Dash();
	/** Nothing hurts for this long. Never shortens a protection that is already running. */
	void Protect(float Seconds);
	void EndProtection();
	void Zoom(const FInputActionValue& Value);
	void ApplyStats();
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);
	void Respawn();
	void UpdateAim();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USpringArmComponent> CameraBoom;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGHealthComponent> Health;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGStatsComponent> Stats;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Visual;
	/** The crystal of the staff. Keeps the mage readable in the darkest corner. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPointLightComponent> StaffLight;

	UPROPERTY(Config) TArray<FSoftClassPath> ExtensionComponentClasses;
	UPROPERTY(Transient) TArray<TObjectPtr<UActorComponent>> Extensions;

	UPROPERTY(Transient) TObjectPtr<UInputMappingContext> InputContext;
	UPROPERTY(Transient) TObjectPtr<UInputAction> MoveAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> StickAimAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> DashAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> ZoomAction;

	UPROPERTY(EditDefaultsOnly, Category = "Dash") float DashSpeed = 2200.f;
	UPROPERTY(EditDefaultsOnly, Category = "Dash") float DashCooldown = 0.9f;
	UPROPERTY(EditDefaultsOnly, Category = "Dash") float DashInvulnerability = 0.3f;
	UPROPERTY(EditDefaultsOnly, Category = "Death") float RespawnDelay = 3.f;

	FTimerHandle ProtectionTimer;
	FTimerHandle RespawnTimer;
	FVector AimPoint = FVector::ZeroVector;
	FVector SpawnLocation = FVector::ZeroVector;
	FVector2D LastStickAim = FVector2D::ZeroVector;
	FVector2D LastMousePosition = FVector2D::ZeroVector;
	float FaceAimUntil = 0.f;
	float NextDashTime = 0.f;
	float NextPushTime = 0.f;
	bool bUsingStick = false;
};
