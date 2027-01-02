#include "Crafting/RPGMerge.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"

namespace RPGMergePrivate
{
	TArray<FName> ListHeads(const FRPGWandProps& Wand)
	{
		return Wand.Heads.Num() > 0 ? Wand.Heads : TArray<FName>{ Wand.LookId };
	}

	const FRPGSpellRow* FindAttack(const URPGDataSubsystem& Data, FName Head)
	{
		const FRPGItemRow* Base = Data.FindItem(Head);
		return Base ? Data.FindSpell(Base->Wand.SpellId) : nullptr;
	}

	FString GetAttackName(const URPGDataSubsystem& Data, FName Head)
	{
		const FRPGSpellRow* Attack = FindAttack(Data, Head);
		return Attack ? Attack->DisplayName : Head.ToString();
	}

	int32 CountOf(const TArray<FName>& Ids, FName Id)
	{
		int32 Count = 0;
		for (const FName& Other : Ids)
		{
			Count += Other == Id ? 1 : 0;
		}
		return Count;
	}

	/** Whether it can go off by itself beside another one. The player has one body, and it goes where the first attack takes it. */
	bool CanFollow(const FRPGSpellRow& Second, const FRPGSpellRow& Lead)
	{
		switch (Second.Shape)
		{
		case ERPGSpellShape::Blink:
		case ERPGSpellShape::Lunge:
		case ERPGSpellShape::Leap:
		case ERPGSpellShape::Guard:
			return false;
		case ERPGSpellShape::Beam:
		case ERPGSpellShape::Whirl:
		case ERPGSpellShape::Shield:
		case ERPGSpellShape::Shelter:
			return Second.Shape != Lead.Shape;
		default:
			return true;
		}
	}

	bool SuitsAny(const URPGDataSubsystem& Data, ERPGWandTrait Trait, const TArray<FName>& Heads)
	{
		return Heads.ContainsByPredicate([&Data, Trait](const FName& Head)
		{
			const FRPGSpellRow* Attack = FindAttack(Data, Head);
			return Attack && RPGWandCraft::Suits(Trait, *Attack);
		});
	}

	FString GetPartName(const URPGDataSubsystem& Data, FName Id)
	{
		const FRPGTrophyRow* Part = Id.IsNone() ? nullptr : Data.FindTrophy(Id);
		return Part ? Part->Name : FString();
	}
}

RPGMerge::FOffer RPGMerge::ListOffer(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second)
{
	FOffer Offer;
	Offer.FirstHeads = RPGMergePrivate::ListHeads(First.Wand);
	Offer.SecondHeads = RPGMergePrivate::ListHeads(Second.Wand);
	const auto AddHeart = [&Data, &Offer](FName Id)
	{
		const FRPGTrophyRow* Heart = Id.IsNone() ? nullptr : Data.FindTrophy(Id);
		for (const FName& Single : Heart && Heart->IsMixed() ? Heart->MadeOf : TArray<FName>{ Id })
		{
			if (Heart)
			{
				Offer.Hearts.AddUnique(Single);
			}
		}
	};
	for (const FRPGItemRow* Weapon : { &First, &Second })
	{
		for (const ERPGWandTrait Trait : Weapon->Wand.Traits)
		{
			Offer.Traits.AddUnique(Trait);
		}
		if (!Weapon->Wand.Grip.IsNone())
		{
			Offer.Grips.AddUnique(Weapon->Wand.Grip);
		}
		for (const FName& Piece : Weapon->Wand.Pieces)
		{
			if (!Piece.IsNone())
			{
				Offer.Pieces.AddUnique(Piece);
			}
		}
		AddHeart(Weapon->Wand.Heart);
	}
	// Every pair of them
	const TArray<FName> Pure = Offer.Hearts;
	for (int32 A = 0; A < Pure.Num(); ++A)
	{
		for (int32 B = A + 1; B < Pure.Num(); ++B)
		{
			if (const FRPGTrophyRow* Mixed = RPGBond::FindMixedHeart(Data, Pure[A], Pure[B]))
			{
				Offer.Hearts.Add(Mixed->Id);
			}
		}
	}
	return Offer;
}

