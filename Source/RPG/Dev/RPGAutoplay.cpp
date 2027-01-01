#include "Dev/RPGAutoplay.h"

#if !UE_BUILD_SHIPPING

#include "Algo/Reverse.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Enemies/RPGEnemyCombat.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Engine/HitResult.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputSubsystems.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGPickup.h"
#include "Oaths/RPGOathComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "World/RPGPathEncounterComponent.h"
#include "World/RPGZoneGenerator.h"

namespace RPGAutoplayTuning
{
	constexpr double ThinkInterval = 0.08;
	constexpr float BodyRadius = 38.f;
	/** Starts to back off when an enemy is closer than this. */
	constexpr double KeepAway = 470.0;
	constexpr double KeepAwayFromBoss = 620.0;
	/** Walks closer when its target is further away than this. */
	constexpr double ShootFrom = 950.0;
	/** The same for those who carry a blade. They only step back from what is about to hit them. */
	constexpr double MeleeKeepAway = 85.0;
	constexpr double MeleeKeepAwayFromBoss = 150.0;
	constexpr double MeleeFrom = 190.0;
	/** How long the shield stays up once an enemy lifts its weapon. */
	constexpr double GuardSeconds = 0.9;
	constexpr double DashCooldown = 0.95;
	constexpr double PotionPause = 1.7;
	/** Share of its health below which it forgets its oath. */
	constexpr float Desperate = 0.18f;
	constexpr double LootReach = 2200.0;
	constexpr double ErrandPatience = 6.0;
	/** Without a wound on any enemy for this long, it says who is left and where. */
	constexpr double StuckAfter = 45.0;
	constexpr double GiveUpAfter = 300.0;
	/** In one area. */
	constexpr double LongestRun = 2700.0;
	/** Time for the ending to show, and to show twice if it is broken. */
	constexpr double AfterEnding = 9.0;
	/** Size of a cell of the grid on which it looks for its way, and the room it wants around itself. */
	constexpr double RouteCell = 80.0;
	constexpr float RouteRadius = 46.f;
	constexpr int32 RouteLimit = 30000;
	constexpr double RouteInterval = 1.5;
	/** After looking everywhere in vain, which is slow. */
	constexpr double RouteRest = 5.0;

	template <typename InterfaceType>
	const InterfaceType* FindOn(const AActor* Actor)
	{
		if (Actor)
		{
			for (UActorComponent* Component : Actor->GetComponents())
			{
				if (const InterfaceType* Found = Cast<InterfaceType>(Component))
				{
					return Found;
				}
			}
		}
		return nullptr;
	}
}

FRPGAutoplay::FRPGAutoplay(UWorld& InWorld, const FString& SkillName, bool bInQuitAtEnd, bool bInJourney)
	: World(&InWorld)
	, bQuitAtEnd(bInQuitAtEnd)
	, bJourney(bInJourney)
{
	if (SkillName == TEXT("weak"))
	{
		Skill = { TEXT("weak"), 0.5f, 0.45f, 12.f, 0.55f, 0.35f };
	}
	else if (SkillName == TEXT("strong"))
	{
		Skill = { TEXT("strong"), 0.92f, 0.2f, 3.f, 0.88f, 0.5f };
	}
}

void FRPGAutoplay::Start()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get()))
	{
		Events->OnDamageDealt.AddSP(this, &FRPGAutoplay::HandleDamage);
		Events->OnEnemyKilled.AddSP(this, &FRPGAutoplay::HandleKill);
		Events->OnNotification.AddSP(this, &FRPGAutoplay::HandleNotification);
	}
	Total.Start = Now();
	Total.Level = GetLevel();
	LastProgress = Now();
	const ARPGZoneGenerator* Zone = FindGenerator();
	KnownZone = Zone ? Zone->GetZoneId() : FName();
	ZoneSince = Now();
	UE_LOG(LogRPG, Display, TEXT("Autoplay: started in %s, %s player, level %d"), *KnownZone.ToString(), Skill.Name, Total.Level);
	if (!FindEncounter())
	{
		UE_LOG(LogRPG, Warning, TEXT("Autoplay: this zone has no waves. The bot fights whatever is near, but nothing will end the run."));
	}
}

double FRPGAutoplay::Now() const
{
	return World.IsValid() ? World->GetTimeSeconds() : 0.0;
}

APlayerController* FRPGAutoplay::GetController() const
{
	return World.IsValid() ? World->GetFirstPlayerController() : nullptr;
}

const ARPGZoneGenerator* FRPGAutoplay::FindGenerator() const
{
	for (TActorIterator<ARPGZoneGenerator> It(World.Get()); It; ++It)
	{
		return *It;
	}
	return nullptr;
}

const URPGEncounterComponent* FRPGAutoplay::FindEncounter() const
{
	const ARPGZoneGenerator* Zone = FindGenerator();
	return Zone ? Zone->GetEncounter() : nullptr;
}

bool FRPGAutoplay::IsOnPath() const
{
	return Cast<URPGPathEncounterComponent>(FindEncounter()) != nullptr;
}

int32 FRPGAutoplay::GetLevel() const
{
	const APlayerController* PC = GetController();
	const IRPGProgressSource* Source = RPGAutoplayTuning::FindOn<IRPGProgressSource>(PC ? PC->GetPawn() : nullptr);
	return Source ? Source->GetProgress().Level : 1;
}

// --- Log -------------------------------------------------------------------------------------------------------------

void FRPGAutoplay::HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	const APlayerController* PC = GetController();
	if (PC && Victim == PC->GetPawn())
	{
		Stage.Damage += Applied;
		Total.Damage += Applied;
	}
	else
	{
		LastProgress = Now();
	}
}

