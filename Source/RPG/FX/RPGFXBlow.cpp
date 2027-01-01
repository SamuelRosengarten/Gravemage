#include "FX/RPGFXBlow.h"

#include "HAL/IConsoleManager.h"
#include "UObject/Class.h"

static TAutoConsoleVariable<bool> CVarRPGCombatTrace(TEXT("rpg.CombatTrace"), false,
	TEXT("Writes every blow, perfect dodge and special death into the log"));

bool RPGCombatTrace::IsOn()
{
	return CVarRPGCombatTrace.GetValueOnGameThread();
}

FString RPGCombatTrace::Name(ERPGBlowKind Kind)
{
	return StaticEnum<ERPGBlowKind>()->GetNameStringByValue(static_cast<int64>(Kind));
}

FString RPGCombatTrace::Name(ERPGBlowWeight Weight)
{
	return StaticEnum<ERPGBlowWeight>()->GetNameStringByValue(static_cast<int64>(Weight));
}
