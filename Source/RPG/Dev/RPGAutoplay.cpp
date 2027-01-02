#include "Dev/RPGAutoplay.h"

#if !UE_BUILD_SHIPPING

#include "Algo/Reverse.h"
#include "Classes/RPGClassArt.h"
#include "Classes/RPGClassArtComponent.h"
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
#include "Core/RPGTerrain.h"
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
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "World/RPGCampEncounterComponent.h"
#include "World/RPGLandmarkComponent.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGPathEncounterComponent.h"
#include "World/RPGZoneGenerator.h"

namespace RPGAutoplayTuning
{
	/** So high above the ground that is there. At a fixed height nothing would be found that stands on a hill. */
	FVector Above(const UWorld* World, const FVector& Point, double Height)
	{
		return FVector(Point.X, Point.Y, RPGTerrain::GetZ(World, FVector2D(Point), 0.0) + Height);
	}

	constexpr double ThinkInterval = 0.05;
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
	constexpr double DashCooldown = 0.5;
	/** A roll begins about so long before the blow. Its first 0.28 seconds protect. */
	constexpr float RollLead = 0.15f;
	/** On foot it only leaves blows that take longer than this. Who carries a blade goes on striking until then. */
	constexpr float MeleeLeaves = 0.5f;
	constexpr double PanicAfter = 0.52;
	/** Nobody may be about to strike this close by when it drinks. */
	constexpr double DrinkRoom = 420.0;
	/** Below this share of its life it drinks all the same. */
	constexpr float DrinkAnyway = 0.2f;
	constexpr double RestAgain = 60.0;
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
		Skill = { TEXT("weak"), 0.68f, 0.35f, 12.f, 0.55f, 0.35f, 0.65f, 0.35f, 0.15f, 0.45f, 0.13f };
	}
	else if (SkillName == TEXT("strong"))
	{
		Skill = { TEXT("strong"), 0.94f, 0.22f, 3.f, 0.85f, 0.5f, 0.18f, 0.06f, 0.35f, 0.07f, 0.05f };
	}
}

void FRPGAutoplay::Start()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(World.Get()))
	{
		Events->OnDamageDealt.AddSP(this, &FRPGAutoplay::HandleDamage);
		Events->OnEnemyKilled.AddSP(this, &FRPGAutoplay::HandleKill);
		Events->OnBossStateChanged.AddSP(this, &FRPGAutoplay::HandleBoss);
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
		LastHarm = Info.SourceId;
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
		UE_LOG(LogRPG, Display, TEXT("Autoplay: hurt by %s for %.0f, %.0f%% of its life, %.0f%% left"), *Info.SourceId.ToString(), Applied,
			Health ? 100.f * Applied / FMath::Max(1.f, Health->GetMaxHealth()) : 0.f, Health ? 100.f * Health->GetHealthFraction() : 0.f);
	}
	else
	{
		LastProgress = Now();
		if (Cast<ARPGEnemyCharacter>(Victim) && Info.SourceTeam == ERPGTeam::Player && !FirstWounds.Contains(Victim))
		{
			FirstWounds.Add(Victim, Now());
		}
	}
}

