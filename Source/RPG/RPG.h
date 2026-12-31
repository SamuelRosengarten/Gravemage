#pragma once

#include "CoreMinimal.h"
#include "Engine/EngineTypes.h"

RPG_API DECLARE_LOG_CATEGORY_EXTERN(LogRPG, Log, All);

/** Custom collision channels. Must match Config/DefaultEngine.ini. */
#define ECC_RPGProjectile ECC_GameTraceChannel1
#define ECC_RPGPickup ECC_GameTraceChannel2
