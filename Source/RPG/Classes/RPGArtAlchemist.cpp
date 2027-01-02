#include "Classes/RPGArtAlchemist.h"

#include "Classes/RPGArtKit.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Forge/RPGForge.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellProjectile.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGAlchemistTuning
{
	/** Shorter than this is a throw. */
	constexpr float Tap = 0.28f;
	/** The vials that the key throws, in this order. */
	constexpr ERPGElement Vials[] = { ERPGElement::Fire, ERPGElement::Frost, ERPGElement::Lightning, ERPGElement::Void };
	constexpr int32 VialCount = UE_ARRAY_COUNT(Vials);
	constexpr float VialSpeed = 1700.f;
	constexpr float ShortestThrow = 160.f;

	/** Smaller and weaker strikes than these are drops, bites and thrown blades. */
	constexpr float LeastSplash = 60.f;
	constexpr float LeastForce = 0.9f;
	constexpr float PuddleShare = 0.95f;
	constexpr float LeastPuddle = 85.f;
	constexpr float MostPuddle = 210.f;
	constexpr float BiteEvery = 0.5f;
	constexpr float ShowEvery = 0.8f;
	/** Two puddles touch from this share of both radii on. */
	constexpr float Touch = 0.92f;

	// In strikes, and cm
	constexpr float Firedamp = 1.9f;
	constexpr float FiredampRadius = 300.f;
	constexpr float LiveWater = 0.42f;
	constexpr int32 LiveWaterPulses = 4;
	constexpr float LiveWaterEvery = 0.45f;
	constexpr float BlackIce = 0.5f;
	constexpr float BlackIceSeconds = 1.5f;
	constexpr float BlackIceRadius = 260.f;
	constexpr float Steam = 0.9f;
	constexpr float SteamRadius = 320.f;
	constexpr float SteamSeconds = 3.f;
	/** What gets through to somebody whom nobody can see. */
	constexpr float SteamShare = 0.6f;
	constexpr float Harvest = 0.7f;
	constexpr float HarvestRadius = 430.f;
	constexpr float HarvestPull = -900.f;
	constexpr float HarvestStrength = 1.8f;
	constexpr float Fizz = 1.05f;
	constexpr float FizzRadius = 240.f;

	const FName Modifier(TEXT("AlchemistArt"));
	const FName TastePrice(TEXT("AlchemistTaste"));

	/** Whether these two are those two, in any order. */
	static bool Are(ERPGElement A, ERPGElement B, ERPGElement One, ERPGElement Other)
	{
		return (A == One && B == Other) || (A == Other && B == One);
	}
}

void URPGArtAlchemist::Begin()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(GetPlayer()))
	{
		StrikeHandle = Events->OnWorldStruck.AddUObject(this, &URPGArtAlchemist::HandleStrike);
	}
}

void URPGArtAlchemist::End()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(GetPlayer()))
	{
		Events->OnWorldStruck.Remove(StrikeHandle);
	}
	OnRest();
}

void URPGArtAlchemist::BeginPath(FName PathId)
{
	OnRest();
}

void URPGArtAlchemist::OnRest()
{
	Puddles.Reset();
	Currents.Reset();
	SteamUntil = -1.0;
	PressedAt = -1.0;
	if (const ARPGMageCharacter* Player = GetPlayer())
	{
		Player->GetStats()->SetModifiers(RPGAlchemistTuning::Modifier, {});
	}
}

// --- Puddles ---------------------------------------------------------------------------------------------------------

void URPGArtAlchemist::HandleStrike(const FRPGWorldStrike& Strike)
{
	using namespace RPGAlchemistTuning;
	if (bWorking || Strike.Instigator.Get() != GetPlayer() || Strike.bDirect || Strike.Arc < 359.f || Strike.Radius < LeastSplash || Strike.Force < LeastForce)
	{
		return;
	}
	Pour(Strike.Element, Strike.Location, FMath::Clamp(Strike.Radius * PuddleShare, LeastPuddle, MostPuddle));
}

