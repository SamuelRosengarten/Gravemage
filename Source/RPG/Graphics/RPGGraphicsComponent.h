#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "RPGGraphicsComponent.generated.h"

class UInputAction;
class UMaterialInstanceDynamic;

/**
 * F5 cycles quality presets, F6 toggles the path traced photo mode, F7 cycles the gore level, F8 cycles upscalers, F9 the pixel look.
 * The choices themselves live in URPGSettings, which the settings screen changes too.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGGraphicsComponent : public UActorComponent, public IRPGPlayerExtension
{
	GENERATED_BODY()

public:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context) override;

	/** Photo mode pauses the game. It does not start while something else, such as a menu, has already paused it. */
	void SetPhotoMode(bool bEnabled);
	bool IsPhotoMode() const { return bPhotoMode; }

private:
	void NextPreset();
	void TogglePhotoMode() { SetPhotoMode(!bPhotoMode); }
	void NextGoreLevel();
	void NextUpscaler();
	void NextPixelLook();
	/** Reads the chosen look from the settings. */
	void ApplyPixelLook();
	void SetPathTracing(bool bEnabled);
	/** Shows "Label: Value". */
	void Announce(const FText& Label, const FText& Value) const;

	UPROPERTY(Transient) TObjectPtr<UInputAction> PresetAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> PhotoAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> GoreAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> UpscalerAction;
	UPROPERTY(Transient) TObjectPtr<UInputAction> PixelAction;
	/** Null until Tools/Unreal/create_materials.py has been run. */
	UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> PixelMaterial;

	bool bPhotoMode = false;
};
