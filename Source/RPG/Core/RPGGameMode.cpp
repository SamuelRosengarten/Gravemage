#include "Core/RPGGameMode.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/RPGSaveGame.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

ARPGGameMode::ARPGGameMode()
{
	DefaultPawnClass = ARPGMageCharacter::StaticClass();
}

void ARPGGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);

	// The menu opens the map with ?NewGame=<ClassId>. By now the old world has written its character, and nobody has read one yet.
	if (UGameplayStatics::HasOption(Options, TEXT("NewGame")))
	{
		const FName ClassId(*UGameplayStatics::ParseOption(Options, TEXT("NewGame")));
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
		const FRPGClassRow* Row = Data ? Data->FindClass(ClassId) : nullptr;
		URPGSaveGame::BeginNewGame(Row && Row->bPlayable ? ClassId : RPGClasses::GetDefaultClass());
	}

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
