#include "Crafting/RPGSpellFusion.h"

#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"

namespace RPGSpellFusionRules
{
	const TCHAR* const IdPrefix = TEXT("Fused-");

	/** One cast does the work of several, so it costs less mana than casting them all. */
	constexpr float ManaDiscount = 0.85f;
	/** A mage of the courtyard has little more than 100. */
	constexpr float MaxManaCost = 90.f;

	constexpr float SlowestCooldownShare = 0.7f;
	constexpr float OtherCooldownShare = 0.1f;
	constexpr float GiantCooldown = 0.2f;

	/** Damage of the carrier with one payload, and more for a second one. */
	constexpr float CarrierDamage = 1.4f;
	constexpr float CarrierDamagePerExtra = 0.3f;
	constexpr float CarrierSize = 1.2f;
	constexpr float CarrierSizePerExtra = 0.12f;
	constexpr float PayloadDamage = 1.1f;
	constexpr float MaxCarrierWeight = 3.f;
	constexpr float MaxPayloadWeight = 2.2f;
	/** No blow gives back more of its harm than this, docs/POWER.md. */
	constexpr float MostLifeSteal = 0.03f;
	/** Fused attacks gather for a moment before they leave the wand. */
	constexpr float MinCastTime = 0.14f;

	struct FPart
	{
		const FRPGSpellRow* Base = nullptr;
		int32 Copies = 1;
	};

	/** The lowest rank carries the others. */
	int32 GetCarrierRank(ERPGSpellShape Shape)
	{
		switch (Shape)
		{
		case ERPGSpellShape::Blink: return 0;
		case ERPGSpellShape::Shield: return 1;
		case ERPGSpellShape::Guard: return 2;
		case ERPGSpellShape::Leap: return 3;
		case ERPGSpellShape::Lunge: return 4;
		case ERPGSpellShape::Shelter: return 5;
		case ERPGSpellShape::GroundArea: return 6;
		case ERPGSpellShape::Mark: return 7;
		case ERPGSpellShape::Whirl: return 8;
		case ERPGSpellShape::Slam: return 9;
		case ERPGSpellShape::Swing: return 10;
		case ERPGSpellShape::Projectile: return 11;
		case ERPGSpellShape::Beam: return 12;
		case ERPGSpellShape::Chain: return 13;
		default: return 14;
		}
	}

	/** Goes off without a wind-up, because it saves the player or carries them away. */
	bool IsInstant(ERPGSpellShape Shape)
	{
		return Shape == ERPGSpellShape::Blink || Shape == ERPGSpellShape::Shield || Shape == ERPGSpellShape::Guard || Shape == ERPGSpellShape::Lunge
			|| Shape == ERPGSpellShape::Shelter;
	}

	bool IsBombardment(const FRPGSpellRow& Row)
	{
		return Row.Shape == ERPGSpellShape::GroundArea && Row.Count > 1;
	}

	bool IsFurrow(const FRPGSpellRow& Row)
	{
		return Row.Shape == ERPGSpellShape::Projectile && Row.Path == ERPGSpellPath::Furrow;
	}

	bool CarriesBefore(const FPart& A, const FPart& B)
	{
		const int32 RankA = GetCarrierRank(A.Base->Shape);
		const int32 RankB = GetCarrierRank(B.Base->Shape);
		if (RankA != RankB)
		{
			return RankA < RankB;
		}
		// Meteors fall into a rift, not the other way around.
		const bool bBombardmentA = IsBombardment(*A.Base);
		if (bBombardmentA != IsBombardment(*B.Base))
		{
			return !bBombardmentA;
		}
		// What runs along the ground can throw things out all the way.
		const bool bFurrowA = IsFurrow(*A.Base);
		if (bFurrowA != IsFurrow(*B.Base))
		{
			return bFurrowA;
		}
		if (A.Base->Damage != B.Base->Damage)
		{
			return A.Base->Damage > B.Base->Damage;
		}
		return A.Base->Id.ToString() < B.Base->Id.ToString();
	}

	void SortIds(TArray<FName>& Ids)
	{
		Ids.Sort([](const FName& A, const FName& B) { return A.ToString() < B.ToString(); });
	}

	FName MakeId(const TArray<FName>& Ingredients)
	{
		FString Id = IdPrefix;
		for (int32 Index = 0; Index < Ingredients.Num(); ++Index)
		{
			if (Index > 0)
			{
				Id += TEXT("+");
			}
			Id += Ingredients[Index].ToString();
		}
		return FName(*Id);
	}

	/** Takes the word in front off and returns it. None for a simple spell. */
	FName TakePrefix(FString& Id)
	{
		for (const FName& Word : { RPGBond::Fused, RPGBond::Chained, RPGBond::Grafted, RPGBond::Twinned })
		{
			if (Id.RemoveFromStart(Word.ToString() + TEXT("-")))
			{
				return Word;
			}
		}
		return NAME_None;
	}

	/** Whether every ingredient of the recipe is in the spell, counting repeats. */
	bool ContainsRecipe(TArray<FName> Ingredients, const FRPGFusionRow& Recipe)
	{
		for (const FName& Id : Recipe.Ingredients)
		{
			if (Ingredients.RemoveSingle(Id) == 0)
			{
				return false;
			}
		}
		return Recipe.Ingredients.Num() > 1;
	}

