#include "UI/Tree/RPGTreeArt.h"

#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/World.h"
#include "GameFramework/HUD.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Input/Events.h"
#include "Rendering/DrawElements.h"
#include "Rendering/SlateLayoutTransform.h"
#include "Styling/SlateBrush.h"
#include "UI/Art/RPGPanelCanvas.h"
#include "UI/Art/RPGUIArt.h"

#define LOCTEXT_NAMESPACE "RPGTreeArt"

/** The cells are those of Tools/UI/make_tree.py. */
namespace RPGTreeArtPrivate
{
	constexpr int32 Cell = 40;
	constexpr int32 Columns = 8;
	constexpr int32 FirstIconRow = 5;
	constexpr int32 Emblem = 64;

	/** A rectangle of a picture, centred on a point of the canvas. */
	void Draw(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Source, const FIntRect& From,
		const FIntPoint& Center, int32 Scale, const FLinearColor& Tint)
	{
		if (!Source || !Source->IsReady())
		{
			return;
		}
		// The same units as FRPGPanelCanvas.
		const float DesignScale = FRPGPanelCanvas::GetDesignScale(Allotted);
		const FGeometry Geometry = Allotted.MakeChild(FVector2f(Allotted.GetLocalSize()) / DesignScale, FSlateLayoutTransform(DesignScale));

		const FVector2f Texture(static_cast<float>(Source->GetSize().X), static_cast<float>(Source->GetSize().Y));
		FSlateBrush Brush = Source->GetBrush();
		Brush.SetUVRegion(FBox2f(FVector2f(From.Min.X / Texture.X, From.Min.Y / Texture.Y), FVector2f(From.Max.X / Texture.X, From.Max.Y / Texture.Y)));
		const FIntPoint Size = From.Size() * Scale;
		const FIntPoint Corner = Center - FIntPoint(Size.X / 2, Size.Y / 2);
		FSlateDrawElement::MakeBox(Elements, Layer,
			Geometry.ToPaintGeometry(FVector2f(static_cast<float>(Size.X), static_cast<float>(Size.Y)),
				FSlateLayoutTransform(FVector2f(static_cast<float>(Corner.X), static_cast<float>(Corner.Y)))),
			&Brush, ESlateDrawEffect::None, Tint);
	}

	FIntRect GetCell(int32 Column, int32 Row)
	{
		return FIntRect(Column * Cell, Row * Cell, (Column + 1) * Cell, (Row + 1) * Cell);
	}
}

int32 RPGTreeArt::GetNodeSize(ERPGUpgradeKind Kind)
{
	switch (Kind)
	{
	case ERPGUpgradeKind::Small: return 16;
	case ERPGUpgradeKind::Notable: return 22;
	default: return 28;
	}
}

void RPGTreeArt::DrawNodePart(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Atlas,
	ERPGUpgradeKind Kind, EPart Part, const FIntPoint& Center, int32 Scale, const FLinearColor& Tint)
{
	RPGTreeArtPrivate::Draw(Elements, Allotted, Layer, Atlas,
		RPGTreeArtPrivate::GetCell(static_cast<int32>(Kind), static_cast<int32>(Part)), Center, Scale, Tint);
}

void RPGTreeArt::DrawStatIcon(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Atlas, int32 Icon,
	const FIntPoint& Center, int32 Scale, const FLinearColor& Tint)
{
	using namespace RPGTreeArtPrivate;
	RPGTreeArtPrivate::Draw(Elements, Allotted, Layer, Atlas, GetCell(Icon % Columns, FirstIconRow + Icon / Columns), Center, Scale, Tint);
}

void RPGTreeArt::DrawEmblem(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Emblems, int32 Index,
	const FIntPoint& Center, const FLinearColor& Tint)
{
	using RPGTreeArtPrivate::Emblem;
	RPGTreeArtPrivate::Draw(Elements, Allotted, Layer, Emblems, FIntRect(Index * Emblem, 0, (Index + 1) * Emblem, Emblem), Center, 1, Tint);
}

