#include "Graphics/RPGSettings.h"

#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "UnrealClient.h"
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
		/** Rows of the picture before it is upscaled, on a screen of 1080, 1440 and 2160 rows. Between them it is measured out. */
		float Rows[3];
		int32 HardwareRayTracing;
	};
	constexpr float ScreenRows[3] = { 1080.f, 1440.f, 2160.f };

	// Balanced is the default and is made for 60 frames a second on an RTX 3060, whatever the screen.
	const FPreset Presets[] =
	{
		{ TEXT("Performance"), 1, { 720.f, 900.f, 1080.f }, 0 },
		{ TEXT("Balanced"), 2, { 900.f, 1080.f, 1270.f }, 1 },
		{ TEXT("Quality"), 2, { 1080.f, 1260.f, 1440.f }, 1 },
		{ TEXT("Ultra"), 3, { 1080.f, 1440.f, 2160.f }, 1 },
	};
	constexpr int32 PresetCount = UE_ARRAY_COUNT(Presets);
	constexpr int32 DefaultPreset = 1;

	/** How large the inner picture is, in percent of the screen. */
	float GetScreenPercentage(const FPreset& Preset, float Share)
	{
		const FViewport* Viewport = GEngine && GEngine->GameViewport ? GEngine->GameViewport->Viewport : nullptr;
		const float Rows = Viewport ? static_cast<float>(Viewport->GetSizeXY().Y) : 0.f;
		if (Rows < 1.f)
		{
			return 67.f;
		}
		float Wanted = Preset.Rows[0];
		for (int32 Index = 1; Index < UE_ARRAY_COUNT(ScreenRows); ++Index)
		{
			Wanted = Rows > ScreenRows[Index - 1] ? FMath::GetMappedRangeValueClamped(FVector2f(ScreenRows[Index - 1], ScreenRows[Index]), FVector2f(Preset.Rows[Index - 1], Preset.Rows[Index]), Rows) : Wanted;
		}
		return FMath::Clamp(Wanted * Share / Rows * 100.f, 33.f, 100.f);
	}

	/** Settings from before the inner picture followed the screen. Their Ultra was far too slow on large screens. */
	constexpr int32 CurrentVersion = 3;
	/** DLSS makes the same picture out of fewer rows. Measured and compared with the test speed_sizes. */
	constexpr float DlssShare = 0.85f;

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
	Version = 0;
	Upscaler = INDEX_NONE;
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
			Settings->KeyBindings.Reset();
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

bool URPGSettings::HasDlss()
{
	return IsUpscalerAvailable(RPGSettingsPrivate::Dlss);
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

void URPGSettings::ApplyAll(UWorld* World)
{
	using namespace RPGSettingsPrivate;

	if (Version < CurrentVersion)
	{
		// Until version 2 the inner picture did not follow the screen. Since version 3 there may be DLSS.
		Preset = Version < 2 ? DefaultPreset : Preset;
		Version = CurrentVersion;
		// The fastest one that there is, see docs/UPSCALERS.md
		Upscaler = INDEX_NONE;
	}
	static bool bFollows = false;
	if (!bFollows)
	{
		bFollows = true;
		FViewport::ViewportResizedEvent.AddLambda([](FViewport*, uint32) { URPGSettings::Get().ApplyPreset(); });
	}

	// The file can be edited by hand.
	MasterVolume = FMath::Clamp(MasterVolume, 0.f, 1.f);
	MusicVolume = FMath::Clamp(MusicVolume, 0.f, 1.f);
	EffectsVolume = FMath::Clamp(EffectsVolume, 0.f, 1.f);
	Preset = FMath::Clamp(Preset, 0, PresetCount - 1);
	EffectBrightness = FMath::Clamp(EffectBrightness, 0.3f, 1.5f);
	Gore = FMath::Clamp(Gore, 0, GoreCount - 1);
	ScreenShake = FMath::Clamp(ScreenShake, 0.f, 1.f);
	DamageNumbers = FMath::Clamp(DamageNumbers, 0, DamageNumberCount - 1);

	ApplySound();
	ApplyUpscaler();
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
	const bool bWhole = Preset == PresetCount - 1;
	const float Percentage = GetScreenPercentage(Chosen, GetUpscaler() == Dlss && !bWhole ? DlssShare : 1.f);
	SetVariable(TEXT("r.ScreenPercentage"), FString::SanitizeFloat(Percentage));
	SetVariable(TEXT("r.Lumen.HardwareRayTracing"), FString::FromInt(Chosen.HardwareRayTracing));
	// What nobody sees from so far above, measured at 4K with the test "costs"
	const bool bUltra = Preset == PresetCount - 1;
	SetVariable(TEXT("r.MotionBlurQuality"), TEXT("0"));
	SetVariable(TEXT("r.MegaLights.NumSamplesPerPixel"), bUltra ? TEXT("4") : TEXT("2"));
	SetVariable(TEXT("r.Shadow.Virtual.SMRT.RayCountDirectional"), bUltra ? TEXT("7") : TEXT("3"));
	SetVariable(TEXT("r.Shadow.Virtual.SMRT.SamplesPerRayDirectional"), bUltra ? TEXT("4") : TEXT("2"));
	// The older and cheaper network. Cards like the RTX 3060 need twice as long for the newer one.
	SetVariable(TEXT("r.NGX.DLSS.Preset"), bUltra ? TEXT("0") : TEXT("5"));
	UE_LOG(LogRPG, Log, TEXT("Graphics preset: %s, %.0f%% of the screen"), Chosen.Name, Percentage);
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
	// The size of the inner picture depends on it
	ApplyPreset();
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