	/** An exact recipe, or the pair inside three spells whose twist stays alive. */
	const FRPGFusionRow* FindTwist(const URPGDataSubsystem& Data, const TArray<FName>& Ingredients)
	{
		if (const FRPGFusionRow* Exact = RPGSpellFusion::FindRecipe(Data, Ingredients))
		{
			return Exact;
		}
		for (const FName& Id : Data.GetFusionIds())
		{
			const FRPGFusionRow* Recipe = Data.FindFusion(Id);
			if (Recipe && ContainsRecipe(Ingredients, *Recipe))
			{
				return Recipe;
			}
		}
		return nullptr;
	}

	/** How much harder a part hits because it is now cast every NewCooldown seconds instead of every OldCooldown. */
	float GetWeight(float NewCooldown, float OldCooldown, float Power, float Max)
	{
		return FMath::Clamp(FMath::Pow(NewCooldown / FMath::Max(0.1f, OldCooldown), Power), 1.f, Max);
	}

	/** Larger, by what size means for each shape. */
	void Enlarge(FRPGSpellRow& Row, float Scale)
	{
		switch (Row.Shape)
		{
		case ERPGSpellShape::Projectile:
			Row.Radius = FMath::Max(Row.Radius * Scale, Row.Radius + 40.f * (Scale - 1.f) / 0.2f);
			break;
		case ERPGSpellShape::Chain:
			Row.Count += FMath::RoundToInt((Scale - 1.f) * 10.f);
			break;
		case ERPGSpellShape::Beam:
			Row.Radius *= 1.f + (Scale - 1.f) * 2.f;
			break;
		case ERPGSpellShape::Swing:
		case ERPGSpellShape::Guard:
			Row.Range *= Scale;
			break;
		default:
			Row.Radius *= Scale;
			break;
		}
	}

	// -----------------------------------------------------------------------------------------------------------------
	// Names

	const TCHAR* GetElementName(ERPGElement A, ERPGElement B)
	{
		constexpr int32 Count = 7;
		static const TCHAR* const Names[Count][Count] =
		{
			{ TEXT("Eldritch"), TEXT("Hexfire"), TEXT("Hoarglass"), TEXT("Witchspark"), TEXT("Blighted"), TEXT("Hollow"), TEXT("Haunted") },
			{ TEXT(""), TEXT("Pyre"), TEXT("Scaldfrost"), TEXT("Thunderpyre"), TEXT("Rotfire"), TEXT("Blackflame"), TEXT("Red-Hot") },
			{ TEXT(""), TEXT(""), TEXT("Rime"), TEXT("Sleetspark"), TEXT("Mouldfrost"), TEXT("Deadwinter"), TEXT("Frostbitten") },
			{ TEXT(""), TEXT(""), TEXT(""), TEXT("Storm"), TEXT("Stinging"), TEXT("Gravespark"), TEXT("Twitching") },
			{ TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT("Festering"), TEXT("Rotten"), TEXT("Gangrene") },
			{ TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT("Abyssal"), TEXT("Marrowless") },
			{ TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT("Butchered") }
		};
		const int32 Low = FMath::Clamp(static_cast<int32>(FMath::Min(A, B)), 0, Count - 1);
		const int32 High = FMath::Clamp(static_cast<int32>(FMath::Max(A, B)), 0, Count - 1);
		return Names[Low][High];
	}

	/** Null for wands, which have names of their own. */
	const TCHAR* GetMeleeName(ERPGSpellShape Carrier, ERPGSpellShape Payload)
	{
		switch (Carrier)
		{
		case ERPGSpellShape::Guard:
			switch (Payload)
			{
			case ERPGSpellShape::Lunge: return TEXT("Counterclaim");
			case ERPGSpellShape::Swing: return TEXT("Riposte");
			case ERPGSpellShape::Slam: return TEXT("Bulwark");
			case ERPGSpellShape::Projectile: return TEXT("Rebuttal");
			case ERPGSpellShape::Shelter: return TEXT("Stronghold");
			default: return TEXT("Refusal");
			}
		case ERPGSpellShape::Leap:
			switch (Payload)
			{
			case ERPGSpellShape::Whirl: return TEXT("Cartwheel");
			case ERPGSpellShape::Slam: return TEXT("Landslide");
			case ERPGSpellShape::Swing: return TEXT("Pounce");
			case ERPGSpellShape::Projectile: return TEXT("Splashdown");
			default: return TEXT("Arrival");
			}
		case ERPGSpellShape::Lunge:
			switch (Payload)
			{
			case ERPGSpellShape::Lunge: return TEXT("Stampede");
			case ERPGSpellShape::Shelter: return TEXT("Vanishing Act");
			case ERPGSpellShape::Mark: return TEXT("Signature");
			case ERPGSpellShape::Slam: return TEXT("Collision");
			case ERPGSpellShape::Projectile: return TEXT("Hit and Run");
			default: return TEXT("Passage");
			}
		case ERPGSpellShape::Shelter:
			switch (Payload)
			{
			case ERPGSpellShape::Shelter: return TEXT("Double Curtain");
			case ERPGSpellShape::Mark: return TEXT("Conspiracy");
			case ERPGSpellShape::Projectile: return TEXT("Ambush");
			case ERPGSpellShape::Slam: return TEXT("Last Stand");
			default: return TEXT("Hiding Place");
			}
		case ERPGSpellShape::Mark:
			switch (Payload)
			{
			case ERPGSpellShape::Projectile: return TEXT("Open Letter");
			case ERPGSpellShape::Swing: return TEXT("Verdict");
			default: return TEXT("Sentence");
			}
		case ERPGSpellShape::Whirl:
			switch (Payload)
			{
			case ERPGSpellShape::Projectile: return TEXT("Carousel");
			case ERPGSpellShape::Slam: return TEXT("Millstone");
			default: return TEXT("Threshing");
			}
		case ERPGSpellShape::Slam:
			switch (Payload)
			{
			case ERPGSpellShape::Slam: return TEXT("Double Knock");
			case ERPGSpellShape::Projectile: return TEXT("Shrapnel");
			default: return TEXT("Quake");
			}
		case ERPGSpellShape::Swing:
			switch (Payload)
			{
			case ERPGSpellShape::Swing: return TEXT("Double Edge");
			case ERPGSpellShape::Projectile: return TEXT("Parting Gift");
			default: return TEXT("Edge");
			}
		default:
			return nullptr;
		}
	}