void FRPGAutoplay::HandleKill(const FRPGEnemyKilledEvent& Event)
{
	++Stage.Kills;
	++Total.Kills;
	LastProgress = Now();
	if (Event.bBoss && EndedAt <= 0.0)
	{
		EndedAt = Now();
		EndStage(TEXT("won"));
	}
}

void FRPGAutoplay::HandleNotification(const FText& Message)
{
	if (EndedAt > 0.0 && !bFinished)
	{
		UE_LOG(LogRPG, Display, TEXT("Autoplay: message %.1f s after the boss: %s"), Now() - EndedAt, *Message.ToString());
	}
}

void FRPGAutoplay::BeginStage(const FString& Name)
{
	Stage = FStage();
	Stage.Name = Name;
	Stage.Start = Now();
	Stage.Level = GetLevel();
	bStageOpen = true;
	LastProgress = Now();
	LastReport = Now();
	UE_LOG(LogRPG, Display, TEXT("Autoplay: %s begins at %.1f s, level %d"), *Name, Now() - Total.Start, Stage.Level);
}

void FRPGAutoplay::EndStage(const TCHAR* Result)
{
	if (!bStageOpen)
	{
		return;
	}
	bStageOpen = false;
	UE_LOG(LogRPG, Display, TEXT("Autoplay: %s %s: %.1f s, level %d > %d, kills %d, damage taken %.0f, lowest health %.0f%%, deaths %d, potions %d"),
		*Stage.Name, Result, Now() - Stage.Start, Stage.Level, GetLevel(), Stage.Kills, Stage.Damage, 100.f * Stage.LowestHealth, Stage.Deaths, Stage.Potions);
}

void FRPGAutoplay::Track(const ARPGMageCharacter& Mage)
{
	const URPGHealthComponent* Health = Mage.GetHealth();
	const float Fraction = Health->GetHealthFraction();
	Stage.LowestHealth = FMath::Min(Stage.LowestHealth, Fraction);
	Total.LowestHealth = FMath::Min(Total.LowestHealth, Fraction);
	const bool bDead = !Health->IsAlive();
	if (bDead && !bWasDead)
	{
		++Stage.Deaths;
		++Total.Deaths;
		const FVector Location = Mage.GetActorLocation();
		UE_LOG(LogRPG, Display, TEXT("Autoplay: died at %.1f s in %s, at X %.0f Y %.0f"), Now() - Total.Start,
			bStageOpen ? *Stage.Name : TEXT("a pause"), Location.X, Location.Y);
	}
	bWasDead = bDead;

	const URPGEncounterComponent* Encounter = FindEncounter();
	if (!Encounter || EndedAt > 0.0)
	{
		return;
	}
	if (Encounter->IsWaveRunning() && Encounter->GetWaveNumber() != KnownWave)
	{
		// Only a fight that starts over goes from wave to wave without a pause.
		EndStage(TEXT("lost"));
		KnownWave = Encounter->GetWaveNumber();
		BeginStage(FString::Printf(TEXT("wave %d of %d"), KnownWave, Encounter->GetWaveCount()));
	}
	else if (!Encounter->IsWaveRunning() && bStageOpen && !bBossStage)
	{
		EndStage(Encounter->GetWaveNumber() < KnownWave ? TEXT("lost") : TEXT("cleared"));
		// The same wave may come again after a death.
		KnownWave = 0;
	}
	if (Encounter->HasBossRisen() && !bBossStage)
	{
		bBossStage = true;
		BeginStage(TEXT("boss"));
	}

	// Also between the waves: a pause that never ends is as much of a dead end as an enemy behind a wall.
	if (Now() - FMath::Max(LastProgress, LastReport) > RPGAutoplayTuning::StuckAfter)
	{
		ReportStuck(Mage);
	}
}

void FRPGAutoplay::ReportStuck(const ARPGMageCharacter& Mage)
{
	LastReport = Now();
	const FVector Me = Mage.GetActorLocation();
	UE_LOG(LogRPG, Warning, TEXT("Autoplay: STUCK in %s, no enemy hurt for %.0f s. Player at X %.0f Y %.0f, %d enemies left"),
		bStageOpen ? *Stage.Name : TEXT("a pause"), Now() - LastProgress, Me.X, Me.Y, Foes.Num());
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
	{
		if (const ARPGEnemyCharacter* Foe = Weak.Get())
		{
			const FVector Location = Foe->GetActorLocation();
			UE_LOG(LogRPG, Warning, TEXT("Autoplay: STUCK   %s is %s at X %.0f Y %.0f Z %.0f, health %.0f"), *Foe->GetRow().Id.ToString(), Foe->GetStateText(),
				Location.X, Location.Y, Location.Z, Foe->GetHealth()->GetHealth());
		}
	}
}

void FRPGAutoplay::Finish(const TCHAR* Result)
{
	bFinished = true;
	UE_LOG(LogRPG, Display, TEXT("Autoplay: %s. Total %.1f s, level %d, kills %d, damage taken %.0f, deaths %d, potions %d"), Result,
		(EndedAt > 0.0 ? EndedAt : Now()) - Total.Start, GetLevel(), Total.Kills, Total.Damage, Total.Deaths, Total.Potions);
	APlayerController* PC = GetController();
	if (bQuitAtEnd && PC)
	{
		PC->ConsoleCommand(TEXT("quit"));
	}
}

