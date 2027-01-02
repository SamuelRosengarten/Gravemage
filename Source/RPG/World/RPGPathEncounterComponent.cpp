#include "World/RPGPathEncounterComponent.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PawnMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"
#include "World/RPGBarrierComponent.h"

namespace RPGPathEncounter
{
	/** Between the trigger of the boss and its arrival. */
	constexpr float BossDelay = 1.5f;
	/** After this many failures the area goes on without its boss. */
	constexpr int32 MaxBossFailures = 3;
	/** Room between a body and the edge of the court. */
	constexpr double EdgeMargin = 90.0;
	/** Nobody is outside before they are this far from the court. */
	constexpr double OutsideMargin = 60.0;
	constexpr float OutsidePatience = 0.5f;
	/** The player's body, and a little more. */
	constexpr float PlayerRadius = 50.f;
	constexpr float FloorDelay = 3.f;
	constexpr double Everywhere = 1000000.0;

#if !UE_BUILD_SHIPPING
	TAutoConsoleVariable<bool> CVarPeace(TEXT("rpg.Peace"), false, TEXT("No fight starts on a path, for looking around"));
#endif
}

void URPGPathEncounterComponent::StartPath(const FRPGEncounterData& InPath, FName InBossId, const TArray<TObjectPtr<URPGBarrierComponent>>& InBarriers,
	FRPGEncounterSpawn InSpawn)
{
	Start(FRPGEncounterData(), InBossId, FRPGEncounterData::ToPoint(InPath.Boss.At), nullptr, nullptr, InSpawn);
	Path = InPath;
	Barriers = InBarriers;
	Won.Init(false, GetBossIndex() + 1);
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	bStageHasFloors = Events && Events->Floors.Num() > 0;
}

int32 URPGPathEncounterComponent::GetWaveCount() const
{
	int32 Count = 0;
	for (const FRPGFight& Fight : Path.Fights)
	{
		Count += Fight.Waves.Num();
	}
	return Count;
}

// --- Course ----------------------------------------------------------------------------------------------------------

void URPGPathEncounterComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	APawn* Player = FindPlayer();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	if (Health && Health->IsAlive())
	{
		if (bLocked)
		{
			KeepInside(*Player, DeltaTime);
		}
		else if (HasBossRisen() && IsBossAlive() && HasBarriers(Current))
		{
			// Back for another try.
			const FVector2D Point(Player->GetActorLocation());
			if (GetInnerCourt().IsInsideOrOn(Point) && IsClearOfBarriers(Current, Point))
			{
				Lock(Current, true);
			}
		}
	}
	if (FloorTime >= 0.f)
	{
		FloorTime -= DeltaTime;
		if (FloorTime < 0.f)
		{
			SetCourtFloor(false);
		}
	}
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
}

void URPGPathEncounterComponent::TickWaiting(const APawn* Player, bool bPresent)
{
	if (!bPresent)
	{
		return;
	}
#if !UE_BUILD_SHIPPING
	if (RPGPathEncounter::CVarPeace.GetValueOnGameThread())
	{
		return;
	}
#endif
	const FVector2D Point(Player->GetActorLocation());
	for (int32 Fight = 0; Fight <= GetBossIndex(); ++Fight)
	{
		const FBox2D Trigger = FRPGEncounterData::ToBox(Path.GetFight(Fight).Trigger);
		if (!Won[Fight] && Trigger.bIsValid && Trigger.IsInsideOrOn(Point))
		{
			Armed = Fight;
		}
	}
	if (Armed != INDEX_NONE)
	{
		const FBox2D Inside = FRPGEncounterData::ToBox(Path.GetFight(Armed).Court);
		if ((!Inside.bIsValid || Inside.IsInsideOrOn(Point)) && IsClearOfBarriers(Armed, Point))
		{
			Begin(Armed, Point);
		}
	}
}

void URPGPathEncounterComponent::Begin(int32 Fight, const FVector2D& PlayerPoint)
{
	const FRPGFight& Row = Path.GetFight(Fight);
	Current = Fight;
	Armed = INDEX_NONE;
	Checkpoint = PlayerPoint;
	Court = FRPGEncounterData::ToBox(Row.Court);
	OutsideTime = 0.f;
	FloorTime = -1.f;
	WavesBefore = 0;
	for (int32 Index = 0; Index < Fight && Index < Path.Fights.Num(); ++Index)
	{
		WavesBefore += Path.Fights[Index].Waves.Num();
	}
	Wave = INDEX_NONE;
	Data.Waves = Row.Waves;
	Data.Gates = Row.Gates;
	if (Data.Gates.Num() < 2)
	{
		const FVector2D Middle = GetMiddle();
		Data.Gates = { Middle.X, Middle.Y };
	}
	SetCourtFloor(true);
	Lock(Fight, true);

	if (Fight == GetBossIndex())
	{
		UE_LOG(LogRPG, Log, TEXT("Encounter: the boss fight begins"));
		Data.Waves.Reset();
		BossFailures = 0;
		bCircleCleared = false;
		Step = EStep::Rising;
		Timer = RPGPathEncounter::BossDelay;
		return;
	}
	UE_LOG(LogRPG, Log, TEXT("Encounter: fight %d of %d begins"), Fight + 1, Path.Fights.Num());
	if (Data.Waves.IsEmpty())
	{
		FinishWaves();
	}
	else
	{
		BeginWave();
	}
}

