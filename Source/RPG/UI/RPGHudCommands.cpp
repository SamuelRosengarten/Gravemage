#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "UI/RPGHUD.h"

#if !UE_BUILD_SHIPPING

/** Puts the player's bars into any state, for Tools/Test/hud.txt. */
namespace RPGHudCommands
{
	const APawn* GetPlayerPawn(const UWorld* World)
	{
		const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		return PC ? PC->GetPawn() : nullptr;
	}

	/** The first argument as a fraction of 1. */
	float ReadPercent(const TArray<FString>& Args)
	{
		return Args.Num() > 0 ? FMath::Clamp(FCString::Atof(*Args[0]) / 100.f, 0.f, 1.f) : 1.f;
	}

	FAutoConsoleCommandWithWorldAndArgs HealthCommand(TEXT("rpg.Health"),
		TEXT("rpg.Health <1-100>. Hurts or heals the player to this percentage. Does not hurt after rpg.God"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGHealthComponent* Health = URPGHealthComponent::Find(GetPlayerPawn(World));
			if (!Health)
			{
				return;
			}
			const float Target = FMath::Max(1.f, Health->GetMaxHealth() * ReadPercent(Args));
			if (Target >= Health->GetHealth())
			{
				Health->Heal(Target - Health->GetHealth());
				return;
			}
			// One real hit, so that everything that listens to damage reacts. Armor and the shield would take their part of it.
			FRPGDamageInfo Info;
			Info.Amount = (Health->GetHealth() - Target + Health->GetShield()) * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
			Info.SourceTeam = ERPGTeam::Enemy;
			Info.SourceId = TEXT("Console");
			Health->ApplyDamage(Info);
		}));

	FAutoConsoleCommandWithWorldAndArgs ManaCommand(TEXT("rpg.Mana"), TEXT("rpg.Mana <0-100>. Sets the player's mana to this percentage"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetPlayerPawn(World)))
			{
				const float Change = Stats->GetMaxMana() * ReadPercent(Args) - Stats->GetMana();
				if (Change > 0.f)
				{
					Stats->RestoreMana(Change);
				}
				else if (Change < 0.f)
				{
					Stats->TrySpendMana(-Change);
				}
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs ShieldCommand(TEXT("rpg.Shield"), TEXT("rpg.Shield <Amount>. 0 takes it away"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetPlayerPawn(World)))
			{
				Health->ClearShield();
				Health->SetShield(Args.Num() > 0 ? FMath::Max(0.f, FCString::Atof(*Args[0])) : 50.f);
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs LevelUpCommand(TEXT("rpg.ShowLevelUp"),
		TEXT("Celebrates the current level once more, from level 2 on. Also works at the highest level, where rpg.XP does nothing"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			if (ARPGHUD* Hud = PC ? Cast<ARPGHUD>(PC->GetHUD()) : nullptr)
			{
				Hud->ReplayLevelUp();
			}
		}));
}

#endif
