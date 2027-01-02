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

	/** Of clothes and rings, in display order. The bag has room for exactly these. */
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

	/** The rest, which only classes and their upgrades have. */
	inline const TArray<FLabel>& GetClassLabels()
	{
		static const TArray<FLabel> Labels =
		{
			{ ERPGStat::AttackSpeed, TEXT("Attack speed"), TEXT("Swiftness"), true },
			{ ERPGStat::LifeSteal, TEXT("Life steal"), TEXT("Thirst"), true },
			{ ERPGStat::AreaSize, TEXT("Reach and radius"), TEXT("Reach"), true },
			{ ERPGStat::AfflictionPower, TEXT("Burning, bleeding and poison"), TEXT("Wounds"), true },
			{ ERPGStat::PotionPower, TEXT("Potion strength"), TEXT("Potions"), true },
			{ ERPGStat::HealthRegen, TEXT("Health per second"), TEXT("Healing"), false },
			{ ERPGStat::SummonPower, TEXT("Servants"), TEXT("Servants"), true },
			{ ERPGStat::MaxStamina, TEXT("Stamina"), TEXT("Stamina"), false },
			{ ERPGStat::StaminaRegen, TEXT("Stamina per second"), TEXT("Breath"), false },
			{ ERPGStat::PostureDamage, TEXT("Breaking their balance"), TEXT("Impact"), true },
			{ ERPGStat::Poise, TEXT("Your own balance"), TEXT("Poise"), true }
		};
		return Labels;
	}

	/** Never null for a stat of the game. */
	inline const FLabel* Find(ERPGStat Stat)
	{
		const auto IsIt = [Stat](const FLabel& Label) { return Label.Stat == Stat; };
		const FLabel* Label = GetLabels().FindByPredicate(IsIt);
		return Label ? Label : GetClassLabels().FindByPredicate(IsIt);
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