FString RPGTreeArt::GetStatName(ERPGStat Stat)
{
	switch (Stat)
	{
	case ERPGStat::MaxHealth: return LOCTEXT("MaxHealth", "Health").ToString();
	case ERPGStat::MaxMana: return LOCTEXT("MaxMana", "Mana").ToString();
	case ERPGStat::ManaRegen: return LOCTEXT("ManaRegen", "Mana per second").ToString();
	case ERPGStat::SpellPower: return LOCTEXT("SpellPower", "Damage").ToString();
	case ERPGStat::CritChance: return LOCTEXT("CritChance", "Critical chance").ToString();
	case ERPGStat::CritDamage: return LOCTEXT("CritDamage", "Critical damage").ToString();
	case ERPGStat::CooldownReduction: return LOCTEXT("CooldownReduction", "Cooldown reduction").ToString();
	case ERPGStat::MoveSpeed: return LOCTEXT("MoveSpeed", "Move speed").ToString();
	case ERPGStat::Armor: return LOCTEXT("Armor", "Armor").ToString();
	case ERPGStat::Luck: return LOCTEXT("Luck", "Luck").ToString();
	case ERPGStat::AttackSpeed: return LOCTEXT("AttackSpeed", "Attack speed").ToString();
	case ERPGStat::LifeSteal: return LOCTEXT("LifeSteal", "Life steal").ToString();
	case ERPGStat::AreaSize: return LOCTEXT("AreaSize", "Size of attacks").ToString();
	case ERPGStat::SummonPower: return LOCTEXT("SummonPower", "Servant strength").ToString();
	case ERPGStat::AfflictionPower: return LOCTEXT("AfflictionPower", "Bleed, burn, poison").ToString();
	case ERPGStat::PotionPower: return LOCTEXT("PotionPower", "Strength of the flasks").ToString();
	case ERPGStat::HealthRegen: return LOCTEXT("HealthRegen", "Health per second").ToString();
	case ERPGStat::MaxStamina: return LOCTEXT("MaxStamina", "Stamina").ToString();
	case ERPGStat::StaminaRegen: return LOCTEXT("StaminaRegen", "Stamina comes back faster").ToString();
	case ERPGStat::PostureDamage: return LOCTEXT("PostureDamage", "Harm to enemy posture").ToString();
	case ERPGStat::Poise: return LOCTEXT("Poise", "Your own posture").ToString();
	default: return FString();
	}
}

bool RPGTreeArt::IsPercent(ERPGStat Stat)
{
	switch (Stat)
	{
	case ERPGStat::MaxHealth:
	case ERPGStat::MaxMana:
	case ERPGStat::ManaRegen:
	case ERPGStat::MoveSpeed:
	case ERPGStat::Armor:
	case ERPGStat::HealthRegen:
		return false;
	default:
		return true;
	}
}

FString RPGTreeArt::GetWeaponKind(ERPGWeaponFamily Family)
{
	switch (Family)
	{
	case ERPGWeaponFamily::Wand: return LOCTEXT("Wand", "Wands").ToString();
	case ERPGWeaponFamily::Greatsword: return LOCTEXT("Greatsword", "Greatswords").ToString();
	case ERPGWeaponFamily::SwordShield: return LOCTEXT("SwordShield", "Sword and shield").ToString();
	case ERPGWeaponFamily::Dagger: return LOCTEXT("Dagger", "Daggers").ToString();
	case ERPGWeaponFamily::Bell: return LOCTEXT("Bell", "Bells").ToString();
	case ERPGWeaponFamily::Scythe: return LOCTEXT("Scythe", "Scythes").ToString();
	case ERPGWeaponFamily::Bow: return LOCTEXT("Bow", "Bows").ToString();
	case ERPGWeaponFamily::Flask: return LOCTEXT("Flask", "Flasks").ToString();
	default: return FString();
	}
}

UActorComponent* RPGTreeArt::FindClassSource(const UWorld* World)
{
	const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
	if (!Player)
	{
		return nullptr;
	}
	const AActor* const Owners[] = { Player->GetPawn(), Player, Player->GetHUD() };
	for (const AActor* Owner : Owners)
	{
		if (!Owner)
		{
			continue;
		}
		for (UActorComponent* Component : Owner->GetComponents())
		{
			if (Cast<IRPGClassSource>(Component))
			{
				return Component;
			}
		}
	}
	return nullptr;
}

FIntPoint RPGTreeArt::GetCanvasSize(const FGeometry& Geometry)
{
	const FVector2f Size = FVector2f(Geometry.GetLocalSize()) / FRPGPanelCanvas::GetDesignScale(Geometry);
	return FIntPoint(FMath::FloorToInt32(Size.X), FMath::FloorToInt32(Size.Y));
}

FIntPoint RPGTreeArt::GetMouse(const FGeometry& Geometry, const FPointerEvent& MouseEvent)
{
	const FVector2f Local = FVector2f(Geometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition())) / FRPGPanelCanvas::GetDesignScale(Geometry);
	return FIntPoint(FMath::FloorToInt32(Local.X), FMath::FloorToInt32(Local.Y));
}

#undef LOCTEXT_NAMESPACE