void URPGArtAlchemist::Pour(ERPGElement Element, const FVector& Ground, float Radius)
{
	using namespace RPGAlchemistTuning;
	URPGEventSubsystem::PlayCueAt(GetPlayer(), TEXT("FlaskBreaks"), Ground);
	URPGEventSubsystem::PlayCueAt(GetPlayer(), TEXT("PuddleHiss"), Ground);
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(GetPlayer());
	if (!Events || !Events->HasFloor(Ground))
	{
		return;
	}
	const float Seconds = Number(TEXT("Seconds"), 7.f);
	FPuddle Fresh;
	Fresh.Element = Element;
	// Strikes are told at the height of a body.
	Fresh.Ground = RPGTerrain::Drop(GetPlayer(), FVector(Ground.X, Ground.Y, RPGArtKit::GetGround(*GetPlayer()).Z));
	Fresh.Radius = Radius;
	Fresh.Left = Seconds;
	Fresh.NextBite = BiteEvery;

	bool bGrows = false;
	for (FPuddle& Old : Puddles)
	{
		if (Old.Element == Element && FVector::Dist2D(Old.Ground, Fresh.Ground) < (Old.Radius + Radius) * 0.6)
		{
			// More of the same: it gets larger and begins anew.
			Old.Left = Seconds;
			Old.Radius = FMath::Min(MostPuddle * 1.2f, FMath::Max(Old.Radius, Radius) * 1.08f);
			Old.NextShow = 0.f;
			Fresh = Old;
			bGrows = true;
			break;
		}
	}

	const auto IsFresh = [&Fresh](const FPuddle& Old) { return Old.Element == Fresh.Element && Old.Ground.Equals(Fresh.Ground, 1.0); };
	const int32 Meets = Puddles.IndexOfByPredicate([&Fresh](const FPuddle& Old)
	{
		return Old.Element != Fresh.Element && FVector::Dist2D(Old.Ground, Fresh.Ground) < (Old.Radius + Fresh.Radius) * Touch;
	});
	if (Meets != INDEX_NONE)
	{
		const FPuddle First = Puddles[Meets];
		// Both are used up, before anybody dies of it and strikes the world once more.
		Puddles.RemoveAll(IsFresh);
		if (Number(TEXT("KeepsFirst"), 0.f) <= 0.f)
		{
			Puddles.RemoveAll([&First](const FPuddle& Old) { return Old.Element == First.Element && Old.Ground.Equals(First.Ground, 1.0); });
		}
		React(First, Fresh);
		return;
	}
	if (!bGrows)
	{
		if (Puddles.Num() >= FMath::Clamp(FMath::RoundToInt32(Number(TEXT("Most"), 5.f)), 1, 8))
		{
			Puddles.RemoveAt(0);
		}
		Puddles.Add(Fresh);
	}
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		RPGFX::Aftermath(*Field, Fresh.Ground, Fresh.Radius * 2.1f, FRPGFXLook(Element), Seconds);
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: a puddle of %s, radius %.0f, %d in all"), *UEnum::GetValueAsString(Element), Fresh.Radius, Puddles.Num());
}

