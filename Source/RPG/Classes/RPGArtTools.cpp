#include "Classes/RPGArtTools.h"

#include "Classes/RPGClassArt.h"
#include "Components/CapsuleComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandFX.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGMeleeComponent.h"
#include "Magic/RPGSpellFXManager.h"
#include "Player/RPGMageCharacter.h"

namespace RPGArtPrivate
{
	/** What the belt makes of a strike, see StrikePower in RPGWandBeltComponent.cpp. */
	constexpr float StrikePower = 1.2f;
	/** For a player without a weapon. */
	constexpr float BareHands = 10.f;
	/** Cosine between the back of somebody and the one who stands there. As for the blows, see RPGSpellCombat.cpp. */
	constexpr double BehindDot = 0.3;
	constexpr float CircleSpeed = 1.9f;

	static ARPGFXField* FindField(const ARPGMageCharacter& Player)
	{
		ARPGFXField* Field = ARPGFXField::Get(&Player);
		return Field && Field->HasArt() ? Field : nullptr;
	}
}

float RPGArt::GetBlow(const ARPGMageCharacter& Player)
{
	using namespace RPGArtPrivate;

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Player);
	const IRPGSpellSource* Belt = nullptr;
	for (UActorComponent* Component : Player.GetComponents())
	{
		Belt = Belt ? Belt : Cast<IRPGSpellSource>(Component);
	}
	const FRPGSpellSlotView Slot = Belt ? Belt->GetSpellSlot(RPGWandBelt::Strike) : FRPGSpellSlotView();
	const FRPGSpellRow* Strike = Data && !Slot.bEmpty ? Data->FindSpell(Slot.SpellId) : nullptr;
	const FRPGItemRow* Weapon = Strike ? Data->FindItem(Slot.WandId) : nullptr;
	if (!Strike)
	{
		return BareHands;
	}
	float Share = 1.f;
	const FRPGComboRow* Combo = RPGCombo::Find(Strike->Family);
	if (Combo && Combo->Blows.Num() > 0)
	{
		Share = 0.f;
		for (const FRPGBlowRow& Blow : Combo->Blows)
		{
			Share += Blow.Damage * FMath::Max(1, Blow.Hits) / Combo->Blows.Num();
		}
	}
	const float Power = Player.GetStats()->GetStat(ERPGStat::SpellPower) + (Weapon ? Weapon->Stats.FindRef(ERPGStat::SpellPower) : 0.f);
	return Strike->Damage * StrikePower * Share * FMath::Max(0.1f, Power);
}

FRPGSpellRow RPGArt::MakeRow(const URPGClassArt& Art, ERPGSpellShape Shape, ERPGElement Element)
{
	FRPGSpellRow Row;
	Row.Id = Art.GetRow().Id;
	Row.DisplayName = Art.GetRow().DisplayName;
	Row.Family = RPGClasses::GetFamily(Art.GetPlayer());
	Row.Shape = Shape;
	Row.Element = Element;
	Row.Color = FRPGFXLook::ElementColor(Element);
	return Row;
}

FRPGSpellCast RPGArt::MakeCast(const URPGClassArt& Art, const FRPGSpellRow& Row, float Blows, ERPGBlowKind Kind, ERPGBlowWeight Weight)
{
	const ARPGMageCharacter* Player = Art.GetPlayer();
	FRPGSpellCast Attack;
	Attack.Row = Row;
	if (!Player)
	{
		return Attack;
	}
	const URPGStatsComponent* Stats = Player->GetStats();
	Attack.Row = RPGSpellFusion::ScaleArea(Row, FMath::Max(0.3f, 1.f + Stats->GetStat(ERPGStat::AreaSize)));
	Attack.Row.Damage = GetBlow(*Player);
	Attack.Look = RPGWandFX::MakeLook(Attack.Row);
	// Not the weapon: nothing that asks who has killed may take it for a blow of the chain.
	Attack.WandId = Art.GetRow().Id;
	Attack.Caster = Art.GetPlayer();
	Attack.SpellPower = Blows;
	Attack.CritChance = FMath::Clamp(Stats->GetStat(ERPGStat::CritChance), 0.f, 1.f);
	Attack.CritDamage = FMath::Max(1.f, Stats->GetStat(ERPGStat::CritDamage));
	Attack.AfflictionPower = Stats->GetStat(ERPGStat::AfflictionPower);
	RPGCombo::Dress(Attack);
	Attack.Kind = Kind;
	Attack.Weight = Weight;
	Attack.PostureScale = FMath::Max(0.1f, 1.f + Stats->GetStat(ERPGStat::PostureDamage));
	return Attack;
}

bool RPGArt::IsOwn(const URPGClassArt& Art, const FRPGDamageInfo& Info)
{
	return Info.SourceId == Art.GetRow().Id;
}

