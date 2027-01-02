#include "Crafting/RPGBond.h"

#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "JsonObjectConverter.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace RPGBond
{
	const FName Fused(TEXT("Fused"));
	const FName Chained(TEXT("Chained"));
	const FName Grafted(TEXT("Grafted"));
	const FName Twinned(TEXT("Twinned"));
	const FName ThirdBlow(TEXT("ThirdBlow"));
	const FName Dodge(TEXT("Dodge"));
	const FName Kill(TEXT("Kill"));
	const FName Water(TEXT("Water"));
	const FName Blood(TEXT("Blood"));
	const FName Oil(TEXT("Oil"));
}

namespace RPGBondPrivate
{
	struct FRules
	{
		TArray<FRPGBondRow> Bonds;
		TArray<FRPGCurseRow> Curses;
		TArray<FRPGCatalystRow> Catalysts;
		TMap<FName, float> Numbers;
		bool bRead = false;
	};
	FRules Rules;

	template <typename RowType>
	void ReadRows(const TCHAR* FileName, TArray<RowType>& OutRows)
	{
		const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / FileName;
		FString Text;
		TArray<TSharedPtr<FJsonValue>> Values;
		if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Values))
		{
			UE_LOG(LogRPG, Error, TEXT("%s is missing or not valid"), FileName);
			return;
		}
		for (const TSharedPtr<FJsonValue>& Value : Values)
		{
			const TSharedPtr<FJsonObject>* Object = nullptr;
			RowType Row;
			FText Reason;
			if (!Value.IsValid() || !Value->TryGetObject(Object) || !FJsonObjectConverter::JsonObjectToUStruct(Object->ToSharedRef(), &Row, 0, 0, false, &Reason))
			{
				UE_LOG(LogRPG, Error, TEXT("%s: a row cannot be read. %s"), FileName, *Reason.ToString());
				continue;
			}
			OutRows.Add(MoveTemp(Row));
		}
	}

	const FRules& Get()
	{
		if (!Rules.bRead)
		{
			Rules.bRead = true;
			ReadRows(TEXT("Bonds.json"), Rules.Bonds);
			ReadRows(TEXT("Curses.json"), Rules.Curses);
			ReadRows(TEXT("Catalysts.json"), Rules.Catalysts);
			TArray<FRPGMergeRuleRow> Numbers;
			ReadRows(TEXT("MergeRules.json"), Numbers);
			for (const FRPGMergeRuleRow& Row : Numbers)
			{
				Rules.Numbers.Add(Row.Id, Row.Value);
			}
		}
		return Rules;
	}

	// -----------------------------------------------------------------------------------------------------------------
	// Harm. Estimates, in the order of magnitude of what the shapes do in Magic/. merge_budget.py has the same in Python, and plays the attacks
	// out on a field of five to check them.

	/** Of the cooldown of an own attack, as in the belt. */
	constexpr float SkillRecharge = 0.7f;
	constexpr float GreatStrikeCooldown = 2.4f;
	constexpr float ShardDamage = 20.f;
	constexpr float FurrowShardDamage = 36.f;
	constexpr float MaxShardRadius = 115.f;
	constexpr float MaxFurrowRadius = 130.f;
	constexpr float StreamFlashTicks = 5.f;
	/** A wound that burns, poisons or bleeds, and a spark to the next one, in parts of the hit. */
	constexpr float BurnShare = 0.3f;
	constexpr float PoisonShare = 0.45f;
	constexpr float BleedShare = 0.35f;
	constexpr float ArcShare = 0.35f;

	/** One use, in harm. */
	struct FUse
	{
		float Single = 0.f;
		float Group = 0.f;

		void Add(const FUse& Other, float Scale)
		{
			Single += Other.Single * Scale;
			Group += Other.Group * Scale;
		}
	};

	/** How many of five a circle catches that lies on the one in their middle. The others stand 120 to 330 cm away. */
	float CountCaught(float Radius)
	{
		return 1.f + 4.f * FMath::Clamp((Radius - 80.f) / 210.f, 0.f, 1.f);
	}

	float CountTicks(const FRPGSpellRow& Row)
	{
		return Row.Duration / FMath::Max(0.05f, Row.TickInterval);
	}

	/** How much of a fan hits somebody 380 cm away, who is about ten degrees wide to either side. */
	float CountOfFan(const FRPGSpellRow& Row)
	{
		const int32 Number = FMath::Max(1, Row.Count);
		float Hits = 0.f;
		for (int32 Index = 0; Index < Number; ++Index)
		{
			Hits += FMath::Clamp((11.85f - FMath::Abs(Index - (Number - 1) * 0.5f) * Row.FanDegrees) / 4.f, 0.f, 1.f);
		}
		return Hits;
	}

	/** Without payloads and twists. */
	FUse GetUse(const FRPGSpellRow& Row)
	{
		const float Caught = CountCaught(Row.Radius);
		const float Number = static_cast<float>(FMath::Max(1, Row.Count));
		FUse Use;
		switch (Row.Shape)
		{
		case ERPGSpellShape::Projectile:
			if (Row.Path == ERPGSpellPath::Furrow)
			{
				Use = { 1.f, Caught + 1.3f };
			}
			else if (Row.Path == ERPGSpellPath::Returning)
			{
				Use = { 2.f, 2.f * FMath::Min(5.f, Caught + 0.6f) * (Row.Radius > 120.f ? 1.4f : 1.f) };
			}
			else
			{
				// A fan only hits with all of it from very near. What hunts always does.
				const bool bHunts = Row.Path == ERPGSpellPath::Homing;
				Use.Single = bHunts ? Number : CountOfFan(Row);
				// It bursts on the near side of the body, so that it reaches less of those behind.
				Use.Group = (bHunts ? Number : 1.f + 0.8f * (Number - 1.f)) * CountCaught(Row.Radius - 30.f);
			}
			// Hardly more than one of the others stands in the same line, but a wide blast goes off at each that is pierced.
			Use.Group += FMath::Min(0.9f, Row.Pierces * 0.5f) * Number * (1.f + 1.6f * FMath::Clamp((Row.Radius - 60.f) / 90.f, 0.f, 1.f));
			break;
		case ERPGSpellShape::GroundArea:
			if (Row.Count > 1)
			{
				// Half of them hunt, and the rest fall anywhere within 1.9 times their size.
				const float AtRandom = FMath::Min(1.f, FMath::Square((Row.Radius + 40.f) / (1.9f * FMath::Max(1.f, Row.Radius))));
				Use = { 1.f + (0.5f + 0.5f * AtRandom) * (Number - 1.f), Number * (0.5f * Caught + 0.7f) };
			}
			else
			{
				Use.Single = CountTicks(Row) + 3.f;
				Use.Group = Use.Single * Caught;
			}
			break;
		case ERPGSpellShape::Chain:
			Use.Single = 1.f;
			for (int32 Jump = 0; Jump <= FMath::Min(4, Row.Count); ++Jump)
			{
				Use.Group += FMath::Pow(0.9f, static_cast<float>(Jump));
			}
			break;
		case ERPGSpellShape::Beam:
			Use.Single = Row.Duration > 0.f ? CountTicks(Row) : 1.f;
			Use.Group = Use.Single * (1.f + FMath::Min(4.f, Row.Radius * 0.022f));
			break;
		case ERPGSpellShape::Shield:
			// Protects, and its strength is no harm.
			break;
		case ERPGSpellShape::Swing:
			Use = { Number, Number * (1.f + 3.2f * FMath::Clamp(Row.Arc / 360.f, 0.f, 1.f) * FMath::Clamp((Row.Range - 130.f) / 110.f, 0.f, 1.15f)) };
			break;
		case ERPGSpellShape::Slam:
		case ERPGSpellShape::Leap:
			Use = { 1.f, Caught + (Row.Wave > 1.f ? 0.45f * (CountCaught(Row.Radius * Row.Wave) - Caught) : 0.f) };
			break;
		case ERPGSpellShape::Whirl:
			Use.Single = CountTicks(Row);
			Use.Group = Use.Single * Caught;
			break;
		case ERPGSpellShape::Shelter:
			Use.Single = 0.8f * CountTicks(Row);
			Use.Group = Use.Single * Caught;
			break;
		case ERPGSpellShape::Lunge:
			Use = { 1.f, 1.f + 1.3f * FMath::Clamp((Row.Range - 150.f) / 350.f, 0.f, 1.f) * Row.Radius / 85.f };
			break;
		case ERPGSpellShape::Guard:
			Use = { 1.f, 3.f };
			break;
		case ERPGSpellShape::Mark:
			Use = { 1.3f, 0.3f + Caught };
			break;
		case ERPGSpellShape::Nova:
		case ERPGSpellShape::Blink:
			Use = { 1.f, Caught };
			break;
		default:
			// Of a family that this estimate does not know yet
			Use = { 1.f, 2.5f };
			break;
		}
		const float Opened = 1.f + FMath::Max(0.f, Row.Execute) * 0.35f + FMath::Max(0.f, Row.BackStab) * 0.25f;
		Use.Single *= Row.Damage * Opened;
		Use.Group *= Row.Damage * Opened;
		return Use;
	}

	/**
	 * The same attack set off inside of another one, as RPGSpellCombat::CastAt does it. bDirect: at somebody who was hit, whom the shards leave alone
	 * when he is small. bInside: in the middle of the one who is meant.
	 */
	FUse GetInnerUse(const FRPGSpellRow& Row, bool bDirect, bool bInside)
	{
		FRPGSpellRow Inner = Row;
		switch (Row.Shape)
		{
		case ERPGSpellShape::Projectile:
		{
			const bool bFurrow = Row.Path == ERPGSpellPath::Furrow;
			const float Shards = bFurrow ? 3.f : static_cast<float>(FMath::Clamp(FMath::Max(6, Row.Count), 1, 10));
			const float All = FMath::Min(Row.Damage, bFurrow ? FurrowShardDamage : ShardDamage) * Shards;
			const float Caught = CountCaught(FMath::Min(Row.Radius, bFurrow ? MaxFurrowRadius : MaxShardRadius));
			const float Found = Row.Path == ERPGSpellPath::Homing || !bDirect ? 1.f : 0.7f;
			return { bDirect ? All * (bFurrow ? 0.67f : 0.5f) : All, All * Found * (bFurrow ? Caught + 1.f : Caught) };
		}
		case ERPGSpellShape::Beam:
		{
			// A cross of four, and all of them go through whoever stands in its middle.
			const float Harm = Row.Damage * (Row.Duration > 0.f ? StreamFlashTicks : 1.f);
			return { Harm * (bInside ? 4.f : 2.2f), Harm * (bInside ? 6.4f : 4.4f) };
		}
		case ERPGSpellShape::GroundArea:
			Inner.Duration *= 0.75f;
			Inner.Count = Row.Count > 1 ? FMath::Max(3, FMath::RoundToInt(Row.Count * 0.6f)) : Row.Count;
			break;
		case ERPGSpellShape::Nova:
			Inner.Radius *= 0.75f;
			break;
		case ERPGSpellShape::Swing:
		{
			const float Harm = Row.Damage * FMath::Sqrt(static_cast<float>(FMath::Max(1, Row.Count))) * (1.f + FMath::Max(0.f, Row.Execute) * 0.35f + FMath::Max(0.f, Row.BackStab) * 0.25f);
			return { Harm, Harm * CountCaught(Row.Range * 0.85f) };
		}
		case ERPGSpellShape::Blink:
			return FUse();
		default:
			break;
		}
		return GetUse(Inner);
	}

	/** Fired at the nearest one by something that lasts: up to three, each as strong as it is, and from so near that all of them hit. */
	FUse GetShotUse(const FRPGSpellRow& Row)
	{
		FRPGSpellRow Shot = Row;
		if (Row.Shape == ERPGSpellShape::Beam)
		{
			Shot.Damage *= Row.Duration > 0.f ? StreamFlashTicks : 1.f;
			Shot.Duration = 0.f;
			return GetUse(Shot);
		}
		Shot.Count = FMath::Clamp(Row.Count, 1, 3);
		Shot.FanDegrees = 1.f;
		return GetUse(Shot);
	}

	float GetInnerInterval(const FRPGSpellRow& Inner)
	{
		return Inner.Shape == ERPGSpellShape::Projectile ? FMath::Clamp(Inner.Cooldown * 0.4f, 0.25f, 1.2f) : Inner.Shape == ERPGSpellShape::Nova ? 1.1f : 0.9f;
	}

	/** What the carrier sets off in one use of it. */
	FUse GetReleased(const FRPGSpellRow& Carrier, const FRPGSpellRow& Inner)
	{
		const bool bThrown = Inner.Shape == ERPGSpellShape::Projectile;
		const bool bBeam = Inner.Shape == ERPGSpellShape::Beam;
		const bool bHunts = bThrown && Inner.Path == ERPGSpellPath::Homing;
		const bool bWhirl = Carrier.Shape == ERPGSpellShape::Whirl;
		const bool bShelter = Carrier.Shape == ERPGSpellShape::Shelter;
		const bool bShield = Carrier.Shape == ERPGSpellShape::Shield;
		const bool bField = Carrier.Shape == ERPGSpellShape::GroundArea && Carrier.Count <= 1;
		if ((bField || bWhirl || bShelter || bShield) && (bThrown || (bBeam && !bWhirl && !bShelter)))
		{
			const float Interval = bWhirl ? 0.45f : FMath::Max(bShelter ? 0.5f : 0.35f, GetInnerInterval(Inner));
			FUse Shots;
			Shots.Add(GetShotUse(Inner), 0.68f * FMath::Max(1.f, Carrier.Duration / Interval));
			return Shots;
		}

		bool bDirect = false;
		float One = 0.85f;
		float Many = 0.85f;
		switch (Carrier.Shape)
		{
		case ERPGSpellShape::Swing:
		case ERPGSpellShape::Slam:
		case ERPGSpellShape::Leap:
		case ERPGSpellShape::Lunge:
		case ERPGSpellShape::Guard:
			if (bThrown)
			{
				// Thrown on as a fan, from so near that all of it hits. A lunge throws it over the last one.
				FRPGSpellRow Fan = Inner;
				Fan.Count = FMath::Clamp(Inner.Count, 1, 6);
				Fan.FanDegrees = 1.f;
				const FUse Use = GetUse(Fan);
				return { Carrier.Shape == ERPGSpellShape::Lunge ? 0.f : Use.Single * 0.9f, Use.Group * 0.9f };
			}
			break;
		case ERPGSpellShape::Mark:
			if (bThrown)
			{
				FRPGSpellRow Fan = Inner;
				Fan.Count = FMath::Clamp(Inner.Count, 1, 6);
				Fan.FanDegrees = 1.f;
				const FUse Use = GetUse(Fan);
				return { Use.Single * 0.9f, Use.Group * 0.9f };
			}
			One = Many = 1.f;
			break;
		case ERPGSpellShape::Projectile:
		{
			const float Carriers = static_cast<float>(FMath::Clamp(Carrier.Count, 1, 3));
			bDirect = Carrier.Path != ERPGSpellPath::Furrow;
			if (Carrier.Path == ERPGSpellPath::Furrow)
			{
				// It is over the one who is meant only now and then, but what hunts or leaps finds its way.
				const bool bFinds = bHunts || !(bThrown || bBeam);
				One = 0.85f * (bFinds ? (bThrown ? 2.6f : 1.95f) : bBeam ? 1.05f : 0.8f);
				Many = 0.85f * (bFinds ? 3.f : 2.3f);
			}
			else if (Carrier.Path == ERPGSpellPath::Returning)
			{
				One = 0.85f * (bHunts ? 2.f : 1.6f);
				Many = 0.85f * 2.f;
			}
			else
			{
				One = 0.85f * (Carrier.Path == ERPGSpellPath::Homing ? Carriers : 1.f + 0.6f * (Carriers - 1.f));
				Many = 0.85f * Carriers * (1.f + FMath::Min(0.9f, Carrier.Pierces * 0.4f));
			}
			break;
		}
		case ERPGSpellShape::GroundArea:
			if (bField)
			{
				One = Many = Inner.Shape == ERPGSpellShape::GroundArea ? 0.75f : 0.45f * FMath::Max(1.f, Carrier.Duration / GetInnerInterval(Inner));
			}
			else
			{
				Many = Inner.Shape == ERPGSpellShape::GroundArea ? 0.75f : bThrown ? 0.35f * 0.5f * Carrier.Count
					: 0.55f * Carrier.Count * (Inner.Shape == ERPGSpellShape::Chain ? 0.5f : 0.34f);
				One = Many * (bHunts ? 1.5f : bBeam ? 1.2f : 0.95f);
			}
			break;
		case ERPGSpellShape::Chain:
			bDirect = true;
			One = 0.55f;
			Many = 0.55f * FMath::Min(4, Carrier.Count + 1);
			break;
		case ERPGSpellShape::Beam:
			bDirect = true;
			One = Many = Carrier.Duration > 0.f ? Carrier.Duration : 0.9f;
			One *= bBeam ? 1.7f : 1.f;
			break;
		case ERPGSpellShape::Blink:
			One = Inner.Shape == ERPGSpellShape::Nova ? 0.7f : 1.f;
			Many = Inner.Shape == ERPGSpellShape::Nova ? 1.2f : 1.f;
			break;
		case ERPGSpellShape::Whirl:
			One = Many = 1.f;
			break;
		case ERPGSpellShape::Shelter:
		case ERPGSpellShape::Shield:
			One = Many = bShelter && (Inner.Shape == ERPGSpellShape::Lunge || Inner.Shape == ERPGSpellShape::Swing) ? 0.55f * FMath::Max(1.f, Carrier.Duration / 0.9f) : 1.25f;
			break;
		default:
			break;
		}
		const bool bInside = Carrier.Shape == ERPGSpellShape::Swing || Carrier.Shape == ERPGSpellShape::Slam || Carrier.Shape == ERPGSpellShape::Leap || Carrier.Shape == ERPGSpellShape::Mark;
		const FUse Use = GetInnerUse(Inner, bDirect, bInside);
		return { Use.Single * One, Use.Group * Many };
	}

	/** What the special of a named fusion is worth. */
	void AddTwist(ERPGSpellTwist Twist, FUse& Use)
	{
		switch (Twist)
		{
		case ERPGSpellTwist::Echo: Use.Single *= 2.f; Use.Group *= 2.f; break;
		case ERPGSpellTwist::Aftershock: Use.Single *= 1.6f; Use.Group *= 1.6f; break;
		case ERPGSpellTwist::ThermalShock: Use.Single *= 1.5f; Use.Group *= 1.5f; break;
		case ERPGSpellTwist::Hemorrhage: Use.Single *= 1.4f; Use.Group *= 1.4f; break;
		case ERPGSpellTwist::ChainReturns: Use.Single *= 1.9f; Use.Group *= 1.15f; break;
		case ERPGSpellTwist::Momentum: Use.Single *= 1.25f; Use.Group *= 2.f; break;
		case ERPGSpellTwist::Executioner: Use.Single *= 1.15f; Use.Group *= 1.25f; break;
		case ERPGSpellTwist::Vengeance: Use.Single *= 1.25f; Use.Group *= 1.25f; break;
		case ERPGSpellTwist::HomingShards: Use.Single *= 1.25f; Use.Group *= 1.15f; break;
		case ERPGSpellTwist::Convergence: Use.Single *= 1.2f; Use.Group *= 1.4f; break;
		case ERPGSpellTwist::Superconduct: Use.Group *= 1.25f; break;
		case ERPGSpellTwist::RefundOnKill: Use.Group *= 1.3f; break;
		case ERPGSpellTwist::Pierce: Use.Group *= 2.4f; break;
		default: break;
		}
	}

	/** An attack with everything in it. */
	FUse GetWholeUse(const URPGDataSubsystem& Data, const FRPGSpellRow& Row)
	{
		FUse Use = GetUse(Row);
		for (const FRPGSpellPayload& Payload : Row.Payloads)
		{
			const FRPGSpellRow* Base = Data.FindSpell(Payload.SpellId);
			if (!Base)
			{
				continue;
			}
			FRPGSpellRow Inner = RPGSpellFusion::Grow(*Base, Payload.Copies);
			Inner.Damage *= Payload.Power;
			Use.Add(GetReleased(Row, Inner), 1.f);
		}
		float Wound = 1.f;
		Wound += Row.Infusions.Contains(ERPGElement::Fire) ? BurnShare : 0.f;
		Wound += Row.Infusions.Contains(ERPGElement::Nature) ? PoisonShare : 0.f;
		Wound += Row.Infusions.Contains(ERPGElement::Physical) ? BleedShare : 0.f;
		Use.Single *= Wound;
		Use.Group *= Wound + (Row.Infusions.Contains(ERPGElement::Lightning) ? ArcShare : 0.f);
		AddTwist(Row.Twist, Use);
		return Use;
	}

	/** Of the hits, with the critical ones that everybody has. */
	float GetCritical(const FRPGSpellRow& Row, float Chance, float Damage)
	{
		const float Arcane = Row.Infusions.Contains(ERPGElement::Arcane) ? 0.1f : 0.f;
		return 1.f + FMath::Clamp(0.05f + Arcane + Chance, 0.f, 1.f) * (0.75f + Damage);
	}

	void AddTraits(const TArray<ERPGWandTrait>& Traits, const FRPGSpellRow& Row, FUse& Use)
	{
		for (const ERPGWandTrait Trait : Traits)
		{
			if (!RPGWandCraft::Suits(Trait, Row))
			{
				continue;
			}
			switch (Trait)
			{
			case ERPGWandTrait::Splitting: Use.Group *= 1.35f; break;
			case ERPGWandTrait::KillEcho: Use.Group *= 1.2f; break;
			case ERPGWandTrait::Overcharge: Use.Single *= 1.1f; Use.Group *= 1.1f; break;
			case ERPGWandTrait::Frenzy: Use.Single *= 1.4f; Use.Group *= 1.4f; break;
			case ERPGWandTrait::Echoing: Use.Single *= 1.2f; Use.Group *= 1.2f; break;
			case ERPGWandTrait::Piercing: Use.Group *= 1.3f; break;
			case ERPGWandTrait::Double: Use.Single *= 1.3f; Use.Group *= 1.3f; break;
			default: break;
			}
		}
	}

	/** What the left button of some class does: the attack of the first weapon that it begins with, as in the belt. */
	bool IsStrike(const URPGDataSubsystem& Data, FName SpellId)
	{
		return Data.GetClassIds().ContainsByPredicate([&Data, SpellId](const FName& ClassId)
		{
			const FRPGClassRow* Class = Data.FindClass(ClassId);
			const FRPGItemRow* First = Class && Class->StartWeapons.Num() > 0 ? Data.FindItem(Class->StartWeapons[0]) : nullptr;
			return First && First->Wand.SpellId == SpellId;
		});
	}

	/** The strike of a class cannot be the own attack as well: the belt does it in a big way then. */
	FRPGSpellRow GetOwnRow(const URPGDataSubsystem& Data, const FRPGSpellRow& Row)
	{
		FRPGSpellRow Own = Row;
		if (!Row.IsFused() && IsStrike(Data, Row.Id) && RPGSpellFusion::CombineAll(Data, { Row.Id, Row.Id }, Own))
		{
			Own.Cooldown = FMath::Max(Own.Cooldown, GreatStrikeCooldown);
			Own.Damage *= 1.f / 1.35f;
		}
		return Own;
	}

	/** Seconds from one use to the next. */
	float GetWait(const FRPGSpellRow& Row, float Recharge, float Delay)
	{
		return FMath::Max(Row.Cooldown * SkillRecharge * Recharge, Row.CastTime + Delay + 0.05f);
	}

	const FRPGItemRow* FindBase(const URPGDataSubsystem& Data, FName Id)
	{
		const FRPGItemRow* Row = Id.IsNone() ? nullptr : Data.FindItem(Id);
		return Row && Row->Type == ERPGItemType::Staff && !Row->Wand.bInstance && Data.FindSpell(Row->Wand.SpellId) ? Row : nullptr;
	}

	/** Without Measure. */
	RPGBond::FHarm GetRawHarm(const URPGDataSubsystem& Data, const FRPGWandProps& Wand, const FRPGItemRow& Lead, float Recharge)
	{
		RPGBond::FHarm Harm;
		const TArray<FName> Attacks = RPGBond::GetAttacks(Data, Wand);
		const float Chance = Lead.Stats.FindRef(ERPGStat::CritChance) + (Wand.Has(ERPGWandTrait::Keen) ? RPGBond::Rule(TEXT("KeenCrit")) : 0.f);
		const float Damage = Lead.Stats.FindRef(ERPGStat::CritDamage);
		const auto GetFull = [&](const FRPGSpellRow& Row)
		{
			FUse Use = GetWholeUse(Data, Row);
			AddTraits(Wand.Traits, Row, Use);
			const float Critical = GetCritical(Row, Chance, Damage);
			Use.Single *= Critical;
			Use.Group *= Critical;
			return Use;
		};
		const auto Finish = [&Harm](const FUse& Use, float Seconds, float Press)
		{
			Harm.Single += Use.Single / FMath::Max(0.1f, Seconds);
			Harm.Group += Use.Group / FMath::Max(0.1f, Seconds);
			Harm.Press = FMath::Max(Harm.Press, Press);
		};
		TArray<FRPGSpellRow> Rows;
		for (const FName& Id : Attacks)
		{
			if (const FRPGSpellRow* Row = Data.FindSpell(Id))
			{
				Rows.Add(Wand.Bond == RPGBond::Fused || Wand.Bond == RPGBond::Twinned ? *Row : GetOwnRow(Data, *Row));
			}
		}
		if (Rows.IsEmpty())
		{
			return Harm;
		}
		if (Wand.Bond == RPGBond::Fused && Rows.Num() > 1)
		{
			FRPGSpellRow Whole;
			if (RPGSpellFusion::CombineAll(Data, Attacks, Whole))
			{
				const FUse Use = GetFull(Whole);
				Finish(Use, GetWait(Whole, Recharge, Lead.Wand.CastDelay), Use.Single);
			}
			return Harm;
		}
		if (Wand.Bond == RPGBond::Twinned && Rows.Num() > 1)
		{
			const FRPGBondRow* Bond = RPGBond::FindBond(Wand.Bond);
			FUse Use = GetFull(Rows[0]);
			Use.Add(GetFull(Rows[1]), Bond ? Bond->Second : 1.f);
			FRPGSpellRow Slow = Rows[0];
			Slow.Cooldown = FMath::Max(Rows[0].Cooldown, Rows[1].Cooldown);
			Finish(Use, GetWait(Slow, Recharge, Lead.Wand.CastDelay), Use.Single);
			return Harm;
		}
		if (Wand.Bond == RPGBond::Chained && Rows.Num() > 1)
		{
			FUse Sum;
			float Seconds = 0.f;
			float Press = 0.f;
			for (const FRPGSpellRow& Row : Rows)
			{
				const FUse Use = GetFull(Row);
				Sum.Add(Use, 1.f);
				Seconds += GetWait(Row, Recharge, Lead.Wand.CastDelay);
				Press = FMath::Max(Press, Use.Single);
			}
			Finish(Sum, Seconds, Press);
			return Harm;
		}
		const FUse Use = GetFull(Rows[0]);
		Finish(Use, GetWait(Rows[0], Recharge, Lead.Wand.CastDelay), Use.Single);
		if (Wand.Bond == RPGBond::Grafted && Rows.Num() > 1)
		{
			// It wakes as often as somebody gets to it who tries.
			const float Seldom = Wand.Graft == RPGBond::ThirdBlow ? 1.f : 6.f;
			const float Rest = FMath::Max(RPGBond::Rule(TEXT("GraftRest")), Rows[1].Cooldown * SkillRecharge);
			const FUse Second = GetFull(Rows[1]);
			Finish(Second, Rest + Seldom, Second.Single);
		}
		return Harm;
	}

	float FitMeasure(const URPGDataSubsystem& Data, const FRPGWandProps& Wand, const FRPGItemRow& Lead, const FRPGBondRow& Bond, float Recharge)
	{
		RPGBond::FHarm Best;
		for (const FName& Head : Wand.Heads)
		{
			const RPGBond::FHarm Harm = RPGBond::GetHeadHarm(Data, Head);
			Best.Single = FMath::Max(Best.Single, Harm.Single);
			Best.Group = FMath::Max(Best.Group, Harm.Group);
			Best.Press = FMath::Max(Best.Press, Harm.Press);
		}
		const RPGBond::FHarm Raw = GetRawHarm(Data, Wand, Lead, Recharge);
		// A trait makes it a little better, and together they never pass the rules, even with the best finish and where the estimate is too low.
		const bool bFused = Wand.Bond == RPGBond::Fused;
		const float Gain = RPGBond::Rule(TEXT("TraitGain")) * Wand.Traits.Num();
		const float Skill = 1.f + RPGBond::Rule(TEXT("SkillShare"));
		const float Single = FMath::Min(Bond.Single + Gain, RPGBond::Rule(TEXT("SingleCap")) / Skill / (1.f + RPGBond::Rule(bFused ? TEXT("FusedDoubt") : TEXT("Doubt"))));
		const float Group = FMath::Min(Bond.Group + Gain, RPGBond::Rule(TEXT("GroupCap")) / Skill / (1.f + RPGBond::Rule(bFused ? TEXT("FusedDoubt") : TEXT("GroupDoubt"))));
		float Measure = RPGBond::Rule(TEXT("MostMeasure"));
		if (Raw.Single > 0.f && Best.Single > 0.f)
		{
			Measure = FMath::Min(Measure, Single * Best.Single / Raw.Single);
			Measure = FMath::Min(Measure, RPGBond::Rule(TEXT("PressCap")) * Best.Press / FMath::Max(0.1f, Raw.Press));
		}
		if (Raw.Group > 0.f && Best.Group > 0.f)
		{
			Measure = FMath::Min(Measure, Group * Best.Group / Raw.Group);
		}
		return FMath::Clamp(Measure, 0.01f, RPGBond::Rule(TEXT("MostMeasure")));
	}

	const TCHAR* const TraitNames[] = { TEXT("None"), TEXT("ThirdFree"), TEXT("Splitting"), TEXT("KillEcho"), TEXT("Blood"), TEXT("Overcharge"), TEXT("Leech"), TEXT("Frenzy"),
		TEXT("Echoing"), TEXT("Piercing"), TEXT("Keen"), TEXT("Double") };

	/** How much each kind of thing strains the weapon. */
	struct FLoad
	{
		int32 Traits = 0;
		int32 Heads = 0;
		int32 Keen = 0;
		int32 Double = 0;
		int32 Catalyst = 0;
		int32 Sum() const { return Traits + Heads + Keen + Double + Catalyst; }
	};

	FLoad GetLoad(const URPGDataSubsystem& Data, const FRPGWandProps& Wand)
	{
		FLoad Load;
		for (const ERPGWandTrait Trait : Wand.Traits)
		{
			(Trait == ERPGWandTrait::Keen ? Load.Keen : Trait == ERPGWandTrait::Double ? Load.Double : Load.Traits) += RPGBond::GetTraitStrain(Trait);
		}
		if (const FRPGBondRow* Bond = RPGBond::FindBond(Wand.Bond))
		{
			Load.Heads = Bond->Strain + FMath::Max(0, Wand.Heads.Num() - 2) * FMath::RoundToInt(RPGBond::Rule(TEXT("StrainThirdHead")));
		}
		const FRPGTrophyRow* Heart = Wand.Heart.IsNone() ? nullptr : Data.FindTrophy(Wand.Heart);
		Load.Heads += Heart && Heart->IsMixed() ? FMath::RoundToInt(RPGBond::Rule(TEXT("StrainMixedHeart"))) : 0;
		Load.Catalyst = Wand.Catalyst.IsNone() ? 0 : FMath::RoundToInt(RPGBond::Rule(TEXT("StrainCatalyst")));
		return Load;
	}

	/** Of whatever weighs most. */
	void PutCurse(const URPGDataSubsystem& Data, FRPGWandProps& Wand)
	{
		Wand.Curse = NAME_None;
		Wand.CurseDepth = 0;
		const FLoad Load = GetLoad(Data, Wand);
		const int32 Over = Load.Sum() - RPGBond::GetBearing(Wand.Rank);
		if (Over <= 0)
		{
			return;
		}
		struct FKind
		{
			FName From;
			int32 Weight;
		};
		const FKind Kinds[] = { { TEXT("Double"), Load.Double }, { TEXT("Trait"), Load.Traits }, { TEXT("Head"), Load.Heads }, { TEXT("Keen"), Load.Keen }, { TEXT("Catalyst"), Load.Catalyst } };
		int32 Most = 0;
		for (const FKind& Kind : Kinds)
		{
			const FRPGCurseRow* Row = Get().Curses.FindByPredicate([&Kind](const FRPGCurseRow& Candidate) { return Candidate.From == Kind.From; });
			if (Row && Kind.Weight > Most)
			{
				Most = Kind.Weight;
				Wand.Curse = Row->Id;
			}
		}
		Wand.CurseDepth = Over > 2 ? 2 : 1;
	}
}