	const TCHAR* GetShapeName(const FRPGSpellRow& Carrier, const FRPGSpellRow& Payload)
	{
		if (const TCHAR* Melee = GetMeleeName(Carrier.Shape, Payload.Shape))
		{
			return Melee;
		}
		if (Carrier.Family != ERPGWeaponFamily::Wand)
		{
			return TEXT("Volley");
		}
		const bool bBeam = Payload.Shape == ERPGSpellShape::Beam;
		switch (Carrier.Shape)
		{
		case ERPGSpellShape::Blink:
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return TEXT("Riftstep");
			case ERPGSpellShape::Projectile: return TEXT("Scatterstep");
			case ERPGSpellShape::Chain: return TEXT("Arcstep");
			case ERPGSpellShape::Shield: return TEXT("Wardstep");
			case ERPGSpellShape::Beam: return TEXT("Cross-step");
			default: return TEXT("Burststep");
			}
		case ERPGSpellShape::Shield:
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return TEXT("Doomward");
			case ERPGSpellShape::Projectile: return TEXT("Sentry Ward");
			case ERPGSpellShape::Chain: return TEXT("Spiteward");
			case ERPGSpellShape::Beam: return TEXT("Staring Ward");
			default: return TEXT("Bursting Ward");
			}
		case ERPGSpellShape::GroundArea:
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return TEXT("Cataclysm");
			case ERPGSpellShape::Projectile: return TEXT("Tempest");
			case ERPGSpellShape::Chain: return TEXT("Storm Cage");
			case ERPGSpellShape::Beam: return TEXT("Lighthouse");
			default: return TEXT("Heartbeat");
			}
		case ERPGSpellShape::Projectile:
			if (IsFurrow(Carrier))
			{
				return Payload.Shape == ERPGSpellShape::Projectile ? TEXT("Spitting Furrow") : TEXT("Blooming Furrow");
			}
			switch (Payload.Shape)
			{
			case ERPGSpellShape::Projectile: return TEXT("Cluster");
			case ERPGSpellShape::Chain: return TEXT("Arc Lance");
			case ERPGSpellShape::Beam: return TEXT("Prism");
			default: return TEXT("Burst");
			}
		case ERPGSpellShape::Beam:
			return bBeam ? TEXT("Twin Lance") : Payload.Shape == ERPGSpellShape::Chain ? TEXT("Forked Lance") : TEXT("Bursting Lance");
		case ERPGSpellShape::Chain:
			return TEXT("Chainburst");
		default:
			return TEXT("Ring");
		}
	}

	FString MakeName(const TArray<FPart>& Parts)
	{
		const FRPGSpellRow& Carrier = *Parts[0].Base;
		if (Parts.Num() == 1)
		{
			return (Parts[0].Copies > 2 ? TEXT("Colossal ") : TEXT("Giant ")) + Carrier.DisplayName;
		}
		const FRPGSpellRow& Payload = *Parts[1].Base;
		FString Name = FString::Printf(TEXT("%s %s"), GetElementName(Carrier.Element, Payload.Element), GetShapeName(Carrier, Payload));
		if (Parts.Num() > 2)
		{
			switch (Parts[2].Base->Element)
			{
			case ERPGElement::Fire: Name += TEXT(" of Cinders"); break;
			case ERPGElement::Frost: Name += TEXT(" of Numb Fingers"); break;
			case ERPGElement::Lightning: Name += TEXT(" of Bad Weather"); break;
			case ERPGElement::Void: Name += TEXT(" of Nothing Good"); break;
			case ERPGElement::Nature: Name += TEXT(" of Slow Rot"); break;
			case ERPGElement::Physical: Name += TEXT(" of Loose Teeth"); break;
			default: Name += TEXT(" of Many Regrets"); break;
			}
		}
		else if (Parts[0].Copies + Parts[1].Copies > 2)
		{
			Name = TEXT("Great ") + Name;
		}
		return Name;
	}

	// -----------------------------------------------------------------------------------------------------------------
	// The sentence: "<phrase of the carrier>, which <clause> and <clause>."

	FString GetNoun(const FRPGSpellRow& Row)
	{
		return Row.Noun.IsEmpty() ? Row.DisplayName : Row.Noun;
	}

	FString MakeClause(const FRPGSpellRow& Carrier, const FRPGSpellRow& Payload)
	{
		const FString Noun = GetNoun(Payload);
		const bool bFlies = Payload.Shape == ERPGSpellShape::Projectile;
		// Needs someone to sit on.
		const bool bMarks = Payload.Shape == ERPGSpellShape::Mark;
		switch (Carrier.Shape)
		{
		case ERPGSpellShape::Guard:
			return bFlies ? FString::Printf(TEXT("throws %s forward when you lower it"), *Noun)
				: bMarks ? FString::Printf(TEXT("leaves %s on the attacker when you lower it"), *Noun)
				: FString::Printf(TEXT("answers with %s when you lower it"), *Noun);
		case ERPGSpellShape::Leap:
			return bFlies ? FString::Printf(TEXT("throws %s ahead where you land"), *Noun) : FString::Printf(TEXT("sets off %s where you land"), *Noun);
		case ERPGSpellShape::Lunge:
			return bFlies ? FString::Printf(TEXT("throws %s ahead at the end"), *Noun)
				: bMarks ? FString::Printf(TEXT("leaves %s on the last one you hit"), *Noun)
				: FString::Printf(TEXT("ends in %s"), *Noun);
		case ERPGSpellShape::Shelter:
			return bFlies || Payload.Shape == ERPGSpellShape::Lunge ? FString::Printf(TEXT("keeps sending %s at the nearest enemy"), *Noun)
				: Payload.Shape == ERPGSpellShape::Swing ? FString::Printf(TEXT("keeps lashing out with %s"), *Noun)
				: FString::Printf(TEXT("goes out with %s"), *Noun);
		case ERPGSpellShape::Mark:
			return FString::Printf(TEXT("bursts into %s"), *Noun);
		case ERPGSpellShape::Whirl:
			return bFlies ? FString::Printf(TEXT("keeps throwing %s"), *Noun) : FString::Printf(TEXT("ends in %s"), *Noun);
		case ERPGSpellShape::Slam:
			return bFlies ? FString::Printf(TEXT("throws %s out of the crater"), *Noun) : FString::Printf(TEXT("sets off %s where it lands"), *Noun);
		case ERPGSpellShape::Swing:
			return bFlies ? FString::Printf(TEXT("sends %s after them with the last cut"), *Noun) : FString::Printf(TEXT("ends in %s"), *Noun);
		case ERPGSpellShape::Blink:
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return FString::Printf(TEXT("leaves %s where you stood"), *Noun);
			case ERPGSpellShape::Nova: return FString::Printf(TEXT("sets off %s at both ends"), *Noun);
			case ERPGSpellShape::Shield: return FString::Printf(TEXT("wraps you in %s"), *Noun);
			default: return FString::Printf(TEXT("throws %s in all directions where you arrive"), *Noun);
			}
		case ERPGSpellShape::Shield:
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return FString::Printf(TEXT("leaves %s behind when it ends"), *Noun);
			case ERPGSpellShape::Nova: return FString::Printf(TEXT("explodes into %s when it ends"), *Noun);
			case ERPGSpellShape::Chain: return FString::Printf(TEXT("answers every hit with %s"), *Noun);
			default: return FString::Printf(TEXT("keeps firing %s at the nearest enemy"), *Noun);
			}
		case ERPGSpellShape::GroundArea:
			if (IsBombardment(Carrier))
			{
				return Payload.Shape == ERPGSpellShape::Projectile
					? FString::Printf(TEXT("throw out %s wherever they land"), *Noun)
					: FString::Printf(TEXT("set off %s as they land"), *Noun);
			}
			switch (Payload.Shape)
			{
			case ERPGSpellShape::GroundArea: return FString::Printf(TEXT("swallows %s"), *Noun);
			case ERPGSpellShape::Projectile: return FString::Printf(TEXT("keeps spitting %s"), *Noun);
			case ERPGSpellShape::Chain: return FString::Printf(TEXT("keeps lashing out with %s"), *Noun);
			default: return FString::Printf(TEXT("beats with %s"), *Noun);
			}
		case ERPGSpellShape::Projectile:
			if (IsFurrow(Carrier))
			{
				return FString::Printf(TEXT("%s %s all along its way"), Payload.Shape == ERPGSpellShape::Projectile ? TEXT("throws up") : TEXT("sets off"), *Noun);
			}
			switch (Payload.Shape)
			{
			case ERPGSpellShape::Projectile: return FString::Printf(TEXT("scatters %s where it hits"), *Noun);
			case ERPGSpellShape::Chain: return FString::Printf(TEXT("sends %s onwards from where it hits"), *Noun);
			case ERPGSpellShape::Beam: return FString::Printf(TEXT("splits into %s where it hits"), *Noun);
			default: return FString::Printf(TEXT("bursts into %s where it hits"), *Noun);
			}
		case ERPGSpellShape::Chain:
			return FString::Printf(TEXT("makes the first four enemies burst into %s"), *Noun);
		default:
			return FString::Printf(TEXT("sets off %s where it hits"), *Noun);
		}
	}

	FString MakeSentence(const TArray<FPart>& Parts)
	{
		const FRPGSpellRow& Carrier = *Parts[0].Base;
		FString Sentence = Carrier.Phrase.IsEmpty() ? FString::Printf(TEXT("Casts %s"), *Carrier.DisplayName) : Carrier.Phrase;
		if (Parts.Num() == 1)
		{
			return Sentence + (Parts[0].Copies > 2 ? TEXT(", so large that it blots out the moon.") : TEXT(", twice as large and much heavier."));
		}
		for (int32 Index = 1; Index < Parts.Num(); ++Index)
		{
			Sentence += (Index == 1 ? TEXT(", which ") : TEXT(" and ")) + MakeClause(Carrier, *Parts[Index].Base);
		}
		return Sentence + TEXT(".");
	}

	bool Build(const URPGDataSubsystem& Data, TArray<FName> Ingredients, FRPGSpellRow& OutRow)
	{
		SortIds(Ingredients);

		TArray<FPart> Parts;
		TArray<ERPGElement> Infusions;
		float ManaSum = 0.f;
		float CooldownSum = 0.f;
		float SlowestCooldown = 0.f;
		float CastTime = 0.f;
		for (const FName& Id : Ingredients)
		{
			const FRPGSpellRow* Base = Data.FindSpell(Id);
			if (!Base || Base->IsFused())
			{
				return false;
			}
			ManaSum += Base->ManaCost;
			CooldownSum += Base->Cooldown;
			SlowestCooldown = FMath::Max(SlowestCooldown, Base->Cooldown);
			CastTime = FMath::Max(CastTime, Base->CastTime);

			// Sorted, so copies are neighbours.
			if (Parts.Num() > 0 && Parts.Last().Base == Base)
			{
				++Parts.Last().Copies;
			}
			else
			{
				FPart Part;
				Part.Base = Base;
				Parts.Add(Part);
			}
		}
		if (Ingredients.Num() < 2)
		{
			return false;
		}
		Parts.Sort([](const FPart& A, const FPart& B) { return CarriesBefore(A, B); });
		for (const FPart& Part : Parts)
		{
			Infusions.AddUnique(Part.Base->Element);
			for (const ERPGElement Extra : Part.Base->Infusions)
			{
				Infusions.AddUnique(Extra);
			}
		}

		const FRPGFusionRow* Twist = FindTwist(Data, Ingredients);
		const bool bExactRecipe = Twist && Twist->Ingredients.Num() == Ingredients.Num();
		const int32 Extras = Ingredients.Num() - 1;

		OutRow = RPGSpellFusion::Grow(*Parts[0].Base, Parts[0].Copies);
		OutRow.Id = MakeId(Ingredients);
		OutRow.Ingredients = Ingredients;
		OutRow.Infusions = Infusions;
		OutRow.LifeSteal = FMath::Min(OutRow.LifeSteal, MostLifeSteal);
		OutRow.Twist = Twist ? Twist->Twist : ERPGSpellTwist::None;
		OutRow.TwistText = Twist ? Twist->Description : FString();
		OutRow.DisplayName = bExactRecipe ? Twist->DisplayName : MakeName(Parts);
		OutRow.Description = MakeSentence(Parts);
		OutRow.ManaCost = FMath::RoundToFloat(FMath::Min(ManaSum * ManaDiscount * (Twist ? Twist->ManaScale : 1.f), MaxManaCost));
		const bool bInstant = IsInstant(OutRow.Shape);
		// A stream that is held must not stutter.
		const bool bStream = OutRow.Shape == ERPGSpellShape::Beam && OutRow.Duration > 0.f;
		OutRow.CastTime = bInstant || bStream ? 0.f : FMath::Max(CastTime, MinCastTime);

		OutRow.Payloads.Reset();
		if (Parts.Num() == 1)
		{
			OutRow.Cooldown = SlowestCooldown * (1.f + GiantCooldown * Extras);
			if (bStream)
			{
				OutRow.Duration = OutRow.Cooldown;
			}
		}
		else
		{
			OutRow.Cooldown = SlowestCooldown * SlowestCooldownShare + (CooldownSum - SlowestCooldown) / Extras * OtherCooldownShare;
			const float Weight = GetWeight(OutRow.Cooldown, Parts[0].Base->Cooldown, 0.5f, MaxCarrierWeight);
			OutRow.Damage *= (CarrierDamage + CarrierDamagePerExtra * (Extras - 1)) * (bStream ? 1.f : Weight);
			// A stream does not hit harder, it runs longer.
			OutRow.Duration *= bStream ? Weight : 1.f;
			Enlarge(OutRow, CarrierSize + CarrierSizePerExtra * (Extras - 1));
			for (int32 Index = 1; Index < Parts.Num(); ++Index)
			{
				FRPGSpellPayload Payload;
				Payload.SpellId = Parts[Index].Base->Id;
				Payload.Copies = Parts[Index].Copies;
				Payload.Power = PayloadDamage * GetWeight(OutRow.Cooldown, Parts[Index].Base->Cooldown, 0.35f, MaxPayloadWeight);
				OutRow.Payloads.Add(Payload);
			}
			// The carrier keeps its colour, tinted by what it holds.
			OutRow.Color = FMath::Lerp(OutRow.Color, Parts[1].Base->Color, 0.3f);
		}
		if (bStream)
		{
			OutRow.Cooldown = FMath::Max(OutRow.Cooldown, OutRow.Duration);
		}
		if (Twist && OutRow.Shape != ERPGSpellShape::Shield)
		{
			OutRow.Damage *= Twist->DamageScale;
		}
		return true;
	}

	/** Attacks that stay what they are. The row is the first of them with the price and the wait of the whole, and the words for all. */
	bool BuildBond(const URPGDataSubsystem& Data, FName Bond, const TArray<FName>& Attacks, FRPGSpellRow& OutRow)
	{
		const FRPGSpellRow* Lead = Attacks.Num() > 1 ? Data.FindSpell(Attacks[0]) : nullptr;
		if (!Lead)
		{
			return false;
		}
		float ManaSum = 0.f;
		float CooldownSum = 0.f;
		float Slowest = 0.f;
		TArray<FString> Names;
		for (const FName& Id : Attacks)
		{
			const FRPGSpellRow* Row = Data.FindSpell(Id);
			if (!Row || Row->IsFused() || Row->Family != Lead->Family)
			{
				return false;
			}
			ManaSum += Row->ManaCost;
			CooldownSum += Row->Cooldown;
			Slowest = FMath::Max(Slowest, Row->Cooldown);
			Names.Add(Row->DisplayName);
		}
		OutRow = *Lead;
		OutRow.Id = RPGSpellFusion::MakeBondId(Bond, Attacks);
		OutRow.Ingredients = Attacks;
		OutRow.LifeSteal = FMath::Min(OutRow.LifeSteal, MostLifeSteal);
		const FString& Second = Names[1];
		if (Bond == RPGBond::Twinned)
		{
			OutRow.DisplayName = FString::Printf(TEXT("%s and %s"), *Names[0], *Second);
			OutRow.Description = FString::Printf(TEXT("%s and %s go off at the same moment."), *Names[0], *Second);
			OutRow.ManaCost = FMath::RoundToFloat(FMath::Min(ManaSum * ManaDiscount, MaxManaCost));
			OutRow.Cooldown = Slowest;
		}
		else if (Bond == RPGBond::Chained)
		{
			OutRow.DisplayName = FString::Join(Names, TEXT(", "));
			OutRow.Description = FString::Printf(TEXT("They take turns: %s."), *FString::Join(Names, TEXT(", then ")));
			OutRow.ManaCost = FMath::RoundToFloat(ManaSum / Attacks.Num());
			OutRow.Cooldown = CooldownSum / Attacks.Num();
		}
		else
		{
			OutRow.DisplayName = FString::Printf(TEXT("%s, and %s asleep"), *Names[0], *Second);
			OutRow.Description = FString::Printf(TEXT("%s. When %s wakes, it goes off instead, at once and free."), *Names[0], *Second);
		}
		return true;
	}
}