RPGMerge::FPlan RPGMerge::Suggest(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, FName Bond)
{
	using namespace RPGMergePrivate;

	const FOffer Offer = ListOffer(Data, First, Second);
	FPlan Plan;
	Plan.Bond = Bond;
	Plan.Graft = RPGBond::ThirdBlow;
	Plan.Heads = { Offer.FirstHeads[0], Offer.SecondHeads[0] };
	const FRPGSpellRow* Lead = FindAttack(Data, Plan.Heads[0]);
	const FRPGSpellRow* Follower = FindAttack(Data, Plan.Heads[1]);
	if (Bond == RPGBond::Twinned && Lead && Follower && !CanFollow(*Follower, *Lead) && CanFollow(*Lead, *Follower))
	{
		Plan.Heads.Swap(0, 1);
	}
	// A merged weapon that was fused of two goes on as three, when the bond holds as many and nobody has chosen yet.
	const FRPGBondRow* Row = RPGBond::FindBond(Bond);
	if (Row && Bond == RPGBond::Fused && Row->Heads > 2 && Offer.FirstHeads.Num() + Offer.SecondHeads.Num() == 3)
	{
		Plan.Heads = Offer.FirstHeads;
		Plan.Heads.Append(Offer.SecondHeads);
	}
	Plan.Grip = Offer.Grips.Num() > 0 ? Offer.Grips[0] : FName();
	Plan.Heart = Offer.Hearts.Num() > 0 ? Offer.Hearts[0] : FName();
	Plan.Pieces.SetNum(3);
	TArray<FName> Spare = Offer.Pieces;
	for (int32 Blow = 1; Blow <= 3; ++Blow)
	{
		const FName Own = First.Wand.GetPiece(Blow);
		Plan.Pieces[Blow - 1] = Own;
		Spare.Remove(Own);
	}
	for (FName& Piece : Plan.Pieces)
	{
		if (Piece.IsNone() && Spare.Num() > 0)
		{
			Piece = Spare[0];
			Spare.RemoveAt(0);
		}
	}

	FRPGWandProps Trial;
	Trial.Bond = Bond;
	Trial.Heads = Plan.Heads;
	Trial.Heart = Plan.Heart;
	Trial.Rank = FMath::Max3(1, First.Wand.Rank, Second.Wand.Rank);
	const int32 Most = FMath::RoundToInt(RPGBond::Rule(TEXT("MostTraits")));
	for (const ERPGWandTrait Trait : Offer.Traits)
	{
		if (Trial.Traits.Num() < Most && SuitsAny(Data, Trait, Plan.Heads))
		{
			Trial.Traits.Add(Trait);
			if (RPGBond::GetStrain(Data, Trial) > RPGBond::GetBearing(Trial.Rank))
			{
				Trial.Traits.Pop();
			}
		}
	}
	Plan.Traits = Trial.Traits;
	return Plan;
}