void RPGBond::Load()
{
	RPGBondPrivate::Get();
}

float RPGBond::Rule(const TCHAR* Name)
{
	const float* Value = RPGBondPrivate::Get().Numbers.Find(FName(Name));
	UE_CLOG(!Value, LogRPG, Error, TEXT("MergeRules.json has no %s"), Name);
	return Value ? *Value : 0.f;
}

const TArray<FRPGBondRow>& RPGBond::GetBonds()
{
	return RPGBondPrivate::Get().Bonds;
}

const FRPGBondRow* RPGBond::FindBond(FName Id)
{
	return Id.IsNone() ? nullptr : GetBonds().FindByPredicate([Id](const FRPGBondRow& Row) { return Row.Id == Id; });
}

const FRPGCurseRow* RPGBond::FindCurse(FName Id)
{
	return Id.IsNone() ? nullptr : RPGBondPrivate::Get().Curses.FindByPredicate([Id](const FRPGCurseRow& Row) { return Row.Id == Id; });
}

const TArray<FRPGCatalystRow>& RPGBond::GetCatalysts()
{
	return RPGBondPrivate::Get().Catalysts;
}

const FRPGCatalystRow* RPGBond::FindCatalyst(FName ItemId)
{
	return ItemId.IsNone() ? nullptr : GetCatalysts().FindByPredicate([ItemId](const FRPGCatalystRow& Row) { return Row.Id == ItemId; });
}