bool FRPGAutoplay::WatchZone()
{
	const ARPGZoneGenerator* Zone = FindGenerator();
	if (!Zone)
	{
		return true;
	}
	if (Zone->GetZoneId() == KnownZone)
	{
		bExitOpen = Zone->IsPortalOpen();
		return true;
	}
	UE_LOG(LogRPG, Display, TEXT("Autoplay: from %s to %s after %.1f s, level %d"), *KnownZone.ToString(), *Zone->GetZoneId().ToString(), Now() - ZoneSince, GetLevel());
	const bool bWalkedOut = bExitOpen;
	KnownZone = Zone->GetZoneId();
	ZoneSince = Now();
	LastProgress = Now();
	KnownWave = 0;
	bBossStage = false;
	bStageOpen = false;
	bExitOpen = false;
	EndedAt = 0.0;
	Ignored.Reset();
	Route.Reset();
	NextRoute = 0.0;
	if (bWalkedOut && !bJourney)
	{
		Finish(TEXT("FINISHED, the exit works"));
		return false;
	}
	return true;
}

// --- Decisions -------------------------------------------------------------------------------------------------------

void FRPGAutoplay::Tick(float DeltaTime)
{
	const APlayerController* PC = GetController();
	ARPGMageCharacter* Mage = PC ? Cast<ARPGMageCharacter>(PC->GetPawn()) : nullptr;
	if (!Mage || bFinished || !WatchZone())
	{
		return;
	}
	Track(*Mage);
	const ARPGZoneGenerator* Zone = FindGenerator();
	if (EndedAt > 0.0 && Now() - EndedAt > RPGAutoplayTuning::AfterEnding && !(Zone && Zone->HasExit()))
	{
		Finish(TEXT("FINISHED, the boss is dead"));
		return;
	}
	if (Now() - LastProgress > RPGAutoplayTuning::GiveUpAfter || Now() - ZoneSince > RPGAutoplayTuning::LongestRun)
	{
		ReportStuck(*Mage);
		Finish(TEXT("FAILED, the run does not end"));
		return;
	}
	if (!Mage->GetHealth()->IsAlive())
	{
		HeldSlot = INDEX_NONE;
		return;
	}

	if (Now() >= NextThink)
	{
		NextThink = Now() + RPGAutoplayTuning::ThinkInterval;
		Look(*Mage);
		Think(*Mage);
	}
	PressKeys(*Mage);
}

bool FRPGAutoplay::CanSee(const FVector& Me, const AActor* Other) const
{
	if (!Other)
	{
		return false;
	}
	const FVector There = Other->GetActorLocation();
	FHitResult Hit;
	return !RPGEnemyCombat::SweepObstacles(World.Get(), FVector(Me.X, Me.Y, 80.0), FVector(There.X, There.Y, 80.0), 14.f, Hit);
}

void FRPGAutoplay::Look(ARPGMageCharacter& Mage)
{
	const FVector Me = Mage.GetActorLocation();
	Foes.Reset();
	double Best = TNumericLimits<double>::Max();
	const ARPGEnemyCharacter* Previous = Target.Get();
	const URPGOathComponent* Oaths = KeepsOath(Mage, ERPGOathRule::StrongestFirst) ? Mage.FindComponentByClass<URPGOathComponent>() : nullptr;
	const ARPGEnemyCharacter* Marked = Oaths ? Oaths->GetStrongest() : nullptr;
	Target.Reset();
	for (TActorIterator<ARPGEnemyCharacter> It(World.Get()); It; ++It)
	{
		ARPGEnemyCharacter* Foe = *It;
		if (!Foe->IsEnemyAlive())
		{
			continue;
		}
		Foes.Add(Foe);
		// Archers first, and rather the one it is already shooting at. Whoever is behind something counts as far away.
		double Score = FVector::Dist2D(Me, Foe->GetActorLocation());
		Score -= Foe->GetRow().Behavior == ERPGEnemyBehavior::Ranged ? 200.0 : 0.0;
		Score -= Foe == Previous ? 150.0 : 0.0;
		Score -= Foe == Marked ? 900.0 : 0.0;
		Score += CanSee(Me, Foe) ? 0.0 : 1500.0;
		if (Score < Best)
		{
			Best = Score;
			Target = Foe;
		}
	}
	// Forgets attacks that are over, so that the next one of the same enemy is a new surprise.
	for (auto It = Noticed.CreateIterator(); It; ++It)
	{
		const AActor* Threat = It.Key().Get();
		const ARPGEnemyCharacter* Foe = Cast<ARPGEnemyCharacter>(Threat);
		if (!Threat || (Foe && !Foe->IsAttacking()))
		{
			It.RemoveCurrent();
		}
	}
}

bool FRPGAutoplay::Notices(const AActor* Threat)
{
	FNotice* Known = Noticed.Find(Threat);
	if (!Known)
	{
		Known = &Noticed.Add(Threat);
		Known->bNoticed = FMath::FRand() < Skill.Notice;
		Known->ReactAt = Now() + Skill.Reaction * FMath::FRandRange(0.8f, 1.3f);
	}
	return Known->bNoticed && Now() >= Known->ReactAt;
}

