#include "Graphics/RPGGraphicsComponent.h"

#include "Camera/CameraComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/RPGSettings.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"

#define LOCTEXT_NAMESPACE "RPGGraphics"

void URPGGraphicsComponent::BeginPlay()
{
	Super::BeginPlay();

	URPGSettings& Settings = URPGSettings::Get();
	UCameraComponent* Camera = GetOwner()->FindComponentByClass<UCameraComponent>();
	if (Camera && FPackageName::DoesPackageExist(TEXT("/Game/Materials/M_RPG_Pixelate")))
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_RPG_Pixelate.M_RPG_Pixelate"));
		PixelMaterial = UMaterialInstanceDynamic::Create(Base, this);
	}
	ApplyPixelLook();
	Settings.ApplyAll(GetWorld());
}

void URPGGraphicsComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bPhotoMode)
	{
		bPhotoMode = false;
		SetPathTracing(false);
	}
	Super::EndPlay(EndPlayReason);
}

void URPGGraphicsComponent::SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context)
{
	if (!PresetAction)
	{
		const auto MakeAction = [this, &Context](const TCHAR* Name, const FKey& Key)
		{
			UInputAction* Action = NewObject<UInputAction>(this, Name);
			Action->ValueType = EInputActionValueType::Boolean;
			Action->bTriggerWhenPaused = true;
			Context.MapKey(Action, Key);
			return Action;
		};
		PresetAction = MakeAction(TEXT("IA_GraphicsPreset"), EKeys::F5);
		PhotoAction = MakeAction(TEXT("IA_PhotoMode"), EKeys::F6);
		GoreAction = MakeAction(TEXT("IA_GoreLevel"), EKeys::F7);
		UpscalerAction = MakeAction(TEXT("IA_Upscaler"), EKeys::F8);
	}
	Input.BindAction(PresetAction, ETriggerEvent::Started, this, &URPGGraphicsComponent::NextPreset);
	Input.BindAction(PhotoAction, ETriggerEvent::Started, this, &URPGGraphicsComponent::TogglePhotoMode);
	Input.BindAction(GoreAction, ETriggerEvent::Started, this, &URPGGraphicsComponent::NextGoreLevel);
	Input.BindAction(UpscalerAction, ETriggerEvent::Started, this, &URPGGraphicsComponent::NextUpscaler);
}

void URPGGraphicsComponent::NextPreset()
{
	URPGSettings& Settings = URPGSettings::Get();
	const TArray<FText> Names = URPGSettings::GetPresetNames();
	Settings.Preset = (Settings.Preset + 1) % Names.Num();
	Settings.ApplyPreset();
	Settings.Save();
	Announce(LOCTEXT("Preset", "Graphics"), Names[Settings.Preset]);
}

void URPGGraphicsComponent::NextUpscaler()
{
	URPGSettings& Settings = URPGSettings::Get();
	const TArray<FText> Names = URPGSettings::GetUpscalerNames();
	int32 Next = Settings.GetUpscaler();
	do
	{
		Next = (Next + 1) % Names.Num();
	}
	while (!URPGSettings::IsUpscalerAvailable(Next));
	Settings.Upscaler = Next;
	Settings.ApplyUpscaler();
	Settings.Save();
	Announce(LOCTEXT("Upscaler", "Upscaler"), Names[Next]);
}

void URPGGraphicsComponent::ApplyPixelLook()
{
	if (!PixelMaterial)
	{
		return;
	}
	// The one look of the game: as fine as a screen of 1080 rows
	PixelMaterial->SetScalarParameterValue(TEXT("Rows"), 1080.f);
	if (UCameraComponent* Camera = GetOwner()->FindComponentByClass<UCameraComponent>())
	{
		Camera->PostProcessSettings.AddBlendable(PixelMaterial, 1.f);
	}
}

void URPGGraphicsComponent::NextGoreLevel()
{
	URPGSettings& Settings = URPGSettings::Get();
	const TArray<FText> Names = URPGSettings::GetGoreNames();
	Settings.Gore = (Settings.Gore + 1) % Names.Num();
	Settings.ApplyGame(GetWorld());
	Settings.Save();
	Announce(LOCTEXT("Gore", "Gore"), Names[Settings.Gore]);
}

void URPGGraphicsComponent::SetPhotoMode(bool bEnabled)
{
	if (bEnabled == bPhotoMode || (bEnabled && UGameplayStatics::IsGamePaused(this)))
	{
		return;
	}
	bPhotoMode = bEnabled;
	SetPathTracing(bEnabled);
}

void URPGGraphicsComponent::SetPathTracing(bool bEnabled)
{
	// The path tracer refines a still image over many frames, so the game is paused while it runs.
	if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Viewport->EngineShowFlags.SetPathTracing(bEnabled);
	}
	const APlayerController* PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
	if (AHUD* HUD = PC ? PC->GetHUD() : nullptr)
	{
		HUD->bShowHUD = !bEnabled;
	}
	UGameplayStatics::SetGamePaused(this, bEnabled);
}

void URPGGraphicsComponent::Announce(const FText& Label, const FText& Value) const
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(FText::Format(LOCTEXT("Choice", "{0}: {1}"), Label, Value));
	}
}

#undef LOCTEXT_NAMESPACE