const FRPGTrophyRow* RPGBond::FindMixedHeart(const URPGDataSubsystem& Data, FName First, FName Second)
{
	if (First == Second || First.IsNone() || Second.IsNone())
	{
		return nullptr;
	}
	for (const FName& Id : Data.GetTrophyIds())
	{
		const FRPGTrophyRow* Row = Data.FindTrophy(Id);
		if (Row && Row->IsMixed() && Row->MadeOf.Contains(First) && Row->MadeOf.Contains(Second))
		{
			return Row;
		}
	}
	return nullptr;
}

const TCHAR* RPGBond::GetGraftText(FName Graft)
{
	return Graft == Dodge ? TEXT("Wakes at a perfect dodge") : Graft == Kill ? TEXT("Wakes when it has killed") : TEXT("Wakes when the third blow lands");
}

const TCHAR* RPGBond::GetFinishText(FName Finish)
{
	return Finish == Water ? TEXT("Water: ready sooner") : Finish == Blood ? TEXT("Blood: its own attack is harder") : Finish == Oil ? TEXT("Oil: its own attack is cheaper") : TEXT("");
}

FLinearColor RPGBond::GetFinishColor(FName Finish)
{
	return Finish == Water ? FLinearColor(0.35f, 0.62f, 1.f) : Finish == Blood ? FLinearColor(1.f, 0.08f, 0.06f) : Finish == Oil ? FLinearColor(0.85f, 0.6f, 0.2f) : FLinearColor::Black;
}

