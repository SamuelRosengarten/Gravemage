#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGTypes.h"

/** Rarity presentation shared by pickups and the UI. Colours are linear. */
namespace RPGLootStyle
{
	inline FLinearColor RarityColor(ERPGRarity Rarity)
	{
		switch (Rarity)
		{
		case ERPGRarity::Uncommon: return FLinearColor(0.12f, 0.75f, 0.16f);
		case ERPGRarity::Rare: return FLinearColor(0.08f, 0.35f, 1.f);
		case ERPGRarity::Epic: return FLinearColor(0.55f, 0.1f, 0.95f);
		case ERPGRarity::Legendary: return FLinearColor(1.f, 0.36f, 0.02f);
		default: return FLinearColor(0.72f, 0.7f, 0.64f);
		}
	}

	inline const TCHAR* RarityName(ERPGRarity Rarity)
	{
		switch (Rarity)
		{
		case ERPGRarity::Uncommon: return TEXT("Uncommon");
		case ERPGRarity::Rare: return TEXT("Rare");
		case ERPGRarity::Epic: return TEXT("Epic");
		case ERPGRarity::Legendary: return TEXT("Legendary");
		default: return TEXT("Common");
		}
	}

	struct FItemModel
	{
		const TCHAR* Item;
		const TCHAR* Model;
	};

	/** The model of every item: /Game/Loot/SM_Loot_<Model>, made by Tools/Blender/loot.py. build_loot.py checks this table. */
	inline constexpr FItemModel ItemModels[] =
	{
		{ TEXT("HealthPotionSmall"), TEXT("HealthSmall") },
		{ TEXT("HealthPotionMedium"), TEXT("HealthMedium") },
		{ TEXT("HealthPotionLarge"), TEXT("HealthLarge") },
		{ TEXT("ManaPotionSmall"), TEXT("ManaSmall") },
		{ TEXT("ManaPotionMedium"), TEXT("ManaMedium") },
		{ TEXT("ManaPotionLarge"), TEXT("ManaLarge") },
		{ TEXT("StaffTwig"), TEXT("WandTwig") },
		{ TEXT("StaffBroom"), TEXT("WandBroom") },
		{ TEXT("StaffButcher"), TEXT("WandButcher") },
		{ TEXT("StaffIcicle"), TEXT("WandIcicle") },
		{ TEXT("StaffSpine"), TEXT("WandSpine") },
		{ TEXT("StaffLantern"), TEXT("WandLantern") },
		{ TEXT("StaffMeatHook"), TEXT("WandMeatHook") },
		{ TEXT("StaffRotroot"), TEXT("WandRotroot") },
		{ TEXT("StaffCradle"), TEXT("WandCradle") },
		{ TEXT("StaffNoose"), TEXT("WandNoose") },
		{ TEXT("StaffTyrantFemur"), TEXT("WandFemur") },
		{ TEXT("WandCandle"), TEXT("WandCandle") },
		{ TEXT("WandNail"), TEXT("WandNail") },
		{ TEXT("WandSpade"), TEXT("WandSpade") },
		{ TEXT("WandThurible"), TEXT("WandThurible") },
		{ TEXT("WandRedVow"), TEXT("WandRedVow") },
		{ TEXT("HatFelt"), TEXT("HatFelt") },
		{ TEXT("HatBucket"), TEXT("HatBucket") },
		{ TEXT("HatMushroom"), TEXT("HatMushroom") },
		{ TEXT("HatSkull"), TEXT("HatSkull") },
		{ TEXT("HatEyes"), TEXT("HatEyes") },
		{ TEXT("HatMotherMaw"), TEXT("HatMotherMaw") },
		{ TEXT("HatPrismHalo"), TEXT("HatPrismHalo") },
		{ TEXT("RobeApprentice"), TEXT("RobeApprentice") },
		{ TEXT("RobeQuilt"), TEXT("RobeQuilt") },
		{ TEXT("RobeBandage"), TEXT("RobeBandage") },
		{ TEXT("RobeHide"), TEXT("RobeHide") },
		{ TEXT("RobeExecutioner"), TEXT("RobeExecutioner") },
		{ TEXT("RobeLastWinter"), TEXT("RobeLastWinter") },
		{ TEXT("RingCopper"), TEXT("RingCopper") },
		{ TEXT("RingTooth"), TEXT("RingTooth") },
		{ TEXT("RingWorm"), TEXT("RingWorm") },
		{ TEXT("RingFinger"), TEXT("RingFinger") },
		{ TEXT("RingHourglass"), TEXT("RingHourglass") },
		{ TEXT("RingRevenantKnuckle"), TEXT("RingRevenantKnuckle") },
		{ TEXT("MatSlimeGland"), TEXT("MatSlimeGland") },
		{ TEXT("MatKnuckleBones"), TEXT("MatKnuckleBones") },
		{ TEXT("MatBloodThimble"), TEXT("MatBloodCube") },
		{ TEXT("MatStringySinew"), TEXT("MatSinew") },
		{ TEXT("MatStaringEye"), TEXT("MatStaringEye") },
		{ TEXT("MatPickledTongue"), TEXT("MatPickledTongue") },
		{ TEXT("MatWarmLiver"), TEXT("MatWarmLiver") },
		{ TEXT("MatScreamingTooth"), TEXT("MatScreamingTooth") },
		{ TEXT("MatBeatingHeart"), TEXT("MatBeatingHeart") },
		{ TEXT("MatBottledLastWords"), TEXT("MatBottledLastWords") },
		{ TEXT("SoulGrandfather"), TEXT("MatBeatingHeart") },
		{ TEXT("SoulBroodmother"), TEXT("MatBeatingHeart") },
		{ TEXT("SoulGatekeeper"), TEXT("MatBeatingHeart") },
		{ TEXT("SoulMalgrave"), TEXT("MatBeatingHeart") },
		{ TEXT("SoulSeraphine"), TEXT("MatBeatingHeart") },
	};

	/** Which model an item has on the ground. New items look like the plainest one of their type until they get their own. */
	inline FString ModelName(const FRPGItemRow& Row, int32 Count)
	{
		if (Row.Type == ERPGItemType::Gold)
		{
			return Count < 5 ? TEXT("GoldCoin") : Count < 40 ? TEXT("GoldSmall") : TEXT("GoldLarge");
		}
		// Owned wands have an id of their own
		const FString LookId = Row.GetLookId().ToString();
		for (const FItemModel& Entry : ItemModels)
		{
			if (LookId == Entry.Item)
			{
				return Entry.Model;
			}
		}
		switch (Row.Type)
		{
		case ERPGItemType::Potion: return Row.ManaAmount > Row.HealAmount ? TEXT("ManaMedium") : TEXT("HealthMedium");
		case ERPGItemType::Staff: return TEXT("WandTwig");
		case ERPGItemType::Hat: return TEXT("HatFelt");
		case ERPGItemType::Robe: return TEXT("RobeApprentice");
		case ERPGItemType::Ring: return TEXT("RingCopper");
		default: return TEXT("MatWarmLiver");
		}
	}
}