void URPGPathEncounterComponent::FinishWaves()
{
	UE_LOG(LogRPG, Log, TEXT("Encounter: fight %d of %d won"), Current + 1, Path.Fights.Num());
	Won[Current] = true;
	Lock(Current, false);
	SetCourtFloor(false);
	Step = EStep::Waiting;
	Announce(NSLOCTEXT("RPGEncounter", "WayOpen", "The way is open."));
}

void URPGPathEncounterComponent::HandleBossFailed()
{
	if (++BossFailures >= RPGPathEncounter::MaxBossFailures)
	{
		UE_LOG(LogRPG, Error, TEXT("Encounter: going on without the boss '%s'"), *BossId.ToString());
		Step = EStep::Done;
		OnBossMissing.ExecuteIfBound();
	}
}

void URPGPathEncounterComponent::HandleBossDefeated()
{
	if (Current != INDEX_NONE)
	{
		Lock(Current, false);
	}
	Won.Last() = true;
	FloorTime = RPGPathEncounter::FloorDelay;
}

void URPGPathEncounterComponent::DismissAttackers()
{
	Queue.Reset();
	for (const TWeakObjectPtr<AActor>& Attacker : Attackers)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Attacker.Get());
		if (Health && Health->IsAlive())
		{
			Attacker->Destroy();
		}
	}
	Attackers.Reset();
}

void URPGPathEncounterComponent::HandlePlayerRespawn()
{
	if (Current == INDEX_NONE || Won[Current])
	{
		return;
	}
	Lock(Current, false);
	if (Step == EStep::Done)
	{
		// The boss waits in its court.
		return;
	}
	UE_LOG(LogRPG, Log, TEXT("Encounter: fight %d was lost and starts over"), Current + 1);
	DismissAttackers();
	SetCourtFloor(false);
	Wave = INDEX_NONE;
	// It begins again as soon as the player stands there, trigger or not. Otherwise they could walk on without winning.
	Armed = Current;
	Step = EStep::Waiting;
}

bool URPGPathEncounterComponent::GetCheckpoint(FVector2D& OutPoint) const
{
	if (Current == INDEX_NONE)
	{
		return false;
	}
	OutPoint = Checkpoint;
	return true;
}

void URPGPathEncounterComponent::SkipToBoss()
{
	APawn* Player = FindPlayer();
	if (!Player || Step == EStep::Rising || Step == EStep::Done)
	{
		return;
	}
	DismissAttackers();
	for (int32 Fight = 0; Fight < GetBossIndex(); ++Fight)
	{
		Won[Fight] = true;
		Lock(Fight, false);
	}
	SetCourtFloor(false);

	Court = FRPGEncounterData::ToBox(Path.Boss.Court);
	const FBox2D Trigger = FRPGEncounterData::ToBox(Path.Boss.Trigger);
	const FVector2D Point = FindSpot(Trigger.bIsValid ? Trigger.GetCenter() : Ritual - FVector2D(600.0, 0.0));
	MovePlayer(*Player, Point);
	Begin(GetBossIndex(), Point);
}

// --- Places ----------------------------------------------------------------------------------------------------------

FVector2D URPGPathEncounterComponent::GetMiddle() const
{
	return Court.bIsValid ? Court.GetCenter() : Checkpoint;
}

FVector2D URPGPathEncounterComponent::GetGoal() const
{
	if (Step != EStep::Waiting)
	{
		return GetMiddle();
	}
	int32 Next = Armed;
	for (int32 Fight = 0; Fight <= GetBossIndex() && Next == INDEX_NONE; ++Fight)
	{
		Next = Won[Fight] ? INDEX_NONE : Fight;
	}
	if (Next == INDEX_NONE)
	{
		return GetMiddle();
	}
	const FRPGFight& Row = Path.GetFight(Next);
	// Once the trigger is entered, the rest of the way into the court.
	const FBox2D Place = FRPGEncounterData::ToBox(Armed == INDEX_NONE ? Row.Trigger : Row.Court);
	return Place.bIsValid ? Place.GetCenter() : GetMiddle();
}

