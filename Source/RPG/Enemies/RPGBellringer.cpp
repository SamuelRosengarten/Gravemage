#include "Enemies/RPGBellringer.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "RPG.h"

namespace RPGBellringerTuning
{
	constexpr float FirstToll = 3.5f;
	constexpr float TollEvery = 10.f;
	constexpr float TollWindup = 2.4f;
	/** The moment in which the bell can be struck, at the end of the wind-up. Every blow before it takes something away. */
	constexpr float Moment = 0.75f;
	constexpr float ShortestMoment = 0.28f;
	constexpr float LostPerBlow = 0.12f;
	/** When the bell is at the end of a swing. Cast in wanderer_acting.py swings in the same rhythm. */
	constexpr float SwingTimes[] = { 0.5f, 1.05f, 1.6f };
	/** The bell takes most of what hits him while it swings. */
	constexpr float BehindBell = 0.45f;

	constexpr float WaveStart = 90.f;
	constexpr float WaveReach = 950.f;
	constexpr float WaveSpeed = 620.f;

	constexpr int32 WokenAtOnce = 3;
	constexpr int32 MostWoken = 6;
	constexpr float DazeSeconds = 4.f;
	/** Share of his health that his own bell costs him. */
	constexpr float EchoDamage = 0.06f;

	constexpr float SlamRange = 150.f;
	constexpr float SlamRadius = 165.f;
	constexpr float SlamWindup = 0.95f;
	constexpr float ClapperLength = 780.f;
	constexpr float ClapperHalfWidth = 48.f;
	constexpr float ClapperWindup = 1.05f;

	const FName BellBone(TEXT("bell"));
	const FName ClapperBone(TEXT("clapper"));
	const FName WokenId(TEXT("TolledDead"));
}

float ARPGBellringer::GetMomentStart() const
{
	using namespace RPGBellringerTuning;
	return TollWindup - FMath::Max(ShortestMoment, Moment - LostPerBlow * EarlyBlows);
}

ERPGWandererSign ARPGBellringer::GetSign() const
{
	return !IsWindingUp(Toll) || bRungBack ? ERPGWandererSign::None : StateTime < GetMomentStart() ? ERPGWandererSign::Wait : ERPGWandererSign::Strike;
}

float ARPGBellringer::GetSecondsToStrike() const
{
	return FMath::Max(0.f, GetMomentStart() - StateTime);
}

FVector ARPGBellringer::GetBellPlace() const
{
	return RPGEnemyCombat::GetBonePlace(Visual, RPGBellringerTuning::BellBone, GetActorLocation() + FVector(0.f, 0.f, GetHalfHeightFor(Row) * 0.6f));
}

void ARPGBellringer::OnFightStarted()
{
	Super::OnFightStarted();
	URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_Bellringer"));
	NextToll = Clock + RPGBellringerTuning::FirstToll;
	bRungBack = false;
}

void ARPGBellringer::OnFightEnded()
{
	Super::OnFightEnded();
	DropTheDead();
}

void ARPGBellringer::OnKilled()
{
	Super::OnKilled();
	DropTheDead();
}

void ARPGBellringer::TickStalk(float DeltaSeconds)
{
	using namespace RPGBellringerTuning;

	RPGEnemyCombat::ShowBone(Visual, ClapperBone, true);
	const float Gap = GetTargetGap();
	if (Clock >= NextToll)
	{
		EarlyBlows = 0;
		Swings = 0;
		bRungBack = false;
		BeginMove(Toll, TEXT("Cast"), TollWindup);
		return;
	}
	if (Clock >= NextAttackTime && Gap < SlamRange)
	{
		BeginMove(Slam, TEXT("Attack"), SlamWindup);
		AimShare = 0.f;
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Slam"), 1.25f, 620.f), GetGroundLocation(),
			GetGroundLocation() + AttackDirection * (GetBodyRadius() + SlamRadius * 0.7f), SlamRadius, SlamWindup, MakeShared<bool>(false)));
		return;
	}
	if (Clock >= NextAttackTime && Gap > 260.f && Gap < ClapperLength * 0.85f && HasLineOfSight())
	{
		BeginMove(Clapper, TEXT("Attack"), ClapperWindup);
		AimShare = 0.f;
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, MakeAttack(TEXT("Clapper"), 0.9f, 420.f), GetGroundLocation(),
			AttackDirection, ClapperLength, ClapperHalfWidth, ClapperWindup, MakeShared<bool>(false)));
		return;
	}
	TurnTowards(GetTargetDirection(), DeltaSeconds, 300.f);
	if (Gap > SlamRange * 0.6f && Target.Pawn)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

void ARPGBellringer::TickWarning(float DeltaSeconds)
{
	using namespace RPGBellringerTuning;

	Super::TickWarning(DeltaSeconds);
	if (Move != Toll)
	{
		return;
	}
	if (bRungBack)
	{
		RingBack();
		return;
	}
	if (Swings < static_cast<int32>(UE_ARRAY_COUNT(SwingTimes)) && StateTime >= SwingTimes[Swings])
	{
		++Swings;
		URPGEventSubsystem::PlayCue(this, TEXT("BellringerSwing"));
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Shockwave(*Field, GetGroundLocation(), 110.f + 55.f * Swings, FRPGFXLook(ERPGElement::Physical), 0.4f);
		}
	}
	const float Start = GetMomentStart();
	// The light of the coming moment never looks like the moment itself.
	Shine(GetBellPlace(), StateTime >= Start ? 1.f : 0.8f * StateTime / Start);
}

