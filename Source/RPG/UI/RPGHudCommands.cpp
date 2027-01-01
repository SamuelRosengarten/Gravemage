#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "UI/RPGHUD.h"

#if !UE_BUILD_SHIPPING

/** Puts the player's block into any state, for Tools/Test/hud.txt and bars.txt. */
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

	FAutoConsoleCommandWithWorldAndArgs FlasksCommand(TEXT("rpg.Flasks"), TEXT("rpg.Flasks <Health> <Resource>. The player carries exactly so many small potions and no others"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APawn* Pawn = GetPlayerPawn(World);
			URPGInventoryComponent* Inventory = Pawn ? Pawn->FindComponentByClass<URPGInventoryComponent>() : nullptr;
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			if (!Inventory || !Data)
			{
				return;
			}
			for (int32 Index = 0; Index < Inventory->GetSlots().Num(); ++Index)
			{
				const FRPGItemStack& Stack = Inventory->GetSlots()[Index];
				const FRPGItemRow* Row = Stack.IsEmpty() ? nullptr : Data->FindItem(Stack.ItemId);
				if (Row && Row->Type == ERPGItemType::Potion)
				{
					Inventory->SellSlot(Index, true);
				}
			}
			static const FName Potions[] = { TEXT("HealthPotionSmall"), TEXT("ManaPotionSmall") };
			for (int32 Index = 0; Index < 2; ++Index)
			{
				const int32 Count = Args.IsValidIndex(Index) ? FCString::Atoi(*Args[Index]) : 0;
				if (Count > 0)
				{
					Inventory->AddItem(Potions[Index], Count);
				}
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
