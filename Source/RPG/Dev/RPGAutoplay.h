#pragma once

#include "CoreMinimal.h"

#if !UE_BUILD_SHIPPING

#include "Core/RPGTypes.h"
#include "InputCoreTypes.h"
#include "Templates/SharedPointer.h"

class AActor;
class APlayerController;
class ARPGEnemyCharacter;
class ARPGMageCharacter;
class ARPGZoneGenerator;
class UInputAction;
class URPGEncounterComponent;
class URPGInventoryComponent;
struct FInputActionValue;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * Plays a composed area the way a person would, to find out whether it can be won and how long it takes. It presses the normal
 * keys through Enhanced Input, sees only what is on the screen, reacts late, misses some attacks and aims badly, all by its skill.
 * It never changes health, mana, positions or cooldowns. It does not merge wands or change what it wears, but it swears oaths and
 * keeps them as long as its life does not depend on it.
 * After the boss it walks through the exit, if there is one. On a journey it goes on in the next area, otherwise it stops there.
 * It has three grades: weak, average and strong. They see an attack 0.35, 0.28 and 0.22 seconds after it began, overlook some, roll too early when a
 * weapon is held back, roll once more for nothing, and forget their stamina, each as often as its grade says.
 * It writes down every wound, what it died of, how long everybody lived from the first wound on, and every try at a boss. Tools/Balance/deaths.py
 * reads that.
 * It keeps enough stamina for a roll, drinks when nobody is about to strike, and goes back to a fire with an empty flask or with blood for a level.
 * In an open world it lights fires, opens chests, clears camps and kills the bosses, whatever is closest and not too hard. On a journey
 * it goes on until every boss is dead, otherwise it stops after the first. rpg.JourneyOrder gives it an order of bosses.
 * Started with rpg.Autoplay. Everything it logs begins with "Autoplay:".
 */
class FRPGAutoplay : public TSharedFromThis<FRPGAutoplay>
{
public:
	FRPGAutoplay(UWorld& InWorld, const FString& SkillName, bool bInQuitAtEnd, bool bInJourney);

	/** Separate from the constructor, because the bot listens to events as a shared pointer. */
	void Start();
	void Tick(float DeltaTime);

private:
	struct FSkill
	{
		const TCHAR* Name = TEXT("average");
		/** Share of the attacks that it notices at all. */
		float Notice = 0.82f;
		/** Seconds from the first sign of an attack to the first step aside. */
		float Reaction = 0.28f;
		/** Largest error in degrees. */
		float AimError = 7.f;
		/** Share of the time spent attacking. */
		float Uptime = 0.7f;
		/** Drinks below this share of its health. */
		float Drink = 0.45f;
		/** How often it rolls when a held blow should have fallen, and not when it falls. */
		float Fooled = 0.4f;
		/** How often a second roll follows the first one for nothing. */
		float Panic = 0.18f;
		/** Stops striking below this share of its stamina, so that there is enough left for a roll. And how often it forgets that. */
		float Breath = 0.28f;
		float Greed = 0.2f;
		/** Seconds by which its rolls are early or late, at most. */
		float Sloppy = 0.09f;
	};

	/** An attack it has seen, or overlooked. */
	struct FNotice
	{
		double ReactAt = 0.0;
		bool bNoticed = false;
		/** Which attack of the same enemy. */
		int32 Serial = 0;
		bool bFooled = false;
		float RollLead = 0.15f;
	};

	/** A wave or the boss fight. */
	struct FStage
	{
		FString Name;
		double Start = 0.0;
		int32 Level = 1;
		int32 Kills = 0;
		int32 Deaths = 0;
		int32 Potions = 0;
		float Damage = 0.f;
		float LowestHealth = 1.f;
	};

	// Log
	void Track(const ARPGMageCharacter& Mage);
	void BeginStage(const FString& Name);
	void EndStage(const TCHAR* Result);
	void ReportStuck(const ARPGMageCharacter& Mage);
	void Finish(const TCHAR* Result);
	/** Notices that the zone has changed. False when the run ends with that. */
	bool WatchZone();
	int32 GetLevel() const;
	void HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleKill(const FRPGEnemyKilledEvent& Event);
	void HandleBoss(AActor* Boss, FName BossId, bool bActive);
	void HandleNotification(const FText& Message);