FVector FRPGAutoplay::FindWayOut(const FVector& Me)
{
	constexpr float Body = RPGAutoplayTuning::BodyRadius;
	FVector Out = FVector::ZeroVector;
	bWantsDash = false;

	/** Sideways out of a lane, on the side it is already on. */
	const auto LeaveLane = [&Me, &Out](const FVector& Origin, const FVector& Direction, double HalfWidth, double& OutAlong)
	{
		const FVector Offset = (Me - Origin) * FVector(1.0, 1.0, 0.0);
		OutAlong = FVector::DotProduct(Offset, Direction);
		const FVector Side(-Direction.Y, Direction.X, 0.0);
		const double Aside = FVector::DotProduct(Offset, Side);
		if (OutAlong <= 0.0 || FMath::Abs(Aside) >= HalfWidth)
		{
			return false;
		}
		Out += Side * (Aside >= 0.0 ? 1.0 : -1.0);
		return true;
	};

	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
	{
		const ARPGEnemyCharacter* Foe = Weak.Get();
		if (!Foe || !Foe->IsAttacking() || !Notices(Foe))
		{
			continue;
		}
		const FRPGEnemyRow& Row = Foe->GetRow();
		const FVector There = Foe->GetActorLocation();
		const double Distance = FVector::Dist2D(Me, There);
		const double FoeRadius = Foe->GetSimpleCollisionRadius();
		if (Row.Behavior == ERPGEnemyBehavior::Melee)
		{
			// The marked circle in front of the body.
			const FVector Center = There + Foe->GetAttackDirection() * (FoeRadius + Row.AttackRange * 0.5);
			const double Reach = Row.AttackRange * 0.5 + 20.0 + Body;
			if (FVector::Dist2D(Me, Center) < Reach + 25.0)
			{
				Out += (Me - There).GetSafeNormal2D() * 1.5;
				bWantsDash |= Foe->GetAttackProgress() > 0.6f && FVector::Dist2D(Me, Center) < Reach;
			}
			continue;
		}
		if (Row.Behavior == ERPGEnemyBehavior::Ranged)
		{
			// The arrow itself is what it dodges.
			continue;
		}
		double Along = 0.0;
		const bool bInLane = Distance < 1500.0 && LeaveLane(There, Foe->GetAttackDirection(), FoeRadius + Body + 45.0, Along);
		const bool bCharging = Foe->GetVelocity().Size2D() > 900.0;
		bWantsDash |= bInLane && bCharging && Along < 450.0;
		if (Row.Behavior == ERPGEnemyBehavior::Boss && !bCharging && Distance < 460.0)
		{
			// Whatever it is, it is worse up close.
			Out += (Me - There).GetSafeNormal2D() * 1.5;
			bWantsDash |= Foe->GetAttackProgress() > 0.7f && Foe->GetAttackProgress() < 1.f && Distance < 400.0;
		}
	}

	for (TActorIterator<ARPGEnemyProjectile> It(World.Get()); It; ++It)
	{
		double Along = 0.0;
		const double Seconds = FVector::Dist2D(Me, It->GetActorLocation()) / FMath::Max(1.f, It->GetSpeed());
		if (Seconds < 0.8 && Notices(*It) && LeaveLane(It->GetActorLocation(), It->GetDirection(), It->GetHitRadius() + Body + 20.0, Along))
		{
			bWantsDash |= Seconds < 0.2;
		}
	}

	for (TActorIterator<ARPGEnemyHazard> It(World.Get()); It; ++It)
	{
		if (It->IsThorns())
		{
			// The ring is safe inside.
			const FVector Inwards = (It->GetActorLocation() - Me) * FVector(1.0, 1.0, 0.0);
			if (Inwards.Size2D() > It->GetRadius() - Body - 60.0)
			{
				Out += Inwards.GetSafeNormal2D() * 3.0;
			}
			continue;
		}
		if (!It->IsDangerous())
		{
			continue;
		}
		if (It->IsLane())
		{
			double Along = 0.0;
			if (Notices(*It) && LeaveLane(It->GetActorLocation(), It->GetLaneDirection(), It->GetRadius() + Body + 30.0, Along))
			{
				bWantsDash |= It->GetTimeLeft() < 0.35f;
			}
			continue;
		}
		const FVector Away = (Me - It->GetActorLocation()) * FVector(1.0, 1.0, 0.0);
		const double Distance = Away.Size2D();
		if (It->IsShockwave())
		{
			const double Seconds = (Distance - It->GetRadius()) / FMath::Max(1.f, It->GetRingSpeed());
			if (Seconds > 0.0 && Seconds < 0.18 && Notices(*It))
			{
				// Through the front, towards where it came from.
				Out -= Away.GetSafeNormal2D() * 3.0;
				bWantsDash = true;
			}
		}
		else if (Distance < It->GetRadius() + Body * 0.35 + 40.0 && Notices(*It))
		{
			Out += (Away.IsNearlyZero(1.0) ? FVector(0.0, 1.0, 0.0) : Away.GetSafeNormal2D()) * 2.0;
			bWantsDash |= It->GetTimeLeft() < 0.35f && Distance < It->GetRadius() + Body * 0.35;
		}
	}
	return Out.GetSafeNormal2D();
}

FVector FRPGAutoplay::ChooseErrand(const FVector& Me)
{
	const URPGEncounterComponent* Encounter = FindEncounter();
	const URPGEnemySpawnSubsystem* Paths = World->GetSubsystem<URPGEnemySpawnSubsystem>();
	// In the courtyard somewhere on the near side of the circle, to see the boss rise from a distance.
	FVector Goal = Encounter ? FVector(Encounter->GetGoal(), 0.0) : Me;
	const ARPGZoneGenerator* Zone = FindGenerator();
	if (Zone && Zone->IsPortalOpen())
	{
		Goal = Zone->GetPortalLocation();
	}

	const AActor* Nearest = nullptr;
	double Best = RPGAutoplayTuning::LootReach;
	for (TActorIterator<ARPGPickup> It(World.Get()); It; ++It)
	{
		const double Distance = FVector::Dist2D(Me, It->GetLandingPoint());
		if (Distance < Best && !Ignored.Contains(*It) && (!Paths || Paths->SharesFloor(Me, It->GetLandingPoint())))
		{
			Best = Distance;
			Nearest = *It;
			Goal = It->GetLandingPoint();
		}
	}
	if (Errand.Get() != Nearest)
	{
		Errand = Nearest;
		ErrandSince = Now();
	}
	else if (Nearest && Now() - ErrandSince > RPGAutoplayTuning::ErrandPatience)
	{
		Ignored.Add(Nearest);
	}

	const FVector Waypoint = IsOnPath() ? FindRoute(Me, Goal) : Paths ? Paths->GetWaypoint(Me, Goal) : Goal;
	UE_LOG(LogRPG, Verbose, TEXT("Autoplay: errand from %s to %s over %s, %s"), *Me.ToCompactString(), *Goal.ToCompactString(), *Waypoint.ToCompactString(), Nearest ? *Nearest->GetName() : TEXT("no loot"));
	return FVector::Dist2D(Me, Waypoint) > 45.0 ? (Waypoint - Me).GetSafeNormal2D() : FVector::ZeroVector;
}

