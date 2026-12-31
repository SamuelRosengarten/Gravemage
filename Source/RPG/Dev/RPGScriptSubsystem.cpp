#include "Dev/RPGScriptSubsystem.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Dev/RPGAutoplay.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/RPGProgressionComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "RPG.h"
#include "World/RPGZoneGenerator.h"

#if !UE_BUILD_SHIPPING

namespace RPGDev
{
	APawn* FindPlayer(const UWorld* World)
	{
		const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		return PC ? PC->GetPawn() : nullptr;
	}

	void MovePlayer(APawn* Player, const FVector2D& Point)
	{
		Player->SetActorLocation(FVector(Point.X, Point.Y, Player->GetActorLocation().Z), false, nullptr, ETeleportType::TeleportPhysics);
	}

	FAutoConsoleCommandWithWorldAndArgs GodCommand(TEXT("rpg.God"), TEXT("Makes the player invulnerable"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGHealthComponent* Health = URPGHealthComponent::Find(FindPlayer(World)))
			{
				// Resisting everything instead of SetInvulnerable, which every dash resets.
				for (const ERPGElement Element : { ERPGElement::Arcane, ERPGElement::Fire, ERPGElement::Frost, ERPGElement::Lightning,
					ERPGElement::Nature, ERPGElement::Void, ERPGElement::Physical })
				{
					Health->Resistances.Add(Element, 1.f);
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs TeleportCommand(TEXT("rpg.Teleport"), TEXT("rpg.Teleport <X> <Y>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APawn* Player = FindPlayer(World);
			if (Player && Args.Num() == 2)
			{
				MovePlayer(Player, FVector2D(FCString::Atod(*Args[0]), FCString::Atod(*Args[1])));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs BossCommand(TEXT("rpg.GotoBoss"), TEXT("Moves the player in front of the zone's boss"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APawn* Player = FindPlayer(World);
			const AActor* Boss = nullptr;
			float Largest = 0.f;
			for (TActorIterator<APawn> It(World); It; ++It)
			{
				const URPGHealthComponent* Health = URPGHealthComponent::Find(*It);
				if (Health && Health->Team == ERPGTeam::Enemy && Health->GetMaxHealth() > Largest)
				{
					Largest = Health->GetMaxHealth();
					Boss = *It;
				}
			}
			if (Player && Boss)
			{
				MovePlayer(Player, FVector2D(Boss->GetActorLocation()) - FVector2D(800.0, 0.0));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs PortalCommand(TEXT("rpg.GotoPortal"), TEXT("Moves the player just in front of the open portal"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APawn* Player = FindPlayer(World);
			for (TActorIterator<ARPGZoneGenerator> It(World); Player && It; ++It)
			{
				if (It->IsPortalOpen())
				{
					MovePlayer(Player, FVector2D(It->GetPortalLocation()) - FVector2D(450.0, 0.0));
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs SkipCommand(TEXT("rpg.SkipToBoss"), TEXT("Ends the waves of a composed area and raises its boss"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ARPGZoneGenerator> It(World); It; ++It)
			{
				if (URPGEncounterComponent* Encounter = It->GetEncounter())
				{
					Encounter->SkipToBoss();
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs SpawnCommand(TEXT("rpg.Spawn"), TEXT("rpg.Spawn <EnemyId> [Count] [Distance]"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World);
			if (!Player || !Events || !Events->SpawnEnemy.IsBound() || Args.IsEmpty())
			{
				return;
			}
			const int32 Count = Args.IsValidIndex(1) ? FMath::Clamp(FCString::Atoi(*Args[1]), 1, 50) : 1;
			const double Distance = Args.IsValidIndex(2) ? FCString::Atod(*Args[2]) : 500.0;
			for (int32 Index = 0; Index < Count; ++Index)
			{
				const FVector Offset = FRotator(0.0, 360.0 * Index / Count, 0.0).RotateVector(FVector(Distance, 0.0, 0.0));
				const FVector Point = Player->GetActorLocation() + Offset;
				Events->SpawnEnemy.Execute(FName(*Args[0]), FTransform(FVector(Point.X, Point.Y, 0.0)));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs KillCommand(TEXT("rpg.Kill"), TEXT("rpg.Kill <Player|Enemies>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const bool bPlayer = Args.Num() == 1 && Args[0] == TEXT("Player");
			FRPGDamageInfo Info;
			Info.Amount = 1000000.f;
			Info.SourceId = TEXT("Console");
			Info.SourceTeam = bPlayer ? ERPGTeam::Enemy : ERPGTeam::Player;
			Info.Instigator = FindPlayer(World);
			// Collected first, because a death can spawn or destroy pawns.
			TArray<URPGHealthComponent*> Victims;
			for (TActorIterator<APawn> It(World); It; ++It)
			{
				URPGHealthComponent* Health = URPGHealthComponent::Find(*It);
				if (Health && Health->Team == (bPlayer ? ERPGTeam::Player : ERPGTeam::Enemy))
				{
					Victims.Add(Health);
				}
			}
			for (URPGHealthComponent* Health : Victims)
			{
				if (IsValid(Health))
				{
					Health->ApplyDamage(Info);
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs XPCommand(TEXT("rpg.XP"), TEXT("rpg.XP <Amount>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			URPGProgressionComponent* Progression = Player ? Player->FindComponentByClass<URPGProgressionComponent>() : nullptr;
			if (Progression && Args.Num() == 1)
			{
				Progression->AddXP(FCString::Atoi(*Args[0]));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs AutoplayCommand(TEXT("rpg.Autoplay"),
		TEXT("rpg.Autoplay <0|1> [weak|average|strong] [quit]. A bot plays with the normal keys and logs every wave. quit: closes the game after the ending"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGScriptSubsystem* Script = World ? World->GetSubsystem<URPGScriptSubsystem>() : nullptr;
			if (!Script)
			{
				return;
			}
			FString Skill = TEXT("average");
			bool bQuit = false;
			for (int32 Index = 1; Index < Args.Num(); ++Index)
			{
				if (Args[Index] == TEXT("quit"))
				{
					bQuit = true;
				}
				else
				{
					Skill = Args[Index];
				}
			}
			Script->SetAutoplay(Args.IsEmpty() || Args[0] != TEXT("0"), Skill, bQuit);
		}));

	/** When the first step was played. A reload of the map goes on from here instead of starting the script again. */
	double ScriptStart = 0.0;

	/** The slots of URPGSaveGame. */
	void DeleteTestSave()
	{
		FString Suffix;
		if (!FParse::Value(FCommandLine::Get(), TEXT("-saveddirsuffix="), Suffix) || Suffix.IsEmpty())
		{
			UE_LOG(LogRPG, Warning, TEXT("Script: 'fresh' was ignored, because without -saveddirsuffix it would delete a real save"));
			return;
		}
		for (const TCHAR* Slot : { TEXT("RPG_Main"), TEXT("RPG_Backup") })
		{
			UGameplayStatics::DeleteGameInSlot(Slot, 0);
		}
		UE_LOG(LogRPG, Display, TEXT("Script: starting with a new character"));
	}
}

#endif

bool URPGScriptSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game;
}

TStatId URPGScriptSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(URPGScriptSubsystem, STATGROUP_Tickables);
}

void URPGScriptSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

#if !UE_BUILD_SHIPPING
	FString Path;
	TArray<FString> Lines;
	if (!FParse::Value(FCommandLine::Get(), TEXT("RPGScript="), Path) || !FFileHelper::LoadFileToStringArray(Lines, *Path))
	{
		return;
	}
	for (const FString& Line : Lines)
	{
		FString Time, Command;
		if (!Line.StartsWith(TEXT("#")) && Line.TrimStartAndEnd().Split(TEXT(" "), &Time, &Command))
		{
			if (RPGDev::ScriptStart > 0.0 && (Command == TEXT("fresh") || FPlatformTime::Seconds() - RPGDev::ScriptStart >= FCString::Atod(*Time)))
			{
				continue;
			}
			if (Command == TEXT("fresh"))
			{
				// Now, because the player's level is loaded together with the pawn.
				RPGDev::DeleteTestSave();
				continue;
			}
			Steps.Add({ FCString::Atod(*Time), Command });
		}
	}
	StartTime = RPGDev::ScriptStart;
	Steps.StableSort([](const FStep& A, const FStep& B) { return A.Time < B.Time; });
	UE_LOG(LogRPG, Display, TEXT("Playing %d script steps from %s"), Steps.Num(), *Path);
#endif
}

void URPGScriptSubsystem::Deinitialize()
{
	Autoplay.Reset();
	Super::Deinitialize();
}

void URPGScriptSubsystem::SetAutoplay(bool bOn, const FString& SkillName, bool bQuitAtEnd)
{
#if !UE_BUILD_SHIPPING
	Autoplay.Reset();
	if (bOn)
	{
		Autoplay = MakeShared<FRPGAutoplay>(*GetWorld(), SkillName, bQuitAtEnd);
		Autoplay->Start();
	}
	else
	{
		UE_LOG(LogRPG, Display, TEXT("Autoplay: off"));
	}
#endif
}

void URPGScriptSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

#if !UE_BUILD_SHIPPING
	if (Autoplay && !GetWorld()->IsPaused())
	{
		// Held here as well, in case the bot switches itself off.
		const TSharedPtr<FRPGAutoplay> Bot = Autoplay;
		Bot->Tick(DeltaTime);
	}
#endif
	PlaySteps();
}

void URPGScriptSubsystem::PlaySteps()
{
	if (!Steps.IsValidIndex(NextStep) || !GEngine)
	{
		return;
	}
	const double Now = FPlatformTime::Seconds();
	if (StartTime == 0.0)
	{
		StartTime = Now;
#if !UE_BUILD_SHIPPING
		RPGDev::ScriptStart = Now;
#endif
	}
	while (Steps.IsValidIndex(NextStep) && Now - StartTime >= Steps[NextStep].Time)
	{
		const FString Command = Steps[NextStep++].Command;
		UE_LOG(LogRPG, Display, TEXT("Script: %s"), *Command);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			PC->ConsoleCommand(Command);
		}
	}
}