void URPGArtAlchemist::TickPuddles(float DeltaTime)
{
	using namespace RPGAlchemistTuning;
	ARPGMageCharacter* Player = GetPlayer();
	ARPGFXField* Field = RPGArtKit::GetField(Player);
	TGuardValue<bool> Guard(bWorking, true);
	for (int32 Index = Puddles.Num() - 1; Index >= 0; --Index)
	{
		FPuddle& Puddle = Puddles[Index];
		Puddle.Left -= DeltaTime;
		Puddle.NextBite -= DeltaTime;
		Puddle.NextShow -= DeltaTime;
		if (Puddle.Left <= 0.f)
		{
			Puddles.RemoveAt(Index);
			continue;
		}
		if (Field && Puddle.NextShow <= 0.f)
		{
			Puddle.NextShow = ShowEvery;
			const FVector Over = Puddle.Ground + FVector(0.0, 0.0, 25.0);
			const FRPGFXLook Look(Puddle.Element);
			if (Puddle.Element == ERPGElement::Nature)
			{
				RPGFX::Spores(*Field, Over, Puddle.Radius * 0.8f, 4, Look);
			}
			else if (Puddle.Element == ERPGElement::Fire)
			{
				RPGFX::Smoke(*Field, Over, Puddle.Radius * 0.6f, 2, ERPGFXRamp::Fire, 0.5f);
			}
			else
			{
				RPGFX::Glitter(*Field, Over, FVector(Puddle.Radius * 0.7, Puddle.Radius * 0.7, 14.0), 4, Look, ShowEvery);
			}
		}
		if (Puddle.NextBite > 0.f)
		{
			continue;
		}
		Puddle.NextBite = BiteEvery;
		const FPuddle Now = Puddle;
		FRPGSpellCast Bite = RPGArtKit::MakeBlow(*Player, Now.Element, Number(TEXT("BiteStrikes"), 0.13f) * Now.Strength, 0.f, ERPGBlowWeight::Light);
		Bite.CritChance = 0.f;
		Bite.PostureScale = 0.f;
		Bite.SpellPower *= FMath::Max(0.f, 1.f + Bite.AfflictionPower);
		for (const TWeakObjectPtr<AActor>& In : RPGSpellCombat::FindTargets(GetWorld(), Now.Ground, Now.Radius))
		{
			if (AActor* Victim = In.Get())
			{
				RPGSpellCombat::Hit(Bite, Victim, Victim->GetActorLocation(), FVector::ZeroVector);
			}
		}
		if (!Puddles.IsValidIndex(Index))
		{
			// Somebody's death has ended everything, the path included.
			break;
		}
	}
}

// --- Reactions -------------------------------------------------------------------------------------------------------

void URPGArtAlchemist::Burst(const FVector& Ground, float Radius, ERPGElement Element, ERPGElement Second, float Strikes, float Knockback)
{
	FRPGSpellCast Blast = RPGArtKit::MakeBlow(*GetPlayer(), Element, Strikes * Number(TEXT("Reaction"), 1.f), Knockback, ERPGBlowWeight::Heavy);
	Blast.Kind = ERPGBlowKind::Slam;
	Blast.Death = ERPGBlowDeath::Crushed;
	Blast.Look = FRPGFXLook(Element, Second);
	Blast.Row.Radius = Radius;
	Blast.Row.Infusions = { Element };
	Blast.Row.Infusions.AddUnique(Second);
	const FVector Middle = Ground + FVector(0.0, 0.0, 60.0);
	RPGSpellCombat::ShowBlast(Blast, GetWorld(), Middle, Radius, 1.3f);
	RPGSpellCombat::HitArea(Blast, GetWorld(), Middle, Radius, FVector::ForwardVector);
}

void URPGArtAlchemist::Say(FName Reaction, const TCHAR* OwnName, const TCHAR* OwnText)
{
	const RPGForge::FReaction* Forged = RPGForge::FindReactionRow(Reaction);
	const TCHAR* const Name = Forged ? Forged->Name : OwnName;
	URPGEventSubsystem::PlayCue(GetPlayer(), FName(*(TEXT("ArtReaction_") + Reaction.ToString())));
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: two puddles react: %s"), Name);
	if (!Known.Contains(Reaction))
	{
		Known.Add(Reaction);
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(GetPlayer()))
		{
			Events->OnNotification.Broadcast(FText::FromString(FString::Printf(TEXT("%s: %s"), Name, OwnText)));
		}
	}
}

