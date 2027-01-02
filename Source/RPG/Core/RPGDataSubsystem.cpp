#include "Core/RPGDataSubsystem.h"

#include "Dom/JsonObject.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	template <typename RowType>
	void LoadRows(const TCHAR* FileName, TMap<FName, RowType>& OutRows, TArray<FName>* OutIds = nullptr, const FString& Folder = FPaths::ProjectContentDir() / TEXT("Data"))
	{
		const FString Path = Folder / FileName;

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

#if !UE_BUILD_SHIPPING
	/** Areas for test scripts only. The folder is not packaged. */
	FString GetTestStageFolder()
	{
		return FPaths::ProjectDir() / TEXT("Tools/Test/Stages");
	}
#endif
}

namespace
{
	/** The rows of a file in its order, for those that are never looked up by their id. */
	template <typename RowType>
	void LoadList(const TCHAR* FileName, TArray<RowType>& OutRows)
	{
		TMap<FName, RowType> Rows;
		TArray<FName> Order;
		LoadRows(FileName, Rows, &Order);
		for (const FName Id : Order)
		{
			OutRows.Add(Rows.FindChecked(Id));
		}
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
#if !UE_BUILD_SHIPPING
	if (FPaths::FileExists(GetTestStageFolder() / TEXT("Zones.json")))
	{
		LoadRows(TEXT("Zones.json"), Zones, &ZoneIds, GetTestStageFolder());
	}
#endif
	for (const FName ZoneId : ZoneIds)
	{
		if (!FindStageFile(ZoneId).IsEmpty())
		{
			Stages.Add(ZoneId);
		}
		const FString WorldFile = FString::Printf(TEXT("World_%s.json"), *ZoneId.ToString());
		if (FPaths::FileExists(FPaths::ProjectContentDir() / TEXT("Data") / WorldFile))
		{
			TMap<FName, FRPGPlaceRow> Rows;
			TArray<FName> Order;
			LoadRows(*WorldFile, Rows, &Order);
			FRPGWorldRows World;
			for (const FName PlaceId : Order)
			{
				FRPGPlaceRow& Row = Rows.FindChecked(PlaceId);
				if (Row.At.Num() == 2 && !FindStageFile(Row.Stage).IsEmpty())
				{
					World.Places.Add(MoveTemp(Row));
				}
				else
				{
					UE_LOG(LogRPG, Log, TEXT("%s: %s has no stage yet and is left out"), *WorldFile, *PlaceId.ToString());
				}
			}
			if (World.Places.Num() > 0)
			{
				Worlds.Add(ZoneId, MoveTemp(World));
				Stages.Add(ZoneId);
			}
		}
	}
	LoadRows(TEXT("Fusions.json"), Fusions, &FusionIds);
	LoadRows(TEXT("WandDrops.json"), WandDrops);
	LoadRows(TEXT("Classes.json"), Classes, &ClassIds);
	for (TPair<FName, FRPGClassRow>& Class : Classes)
	{
		const FString Body = Class.Value.OwnBody.ToString();
		if (!Class.Value.OwnBody.IsNone() && FPackageName::DoesPackageExist(FString::Printf(TEXT("/Game/Characters/%s/SK_%s"), *Body, *Body)))
		{
			Class.Value.VisualId = Class.Value.OwnBody;
		}
	}
	LoadRows(TEXT("ClassArts.json"), Arts, &ArtIds);
	LoadRows(TEXT("Upgrades.json"), Upgrades, &UpgradeIds);
	LoadRows(TEXT("Oaths.json"), Oaths, &OathIds);
	LoadRows(TEXT("Parts.json"), Trophies, &TrophyIds);
	LoadRows(TEXT("Trophies.json"), Trophies, &TrophyIds);
	LoadList(TEXT("Wanderers.json"), Wanderers);
	LoadList(TEXT("Events.json"), NightEvents);
	LoadList(TEXT("Scenery.json"), Scenery);
}

const FRPGArtRow* URPGDataSubsystem::FindArt(FName ClassId, ERPGArtKind Kind) const
{
	for (const FName& Id : ArtIds)
	{
		const FRPGArtRow* Row = Arts.Find(Id);
		if (Row && Row->ClassId == ClassId && Row->Kind == Kind)
		{
			return Row;
		}
	}
	return nullptr;
}

TArray<FName> URPGDataSubsystem::ListPaths(FName ClassId) const
{
	return ArtIds.FilterByPredicate([this, ClassId](const FName& Id)
	{
		const FRPGArtRow* Row = Arts.Find(Id);
		return Row && Row->ClassId == ClassId && Row->Kind == ERPGArtKind::Path;
	});
}

const TArray<FRPGPlaceRow>* URPGDataSubsystem::FindWorld(FName ZoneId) const
{
	const FRPGWorldRows* World = Worlds.Find(ZoneId);
	return World ? &World->Places : nullptr;
}

const FRPGPlaceRow* URPGDataSubsystem::FindPlace(FName PlaceId) const
{
	const TArray<FRPGPlaceRow>* World = FindWorld(FindWorldOf(PlaceId));
	return World ? World->FindByPredicate([PlaceId](const FRPGPlaceRow& Place) { return Place.Id == PlaceId; }) : nullptr;
}

FName URPGDataSubsystem::FindWorldOf(FName PlaceId) const
{
	for (const TPair<FName, FRPGWorldRows>& World : Worlds)
	{
		if (World.Value.Places.ContainsByPredicate([PlaceId](const FRPGPlaceRow& Place) { return Place.Id == PlaceId; }))
		{
			return World.Key;
		}
	}
	return FName();
}

FString URPGDataSubsystem::FindStageFile(FName ZoneId)
{
	if (ZoneId.IsNone())
	{
		return FString();
	}
	const FString Name = ZoneId.ToString() + TEXT(".json");
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / Name;
	if (FPaths::FileExists(Path))
	{
		return Path;
	}
#if !UE_BUILD_SHIPPING
	const FString TestPath = GetTestStageFolder() / Name;
	if (FPaths::FileExists(TestPath))
	{
		return TestPath;
	}
#endif
	return FString();
}

FName URPGDataSubsystem::GetFirstZone() const
{
	for (const FName ZoneId : ZoneIds)
	{
		const FRPGZoneRow* Row = FindZone(ZoneId);
		if (Row && !Row->Biome.IsNone() && HasStage(ZoneId))
		{
			return ZoneId;
		}
	}
	return ZoneIds.Num() > 0 ? ZoneIds[0] : FName();
}

FName URPGDataSubsystem::GetNextZone(FName ZoneId) const
{
	const FRPGZoneRow* Row = FindZone(ZoneId);
	// As many steps as there are areas, in case the rows lead in a circle.
	for (int32 Step = 0; Row && Step < Zones.Num(); ++Step)
	{
		const FName Next = Row->NextZoneId;
		Row = FindZone(Next);
		// The older lands have no biome. They are generated and need no stage.
		if (Row && (Row->Biome.IsNone() || HasStage(Next)))
		{
			return Next;
		}
	}
	return FName();
}

bool URPGDataSubsystem::EndsBiome(FName ZoneId) const
{
	const FRPGZoneRow* Row = FindZone(ZoneId);
	return Row && !Row->Biome.IsNone() && (HasStage(ZoneId) || FindWorld(ZoneId)) && GetNextZone(ZoneId).IsNone();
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

TArray<FName> URPGDataSubsystem::ListWandDrops(const FRPGWandDropRow& Row, ERPGWeaponFamily Family) const
{
	TArray<FName> Ids;
	const auto Collect = [this, Family, &Ids](const FRPGWandDropRow& From)
	{
		for (const FName& Id : From.WandIds)
		{
			const FRPGItemRow* Item = FindItem(Id);
			if (Item && Item->Type == ERPGItemType::Staff && Item->Wand.Family == Family)
			{
				Ids.AddUnique(Id);
			}
		}
	};
	Collect(Row);
	for (const TPair<FName, FRPGWandDropRow>& Drop : WandDrops)
	{
		if (Drop.Value.AddTo == Row.Id)
		{
			Collect(Drop.Value);
		}
	}
	if (Ids.IsEmpty())
	{
		for (const TPair<FName, FRPGWandDropRow>& Drop : WandDrops)
		{
			if (Drop.Value.bPool)
			{
				Collect(Drop.Value);
			}
		}
	}
	return Ids;
}

const FRPGClassRow* URPGDataSubsystem::FindClass(FName Id) const
{
	return Classes.Find(Id);
}

const FRPGUpgradeRow* URPGDataSubsystem::FindUpgrade(FName Id) const
{
	return Upgrades.Find(Id);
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
