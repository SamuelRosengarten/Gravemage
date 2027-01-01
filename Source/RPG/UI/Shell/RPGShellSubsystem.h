#pragma once

#include "CoreMinimal.h"
#include "Engine/World.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "UObject/Object.h"
#include "RPGShellSubsystem.generated.h"

/** What the current character has been through. Kept in GameUserSettings.ini, next to the settings. */
UCLASS(Config = GameUserSettings)
class RPG_API URPGRunRecord : public UObject
{
	GENERATED_BODY()

public:
	static URPGRunRecord& Get();

	/** False until this record exists on disk. */
	UPROPERTY(Config) bool bKnown = false;
	/**
	 * The player has really begun a game. The character file alone does not tell: the world behind the title screen writes one
	 * too when it ends.
	 */
	UPROPERTY(Config) bool bStarted = false;
	/** The end of the demo was shown. From then on the last area starts over by itself. */
	UPROPERTY(Config) bool bEndSeen = false;
	UPROPERTY(Config) float Seconds = 0.f;
	UPROPERTY(Config) int32 Kills = 0;
	UPROPERTY(Config) int32 Merges = 0;
	UPROPERTY(Config) int32 Deaths = 0;
	/** Health taken from enemies. */
	UPROPERTY(Config) float Damage = 0.f;
	/** Ids of the hints the player has followed. */
	UPROPERTY(Config) TArray<FName> LearnedHints;

	/** A new character. */
	void Reset();
	/** Does nothing during automated test runs. */
	void Save();

	/** About five litres for a knight of 60 health. */
	int32 GetLitres() const { return FMath::RoundToInt32(Damage * 0.08f); }
};

/**
 * Remembers across a reload of the map how the next world begins, and owns the name of the game.
 * A new game is always a freshly loaded map without a save. The old world still writes its character while it ends, so the
 * files are deleted after that, when the new world is created and before its player reads them.
 */
UCLASS(Config = Game)
class RPG_API URPGShellSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	static URPGShellSubsystem* Get(const UObject* WorldContext);

	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;

	/** The first world of a session begins with the title, unless the command line has -RPGScript=. */
	bool ShouldShowTitle() const { return bShowTitle; }
	/** There is a character that the player has played. */
	bool HasSave() const;

	/** All of these reload the map. Call them with a black screen. */
	void StartNewGame(const UObject* WorldContext);
	/** Whom StartNewGame makes. */
	void ChooseClass(FName ClassId);
	/** Goes on with the character of another class. */
	void ContinueAs(const UObject* WorldContext, FName ClassId);
	/** The area of the character again, with new waves and a new boss. The old world saves both while it ends. */
	void RestartArea(const UObject* WorldContext);
	void ReturnToTitle(const UObject* WorldContext);

	/** Last device used, for the glyphs. */
	bool bUsingGamepad = false;

	UPROPERTY(Config) FString GameName;
	UPROPERTY(Config) FString Tagline;
	UPROPERTY(Config) FString Version;

private:
	void HandleWorldInitialized(UWorld* World, const UWorld::InitializationValues Values);
	static void ReloadMap(const UObject* WorldContext, const FString& Option);
	static bool SaveFileExists();

	FDelegateHandle WorldHandle;
	bool bShowTitle = true;
	bool bWipePending = false;
	/** ChosenClass becomes the last played one as soon as the next world begins. */
	bool bClassPending = false;
	FName ChosenClass;
};