TArray<FName> RPGBond::GetAttacks(const URPGDataSubsystem& Data, const FRPGWandProps& Wand)
{
	TArray<FName> Attacks;
	for (const FName& Head : Wand.Heads.Num() > 0 ? Wand.Heads : TArray<FName>{ Wand.LookId })
	{
		if (const FRPGItemRow* Base = RPGBondPrivate::FindBase(Data, Head))
		{
			Attacks.Add(Base->Wand.SpellId);
		}
	}
	return Attacks;
}

RPGBond::FHarm RPGBond::GetHeadHarm(const URPGDataSubsystem& Data, FName Head)
{
	const FRPGItemRow* Base = RPGBondPrivate::FindBase(Data, Head);
	if (!Base)
	{
		return FHarm();
	}
	FRPGWandProps Alone = Base->Wand;
	Alone.LookId = Head;
	return RPGBondPrivate::GetRawHarm(Data, Alone, *Base, Base->Wand.Recharge);
}

RPGBond::FHarm RPGBond::GetHarm(const URPGDataSubsystem& Data, const FRPGWandProps& Wand)
{
	const FRPGItemRow* Lead = RPGBondPrivate::FindBase(Data, Wand.Heads.Num() > 0 ? Wand.Heads[0] : Wand.LookId);
	if (!Lead)
	{
		return FHarm();
	}
	FHarm Harm = RPGBondPrivate::GetRawHarm(Data, Wand, *Lead, Wand.Recharge);
	Harm.Single *= Wand.Measure;
	Harm.Group *= Wand.Measure;
	Harm.Press *= Wand.Measure;
	return Harm;
}