void FRPGAutoplay::PlanRoute(const FVector& Me, const FVector& Goal)
{
	constexpr double Cell = RPGAutoplayTuning::RouteCell;
	const auto ToCell = [](const FVector& Point) { return FIntPoint(FMath::FloorToInt32(Point.X / Cell), FMath::FloorToInt32(Point.Y / Cell)); };
	const auto ToPoint = [](const FIntPoint& At) { return FVector((At.X + 0.5) * Cell, (At.Y + 0.5) * Cell, 0.0); };

	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get());
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGAutoplayRoute), false);
	TMap<FIntPoint, bool> Known;
	const auto IsFree = [&](const FIntPoint& At)
	{
		if (const bool* Found = Known.Find(At))
		{
			return *Found;
		}
		const FVector Point = ToPoint(At);
		// High enough above the ground, which is a wall like any other to this test.
		const bool bFree = (!Events || Events->HasFloor(Point))
			&& !World->OverlapAnyTestByObjectType(Point + FVector(0.0, 0.0, 90.0), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
				FCollisionShape::MakeSphere(RPGAutoplayTuning::RouteRadius), Params);
		Known.Add(At, bFree);
		return bFree;
	};

	struct FOpen
	{
		double Score = 0.0;
		FIntPoint At = FIntPoint::ZeroValue;
	};
	const auto IsBetter = [](const FOpen& A, const FOpen& B) { return A.Score < B.Score; };
	const auto Remaining = [&](const FIntPoint& At) { return FVector::Dist2D(ToPoint(At), Goal); };

	const FIntPoint First = ToCell(Me);
	TArray<FOpen> Open;
	TMap<FIntPoint, double> Cost;
	TMap<FIntPoint, FIntPoint> From;
	TSet<FIntPoint> Closed;
	Open.HeapPush({ Remaining(First), First }, IsBetter);
	Cost.Add(First, 0.0);
	FIntPoint Best = First;
	double BestRemaining = Remaining(First);
	while (Open.Num() > 0 && Closed.Num() < RPGAutoplayTuning::RouteLimit && BestRemaining > Cell)
	{
		FOpen Next;
		Open.HeapPop(Next, IsBetter);
		bool bSeen = false;
		Closed.Add(Next.At, &bSeen);
		if (bSeen)
		{
			continue;
		}
		if (Remaining(Next.At) < BestRemaining)
		{
			BestRemaining = Remaining(Next.At);
			Best = Next.At;
		}
		const double CostHere = Cost.FindChecked(Next.At);
		for (int32 X = -1; X <= 1; ++X)
		{
			for (int32 Y = -1; Y <= 1; ++Y)
			{
				const FIntPoint There = Next.At + FIntPoint(X, Y);
				if ((X == 0 && Y == 0) || Closed.Contains(There) || !IsFree(There))
				{
					continue;
				}
				// Not around a corner.
				if (X != 0 && Y != 0 && (!IsFree(Next.At + FIntPoint(X, 0)) || !IsFree(Next.At + FIntPoint(0, Y))))
				{
					continue;
				}
				const double NewCost = CostHere + (X != 0 && Y != 0 ? UE_DOUBLE_SQRT_2 : 1.0) * Cell;
				const double* OldCost = Cost.Find(There);
				if (!OldCost || NewCost < *OldCost)
				{
					Cost.Add(There, NewCost);
					From.Add(There, Next.At);
					Open.HeapPush({ NewCost + Remaining(There), There }, IsBetter);
				}
			}
		}
	}

	Route.Reset();
	for (FIntPoint At = Best; At != First; At = From.FindChecked(At))
	{
		Route.Add(ToPoint(At));
	}
	Algo::Reverse(Route);
	const bool bArrives = BestRemaining <= Cell;
	if (bArrives)
	{
		Route.Add(FVector(Goal.X, Goal.Y, 0.0));
	}
	RouteGoal = Goal;
	NextRoute = Now() + (bArrives ? RPGAutoplayTuning::RouteInterval : RPGAutoplayTuning::RouteRest);
}

FVector FRPGAutoplay::FindRoute(const FVector& Me, const FVector& Goal)
{
	if (Now() >= NextRoute || FVector::Dist2D(Goal, RouteGoal) > 100.0)
	{
		PlanRoute(Me, Goal);
	}
	// The furthest point ahead that can be reached in a straight line. What lies behind it is done.
	constexpr int32 LookAhead = 14;
	for (int32 Index = FMath::Min(Route.Num(), LookAhead) - 1; Index >= 0; --Index)
	{
		FHitResult Hit;
		if (!RPGEnemyCombat::SweepObstacles(World.Get(), FVector(Me.X, Me.Y, 90.0), FVector(Route[Index].X, Route[Index].Y, 90.0), RPGAutoplayTuning::BodyRadius, Hit))
		{
			Route.RemoveAt(0, Index);
			break;
		}
	}
	return Route.Num() > 0 ? FVector(Route[0].X, Route[0].Y, Me.Z) : Me;
}

