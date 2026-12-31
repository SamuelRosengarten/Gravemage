#include "UI/Shell/RPGShellSubsystem.h"

#include "Engine/GameInstance.h"
#include "Graphics/RPGSettings.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/ConfigCacheIni.h"
#include "RPG.h"

namespace RPGShellPrivate
{
	/** The slots of Loot/RPGSaveGame.cpp. */
	const TCHAR* const SaveSlots[] = { TEXT("RPG_Main"), TEXT("RPG_Backup") };
	constexpr int32 SaveUser = 0;
}

URPGRunRecord& URPGRunRecord::Get()
{
	return *GetMutableDefault<URPGRunRecord>();
}

void URPGRunRecord::Reset()
{
	bStarted = false;
	bEndSeen = false;
	Seconds = 0.f;
	Kills = 0;
	Merges = 0;
	Deaths = 0;
	Damage = 0.f;
	LearnedHints.Reset();
}

void URPGRunRecord::Save()
{
	if (!URPGSettings::IsScripted())
	{
		SaveConfig(CPF_Config, *GGameUserSettingsIni);
		GConfig->Flush(false, GGameUserSettingsIni);
	}
}

URPGShellSubsystem* URPGShellSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<URPGShellSubsystem>() : nullptr;
}

void URPGShellSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	bShowTitle = !URPGSettings::IsScripted();
	URPGRunRecord& Record = URPGRunRecord::Get();
	if (!Record.bKnown)
	{
		// A character from before there was a title screen belongs to the player too.
		Record.bKnown = true;
		Record.bStarted = SaveFileExists();
		Record.Save();
	}
	WorldHandle = FWorldDelegates::OnPostWorldInitialization.AddUObject(this, &URPGShellSubsystem::HandleWorldInitialized);
}

void URPGShellSubsystem::Deinitialize()
{
	FWorldDelegates::OnPostWorldInitialization.Remove(WorldHandle);
	Super::Deinitialize();
}

bool URPGShellSubsystem::SaveFileExists()
{
	for (const TCHAR* Slot : RPGShellPrivate::SaveSlots)
	{
		if (UGameplayStatics::DoesSaveGameExist(Slot, RPGShellPrivate::SaveUser))
		{
			return true;
		}
	}
	return false;
}

bool URPGShellSubsystem::HasSave() const
{
	return URPGRunRecord::Get().bStarted && SaveFileExists();
}

void URPGShellSubsystem::StartNewGame(const UObject* WorldContext)
{
	bShowTitle = false;
	bWipePending = true;
	ReloadMap(WorldContext, TEXT("NewGame"));
}

void URPGShellSubsystem::RestartArea(const UObject* WorldContext)
{
	bShowTitle = false;
	bWipePending = false;
	ReloadMap(WorldContext, TEXT("Restart"));
}

void URPGShellSubsystem::ReturnToTitle(const UObject* WorldContext)
{
	bShowTitle = true;
	bWipePending = false;
	ReloadMap(WorldContext, TEXT("Title"));
}

void URPGShellSubsystem::ReloadMap(const UObject* WorldContext, const FString& Option)
{
	if (const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr)
	{
		// The option only makes the log readable. What matters is remembered here.
		const FString Map = UWorld::RemovePIEPrefix(World->GetOutermost()->GetName());
		UGameplayStatics::OpenLevel(WorldContext, FName(*Map), true, Option);
	}
}

void URPGShellSubsystem::HandleWorldInitialized(UWorld* World, const UWorld::InitializationValues Values)
{
	if (!bWipePending || !World || !World->IsGameWorld())
	{
		return;
	}
	bWipePending = false;
	for (const TCHAR* Slot : RPGShellPrivate::SaveSlots)
	{
		if (UGameplayStatics::DoesSaveGameExist(Slot, RPGShellPrivate::SaveUser))
		{
			UGameplayStatics::DeleteGameInSlot(Slot, RPGShellPrivate::SaveUser);
		}
	}
	URPGRunRecord& Record = URPGRunRecord::Get();
	Record.Reset();
	Record.bStarted = true;
	Record.Save();
	UE_LOG(LogRPG, Log, TEXT("New game: the old character is gone"));
}
