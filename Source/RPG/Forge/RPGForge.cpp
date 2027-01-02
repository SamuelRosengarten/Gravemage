#include "Forge/RPGForge.h"

#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"
#include "Forge/RPGForgeComponent.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGCombo.h"
#include "Magic/RPGSpellCombat.h"

namespace
{
	const FRPGTrophyRow* FindIn(const URPGDataSubsystem& Data, FName Id, ERPGPartSlot Slot)
	{
		const FRPGTrophyRow* Row = Id.IsNone() ? nullptr : Data.FindTrophy(Id);
		return Row && Row->Slot == Slot ? Row : nullptr;
	}

	URPGForgeComponent* FindForge(const AActor* Player)
	{
		return Player ? Player->FindComponentByClass<URPGForgeComponent>() : nullptr;
	}
}

FName RPGForge::GetOwnAttack(const AActor* Player, const FRPGItemRow& Weapon)
{
	const URPGForgeComponent* Forge = Weapon.Wand.Bond == RPGBond::Chained || Weapon.Wand.Bond == RPGBond::Grafted ? FindForge(Player) : nullptr;
	return Forge ? Forge->GetOwnAttack(Weapon) : Weapon.Wand.SpellId;
}

bool RPGForge::IsGraftAwake(const AActor* Player, const FRPGItemRow& Weapon)
{
	const URPGForgeComponent* Forge = Weapon.Wand.Bond == RPGBond::Grafted ? FindForge(Player) : nullptr;
	return Forge && Forge->IsGraftAwake(Weapon);
}

void RPGForge::NoteOwnAttack(const AActor* Player, const FRPGItemRow& Weapon)
{
	if (URPGForgeComponent* Forge = FindForge(Player))
	{
		Forge->NoteOwnAttack(Weapon);
	}
}

float RPGForge::GetBondStamina(const FRPGWandProps& Weapon)
{
	const FRPGBondRow* Bond = RPGBond::FindBond(Weapon.Bond);
	return Bond ? Bond->Stamina : 0.f;
}

const FRPGSpellRow* RPGForge::FindTwin(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, float& OutPower)
{
	const FRPGBondRow* Bond = Weapon.Bond == RPGBond::Twinned ? RPGBond::FindBond(Weapon.Bond) : nullptr;
	const TArray<FName> Attacks = Bond ? RPGBond::GetAttacks(Data, Weapon) : TArray<FName>();
	OutPower = Bond ? Bond->Second : 0.f;
	return Attacks.Num() > 1 ? Data.FindSpell(Attacks[1]) : nullptr;
}

const FRPGTrophyRow* RPGForge::FindGrip(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon)
{
	return FindIn(Data, Weapon.Grip, ERPGPartSlot::Grip);
}

const FRPGTrophyRow* RPGForge::FindHeart(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon)
{
	return FindIn(Data, Weapon.Heart, ERPGPartSlot::Heart);
}

const FRPGTrophyRow* RPGForge::FindPiece(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow)
{
	return FindIn(Data, Weapon.GetPiece(Blow), ERPGPartSlot::Blow);
}

void RPGForge::ShapeBlow(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow, bool bDash, FRPGBlowRow& Row)
{
	if (const FRPGTrophyRow* Grip = FindGrip(Data, Weapon))
	{
		Row.Time *= Grip->Tempo;
		Row.WindUp *= Grip->Tempo;
		Row.Stamina *= Grip->Tempo;
		Row.Damage *= Grip->Damage * (bDash ? Grip->Dash : 1.f);
		Row.Reach *= Grip->Reach;
		Row.Radius *= FMath::Sqrt(Grip->Reach);
		Row.Knockback *= Grip->Push;
	}
	if (const FRPGCurseRow* Curse = RPGBond::FindCurse(Weapon.Curse))
	{
		Row.Stamina *= 1.f + Curse->Stamina * Weapon.CurseDepth;
	}
	static const FName Heavy(TEXT("Heavy"));
	if (const FRPGTrophyRow* Piece = FindPiece(Data, Weapon, Blow); Piece && Piece->Nature == Heavy)
	{
		constexpr float Wider = 1.33f;
		Row.Reach *= FMath::Sqrt(Wider);
		Row.Arc = FMath::Min(360.f, Row.Arc * Wider);
		Row.Radius *= Wider;
		Row.Knockback *= 1.25f;
	}
}