const FRPGFusionRow* RPGSpellFusion::FindRecipe(const URPGDataSubsystem& Data, const TArray<FName>& Ingredients)
{
	for (const FName& Id : Data.GetFusionIds())
	{
		const FRPGFusionRow* Recipe = Data.FindFusion(Id);
		if (Recipe && Recipe->Ingredients.Num() == Ingredients.Num() && RPGSpellFusionRules::ContainsRecipe(Ingredients, *Recipe))
		{
			return Recipe;
		}
	}
	return nullptr;
}

TArray<FName> RPGSpellFusion::GetIngredients(const URPGDataSubsystem& Data, FName SpellId)
{
	// The id is enough, so a save can name an attack before it was built.
	TArray<FName> Ingredients;
	FString Text = SpellId.ToString();
	const FName Bond = RPGSpellFusionRules::TakePrefix(Text);
	if (!Bond.IsNone())
	{
		TArray<FString> Parts;
		Text.ParseIntoArray(Parts, TEXT("+"));
		for (const FString& Part : Parts)
		{
			Ingredients.Add(FName(*Part));
		}
	}
	else
	{
		Ingredients.Add(SpellId);
	}

	for (const FName& Id : Ingredients)
	{
		const FRPGSpellRow* Row = Data.FindSpell(Id);
		if (!Row || Row->IsFused())
		{
			return TArray<FName>();
		}
	}
	// Of a fusion the order never matters, of everything else the first one leads.
	if (Bond.IsNone() || Bond == RPGBond::Fused)
	{
		RPGSpellFusionRules::SortIds(Ingredients);
	}
	return Ingredients;
}

