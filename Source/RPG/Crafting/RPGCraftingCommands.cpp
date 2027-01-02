#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Engine/World.h"
#include "Forge/RPGForgeComponent.h"
#include "Forge/SRPGForgePanel.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Magic/RPGSpellCombat.h"
#include "Magic/RPGWandBeltComponent.h"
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

	/** In a fight the sworn weapon stays on its key. Scripts do not wait for the end of it. */
	void StopFight(const UWorld* World)
	{
		const APawn* Player = GetPlayerPawn(World);
		if (URPGForgeComponent* Forge = Player ? Player->FindComponentByClass<URPGForgeComponent>() : nullptr)
		{
			Forge->EndFight();
		}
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

	void LogBond(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, const URPGInventoryComponent& Inventory)
	{
		const FRPGWandProps& Wand = Weapon.Wand;
		const RPGBond::FHarm Harm = RPGBond::GetHarm(Data, Wand);
		float One = 0.f;
		float Many = 0.f;
		for (const FName& Head : Wand.Heads.Num() > 0 ? Wand.Heads : TArray<FName>{ Wand.LookId })
		{
			const RPGBond::FHarm Alone = RPGBond::GetHeadHarm(Data, Head);
			One = FMath::Max(One, Alone.Single);
			Many = FMath::Max(Many, Alone.Group);
		}
		UE_LOG(LogRPG, Display, TEXT("rpg.Forge: %s | %s | rank %d of %d, harm %.2f | measure %.2f, one %.2f, many %.2f of the best head | strain %d of %d, curse %s %d | finish %s %.2f | parents %d, fed %d, melted %d | marrow %d"),
			*Weapon.DisplayName, *Wand.SpellId.ToString(), Wand.Rank, Inventory.GetHighestRank(), RPGBond::GetRankHarm(Wand.Rank), Wand.Measure, Harm.Single / FMath::Max(0.1f, One),
			Harm.Group / FMath::Max(0.1f, Many), RPGBond::GetStrain(Data, Wand), RPGBond::GetBearing(Wand.Rank), *Wand.Curse.ToString(), Wand.CurseDepth, *Wand.Finish.ToString(), Wand.Skill,
			Wand.Parents.Num(), Wand.Fed, Wand.Melted, Inventory.GetMarrow());
	}

	FAutoConsoleCommandWithWorldAndArgs MarrowCommand(TEXT("rpg.Marrow"), TEXT("rpg.Marrow <Amount>. Gives marrow, or takes it with a minus"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			if (Inventory && Args.Num() > 0)
			{
				Inventory->AddMarrow(FCString::Atoi(*Args[0]));
				UE_LOG(LogRPG, Display, TEXT("rpg.Marrow: %d, and ranks up to %d"), Inventory->GetMarrow(), Inventory->GetHighestRank());
			}
		}));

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
			StopFight(World);
			if (Args.IsEmpty() || !Inventory->IsCraftingOpen())
			{
				Inventory->ToggleCrafting();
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

	FAutoConsoleCommandWithWorldAndArgs ForgeCommand(TEXT("rpg.Forge"),
		TEXT("rpg.Forge <open|close|socket 0-5|hover Id|press Id|merge|pick 0-9|bond Id|graft Id|lead ItemId|trait Name|heart Id|catalyst ItemId Trait|heat Seconds|strike [hold]|quench Id|rank|melt 0-9|apart|book|try|say>. Uses the window of the forge as the mouse would"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			if (!Inventory || Args.IsEmpty())
			{
				return;
			}
			if (Args[0] == TEXT("say"))
			{
				// The weapon in the hand, in one line for the log of a test
				const FRPGItemRow* Held = Inventory->GetSwornWeapon();
				const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
				if (Held && Data)
				{
					LogBond(*Data, *Held, *Inventory);
				}
				return;
			}
			StopFight(World);
			if (Args[0] == TEXT("open") || Args[0] == TEXT("close"))
			{
				if (Inventory->IsCraftingOpen() != (Args[0] == TEXT("open")))
				{
					Inventory->ToggleCrafting();
				}
				return;
			}
			SRPGForgePanel::Script(Args);
		}));

	FAutoConsoleCommandWithWorldAndArgs PartCommand(TEXT("rpg.Part"), TEXT("rpg.Part <Id|all|none> [blow 1-3]. Gives a part and puts it into the weapon in the hand. none empties it"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			URPGInventoryComponent* Inventory = GetInventory(World);
			const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World);
			const FRPGItemRow* Weapon = Inventory ? Inventory->GetSwornWeapon() : nullptr;
			if (!Weapon || !Data || Args.IsEmpty())
			{
				return;
			}
			const FName WeaponId = Weapon->Id;
			StopFight(World);
			if (Args[0] == TEXT("none"))
			{
				for (int32 Blow = 1; Blow <= 3; ++Blow)
				{
					Inventory->SetPart(WeaponId, ERPGPartSlot::Blow, Blow, FName());
				}
				Inventory->SetPart(WeaponId, ERPGPartSlot::Heart, 0, FName());
				return;
			}
			for (const FName& Id : Data->GetTrophyIds())
			{
				if (Args[0] == TEXT("all") || Id == FName(*Args[0]))
				{
					Inventory->AddTrophy(Id);
				}
			}
			if (const FRPGTrophyRow* Part = Data->FindTrophy(FName(*Args[0])))
			{
				const bool bDone = Inventory->SetPart(WeaponId, Part->Slot, Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1, Part->Id);
				UE_LOG(LogRPG, Display, TEXT("rpg.Part: %s %s"), *Part->Id.ToString(), bDone ? TEXT("is in the weapon") : TEXT("was refused"));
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
