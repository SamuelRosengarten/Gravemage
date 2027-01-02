#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "RPGSettings.generated.h"

class UWorld;

/**
 * Everything the player can choose, except for the window, which belongs to UGameUserSettings. The function keys and the
 * settings screen both change this one object, so they never disagree. Kept in GameUserSettings.ini.
 * Test runs with -RPGScript= always use the defaults and never write the file.
 */
UCLASS(Config = GameUserSettings)
class RPG_API URPGSettings : public UObject
{
	GENERATED_BODY()

public:
	URPGSettings();

	static URPGSettings& Get();
	/** True during automated test runs. */
	static bool IsScripted();

	UPROPERTY(Config) float MasterVolume;
	UPROPERTY(Config) float MusicVolume;
	UPROPERTY(Config) float EffectsVolume;

	UPROPERTY(Config) int32 Preset;
	/** Of the meaning of Preset. 0 is a file from before there was this number, or none. */
	UPROPERTY(Config) int32 Version;
	/** INDEX_NONE until the player chooses: DLSS where it works, otherwise the engine's own. */
	UPROPERTY(Config) int32 Upscaler;
	UPROPERTY(Config) float EffectBrightness;

	/** 0 none, 1 blood, 2 extreme. The same as rpg.Gore. */
	UPROPERTY(Config) int32 Gore;
	UPROPERTY(Config) float ScreenShake;
	/** 0 all, 1 only critical hits, 2 none. */
	UPROPERTY(Config) int32 DamageNumbers;
	UPROPERTY(Config) bool bHints;
	/** The keys that differ from the defaults, see Core/RPGKeys.h. Not part of SetDefaults: the Controls page resets them. */
	UPROPERTY(Config) TArray<FString> KeyBindings;

	static TArray<FText> GetPresetNames();
	static TArray<FText> GetUpscalerNames();
	static TArray<FText> GetGoreNames();
	static TArray<FText> GetDamageNumberNames();
	/** The plugins are optional, see docs/UPSCALERS.md. */
	static bool IsUpscalerAvailable(int32 Index);

	/** This copy came with the DLSS plugin, whose licence asks for the name of NVIDIA on the title screen and in the credits. */
	static bool HasDlss();
	/** The one in use, never INDEX_NONE. */
	int32 GetUpscaler() const;

	void SetDefaults();
	/** Makes every value legal again and hands it to the engine. Call it for each new world. */
	void ApplyAll(UWorld* World);
	void ApplySound() const;
	void ApplyPreset() const;
	void ApplyUpscaler() const;
	/** Gore, brightness of effects and screen shake. */
	void ApplyGame(UWorld* World) const;
	void Save();
};
