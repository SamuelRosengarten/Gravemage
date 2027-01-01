#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Magic/RPGSpellCombat.h"
#include "Magic/RPGWandBeltComponent.h"
#include "Oaths/RPGOathComponent.h"
#include "RPG.h"

namespace RPGCraftingDev
{
	APawn* GetPlayerPawn(const UWorld* World)
	{
		const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
		return PC ? PC->GetPawn() : nullptr;
	}

	URPGInventoryComponent* GetInventory(const UWorld* World)
	{
		const APawn* Player = GetPlayerPawn(World);
		return Player ? Player->FindComponentByClass<URPGInventoryComponent>() : nullptr;
	}

	URPGOathComponent* GetOaths(const UWorld* World)
	{
		const APawn* Player = GetPlayerPawn(World);
		return Player ? Player->FindComponentByClass<URPGOathComponent>() : nullptr;
	}

	/** In a fight the sworn weapon stays on its key. Scripts do not wait for the end of it. */
	void StopFight(const UWorld* World)
	{
		if (URPGOathComponent* Oaths = GetOaths(World))
		{
			Oaths->EndFight(false);
		}
	}

	/** Changes the sworn weapon and logs what it has become. */
	void EditSworn(const UWorld* World, TFunctionRef<void(const URPGDataSubsystem&, FRPGItemRow&)> Edit)
	{
		URPGInventoryComponent* Inventory = GetInventory(World);
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
		const FRPGItemRow* Sworn = Inventory ? Inventory->GetSwornWeapon() : nullptr;
		if (Data && Sworn)
		{
			Inventory->EditWand(Sworn->Id, [Data, &Edit](FRPGItemRow& Row) { Edit(*Data, Row); });
		}
	}

	FString JoinIds(const TArray<FName>& Ids)
	{
		return FString::JoinBy(Ids, TEXT(" "), [](const FName& Id) { return Id.ToString(); });
	}

	void LogOath(const UWorld* World)
	{
		const URPGInventoryComponent* Inventory = GetInventory(World);
		const URPGOathComponent* Oaths = GetOaths(World);
		const FRPGItemRow* Sworn = Inventory ? Inventory->GetSwornWeapon() : nullptr;
		if (!Oaths || !Sworn)
		{
			return;
		}
		const FRPGOathView View = Oaths->GetOath();
		const FRPGWandProps& Wand = Sworn->Wand;
		UE_LOG(LogRPG, Display, TEXT("Oath: %s | %s, %s | fervour %d and %d%%, danger %d%% | kept %d, broken %d of %d | %s"), *Sworn->DisplayName, *View.OathId.ToString(),
			*StaticEnum<ERPGOathState>()->GetNameStringByValue(static_cast<int64>(View.State)), View.Fervour, FMath::RoundToInt(View.FervourProgress * 100.f),
			FMath::RoundToInt(View.Danger * 100.f), View.KeptFights, View.BrokenFights, View.FightsNeeded, Oaths->IsInFight() ? TEXT("in a fight") : TEXT("no fight"));
		UE_LOG(LogRPG, Display, TEXT("Oath: generation %d%s | honours [%s] redeemed [%s] shames [%s] | asleep [%s] [%s]"), Wand.Generation, Wand.bProven ? TEXT(", proven") : TEXT(""),
			*JoinIds(Wand.Honours), *JoinIds(Wand.Redeemed), *JoinIds(Wand.Shames), *JoinIds(Wand.SleepingHonours), *JoinIds(Wand.SleepingAttacks));
	}

	/** Full mana and no cooldowns, so that a script can fire at once. */
	void MakeReady(const UWorld* World)
	{
		const APawn* Player = GetPlayerPawn(World);
		if (URPGStatsComponent* Stats = URPGStatsComponent::Find(Player))
		{
			Stats->RestoreMana(Stats->GetMaxMana());
		}
		if (URPGWandBeltComponent* Belt = Player ? Player->FindComponentByClass<URPGWandBeltComponent>() : nullptr)
		{
			Belt->ResetCooldowns();
		}
	}

	/** Slots are counted from 1 on the console. */
	int32 ParseSlot(const TArray<FString>& Args, int32 Index)
	{
		return Args.IsValidIndex(Index) ? FCString::Atoi(*Args[Index]) - 1 : INDEX_NONE;
	}