bool URPGPathEncounterComponent::IsPlayerPresent(const APawn* Player) const
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	return Health && Health->IsAlive()
		&& (Step == EStep::Waiting || !Court.bIsValid || Court.ExpandBy(RPGPathEncounter::OutsideMargin).IsInsideOrOn(FVector2D(Player->GetActorLocation())));
}

bool URPGPathEncounterComponent::IsLost(const FVector& Location) const
{
	return Super::IsLost(Location) || (Court.bIsValid && !Court.ExpandBy(RPGPathEncounter::OutsideMargin).IsInsideOrOn(FVector2D(Location)));
}

FBox2D URPGPathEncounterComponent::GetInnerCourt() const
{
	if (!Court.bIsValid)
	{
		return Court;
	}
	const FVector2D Half = Court.GetExtent();
	return Court.ExpandBy(FVector2D(-FMath::Min(Half.X, RPGPathEncounter::EdgeMargin), -FMath::Min(Half.Y, RPGPathEncounter::EdgeMargin)));
}

FVector2D URPGPathEncounterComponent::FindSpot(const FVector2D& Point) const
{
	if (!Court.bIsValid)
	{
		return Point;
	}
	const FVector2D Nearest = GetInnerCourt().GetClosestPointTo(Point);
	constexpr int32 Tries = 12;
	for (int32 Try = 0; Try <= Tries; ++Try)
	{
		const FVector2D Spot = FMath::Lerp(Nearest, Court.GetCenter(), double(Try) / Tries);
		if (IsSpotFree(Spot))
		{
			return Spot;
		}
	}
	return Nearest;
}

FVector2D URPGPathEncounterComponent::ChooseGate()
{
	const FVector2D Gate = Super::ChooseGate();
	const bool bGood = !Court.bIsValid || (GetInnerCourt().IsInsideOrOn(Gate) && IsSpotFree(Gate));
	return bGood ? Gate : FindSpot(Gate);
}

void URPGPathEncounterComponent::MovePlayer(APawn& Player, const FVector2D& Point)
{
	if (UPawnMovementComponent* Movement = Player.GetMovementComponent())
	{
		Movement->StopMovementImmediately();
	}
	const FVector Location = RPGTerrain::Stand(Player, Point);
	if (!Player.TeleportTo(Location, Player.GetActorRotation()))
	{
		Player.SetActorLocation(Location, false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void URPGPathEncounterComponent::KeepInside(APawn& Player, float DeltaTime)
{
	const FVector2D Point(Player.GetActorLocation());
	const bool bInside = !Court.bIsValid || Court.ExpandBy(RPGPathEncounter::OutsideMargin).IsInsideOrOn(Point);
	OutsideTime = bInside ? 0.f : OutsideTime + DeltaTime;
	if (OutsideTime > RPGPathEncounter::OutsidePatience)
	{
		OutsideTime = 0.f;
		UE_LOG(LogRPG, Warning, TEXT("Encounter: the player got out of the court at %s and is brought back"), *Point.ToString());
		MovePlayer(Player, FindSpot(Point));
	}
}

// --- Barriers and floor ----------------------------------------------------------------------------------------------

bool URPGPathEncounterComponent::HasBarriers(int32 Fight) const
{
	return Barriers.ContainsByPredicate([Fight](const URPGBarrierComponent* Barrier) { return Barrier && Barrier->GetFight() == Fight; });
}

bool URPGPathEncounterComponent::IsClearOfBarriers(int32 Fight, const FVector2D& Point) const
{
	return !Barriers.ContainsByPredicate([Fight, &Point](const URPGBarrierComponent* Barrier)
	{
		return Barrier && Barrier->GetFight() == Fight && Barrier->Touches(Point, RPGPathEncounter::PlayerRadius);
	});
}

void URPGPathEncounterComponent::Lock(int32 Fight, bool bClose)
{
	for (URPGBarrierComponent* Barrier : Barriers)
	{
		if (Barrier && Barrier->GetFight() == Fight)
		{
			Barrier->SetClosed(bClose);
		}
	}
	if (Fight == Current)
	{
		bLocked = bClose && HasBarriers(Fight);
	}
}

void URPGPathEncounterComponent::SetCourtFloor(bool bOn)
{
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events || bStageHasFloors)
	{
		return;
	}
	if (bOn && Court.bIsValid)
	{
		// The first match counts, so the court goes before the rest of the world.
		const FVector2D Far(RPGPathEncounter::Everywhere, RPGPathEncounter::Everywhere);
		Events->Floors = { Court, FBox2D(-Far, Far) };
		bCourtFloor = true;
	}
	else if (bCourtFloor)
	{
		Events->Floors.Reset();
		bCourtFloor = false;
	}
}