void URPGArtAlchemist::React(const FPuddle& First, const FPuddle& Then)
{
	using namespace RPGAlchemistTuning;
	ARPGMageCharacter* Player = GetPlayer();
	UWorld* World = GetWorld();
	const FVector Ground = RPGTerrain::Drop(Player, FMath::Lerp(First.Ground, Then.Ground, 0.5));
	const ERPGElement A = First.Element;
	const ERPGElement B = Then.Element;
	TGuardValue<bool> Guard(bWorking, true);

	if (Are(A, B, ERPGElement::Nature, ERPGElement::Fire))
	{
		Say(TEXT("Firedamp"), TEXT("Firedamp"), TEXT("acid and fire explode"));
		URPGEventSubsystem::PlayCueAt(Player, TEXT("FireExplosion"), Ground);
		Burst(Ground, FiredampRadius, ERPGElement::Fire, ERPGElement::Nature, Firedamp, 950.f);
	}
	else if (Are(A, B, ERPGElement::Frost, ERPGElement::Lightning))
	{
		Say(TEXT("LiveWater"), TEXT("Live water"), TEXT("lightning runs through the cold water for a while"));
		FCurrent& Current = Currents.AddDefaulted_GetRef();
		Current.Ground = Ground;
		Current.Radius = static_cast<float>(FVector::Dist2D(First.Ground, Then.Ground)) * 0.5f + FMath::Max(First.Radius, Then.Radius);
		Current.Pulses = LiveWaterPulses;
	}
	else if (Are(A, B, ERPGElement::Nature, ERPGElement::Frost))
	{
		Say(TEXT("BlackIce"), TEXT("Black ice"), TEXT("frozen acid holds their feet"));
		Burst(Ground, BlackIceRadius, ERPGElement::Frost, ERPGElement::Nature, BlackIce, 0.f);
		for (const TWeakObjectPtr<AActor>& In : RPGSpellCombat::FindTargets(World, Ground, BlackIceRadius))
		{
			// Heavy ones are only slowed, which Freeze knows.
			URPGFrostSlowComponent::Freeze(In.Get(), BlackIceSeconds, FRPGFXLook::ElementColor(ERPGElement::Frost));
		}
	}
	else if (Are(A, B, ERPGElement::Fire, ERPGElement::Frost))
	{
		Say(TEXT("Steam"), TEXT("Steam"), TEXT("it scalds them, and hides whoever stands in it"));
		Burst(Ground, SteamRadius, ERPGElement::Fire, ERPGElement::Frost, Steam, 260.f);
		SteamAt = Ground;
		SteamUntil = RPGArtKit::Now(Player) + SteamSeconds;
		if (ARPGFXField* Field = RPGArtKit::GetField(Player))
		{
			RPGFX::Smoke(*Field, Ground + FVector(0.0, 0.0, 60.0), SteamRadius * 0.8f, 14, ERPGFXRamp::White, 0.55f);
		}
	}
	else if (A == ERPGElement::Void || B == ERPGElement::Void)
	{
		Say(TEXT("Harvest"), TEXT("Gathered harvest"), TEXT("the hole drags them into what it was poured on"));
		Burst(Ground, HarvestRadius, ERPGElement::Void, A == ERPGElement::Void ? B : A, Harvest, HarvestPull);
		// The other one drinks the hole.
		FPuddle Fed = A == ERPGElement::Void ? Then : First;
		Fed.Ground = Ground;
		Fed.Radius = FMath::Min(MostPuddle * 1.2f, Fed.Radius * 1.3f);
		Fed.Left = Number(TEXT("Seconds"), 7.f);
		Fed.NextShow = 0.f;
		Fed.Strength = HarvestStrength;
		Puddles.RemoveAll([&Fed](const FPuddle& Old) { return Old.Element == Fed.Element && FVector::Dist2D(Old.Ground, Fed.Ground) < Fed.Radius; });
		Puddles.Add(Fed);
		if (ARPGFXField* Field = RPGArtKit::GetField(Player))
		{
			RPGFX::Aftermath(*Field, Fed.Ground, Fed.Radius * 2.1f, FRPGFXLook(Fed.Element), Fed.Left);
		}
	}
	else
	{
		Say(TEXT("Fizz"), TEXT("It did not like that"), TEXT("two things that should not meet burst, and do what both of them do"));
		Burst(Ground, FizzRadius, B, A, Fizz, 520.f);
	}
}