bool RPGArt::IsRealBlow(const URPGClassArt& Art, const FRPGDamageInfo& Info)
{
	// What burns or bleeds copies the blow that caused it, but it never pushes.
	return Info.Posture > 0.f && !Info.Knockback.IsNearlyZero() && !IsOwn(Art, Info);
}

URPGMeleeComponent* RPGArt::GetMelee(const ARPGMageCharacter& Player)
{
	return Player.FindComponentByClass<URPGMeleeComponent>();
}

bool RPGArt::IsFallen(const ARPGMageCharacter& Player)
{
	return !Player.GetHealth()->IsAlive() || Player.GetHealth()->IsBroken();
}

void RPGArt::FillHands(ARPGMageCharacter& Player, float WalkScale)
{
	// Anything below 1 counts as busy, see ARPGMageCharacter::IsHindered.
	Player.SetDrinkScale(FMath::Min(WalkScale, 0.99f));
}

void RPGArt::FreeHands(ARPGMageCharacter& Player)
{
	Player.SetDrinkScale(1.f);
}

bool RPGArt::IsBehind(const AActor& Victim, const FVector& Attacker)
{
	const FVector Way = (Victim.GetActorLocation() - Attacker).GetSafeNormal2D();
	return FVector::DotProduct(Way, Victim.GetActorForwardVector()) > RPGArtPrivate::BehindDot;
}

FVector RPGArt::GetWayOfHarm(const FRPGDamageInfo& Info, const FVector& Center)
{
	// As the shield does it: enemies name the point of the body that they hit, and what comes from above is judged by where it pushes.
	const FVector From = Info.HitLocation.IsNearlyZero() ? FVector::ZeroVector : (Info.HitLocation - Center).GetSafeNormal2D();
	return From.IsNearlyZero() ? -Info.Knockback.GetSafeNormal2D() : From;
}

FVector RPGArt::GetAimedGround(const ARPGMageCharacter& Player, float Range)
{
	const FVector Offset = ((Player.GetAimPoint() - Player.GetActorLocation()) * FVector(1.0, 1.0, 0.0)).GetClampedToMaxSize(Range);
	return RPGTerrain::Drop(&Player, GetFeet(Player) + Offset);
}

FVector RPGArt::GetFeet(const ARPGMageCharacter& Player)
{
	return Player.GetActorLocation() - FVector(0.0, 0.0, Player.GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
}

void RPGArt::Cue(const ARPGMageCharacter& Player, const TCHAR* Name)
{
	URPGEventSubsystem::PlayCue(&Player, Name);
}

void RPGArt::Ring(const ARPGMageCharacter& Player, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Seconds)
{
	if (ARPGFXField* Field = RPGArtPrivate::FindField(Player))
	{
		RPGFX::Shockwave(*Field, Ground, Radius, Look, Seconds);
		Field->FlashLight(Ground + FVector(0.0, 0.0, 80.0), Look.LightColor(), 260.f, Radius * 3.f, Seconds);
	}
}

void RPGArt::Glitter(const ARPGMageCharacter& Player, const FRPGFXLook& Look, int32 Number)
{
	if (ARPGFXField* Field = RPGArtPrivate::FindField(Player))
	{
		RPGFX::Glitter(*Field, Player.GetActorLocation(), FVector(45.0, 45.0, 60.0), Number, Look, 0.35f);
	}
}

FRPGFXHandle RPGArt::Circle(const ARPGMageCharacter& Player, ERPGFXSheet Sheet, const FRPGFXLook& Look, float Size, float Radius, float Height, int32 Place, int32 Places)
{
	ARPGFXField* Field = RPGArtPrivate::FindField(Player);
	if (!Field)
	{
		return FRPGFXHandle();
	}
	FRPGFXSprite Light;
	Light.Sheet = Sheet;
	Light.SetLook(Look);
	Light.SetSize(Size);
	Light.SetFrames(0, 16, 18.f);
	Light.FramePhase = 5 * Place;
	Light.Follow = Player.GetRootComponent();
	Light.Location = FVector(0.0, 0.0, Height);
	// Sway and Orbit are the two axes of an ellipse. It is round on the ground, and the camera makes it flat.
	Light.Sway = FVector(Radius, 0.0, 0.0);
	Light.Orbit = FVector(0.0, Radius, 0.0);
	Light.SwayRate = RPGArtPrivate::CircleSpeed;
	Light.SwayPhase = UE_TWO_PI * Place / FMath::Max(1, Places);
	Light.Lifetime = 0.f;
	Light.FadeIn = 0.15f;
	Light.Glow = 1.5f;
	Light.Cover = 0.5f;
	Light.Importance = ERPGFXImportance::Key;
	return Field->Spawn(Light);
}

void RPGArt::EndCircle(const ARPGMageCharacter& Player, FRPGFXHandle& Handle)
{
	if (ARPGFXField* Field = ARPGFXField::Get(&Player))
	{
		Field->Release(Handle, 0.2f);
	}
	Handle = FRPGFXHandle();
}
