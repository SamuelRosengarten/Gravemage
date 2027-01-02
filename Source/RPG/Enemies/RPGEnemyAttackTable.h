#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

/** Content/Data/EnemyAttacks.json, read once. */
namespace RPGEnemyAttackTable
{
	/** All attacks of a kind, in the order of the file. The pointers stay valid. */
	TArray<const FRPGEnemyAttackRow*> Find(FName EnemyId);

	/** For a kind without any: the one attack that its row describes, with enough warning. */
	FRPGEnemyAttackRow MakeFromRow(const FRPGEnemyRow& Row);

	/** It hurts. Everything else needs no warning and no turn. */
	bool IsBlow(const FRPGEnemyAttackRow& Attack);
	/** It strikes from afar, and takes the turn of a shooter. */
	bool IsShot(const FRPGEnemyAttackRow& Attack);
}
