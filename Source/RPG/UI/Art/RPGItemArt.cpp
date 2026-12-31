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

	/** Part is empty for a wand on its own, and A or B for the two halves of a merged one. */
	void DrawPart(FRPGArtPainter& Painter, const TCHAR* Part, FName Design, ERPGElement Element, int32 X, int32 Y, int32 PictureSize, const FLinearColor& Tint)
	{
		const FString DesignName = Design.ToString();
		const FString ElementName = StaticEnum<ERPGElement>()->GetNameStringByValue(static_cast<int64>(Element));
		Painter.Sprite(FName(*FString::Printf(TEXT("wand%s_%s_%d"), Part, *DesignName, PictureSize)), X, Y, Tint);
		Painter.Sprite(FName(*FString::Printf(TEXT("core%s_%s_%s_%d"), Part, *DesignName, *ElementName, PictureSize)), X, Y, Tint);
	}
}

FRPGWandLook RPGItemArt::GetWandLook(const URPGDataSubsystem& Data, const FRPGItemRow& Wand, const FRPGSpellRow* Attack)
{
	return RPGItemArtPrivate::FindLook<FRPGWandLook>(Data, Wand, Attack);
}

void RPGItemArt::DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, int32 X, int32 Y, int32 PictureSize, const FLinearColor& Tint)
{
	using namespace RPGItemArtPrivate;

	if (!Look.IsMerged())
	{
		DrawPart(Painter, TEXT(""), Look.Design, Look.Element, X, Y, PictureSize, Tint);
		return;
	}
	DrawPart(Painter, TEXT("B"), Look.SecondDesign, Look.SecondElement, X, Y, PictureSize, Tint);
	DrawPart(Painter, TEXT("A"), Look.Design, Look.Element, X, Y, PictureSize, Tint);
	Painter.Sprite(FName(*FString::Printf(TEXT("wire_%d"), PictureSize)), X, Y, Tint);
}

FName RPGItemArt::GetSpriteName(const FRPGItemRow& Item)
{
	return FName(*(TEXT("loot_") + Item.GetLookId().ToString()));
}
