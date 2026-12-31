#include "FX/RPGFXTypes.h"

namespace RPGFXLook
{
	/** The spell rows' usual colours. */
	const FLinearColor ElementColors[] =
	{
		FLinearColor(1.6f, 0.7f, 5.f),
		FLinearColor(6.f, 1.7f, 0.25f),
		FLinearColor(0.7f, 2.6f, 5.f),
		FLinearColor(1.4f, 2.8f, 6.f),
		FLinearColor(1.6f, 3.6f, 0.5f),
		FLinearColor(2.4f, 0.25f, 4.5f),
		FLinearColor(2.2f, 2.f, 1.8f),
	};

	/** Pure hues used to guess the element of a colour. Arcane and void are both violet and split halfway. */
	const FVector3f Hues[] =
	{
		FVector3f(0.35f, 0.f, 1.f),
		FVector3f(1.f, 0.25f, 0.f),
		FVector3f(0.f, 0.46f, 1.f),
		FVector3f(0.f, 0.28f, 1.f),
		FVector3f(0.35f, 1.f, 0.f),
		FVector3f(0.6f, 0.f, 1.f),
	};

	FLinearColor Normalized(const FLinearColor& Color)
	{
		const float Peak = FMath::Max(0.001f, FMath::Max3(Color.R, Color.G, Color.B));
		return FLinearColor(Color.R / Peak, Color.G / Peak, Color.B / Peak);
	}
}

FRPGFXLook::FRPGFXLook(ERPGElement InElement)
	: Element(InElement)
	, Second(InElement)
{
}

FRPGFXLook::FRPGFXLook(ERPGElement InElement, const FLinearColor& Color)
	: Element(InElement)
	, Second(InElement)
{
	const FLinearColor Wanted = RPGFXLook::Normalized(Color);
	const FLinearColor Usual = RPGFXLook::Normalized(ElementColor(InElement));
	const auto Ratio = [](float A, float B) { return FMath::Clamp((A + 0.05f) / (B + 0.05f), 0.6f, 1.5f); };
	Tint = FLinearColor(Ratio(Wanted.R, Usual.R), Ratio(Wanted.G, Usual.G), Ratio(Wanted.B, Usual.B));
}

FRPGFXLook::FRPGFXLook(ERPGElement InElement, ERPGElement InSecond)
	: Element(InElement)
	, Second(InSecond)
{
}

FRPGFXLook FRPGFXLook::FromColor(const FLinearColor& Color)
{
	const float Peak = FMath::Max3(Color.R, Color.G, Color.B);
	const float Low = FMath::Min3(Color.R, Color.G, Color.B);
	if (Peak < 0.02f)
	{
		return FRPGFXLook(ERPGElement::Void);
	}
	// White-hot versions of a colour are still a third as saturated as the original.
	if ((Peak - Low) / Peak < 0.3f)
	{
		return FRPGFXLook(ERPGElement::Physical);
	}

	const FVector3f Hue = FVector3f(Color.R - Low, Color.G - Low, Color.B - Low) / (Peak - Low);
	int32 Best = 0;
	for (int32 Index = 1; Index < UE_ARRAY_COUNT(RPGFXLook::Hues); ++Index)
	{
		if (FVector3f::DistSquared(Hue, RPGFXLook::Hues[Index]) < FVector3f::DistSquared(Hue, RPGFXLook::Hues[Best]))
		{
			Best = Index;
		}
	}
	return FRPGFXLook(static_cast<ERPGElement>(Best));
}

FLinearColor FRPGFXLook::ElementColor(ERPGElement InElement)
{
	constexpr int32 Last = UE_ARRAY_COUNT(RPGFXLook::ElementColors) - 1;
	return RPGFXLook::ElementColors[FMath::Clamp(static_cast<int32>(InElement), 0, Last)];
}

FLinearColor FRPGFXLook::LightColor() const
{
	const FLinearColor Color = FMath::Lerp(ElementColor(Element), ElementColor(Second), IsFused() ? 0.35f : 0.f);
	return FLinearColor(Color.R * Tint.R, Color.G * Tint.G, Color.B * Tint.B);
}