FName RPGSpellFusion::MakeBondId(FName Bond, const TArray<FName>& Attacks)
{
	if (Bond == RPGBond::Fused)
	{
		TArray<FName> Sorted = Attacks;
		RPGSpellFusionRules::SortIds(Sorted);
		return RPGSpellFusionRules::MakeId(Sorted);
	}
	return FName(*(Bond.ToString() + TEXT("-") + FString::JoinBy(Attacks, TEXT("+"), [](const FName& Id) { return Id.ToString(); })));
}

TArray<FName> RPGSpellFusion::RankIngredients(const URPGDataSubsystem& Data, FName SpellId)
{
	TArray<RPGSpellFusionRules::FPart> Parts;
	for (const FName& Id : GetIngredients(Data, SpellId))
	{
		Parts.AddDefaulted_GetRef().Base = Data.FindSpell(Id);
	}
	Parts.StableSort([](const RPGSpellFusionRules::FPart& A, const RPGSpellFusionRules::FPart& B) { return RPGSpellFusionRules::CarriesBefore(A, B); });
	TArray<FName> Ranked;
	for (const RPGSpellFusionRules::FPart& Part : Parts)
	{
		Ranked.Add(Part.Base->Id);
	}
	return Ranked;
}

bool RPGSpellFusion::CombineAll(const URPGDataSubsystem& Data, const TArray<FName>& Attacks, FRPGSpellRow& OutRow)
{
	return Attacks.Num() <= MaxIngredients && RPGSpellFusionRules::Build(Data, Attacks, OutRow);
}

