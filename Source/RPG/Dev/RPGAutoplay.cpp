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
#include "Enemies/RPGWandererCharacter.h"
#include "Engine/HitResult.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputSubsystems.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputAction.h"
#include "InputActionValue.h"
#include "InputMappingContext.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGPickup.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "World/RPGCampEncounterComponent.h"
#include "World/RPGLandmarkComponent.h"
#include "World/RPGOpenWorldComponent.h"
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
	/** When it lets go of a blow that has to land in the golden moment of a Wanderer. */
	constexpr double StrikeAhead = -0.05;
	constexpr double ShotSpeed = 2800.0;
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

	// An open world
	/** Sleepers this close count as enemies. Those further away are left alone until it goes there. */
	constexpr double Prowl = 1050.0;
	constexpr double Chased = 3500.0;
	constexpr double RoadAhead = 2200.0;
	constexpr double WorldStuckAfter = 120.0;
	constexpr double LongestWorldRun = 9000.0;
	/** In cm of detour: for each level that is missing for a place, and for a boss. */
	constexpr double LevelDetour = 14000.0;
	constexpr double BossDetour = 2500.0;
	/** With an order of bosses, only what lies this close to the way is taken along. */
	constexpr double OnTheWay = 2600.0;

	TAutoConsoleVariable<FString> CVarOrder(TEXT("rpg.JourneyOrder"), TEXT(""), TEXT("Places whose bosses rpg.Autoplay goes to in an open world, in this order: GallowsGate,RedFord"));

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
	return Cast<URPGPathEncounterComponent>(FindEncounter()) || FindCamps();
}