void FRPGAutoplay::HandleKill(const FRPGEnemyKilledEvent& Event)
{
	++Stage.Kills;
	++Total.Kills;
	LastProgress = Now();
	double Since = 0.0;
	if (FirstWounds.RemoveAndCopyValue(Event.Enemy.Get(), Since))
	{
		UE_LOG(LogRPG, Display, TEXT("Autoplay: %s lived %.1f s from its first wound, level %d"), *Event.EnemyId.ToString(), Now() - Since, GetLevel());
	}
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

void FRPGAutoplay::HandleBoss(AActor* Boss, FName BossId, bool bActive)
{
	int32& Count = Tries.FindOrAdd(BossId);
	if (bActive)
	{
		++Count;
		TrySince = Now();
		UE_LOG(LogRPG, Display, TEXT("Autoplay: try %d at %s, level %d"), Count, *BossId.ToString(), GetLevel());
		return;
	}
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Boss);
	const float Left = Health ? 100.f * Health->GetHealthFraction() : 0.f;
	UE_LOG(LogRPG, Display, TEXT("Autoplay: try %d at %s %s after %.1f s, %.0f%% of its life left"), Count, *BossId.ToString(), Left <= 0.f ? TEXT("won") : TEXT("lost"),
		Now() - TrySince, Left);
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
		UE_LOG(LogRPG, Display, TEXT("Autoplay: killed by %s, level %d, %s"), *LastHarm.ToString(), GetLevel(), Skill.Name);
		FirstWounds.Reset();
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
	return !RPGEnemyCombat::SweepObstacles(World.Get(), RPGAutoplayTuning::Above(World.Get(), Me, 80.0), RPGAutoplayTuning::Above(World.Get(), There, 80.0), 14.f, Hit);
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
		// Nobody sees that one of the dead is not dead.
		if (!Foe->IsEnemyAlive() || Foe->IsLying() || (Wanderer && Wanderer->IsDown()))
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

const FRPGAutoplay::FNotice* FRPGAutoplay::Notices(const AActor* Threat, int32 Serial)
{
	FNotice* Known = Noticed.Find(Threat);
	if (!Known || Known->Serial != Serial)
	{
		Known = &Noticed.Add(Threat, FNotice());
		Known->Serial = Serial;
		Known->bNoticed = FMath::FRand() < Skill.Notice;
		Known->ReactAt = Now() + Skill.Reaction * FMath::FRandRange(0.9f, 1.2f);
		Known->bFooled = FMath::FRand() < Skill.Fooled;
		Known->RollLead = RPGAutoplayTuning::RollLead + FMath::FRandRange(-Skill.Sloppy, Skill.Sloppy);
	}
	return Known->bNoticed && Now() >= Known->ReactAt ? Known : nullptr;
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
		if (!Foe || Foe->IsA<ARPGWandererCharacter>() || !Foe->IsAttacking())
		{
			continue;
		}
		const FVector There = Foe->GetActorLocation();
		const double Distance = FVector::Dist2D(Me, There);
		FRPGEnemyThreat Threat;
		if (!Foe->GetThreat(Threat))
		{
			// The special moves of bosses are hazards too, but for the runs. Hounds of the hunt also run.
			double Along = 0.0;
			const bool bRuns = Foe->GetVelocity().Size2D() > 900.0;
			if (bRuns && Distance < 1500.0 && Notices(Foe) && LeaveLane(There, Foe->GetAttackDirection(), Foe->GetSimpleCollisionRadius() + Body + 45.0, Along))
			{
				bWantsDash |= Along < 450.0;
			}
			else if (Foe->IsBoss() && !Foe->GetAct() && !bRuns && Distance < 430.0 && Notices(Foe))
			{
				// Whatever it is, it is worse up close.
				Out += (Me - There).GetSafeNormal2D();
				bWantsDash |= Foe->GetAttackProgress() > 0.75f && Foe->GetAttackProgress() < 1.f && Distance < 380.0;
			}
			continue;
		}
		const FNotice* Seen = Notices(Foe, Threat.Serial);
		if (!Seen || !Threat.Covers(Me, Body + 50.f))
		{
			continue;
		}
		// Who is fooled goes by the time at which such a blow usually falls.
		const float Falls = Seen->bFooled ? Threat.Expected : Threat.Falls;
		const bool bCharge = Threat.Shape == ERPGEnemyStrike::Charge;
		if (IsMelee() && !Threat.bHeavy && !bCharge && Falls > RPGAutoplayTuning::MeleeLeaves)
		{
			// One more blow.
			continue;
		}
		double Ahead = 0.0;
		if (Threat.Shape == ERPGEnemyStrike::Lane || Threat.Shape == ERPGEnemyStrike::Noose || bCharge)
		{
			if (LeaveLane(Threat.From, Threat.Direction, Threat.Width + Body + 25.0, Ahead))
			{
				Out += Out.GetSafeNormal2D() * 0.5;
			}
		}
		else
		{
			const FVector Away = (Me - Threat.From) * FVector(1.0, 1.0, 0.0);
			Out += (Away.IsNearlyZero(1.0) ? FVector(0.0, 1.0, 0.0) : Away.GetSafeNormal2D()) * 1.5;
		}
		const bool bInRun = bCharge && Foe->GetVelocity().Size2D() > 700.0 && Ahead < 420.0;
		bWantsDash |= Threat.Covers(Me, Body) && (bInRun || (!bCharge && Falls <= Seen->RollLead));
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
		if (It->IsBed())
		{
			// A patch that is not to be stepped into, and quickly left.
			const FVector FromBed = (Me - It->GetActorLocation()) * FVector(1.0, 1.0, 0.0);
			if (FromBed.Size2D() < It->GetRadius() + Body)
			{
				Out += (FromBed.IsNearlyZero(1.0) ? FVector(1.0, 0.0, 0.0) : FromBed.GetSafeNormal2D()) * 2.5;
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
	// Back to a fire that burns: for the flask, or with blood that is worth a level.
	const APlayerController* PC = GetController();
	const IRPGFireSource* Blood = RPGAutoplayTuning::FindOn<IRPGFireSource>(PC ? PC->GetPawn() : nullptr);
	const IRPGFlaskSource* Flask = RPGAutoplayTuning::FindOn<IRPGFlaskSource>(PC ? PC->GetPawn() : nullptr);
	const bool bEmpty = Flask && Flask->GetFlask(true).Sips == 0;
	const bool bRich = Blood && Blood->GetFireView().bCanAfford;
	const double Haste = bEmpty ? -6000.0 : -1500.0;
	for (const FRPGLandmark& Landmark : Landmarks->GetLandmarks())
	{
		if (Landmark.Kind == ERPGLandmark::Watchfire && Landmarks->IsDone(Landmark) && (bEmpty || bRich) && Now() >= NextRest)
		{
			Consider(Landmark.Id.ToString(), Land->GetPlaces()[Landmark.Place].Row.Id, Landmark.Stand, Haste, true);
		}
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
	const FVector2D From(Me);
	for (const FVector2D& Corner : Land->FindRoad(From, FVector2D(Goal)))
	{
		const double Length = FVector2D::Distance(From, Corner);
		// The road goes around everything but trunks, so its next corner is in sight. The route around those is planned from there.
		if (Length > 180.0)
		{
			return FVector(Length > RPGAutoplayTuning::RoadAhead ? FMath::Lerp(From, Corner, RPGAutoplayTuning::RoadAhead / Length) : Corner, 0.0);
		}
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
			&& !World->OverlapAnyTestByObjectType(RPGAutoplayTuning::Above(World.Get(), Point, 90.0), FQuat::Identity, FCollisionObjectQueryParams(ECC_WorldStatic),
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
		if (!RPGEnemyCombat::SweepObstacles(World.Get(), RPGAutoplayTuning::Above(World.Get(), Me, 90.0), RPGAutoplayTuning::Above(World.Get(), Route[Index], 90.0), RPGAutoplayTuning::BodyRadius, Hit))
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

	// First, because a blow that is caught does not have to be dodged.
	UseArt(Mage);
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
			DashAt = Now() + 0.02;
			WalkLockedUntil = Now() + 0.22;
			PanicAt = FMath::FRand() < Skill.Panic ? Now() + RPGAutoplayTuning::PanicAfter : 0.0;
		}
	}
	if (PanicAt > 0.0 && Now() >= PanicAt)
	{
		// Once more, although nothing comes.
		PanicAt = 0.0;
		DashAt = Mage.IsDashReady() ? Now() + 0.02 : 0.0;
	}
	if (Now() >= NextGreed)
	{
		NextGreed = Now() + 2.5;
		bGreedy = FMath::FRand() < Skill.Greed;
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
	UseFire(Mage);
	if (Inventory && Target.IsValid() && Now() >= NextPotion)
	{
		const bool bThreat = Health->GetHealthFraction() > RPGAutoplayTuning::DrinkAnyway && Foes.ContainsByPredicate([&Me](const TWeakObjectPtr<ARPGEnemyCharacter>& Weak)
		{
			return Weak.IsValid() && Weak->IsAttacking() && FVector::Dist2D(Me, Weak->GetActorLocation()) < RPGAutoplayTuning::DrinkRoom;
		});
		const bool bHeal = !bThreat && Health->GetHealthFraction() < Skill.Drink && Inventory->CountPotions(true) > 0;
		const bool bMana = !bThreat && !bHeal && Stats->GetResource() == ERPGResource::Mana && Stats->GetMana() < Stats->GetMaxMana() * 0.12f && Inventory->CountPotions(false) > 0;
		if (bHeal || bMana)
		{
			NextPotion = Now() + RPGAutoplayTuning::PotionPause;
			++Stage.Potions;
			++Total.Potions;
			// Hands off the weapon, or no sip begins.
			HeldSlot = INDEX_NONE;
			NextCast = Now() + 1.0;
			Inject(Mage, RPGKeys::GetKey(bHeal ? ERPGAction::HealthPotion : ERPGAction::ManaPotion), FInputActionValue(true));
		}
	}

	if (const ARPGWandererCharacter* Wanderer = Cast<ARPGWandererCharacter>(Target.Get()); Wanderer && Wanderer->GetSign() == ERPGWandererSign::Wait
		&& HeldSlot != INDEX_NONE && Wanderer->GetSecondsToStrike() > 0.5f && Notices(Wanderer))
	{
		HoldUntil = FMath::Min(HoldUntil, Now());
	}
	if (HeldSlot == RPGWandBelt::Strike && !bGreedy && Stats->GetStaminaShare() < Skill.Breath)
	{
		HoldUntil = FMath::Min(HoldUntil, Now());
	}
	if (HeldSlot != INDEX_NONE && Now() >= HoldUntil)
	{
		HeldSlot = INDEX_NONE;
		NextCast = Now() + FMath::FRandRange(0.02f, 0.02f + (1.f - Skill.Uptime) * 0.8f);
	}
	UseArt(Mage);
	if (HeldSlot == INDEX_NONE && Now() >= NextCast && Now() >= ArtUntil)
	{
		ChooseWand(Mage);
	}
}

void FRPGAutoplay::UseArt(const ARPGMageCharacter& Mage)
{
	const URPGClassArtComponent* Host = Mage.FindComponentByClass<URPGClassArtComponent>();
	const URPGClassArt* Art = Host ? Host->GetClassArt() : nullptr;
	if (!Art || Now() < NextArt || Foes.IsEmpty())
	{
		return;
	}
	const FRPGArtView View = Host->GetArt();
	if (View.Cooldown > 0.f || Mage.GetStats()->GetMana() < Mage.GetStats()->GetPrice(View.Cost))
	{
		return;
	}
	const FVector Me = Mage.GetActorLocation();
	const ARPGEnemyCharacter* Prey = Target.Get();
	FRPGArtMoment Moment;
	if (Prey && CanSee(Me, Prey))
	{
		Moment.Prey = Prey;
		Moment.Distance = static_cast<float>(FVector::Dist2D(Me, Prey->GetActorLocation())) - Prey->GetSimpleCollisionRadius();
		Moment.bBoss = Prey->IsBoss();
		Moment.bBroken = Prey->GetHealth()->IsBroken();
	}
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Foes)
	{
		const ARPGEnemyCharacter* Foe = Weak.Get();
		if (!Foe)
		{
			continue;
		}
		Moment.Near += FVector::Dist2D(Me, Foe->GetActorLocation()) < 400.0 ? 1 : 0;
		FRPGEnemyThreat Threat;
		if (!Foe->IsAttacking() || !Foe->GetThreat(Threat) || !Threat.Covers(Me, RPGAutoplayTuning::BodyRadius))
		{
			continue;
		}
		// It sees no more of a blow than it does for a roll, and is as early or late as with one.
		if (const FNotice* Seen = Notices(Foe, Threat.Serial))
		{
			Moment.BlowFalls = FMath::Min(Moment.BlowFalls, (Seen->bFooled ? Threat.Expected : Threat.Falls) + RPGAutoplayTuning::RollLead - Seen->RollLead);
		}
	}
	const float Hold = Art->GetBotHold(Moment);
	if (Hold < 0.f)
	{
		return;
	}
	UE_LOG(LogRPG, Display, TEXT("Autoplay: art, %s, %d of %d gathered, a blow falls in %.2f s"), View.Words.IsEmpty() ? *View.ArtId.ToString() : *View.Words,
		View.Gathered, View.Most, Moment.BlowFalls);
	ArtUntil = Now() + FMath::Max(Hold, 0.08f);
	NextArt = ArtUntil + 0.25;
	// Hands off the weapon, and no roll in between.
	HeldSlot = INDEX_NONE;
	NextCast = FMath::Max(NextCast, ArtUntil + 0.1);
	DashAt = 0.0;
	if (Moment.BlowFalls < 0.4f)
	{
		WalkLockedUntil = FMath::Max(WalkLockedUntil, Now() + 0.25);
		Walk = FVector::ZeroVector;
	}
}

void FRPGAutoplay::UseFire(ARPGMageCharacter& Mage)
{
	IRPGFireSource* Fire = nullptr;
	for (UActorComponent* Component : Mage.GetComponents())
	{
		Fire = Fire ? Fire : Cast<IRPGFireSource>(Component);
	}
	if (!Fire || Now() < NextFire)
	{
		return;
	}
	NextFire = Now() + 0.5;
	if (!Fire->GetFireView().bAtFire)
	{
		return;
	}
	// With an empty flask it stays until it has rested.
	const URPGInventoryComponent* Inventory = Mage.FindComponentByClass<URPGInventoryComponent>();
	NextRest = Inventory && Inventory->CountPotions(true) > 0 ? Now() + RPGAutoplayTuning::RestAgain : NextRest;
	while (Fire->BuyLevel())
	{
		UE_LOG(LogRPG, Display, TEXT("Autoplay: buys level %d at %s, %d blood left"), GetLevel(), *Fire->GetFireView().Fire.ToString(), Fire->GetFireView().Blood);
	}
	// Another path for each run, so that all of them are played.
	IRPGArtSource* Art = Mage.FindComponentByClass<URPGClassArtComponent>();
	const TArray<FName> Ways = Art && Art->GetArt().bPathsOpen && Art->GetArt().Path.IsNone() ? Art->GetPaths() : TArray<FName>();
	if (const FName Way = Ways.Num() > 0 ? Ways[FMath::RandHelper(Ways.Num())] : FName(); Art && !Way.IsNone() && Art->ChoosePath(Way))
	{
		UE_LOG(LogRPG, Display, TEXT("Autoplay: takes the path %s"), *Way.ToString());
	}
	// From the middle outwards, in the order of the file: life first, then harm.
	URPGClassComponent* Class = Mage.FindComponentByClass<URPGClassComponent>();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	for (bool bBought = Class && Data; bBought;)
	{
		bBought = false;
		for (const FName& Id : Data->GetUpgradeIds())
		{
			if (Class->BuyUpgrade(Id))
			{
				bBought = true;
				UE_LOG(LogRPG, Display, TEXT("Autoplay: learns %s"), *Id.ToString());
			}
		}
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
	const ERPGWeaponFamily Family = RPGClasses::GetFamily(PC ? PC->GetPawn() : nullptr);
	return Family != ERPGWeaponFamily::Wand && Family != ERPGWeaponFamily::Bow && Family != ERPGWeaponFamily::Flask;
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
		if (!Row || Cost <= ChosenCost || (Slot == RPGWandBelt::Strike && !bGreedy && Mage.GetStats()->GetStaminaShare() < Skill.Breath))
		{
			continue;
		}
		bool bUseful = Distance < Row->Range;
		switch (Row->Shape)
		{
		case ERPGSpellShape::Nova:
			// For bells it is the blow that they strike all the time.
			bUseful = CountNear(Me, Row->Radius) >= (Prey->IsBoss() || Slot == RPGWandBelt::Strike ? 1 : 2);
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

	if (Now() < ArtUntil)
	{
		Inject(Mage, RPGKeys::GetKey(ERPGAction::Art), FInputActionValue(true));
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
