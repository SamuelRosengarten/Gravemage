#include "Graphics/RPGSettings.h"

#include "Camera/CameraModifier_CameraShake.h"
#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
#include "Misc/Parse.h"
#include "RHIGlobals.h"
#include "RPG.h"

#define LOCTEXT_NAMESPACE "RPGSettings"

namespace RPGSettingsPrivate
{
	/** Whoever starts a camera shake multiplies its scale with this. */
	TAutoConsoleVariable<float> CVarScreenShake(TEXT("rpg.ScreenShake"), 1.f, TEXT("Strength of camera shakes, 0 to 1"));

	struct FPreset
	{
		const TCHAR* Name;
		/** Engine scalability level: 1 medium, 2 high, 3 epic. */
		int32 Scalability;
		/** Internal resolution before temporal upscaling. */
		float ScreenPercentage;
		int32 HardwareRayTracing;
	};

	// Balanced is the default and targets 60 fps at 1080p on an RTX 3060.
	const FPreset Presets[] =
	{
		{ TEXT("Performance"), 1, 58.f, 0 },
		{ TEXT("Balanced"), 2, 67.f, 1 },
		{ TEXT("Ultra"), 3, 100.f, 1 },
	};
	constexpr int32 PresetCount = UE_ARRAY_COUNT(Presets);
	constexpr int32 DefaultPreset = 1;

	struct FUpscaler
	{
		const TCHAR* Name;
		/** Null for the engine's own upscaler, which is always there. */
		const TCHAR* EnableVariable;
	};

	const FUpscaler Upscalers[] =
	{
		{ TEXT("TSR"), nullptr },
		{ TEXT("DLSS"), TEXT("r.NGX.DLSS.Enable") },
		{ TEXT("FSR"), TEXT("r.FidelityFX.FSR.Enabled") },
	};
	constexpr int32 UpscalerCount = UE_ARRAY_COUNT(Upscalers);
	constexpr int32 Tsr = 0;
	constexpr int32 Dlss = 1;

	/** Vertical resolution of the pixel grid. 0 switches the effect off. */
	constexpr float PixelRows[] = { 1080.f, 540.f, 360.f, 0.f };
	constexpr int32 PixelLookCount = UE_ARRAY_COUNT(PixelRows);
	constexpr int32 GoreCount = 3;
	constexpr int32 DamageNumberCount = 3;

	void SetVariable(const TCHAR* Name, const FString& Value)
	{
		// Upscaler plugins and other features are optional, so their variables may not exist.
		if (IConsoleVariable* Variable = IConsoleManager::Get().FindConsoleVariable(Name))
		{
			Variable->Set(*Value, ECVF_SetByCode);
		}
	}
}

URPGSettings::URPGSettings()
{
	SetDefaults();
}

void URPGSettings::SetDefaults()
{
	MasterVolume = 1.f;
	MusicVolume = 0.7f;
	EffectsVolume = 1.f;
	Preset = RPGSettingsPrivate::DefaultPreset;
	Upscaler = INDEX_NONE;
	PixelLook = 0;
	EffectBrightness = 1.f;
	Gore = 2;
	ScreenShake = 1.f;
	DamageNumbers = 0;
	bHints = true;
}

bool URPGSettings::IsScripted()
{
	static const bool bScripted = []()
	{
		FString Script;
		// With -RealStart a script goes through the title, the hints and the ending like a player.
		return FParse::Value(FCommandLine::Get(), TEXT("RPGScript="), Script) && !FParse::Param(FCommandLine::Get(), TEXT("RealStart"));
	}();
	return bScripted;
}

URPGSettings& URPGSettings::Get()
{
	URPGSettings* Settings = GetMutableDefault<URPGSettings>();
	static bool bChecked = false;
	if (!bChecked)
	{
		bChecked = true;
		if (IsScripted())
		{
			Settings->SetDefaults();
		}
	}
	return *Settings;
}

TArray<FText> URPGSettings::GetPresetNames()
{
	TArray<FText> Names;
	for (const RPGSettingsPrivate::FPreset& Entry : RPGSettingsPrivate::Presets)
	{
		Names.Add(FText::FromString(Entry.Name));
	}
	return Names;
}

TArray<FText> URPGSettings::GetUpscalerNames()
{
	TArray<FText> Names;
	for (const RPGSettingsPrivate::FUpscaler& Entry : RPGSettingsPrivate::Upscalers)
	{
		Names.Add(FText::FromString(Entry.Name));
	}
	return Names;
}

TArray<FText> URPGSettings::GetPixelLookNames()
{
	return { LOCTEXT("PixelDetailed", "Detailed"), LOCTEXT("PixelFine", "Fine pixels"), LOCTEXT("Pixel16", "16-bit"), LOCTEXT("PixelSmooth", "Smooth") };
}

TArray<FText> URPGSettings::GetGoreNames()
{
	return { LOCTEXT("GoreOff", "Off"), LOCTEXT("GoreNormal", "Bloody"), LOCTEXT("GoreExtreme", "Extreme") };
}