FVector FRPGAutoplay::ChooseWalk(const FVector& Me)
{
	const URPGEncounterComponent* Encounter = FindEncounter();
	const URPGEnemySpawnSubsystem* Paths = World->GetSubsystem<URPGEnemySpawnSubsystem>();
	const FVector Middle = Encounter ? FVector(Encounter->GetMiddle(), Me.Z) : Me;
	const ARPGEnemyCharacter* Prey = Target.Get();
	if (!Prey)
	{
		return ChooseErrand(Me);
	}
	if (Paths && !Paths->SharesFloor(Me, Middle))
	{
		// Back from the dead: into the court first.
		return ((IsOnPath() ? FindRoute(Me, Middle) : Paths->GetWaypoint(Me, Middle)) - Me).GetSafeNormal2D();
	}

	FVector Wanted = FVector::ZeroVector;
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
	{
		if (const ARPGEnemyCharacter* Foe = Weak.Get())
		{
			const double Room = IsMelee() ? (Foe->IsBoss() ? RPGAutoplayTuning::MeleeKeepAwayFromBoss : RPGAutoplayTuning::MeleeKeepAway)
				: Foe->IsBoss() ? RPGAutoplayTuning::KeepAwayFromBoss : RPGAutoplayTuning::KeepAway;
			const double Distance = FVector::Dist2D(Me, Foe->GetActorLocation());
			if (Distance < Room)
			{
				Wanted += (Me - Foe->GetActorLocation()).GetSafeNormal2D() * (1.0 - Distance / Room) * 2.0;
			}
		}
	}
	const FVector ToPrey = (Prey->GetActorLocation() - Me).GetSafeNormal2D();
	if (Wanted.IsNearlyZero(0.05))
	{
		const bool bTooFar = FVector::Dist2D(Me, Prey->GetActorLocation()) > (IsMelee() ? RPGAutoplayTuning::MeleeFrom : RPGAutoplayTuning::ShootFrom) || !CanSee(Me, Prey);
		if (Now() >= NextStrafe)
		{
			NextStrafe = Now() + FMath::FRandRange(0.8, 2.2);
			StrafeSide = FMath::RandBool() ? 1.f : -1.f;
		}
		Wanted = bTooFar ? ToPrey : FVector(-ToPrey.Y, ToPrey.X, 0.0) * StrafeSide * 0.7;
	}
	// Not into a corner.
	const FVector ToMiddle = (Middle - Me) * FVector(1.0, 1.0, 0.0);
	Wanted += ToMiddle.GetSafeNormal2D() * FMath::Clamp((ToMiddle.Size2D() - 350.0) / 600.0, 0.0, 0.8);
	return Wanted.GetSafeNormal2D();
}

FVector FRPGAutoplay::Steer(const FVector& Me, const FVector& Wanted, bool bStayOnFloor) const
{
	if (Wanted.IsNearlyZero())
	{
		return Wanted;
	}
	const URPGEnemySpawnSubsystem* Paths = World->GetSubsystem<URPGEnemySpawnSubsystem>();
	constexpr double LookAhead = 170.0;
	const FVector From(Me.X, Me.Y, 60.0);
	for (const double Angle : { 0.0, 35.0, -35.0, 70.0, -70.0, 110.0, -110.0, 180.0 })
	{
		const FVector Direction = Wanted.RotateAngleAxis(Angle * StrafeSide, FVector::UpVector);
		FHitResult Hit;
		if (!RPGEnemyCombat::SweepObstacles(World.Get(), From, From + Direction * LookAhead, RPGAutoplayTuning::BodyRadius, Hit)
			&& (!bStayOnFloor || !Paths || Paths->SharesFloor(Me, Me + Direction * LookAhead)))
		{
			return Direction;
		}
	}
	return Wanted;
}

void FRPGAutoplay::Think(ARPGMageCharacter& Mage)
{
	const FVector Me = Mage.GetActorLocation();
	const URPGHealthComponent* Health = Mage.GetHealth();

	if (Now() >= WalkLockedUntil)
	{
		const FVector WayOut = FindWayOut(Me);
		const bool bDodges = !WayOut.IsNearlyZero();
		// Once it is in the court it does not run away over the bridge.
		const URPGEncounterComponent* Encounter = FindEncounter();
		const URPGEnemySpawnSubsystem* Paths = World->GetSubsystem<URPGEnemySpawnSubsystem>();
		const bool bInCourt = Encounter && Paths && (!IsOnPath() || Encounter->IsFightRunning()) && Paths->SharesFloor(Me, FVector(Encounter->GetMiddle(), 0.0));
		Walk = Steer(Me, bDodges ? WayOut : ChooseWalk(Me), bInCourt);
		if (bDodges && bWantsDash && Now() >= NextDash && Mage.IsDashReady() && MayDash(Mage))
		{
			// The dash follows the direction that is already held.
			NextDash = Now() + RPGAutoplayTuning::DashCooldown;
			DashAt = Now() + 0.03;
			WalkLockedUntil = Now() + 0.22;
		}
	}
	if (Now() >= NextProgress)
	{
		if (!Walk.IsNearlyZero() && NextProgress > 0.0 && FVector::Dist2D(Me, ProgressPoint) < 40.0)
		{
			// Pushing against something: a step in any other direction.
			Walk = Walk.RotateAngleAxis(FMath::FRandRange(90.0, 270.0), FVector::UpVector);
			WalkLockedUntil = Now() + 0.6;
		}
		ProgressPoint = Me;
		NextProgress = Now() + 1.0;
	}

	URPGInventoryComponent* Inventory = Mage.FindComponentByClass<URPGInventoryComponent>();
	const URPGStatsComponent* Stats = Mage.GetStats();
	ChooseOath(Mage, Inventory);
	if (Inventory && Target.IsValid() && Now() >= NextPotion)
	{
		// An oath is not worth dying for. The game asks for a second press then, which comes after the usual pause.
		const float Drink = KeepsOath(Mage, ERPGOathRule::NoHealing) ? RPGAutoplayTuning::Desperate : Skill.Drink;
		const bool bHeal = Health->GetHealthFraction() < Drink && Inventory->CountPotions(true) > 0;
		const bool bMana = !bHeal && Stats->GetResource() == ERPGResource::Mana && Stats->GetMana() < Stats->GetMaxMana() * 0.12f && Inventory->CountPotions(false) > 0;
		if (bHeal || bMana)
		{
			NextPotion = Now() + RPGAutoplayTuning::PotionPause;
			++Stage.Potions;
			++Total.Potions;
			Inject(Mage, RPGKeys::GetKey(bHeal ? ERPGAction::HealthPotion : ERPGAction::ManaPotion), FInputActionValue(true));
		}
	}

	if (HeldSlot != INDEX_NONE && Now() >= HoldUntil)
	{
		HeldSlot = INDEX_NONE;
		NextCast = Now() + FMath::FRandRange(0.02f, 0.02f + (1.f - Skill.Uptime) * 0.8f);
	}
	if (HeldSlot == INDEX_NONE && Now() >= NextCast)
	{
		ChooseWand(Mage);
	}
}