int32 RPGBond::GetTraitStrain(ERPGWandTrait Trait)
{
	const int32 Index = static_cast<int32>(Trait);
	return Index > 0 && Index < static_cast<int32>(UE_ARRAY_COUNT(RPGBondPrivate::TraitNames))
		? FMath::RoundToInt(Rule(*(FString(TEXT("Strain")) + RPGBondPrivate::TraitNames[Index]))) : 0;
}

int32 RPGBond::GetStrain(const URPGDataSubsystem& Data, const FRPGWandProps& Wand)
{
	return RPGBondPrivate::GetLoad(Data, Wand).Sum();
}

int32 RPGBond::GetBearing(int32 Rank)
{
	return FMath::RoundToInt(Rule(TEXT("BearBase")) + Rule(TEXT("BearPerRank")) * FMath::Max(1, Rank));
}

float RPGBond::GetRankHarm(int32 Rank)
{
	return 1.f + Rule(TEXT("RankHarm")) * (FMath::Max(1, Rank) - 1);
}

int32 RPGBond::GetRankPrice(int32 Rank)
{
	return Rank >= 2 && Rank <= FMath::RoundToInt(Rule(TEXT("MostRank"))) ? FMath::RoundToInt(Rule(*FString::Printf(TEXT("RankPrice%d"), Rank))) : 0;
}