void ARPGBellringer::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	const ERPGWandererSign Sign = GetSign();
	if (Sign == ERPGWandererSign::Strike)
	{
		// On his next step, because this blow is still on its way through everyone who hears of it.
		bRungBack = true;
	}
	else if (Sign == ERPGWandererSign::Wait)
	{
		++EarlyBlows;
		URPGEventSubsystem::PlayCue(this, TEXT("ArmorHit"));
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Sparks(*Field, GetBellPlace(), Info.Knockback.GetSafeNormal() * -1.f, 60.f, 8, 620.f, FRPGFXLook(ERPGElement::Physical));
		}
	}
}

void ARPGBellringer::FilterDamage(const FRPGDamageInfo& Info, float& Amount)
{
	Super::FilterDamage(Info, Amount);
	Amount *= GetSign() == ERPGWandererSign::Wait ? RPGBellringerTuning::BehindBell : 1.f;
}

void ARPGBellringer::RingBack()
{
	using namespace RPGBellringerTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: the bell was rung back after %d early blows, %d dead fall"), EarlyBlows, Woken.Num());
	bRungBack = false;
	NextToll = Clock + DazeSeconds + TollEvery * 0.7f;
	URPGEventSubsystem::PlayCue(this, TEXT("SpotBell"));
	URPGEventSubsystem::PlayCue(this, TEXT("BellringerEcho"));
	Celebrate(GetBellPlace(), 620.f);
	DropTheDead();
	Daze(DazeSeconds);

	FRPGDamageInfo Echo;
	Echo.Amount = Row.MaxHealth * EchoDamage;
	Echo.SourceTeam = ERPGTeam::Player;
	Echo.SourceId = TEXT("Bellringer_Echo");
	Echo.HitLocation = GetBellPlace();
	Echo.Instigator = Target.Pawn;
	Health->ApplyDamage(Echo);
}

void ARPGBellringer::PerformMove()
{
	using namespace RPGBellringerTuning;

	if (Move == Toll)
	{
		if (bRungBack)
		{
			RingBack();
			return;
		}
		NextToll = Clock + TollEvery;
		URPGEventSubsystem::PlayCue(this, TEXT("SpotBell"));
		URPGEventSubsystem::PlayCue(this, TEXT("BellringerToll"));
		TrackEffect(ARPGEnemyHazard::SpawnShockwave(GetWorld(), MakeAttack(TEXT("Toll"), 1.f, 480.f), GetGroundLocation(), WaveStart, WaveReach, WaveSpeed));
		WakeTheDead();
		EndMove(0.9f, 0.8f);
		return;
	}
	if (Move == Slam)
	{
		RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation() + AttackDirection * (GetBodyRadius() + SlamRadius * 0.7f), SlamRadius, Row.Element, 4.f);
	}
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt() && Move == Slam)
	{
		RPGFX::Slam(*Field, GetGroundLocation() + AttackDirection * (GetBodyRadius() + SlamRadius * 0.7f), SlamRadius, Row.Element);
	}
	if (Move == Clapper)
	{
		// It hangs on the chain that flies out now.
		RPGEnemyCombat::ShowBone(Visual, ClapperBone, false);
	}
	EndMove(Move == Slam ? 0.8f : 0.7f, FMath::FRandRange(0.7f, 1.3f));
}

// --- The dead --------------------------------------------------------------------------------------------------------

void ARPGBellringer::WakeTheDead()
{
	using namespace RPGBellringerTuning;

	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	Woken.RemoveAllSwap([](const TWeakObjectPtr<ARPGEnemyCharacter>& Body) { return !Body.IsValid() || !Body->IsEnemyAlive(); });
	const int32 Count = FMath::Min(WokenAtOnce, MostWoken - Woken.Num());
	const float First = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Spawner && Index < Count; ++Index)
	{
		FVector Point;
		if (!FindRoom(First + 360.f * Index / Count, FMath::FRandRange(260.f, 420.f), Point))
		{
			continue;
		}
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Slam(*Field, Point, 85.f, ERPGElement::Void);
			RPGFX::Debris(*Field, Point, 9, 480.f, 14.f, ERPGFXRamp::Rock);
		}
		if (ARPGEnemyCharacter* Body = Cast<ARPGEnemyCharacter>(Spawner->SpawnEnemy(WokenId, FTransform(GetTargetDirection().Rotation(), Point))))
		{
			Body->Alert();
			Woken.Add(Body);
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the bell tolls, %d dead are up"), Woken.Num());
}

void ARPGBellringer::DropTheDead()
{
	// Out of the list first: every death is heard by everyone.
	const TArray<TWeakObjectPtr<ARPGEnemyCharacter>> Fallen = MoveTemp(Woken);
	Woken.Reset();
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Body : Fallen)
	{
		if (!Body.IsValid() || !Body->IsEnemyAlive())
		{
			continue;
		}
		const FVector Away = (Body->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
		FRPGDamageInfo Info;
		Info.Amount = Body->GetRow().MaxHealth * 10.f;
		Info.SourceTeam = ERPGTeam::Player;
		Info.SourceId = TEXT("Bellringer_Echo");
		Info.HitLocation = Body->GetActorLocation();
		Info.Knockback = Away * 500.f;
		Info.Instigator = Target.Pawn;
		Body->GetHealth()->ApplyDamage(Info);
	}
}