TArray<FText> URPGSettings::GetDamageNumberNames()
{
	return { LOCTEXT("NumbersAll", "All"), LOCTEXT("NumbersCritical", "Critical only"), LOCTEXT("NumbersNone", "Off") };
}

bool URPGSettings::IsUpscalerAvailable(int32 Index)
{
	using namespace RPGSettingsPrivate;
	if (Index < 0 || Index >= UpscalerCount)
	{
		return false;
	}
	const TCHAR* Variable = Upscalers[Index].EnableVariable;
	return !Variable || IConsoleManager::Get().FindConsoleVariable(Variable) != nullptr;
}

int32 URPGSettings::GetUpscaler() const
{
	using namespace RPGSettingsPrivate;
	if (IsUpscalerAvailable(Upscaler))
	{
		return Upscaler;
	}
	return IsRHIDeviceNVIDIA() && IsUpscalerAvailable(Dlss) ? Dlss : Tsr;
}

float URPGSettings::GetPixelRows() const
{
	return RPGSettingsPrivate::PixelRows[FMath::Clamp(PixelLook, 0, RPGSettingsPrivate::PixelLookCount - 1)];
}

void URPGSettings::ApplyAll(UWorld* World)
{
	using namespace RPGSettingsPrivate;

	// The file can be edited by hand.
	MasterVolume = FMath::Clamp(MasterVolume, 0.f, 1.f);
	MusicVolume = FMath::Clamp(MusicVolume, 0.f, 1.f);
	EffectsVolume = FMath::Clamp(EffectsVolume, 0.f, 1.f);
	Preset = FMath::Clamp(Preset, 0, PresetCount - 1);
	PixelLook = FMath::Clamp(PixelLook, 0, PixelLookCount - 1);
	EffectBrightness = FMath::Clamp(EffectBrightness, 0.3f, 1.5f);
	Gore = FMath::Clamp(Gore, 0, GoreCount - 1);
	ScreenShake = FMath::Clamp(ScreenShake, 0.f, 1.f);
	DamageNumbers = FMath::Clamp(DamageNumbers, 0, DamageNumberCount - 1);

	ApplySound();
	ApplyPreset();
	ApplyUpscaler();
	ApplyPixelLook();
	ApplyGame(World);
}

void URPGSettings::ApplySound() const
{
	RPGSettingsPrivate::SetVariable(TEXT("rpg.Volume.Master"), FString::SanitizeFloat(MasterVolume));
	RPGSettingsPrivate::SetVariable(TEXT("rpg.Volume.Music"), FString::SanitizeFloat(MusicVolume));
	RPGSettingsPrivate::SetVariable(TEXT("rpg.Volume.Effects"), FString::SanitizeFloat(EffectsVolume));
}

void URPGSettings::ApplyPreset() const
{
	using namespace RPGSettingsPrivate;
	const FPreset& Chosen = Presets[FMath::Clamp(Preset, 0, PresetCount - 1)];
	if (UGameUserSettings* Engine = UGameUserSettings::GetGameUserSettings())
	{
		Engine->SetOverallScalabilityLevel(Chosen.Scalability);
		Engine->ApplyNonResolutionSettings();
	}
	SetVariable(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(Chosen.ScreenPercentage));
	SetVariable(TEXT("r.Lumen.HardwareRayTracing"), FString::FromInt(Chosen.HardwareRayTracing));
	UE_LOG(LogRPG, Log, TEXT("Graphics preset: %s"), Chosen.Name);
}

void URPGSettings::ApplyUpscaler() const
{
	using namespace RPGSettingsPrivate;
	const int32 Chosen = GetUpscaler();
	for (int32 Index = 0; Index < UpscalerCount; ++Index)
	{
		if (const TCHAR* Variable = Upscalers[Index].EnableVariable)
		{
			SetVariable(Variable, Index == Chosen ? TEXT("1") : TEXT("0"));
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Upscaler: %s"), Upscalers[Chosen].Name);
}

void URPGSettings::ApplyGame(UWorld* World) const
{
	RPGSettingsPrivate::SetVariable(TEXT("rpg.Gore"), FString::FromInt(Gore));
	RPGSettingsPrivate::SetVariable(TEXT("rpg.FXBrightness"), FString::SanitizeFloat(EffectBrightness));
	RPGSettingsPrivate::SetVariable(TEXT("rpg.ScreenShake"), FString::SanitizeFloat(ScreenShake));

	// Off works for every shake of the engine, whoever starts it.
	const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
	APlayerCameraManager* Camera = Player ? Player->PlayerCameraManager.Get() : nullptr;
	if (UCameraModifier* Shakes = Camera ? Camera->FindCameraModifierByClass(UCameraModifier_CameraShake::StaticClass()) : nullptr)
	{
		if (ScreenShake <= 0.f)
		{
			Shakes->DisableModifier(true);
		}
		else if (Shakes->IsDisabled())
		{
			// Shakes went on collecting while it was off, and would all play now.
			Camera->StopAllCameraShakes();
			Shakes->EnableModifier();
		}
	}
}

void URPGSettings::Save()
{
	if (!IsScripted())
	{
		SaveConfig(CPF_Config, *GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
}

#undef LOCTEXT_NAMESPACE
