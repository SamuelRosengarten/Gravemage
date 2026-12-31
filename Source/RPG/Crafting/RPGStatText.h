#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

/** Names and numbers of stats as the player reads them, shared by the inventory and the crafting window. */
namespace RPGStatText
{
	struct FLabel
	{
		ERPGStat Stat;
		const TCHAR* Name;
		const TCHAR* ShortName;
		bool bPercent;
	};

	/** In display order. */
	inline const TArray<FLabel>& GetLabels()
	{
		static const TArray<FLabel> Labels =
		{
			{ ERPGStat::MaxHealth, TEXT("Health"), TEXT("Health"), false },
			{ ERPGStat::MaxMana, TEXT("Mana"), TEXT("Mana"), false },
			{ ERPGStat::ManaRegen, TEXT("Mana per second"), TEXT("Regen"), false },
			{ ERPGStat::SpellPower, TEXT("Spell power"), TEXT("Power"), true },
			{ ERPGStat::Armor, TEXT("Armor"), TEXT("Armor"), false },
			{ ERPGStat::CritChance, TEXT("Critical chance"), TEXT("Crit"), true },
			{ ERPGStat::CritDamage, TEXT("Critical damage"), TEXT("Crit dmg"), true },
			{ ERPGStat::CooldownReduction, TEXT("Cooldown reduction"), TEXT("Haste"), true },
			{ ERPGStat::MoveSpeed, TEXT("Move speed"), TEXT("Speed"), false },
			{ ERPGStat::Luck, TEXT("Luck"), TEXT("Luck"), true }
		};
		return Labels;
	}

	/** At most one decimal, and none when it would be zero. */
	inline FString FormatValue(float Value, bool bPercent, bool bSigned)
	{
		const float Shown = FMath::RoundToFloat((bPercent ? Value * 100.f : Value) * 10.f) / 10.f;
		const bool bWhole = FMath::IsNearlyEqual(Shown, FMath::RoundToFloat(Shown), 0.01f);
		FString Text = bWhole ? FString::FromInt(FMath::RoundToInt(Shown)) : FString::Printf(TEXT("%.1f"), Shown);
		if (bSigned && Shown > 0.f)
		{
			Text = TEXT("+") + Text;
		}
		return bPercent ? Text + TEXT("%") : Text;
	}
}