void URPGArtAlchemist::TickCurrents(float DeltaTime)
{
	using namespace RPGAlchemistTuning;
	for (int32 Index = Currents.Num() - 1; Index >= 0; --Index)
	{
		FCurrent& Current = Currents[Index];
		Current.Next -= DeltaTime;
		if (Current.Next > 0.f)
		{
			continue;
		}
		Current.Next = LiveWaterEvery;
		const FVector Ground = Current.Ground;
		const float Radius = Current.Radius;
		if (--Current.Pulses <= 0)
		{
			Currents.RemoveAt(Index);
		}
		TGuardValue<bool> Guard(bWorking, true);
		FRPGSpellCast Shock = RPGArtKit::MakeBlow(*GetPlayer(), ERPGElement::Lightning, LiveWater * Number(TEXT("Reaction"), 1.f), 40.f, ERPGBlowWeight::Light);
		ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(GetPlayer());
		for (int32 Bolt = 0; FX && Bolt < 3; ++Bolt)
		{
			const FVector Way = FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * Radius * 0.9;
			FX->Lightning(Ground - Way + FVector(0.0, 0.0, 12.0), Ground + Way + FVector(0.0, 0.0, 12.0), Shock.Look, 6.f);
		}
		RPGSpellCombat::HitArea(Shock, GetWorld(), Ground + FVector(0.0, 0.0, 40.0), Radius, FVector::ForwardVector);
		if (!Currents.IsValidIndex(Index - 1))
		{
			break;
		}
	}
}

void URPGArtAlchemist::OnFilterHurt(const FRPGDamageInfo& Info, float& Amount)
{
	using namespace RPGAlchemistTuning;
	if (Info.SourceTeam == ERPGTeam::Enemy && RPGArtKit::Now(GetPlayer()) < SteamUntil && FVector::Dist2D(SteamAt, GetPlayer()->GetActorLocation()) < SteamRadius)
	{
		Amount *= SteamShare;
	}
}

// --- The taster ------------------------------------------------------------------------------------------------------

void URPGArtAlchemist::Taste(float DeltaTime)
{
	using namespace RPGAlchemistTuning;
	NextTaste -= DeltaTime;
	if (Number(TEXT("Tastes"), 0.f) <= 0.f || NextTaste > 0.f)
	{
		return;
	}
	constexpr float Every = 0.5f;
	NextTaste = Every;
	ARPGMageCharacter* Player = GetPlayer();
	TMap<ERPGStat, float> Stats;
	for (const FPuddle& Puddle : Puddles)
	{
		if (FVector::Dist2D(Puddle.Ground, Player->GetActorLocation()) > Puddle.Radius)
		{
			continue;
		}
		switch (Puddle.Element)
		{
		case ERPGElement::Frost: Stats.Add(ERPGStat::Armor, Number(TEXT("TasteArmor"), 45.f)); break;
		case ERPGElement::Nature: Stats.Add(ERPGStat::StaminaRegen, Number(TEXT("TasteBreath"), 0.5f)); break;
		case ERPGElement::Lightning: Stats.Add(ERPGStat::AttackSpeed, Number(TEXT("TasteSpeed"), 0.12f)); break;
		default: Stats.Add(ERPGStat::SpellPower, Number(TEXT("TastePower"), 0.16f)); break;
		}
	}
	Player->GetStats()->SetModifiers(Modifier, Stats);
	URPGHealthComponent* Health = Player->GetHealth();
	const float Price = Health->GetMaxHealth() * Number(TEXT("TasteCost"), 0.012f) * Every;
	// It makes nobody sick who is already dying.
	if (Stats.Num() > 0 && Health->GetHealthFraction() > 0.2f)
	{
		FRPGDamageInfo Sip;
		Sip.Amount = Price * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
		Sip.SourceTeam = ERPGTeam::Neutral;
		Sip.SourceId = TastePrice;
		Sip.HitLocation = Player->GetActorLocation();
		Sip.Instigator = Player;
		Health->ApplyDamage(Sip);
	}
}

// --- The key ---------------------------------------------------------------------------------------------------------

ERPGElement URPGArtAlchemist::GetVial(int32 Ahead) const
{
	return RPGAlchemistTuning::Vials[(InHand + Ahead) % RPGAlchemistTuning::VialCount];
}

bool URPGArtAlchemist::Press()
{
	if (GetPlayer()->IsHindered())
	{
		return false;
	}
	PressedAt = RPGArtKit::Now(GetPlayer());
	return true;
}

void URPGArtAlchemist::Release(float Held)
{
	if (PressedAt >= 0.0 && Held < RPGAlchemistTuning::Tap && GetPlayer()->GetHealth()->IsAlive())
	{
		Throw();
	}
	PressedAt = -1.0;
}