FRPGSpellRow RPGSpellFusion::Grow(const FRPGSpellRow& Base, int32 Copies)
{
	FRPGSpellRow Row = Base;
	const int32 Extra = FMath::Clamp(Copies, 1, MaxIngredients) - 1;
	if (Extra == 0)
	{
		return Row;
	}

	// Each shape uses the numbers of a row in its own way, so each one grows in its own way.
	switch (Row.Shape)
	{
	case ERPGSpellShape::Projectile:
		Row.Damage *= 1.f + 1.6f * Extra;
		Row.Radius = FMath::Max(Row.Radius * (1.f + 0.45f * Extra), Row.Radius + 70.f * Extra);
		Row.Speed *= FMath::Pow(0.92f, static_cast<float>(Extra));
		Row.Knockback *= 1.f + 0.4f * Extra;
		break;
	case ERPGSpellShape::Nova:
		Row.Damage *= 1.f + 1.5f * Extra;
		Row.Radius *= 1.f + 0.35f * Extra;
		Row.Duration *= 1.f + 0.4f * Extra;
		Row.Knockback *= 1.f + 0.3f * Extra;
		break;
	case ERPGSpellShape::GroundArea:
		Row.Damage *= 1.f + 1.3f * Extra;
		Row.Radius *= 1.f + 0.35f * Extra;
		Row.Knockback *= 1.f + 0.2f * Extra;
		break;
	case ERPGSpellShape::Chain:
		Row.Damage *= 1.f + 1.2f * Extra;
		Row.Count += 3 * Extra;
		Row.Radius *= 1.f + 0.2f * Extra;
		Row.Range *= 1.f + 0.1f * Extra;
		break;
	case ERPGSpellShape::Beam:
		Row.Damage *= 1.f + 1.4f * Extra;
		Row.Radius *= 1.f + 0.7f * Extra;
		Row.Range *= 1.f + 0.15f * Extra;
		break;
	case ERPGSpellShape::Blink:
		Row.Damage *= 1.f + 2.f * Extra;
		Row.Radius *= 1.f + 0.4f * Extra;
		Row.Range *= 1.f + 0.3f * Extra;
		break;
	case ERPGSpellShape::Shield:
		Row.Damage *= 1.f + 1.2f * Extra;
		Row.Radius *= 1.f + 0.25f * Extra;
		Row.Duration *= 1.f + 0.35f * Extra;
		break;
	case ERPGSpellShape::Swing:
		Row.Damage *= 1.f + 1.5f * Extra;
		Row.Range *= 1.f + 0.22f * Extra;
		Row.Arc = FMath::Min(360.f, Row.Arc + 40.f * Extra);
		Row.Knockback *= 1.f + 0.3f * Extra;
		break;
	case ERPGSpellShape::Slam:
		Row.Damage *= 1.f + 1.5f * Extra;
		Row.Radius *= 1.f + 0.32f * Extra;
		Row.Knockback *= 1.f + 0.3f * Extra;
		break;
	case ERPGSpellShape::Whirl:
		Row.Damage *= 1.f + 1.2f * Extra;
		Row.Radius *= 1.f + 0.28f * Extra;
		Row.Duration *= 1.f + 0.2f * Extra;
		break;
	case ERPGSpellShape::Lunge:
		Row.Damage *= 1.f + 1.6f * Extra;
		Row.Radius *= 1.f + 0.35f * Extra;
		Row.Range *= 1.f + 0.25f * Extra;
		break;
	case ERPGSpellShape::Leap:
		Row.Damage *= 1.f + 1.5f * Extra;
		Row.Radius *= 1.f + 0.32f * Extra;
		Row.Range *= 1.f + 0.2f * Extra;
		break;
	case ERPGSpellShape::Guard:
		Row.Damage *= 1.f + 1.4f * Extra;
		Row.Range *= 1.f + 0.25f * Extra;
		Row.Arc = FMath::Min(360.f, Row.Arc + 60.f * Extra);
		Row.Duration *= 1.f + 0.25f * Extra;
		break;
	case ERPGSpellShape::Shelter:
		Row.Damage *= 1.f + 1.2f * Extra;
		Row.Radius *= 1.f + 0.25f * Extra;
		Row.Duration *= 1.f + 0.25f * Extra;
		Row.Ward = FMath::Min(Row.Ward >= 1.f ? 1.f : 0.8f, Row.Ward * (1.f + 0.3f * Extra));
		break;
	case ERPGSpellShape::Mark:
		Row.Damage *= 1.f + 1.4f * Extra;
		Row.Radius *= 1.f + 0.35f * Extra;
		break;
	}
	return Row;
}