bool RPGMerge::Make(const URPGDataSubsystem& Data, const FRPGItemRow& First, const FRPGItemRow& Second, const FPlan& Plan, FResult& OutResult, FString* OutProblem)
{
	using namespace RPGMergePrivate;

	const auto Fail = [OutProblem](const FString& Reason)
	{
		if (OutProblem)
		{
			*OutProblem = Reason;
		}
		return false;
	};
	if (First.Wand.Family != Second.Wand.Family)
	{
		return Fail(FString::Printf(TEXT("A %s and a %s have nothing to say to each other."), RPGClasses::GetWeaponNoun(First.Wand.Family), RPGClasses::GetWeaponNoun(Second.Wand.Family)));
	}
	const FRPGBondRow* Bond = RPGBond::FindBond(Plan.Bond);
	if (!Bond)
	{
		return Fail(TEXT("Choose how the two are held together."));
	}

	// The heads: some of each, no more than there are, and no more than the bond holds.
	const FOffer Offer = ListOffer(Data, First, Second);
	TArray<FName> All = Offer.FirstHeads;
	All.Append(Offer.SecondHeads);
	if (Plan.Heads.Num() > Bond->Heads)
	{
		return Fail(FString::Printf(TEXT("%s holds %s heads."), *Bond->Name, Bond->Heads == 2 ? TEXT("two") : TEXT("three")));
	}
	const bool bKnown = !Plan.Heads.ContainsByPredicate([&](const FName& Head) { return CountOf(Plan.Heads, Head) > CountOf(All, Head) || !FindAttack(Data, Head); });
	const bool bOfFirst = Plan.Heads.ContainsByPredicate([&Offer](const FName& Head) { return Offer.FirstHeads.Contains(Head); });
	const bool bOfSecond = Plan.Heads.ContainsByPredicate([&Offer](const FName& Head) { return Offer.SecondHeads.Contains(Head); });
	if (Plan.Heads.Num() < 2 || !bKnown || !bOfFirst || !bOfSecond)
	{
		return Fail(TEXT("It needs a head of each."));
	}
	const FRPGSpellRow& Lead = *FindAttack(Data, Plan.Heads[0]);
	const FRPGSpellRow& Follower = *FindAttack(Data, Plan.Heads[1]);
	if (Plan.Bond != RPGBond::Fused && Lead.Id == Follower.Id)
	{
		return Fail(TEXT("They do the same. Only fused does that make something new."));
	}
	if (Plan.Bond == RPGBond::Twinned && !CanFollow(Follower, Lead))
	{
		return Fail(CanFollow(Lead, Follower) ? FString::Printf(TEXT("%s moves you. It has to lead."), *Follower.DisplayName)
			: FString(TEXT("Both want your whole body. They cannot go off together.")));
	}

	FResult Result;
	FRPGItemRow& Row = Result.Weapon;
	FRPGWandProps& Wand = Row.Wand;
	const FRPGItemRow* LeadBase = Data.FindItem(Plan.Heads[0]);
	const FRPGItemRow* OtherBase = Data.FindItem(Plan.Heads[1]);
	Row.Type = ERPGItemType::Staff;
	Row.Rarity = FMath::Max(First.Rarity, Second.Rarity);
	Row.GoldValue = First.GoldValue + Second.GoldValue;
	Wand.Family = First.Wand.Family;
	Wand.Parents = { First.Id, Second.Id };
	Wand.LookId = Plan.Heads[0];
	Wand.NameFront = Plan.Heads[0] == Plan.Heads[1] ? FString(TEXT("Two-Headed")) : LeadBase->Wand.NameFront;
	Wand.NameBack = OtherBase->Wand.NameBack;
	Row.DisplayName = FString::Printf(TEXT("%s %s"), *Wand.NameFront, *Wand.NameBack).TrimStartAndEnd();
	Row.Description = FString::Printf(TEXT("%s and %s, %s with something that used to be inside someone."), *LeadBase->DisplayName, *OtherBase->DisplayName, *Bond->Name.ToLower());

	// Nothing is stronger for having been merged: it has the rank of the better one.
	Wand.Rank = FMath::Max3(1, First.Wand.Rank, Second.Wand.Rank);
	Wand.Bond = Plan.Bond;
	Wand.Graft = Plan.Graft;
	Wand.Heads = Plan.Heads;
	for (const ERPGWandTrait Trait : Plan.Traits)
	{
		if (Offer.Traits.Contains(Trait) && SuitsAny(Data, Trait, Plan.Heads))
		{
			Wand.Traits.AddUnique(Trait);
		}
	}
	const FRPGCatalystRow* Catalyst = RPGBond::FindCatalyst(Plan.Catalyst);
	if (Catalyst)
	{
		if (!Catalyst->Traits.Contains(Plan.CatalystTrait) || Wand.Has(Plan.CatalystTrait) || !SuitsAny(Data, Plan.CatalystTrait, Plan.Heads))
		{
			return Fail(TEXT("The catalyst would do nothing here. Choose what it gives."));
		}
		Wand.Catalyst = Plan.Catalyst;
		Wand.Traits.Add(Plan.CatalystTrait);
	}
	if (Wand.Traits.Num() > FMath::RoundToInt(RPGBond::Rule(TEXT("MostTraits"))))
	{
		return Fail(TEXT("Three traits at most."));
	}
	Wand.Grip = Offer.Grips.Contains(Plan.Grip) ? Plan.Grip : Offer.Grips.Num() > 0 ? Offer.Grips[0] : FName();
	Wand.Heart = Offer.Hearts.Contains(Plan.Heart) ? Plan.Heart : FName();
	Wand.Pieces.SetNum(3);
	for (int32 Blow = 0; Blow < 3; ++Blow)
	{
		Wand.Pieces[Blow] = Plan.Pieces.IsValidIndex(Blow) && Offer.Pieces.Contains(Plan.Pieces[Blow]) ? Plan.Pieces[Blow] : FName();
	}
	Wand.Finish = Plan.Finish;
	Wand.Skill = Plan.Skill;

	// What stays behind. Parts are never used up, so they leave nothing.
	TArray<FString> LeftHeads;
	TArray<FName> Taken = Plan.Heads;
	for (const FName& Head : All)
	{
		if (Taken.RemoveSingle(Head) == 0)
		{
			LeftHeads.Add(GetAttackName(Data, Head));
		}
	}
	int32 LeftTraits = 0;
	for (const ERPGWandTrait Trait : Offer.Traits)
	{
		if (!Wand.Has(Trait))
		{
			++LeftTraits;
			Result.Lost.Add(RPGWandCraft::GetTraitName(Trait));
		}
	}
	Result.Lost.Insert(LeftHeads, 0);
	for (const FName& Piece : Offer.Pieces)
	{
		if (!Wand.Pieces.Contains(Piece))
		{
			Result.Lost.Add(GetPartName(Data, Piece));
		}
	}
	const FRPGTrophyRow* Heart = Wand.Heart.IsNone() ? nullptr : Data.FindTrophy(Wand.Heart);
	for (const FName& Id : Offer.Hearts)
	{
		const FRPGTrophyRow* Other = Data.FindTrophy(Id);
		if (Other && !Other->IsMixed() && Id != Wand.Heart && !(Heart && Heart->MadeOf.Contains(Id)))
		{
			Result.Lost.Add(Other->Name);
		}
	}
	Result.Melted = FMath::RoundToInt(RPGBond::Rule(TEXT("LeftHead")) * LeftHeads.Num() + RPGBond::Rule(TEXT("LeftTrait")) * LeftTraits);
	Result.Melted = FMath::Clamp(Result.Melted, 0, FMath::Max(0, RPGBond::GetMeltWorth(Data, First) + RPGBond::GetMeltWorth(Data, Second) - 1));
	Wand.Melted = Result.Melted;

	RPGWandCraft::Sanitize(Row);
	RPGBond::WorkOut(Data, Row);
	if (!RPGSpellFusion::BuildFromId(Data, Wand.SpellId, Result.Attack))
	{
		return Fail(TEXT("They refuse."));
	}
	Result.Strain = RPGBond::GetStrain(Data, Wand);
	Result.Bears = RPGBond::GetBearing(Wand.Rank);
	if (Result.Strain - Result.Bears > FMath::RoundToInt(RPGBond::Rule(TEXT("MostOver"))))
	{
		return Fail(TEXT("Too much. It would break in your hands."));
	}

	const TArray<FName> Before = ListHeads(First.Wand);
	for (const FName& Head : Plan.Heads)
	{
		if (CountOf(Plan.Heads, Head) > CountOf(Before, Head))
		{
			Result.Gained.AddUnique(GetAttackName(Data, Head));
		}
	}
	for (const ERPGWandTrait Trait : Wand.Traits)
	{
		if (!First.Wand.Has(Trait))
		{
			Result.Gained.Add(RPGWandCraft::GetTraitName(Trait));
		}
	}
	if (Heart && Wand.Heart != First.Wand.Heart)
	{
		Result.Gained.Add(Heart->Name);
	}
	for (const FName& Piece : Wand.Pieces)
	{
		if (!Piece.IsNone() && !First.Wand.Pieces.Contains(Piece))
		{
			Result.Gained.Add(GetPartName(Data, Piece));
		}
	}
	OutResult = MoveTemp(Result);
	return true;
}