void URPGArtAlchemist::Throw()
{
	using namespace RPGAlchemistTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!RPGArtKit::Pay(*Player, Number(TEXT("VialCost"), 16.f)))
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
		return;
	}
	const FVector Me = Player->GetActorLocation();
	const FVector Way = Player->GetAimDirection();
	const float Distance = FMath::Clamp(static_cast<float>(FVector::Dist2D(Player->GetAimPoint(), Me)), ShortestThrow, Number(TEXT("Range"), 1000.f));
	const int32 Count = Number(TEXT("Twins"), 0.f) > 0.f ? 2 : 1;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FRPGSpellCast Vial = RPGArtKit::MakeBlow(*Player, GetVial(Index), Number(TEXT("VialStrikes"), 0.45f), 160.f, ERPGBlowWeight::Medium);
		Vial.Row.Family = ERPGWeaponFamily::Flask;
		Vial.Row.Shape = ERPGSpellShape::Projectile;
		Vial.Row.Range = Distance;
		Vial.Row.Radius = Number(TEXT("VialRadius"), 130.f);
		// The second one comes a moment later, so that there is something for it to meet.
		Vial.Row.Speed = VialSpeed * (Index == 0 ? 1.f : 0.86f);
		const float Aside = Count > 1 ? (Index == 0 ? -2.5f : 2.5f) : 0.f;
		ARPGSpellProjectile::Launch(GetWorld(), Vial, Me + FVector(0.0, 0.0, 10.0), Way.RotateAngleAxis(Aside, FVector::UpVector));
	}
	InHand = (InHand + Count) % VialCount;
	Player->FaceAim(0.35f);
	Player->GetVisual()->PlayBlow(TEXT("Swing1"), TEXT("Attack"), 0.4f, 0.05f);
	Player->Commit(0.f, 0.3f, 0.45f);
	URPGEventSubsystem::PlayCue(Player, TEXT("FlaskThrow"));
}

void URPGArtAlchemist::Tick(float DeltaTime)
{
	const ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	if (!Player->GetHealth()->IsAlive())
	{
		if (Puddles.Num() > 0 || Currents.Num() > 0)
		{
			OnRest();
		}
		return;
	}
	if (PressedAt >= 0.0 && RPGArtKit::Now(Player) - PressedAt >= RPGAlchemistTuning::Tap)
	{
		// Held: the next vial, and the one after it if it is held on.
		PressedAt = RPGArtKit::Now(Player) + RPGAlchemistTuning::Tap * 0.5;
		InHand = (InHand + 1) % RPGAlchemistTuning::VialCount;
		URPGEventSubsystem::PlayCue(Player, TEXT("Hover"));
	}
	TickPuddles(DeltaTime);
	TickCurrents(DeltaTime);
	Taste(DeltaTime);
}

void URPGArtAlchemist::Describe(FRPGArtView& View) const
{
	// The vials in the order in which they are thrown. The first one is in the hand.
	View.Gathered = RPGAlchemistTuning::VialCount;
	View.Most = RPGAlchemistTuning::VialCount;
	for (int32 Ahead = 0; Ahead < RPGAlchemistTuning::VialCount; ++Ahead)
	{
		View.Colors.Add(FRPGFXLook::ElementColor(GetVial(Ahead)));
	}
	View.Cost = Number(TEXT("VialCost"), 16.f);
	View.bPrimed = Puddles.ContainsByPredicate([this](const FPuddle& Puddle) { return Puddle.Element != GetVial(0); });
	View.RefusedAt = FMath::Max(View.RefusedAt, RefusedAt);
}

float URPGArtAlchemist::WantsKey(const AActor& Prey) const
{
	const FVector There = Prey.GetActorLocation();
	const bool bReacts = Puddles.ContainsByPredicate([this, &There](const FPuddle& Puddle)
	{
		return Puddle.Element != GetVial(0) && FVector::Dist2D(Puddle.Ground, There) < Puddle.Radius + 120.0;
	});
	const bool bReaches = FVector::Dist2D(GetPlayer()->GetActorLocation(), There) < Number(TEXT("Range"), 1000.f);
	return bReacts && bReaches && GetPlayer()->GetStats()->GetMana() > Number(TEXT("VialCost"), 16.f) + 10.f ? 0.1f : -1.f;
}