const URPGCampEncounterComponent* FRPGAutoplay::FindCamps() const
{
	return Cast<URPGCampEncounterComponent>(FindEncounter());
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
	if (FindCamps())
	{
		if (Event.bBoss)
		{
			++BossesKilled;
			NextObjective = 0.0;
			UE_LOG(LogRPG, Display, TEXT("Autoplay: %s is dead after %.1f s, level %d"), *Event.EnemyId.ToString(), Now() - Total.Start, GetLevel());
		}
		return;
	}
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
	if (FindCamps())
	{
		TrackWorld();
		if (Now() - FMath::Max(LastProgress, LastReport) > RPGAutoplayTuning::WorldStuckAfter)
		{
			ReportStuck(Mage);
		}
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

void FRPGAutoplay::TrackWorld()
{
	const bool bFight = FindCamps()->IsFightRunning();
	if (bFight && !bStageOpen)
	{
		BeginStage(FString::Printf(TEXT("fight in %s"), *FindGenerator()->GetPlaceId().ToString()));
	}
	else if (!bFight && bStageOpen)
	{
		EndStage(Stage.Deaths > 0 ? TEXT("lost") : TEXT("over"));
	}
}

void FRPGAutoplay::ReportStuck(const ARPGMageCharacter& Mage)
{
	if (!ObjectiveName.IsEmpty())
	{
		UE_LOG(LogRPG, Warning, TEXT("Autoplay: STUCK on the way to %s at X %.0f Y %.0f"), *ObjectiveName, Objective.X, Objective.Y);
	}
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
	if (const URPGCampEncounterComponent* Camps = FindCamps())
	{
		// The last boss is only a target once her door is open, which takes a moment after the last seal.
		const bool bBossLeft = !Camps->IsDoorOpen() || Camps->ListTargets().ContainsByPredicate([](const URPGCampEncounterComponent::FTarget& Left) { return Left.bBoss; });
		if (!bBossLeft || (BossesKilled > 0 && !bJourney))
		{
			EndStage(TEXT("won"));
			Finish(bBossLeft ? TEXT("FINISHED, a boss is dead") : TEXT("FINISHED, every boss is dead"));
			return;
		}
	}
	if (Now() - LastProgress > RPGAutoplayTuning::GiveUpAfter
		|| Now() - ZoneSince > (FindCamps() ? RPGAutoplayTuning::LongestWorldRun : RPGAutoplayTuning::LongestRun))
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
	Target.Reset();
	for (TActorIterator<ARPGEnemyCharacter> It(World.Get()); It; ++It)
	{
		ARPGEnemyCharacter* Foe = *It;
		const ARPGWandererCharacter* Wanderer = Cast<ARPGWandererCharacter>(Foe);
		if (!Foe->IsEnemyAlive() || (Wanderer && Wanderer->IsDown()))
		{
			continue;
		}
		if (FindCamps())
		{
			// Sleeping bosses are woken by walking up to them, so that their ring closes around both.
			const double Distance = FVector::Dist2D(Me, Foe->GetActorLocation());
			if (Foe->IsAwake() ? Distance > RPGAutoplayTuning::Chased : Foe->IsBoss() || Distance > RPGAutoplayTuning::Prowl || !CanSee(Me, Foe))
			{
				continue;
			}
		}
		Foes.Add(Foe);
		// Archers first, and rather the one it is already shooting at. Whoever is behind something counts as far away.
		double Score = FVector::Dist2D(Me, Foe->GetActorLocation());
		Score -= Foe->GetRow().Behavior == ERPGEnemyBehavior::Ranged ? 200.0 : 0.0;
		Score -= Foe == Previous ? 150.0 : 0.0;
		Score += CanSee(Me, Foe) ? 0.0 : 1500.0;
		if (Wanderer)
		{
			// Gold is now or never. Of two who belong together the healthier one, so that both fall at once, and in a quarrel the weaker one.
			Score -= Wanderer->GetSign() == ERPGWandererSign::Strike ? 3000.0 : 0.0;
			Score -= (Wanderer->IsQuarrelling() ? 1.f - Foe->GetHealth()->GetHealthFraction() : Foe->GetHealth()->GetHealthFraction()) * 1200.0;
		}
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
		// All attacks of Wanderers are hazards, see below.
		if (!Foe || Foe->IsA<ARPGWandererCharacter>() || !Foe->IsAttacking() || !Notices(Foe))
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
		if (It->IsFlood())
		{
			// To where the nearest dry lane will be in a moment, and on along with it.
			const FVector ToDry = It->GetWayToDry(Me, 0.3f);
			const double Aside = ToDry.Size2D();
			if (Aside > FMath::Max(20.0, It->GetDryHalfWidth() - Body - 20.0))
			{
				Out += ToDry.GetSafeNormal2D() * 3.0;
				bWantsDash |= It->GetTimeLeft() < 0.25f && Aside > It->GetDryHalfWidth() + 110.0;
			}
			continue;
		}
		if (!It->IsDangerous())
		{
			continue;
		}
		if (It->IsLane())
		{
			if (FVector::DotProduct(Me - It->GetActorLocation(), It->GetLaneDirection()) > It->GetLaneLength() + Body)
			{
				// Beyond its end. Threads are short, and there are many of them.
				continue;
			}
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
	FVector Goal = FindCamps() ? FindNextOnRoad(Me, FindObjective(Me)) : Encounter ? FVector(Encounter->GetGoal(), 0.0) : Me;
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

FVector FRPGAutoplay::FindObjective(const FVector& Me)
{
	if (Now() < NextObjective)
	{
		return Objective;
	}
	NextObjective = Now() + 1.5;
	const ARPGZoneGenerator* Zone = FindGenerator();
	const URPGOpenWorldComponent* Land = Zone ? Zone->GetOpenWorld() : nullptr;
	const URPGLandmarkComponent* Landmarks = Zone ? Zone->GetLandmarks() : nullptr;
	const URPGCampEncounterComponent* Camps = FindCamps();
	if (!Land || !Landmarks || !Camps)
	{
		return Me;
	}

	TArray<URPGCampEncounterComponent::FTarget> Targets = Camps->ListTargets();
	TArray<FString> Order;
	RPGAutoplayTuning::CVarOrder.GetValueOnGameThread().ParseIntoArray(Order, TEXT(","));
	FName First;
	for (const FString& Id : Order)
	{
		const bool bAlive = Targets.ContainsByPredicate([&Id](const URPGCampEncounterComponent::FTarget& Candidate) { return Candidate.bBoss && Candidate.PlaceId == FName(*Id); });
		First = First.IsNone() && bAlive ? FName(*Id) : First;
	}

	const FVector2D Eye(Me);
	const int32 Level = GetLevel();
	double Best = TNumericLimits<double>::Max();
	FString BestName;
	const auto Consider = [&](const FString& Name, FName PlaceId, const FVector2D& At, double Detour, bool bWanted)
	{
		const FRPGPlace* Place = Land->FindPlace(PlaceId);
		// A rough look first, because finding the road takes time.
		if (!Place || FVector2D::Distance(Eye, At) + Detour > Best || !Camps->CanReach(Eye, At))
		{
			return;
		}
		const double Length = Land->GetRoadLength(Eye, At);
		const int32 Missing = FMath::Max(0, (Place->Row.RowLevels.Num() > 0 ? Place->Row.RowLevels[0] : 1) - Level);
		double Score = Length + Detour + Missing * RPGAutoplayTuning::LevelDetour;
		if (!First.IsNone())
		{
			if (!bWanted && Length > RPGAutoplayTuning::OnTheWay)
			{
				return;
			}
			Score = Length + (bWanted ? RPGAutoplayTuning::OnTheWay : 0.0);
		}
		// Does not change its mind for a few steps.
		Score -= Name == ObjectiveName ? 700.0 : 0.0;
		if (Score < Best)
		{
			Best = Score;
			BestName = Name;
			Objective = FVector(At, 0.0);
		}
	};
	for (const FRPGLandmark& Landmark : Landmarks->GetLandmarks())
	{
		if (!Landmarks->IsDone(Landmark))
		{
			Consider(Landmark.Id.ToString(), Land->GetPlaces()[Landmark.Place].Row.Id, Landmark.At, -500.0, false);
		}
	}
	// With the door open there is no need to clear all camps once more, which are back after every rest.
	const bool bDoorOpen = Camps->IsDoorOpen();
	for (int32 Index = 0; Index < Targets.Num(); ++Index)
	{
		const URPGCampEncounterComponent::FTarget& Prey = Targets[Index];
		if (bDoorOpen && !Prey.bBoss && FVector2D::Distance(Eye, Prey.At) > 2500.0)
		{
			continue;
		}
		Consider(Prey.bBoss ? FString::Printf(TEXT("the boss of %s"), *Prey.PlaceId.ToString()) : FString::Printf(TEXT("a camp in %s"), *Prey.PlaceId.ToString()),
			Prey.PlaceId, Prey.At, Prey.bBoss ? RPGAutoplayTuning::BossDetour : 0.0, Prey.bBoss && Prey.PlaceId == First);
	}
	if (BestName != ObjectiveName)
	{
		ObjectiveName = BestName;
		LastReport = Now();
		UE_LOG(LogRPG, Display, TEXT("Autoplay: goes to %s, %.0f m away, at %.1f s, level %d"), *ObjectiveName, Land->GetRoadLength(Eye, FVector2D(Objective)) / 100.0,
			Now() - Total.Start, Level);
	}
	return BestName.IsEmpty() ? Me : Objective;
}

FVector FRPGAutoplay::FindNextOnRoad(const FVector& Me, const FVector& Goal) const
{
	const ARPGZoneGenerator* Zone = FindGenerator();
	const URPGOpenWorldComponent* Land = Zone ? Zone->GetOpenWorld() : nullptr;
	if (!Land)
	{
		return Goal;
	}
	double Left = RPGAutoplayTuning::RoadAhead;
	FVector2D Last(Me);
	for (const FVector2D& Point : Land->FindRoad(Last, FVector2D(Goal)))
	{
		const double Length = FVector2D::Distance(Last, Point);
		if (Length >= Left)
		{
			// Somewhere on a long floor. It may be in a wall, and then the route ends next to it.
			const FVector2D Ahead = FMath::Lerp(Last, Point, Left / Length);
			const FRPGPlace* Place = Land->FindPlaceAt(Ahead);
			return FVector(Place ? Place->FindOpen(Ahead, 600.0, 50.0) : Ahead, 0.0);
		}
		Left -= Length;
		Last = Point;
	}
	return Goal;
}

void FRPGAutoplay::PlanRoute(const FVector& Me, const FVector& Goal)
{
	constexpr double Cell = RPGAutoplayTuning::RouteCell;
	const auto ToCell = [](const FVector& Point) { return FIntPoint(FMath::FloorToInt32(Point.X / Cell), FMath::FloorToInt32(Point.Y / Cell)); };
	const auto ToPoint = [](const FIntPoint& At) { return FVector((At.X + 0.5) * Cell, (At.Y + 0.5) * Cell, 0.0); };

	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get());
	const FCollisionQueryParams Params(SCENE_QUERY_STAT(RPGAutoplayRoute), false);
	TMap<FIntPoint, bool> Known;
	const FIntPoint First = ToCell(Me);
	const auto IsFree = [&](const FIntPoint& At)
	{
		if (const bool* Found = Known.Find(At))
		{
			return *Found;
		}
		const FVector Point = ToPoint(At);
		// A dash may end in a niche, and whoever has come in also gets out.
		const bool bTight = FMath::Abs(At.X - First.X) <= 2 && FMath::Abs(At.Y - First.Y) <= 2;
		// High enough above the ground, which is a wall like any other to this test.
		const bool bFree = (!Events || Events->HasFloor(Point))
			&& !World->OverlapAnyTestByObjectType(Point + FVector(0.0, 0.0, 90.0), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
				FCollisionShape::MakeSphere(bTight ? RPGAutoplayTuning::RouteRadius * 0.6 : RPGAutoplayTuning::RouteRadius), Params);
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
	if (Paths && !FindCamps() && !Paths->SharesFloor(Me, Middle))
	{
		// Back from the dead: into the court first.
		return ((IsOnPath() ? FindRoute(Me, Middle) : Paths->GetWaypoint(Me, Middle)) - Me).GetSafeNormal2D();
	}

	const ARPGWandererCharacter* Wanderer = Cast<ARPGWandererCharacter>(Prey);
	if (Wanderer && Wanderer->IsRunningAway())
	{
		// After him, around the same corners.
		const FVector Next = CanSee(Me, Prey) ? Prey->GetActorLocation() : FindRoute(Me, Prey->GetActorLocation());
		return (Next - Me).GetSafeNormal2D();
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
		const bool bInCourt = Encounter && !FindCamps() && Paths && (!IsOnPath() || Encounter->IsFightRunning()) && Paths->SharesFloor(Me, FVector(Encounter->GetMiddle(), 0.0));
		Walk = Steer(Me, bDodges ? WayOut : ChooseWalk(Me), bInCourt);
		if (bDodges && bWantsDash && Now() >= NextDash && Mage.IsDashReady())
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
	UseParts(Inventory);
	if (Inventory && Target.IsValid() && Now() >= NextPotion)
	{
		const bool bHeal = Health->GetHealthFraction() < Skill.Drink && Inventory->CountPotions(true) > 0;
		const bool bMana = !bHeal && Stats->GetResource() == ERPGResource::Mana && Stats->GetMana() < Stats->GetMaxMana() * 0.12f && Inventory->CountPotions(false) > 0;
		if (bHeal || bMana)
		{
			NextPotion = Now() + RPGAutoplayTuning::PotionPause;
			++Stage.Potions;
			++Total.Potions;
			Inject(Mage, RPGKeys::GetKey(bHeal ? ERPGAction::HealthPotion : ERPGAction::ManaPotion), FInputActionValue(true));
		}
	}

	if (const ARPGWandererCharacter* Wanderer = Cast<ARPGWandererCharacter>(Target.Get()); Wanderer && Wanderer->GetSign() == ERPGWandererSign::Wait
		&& HeldSlot != INDEX_NONE && Wanderer->GetSecondsToStrike() > 0.5f && Notices(Wanderer))
	{
		HoldUntil = FMath::Min(HoldUntil, Now());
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

// --- The forge -------------------------------------------------------------------------------------------------------

void FRPGAutoplay::UseParts(URPGInventoryComponent* Inventory)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const FRPGItemRow* Weapon = Inventory ? Inventory->GetSwornWeapon() : nullptr;
	if (!Data || !Weapon || Now() < NextParts || !Inventory->CanChangeWands(false))
	{
		return;
	}
	NextParts = Now() + 2.0;
	// Whatever was found goes into the first place that is empty, each only once.
	const FRPGWandProps Wand = Weapon->Wand;
	const FName WeaponId = Weapon->Id;
	for (const FName& Id : Data->GetTrophyIds())
	{
		const FRPGTrophyRow* Part = Data->FindTrophy(Id);
		if (!Part || Inventory->GetPartRank(Id) == 0 || Wand.Pieces.Contains(Id) || Part->Slot == ERPGPartSlot::Grip)
		{
			continue;
		}
		const int32 Blow = Wand.GetPiece(1).IsNone() ? 1 : Wand.GetPiece(2).IsNone() ? 2 : Wand.GetPiece(3).IsNone() ? 3 : 0;
		if ((Part->Slot == ERPGPartSlot::Heart ? Wand.Heart.IsNone() : Blow > 0) && Inventory->SetPart(WeaponId, Part->Slot, Blow, Id))
		{
			UE_LOG(LogRPG, Display, TEXT("Autoplay: puts the %s into %s"), *Id.ToString(), *WeaponId.ToString());
			return;
		}
	}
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
	const ARPGWandererCharacter* Wanderer = Cast<ARPGWandererCharacter>(Prey);
	if (Wanderer && Wanderer->GetSign() == ERPGWandererSign::Wait && Wanderer->GetSecondsToStrike() > RPGAutoplayTuning::StrikeAhead + FVector::Dist2D(Me, Prey->GetActorLocation()) / RPGAutoplayTuning::ShotSpeed)
	{
		// It has seen what comes, and waits for the gold.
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
