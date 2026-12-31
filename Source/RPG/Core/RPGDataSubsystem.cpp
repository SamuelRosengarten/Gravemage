#include "Core/RPGDataSubsystem.h"

#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	template <typename RowType>
	void LoadRows(const TCHAR* FileName, TMap<FName, RowType>& OutRows, TArray<FName>* OutIds = nullptr)
	{
		const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / FileName;

		FString Text;
		if (!FFileHelper::LoadFileToString(Text, *Path))
		{
			UE_LOG(LogRPG, Warning, TEXT("Data file missing: %s"), *Path);
			return;
		}

		TArray<TSharedPtr<FJsonValue>> Values;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		if (!FJsonSerializer::Deserialize(Reader, Values))
		{
			UE_LOG(LogRPG, Error, TEXT("Invalid JSON in %s: %s"), *Path, *Reader->GetErrorMessage());
			return;
		}

		for (int32 Index = 0; Index < Values.Num(); ++Index)
		{
			const TSharedPtr<FJsonObject>* Object = nullptr;
			if (!Values[Index].IsValid() || !Values[Index]->TryGetObject(Object))
			{
				UE_LOG(LogRPG, Error, TEXT("%s[%d] is not an object"), FileName, Index);
				continue;
			}

			RowType Row;
			FText Reason;
			if (!FJsonObjectConverter::JsonObjectToUStruct(Object->ToSharedRef(), &Row, 0, 0, false, &Reason))
			{
				UE_LOG(LogRPG, Error, TEXT("%s[%d]: %s"), FileName, Index, *Reason.ToString());
				continue;
			}

			if (Row.Id.IsNone() || OutRows.Contains(Row.Id))
			{
				UE_LOG(LogRPG, Error, TEXT("%s[%d]: missing or duplicate Id '%s'"), FileName, Index, *Row.Id.ToString());
				continue;
			}

			if (OutIds)
			{
				OutIds->Add(Row.Id);
			}
			const FName Id = Row.Id;
			OutRows.Add(Id, MoveTemp(Row));
		}

		UE_LOG(LogRPG, Log, TEXT("Loaded %d rows from %s"), OutRows.Num(), FileName);
	}
}

const URPGDataSubsystem* URPGDataSubsystem::Get(const UObject* WorldContext)
{
	return GetMutable(WorldContext);
}

URPGDataSubsystem* URPGDataSubsystem::GetMutable(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<URPGDataSubsystem>() : nullptr;
}

void URPGDataSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	LoadRows(TEXT("Spells.json"), Spells, &SpellIds);
	LoadRows(TEXT("Enemies.json"), Enemies);
	LoadRows(TEXT("Items.json"), Items);
	LoadRows(TEXT("LootTables.json"), LootTables);
	LoadRows(TEXT("Zones.json"), Zones, &ZoneIds);
	LoadRows(TEXT("Fusions.json"), Fusions, &FusionIds);
	LoadRows(TEXT("WandDrops.json"), WandDrops);
}

const FRPGSpellRow* URPGDataSubsystem::FindSpell(FName Id) const
{
	if (const FRPGSpellRow* Row = Spells.Find(Id))
	{
		return Row;
	}
	const TSharedPtr<FRPGSpellRow>* Crafted = CraftedSpells.Find(Id);
	return Crafted ? Crafted->Get() : nullptr;
}

const FRPGLootTableRow* URPGDataSubsystem::FindLootTableForEnemy(FName EnemyId, FName FallbackId) const
{
	for (const TPair<FName, FRPGLootTableRow>& Table : LootTables)
	{
		if (Table.Value.EnemyIds.Contains(EnemyId))
		{
			return &Table.Value;
		}
	}
	return FindLootTable(FallbackId);
}

const FRPGWandDropRow* URPGDataSubsystem::FindWandDrop(FName EnemyId, FName LootTableId) const
{
	const FRPGWandDropRow* ByTable = nullptr;
	for (const TPair<FName, FRPGWandDropRow>& Drop : WandDrops)
	{
		if (Drop.Value.EnemyIds.Contains(EnemyId))
		{
			return &Drop.Value;
		}
		if (Drop.Value.LootTables.Contains(LootTableId))
		{
			ByTable = &Drop.Value;
		}
	}
	return ByTable;
}

const FRPGItemRow* URPGDataSubsystem::FindItem(FName Id) const
{
	if (const FRPGItemRow* Row = Items.Find(Id))
	{
		return Row;
	}
	const TSharedPtr<FRPGItemRow>* Crafted = CraftedItems.Find(Id);
	return Crafted ? Crafted->Get() : nullptr;
}

const FRPGSpellRow* URPGDataSubsystem::RegisterSpell(const FRPGSpellRow& Row)
{
	TSharedPtr<FRPGSpellRow>& Crafted = CraftedSpells.FindOrAdd(Row.Id);
	if (!Crafted.IsValid())
	{
		Crafted = MakeShared<FRPGSpellRow>(Row);
	}
	else if (Crafted.Get() != &Row)
	{
		*Crafted = Row;
	}
	return Crafted.Get();
}

const FRPGItemRow* URPGDataSubsystem::RegisterItem(const FRPGItemRow& Row)
{
	TSharedPtr<FRPGItemRow>& Crafted = CraftedItems.FindOrAdd(Row.Id);
	if (!Crafted.IsValid())
	{
		Crafted = MakeShared<FRPGItemRow>(Row);
	}
	else if (Crafted.Get() != &Row)
	{
		*Crafted = Row;
	}
	return Crafted.Get();
}
