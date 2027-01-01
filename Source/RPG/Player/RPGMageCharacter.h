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
class URPGZoomComponent;
class UPointLightComponent;
class URPGClassComponent;
class URPGHeldWeaponComponent;
class USpringArmComponent;
struct FInputActionValue;

/** The player, whatever the class. Moves, aims and dashes. Weapons, inventory and levelling are extension components added from config. */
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
	/** The same for a direction that was chosen, by a blow that found someone a little beside the cursor. */
	void FaceTowards(const FVector& Direction, float Duration);

	/** Share of the normal walking speed, until it is set again. */
	void SetMoveScale(float Scale);
	/** Something else moves the body, a leap or a lunge: no walking, no dashing and no being pushed around. */
	void SetCarried(bool bInCarried);
	/** Nothing hurts for this long. Never shortens a protection that is already running. */
	void Protect(float Seconds);

	URPGHealthComponent* GetHealth() const { return Health; }
	URPGStatsComponent* GetStats() const { return Stats; }
	URPGVisualComponent* GetVisual() const { return Visual; }
	URPGHeldWeaponComponent* GetHeldWeapon() const { return HeldWeapon; }
	UCameraComponent* GetCamera() const { return Camera; }
	/** Every key and what it does. Null before the first possession. */
	const UInputMappingContext* GetInputContext() const { return InputContext; }
	bool IsDashReady() const;
	/** When the last dash began, in the time of the world, and where it went. */
	double GetLastDash() const { return LastDash; }
	const FVector& GetDashDirection() const { return DashDirection; }
	/** A dash has just begun. */
	FSimpleMulticastDelegate OnDash;
	/** True once after a perfect dodge, for a few seconds: the next blow is stronger. */
	bool TakeDodgeBonus();

private:
	void BuildInput();
	/** Maps walking and the dash to the chosen keys, now and after every change. */
	void RemapKeys();
	void Move(const FInputActionValue& Value);
	void StickAim(const FInputActionValue& Value);
	void Dash();
	void EndProtection();
	/** While the player dashes nothing hurts. Here and not with SetInvulnerable, because this way the player learns what would have hit. */
	void HandleDashFilter(const FRPGDamageInfo& Info, float& Amount);
	/** Something struck at the very beginning of the dash. */
	void RewardDodge(const FRPGDamageInfo& Info);
	/** Colours of the class. */
	void ApplyClassLook();
	void Zoom(const FInputActionValue& Value);
	void ApplyStats();
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);
	void Respawn();
	void UpdateAim();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USpringArmComponent> CameraBoom;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UCameraComponent> Camera;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGZoomComponent> CameraZoom;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGHealthComponent> Health;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGStatsComponent> Stats;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Visual;
	/** Known before any extension begins, because the inventory asks it which weapons to give. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGClassComponent> ClassState;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGHeldWeaponComponent> HeldWeapon;
	/** The crystal of the staff. Keeps the player readable in the darkest corner. */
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
	/** What lands this soon after the beginning of a dash was dodged at the last moment. */
	UPROPERTY(EditDefaultsOnly, Category = "Dash") float PerfectDodge = 0.15f;
	UPROPERTY(EditDefaultsOnly, Category = "Death") float RespawnDelay = 3.f;

	FTimerHandle ProtectionTimer;
	FTimerHandle RespawnTimer;
	FVector AimPoint = FVector::ZeroVector;
	FVector SpawnLocation = FVector::ZeroVector;
	FVector2D LastStickAim = FVector2D::ZeroVector;
	FVector2D LastMousePosition = FVector2D::ZeroVector;
	float FaceAimUntil = 0.f;
	/** Zero follows the cursor. */
	FVector FaceDirection = FVector::ZeroVector;
	float MoveScale = 1.f;
	bool bCarried = false;
	float NextDashTime = 0.f;
	double LastDash = -1000.0;
	FVector DashDirection = FVector::ForwardVector;
	double DodgeBonusUntil = -1000.0;
	bool bDodgeRewarded = false;
	float NextPushTime = 0.f;
	bool bUsingStick = false;
	/** Whose model the player wears now. */
	FName BodyId;
};
