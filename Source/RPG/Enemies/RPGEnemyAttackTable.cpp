#include "Enemies/RPGEnemyAttackTable.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGEnemyAttackTable
{
	constexpr float LeastWarning = 0.5f;

	static TArray<FRPGEnemyAttackRow> LoadAttacks()
	{
		TArray<FRPGEnemyAttackRow> Rows;
		const FString Path = FPaths::ProjectContentDir() / TEXT("Data/EnemyAttacks.json");
		FString Text;
		TArray<TSharedPtr<FJsonValue>> Values;
		if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Values))
		{
			UE_LOG(LogRPG, Error, TEXT("EnemyAttacks.json is missing or not valid. Every enemy has one attack"));
			return Rows;
		}
		for (const TSharedPtr<FJsonValue>& Value : Values)
		{
			const TSharedPtr<FJsonObject>* Object = nullptr;
			FRPGEnemyAttackRow Row;
			FText Reason;
			if (!Value.IsValid() || !Value->TryGetObject(Object) || !FJsonObjectConverter::JsonObjectToUStruct(Object->ToSharedRef(), &Row, 0, 0, false, &Reason)
				|| Row.Name.IsNone() || Row.Enemies.IsEmpty())
			{
				UE_LOG(LogRPG, Error, TEXT("EnemyAttacks.json: '%s' cannot be read. %s"), *Row.Name.ToString(), *Reason.ToString());
				continue;
			}
			if (IsBlow(Row) && Row.Windup < LeastWarning)
			{
				UE_LOG(LogRPG, Warning, TEXT("EnemyAttacks.json: %s warns for only %.2f s"), *Row.Name.ToString(), Row.Windup);
				Row.Windup = LeastWarning;
			}
			Rows.Add(MoveTemp(Row));
		}
		UE_LOG(LogRPG, Log, TEXT("Loaded %d rows from EnemyAttacks.json"), Rows.Num());
		return Rows;
	}

	TArray<const FRPGEnemyAttackRow*> Find(FName EnemyId)
	{
		static const TArray<FRPGEnemyAttackRow> Rows = LoadAttacks();
		TArray<const FRPGEnemyAttackRow*> Found;
		for (const FRPGEnemyAttackRow& Row : Rows)
		{
			if (Row.Enemies.Contains(EnemyId))
			{
				Found.Add(&Row);
			}
		}
		return Found;
	}

	FRPGEnemyAttackRow MakeFromRow(const FRPGEnemyRow& Row)
	{
		FRPGEnemyAttackRow Attack;
		Attack.Windup = FMath::Max(LeastWarning, Row.AttackWindup);
		switch (Row.Behavior)
		{
		case ERPGEnemyBehavior::Ranged:
			Attack.Name = TEXT("Shot");
			Attack.Shape = ERPGEnemyStrike::Shot;
			Attack.Clip = TEXT("Cast");
			Attack.Speed = Row.Element == ERPGElement::Physical ? 1350.f : 900.f;
			Attack.Count = Row.Element == ERPGElement::Nature ? 3 : 1;
			Attack.Spread = 40.f;
			Attack.Width = 18.f;
			Attack.Push = 220.f;
			Attack.Recovery = 0.35f;
			Attack.Far = Row.AttackRange * 0.9f;
			break;
		case ERPGEnemyBehavior::Charger:
			Attack.Name = TEXT("Charge");
			Attack.Shape = ERPGEnemyStrike::Charge;
			Attack.Speed = 1400.f;
			Attack.Reach = Row.AttackRange * 1.35f;
			Attack.Push = 650.f;
			Attack.Far = Row.AttackRange * 0.9f;
			break;
		default:
			Attack.Name = TEXT("Lunge");
			Attack.Reach = Row.AttackRange;
			Attack.Push = 380.f + 120.f * Row.Scale;
			Attack.Recovery = 0.5f;
			Attack.Lunge = 90.f;
			Attack.Far = Row.AttackRange * 0.75f;
			break;
		}
		return Attack;
	}

	bool IsBlow(const FRPGEnemyAttackRow& Attack)
	{
		switch (Attack.Shape)
		{
		case ERPGEnemyStrike::Guard:
		case ERPGEnemyStrike::Feint:
		case ERPGEnemyStrike::Step:
		case ERPGEnemyStrike::Call:
		case ERPGEnemyStrike::Threat:
			return false;
		default:
			return true;
		}
	}

	bool IsShot(const FRPGEnemyAttackRow& Attack)
	{
		return Attack.Shape == ERPGEnemyStrike::Shot || Attack.Shape == ERPGEnemyStrike::Drop || Attack.Shape == ERPGEnemyStrike::Noose;
	}
}
