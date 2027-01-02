#include "Classes/RPGSigils.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGSigilRows
{
	static TMap<FName, FRPGSigilRow> Rows;
	/** By ERPGElement. */
	static const TCHAR Letters[] = TEXT("AFILNVB");
}

void RPGSigils::Load()
{
	if (RPGSigilRows::Rows.Num() > 0)
	{
		return;
	}
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data/Sigils.json");
	FString Text;
	TArray<TSharedPtr<FJsonValue>> Values;
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Values))
	{
		UE_LOG(LogRPG, Error, TEXT("Sigils.json is missing or not valid. The Mage has no art"));
		return;
	}
	for (const TSharedPtr<FJsonValue>& Value : Values)
	{
		const TSharedPtr<FJsonObject>* Object = nullptr;
		FRPGSigilRow Row;
		FText Reason;
		if (!Value.IsValid() || !Value->TryGetObject(Object) || !FJsonObjectConverter::JsonObjectToUStruct(Object->ToSharedRef(), &Row, 0, 0, false, &Reason))
		{
			UE_LOG(LogRPG, Error, TEXT("Sigils.json: a row cannot be read. %s"), *Reason.ToString());
			continue;
		}
		const FName Id = Row.Id;
		RPGSigilRows::Rows.Add(Id, MoveTemp(Row));
	}
	UE_LOG(LogRPG, Log, TEXT("Loaded %d rows from Sigils.json"), RPGSigilRows::Rows.Num());
}

const FRPGSigilRow* RPGSigils::Find(FName Id)
{
	return RPGSigilRows::Rows.Find(Id);
}

const FRPGSigilRow* RPGSigils::Find(TArray<ERPGElement> Sigils)
{
	if (Sigils.IsEmpty() || Sigils.Num() > 3)
	{
		return nullptr;
	}
	Sigils.Sort([](ERPGElement A, ERPGElement B) { return static_cast<uint8>(A) < static_cast<uint8>(B); });
	FString Id;
	for (const ERPGElement Element : Sigils)
	{
		Id.AppendChar(RPGSigilRows::Letters[FMath::Clamp(static_cast<int32>(Element), 0, 6)]);
	}
	return Find(FName(*Id));
}
