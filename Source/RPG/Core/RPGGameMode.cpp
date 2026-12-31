#include "Core/RPGGameMode.h"

#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

ARPGGameMode::ARPGGameMode()
{
	DefaultPawnClass = ARPGMageCharacter::StaticClass();
}

void ARPGGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	if (UClass* LoadedHUD = HUDClassPath.TryLoadClass<AHUD>())
	{
		HUDClass = LoadedHUD;
	}

	for (const FSoftClassPath& Path : WorldBootstrapClasses)
	{
		if (UClass* BootstrapClass = Path.TryLoadClass<AActor>())
		{
			GetWorld()->SpawnActor<AActor>(BootstrapClass, FTransform::Identity);
		}
		else
		{
			UE_LOG(LogRPG, Warning, TEXT("World bootstrap class not found: %s"), *Path.ToString());
		}
	}
}