void RPGForge::Dress(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, FRPGSpellCast& Spell)
{
	const FRPGTrophyRow* Grip = FindGrip(Data, Weapon);
	Spell.CritChance += Grip ? Grip->Crit : 0.f;
	if (const FRPGTrophyRow* Heart = FindHeart(Data, Weapon))
	{
		Spell.Row.Element = Heart->Element;
		Spell.Row.Color = Heart->Color * 4.f;
		Spell.Look = FRPGFXLook(Heart->Element, Heart->Color * 4.f);
	}
}

TArray<FName> RPGForge::GetNatures(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 Blow)
{
	TArray<FName> Natures;
	for (const FRPGTrophyRow* Part : { FindPiece(Data, Weapon, Blow), FindHeart(Data, Weapon) })
	{
		if (Part && !Part->Nature.IsNone())
		{
			Natures.AddUnique(Part->Nature);
		}
	}
	return Natures;
}

TConstArrayView<RPGForge::FReaction> RPGForge::GetReactions()
{
	static const TArray<FReaction> All = {
		{ TEXT("Shatter"), { TEXT("Frost") }, { TEXT("Heavy"), TEXT("Toll") }, TEXT("Shatter"), TEXT("Whoever is chilled bursts into splinters that cut the others.") },
		{ TEXT("Firedamp"), { TEXT("Spore") }, { TEXT("Fire") }, TEXT("Firedamp"), TEXT("The cloud of spores explodes.") },
		{ TEXT("LiveWater"), { TEXT("Wet") }, { TEXT("Lightning") }, TEXT("Live water"), TEXT("Lightning runs through the puddle and everyone in it.") },
		{ TEXT("BlackIce"), { TEXT("Wet") }, { TEXT("Frost") }, TEXT("Black ice"), TEXT("The puddle freezes, and they slip and fall.") },
		{ TEXT("Feast"), { TEXT("Bleed") }, { TEXT("Bite") }, TEXT("Feast"), TEXT("You are healed by what you tear out of them.") },
		{ TEXT("Quartered"), { TEXT("Bind") }, { TEXT("Heavy") }, TEXT("Quartered"), TEXT("Whoever is held is torn apart: a third more harm.") },
		{ TEXT("Harvest"), { TEXT("Pull"), TEXT("Void") }, {}, TEXT("Gathered harvest"), TEXT("The third blow is stronger for everyone it finds together.") },
		{ TEXT("LastBell"), { TEXT("Guard") }, { TEXT("Toll") }, TEXT("Last bell"), TEXT("Your ward bursts outwards.") },
		{ TEXT("Pinned"), { TEXT("Pierce") }, { TEXT("Bind") }, TEXT("Pinned"), TEXT("Arrows and crows nail them to the ground.") },
		{ TEXT("Obsession"), {}, {}, TEXT("Obsession"), TEXT("The same piece three times: the third blow does it almost twice as strongly.") },
	};
	return All;
}

const RPGForge::FReaction* RPGForge::FindReactionRow(FName Id)
{
	return GetReactions().FindByPredicate([Id](const FReaction& Row) { return Row.Id == Id; });
}

FName RPGForge::FindReaction(const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, int32 First, int32 Then)
{
	static const FName Obsession(TEXT("Obsession"));
	if (Then == Blows && !Weapon.GetPiece(1).IsNone() && Weapon.GetPiece(1) == Weapon.GetPiece(2) && Weapon.GetPiece(2) == Weapon.GetPiece(3))
	{
		return Obsession;
	}
	const TArray<FName> Before = GetNatures(Data, Weapon, First);
	const TArray<FName> After = GetNatures(Data, Weapon, Then);
	for (const FReaction& Row : GetReactions())
	{
		const bool bFirst = Row.First.ContainsByPredicate([&Before](FName Nature) { return Before.Contains(Nature); });
		const bool bThen = Row.Then.IsEmpty() ? Then == Blows : Row.Then.ContainsByPredicate([&After](FName Nature) { return After.Contains(Nature); });
		if (bFirst && bThen)
		{
			return Row.Id;
		}
	}
	return NAME_None;
}

void RPGForge::Sanitize(const URPGDataSubsystem& Data, FRPGWandProps& Weapon)
{
	Weapon.Grip = FindGrip(Data, Weapon) ? Weapon.Grip : FName();
	Weapon.Heart = FindHeart(Data, Weapon) ? Weapon.Heart : FName();
	if (!Weapon.Pieces.IsEmpty())
	{
		Weapon.Pieces.SetNum(Blows);
		for (FName& Piece : Weapon.Pieces)
		{
			Piece = FindIn(Data, Piece, ERPGPartSlot::Blow) ? Piece : FName();
		}
	}
}
