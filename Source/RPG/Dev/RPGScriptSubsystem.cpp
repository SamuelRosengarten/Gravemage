#include "Dev/RPGScriptSubsystem.h"

#include "Containers/Ticker.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGZoomComponent.h"
#include "Dev/RPGAutoplay.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Loot/RPGProgressionComponent.h"
#include "Loot/RPGSaveGame.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Player/RPGClassComponent.h"
#include "RPG.h"
#include "World/RPGNightDirector.h"
#include "World/RPGOpenWorldComponent.h"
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
		Player->SetActorLocation(RPGTerrain::Stand(*Player, Point), false, nullptr, ETeleportType::TeleportPhysics);
	}

	URPGOpenWorldComponent* FindOpenWorld(UWorld* World)
	{
		for (TActorIterator<ARPGZoneGenerator> It(World); It; ++It)
		{
			return It->GetOpenWorld();
		}
		return nullptr;
	}

	/** The way that rpg.Walk still has to go. */
	TArray<FVector2D> WalkRoad;
	/** Nearer to the next corner than ever, when that was, and when a step to the side ends. */
	double WalkBest = 0.0;
	double WalkBestAt = 0.0;
	double WalkAsideUntil = 0.0;
	int32 WalkTries = 0;

	void StartWalk(UWorld* World)
	{
		WalkBest = UE_DOUBLE_BIG_NUMBER;
		WalkBestAt = World->GetTimeSeconds();
		WalkAsideUntil = 0.0;
		WalkTries = 0;
	}

	/** Straight from corner to corner, without the thinking of the bot, which would spoil the frame times. */
	void WalkOn(UWorld* World)
	{
		APawn* Player = WalkRoad.Num() > 0 ? FindPlayer(World) : nullptr;
		if (!Player)
		{
			return;
		}
		const FVector2D Way = WalkRoad[0] - FVector2D(Player->GetActorLocation());
		if (Way.Size() < 90.0)
		{
			WalkRoad.RemoveAt(0);
			StartWalk(World);
			UE_CLOG(WalkRoad.IsEmpty(), LogRPG, Display, TEXT("Walk: arrived at %s"), *Player->GetActorLocation().ToCompactString());
			return;
		}
		const double Now = World->GetTimeSeconds();
		if (Way.Size() < WalkBest - 20.0)
		{
			WalkBest = Way.Size();
			WalkBestAt = Now;
		}
		else if (Now > WalkAsideUntil && Now - WalkBestAt > 0.8)
		{
			// Around a trunk: to the left, to the right, and each time a little longer
			++WalkTries;
			WalkBestAt = Now;
			WalkBest = UE_DOUBLE_BIG_NUMBER;
			WalkAsideUntil = Now + 0.3 * WalkTries;
			if (WalkTries == 7)
			{
				UE_LOG(LogRPG, Warning, TEXT("Walk: stuck at %s on the way to %s"), *Player->GetActorLocation().ToCompactString(), *WalkRoad[0].ToString());
				MovePlayer(Player, WalkRoad[0]);
				return;
			}
		}
		const FVector2D Ahead = Way.GetSafeNormal();
		const double Side = WalkTries % 2 == 0 ? 1.0 : -1.0;
		const FVector2D Step = Now < WalkAsideUntil ? (FVector2D(-Ahead.Y, Ahead.X) * Side + Ahead * 0.2).GetSafeNormal() : Ahead;
		Player->AddMovementInput(FVector(Step, 0.0));
	}

	FAutoConsoleCommandWithWorldAndArgs WalkPathCommand(TEXT("rpg.WalkPath"), TEXT("rpg.WalkPath <X> <Y> <X> <Y> ... walks from corner to corner, without fighting. See Tools/Test/land.py"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			UE_CLOG(!WalkRoad.IsEmpty(), LogRPG, Warning, TEXT("Walk: %d corners were still left"), WalkRoad.Num());
			WalkRoad.Reset();
			for (int32 Index = 0; Index + 1 < Args.Num(); Index += 2)
			{
				WalkRoad.Emplace(FCString::Atod(*Args[Index]), FCString::Atod(*Args[Index + 1]));
			}
			StartWalk(World);
			UE_LOG(LogRPG, Display, TEXT("Walk: %d corners"), WalkRoad.Num());
		}));

	FAutoConsoleCommandWithWorldAndArgs WalkCommand(TEXT("rpg.Walk"), TEXT("rpg.Walk <X> <Y>. In an open world: walks there by road, without fighting"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			const URPGOpenWorldComponent* Places = FindOpenWorld(World);
			WalkRoad.Reset();
			if (Player && Places && Args.Num() == 2)
			{
				WalkRoad = Places->FindRoad(FVector2D(Player->GetActorLocation()), FVector2D(FCString::Atod(*Args[0]), FCString::Atod(*Args[1])));
				StartWalk(World);
				UE_LOG(LogRPG, Display, TEXT("Walk: %d corners"), WalkRoad.Num());
			}
		}));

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
				const FVector2D Point(FCString::Atod(*Args[0]), FCString::Atod(*Args[1]));
				if (URPGOpenWorldComponent* Places = FindOpenWorld(World))
				{
					Places->LoadAround(Point);
				}
				MovePlayer(Player, Point);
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

	/** Real times between two ticks, for rpg.Frames. */
	struct FFrames
	{
		TArray<float> Milliseconds;
		double Last = 0.0;
		float Worst = 0.f;
		FVector WorstPlace = FVector::ZeroVector;
		bool bOn = false;
	};
	FFrames Frames;

	void MeasureFrame(const UWorld* World)
	{
		const double Now = FPlatformTime::Seconds();
		if (Frames.bOn && Frames.Last > 0.0)
		{
			const float Taken = static_cast<float>((Now - Frames.Last) * 1000.0);
			Frames.Milliseconds.Add(Taken);
			if (const APawn* Player = Taken > Frames.Worst ? FindPlayer(World) : nullptr)
			{
				Frames.Worst = Taken;
				Frames.WorstPlace = Player->GetActorLocation();
			}
		}
		Frames.Last = Now;
	}

	FAutoConsoleCommandWithWorldAndArgs FramesCommand(TEXT("rpg.Frames"), TEXT("rpg.Frames <1|0>. Measures every frame between the two and logs the slow ones"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGOpenWorldComponent* Places = FindOpenWorld(World);
			const double Slice = Places ? Places->TakeWorstSlice() * 1000.0 : 0.0;
			if (Args.Num() == 1 && Args[0] != TEXT("0"))
			{
				Frames = FFrames();
				Frames.bOn = true;
				return;
			}
			TArray<float>& Times = Frames.Milliseconds;
			if (Times.Num() > 0)
			{
				Times.Sort();
				const float Median = Times[Times.Num() / 2];
				int32 Hitches = 0;
				for (const float Time : Times)
				{
					Hitches += Time > Median + 8.f ? 1 : 0;
				}
				UE_LOG(LogRPG, Display, TEXT("Frames: %d, median %.1f ms, 99 of 100 below %.1f ms, worst %.1f ms at X %.0f Y %.0f, %d more than 8 ms over the median. Places took %.1f ms at most"),
					Times.Num(), Median, Times[FMath::Min(Times.Num() - 1, Times.Num() * 99 / 100)], Times.Last(), Frames.WorstPlace.X, Frames.WorstPlace.Y, Hitches, Slice);
			}
			Frames = FFrames();
		}));

	FAutoConsoleCommandWithWorldAndArgs SeedCommand(TEXT("rpg.Seed"), TEXT("rpg.Seed <Number>. Draws the open world anew from this seed"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (Args.Num() == 1)
			{
				URPGNightDirector::SetSessionSeed(FCString::Atoi(*Args[0]));
				for (TActorIterator<ARPGZoneGenerator> It(World); It; ++It)
				{
					if (It->GetOpenWorld())
					{
						It->LoadZone(FName(It->GetZoneId()));
						return;
					}
				}
			}
			UE_LOG(LogRPG, Display, TEXT("Night: the seed is %d"), URPGNightDirector::GetSessionSeed());
		}));

	FAutoConsoleCommandWithWorldAndArgs EventCommand(TEXT("rpg.Event"), TEXT("rpg.Event <Id>. Lets an event of Events.json happen now"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ARPGZoneGenerator> It(World); It && Args.Num() == 1; ++It)
			{
				URPGNightDirector* Director = It->GetDirector();
				UE_LOG(LogRPG, Display, TEXT("Night: %s %s"), *Args[0], Director && Director->Force(FName(*Args[0])) ? TEXT("happens") : TEXT("cannot happen here"));
				return;
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs GotoEventCommand(TEXT("rpg.GotoEvent"), TEXT("Moves the player to the event that is running"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APawn* Player = FindPlayer(World);
			const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World);
			if (Player && Events && Events->NightEvent.IsSet() && !Events->NightEvent->bEverywhere)
			{
				if (URPGOpenWorldComponent* Places = FindOpenWorld(World))
				{
					Places->LoadAround(Events->NightEvent->At);
				}
				MovePlayer(Player, Events->NightEvent->At - FVector2D(150.0, 0.0));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs SkipCommand(TEXT("rpg.SkipToBoss"), TEXT("Ends the fights of a composed area and raises its boss. On a path the player moves there"),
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

	FAutoConsoleCommandWithWorldAndArgs TravelCommand(TEXT("rpg.Travel"), TEXT("rpg.Travel [Id]. Travels to an area or a watchfire like the map does, and logs what is cleared and open"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			IRPGWorldProgress* Progress = nullptr;
			if (Player && Data)
			{
				for (UActorComponent* Component : Player->GetComponents())
				{
					Progress = Progress ? Progress : Cast<IRPGWorldProgress>(Component);
				}
			}
			if (!Progress)
			{
				return;
			}
			for (const FName ZoneId : Data->GetZoneIds())
			{
				if (Data->HasStage(ZoneId))
				{
					UE_LOG(LogRPG, Display, TEXT("World: %s%s%s%s"), *ZoneId.ToString(), Progress->IsZoneOpen(ZoneId) ? TEXT(", open") : TEXT(", closed"),
						Progress->IsZoneCleared(ZoneId) ? TEXT(", cleared") : TEXT(""), Progress->GetCurrentZone() == ZoneId ? TEXT(", here") : TEXT(""));
				}
			}
			UE_LOG(LogRPG, Display, TEXT("World: travel is %s"), Progress->CanTravel() ? TEXT("possible") : TEXT("not possible now"));
			if (Args.Num() == 1)
			{
				UE_LOG(LogRPG, Display, TEXT("World: travel to %s %s"), *Args[0], Progress->TravelToFire(FName(*Args[0])) || Progress->TravelTo(FName(*Args[0])) ? TEXT("begins") : TEXT("refused"));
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

	FAutoConsoleCommandWithWorldAndArgs ZoomCommand(TEXT("rpg.Zoom"), TEXT("rpg.Zoom <0.75 to 1.8>, 1.35 is the usual view"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			URPGZoomComponent* Zoom = Player ? Player->FindComponentByClass<URPGZoomComponent>() : nullptr;
			if (Zoom && Args.Num() == 1)
			{
				Zoom->SetZoom(FCString::Atof(*Args[0]), false);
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

	FAutoConsoleCommandWithWorldAndArgs KeyCommand(TEXT("rpg.Key"), TEXT("rpg.Key <Key> [Seconds]. Presses a key or a mouse button the way a key is pressed, so that menus and the game hear it. Seconds: held that long"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const FKey Key(Args.Num() > 0 ? FName(*Args[0]) : NAME_None);
			if (Key.IsValid() && FSlateApplication::IsInitialized())
			{
				const FKeyEvent Event(Key, FModifierKeysState(), static_cast<int32>(0), false, 0u, 0u);
				FSlateApplication::Get().ProcessKeyDownEvent(Event);
				const float Hold = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 0.f;
				if (Hold > 0.f)
				{
					// The core ticker, because the game may be paused.
					FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateLambda([Event](float)
					{
						FSlateApplication::Get().ProcessKeyUpEvent(Event);
						return false;
					}), Hold);
				}
				else
				{
					FSlateApplication::Get().ProcessKeyUpEvent(Event);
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
		TEXT("rpg.Autoplay <0|1> [weak|average|strong] [quit] [journey]. A bot plays with the normal keys and logs every wave. quit: closes the game after the ending. journey: goes on in the next area"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGScriptSubsystem* Script = World ? World->GetSubsystem<URPGScriptSubsystem>() : nullptr;
			if (!Script)
			{
				return;
			}
			FString Skill = TEXT("average");
			bool bQuit = false;
			bool bJourney = false;
			for (int32 Index = 1; Index < Args.Num(); ++Index)
			{
				if (Args[Index] == TEXT("quit"))
				{
					bQuit = true;
				}
				else if (Args[Index] == TEXT("journey"))
				{
					bJourney = true;
				}
				else
				{
					Skill = Args[Index];
				}
			}
			Script->SetAutoplay(Args.IsEmpty() || Args[0] != TEXT("0"), Skill, bQuit, bJourney);
		}));

	FAutoConsoleCommandWithWorldAndArgs ClassCommand(TEXT("rpg.Class"), TEXT("rpg.Class [Id]. Saves the character and goes on as another class, sealed or not. Alone it lists them"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			URPGProgressionComponent* Progression = Player ? Player->FindComponentByClass<URPGProgressionComponent>() : nullptr;
			if (!Data || !Progression)
			{
				return;
			}
			const FRPGClassRow* Wanted = Args.Num() == 1 ? Data->FindClass(FName(*Args[0])) : nullptr;
			if (Wanted && Wanted->StartWeapons.Num() > 0)
			{
				Progression->SwitchClass(Wanted->Id);
				UE_LOG(LogRPG, Display, TEXT("Class: %s, level %d"), *Wanted->DisplayName, Progression->GetProgress().Level);
				return;
			}
			for (const FName& Id : Data->GetClassIds())
			{
				const FRPGClassRow* Row = Data->FindClass(Id);
				UE_LOG(LogRPG, Display, TEXT("Class: %s%s%s"), *Id.ToString(), Row->bPlayable ? TEXT("") : TEXT(", sealed"),
					URPGSaveGame::Exists(Id) ? TEXT(", has a character") : TEXT(""));
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs UpgradeCommand(TEXT("rpg.Upgrade"), TEXT("rpg.Upgrade <Id|all|reset>. Buys one, gives the whole tree for free, or gives every point back"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Player = FindPlayer(World);
			URPGClassComponent* Class = Player ? Player->FindComponentByClass<URPGClassComponent>() : nullptr;
			if (!Class)
			{
				return;
			}
			if (Args.Num() == 1 && Args[0] == TEXT("all"))
			{
				Class->BuyEverything();
			}
			else if (Args.Num() == 1 && Args[0] == TEXT("reset"))
			{
				Class->ResetUpgrades();
			}
			else if (Args.Num() == 1 && !Class->BuyUpgrade(FName(*Args[0])))
			{
				UE_LOG(LogRPG, Display, TEXT("Upgrade: %s cannot be bought now"), *Args[0]);
			}
			UE_LOG(LogRPG, Display, TEXT("Upgrade: %d owned, %d points left"), Class->GetOwnedUpgrades().Num(), Class->GetUpgradePoints());
		}));

	/** When the first step was played. A reload of the map goes on from here instead of starting the script again. */
	double ScriptStart = 0.0;

	/** Only with -saveddirsuffix, which run.ps1 sets. Otherwise these are the saves that someone plays with. */
	bool HasOwnSaves()
	{
		FString Suffix;
		return FParse::Value(FCommandLine::Get(), TEXT("-saveddirsuffix="), Suffix) && !Suffix.IsEmpty();
	}

	void DeleteTestSaves(const UObject* WorldContext)
	{
		if (!HasOwnSaves())
		{
			UE_LOG(LogRPG, Warning, TEXT("Script: 'fresh' was ignored, because without -saveddirsuffix it would delete a real save"));
			return;
		}
		if (const URPGDataSubsystem* Data = URPGDataSubsystem::Get(WorldContext))
		{
			for (const FName& ClassId : Data->GetClassIds())
			{
				URPGSaveGame::DeleteFromDisk(ClassId);
			}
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
	if (RPGDev::ScriptStart == 0.0 && RPGDev::HasOwnSaves())
	{
		// Scripts begin as the Mage, whatever the last one played. They change it with rpg.Class.
		URPGSaveGame::SetLastClass(RPGClasses::GetDefaultClass());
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
				RPGDev::DeleteTestSaves(this);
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

void URPGScriptSubsystem::SetAutoplay(bool bOn, const FString& SkillName, bool bQuitAtEnd, bool bJourney)
{
#if !UE_BUILD_SHIPPING
	Autoplay.Reset();
	if (bOn)
	{
		Autoplay = MakeShared<FRPGAutoplay>(*GetWorld(), SkillName, bQuitAtEnd, bJourney);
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
	RPGDev::MeasureFrame(GetWorld());
	RPGDev::WalkOn(GetWorld());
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
		// A key that is pressed stays down for a few frames, even when a picture held up the game in between.
		static uint64 KeyDownAt = 0;
		if (Steps[NextStep].Command.StartsWith(TEXT("Input.-key")) && GFrameCounter < KeyDownAt + 3)
		{
			break;
		}
		KeyDownAt = Steps[NextStep].Command.StartsWith(TEXT("Input.+key")) ? GFrameCounter : KeyDownAt;
		const FString Command = Steps[NextStep++].Command;
		UE_LOG(LogRPG, Display, TEXT("Script: %s"), *Command);
		if (APlayerController* PC = GetWorld()->GetFirstPlayerController())
		{
			PC->ConsoleCommand(Command);
		}
	}
}