// --- Oaths -----------------------------------------------------------------------------------------------------------

void FRPGAutoplay::ChooseOath(const ARPGMageCharacter& Mage, URPGInventoryComponent* Inventory)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const IRPGOathSource* Oaths = RPGAutoplayTuning::FindOn<IRPGOathSource>(&Mage);
	const FRPGItemRow* Sworn = Inventory ? Inventory->GetSwornWeapon() : nullptr;
	if (!Data || !Oaths || !Sworn || Oaths->IsInFight() || Now() < NextOath)
	{
		return;
	}
	NextOath = Now() + 1.0;
	const FRPGWandProps& Wand = Sworn->Wand;
	const auto IsDone = [&Wand](const FName& Id) { return Wand.HasHonour(Id) || Wand.HasShame(Id) || Wand.HasRedeemed(Id) || Wand.SleepingHonours.Contains(Id); };
	if (!Wand.OathId.IsNone() && !IsDone(Wand.OathId))
	{
		return;
	}
	// One after the other, as somebody would who wants to see them all.
	for (const FName& Id : Data->GetOathIds())
	{
		const FRPGOathRow* Oath = Data->FindOath(Id);
		if (Oath && Oath->Families.Contains(Wand.Family) && !IsDone(Id) && Inventory->SwearOath(Sworn->Id, Id))
		{
			UE_LOG(LogRPG, Display, TEXT("Autoplay: swears \"%s\""), *Oath->Words);
			return;
		}
	}
}

bool FRPGAutoplay::KeepsOath(const ARPGMageCharacter& Mage, ERPGOathRule Rule) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const IRPGOathSource* Oaths = RPGAutoplayTuning::FindOn<IRPGOathSource>(&Mage);
	const FRPGOathView View = Oaths ? Oaths->GetOath() : FRPGOathView();
	const FRPGOathRow* Oath = Data && View.State != ERPGOathState::Broken ? Data->FindOath(View.OathId) : nullptr;
	return Oath && Oath->Rule == Rule;
}

bool FRPGAutoplay::MayDash(const ARPGMageCharacter& Mage) const
{
	if (!KeepsOath(Mage, ERPGOathRule::NoRetreat) || Mage.GetHealth()->GetHealthFraction() < RPGAutoplayTuning::Desperate)
	{
		return true;
	}
	const URPGOathComponent* Oaths = Mage.FindComponentByClass<URPGOathComponent>();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const FRPGOathRow* Oath = Oaths && Data ? Data->FindOath(Oaths->GetOath().OathId) : nullptr;
	return !Oath || !Oaths->IsRetreat(Walk.GetSafeNormal2D(), Oath->Limit * 100.0);
}

bool FRPGAutoplay::IsMelee() const
{
	const APlayerController* PC = GetController();
	return RPGClasses::GetFamily(PC ? PC->GetPawn() : nullptr) != ERPGWeaponFamily::Wand;
}