FRPGSpellRow RPGSpellFusion::ScaleArea(const FRPGSpellRow& Base, float Scale)
{
	FRPGSpellRow Row = Base;
	Row.Radius *= Scale;
	Row.Range *= Scale;
	return Row;
}

bool RPGSpellFusion::Combine(const URPGDataSubsystem& Data, FName First, FName Second, FRPGSpellRow& OutRow, FString* OutProblem)
{
	const auto Fail = [OutProblem](const TCHAR* Reason)
	{
		if (OutProblem)
		{
			*OutProblem = Reason;
		}
		return false;
	};

	TArray<FName> Ingredients = GetIngredients(Data, First);
	const TArray<FName> Others = GetIngredients(Data, Second);
	if (Ingredients.IsEmpty() || Others.IsEmpty())
	{
		return Fail(TEXT("One of these has forgotten what it does."));
	}
	if (Data.FindSpell(Ingredients[0])->Family != Data.FindSpell(Others[0])->Family)
	{
		return Fail(TEXT("These two have never been introduced. Only weapons of one kind become one."));
	}
	Ingredients.Append(Others);
	if (Ingredients.Num() > MaxIngredients)
	{
		return Fail(TEXT("Too much for one weapon. It can hold three simple attacks, no more."));
	}
	return RPGSpellFusionRules::Build(Data, Ingredients, OutRow) || Fail(TEXT("They refuse."));
}

