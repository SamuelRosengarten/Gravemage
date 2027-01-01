#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGScriptSubsystem.generated.h"

class FRPGAutoplay;

/**
 * Plays console commands at given game times, for automated test runs and screenshots: -RPGScript=<file>.
 * Each line is "<seconds> <command>". Keys are pressed with "Input.+key <Key> <Value>". Not in shipping builds.
 * The command "fresh" is carried out before the world starts, whatever its time: it deletes the saves of all classes, so that the
 * script plays a new character. Only together with -saveddirsuffix, which run.ps1 sets, so that nobody loses the save they play with.
 */
UCLASS()
class RPG_API URPGScriptSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	/** Photo mode pauses the game, and the script has to go on. */
	virtual bool IsTickableWhenPaused() const override { return true; }

	/** Lets the play-test bot take over, or gives the keys back. SkillName is weak, average or strong. */
	void SetAutoplay(bool bOn, const FString& SkillName, bool bQuitAtEnd, bool bJourney);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	struct FStep
	{
		double Time = 0.0;
		FString Command;
	};

	void PlaySteps();

	/** Shared, because only shared pointers may point to a class that this header does not know. */
	TSharedPtr<FRPGAutoplay> Autoplay;

	TArray<FStep> Steps;
	int32 NextStep = 0;
	/** Real time, because hit-stop and photo mode change game time. */
	double StartTime = 0.0;
};