	// Decisions
	void Think(ARPGMageCharacter& Mage);
	void Look(ARPGMageCharacter& Mage);
	/** Where to go to get out of everything it has noticed, or zero. Sets bWantsDash when walking is too slow. */
	FVector FindWayOut(const FVector& Me);
	/** Null while it has not seen it, or never will. */
	const FNotice* Notices(const AActor* Threat, int32 Serial = 0);
	FVector ChooseWalk(const FVector& Me);
	FVector ChooseErrand(const FVector& Me);
	/**
	 * The next point to walk to on the way around walls and closed barriers, for areas with a path. Looks for the way on a grid of
	 * free spots, and as close to the goal as it gets when there is none.
	 */
	FVector FindRoute(const FVector& Me, const FVector& Goal);
	void PlanRoute(const FVector& Me, const FVector& Goal);
	/** Turns away from walls. */
	FVector Steer(const FVector& Me, const FVector& Wanted, bool bStayOnFloor) const;
	void ChooseWand(const ARPGMageCharacter& Mage);
	/** Presses the key of the class's art when the art itself thinks that this is the moment. */
	void UseArt(const ARPGMageCharacter& Mage);
	/** Buys levels and nodes of the tree, and takes a path of the art, while it stands at a fire. */
	void UseFire(ARPGMageCharacter& Mage);
	/** Puts what was found into the weapon. */
	void UseParts(URPGInventoryComponent* Inventory);
	bool CanSee(const FVector& Me, const AActor* Other) const;
	/** Of a class that has to stand next to its enemies. */
	bool IsMelee() const;

	// Keys
	void PressKeys(ARPGMageCharacter& Mage);
	void Inject(const ARPGMageCharacter& Mage, const FKey& Key, const FInputActionValue& Value);

	double Now() const;
	APlayerController* GetController() const;
	const ARPGZoneGenerator* FindGenerator() const;
	const URPGEncounterComponent* FindEncounter() const;
	/** Whether this area is too winding to walk straight: one with fights along a path, or an open world. */
	bool IsOnPath() const;

	// Open world
	const class URPGCampEncounterComponent* FindCamps() const;
	/** Where to go next. Chosen anew every few moments. */
	FVector FindObjective(const FVector& Me);
	/** A point on the road to Goal, not too far ahead. */
	FVector FindNextOnRoad(const FVector& Me, const FVector& Goal) const;
	void TrackWorld();

	TWeakObjectPtr<UWorld> World;
	FSkill Skill;
	bool bQuitAtEnd = false;
	bool bJourney = false;

	FStage Stage;
	FStage Total;
	/** The last thing that hurt it. */
	FName LastHarm;
	/** When each enemy was wounded for the first time. */
	TMap<TWeakObjectPtr<const AActor>, double> FirstWounds;
	TMap<FName, int32> Tries;
	double TrySince = 0.0;
	/** Until the next decision it does not look at its stamina. */
	bool bGreedy = false;
	double NextGreed = 0.0;
	bool bStageOpen = false;
	bool bBossStage = false;
	bool bWasDead = false;
	bool bFinished = false;
	int32 KnownWave = 0;
	double EndedAt = 0.0;
	FName KnownZone;
	double ZoneSince = 0.0;
	bool bExitOpen = false;
	/** The last time an enemy was hurt, and the last time it complained that nobody was. */
	double LastProgress = 0.0;
	double LastReport = 0.0;

	TArray<TWeakObjectPtr<ARPGEnemyCharacter>> Foes;
	TWeakObjectPtr<ARPGEnemyCharacter> Target;
	TMap<TWeakObjectPtr<const AActor>, FNotice> Noticed;
	/** Things on the floor it has given up on, because they do not fit into the bag. */
	TSet<TWeakObjectPtr<const AActor>> Ignored;
	TWeakObjectPtr<const AActor> Errand;
	double ErrandSince = 0.0;

	double NextThink = 0.0;
	FVector Walk = FVector::ZeroVector;
	double WalkLockedUntil = 0.0;
	bool bWantsDash = false;
	double DashAt = 0.0;
	double NextDash = 0.0;
	double PanicAt = 0.0;
	float StrafeSide = 1.f;
	double NextStrafe = 0.0;
	FVector ProgressPoint = FVector::ZeroVector;
	double NextProgress = 0.0;

	TArray<FVector> Route;
	FVector RouteGoal = FVector::ZeroVector;
	double NextRoute = 0.0;

	/** In an open world: what it is on its way to. */
	FString ObjectiveName;
	FVector Objective = FVector::ZeroVector;
	double NextObjective = 0.0;
	int32 BossesKilled = 0;

	float AimError = 0.f;
	double NextAimError = 0.0;
	/** Looks away from the enemies until then, to blink out of a corner. */
	double AimAwayUntil = 0.0;

	int32 HeldSlot = INDEX_NONE;
	double HoldFrom = 0.0;
	double HoldUntil = 0.0;
	double NextCast = 0.0;
	double NextPotion = 0.0;
	double NextArt = 0.0;
	/** The key of the art is down until then. */
	double ArtUntil = 0.0;
	double NextFire = 0.0;
	/** Every rest wakes the camps, so it does not go back again at once. */
	double NextRest = 0.0;

	double NextParts = 0.0;
};

#endif