	/** Gives a freshly rolled wand of this base and returns its id. */
	FName GiveBase(URPGInventoryComponent& Inventory, const URPGDataSubsystem& Data, const FString& BaseId)
	{
		const FRPGItemRow* Row = Data.FindItem(FName(*BaseId));
		if (!Row || !RPGWandCraft::IsWand(*Row))
		{
			UE_LOG(LogRPG, Warning, TEXT("'%s' is not a wand in Items.json"), *BaseId);
			return FName();
		}
		const TArray<FName> Before = Inventory.GetWands();
		Inventory.AddItem(Row->Id, 1);
		for (const FName& Id : Inventory.GetWands())
		{
			if (!Before.Contains(Id))
			{
				return Id;
			}
		}
		UE_LOG(LogRPG, Warning, TEXT("No room for %s"), *BaseId);
		return FName();
	}

	void LogWand(const URPGDataSubsystem& Data, FName WandId)
	{
		const FRPGItemRow* Wand = Data.FindItem(WandId);
		const FRPGSpellRow* Attack = Wand ? Data.FindSpell(Wand->Wand.SpellId) : nullptr;
		if (Attack)
		{
			const RPGWandCraft::FAttackNumbers Numbers = RPGWandCraft::GetNumbers(*Wand, *Attack);
			UE_LOG(LogRPG, Display, TEXT("%s | %s | damage %d, mana %d, cooldown %.1f | %s"), *Wand->DisplayName, *Attack->DisplayName,
				FMath::RoundToInt(Numbers.Damage), FMath::RoundToInt(Numbers.Mana), Numbers.Cooldown, *Attack->Description);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs GiveWandCommand(TEXT("rpg.GiveWand"), TEXT("rpg.GiveWand <ItemId> [Slot 1-6]. Also refills mana and clears cooldowns"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			if (!Inventory || !Data || Args.IsEmpty())
			{
				return;
			}
			StopFight(World);
			const FName WandId = GiveBase(*Inventory, *Data, Args[0]);
			if (!WandId.IsNone() && Args.IsValidIndex(1))
			{
				Inventory->PlaceOnBelt(WandId, ParseSlot(Args, 1));
			}
			LogWand(*Data, WandId);
			MakeReady(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs MergeWandsCommand(TEXT("rpg.MergeWands"),
		TEXT("Merges the first two wands in the bag, or gives and merges: rpg.MergeWands <ItemId> <ItemId> [ItemId] <Slot 1-6>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			if (!Inventory || !Data)
			{
				return;
			}

			StopFight(World);
			TArray<FName> Wands;
			if (Args.Num() >= 3)
			{
				for (int32 Index = 0; Index < Args.Num() - 1; ++Index)
				{
					Wands.Add(GiveBase(*Inventory, *Data, Args[Index]));
				}
			}
			else
			{
				Wands = Inventory->GetWands();
				Wands.RemoveAll([Inventory](const FName& Id)
				{
					for (int32 SlotIndex = 0; SlotIndex < RPGWandBelt::SlotCount; ++SlotIndex)
					{
						if (Inventory->GetBeltWandId(SlotIndex) == Id)
						{
							return true;
						}
					}
					return false;
				});
				Wands.SetNum(FMath::Min(Wands.Num(), 2));
			}
			FName Merged = Wands.Num() > 1 ? Wands[0] : FName();
			for (int32 Index = 1; Index < Wands.Num() && !Merged.IsNone(); ++Index)
			{
				Merged = Inventory->MergeWands(Merged, Wands[Index]);
			}
			if (Merged.IsNone())
			{
				UE_LOG(LogRPG, Warning, TEXT("rpg.MergeWands: these cannot be merged"));
				return;
			}
			if (Args.Num() >= 3)
			{
				Inventory->PlaceOnBelt(Merged, ParseSlot(Args, Args.Num() - 1));
			}
			LogWand(*Data, Merged);
			MakeReady(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs TakeApartCommand(TEXT("rpg.TakeApart"), TEXT("rpg.TakeApart <Slot 1-6>. Splits the merged wand on this key"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			StopFight(World);
			URPGInventoryComponent* Inventory = GetInventory(World);
			const bool bDone = Inventory && Inventory->TakeApart(Inventory->GetBeltWandId(ParseSlot(Args, 0)));
			UE_LOG(LogRPG, Display, TEXT("rpg.TakeApart: %s"), bDone ? TEXT("both wands are back") : TEXT("nothing to take apart"));
		}));

	FAutoConsoleCommandWithWorldAndArgs ResetWandsCommand(TEXT("rpg.ResetWands"), TEXT("Throws all wands away and gives the two of a new game"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			StopFight(World);
			if (URPGInventoryComponent* Inventory = GetInventory(World))
			{
				Inventory->ResetWands();
				MakeReady(World);
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs CraftTableCommand(TEXT("rpg.CraftTable"),
		TEXT("rpg.CraftTable [Slot] [Slot]. Opens the crafting table with the wands of these keys on it, or closes it"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			if (!Inventory)
			{
				return;
			}
			if (Args.Num() > 0)
			{
				for (int32 Index = 0; Index < 2; ++Index)
				{
					Inventory->SetCraftSocket(Index, Inventory->GetBeltWandId(ParseSlot(Args, Index)));
				}
			}
			if (Args.IsEmpty() || !Inventory->IsCraftingOpen())
			{
				Inventory->ToggleCrafting();
			}
		}));

	// Oaths. All of them mean the sworn weapon, the one on the first key

	FAutoConsoleCommandWithWorldAndArgs OathCommand(TEXT("rpg.Oath"), TEXT("Logs the oath, the fight and the family of the sworn weapon"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World) { LogOath(World); }));

	FAutoConsoleCommandWithWorldAndArgs SwearCommand(TEXT("rpg.Swear"), TEXT("rpg.Swear <OathId|none>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			StopFight(World);
			URPGInventoryComponent* Inventory = GetInventory(World);
			const FRPGItemRow* Sworn = Inventory ? Inventory->GetSwornWeapon() : nullptr;
			if (Sworn && Args.Num() == 1 && !Inventory->SwearOath(Sworn->Id, Args[0] == TEXT("none") ? FName() : FName(*Args[0])))
			{
				UE_LOG(LogRPG, Warning, TEXT("rpg.Swear: '%s' cannot swear '%s', or has done so"), *Sworn->DisplayName, *Args[0]);
			}
			LogOath(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs OathFightsCommand(TEXT("rpg.OathFights"), TEXT("rpg.OathFights <Kept> <Broken>. Counts so many fights, and gives the honours and shames that come of them"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			EditSworn(World, [&Args](const URPGDataSubsystem& Data, FRPGItemRow& Row)
			{
				for (int32 Kind = 0; Kind < 2; ++Kind)
				{
					const int32 Number = Args.IsValidIndex(Kind) ? FMath::Clamp(FCString::Atoi(*Args[Kind]), 0, 30) : 0;
					for (int32 Index = 0; Index < Number; ++Index)
					{
						RPGWandCraft::CountFight(Data, Row, Kind == 0);
					}
				}
			});
			LogOath(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs DeedCommand(TEXT("rpg.Deed"), TEXT("rpg.Deed <honour|shame|redeemed|clear> [OathId]. Gives it at once"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const FString Kind = Args.Num() > 0 ? Args[0] : FString();
			const FName OathId = Args.Num() > 1 ? FName(*Args[1]) : FName();
			EditSworn(World, [&Kind, OathId](const URPGDataSubsystem& Data, FRPGItemRow& Row)
			{
				FRPGWandProps& Wand = Row.Wand;
				for (TArray<FName>* Ids : { &Wand.Honours, &Wand.Shames, &Wand.Redeemed })
				{
					if (Kind == TEXT("clear"))
					{
						Ids->Reset();
					}
					else
					{
						Ids->Remove(OathId);
					}
				}
				if (Kind == TEXT("honour"))
				{
					Wand.Honours.Add(OathId);
				}
				else if (Kind == TEXT("shame"))
				{
					Wand.Shames.Add(OathId);
				}
				else if (Kind == TEXT("redeemed"))
				{
					Wand.Redeemed.Add(OathId);
				}
			});
			LogOath(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs FervourCommand(TEXT("rpg.Fervour"), TEXT("rpg.Fervour <0-3>. Begins a fight and goes to this step"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGOathComponent* Oaths = GetOaths(World))
			{
				Oaths->ForceFervour(Args.Num() > 0 ? FMath::Clamp(FCString::Atoi(*Args[0]), 0, 3) : 3);
			}
			MakeReady(World);
		}));

	FAutoConsoleCommandWithWorldAndArgs BreakOathCommand(TEXT("rpg.BreakOath"), TEXT("Breaks the oath in this fight"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			if (URPGOathComponent* Oaths = GetOaths(World))
			{
				Oaths->BreakOath();
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs ForgeHeirCommand(TEXT("rpg.ForgeHeir"), TEXT("rpg.ForgeHeir <Slot> <Slot>. The weapons of these two keys have an heir"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			StopFight(World);
			URPGInventoryComponent* Inventory = GetInventory(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			if (Inventory && Data)
			{
				LogWand(*Data, Inventory->MergeWands(Inventory->GetBeltWandId(ParseSlot(Args, 0)), Inventory->GetBeltWandId(ParseSlot(Args, 1))));
				LogOath(World);
			}
		}));

	FAutoConsoleCommandWithWorldAndArgs WoundCommand(TEXT("rpg.Wound"), TEXT("rpg.Wound <Share>. The nearest enemy wounds the player down to this share of health, even through rpg.God"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			APawn* Player = GetPlayerPawn(World);
			URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
			if (!Health)
			{
				return;
			}
			const float Share = Args.Num() > 0 ? FMath::Clamp(FCString::Atof(*Args[0]), 0.05f, 1.f) : 0.9f;
			FRPGDamageInfo Info;
			Info.Amount = FMath::Max(1.f, Health->GetHealth() - Health->GetMaxHealth() * Share) * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
			Info.SourceTeam = ERPGTeam::Enemy;
			Info.SourceId = TEXT("Console");
			Info.HitLocation = Player->GetActorLocation();
			if (AActor* Attacker = RPGSpellCombat::FindNearest(World, Player->GetActorLocation(), 900.f, TArray<const AActor*>()))
			{
				Info.Instigator = Attacker;
				Info.Knockback = (Player->GetActorLocation() - Attacker->GetActorLocation()).GetSafeNormal2D() * 500.0;
			}
			const TMap<ERPGElement, float> Resistances = Health->Resistances;
			const bool bProtected = Health->IsInvulnerable();
			Health->Resistances.Reset();
			Health->SetInvulnerable(false);
			Health->ApplyDamage(Info);
			Health->SetInvulnerable(bProtected);
			Health->Resistances = Resistances;
		}));

	FAutoConsoleCommandWithWorldAndArgs AnvilCommand(TEXT("rpg.Anvil"), TEXT("rpg.Anvil <oath|heir|family> [Slot] [Slot]. Opens this page of the anvil, with the weapons of these keys on it"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			if (!Inventory || Args.IsEmpty())
			{
				return;
			}
			StopFight(World);
			Inventory->SetAnvilPage(Args[0] == TEXT("heir") ? 1 : Args[0] == TEXT("family") ? 2 : 0);
			for (int32 Index = 0; Index < 2 && Args.Num() > 1; ++Index)
			{
				Inventory->SetCraftSocket(Index, Inventory->GetBeltWandId(ParseSlot(Args, Index + 1)));
			}
			if (!Inventory->IsCraftingOpen())
			{
				Inventory->ToggleCrafting();
			}
		}));

	/** Every pair and every triple of attacks, to read through names, prices and sentences in the log. */
	FAutoConsoleCommandWithWorldAndArgs ListAttacksCommand(TEXT("rpg.ListAttacks"), TEXT("Writes every possible fused attack to the log"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			if (!Data)
			{
				return;
			}
			const TArray<FName>& Ids = Data->GetSpellIds();
			const auto Print = [](const FRPGSpellRow& Row)
			{
				UE_LOG(LogRPG, Display, TEXT("%s | %s | damage %d, mana %d, cooldown %.1f | %s"), *Row.Id.ToString(), *Row.DisplayName,
					FMath::RoundToInt(Row.Damage), FMath::RoundToInt(Row.ManaCost), Row.Cooldown, *Row.Description);
			};
			for (int32 A = 0; A < Ids.Num(); ++A)
			{
				for (int32 B = A; B < Ids.Num(); ++B)
				{
					FRPGSpellRow Pair;
					if (!RPGSpellFusion::Combine(*Data, Ids[A], Ids[B], Pair))
					{
						continue;
					}
					Print(Pair);
					for (int32 C = B; C < Ids.Num(); ++C)
					{
						FRPGSpellRow Triple;
						// The pair is not registered. Its id is enough.
						if (RPGSpellFusion::Combine(*Data, Pair.Id, Ids[C], Triple))
						{
							Print(Triple);
						}
					}
				}
			}
		}));
}

#endif