bool RPGSpellFusion::BuildFromId(const URPGDataSubsystem& Data, FName SpellId, FRPGSpellRow& OutRow)
{
	if (const FRPGSpellRow* Known = Data.FindSpell(SpellId))
	{
		OutRow = *Known;
		return true;
	}
	const TArray<FName> Ingredients = GetIngredients(Data, SpellId);
	FString Text = SpellId.ToString();
	const FName Bond = RPGSpellFusionRules::TakePrefix(Text);
	return Ingredients.Num() <= MaxIngredients && (Bond.IsNone() || Bond == RPGBond::Fused ? RPGSpellFusionRules::Build(Data, Ingredients, OutRow)
		: RPGSpellFusionRules::BuildBond(Data, Bond, Ingredients, OutRow));
}

const FRPGSpellRow* RPGSpellFusion::FindOrBuild(URPGDataSubsystem& Data, FName SpellId)
{
	if (const FRPGSpellRow* Known = Data.FindSpell(SpellId))
	{
		return Known;
	}
	FRPGSpellRow Row;
	if (!BuildFromId(Data, SpellId, Row))
	{
		return nullptr;
	}
	return Data.RegisterSpell(Row);
}

ERPGElement RPGSpellFusion::GetSecondElement(const FRPGSpellRow& Row)
{
	for (const ERPGElement Element : Row.Infusions)
	{
		if (Element != Row.Element)
		{
			return Element;
		}
	}
	return Row.Element;
}

TArray<const FRPGSpellRow*> RPGSpellFusion::GetInnerAttacks(const URPGDataSubsystem& Data, const FRPGSpellRow& Row)
{
	TArray<const FRPGSpellRow*> Inner;
	for (const FRPGSpellPayload& Payload : Row.Payloads)
	{
		if (const FRPGSpellRow* Attack = Data.FindSpell(Payload.SpellId))
		{
			Inner.Add(Attack);
		}
	}
	// A giant one holds itself, and what is only bound names the others after the first.
	for (int32 Index = 1; Row.Payloads.IsEmpty() && Index < Row.Ingredients.Num(); ++Index)
	{
		if (const FRPGSpellRow* Attack = Data.FindSpell(Row.Ingredients[Index]))
		{
			Inner.Add(Attack);
		}
	}
	return Inner;
}

TArray<FString> RPGSpellFusion::GetEffectWords(const FRPGSpellRow& Row)
{
	TArray<FString> Words;
	for (const ERPGElement Element : Row.Infusions)
	{
		switch (Element)
		{
		case ERPGElement::Fire: Words.Add(TEXT("Burns")); break;
		case ERPGElement::Frost: Words.Add(TEXT("Slows")); break;
		case ERPGElement::Lightning: Words.Add(TEXT("Arcs to a second enemy")); break;
		case ERPGElement::Void: Words.Add(TEXT("Pulls enemies together")); break;
		case ERPGElement::Arcane: Words.Add(TEXT("Crits more often")); break;
		case ERPGElement::Nature: Words.Add(TEXT("Poisons")); break;
		case ERPGElement::Physical: Words.Add(TEXT("Bleeds")); break;
		}
	}
	if (Row.Execute > 0.f)
	{
		Words.Add(TEXT("Hits the wounded harder"));
	}
	if (Row.BackStab > 0.f)
	{
		Words.Add(TEXT("Hits harder from behind"));
	}
	if (Row.Ward >= 1.f)
	{
		Words.Add(TEXT("Hides you"));
	}
	else if (Row.Ward > 0.f)
	{
		Words.Add(FString::Printf(TEXT("Takes %d%% of the damage"), FMath::RoundToInt(Row.Ward * 100.f)));
	}
	if (!Row.IsFused() && Row.Element == ERPGElement::Frost && !Row.Infusions.Contains(ERPGElement::Frost))
	{
		Words.Add(TEXT("Slows"));
	}
	if (Row.LifeSteal > 0.f)
	{
		Words.Add(TEXT("Heals you"));
	}
	return Words;
}
