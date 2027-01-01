#pragma once

#include "CoreMinimal.h"
#include "RPGFXBlow.generated.h"

/** The shape of a blow. Decides what the air, the sparks and the blood do. */
UENUM(BlueprintType)
enum class ERPGBlowKind : uint8
{
	None,
	Cut,
	Stab,
	/** With a shield or a shoulder. */
	Bash,
	/** Down onto the ground. */
	Slam,
	/** All around. */
	Spin,
	/** Something that flies. */
	Bolt
};

/** How much a blow weighs: hit stop, shake, sparks and sound follow it. */
UENUM(BlueprintType)
enum class ERPGBlowWeight : uint8
{
	Light,
	Medium,
	Heavy,
	/** The last of a chain. */
	Finisher
};

/** What is left of someone who is killed by it. Only for people of ordinary size, the others burst as ever. */
UENUM(BlueprintType)
enum class ERPGBlowDeath : uint8
{
	None,
	/** Cut in two at the waist. */
	Halves,
	/** The head comes off. */
	Head,
	Crushed
};

/** The blow that is landing right now. ARPGFXField holds it while the damage is dealt, so that whoever shows a wound can look. */
struct FRPGBlowLook
{
	ERPGBlowKind Kind = ERPGBlowKind::None;
	ERPGBlowWeight Weight = ERPGBlowWeight::Medium;
	ERPGBlowDeath Death = ERPGBlowDeath::None;
	/** Where the blow goes, on the ground. Zero when it has no direction. */
	FVector Way = FVector::ZeroVector;
};

namespace RPGCombatTrace
{
	/** rpg.CombatTrace 1: every blow, dodge and special death writes a line that begins with "Combat:" into the log. */
	RPG_API bool IsOn();
	RPG_API FString Name(ERPGBlowKind Kind);
	RPG_API FString Name(ERPGBlowWeight Weight);
}