int32 RPGBond::GetMeltWorth(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon)
{
	const int32 Fed = FMath::FloorToInt(Weapon.Wand.Fed * Rule(TEXT("MeltFed")));
	const FRPGItemRow* First = Weapon.Wand.IsMerged() ? Data.FindItem(Weapon.Wand.Parents[0]) : nullptr;
	const FRPGItemRow* Second = First ? Data.FindItem(Weapon.Wand.Parents[1]) : nullptr;
	if (First && Second)
	{
		// As much as both, without what their merging has melted already. So no way through the fire gives more than another.
		return FMath::Max(0, GetMeltWorth(Data, *First) + GetMeltWorth(Data, *Second) - Weapon.Wand.Melted) + Fed;
	}
	static const TCHAR* const Names[] = { TEXT("MeltCommon"), TEXT("MeltUncommon"), TEXT("MeltRare"), TEXT("MeltEpic"), TEXT("MeltLegendary") };
	return FMath::RoundToInt(Rule(Names[FMath::Clamp(static_cast<int32>(Weapon.Rarity), 0, 4)])) + Fed;
}

void RPGBond::WorkOut(const URPGDataSubsystem& Data, FRPGItemRow& Row)
{
	using namespace RPGBondPrivate;

	FRPGWandProps& Wand = Row.Wand;
	const FRPGBondRow* Bond = FindBond(Wand.Bond);
	Wand.Heads.RemoveAll([&Data](const FName& Head) { return !FindBase(Data, Head); });
	if (!Bond || Wand.Heads.Num() < 2)
	{
		// One head alone needs nothing that holds it.
		Wand.LookId = Wand.Heads.Num() > 0 ? Wand.Heads[0] : Wand.LookId;
		Wand.Bond = NAME_None;
		Wand.Heads.Reset();
		Bond = nullptr;
	}
	else
	{
		Wand.Heads.SetNum(FMath::Min(Wand.Heads.Num(), Bond->Heads));
		Wand.LookId = Wand.Heads[0];
	}
	const FRPGItemRow* Lead = FindBase(Data, Wand.LookId);
	if (!Lead)
	{
		return;
	}

	Wand.Rank = FMath::Clamp(Wand.Rank, 1, FMath::RoundToInt(Rule(TEXT("MostRank"))));
	Wand.Skill = FMath::IsFinite(Wand.Skill) ? FMath::Clamp(Wand.Skill, 0.f, 1.f) : 0.f;
	Wand.Finish = Wand.Finish == Water || Wand.Finish == Blood || Wand.Finish == Oil ? Wand.Finish : FName();
	Wand.Graft = Wand.Bond != Grafted ? FName() : Wand.Graft == Dodge || Wand.Graft == Kill ? Wand.Graft : ThirdBlow;
	Wand.Catalyst = FindCatalyst(Wand.Catalyst) ? Wand.Catalyst : FName();
	Wand.Traits.SetNum(FMath::Min(Wand.Traits.Num(), FMath::RoundToInt(Rule(TEXT("MostTraits")))));
	Wand.Family = Lead->Wand.Family;
	Wand.SpellId = Bond ? RPGSpellFusion::MakeBondId(Wand.Bond, GetAttacks(Data, Wand)) : Lead->Wand.SpellId;

	// Of the leading head. The rank is the only thing that makes a weapon stronger.
	Row.Stats.Reset();
	const float Strength = GetRankHarm(Wand.Rank) - 1.f;
	const float Chance = Lead->Stats.FindRef(ERPGStat::CritChance) + (Wand.Has(ERPGWandTrait::Keen) ? Rule(TEXT("KeenCrit")) : 0.f);
	const float Damage = Lead->Stats.FindRef(ERPGStat::CritDamage);
	for (const TPair<ERPGStat, float>& Stat : { TPair<ERPGStat, float>(ERPGStat::SpellPower, Strength), TPair<ERPGStat, float>(ERPGStat::CritChance, Chance),
		TPair<ERPGStat, float>(ERPGStat::CritDamage, Damage) })
	{
		if (Stat.Value > 0.f)
		{
			Row.Stats.Add(Stat.Key, Stat.Value);
		}
	}
	Wand.CastDelay = Lead->Wand.CastDelay;
	Wand.Spread = Lead->Wand.Spread;
	Wand.Recharge = Lead->Wand.Recharge * (Bond ? Bond->Recharge : 1.f);
	Wand.ManaMultiplier = Lead->Wand.ManaMultiplier * (Bond ? Bond->Cost : 1.f);
	Wand.SpellsPerCast = Wand.Has(ERPGWandTrait::Double) ? 2 : 1;
	Wand.Measure = Bond ? FitMeasure(Data, Wand, *Lead, *Bond, Wand.Recharge) : 1.f;

	const float Finished = Rule(TEXT("SkillShare")) * Wand.Skill;
	Wand.Measure *= Wand.Finish == Blood ? 1.f + Finished : 1.f;
	Wand.Recharge *= Wand.Finish == Water ? 1.f - Finished : 1.f;
	Wand.ManaMultiplier *= Wand.Finish == Oil ? 1.f - Finished : 1.f;

	PutCurse(Data, Wand);
	if (const FRPGCurseRow* Curse = FindCurse(Wand.Curse))
	{
		Wand.ManaMultiplier *= 1.f + Curse->Cost * Wand.CurseDepth;
		Wand.Recharge *= 1.f + Curse->Recharge * Wand.CurseDepth;
	}
}