void FRPGAutoplay::ChooseWand(const ARPGMageCharacter& Mage)
{
	const IRPGSpellSource* Belt = RPGAutoplayTuning::FindOn<IRPGSpellSource>(&Mage);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const ARPGEnemyCharacter* Prey = Target.Get();
	const FVector Me = Mage.GetActorLocation();
	if (!Belt || !Data || !Prey || !CanSee(Me, Prey))
	{
		return;
	}

	double Nearest = TNumericLimits<double>::Max();
	const auto CountNear = [this](const FVector& Center, double Radius)
	{
		int32 Count = 0;
		for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
		{
			Count += Weak.IsValid() && FVector::Dist2D(Center, Weak->GetActorLocation()) < Radius ? 1 : 0;
		}
		return Count;
	};
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
	{
		Nearest = Weak.IsValid() ? FMath::Min(Nearest, FVector::Dist2D(Me, Weak->GetActorLocation())) : Nearest;
	}

	// The dearest attack that is ready and does something here. The cheap one fills the gaps.
	const double Distance = FVector::Dist2D(Me, Prey->GetActorLocation());
	int32 Chosen = INDEX_NONE;
	float ChosenCost = -1.f;
	bool bChosenQuick = false;
	bool bChosenBlink = false;
	bool bChosenGuard = false;
	for (int32 Slot = 0; Slot < FMath::Min(Belt->GetSpellSlotCount(), RPGWandBelt::AttackCount); ++Slot)
	{
		const FRPGSpellSlotView View = Belt->GetSpellSlot(Slot);
		const bool bPlain = !View.bEnoughMana && Mage.GetStats()->AllowsPlainBlows();
		const FRPGSpellRow* Row = View.bUnlocked && !View.bEmpty && (View.bEnoughMana || bPlain) && View.CooldownRemaining <= 0.f ? Data->FindSpell(View.SpellId) : nullptr;
		// A plain blow is better than none, and worse than any other.
		const float Cost = !Row || bPlain ? -0.5f : Slot == RPGWandBelt::Strike ? 0.f : Row->ManaCost + 1.f;
		if (!Row || Cost <= ChosenCost)
		{
			continue;
		}
		bool bUseful = Distance < Row->Range;
		switch (Row->Shape)
		{
		case ERPGSpellShape::Nova:
			bUseful = CountNear(Me, Row->Radius) >= (Prey->IsBoss() ? 1 : 2);
			break;
		case ERPGSpellShape::GroundArea:
			// With a stick, areas always open 800 cm away.
			bUseful = FMath::Abs(Distance - 800.0) < Row->Radius && (Prey->IsBoss() || CountNear(Prey->GetActorLocation(), Row->Radius) >= 2);
			break;
		case ERPGSpellShape::Shield:
			bUseful = Mage.GetHealth()->GetHealthFraction() < 0.8f && Mage.GetHealth()->GetShield() <= 0.f;
			break;
		case ERPGSpellShape::Blink:
			bUseful = Nearest < 260.0;
			break;
		case ERPGSpellShape::Slam:
			bUseful = Distance < Row->Range + Row->Radius;
			break;
		case ERPGSpellShape::Whirl:
			bUseful = CountNear(Me, Row->Radius) >= (Prey->IsBoss() ? 1 : 2);
			break;
		case ERPGSpellShape::Leap:
			bUseful = Distance < Row->Range && (Distance > 260.0 || CountNear(Me, Row->Radius) >= 2);
			break;
		case ERPGSpellShape::Guard:
			bUseful = Foes.ContainsByPredicate([&Me](const TWeakObjectPtr<ARPGEnemyCharacter>& Weak)
			{
				return Weak.IsValid() && Weak->IsAttacking() && FVector::Dist2D(Me, Weak->GetActorLocation()) < 420.0;
			});
			break;
		case ERPGSpellShape::Shelter:
			bUseful = Nearest < Row->Radius && Mage.GetHealth()->GetHealthFraction() < 0.75f;
			break;
		default:
			break;
		}
		if (bUseful)
		{
			Chosen = Slot;
			ChosenCost = Cost;
			bChosenQuick = View.CooldownTotal > 0.f ? View.CooldownTotal < 0.6f : Row->Cooldown < 0.6f;
			bChosenBlink = Row->Shape == ERPGSpellShape::Blink;
			bChosenGuard = Row->Shape == ERPGSpellShape::Guard;
		}
	}
	if (Chosen == INDEX_NONE)
	{
		return;
	}
	HeldSlot = Chosen;
	// Aims first, because a cast uses the direction of the frame before.
	HoldFrom = Now() + 0.05;
	HoldUntil = HoldFrom + (bChosenGuard ? RPGAutoplayTuning::GuardSeconds : bChosenQuick ? FMath::FRandRange(0.45, 1.1) : 0.14);
	if (bChosenBlink)
	{
		AimAwayUntil = HoldUntil;
	}
}

// --- Keys ------------------------------------------------------------------------------------------------------------

void FRPGAutoplay::PressKeys(ARPGMageCharacter& Mage)
{
	const FVector Me = Mage.GetActorLocation();
	if (!Walk.IsNearlyZero())
	{
		// Right and up on the screen are world Y and X.
		Inject(Mage, RPGKeys::GetKey(ERPGAction::MoveUp), FInputActionValue(FVector2D(Walk.Y, Walk.X)));
	}
	if (DashAt > 0.0 && Now() >= DashAt)
	{
		DashAt = 0.0;
		Inject(Mage, RPGKeys::GetKey(ERPGAction::Dash), FInputActionValue(true));
	}

	if (const ARPGEnemyCharacter* Prey = Target.Get())
	{
		if (Now() >= NextAimError)
		{
			NextAimError = Now() + 0.35;
			AimError = FMath::FRandRange(-Skill.AimError, Skill.AimError);
		}
		// Half of the way that it will walk until a shot arrives.
		const FVector There = Prey->GetActorLocation() + Prey->GetVelocity() * (FVector::Dist2D(Me, Prey->GetActorLocation()) / 2500.0) * 0.5;
		FVector Aim = (There - Me).GetSafeNormal2D().RotateAngleAxis(AimError, FVector::UpVector);
		if (Now() < AimAwayUntil)
		{
			Aim = -Aim;
		}
		Inject(Mage, EKeys::Gamepad_Right2D, FInputActionValue(FVector2D(Aim.Y, Aim.X)));
	}

	if (HeldSlot >= 0 && HeldSlot < RPGWandBelt::AttackCount && Now() >= HoldFrom && Now() < HoldUntil)
	{
		Inject(Mage, RPGKeys::GetKey(RPGKeys::GetWeapon(HeldSlot)), FInputActionValue(true));
	}
}

void FRPGAutoplay::Inject(const ARPGMageCharacter& Mage, const FKey& Key, const FInputActionValue& Value)
{
	const APlayerController* PC = GetController();
	UEnhancedInputLocalPlayerSubsystem* Input = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
	const UInputMappingContext* Context = Mage.GetInputContext();
	if (!Input || !Context)
	{
		return;
	}
	for (const FEnhancedActionKeyMapping& Mapping : Context->GetMappings())
	{
		if (Mapping.Key == Key && Mapping.Action)
		{
			Input->InjectInputForAction(Mapping.Action, Value, {}, {});
			return;
		}
	}
}

#endif
