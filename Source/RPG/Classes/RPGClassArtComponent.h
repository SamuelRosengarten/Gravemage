#pragma once

#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "CoreMinimal.h"
#include "RPGClassArtComponent.generated.h"

class UInputAction;
class UInputMappingContext;
class URPGClassArt;
class URPGClassComponent;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * Carries the art of the player's class, see RPGClassArt.h: its key, its cost and cooldown, its path, and what it hears of the fight.
 * The path itself is kept by URPGClassComponent, which is saved.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGClassArtComponent : public UActorComponent, public IRPGPlayerExtension, public IRPGArtSource
{
	GENERATED_BODY()

public:
	URPGClassArtComponent();
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context) override;

	// IRPGArtSource
	virtual FRPGArtView GetArt() const override;
	virtual TArray<FName> GetPaths() const override;
	virtual bool ChoosePath(FName PathId) override;
	virtual FSimpleMulticastDelegate& OnArtChanged() override { return ArtChanged; }

	URPGClassArt* GetClassArt() const { return Art; }
	/** The same as ChoosePath, wherever the player is, and with None for the plain art. For scripts. */
	bool TakePath(FName PathId);
	/** The first death of a boss opens the choice, see URPGClassComponent. */
	void OpenPaths();
	/** As if the key had been pressed, for scripts and bots. */
	void Press();
	void Release();
	/** Takes seconds off the cooldown that is running. */
	void Hasten(float Seconds) { ReadyAt -= Seconds; }

private:
	void Rebuild();
	void ApplyPath(FName PathId);
	/** What a press does as soon as the hands are free. */
	void TryPress();
	void Refuse();
	void RemapKeys();
	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleKill(const FRPGEnemyKilledEvent& Event);
	URPGClassComponent* GetState() const;

	UPROPERTY(Transient) TObjectPtr<URPGClassArt> Art;
	UPROPERTY(Transient) TObjectPtr<UInputAction> ArtAction;
	TWeakObjectPtr<UInputMappingContext> MappedContext;
	FName ClassId;
	/** The one that works, and what the save said, which may be a path that no longer exists. */
	FName Path;
	FName KnownPath;
	bool bKnownOpen = false;
	bool bKeyDown = false;
	bool bHeld = false;
	double HeldSince = 0.0;
	double ReadyAt = 0.0;
	/** A press that waits for the hands. */
	double WantedUntil = -1000.0;
	double RefusedAt = -1000.0;
	FSimpleMulticastDelegate ArtChanged;
	FDelegateHandle DamageHandle;
	FDelegateHandle KillHandle;
};
