#include "UI/Art/RPGItemArt.h"

#include "Core/RPGDataSubsystem.h"
#include "Misc/Crc.h"

namespace RPGItemArtPrivate
{
	/** The painted design of a wand. One that nobody painted yet always gets the same other one. */
	FName FindDesign(const FRPGItemRow& Wand)
	{
		const FName LookId = Wand.GetLookId();
		const TArray<FRPGUIArt::FWandDesign>& Designs = FRPGUIArt::Get().GetWandDesigns();
		const bool bPainted = Designs.ContainsByPredicate([LookId](const FRPGUIArt::FWandDesign& Design) { return Design.Name == LookId; });
		return bPainted || Designs.IsEmpty() ? LookId : Designs[FCrc::StrCrc32(*LookId.ToString()) % static_cast<uint32>(Designs.Num())].Name;
	}

	ERPGElement FindElement(const URPGDataSubsystem& Data, const FRPGItemRow& Wand)
	{
		const FRPGSpellRow* Attack = Data.FindSpell(Wand.Wand.SpellId);
		return Attack ? Attack->Element : ERPGElement::Arcane;
	}

	/** The same rule as on the toolbar, which comes from another branch. Compiles, and still finds both heads, without it. */
	template <typename LookType>
	LookType FindLook(const URPGDataSubsystem& Data, const FRPGItemRow& Wand, const FRPGSpellRow* Attack)
	{
		if constexpr (requires { LookType::FromItem(Wand, Attack, &Data); })
		{
			return LookType::FromItem(Wand, Attack, &Data);
		}
		else
		{
			LookType Look;
			Look.Rarity = Wand.Rarity;
			const FRPGItemRow* First = Wand.Wand.IsMerged() ? Data.FindItem(Wand.Wand.Parents[0]) : nullptr;
			const FRPGItemRow* Second = Wand.Wand.IsMerged() ? Data.FindItem(Wand.Wand.Parents[1]) : nullptr;
			if (First && Second)
			{
				Look.Design = FindDesign(*First);
				Look.Element = FindElement(Data, *First);
				Look.SecondDesign = FindDesign(*Second);
				Look.SecondElement = FindElement(Data, *Second);
			}
			else
			{
				Look.Design = FindDesign(Wand);
				Look.Element = Attack ? Attack->Element : FindElement(Data, Wand);
			}
			return Look;
		}
	}

}

FRPGWandLook RPGItemArt::GetWandLook(const URPGDataSubsystem& Data, const FRPGItemRow& Wand, const FRPGSpellRow* Attack)
{
	return RPGItemArtPrivate::FindLook<FRPGWandLook>(Data, Wand, Attack);
}

void RPGItemArt::DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, float X, float Y, float PictureSize, const FLinearColor& Tint)
{
	RPGWandArt::DrawWand(Painter, Look, X, Y, PictureSize, 0.f, Tint);
}
