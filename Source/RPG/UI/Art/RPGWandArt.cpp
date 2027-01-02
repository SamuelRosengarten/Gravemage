#include "UI/Art/RPGWandArt.h"

#include "Core/RPGDataSubsystem.h"
#include "Misc/Crc.h"

namespace RPGWandArtPrivate
{
	const FRPGUIArt::FWandDesign* FindByName(const FString& Half, bool bFront)
	{
		return Half.IsEmpty() ? nullptr : FRPGUIArt::Get().GetWandDesigns().FindByPredicate([&Half, bFront](const FRPGUIArt::FWandDesign& Design)
		{
			return Half.Equals(bFront ? Design.NameFront : Design.NameBack, ESearchCase::IgnoreCase);
		});
	}

	const FRPGUIArt::FWandDesign* FindById(FName Id)
	{
		return FRPGUIArt::Get().GetWandDesigns().FindByPredicate([Id](const FRPGUIArt::FWandDesign& Design) { return Design.Name == Id; });
	}
}

// --- Data ------------------------------------------------------------------------------------------------------------

void FRPGWandLook::SetElements(ERPGElement Primary, ERPGElement Secondary)
{
	Element = Primary;
	SecondElement = Secondary;
	const FRPGUIArt::FWandDesign* Main = RPGWandArtPrivate::FindById(Design);
	const FRPGUIArt::FWandDesign* Other = RPGWandArtPrivate::FindById(SecondDesign);
	if (Main && Other && Main->Element != Primary && (Main->Element == Secondary || Other->Element == Primary))
	{
		Swap(Element, SecondElement);
	}
}

FRPGWandLook FRPGWandLook::FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell, const URPGDataSubsystem* Data)
{
	using namespace RPGWandArtPrivate;

	FRPGWandLook Look;
	Look.Rarity = Row.Rarity;

	const FRPGUIArt::FWandDesign* Main = FindById(Row.GetLookId());
	if (!Main)
	{
		Main = FindByName(Row.Wand.NameBack, false);
	}
	const TArray<FRPGUIArt::FWandDesign>& Designs = FRPGUIArt::Get().GetWandDesigns();
	if (!Main && Designs.Num() > 0)
	{
		// The id picks a design, so an unknown wand always looks the same.
		Main = &Designs[FCrc::StrCrc32(*Row.GetLookId().ToString()) % static_cast<uint32>(Designs.Num())];
	}
	if (Main)
	{
		Look.Design = Main->Name;
		Look.Element = Main->Element;
		Look.SecondElement = Main->Element;
	}

	if (Main && Row.Wand.IsMerged())
	{
		const FRPGUIArt::FWandDesign* Other = Main;
		const auto Offer = [Main, &Other](const FRPGUIArt::FWandDesign* Found)
		{
			if (Found && Other == Main)
			{
				Other = Found;
			}
		};
		for (const FName& ParentId : Row.Wand.Parents)
		{
			const FRPGItemRow* Parent = Data ? Data->FindItem(ParentId) : nullptr;
			Offer(Parent ? FindById(Parent->GetLookId()) : nullptr);
		}
		Offer(FindByName(Row.Wand.NameFront, true));
		Offer(FindByName(Row.Wand.NameBack, false));
		Look.SecondDesign = Other->Name;
		Look.SecondElement = Other->Element;
	}

	if (Spell)
	{
		// The first element that is not the main one, as for FRPGSpellSlotView.
		const ERPGElement* OtherElement = Spell->Infusions.FindByPredicate([Spell](ERPGElement Infusion) { return Infusion != Spell->Element; });
		Look.SetElements(Spell->Element, OtherElement ? *OtherElement : Spell->Element);
	}
	return Look;
}

FLinearColor RPGWandArt::GetElementColor(ERPGElement Element)
{
	switch (Element)
	{
	case ERPGElement::Fire: return FLinearColor(FColor(255, 150, 58));
	case ERPGElement::Frost: return FLinearColor(FColor(140, 226, 236));
	case ERPGElement::Lightning: return FLinearColor(FColor(128, 185, 255));
	case ERPGElement::Nature: return FLinearColor(FColor(176, 220, 84));
	case ERPGElement::Void: return FLinearColor(FColor(238, 104, 172));
	case ERPGElement::Physical: return FLinearColor(FColor(255, 98, 76));
	default: return FLinearColor(FColor(206, 126, 246));
	}
}

// --- Weapons ---------------------------------------------------------------------------------------------------------

void RPGWandArt::DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, float X, float Y, float Size, float Glow, const FLinearColor& Tint)
{
	const auto DrawPart = [&](FName Design, ERPGElement Element, bool bMirrored)
	{
		if (Glow > 0.01f)
		{
			// Its head is in the upper corner.
			const float Halo = Size * 0.8f;
			const float HeadX = X + Size * (bMirrored ? 0.26f : 0.74f) - Halo * 0.5f;
			Painter.SpriteStretched(TEXT("halo"), HeadX, Y + Size * 0.26f - Halo * 0.5f, Halo, Halo, GetElementColor(Element).CopyWithNewOpacity(0.55f * FMath::Min(Glow, 1.f) * Tint.A));
		}
		Painter.SpriteStretched(FName(*(TEXT("wand_") + Design.ToString())), X, Y, Size, Size, Tint, bMirrored);
	};
	// The two that went into a forged one are crossed.
	if (Look.IsMerged())
	{
		DrawPart(Look.SecondDesign, Look.SecondElement, true);
	}
	DrawPart(Look.Design, Look.Element, false);
}
