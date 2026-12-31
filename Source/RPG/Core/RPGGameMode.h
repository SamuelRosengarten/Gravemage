#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "RPGGameMode.generated.h"

/** Resolves feature classes from Config/DefaultGame.ini, so features plug in without editing this class. */
UCLASS(Config = Game)
class RPG_API ARPGGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ARPGGameMode();

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;

private:
	UPROPERTY(Config)
	FSoftClassPath HUDClassPath;

	/** Actors spawned at the origin when the game starts. They build the world in BeginPlay. */
	UPROPERTY(Config)
	TArray<FSoftClassPath> WorldBootstrapClasses;
};