int32 RPGBond::BringUnderRules(const URPGDataSubsystem& Data, FRPGItemRow& Row, int32 HighestRank, TFunctionRef<const FRPGItemRow*(FName)> Find)
{
	using namespace RPGBondPrivate;

	FRPGWandProps& Wand = Row.Wand;
	const float OldPower = FMath::Max(0.f, Row.Stats.FindRef(ERPGStat::SpellPower));
	const float OldCrit = Row.Stats.FindRef(ERPGStat::CritChance);
	const int32 OldCasts = Wand.SpellsPerCast;
	const TArray<ERPGWandTrait> OldTraits = Wand.Traits;
	float Marrow = 0.f;

	// Every attack in it came from a weapon that is still tied into it.
	const TArray<FName> Attacks = RPGSpellFusion::GetIngredients(Data, Wand.SpellId);
	TArray<FName> Heads;
	if (Attacks.Num() > 1)
	{
		TArray<FName> Leaves;
		TArray<FName> Pending = Wand.Parents;
		for (int32 Guard = 0; Pending.Num() > 0 && Guard < 400; ++Guard)
		{
			const FRPGItemRow* Parent = Find(Pending.Pop());
			if (!Parent)
			{
				continue;
			}
			if (Parent->Wand.Parents.Num() == 2)
			{
				Pending.Append(Parent->Wand.Parents);
			}
			else
			{
				Leaves.Add(Parent->Wand.LookId);
			}
		}
		Leaves.Add(Wand.LookId);
		for (const FName& Attack : RPGSpellFusion::RankIngredients(Data, Wand.SpellId))
		{
			const FName* Head = Leaves.FindByPredicate([&Data, Attack](const FName& Look)
			{
				const FRPGItemRow* Base = FindBase(Data, Look);
				return Base && Base->Wand.SpellId == Attack;
			});
			if (Head)
			{
				Heads.Add(*Head);
			}
		}
		Marrow += Rule(TEXT("LeftHead")) * (Attacks.Num() - Heads.Num());
	}
	// What it looked like leads, because that is the weapon that the player knows.
	Heads.StableSort([&Wand](const FName& A, const FName& B) { return A == Wand.LookId && B != Wand.LookId; });
	Wand.Bond = Heads.Num() > 1 ? Fused : FName();
	Wand.Heads = Wand.Bond.IsNone() ? TArray<FName>() : Heads;
	if (Heads.Num() == 1)
	{
		Wand.LookId = Heads[0];
	}

	Wand.Rank = FMath::Clamp(1 + FMath::RoundToInt(OldPower / FMath::Max(0.01f, Rule(TEXT("RankHarm")))), 1, FMath::Max(1, HighestRank));
	Marrow += Rule(TEXT("PaybackHarm")) * FMath::Max(0.f, OldPower - (GetRankHarm(Wand.Rank) - 1.f));
	Wand.Fed = Wand.Melted = 0;

	// As many of its traits as it bears. Nobody is cursed by loading a save.
	const FRPGItemRow* Lead = FindBase(Data, Wand.Heads.Num() > 0 ? Wand.Heads[0] : Wand.LookId);
	TArray<ERPGWandTrait> Wanted = OldTraits;
	if (OldCasts > 1)
	{
		Wanted.AddUnique(ERPGWandTrait::Double);
	}
	if (Lead && OldCrit > Lead->Stats.FindRef(ERPGStat::CritChance) + 0.5f * Rule(TEXT("KeenCrit")))
	{
		Wanted.AddUnique(ERPGWandTrait::Keen);
	}
	Wand.Traits.Reset();
	const int32 MostTraits = FMath::RoundToInt(Rule(TEXT("MostTraits")));
	for (const ERPGWandTrait Trait : Wanted)
	{
		Wand.Traits.Add(Trait);
		if (Wand.Traits.Num() > MostTraits || GetStrain(Data, Wand) > GetBearing(Wand.Rank))
		{
			Wand.Traits.Pop();
			Marrow += Rule(TEXT("PaybackTrait"));
		}
	}
	return FMath::RoundToInt(FMath::Min(Marrow, Rule(TEXT("MostPayback"))));
}
