#include "Enemies/RPGBossCharacter.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

enum class ERPGBossPattern : uint8
{
	/** Circle around the boss, then Count expanding rings. Keep Interval above the player's 0.9 s dash cooldown. */
	Slam,
	/** Repeat full circles of Count projectiles, each turned by Size degrees. */
	Radial,
	/** Repeat aimed fans of Count projectiles, Size degrees wide. */
	Volley,
	/** Repeat charges across the arena. Follow-up charges telegraph for Interval seconds. */
	Charge,
	/** Count minions around the boss. */
	Summon,
	/** Count objects dropped around the player on marked circles. */
	Hazards,
	/** Count eruptions that follow the player. */
	Eruptions,
	/** Count lines of Repeat eruptions running outwards, one circle per step. The first line points at the player. */
	RootLines,
	/** Repeat sweeps of the arm over a crescent of Count circles in front of the boss, Interval seconds apart. Follow-ups warn for Delay seconds. */
	Sweep,
	/** Count bodies thrown at the player and around them. */
	Bombs,
	/** A ring of thorns closes around the arena within Delay seconds, to a radius of Size, and stays. */
	Thorns,
	/** Count balls of silk, spat at the player and into the way out. Each spreads over Size and slows for a while. */
	Webs,
	/** Repeat leaps onto the player, Interval seconds in the air. Follow-ups warn for Delay seconds. Lands on a circle of Size and sends out a ring. */
	Leap,
	/** Count eggs drop around the boss. Each can be destroyed until it hatches after Delay seconds, into Repeat minions. */
	Eggs,
	/** Repeat waves of Count projectiles over Size degrees, with a hole that moves a little from wave to wave. */
	Scream,
	/** Repeat blows of an axe, each along Count lanes next to each other, Size to either side. Follow-ups warn for Delay seconds. */
	Cleave,
	/** Count chains along lanes, Size to either side. Whoever is caught is dragged under the axe, unless they dash. */
	Hooks,
	/** Repeat rounds of a body on a chain, Interval seconds each. Every second round is wider. Count marks of Size show its way, the first one Delay seconds before. */
	Whirl,
	/** Count rows of Repeat gallows that rise and fall over the player, Interval seconds apart. Rows leave one gap. Size is half the width of each. */
	Gallows
};

/** One attack. What Count, Repeat and Size mean depends on the pattern. */
struct FRPGBossMove
{
	ERPGBossPattern Pattern = ERPGBossPattern::Slam;
	/** Bit mask of the phases that use it: 1, 2 and 4. */
	uint8 Phases = 7;
	float Windup = 0.8f;
	int32 Count = 1;
	int32 Repeat = 1;
	/** Seconds between two steps. */
	float Interval = 0.4f;
	/** Radius in cm, or an angle for Radial and Volley. */
	float Size = 100.f;
	/** Of projectiles, rings and charges. */
	float Speed = 0.f;
	/** Warning time of each circle for Hazards, Eruptions, RootLines, Bombs and Webs. */
	float Delay = 0.8f;
	/** Multiplies the row's Damage. */
	float Damage = 1.f;
	float Cooldown = 4.f;
};

struct FRPGBossProfile
{
	FName BossId;
	FName MinionId;
	/** Seconds between two moves, per phase. */
	float Pause[3] = { 1.3f, 1.f, 0.65f };
	TArray<FRPGBossMove> Moves;
	/** Body in Content/Characters of what Bombs throws. */
	FName ThrownId;
	/** Sleeps until someone comes, and has the clips Sleep and Wake. */
	bool bSleeps = false;
	/** Tears itself out of the ground, and falls like a tree when it dies. */
	bool bTree = false;
	/** Enemy that Eggs lays. */
	FName EggId;
	/** Bones sac_1 to sac_<Sacs> of its model. The first half bursts in the second phase, the rest in the third. */
	int32 Sacs = 0;
};

namespace RPGBossTuning
{
	constexpr int32 MaxMinions = 6;
	/** Share of the windup during which the aim still follows the player. */
	constexpr float AimLock = 0.45f;
	constexpr float ProjectileRadius = 24.f;
	constexpr float ProjectileHeight = 65.f;
	constexpr float ProjectileRange = 1900.f;
	constexpr float RingMaxRadius = 1500.f;
	constexpr float ChargeLength = 1400.f;
	constexpr float CorpseSeconds = 5.f;
	/** Health at which the second and the third phase begin. */
	constexpr float SecondPhase = 0.66f;
	constexpr float ThirdPhase = 0.33f;
	/** Share of its health that it gets back when the player dies or runs, but never more than it had when its phase began. */
	constexpr float BossRecovery = 0.05f;
	/** How long the player may stay out of the arena before the fight is over. */
	constexpr float LeaveSeconds = 8.f;
	/** Half the angle that a sweep of the arm covers, measured to its outermost circles. */
	constexpr float SweepHalfAngle = 72.f;
	constexpr float SleepSeconds = 3.f;
	constexpr float WakeSeconds = 2.4f;
	constexpr float TreeFallSeconds = 1.7f;
	/** Share of the fall after which the trunk hits the ground. */
	constexpr float TreeLands = 0.6f;
	constexpr float WebSeconds = 7.f;
	constexpr float LeapHeight = 420.f;
	/** Beyond this it runs first. */
	constexpr float LeapReach = 1100.f;
	/** An egg shakes for this long before it opens. */
	constexpr float EggStir = 1.6f;
	/** Half the hole in a scream, in degrees, and how far it moves between two waves. */
	constexpr float ScreamHole = 13.f;
	constexpr float ScreamDrift = 16.f;
	/** How long the big ones take to come down when they die. */
	constexpr float SleeperFallSeconds = 1.6f;
	constexpr float CleaveLength = 780.f;
	/** Between two lanes of the same blow, in degrees. */
	constexpr float CleaveSpread = 34.f;
	constexpr float HookLength = 1150.f;
	constexpr float HookSpread = 21.f;
	/** Share of the player's own speed with which a chain hauls. */
	constexpr float HookPull = 1.1f;
	/** After the chain has let go of the player, the axe takes this much longer. That is the way out. */
	constexpr float DropSeconds = 0.6f;
	constexpr float WhirlRadius = 430.f;
	constexpr float WhirlStep = 240.f;
	constexpr float WhirlHeight = 75.f;
	constexpr float GallowsLength = 460.f;
	/** Between two gallows of a row: seconds, and distance compared to their width. */
	constexpr float GallowsRipple = 0.16f;
	constexpr float GallowsGap = 2.15f;
	const FName ChainHand(TEXT("palm_l"));
	/** Half the width of the thorns in an area without floors. */
	constexpr float OpenArenaRadius = 1000.f;
	const FLinearColor RageFlash(2.2f, 0.5f, 0.4f);

	/** Played at 66% and 33% health: pushes the player away and marks the change. */
	const FRPGBossMove PhaseRoar{ .Pattern = ERPGBossPattern::Slam, .Windup = 1.2f, .Count = 1, .Size = 430.f, .Speed = 650.f, .Damage = 0.8f };

	TArray<FRPGBossProfile> BuildProfiles()
	{
		using enum ERPGBossPattern;
		constexpr uint8 P1 = 1;
		constexpr uint8 P2 = 2;
		constexpr uint8 P3 = 4;
		TArray<FRPGBossProfile> Profiles;

		// Forest: roots chase the player, saplings crowd the arena, then everything at once.
		FRPGBossProfile& Treant = Profiles.AddDefaulted_GetRef();
		Treant.BossId = TEXT("RotTreant");
		Treant.MinionId = TEXT("Slime");
		Treant.Moves = {
			{ .Pattern = Eruptions, .Phases = P1, .Windup = 0.7f, .Count = 4, .Interval = 0.55f, .Size = 115.f, .Delay = 0.85f, .Damage = 1.f, .Cooldown = 5.f },
			{ .Pattern = Eruptions, .Phases = P2, .Windup = 0.6f, .Count = 6, .Interval = 0.45f, .Size = 120.f, .Delay = 0.8f, .Damage = 1.f, .Cooldown = 6.f },
			{ .Pattern = Eruptions, .Phases = P3, .Windup = 0.5f, .Count = 10, .Interval = 0.34f, .Size = 120.f, .Delay = 0.75f, .Damage = 1.f, .Cooldown = 7.f },
			{ .Pattern = Slam, .Phases = P1 | P2, .Windup = 1.05f, .Count = 1, .Size = 380.f, .Speed = 600.f, .Damage = 1.5f, .Cooldown = 5.f },
			{ .Pattern = Slam, .Phases = P3, .Windup = 1.05f, .Count = 3, .Interval = 1.05f, .Size = 400.f, .Speed = 650.f, .Damage = 1.5f, .Cooldown = 6.f },
			{ .Pattern = Volley, .Phases = P1 | P2, .Windup = 0.7f, .Count = 3, .Repeat = 2, .Interval = 0.55f, .Size = 32.f, .Speed = 800.f, .Damage = 0.7f, .Cooldown = 4.f },
			{ .Pattern = Radial, .Phases = P3, .Windup = 0.8f, .Count = 12, .Repeat = 2, .Interval = 0.6f, .Size = 15.f, .Speed = 600.f, .Damage = 0.7f, .Cooldown = 7.f },
			{ .Pattern = RootLines, .Phases = P2, .Windup = 0.8f, .Count = 5, .Repeat = 5, .Interval = 0.14f, .Size = 95.f, .Delay = 0.8f, .Damage = 1.1f, .Cooldown = 9.f },
			{ .Pattern = RootLines, .Phases = P3, .Windup = 0.7f, .Count = 6, .Repeat = 5, .Interval = 0.11f, .Size = 100.f, .Delay = 0.75f, .Damage = 1.1f, .Cooldown = 8.f },
			{ .Pattern = Summon, .Phases = P1, .Windup = 1.f, .Count = 2, .Cooldown = 20.f },
			{ .Pattern = Summon, .Phases = P2 | P3, .Windup = 1.f, .Count = 3, .Cooldown = 16.f },
		};

		// Snow: a ranged duel under falling icicles.
		FRPGBossProfile& Warden = Profiles.AddDefaulted_GetRef();
		Warden.BossId = TEXT("FrostWarden");
		Warden.MinionId = TEXT("FrostImp");
		Warden.Moves = {
			{ .Pattern = Volley, .Phases = P1 | P2, .Windup = 0.65f, .Count = 5, .Repeat = 2, .Interval = 0.5f, .Size = 50.f, .Speed = 950.f, .Damage = 0.7f, .Cooldown = 3.f },
			{ .Pattern = Volley, .Phases = P3, .Windup = 0.6f, .Count = 5, .Repeat = 4, .Interval = 0.4f, .Size = 55.f, .Speed = 1000.f, .Damage = 0.7f, .Cooldown = 4.f },
			{ .Pattern = Hazards, .Phases = P1, .Windup = 0.7f, .Count = 6, .Interval = 0.25f, .Size = 130.f, .Delay = 1.f, .Damage = 1.1f, .Cooldown = 7.f },
			{ .Pattern = Hazards, .Phases = P2 | P3, .Windup = 0.7f, .Count = 11, .Interval = 0.2f, .Size = 135.f, .Delay = 0.95f, .Damage = 1.1f, .Cooldown = 8.f },
			{ .Pattern = Radial, .Phases = P1 | P2, .Windup = 0.8f, .Count = 14, .Size = 0.f, .Speed = 650.f, .Damage = 0.7f, .Cooldown = 6.f },
			{ .Pattern = Radial, .Phases = P3, .Windup = 0.8f, .Count = 13, .Repeat = 3, .Interval = 0.55f, .Size = 14.f, .Speed = 650.f, .Damage = 0.7f, .Cooldown = 7.f },
			{ .Pattern = Slam, .Phases = P2 | P3, .Windup = 1.f, .Count = 1, .Size = 370.f, .Speed = 700.f, .Damage = 1.4f, .Cooldown = 6.f },
			{ .Pattern = Summon, .Phases = P2 | P3, .Windup = 1.f, .Count = 2, .Cooldown = 20.f },
		};

		// Mud: slow, heavy and never alone.
		FRPGBossProfile& Mother = Profiles.AddDefaulted_GetRef();
		Mother.BossId = TEXT("BogMother");
		Mother.MinionId = TEXT("BogLurker");
		Mother.Pause[0] = 1.5f;
		Mother.Pause[1] = 1.2f;
		Mother.Pause[2] = 0.9f;
		Mother.Moves = {
			{ .Pattern = Summon, .Phases = P1, .Windup = 1.1f, .Count = 2, .Cooldown = 13.f },
			{ .Pattern = Summon, .Phases = P2 | P3, .Windup = 1.1f, .Count = 3, .Cooldown = 12.f },
			{ .Pattern = Hazards, .Phases = P1 | P2, .Windup = 0.8f, .Count = 5, .Interval = 0.4f, .Size = 185.f, .Delay = 1.2f, .Damage = 1.2f, .Cooldown = 6.f },
			{ .Pattern = Hazards, .Phases = P3, .Windup = 0.7f, .Count = 10, .Interval = 0.3f, .Size = 185.f, .Delay = 1.15f, .Damage = 1.2f, .Cooldown = 7.f },
			{ .Pattern = Slam, .Phases = P1 | P2, .Windup = 1.2f, .Count = 2, .Interval = 1.05f, .Size = 450.f, .Speed = 520.f, .Damage = 1.5f, .Cooldown = 6.f },
			{ .Pattern = Slam, .Phases = P3, .Windup = 1.2f, .Count = 4, .Interval = 1.05f, .Size = 460.f, .Speed = 560.f, .Damage = 1.5f, .Cooldown = 7.f },
			{ .Pattern = Radial, .Phases = P2 | P3, .Windup = 0.9f, .Count = 16, .Repeat = 2, .Interval = 0.8f, .Size = 11.f, .Speed = 430.f, .Damage = 0.8f, .Cooldown = 7.f },
			{ .Pattern = Eruptions, .Phases = P3, .Windup = 0.6f, .Count = 6, .Interval = 0.5f, .Size = 130.f, .Delay = 0.85f, .Damage = 1.f, .Cooldown = 7.f },
		};

		// Medieval: a relentless knight. Chained charges, short openings.
		FRPGBossProfile& Revenant = Profiles.AddDefaulted_GetRef();
		Revenant.BossId = TEXT("IronRevenant");
		Revenant.MinionId = TEXT("CryptArcher");
		Revenant.Pause[0] = 1.1f;
		Revenant.Pause[1] = 0.8f;
		Revenant.Pause[2] = 0.5f;
		Revenant.Moves = {
			{ .Pattern = Charge, .Phases = P1, .Windup = 0.85f, .Repeat = 1, .Interval = 0.8f, .Speed = 1500.f, .Damage = 1.3f, .Cooldown = 3.f },
			{ .Pattern = Charge, .Phases = P2, .Windup = 0.85f, .Repeat = 2, .Interval = 0.8f, .Speed = 1600.f, .Damage = 1.3f, .Cooldown = 4.f },
			{ .Pattern = Charge, .Phases = P3, .Windup = 0.8f, .Repeat = 4, .Interval = 0.8f, .Speed = 1700.f, .Damage = 1.3f, .Cooldown = 5.f },
			{ .Pattern = Slam, .Phases = P1 | P2, .Windup = 0.95f, .Count = 1, .Size = 340.f, .Speed = 750.f, .Damage = 1.5f, .Cooldown = 4.f },
			{ .Pattern = Slam, .Phases = P3, .Windup = 0.95f, .Count = 2, .Interval = 1.05f, .Size = 350.f, .Speed = 800.f, .Damage = 1.5f, .Cooldown = 5.f },
			{ .Pattern = Volley, .Phases = P1 | P2, .Windup = 0.6f, .Count = 3, .Repeat = 3, .Interval = 0.35f, .Size = 24.f, .Speed = 1250.f, .Damage = 0.6f, .Cooldown = 5.f },
			{ .Pattern = RootLines, .Phases = P2 | P3, .Windup = 0.8f, .Count = 4, .Repeat = 6, .Interval = 0.09f, .Size = 100.f, .Delay = 0.75f, .Damage = 1.1f, .Cooldown = 8.f },
			{ .Pattern = Summon, .Phases = P3, .Windup = 1.f, .Count = 2, .Cooldown = 20.f },
		};

		// The Red Courtyard: the same knight for a mage of level 6 or so. It teaches one thing per phase, then mixes them:
		// step out of the lane, watch the ground, and in the end keep moving. Openings are longer than those of its elder brother.
		FRPGBossProfile& Malgrave = Profiles.AddDefaulted_GetRef();
		Malgrave.BossId = TEXT("RedRevenant");
		Malgrave.MinionId = TEXT("GraveArcher");
		Malgrave.Pause[0] = 1.4f;
		Malgrave.Pause[1] = 1.1f;
		Malgrave.Pause[2] = 0.8f;
		Malgrave.Moves = {
			{ .Pattern = Charge, .Phases = P1, .Windup = 0.95f, .Repeat = 1, .Interval = 0.9f, .Speed = 1400.f, .Damage = 1.4f, .Cooldown = 4.f },
			{ .Pattern = Charge, .Phases = P2, .Windup = 0.9f, .Repeat = 2, .Interval = 0.85f, .Speed = 1500.f, .Damage = 1.4f, .Cooldown = 5.f },
			{ .Pattern = Charge, .Phases = P3, .Windup = 0.85f, .Repeat = 3, .Interval = 0.8f, .Speed = 1600.f, .Damage = 1.4f, .Cooldown = 6.f },
			{ .Pattern = Slam, .Phases = P1 | P2, .Windup = 1.05f, .Count = 1, .Size = 340.f, .Speed = 700.f, .Damage = 1.6f, .Cooldown = 5.f },
			{ .Pattern = Slam, .Phases = P3, .Windup = 1.f, .Count = 2, .Interval = 1.1f, .Size = 350.f, .Speed = 750.f, .Damage = 1.6f, .Cooldown = 6.f },
			{ .Pattern = Volley, .Phases = P1 | P2, .Windup = 0.7f, .Count = 3, .Repeat = 3, .Interval = 0.4f, .Size = 26.f, .Speed = 1150.f, .Damage = 0.7f, .Cooldown = 5.f },
			{ .Pattern = Eruptions, .Phases = P2, .Windup = 0.7f, .Count = 5, .Interval = 0.5f, .Size = 115.f, .Delay = 0.85f, .Damage = 1.f, .Cooldown = 8.f },
			{ .Pattern = RootLines, .Phases = P2 | P3, .Windup = 0.85f, .Count = 4, .Repeat = 6, .Interval = 0.1f, .Size = 100.f, .Delay = 0.8f, .Damage = 1.1f, .Cooldown = 9.f },
			{ .Pattern = Radial, .Phases = P3, .Windup = 0.85f, .Count = 12, .Repeat = 2, .Interval = 0.7f, .Size = 15.f, .Speed = 620.f, .Damage = 0.7f, .Cooldown = 8.f },
			{ .Pattern = Summon, .Phases = P2 | P3, .Windup = 1.1f, .Count = 2, .Cooldown = 24.f },
		};

		// The Blackwood: a dead oak for a mage of level 3. One new thing per phase: watch the arm and the lines in the ground,
		// then what it throws, then the room that is left.
		FRPGBossProfile& Grandfather = Profiles.AddDefaulted_GetRef();
		Grandfather.BossId = TEXT("HollowGrandfather");
		Grandfather.ThrownId = TEXT("HangedMan");
		Grandfather.bSleeps = true;
		Grandfather.bTree = true;
		Grandfather.Pause[0] = 1.6f;
		Grandfather.Pause[1] = 1.3f;
		Grandfather.Pause[2] = 1.05f;
		Grandfather.Moves = {
			{ .Pattern = Sweep, .Phases = P1, .Windup = 1.2f, .Count = 5, .Repeat = 1, .Interval = 0.06f, .Size = 165.f, .Damage = 1.5f, .Cooldown = 3.f },
			{ .Pattern = Sweep, .Phases = P2 | P3, .Windup = 1.1f, .Count = 5, .Repeat = 2, .Interval = 0.06f, .Size = 165.f, .Delay = 0.95f, .Damage = 1.5f, .Cooldown = 4.f },
			{ .Pattern = RootLines, .Phases = P1, .Windup = 0.9f, .Count = 3, .Repeat = 6, .Interval = 0.13f, .Size = 95.f, .Delay = 0.95f, .Damage = 1.1f, .Cooldown = 5.f },
			{ .Pattern = RootLines, .Phases = P2 | P3, .Windup = 0.85f, .Count = 5, .Repeat = 6, .Interval = 0.11f, .Size = 95.f, .Delay = 0.9f, .Damage = 1.1f, .Cooldown = 7.f },
			{ .Pattern = Eruptions, .Phases = P1 | P2, .Windup = 0.8f, .Count = 3, .Interval = 0.65f, .Size = 110.f, .Delay = 0.95f, .Damage = 1.f, .Cooldown = 7.f },
			{ .Pattern = Bombs, .Phases = P2, .Windup = 0.9f, .Count = 4, .Interval = 0.5f, .Size = 150.f, .Delay = 1.35f, .Damage = 1.2f, .Cooldown = 6.f },
			{ .Pattern = Bombs, .Phases = P3, .Windup = 0.85f, .Count = 6, .Interval = 0.42f, .Size = 150.f, .Delay = 1.25f, .Damage = 1.2f, .Cooldown = 7.f },
			{ .Pattern = Thorns, .Phases = P3, .Windup = 1.2f, .Size = 620.f, .Delay = 7.f, .Damage = 0.6f, .Cooldown = 1.f },
		};

		// The Red Ford: what the drowned women became, for a player of level 5. One new thing per phase: silk on the ground and the
		// leap that goes with it, then eggs that have to be broken in time, then the scream.
		FRPGBossProfile& Broodmother = Profiles.AddDefaulted_GetRef();
		Broodmother.BossId = TEXT("Broodmother");
		Broodmother.MinionId = TEXT("Broodling");
		Broodmother.EggId = TEXT("BroodEgg");
		Broodmother.bSleeps = true;
		Broodmother.Sacs = 6;
		Broodmother.Pause[0] = 1.5f;
		Broodmother.Pause[1] = 1.25f;
		Broodmother.Pause[2] = 1.f;
		Broodmother.Moves = {
			{ .Pattern = Sweep, .Phases = P1, .Windup = 1.1f, .Count = 3, .Repeat = 1, .Interval = 0.05f, .Size = 150.f, .Damage = 1.4f, .Cooldown = 3.f },
			{ .Pattern = Sweep, .Phases = P2 | P3, .Windup = 1.f, .Count = 3, .Repeat = 2, .Interval = 0.05f, .Size = 150.f, .Delay = 0.9f, .Damage = 1.4f, .Cooldown = 4.f },
			{ .Pattern = Webs, .Phases = P1, .Windup = 0.8f, .Count = 3, .Interval = 0.4f, .Size = 170.f, .Delay = 1.1f, .Damage = 0.f, .Cooldown = 7.f },
			{ .Pattern = Webs, .Phases = P2 | P3, .Windup = 0.75f, .Count = 4, .Interval = 0.35f, .Size = 175.f, .Delay = 1.05f, .Damage = 0.f, .Cooldown = 9.f },
			{ .Pattern = Leap, .Phases = P1, .Windup = 1.1f, .Repeat = 1, .Interval = 0.7f, .Size = 260.f, .Speed = 620.f, .Delay = 0.9f, .Damage = 1.6f, .Cooldown = 5.f },
			{ .Pattern = Leap, .Phases = P2, .Windup = 1.f, .Repeat = 2, .Interval = 0.7f, .Size = 260.f, .Speed = 620.f, .Delay = 1.f, .Damage = 1.6f, .Cooldown = 7.f },
			{ .Pattern = Leap, .Phases = P3, .Windup = 1.f, .Repeat = 2, .Interval = 0.65f, .Size = 260.f, .Speed = 660.f, .Delay = 0.95f, .Damage = 1.6f, .Cooldown = 7.f },
			{ .Pattern = Eggs, .Phases = P2, .Windup = 1.1f, .Count = 3, .Repeat = 2, .Interval = 0.6f, .Size = 330.f, .Delay = 7.f, .Cooldown = 15.f },
			{ .Pattern = Eggs, .Phases = P3, .Windup = 1.f, .Count = 3, .Repeat = 2, .Interval = 0.6f, .Size = 330.f, .Delay = 6.f, .Cooldown = 17.f },
			{ .Pattern = Scream, .Phases = P3, .Windup = 1.15f, .Count = 13, .Repeat = 4, .Interval = 0.7f, .Size = 150.f, .Speed = 560.f, .Damage = 0.8f, .Cooldown = 7.f },
		};

		// The Gallows Gate: the executioner of both armies, for a player of level 7. One new thing per phase: step out of the line of the
		// axe and dash out of the chain, then stay near or far while a body goes round, and watch for the gallows that fall, then the gaps.
		FRPGBossProfile& Gatekeeper = Profiles.AddDefaulted_GetRef();
		Gatekeeper.BossId = TEXT("Gatekeeper");
		Gatekeeper.MinionId = TEXT("Hangman");
		Gatekeeper.ThrownId = TEXT("Hangman");
		Gatekeeper.bSleeps = true;
		Gatekeeper.Sacs = 4;
		Gatekeeper.Pause[0] = 1.5f;
		Gatekeeper.Pause[1] = 1.25f;
		Gatekeeper.Pause[2] = 1.f;
		Gatekeeper.Moves = {
			{ .Pattern = Cleave, .Phases = P1, .Windup = 1.15f, .Count = 1, .Repeat = 1, .Interval = 0.3f, .Size = 105.f, .Damage = 1.6f, .Cooldown = 2.5f },
			{ .Pattern = Cleave, .Phases = P2, .Windup = 1.1f, .Count = 1, .Repeat = 2, .Interval = 0.3f, .Size = 105.f, .Delay = 0.95f, .Damage = 1.6f, .Cooldown = 4.f },
			{ .Pattern = Cleave, .Phases = P3, .Windup = 1.1f, .Count = 3, .Repeat = 2, .Interval = 0.3f, .Size = 95.f, .Delay = 1.05f, .Damage = 1.6f, .Cooldown = 5.f },
			{ .Pattern = Hooks, .Phases = P1, .Windup = 1.f, .Count = 1, .Interval = 0.3f, .Size = 52.f, .Damage = 0.7f, .Cooldown = 6.f },
			{ .Pattern = Hooks, .Phases = P2 | P3, .Windup = 0.95f, .Count = 3, .Interval = 0.3f, .Size = 50.f, .Damage = 0.7f, .Cooldown = 8.f },
			{ .Pattern = Whirl, .Phases = P1, .Windup = 0.9f, .Count = 12, .Repeat = 1, .Interval = 1.3f, .Size = 112.f, .Delay = 0.8f, .Damage = 1.2f, .Cooldown = 9.f },
			{ .Pattern = Whirl, .Phases = P2 | P3, .Windup = 0.85f, .Count = 12, .Repeat = 3, .Interval = 1.25f, .Size = 112.f, .Delay = 0.75f, .Damage = 1.2f, .Cooldown = 10.f },
			{ .Pattern = Gallows, .Phases = P2, .Windup = 0.9f, .Count = 4, .Repeat = 1, .Interval = 0.65f, .Size = 100.f, .Delay = 1.25f, .Damage = 1.3f, .Cooldown = 7.f },
			{ .Pattern = Gallows, .Phases = P3, .Windup = 0.9f, .Count = 2, .Repeat = 5, .Interval = 1.6f, .Size = 100.f, .Delay = 1.35f, .Damage = 1.3f, .Cooldown = 8.f },
			{ .Pattern = Summon, .Phases = P3, .Windup = 1.1f, .Count = 1, .Cooldown = 22.f },
		};

		// Hell: meteors everywhere and charges between them.
		FRPGBossProfile& Tyrant = Profiles.AddDefaulted_GetRef();
		Tyrant.BossId = TEXT("AshTyrant");
		Tyrant.MinionId = TEXT("HellHound");
		Tyrant.Pause[0] = 1.1f;
		Tyrant.Pause[1] = 0.8f;
		Tyrant.Pause[2] = 0.5f;
		Tyrant.Moves = {
			{ .Pattern = Hazards, .Phases = P1, .Windup = 0.7f, .Count = 8, .Interval = 0.22f, .Size = 160.f, .Delay = 1.05f, .Damage = 1.2f, .Cooldown = 6.f },
			{ .Pattern = Hazards, .Phases = P2 | P3, .Windup = 0.7f, .Count = 15, .Interval = 0.17f, .Size = 165.f, .Delay = 1.f, .Damage = 1.2f, .Cooldown = 7.f },
			{ .Pattern = Charge, .Phases = P1 | P2, .Windup = 0.85f, .Repeat = 1, .Speed = 1600.f, .Damage = 1.4f, .Cooldown = 5.f },
			{ .Pattern = Charge, .Phases = P3, .Windup = 0.8f, .Repeat = 3, .Interval = 0.8f, .Speed = 1700.f, .Damage = 1.4f, .Cooldown = 6.f },
			{ .Pattern = Slam, .Phases = P1 | P2, .Windup = 1.f, .Count = 2, .Interval = 1.05f, .Size = 400.f, .Speed = 700.f, .Damage = 1.5f, .Cooldown = 5.f },
			{ .Pattern = Slam, .Phases = P3, .Windup = 1.f, .Count = 3, .Interval = 1.05f, .Size = 410.f, .Speed = 760.f, .Damage = 1.5f, .Cooldown = 6.f },
			{ .Pattern = RootLines, .Phases = P2 | P3, .Windup = 0.8f, .Count = 6, .Repeat = 5, .Interval = 0.1f, .Size = 100.f, .Delay = 0.75f, .Damage = 1.1f, .Cooldown = 8.f },
			{ .Pattern = Radial, .Phases = P3, .Windup = 0.8f, .Count = 16, .Repeat = 3, .Interval = 0.5f, .Size = 11.f, .Speed = 700.f, .Damage = 0.7f, .Cooldown = 7.f },
			{ .Pattern = Summon, .Phases = P2, .Windup = 1.f, .Count = 2, .Cooldown = 18.f },
		};

		// New Age: a machine that fires geometric patterns.
		FRPGBossProfile& Prism = Profiles.AddDefaulted_GetRef();
		Prism.BossId = TEXT("PrismCore");
		Prism.MinionId = TEXT("NeonDrone");
		Prism.Pause[0] = 1.f;
		Prism.Pause[1] = 0.8f;
		Prism.Pause[2] = 0.55f;
		Prism.Moves = {
			{ .Pattern = Radial, .Phases = P1, .Windup = 0.8f, .Count = 14, .Repeat = 3, .Interval = 0.5f, .Size = 13.f, .Speed = 700.f, .Damage = 0.7f, .Cooldown = 4.f },
			{ .Pattern = Radial, .Phases = P2 | P3, .Windup = 0.8f, .Count = 14, .Repeat = 6, .Interval = 0.38f, .Size = 9.f, .Speed = 720.f, .Damage = 0.7f, .Cooldown = 6.f },
			{ .Pattern = Volley, .Phases = P1 | P2, .Windup = 0.6f, .Count = 2, .Repeat = 6, .Interval = 0.22f, .Size = 14.f, .Speed = 1250.f, .Damage = 0.6f, .Cooldown = 4.f },
			{ .Pattern = Volley, .Phases = P3, .Windup = 0.6f, .Count = 4, .Repeat = 6, .Interval = 0.28f, .Size = 45.f, .Speed = 1250.f, .Damage = 0.6f, .Cooldown = 5.f },
			{ .Pattern = Eruptions, .Phases = P1 | P2, .Windup = 0.6f, .Count = 7, .Interval = 0.36f, .Size = 115.f, .Delay = 0.75f, .Damage = 1.f, .Cooldown = 6.f },
			{ .Pattern = Hazards, .Phases = P3, .Windup = 0.6f, .Count = 14, .Interval = 0.16f, .Size = 150.f, .Delay = 0.95f, .Damage = 1.1f, .Cooldown = 7.f },
			{ .Pattern = RootLines, .Phases = P2 | P3, .Windup = 0.7f, .Count = 6, .Repeat = 5, .Interval = 0.08f, .Size = 100.f, .Delay = 0.75f, .Damage = 1.1f, .Cooldown = 7.f },
			{ .Pattern = Slam, .Phases = P1 | P2 | P3, .Windup = 0.95f, .Count = 2, .Interval = 1.05f, .Size = 360.f, .Speed = 800.f, .Damage = 1.4f, .Cooldown = 6.f },
			{ .Pattern = Summon, .Phases = P2 | P3, .Windup = 1.f, .Count = 2, .Cooldown = 18.f },
		};

		return Profiles;
	}

	/** Everything that it strikes lies on the ground from the first moment of the windup, so the aim must not change any more. */
	bool HasFixedMarks(ERPGBossPattern Pattern)
	{
		return Pattern == ERPGBossPattern::Sweep || Pattern == ERPGBossPattern::Cleave || Pattern == ERPGBossPattern::Hooks;
	}

	/** Its own moves, or those of the boss whose model it borrows. Never null: an unknown boss fights like the first one. */
	const FRPGBossProfile* FindProfile(const FRPGEnemyRow& Row)
	{
		static const TArray<FRPGBossProfile> Profiles = BuildProfiles();
		for (const FName& Id : { Row.Id, Row.VisualId })
		{
			if (const FRPGBossProfile* Found = Profiles.FindByPredicate([Id](const FRPGBossProfile& Candidate) { return Candidate.BossId == Id; }))
			{
				return Found;
			}
		}
		UE_LOG(LogRPG, Warning, TEXT("Boss '%s' has no move table"), *Row.Id.ToString());
		return &Profiles[0];
	}
}

#if !UE_BUILD_SHIPPING
namespace RPGBossDev
{
	/** For test scripts, which could not see the later phases otherwise. */
	FAutoConsoleCommandWithWorldAndArgs PhaseCommand(TEXT("rpg.BossPhase"), TEXT("rpg.BossPhase <2|3>. Hurts every boss until that phase begins"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const float Goal = (Args.Num() > 0 && FCString::Atoi(*Args[0]) >= 3 ? RPGBossTuning::ThirdPhase : RPGBossTuning::SecondPhase) - 0.01f;
			for (TActorIterator<ARPGBossCharacter> It(World); It; ++It)
			{
				URPGHealthComponent* Health = It->GetHealth();
				// Resistances make a single blow fall short.
				for (int32 Blow = 0; Blow < 12 && Health->IsAlive() && Health->GetHealthFraction() > Goal; ++Blow)
				{
					FRPGDamageInfo Info;
					Info.Amount = Health->GetMaxHealth() * (Health->GetHealthFraction() - Goal) * 0.9f + 1.f;
					Info.Element = ERPGElement::Physical;
					Info.SourceTeam = ERPGTeam::Neutral;
					Info.SourceId = TEXT("Console");
					Info.HitLocation = It->GetActorLocation();
					Health->ApplyDamage(Info);
				}
			}
		}));
}
#endif

// --- Fight -----------------------------------------------------------------------------------------------------------

void ARPGBossCharacter::BeginPlay()
{
	Super::BeginPlay();

	Profile = RPGBossTuning::FindProfile(Row);
	MoveReadyAt.Init(0.f, Profile->Moves.Num());

	if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		const FVector2D Origin(GetActorLocation());
		if (const FBox2D* Floor = Events->Floors.FindByPredicate([&Origin](const FBox2D& Candidate) { return Candidate.IsInsideOrOn(Origin); }))
		{
			Arena = *Floor;
		}
	}
}

void ARPGBossCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	SetFightActive(false);
	Super::EndPlay(EndPlayReason);
}

void ARPGBossCharacter::SetFightActive(bool bActive)
{
	if (bFightActive == bActive)
	{
		return;
	}
	bFightActive = bActive;
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnBossStateChanged.Broadcast(this, Row.Id, bActive);
	}
}

void ARPGBossCharacter::OnFightStarted()
{
	Phase = 1;
	SpeedScale = 1.f;
	LastMoveIndex = INDEX_NONE;
	MoveReadyAt.Init(0.f, Profile->Moves.Num());
	NextAttackTime = Clock + 1.2f;
	PlayerLeftAt = -1.f;
	NextSleepTime = 0.f;
	if (Profile->bSleeps)
	{
		AwakeAt = Clock + RPGBossTuning::WakeSeconds;
		NextAttackTime = AwakeAt + 0.4f;
		Visual->PlayAction(TEXT("Wake"), RPGBossTuning::WakeSeconds);
	}
	if (Profile->bTree)
	{
		ARPGFXField* Field = ARPGFXField::Get(this);
		if (Field && Field->HasArt())
		{
			RPGFX::Slam(*Field, GetGroundLocation(), GetBodyRadius() * 2.2f, Row.Element);
		}
	}
	SetFightActive(true);
}

void ARPGBossCharacter::OnFightEnded()
{
	EndLeap();
	EndDrag();
	EndWhirl();
	Eggs.Reset();
	ShowSacs(Profile->Sacs, false);
	ClearEffects();
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Minion : Minions)
	{
		if (Minion.IsValid() && Minion->IsEnemyAlive())
		{
			Minion->Destroy();
		}
	}
	Minions.Reset();

	SetFightActive(false);
	// Most wounds stay. The waves are over by now, so a player who is too weak could never get stronger between two attempts,
	// and the last fight would have no way out.
	Health->Heal(FMath::Min(Row.MaxHealth * RPGBossTuning::BossRecovery, Row.MaxHealth * GetPhaseStart() - Health->GetHealth()));
	Phase = 1;
	SpeedScale = 1.f;
	GetCharacterMovement()->MaxWalkSpeed = Row.MoveSpeed * 1.5f;
	Health->SetInvulnerable(true);
}

float ARPGBossCharacter::GetPhaseStart() const
{
	return Phase == 3 ? RPGBossTuning::ThirdPhase : (Phase == 2 ? RPGBossTuning::SecondPhase : 1.f);
}

void ARPGBossCharacter::OnReturnedHome()
{
	Health->SetInvulnerable(false);
}

void ARPGBossCharacter::OnKilled()
{
	bAirborne = false;
	EndDrag();
	EndWhirl();
	Eggs.Reset();
	ShowSacs(Profile->Sacs, true);
	ClearEffects();
	NextMinionDeath = Clock + 0.5f;
	SetLifeSpan(RPGBossTuning::CorpseSeconds);
	SetFightActive(false);
}

bool ARPGBossCharacter::TickRest(float DeltaSeconds)
{
	if (!Profile->bSleeps)
	{
		return false;
	}
	if (Clock >= NextSleepTime)
	{
		// Begins again a little before it ends, or it would open its eyes for one frame.
		NextSleepTime = Clock + RPGBossTuning::SleepSeconds - 0.1f;
		Visual->PlayAction(TEXT("Sleep"), RPGBossTuning::SleepSeconds);
	}
	return true;
}

float ARPGBossCharacter::GetDeathSeconds() const
{
	if (Profile && Profile->bTree)
	{
		return RPGBossTuning::TreeFallSeconds;
	}
	return Profile && Profile->bSleeps ? RPGBossTuning::SleeperFallSeconds : Super::GetDeathSeconds();
}

void ARPGBossCharacter::TickFallingTree()
{
	// The gore hides whoever it tears apart, but this one still has to fall.
	SetActorHiddenInGame(false);
	if (bTreeLanded || StateTime < RPGBossTuning::TreeFallSeconds * RPGBossTuning::TreeLands)
	{
		return;
	}
	bTreeLanded = true;
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		// It falls on its back.
		const FVector Back = -GetActorForwardVector().GetSafeNormal2D();
		const float Height = GetHalfHeightFor(Row) * 2.f;
		RPGFX::Slam(*Field, GetGroundLocation() + Back * Height * 0.35f, 230.f, Row.Element);
		RPGFX::Slam(*Field, GetGroundLocation() + Back * Height * 0.85f, 280.f, Row.Element);
	}
}

void ARPGBossCharacter::TickCorpse(float DeltaSeconds)
{
	if (Profile->bTree)
	{
		TickFallingTree();
	}
	else
	{
		if (Profile->bSleeps)
		{
			// The gore hides whoever it tears apart, but the big ones are seen to fall.
			SetActorHiddenInGame(false);
		}
		Super::TickCorpse(DeltaSeconds);
	}

	// The minions burst one after the other once their master is down.
	if (Clock < NextMinionDeath)
	{
		return;
	}
	NextMinionDeath = Clock + 0.18f;
	while (!Minions.IsEmpty())
	{
		ARPGEnemyCharacter* Minion = Minions.Pop().Get();
		if (Minion && Minion->IsEnemyAlive())
		{
			const FVector Away = (Minion->GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
			FRPGDamageInfo Info;
			Info.Amount = Minion->GetRow().MaxHealth * 20.f;
			Info.Element = ERPGElement::Physical;
			Info.SourceTeam = ERPGTeam::Neutral;
			Info.SourceId = TEXT("MasterDied");
			Info.HitLocation = Minion->GetActorLocation();
			Info.Knockback = Away * 700.0;
			Info.Instigator = this;
			Minion->GetHealth()->ApplyDamage(Info);
			return;
		}
	}
}

bool ARPGBossCharacter::ShouldKeepFighting() const
{
	if (!Target.IsValidTarget())
	{
		return false;
	}
	if (Arena.bIsValid)
	{
		return PlayerLeftAt < 0.f || Clock - PlayerLeftAt < RPGBossTuning::LeaveSeconds;
	}
	const float ArenaRadius = FMath::Max(Row.AggroRange * 1.9f, 2800.f);
	const double PlayerDistance = FVector::Dist2D(Target.Pawn->GetActorLocation(), Home);
	return PlayerDistance < ArenaRadius || (Clock < ForcedAggroUntil && PlayerDistance < ArenaRadius * 1.5f);
}

bool ARPGBossCharacter::IsInArena(const FVector& Point) const
{
	return !Arena.bIsValid || Arena.IsInsideOrOn(FVector2D(Point));
}

void ARPGBossCharacter::WatchPlayerLeaving()
{
	if (!Target.Pawn || IsInArena(Target.Pawn->GetActorLocation()))
	{
		PlayerLeftAt = -1.f;
		return;
	}
	if (PlayerLeftAt < 0.f)
	{
		PlayerLeftAt = Clock;
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnNotification.Broadcast(FText::Format(NSLOCTEXT("RPGEnemies", "BossStays", "{0} turns back. Run, and the wounds close."),
				FText::FromString(Row.DisplayName)));
		}
	}
}

void ARPGBossCharacter::Approach(float SpeedFraction)
{
	const FVector Direction = Target.Pawn ? GetPathDirection(Target.Pawn->GetActorLocation()) : GetTargetDirection();
	if (IsInArena(GetActorLocation() + Direction * (GetBodyRadius() + 40.f)))
	{
		Steer(Direction, GetTargetGap(), SpeedFraction);
	}
}

void ARPGBossCharacter::ReactToHit(const FRPGDamageInfo& Info, float Applied)
{
	// Bosses are never pushed or interrupted.
}

bool ARPGBossCharacter::UpdatePhase()
{
	const float Fraction = Health->GetHealthFraction();
	const int32 WantedPhase = Fraction <= RPGBossTuning::ThirdPhase ? 3 : (Fraction <= RPGBossTuning::SecondPhase ? 2 : 1);
	if (WantedPhase <= Phase)
	{
		return false;
	}

	Phase = WantedPhase;
	SpeedScale = Phase == 3 ? 1.35f : 1.15f;
	MoveReadyAt.Init(0.f, Profile->Moves.Num());
	CurrentMoveIndex = INDEX_NONE;
	const bool bMarked = CurrentMove && (RPGBossTuning::HasFixedMarks(CurrentMove->Pattern) || CurrentMove->Pattern == ERPGBossPattern::Leap);
	// Of a chain the second half, the axe, is marked while the attack is already under way.
	const bool bAxeComes = State == ERPGEnemyState::Attack && CurrentMove && CurrentMove->Pattern == ERPGBossPattern::Hooks;
	if ((State == ERPGEnemyState::Windup && bMarked) || bAxeComes || Whirler)
	{
		// The blow never comes down, so its marks must not strike.
		ClearEffects();
	}
	EndDrag();
	EndWhirl();
	if (Phase == 3)
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnNotification.Broadcast(FText::Format(NSLOCTEXT("RPGEnemies", "BossEnraged", "{0} is enraged!"), FText::FromString(Row.DisplayName)));
		}
	}
	if (Profile->Sacs > 0)
	{
		ShowSacs(Phase == 3 ? Profile->Sacs : Profile->Sacs / 2, true);
	}
	BeginMove(RPGBossTuning::PhaseRoar, RPGBossTuning::PhaseRoar.Windup);
	return true;
}

void ARPGBossCharacter::TickFight(float DeltaSeconds)
{
	WatchPlayerLeaving();
	TickEggs();
	// In the air it has no time for that.
	if (!bAirborne && UpdatePhase())
	{
		return;
	}

	if (Phase == 3 && State != ERPGEnemyState::Windup && Clock >= NextRagePulse)
	{
		NextRagePulse = Clock + 0.7f;
		Visual->Flash(RPGBossTuning::RageFlash, 0.15f);
	}

	switch (State)
	{
	case ERPGEnemyState::Chase:
		TickApproach(DeltaSeconds);
		break;
	case ERPGEnemyState::Windup:
		TickMoveWindup(DeltaSeconds);
		break;
	case ERPGEnemyState::Attack:
		if (CurrentMove->Pattern == ERPGBossPattern::Charge)
		{
			TickBossCharge(DeltaSeconds);
		}
		else if (bAirborne)
		{
			TickLeap();
		}
		else if (CurrentMove->Pattern == ERPGBossPattern::Hooks)
		{
			TickHooks();
		}
		else if (CurrentMove->Pattern == ERPGBossPattern::Whirl)
		{
			TickWhirl(DeltaSeconds);
		}
		else
		{
			TickSteps(DeltaSeconds);
		}
		break;
	case ERPGEnemyState::Recover:
		if (StateTime >= RecoverTime)
		{
			SetState(ERPGEnemyState::Chase);
		}
		break;
	default:
		break;
	}
}

void ARPGBossCharacter::TickApproach(float DeltaSeconds)
{
	if (Clock < AwakeAt)
	{
		return;
	}
	if (Clock >= NextAttackTime)
	{
		const int32 Index = PickMove();
		if (Index != INDEX_NONE)
		{
			CurrentMoveIndex = Index;
			LastMoveIndex = Index;
			const FRPGBossMove& Move = Profile->Moves[Index];
			BeginMove(Move, Move.Windup);
			return;
		}
	}

	const FVector ToTarget = GetTargetDirection();
	const float Gap = GetTargetGap();
	TurnTowards(ToTarget, DeltaSeconds, 300.f);
	if (Gap > Row.AttackRange * 0.7f)
	{
		Approach(1.f);
	}
}

// --- Moves -----------------------------------------------------------------------------------------------------------

int32 ARPGBossCharacter::PickMove() const
{
	const float Gap = GetTargetGap();
	TArray<int32, TInlineAllocator<16>> Usable;
	for (int32 Index = 0; Index < Profile->Moves.Num(); ++Index)
	{
		if (IsMoveUsable(Index, Gap))
		{
			if (Profile->Moves[Index].Pattern == ERPGBossPattern::Thorns)
			{
				// The phase begins with it.
				return Index;
			}
			Usable.Add(Index);
		}
	}
	// Does not repeat itself while it has a choice.
	if (Usable.Num() > 1)
	{
		Usable.Remove(LastMoveIndex);
	}
	return Usable.IsEmpty() ? INDEX_NONE : Usable[FMath::RandRange(0, Usable.Num() - 1)];
}

bool ARPGBossCharacter::IsMoveUsable(int32 Index, float Gap) const
{
	const FRPGBossMove& Move = Profile->Moves[Index];
	const int32 PhaseBit = 1 << (Phase - 1);
	if ((Move.Phases & PhaseBit) == 0 || Clock < MoveReadyAt[Index])
	{
		return false;
	}
	switch (Move.Pattern)
	{
	case ERPGBossPattern::Slam:
		return Gap < Move.Size;
	case ERPGBossPattern::Charge:
		return Gap > 150.f && Gap < RPGBossTuning::ChargeLength && HasLineOfSight();
	case ERPGBossPattern::Sweep:
		return Gap < Move.Size * 1.8f;
	case ERPGBossPattern::Thorns:
		return !Thorns.IsValid();
	case ERPGBossPattern::Cleave:
		return Gap < RPGBossTuning::CleaveLength * 0.7f;
	case ERPGBossPattern::Hooks:
		return Gap > 180.f && Gap < RPGBossTuning::HookLength * 0.8f && HasLineOfSight();
	case ERPGBossPattern::Whirl:
		return Gap < 650.f;
	case ERPGBossPattern::Leap:
		return Gap < RPGBossTuning::LeapReach;
	case ERPGBossPattern::Eggs:
		// Never more than the player can look after.
		return CountMinions() <= 1;
	case ERPGBossPattern::Summon:
		return CountMinions() + Move.Count <= RPGBossTuning::MaxMinions;
	default:
		return true;
	}
}

void ARPGBossCharacter::BeginMove(const FRPGBossMove& Move, float WindupSeconds)
{
	SetState(ERPGEnemyState::Windup);
	CurrentMove = &Move;
	WindupDuration = WindupSeconds;
	ChargesLeft = Move.Repeat;
	AttackDirection = GetTargetDirection();
	bLeapMarked = false;

	const bool bSweep = Move.Pattern == ERPGBossPattern::Sweep;
	const bool bLeap = Move.Pattern == ERPGBossPattern::Leap;
	const bool bCleave = Move.Pattern == ERPGBossPattern::Cleave;
	const bool bBodyAttack = bSweep || bLeap || bCleave || Move.Pattern == ERPGBossPattern::Slam || Move.Pattern == ERPGBossPattern::Charge;
	// The legs of a leap come down when it lands.
	Visual->PlayAction(bBodyAttack ? TEXT("Attack") : TEXT("Cast"), (WindupDuration + (bLeap ? Move.Interval : 0.f)) / URPGVisualComponent::BlowFraction);
	PlaceMoveTelegraph();
	if (bSweep)
	{
		PlaceSweep();
	}
	else if (bCleave)
	{
		PlaceCleave();
	}
	else if (Move.Pattern == ERPGBossPattern::Hooks)
	{
		PlaceHooks();
	}
}

void ARPGBossCharacter::PlaceMoveTelegraph()
{
	const FVector Ground = GetGroundLocation();
	const float BodyRadius = GetBodyRadius();
	switch (CurrentMove->Pattern)
	{
	case ERPGBossPattern::Slam:
		Telegraph->ShowCircle(Ground, CurrentMove->Size, WindupDuration, Row.Color);
		break;
	case ERPGBossPattern::Charge:
		Telegraph->ShowLane(Ground, AttackDirection, RPGBossTuning::ChargeLength + BodyRadius, BodyRadius + 15.f, WindupDuration, Row.Color);
		break;
	case ERPGBossPattern::Volley:
		Telegraph->ShowLane(Ground, AttackDirection, 600.f, 24.f, WindupDuration, Row.Color);
		break;
	default:
		// The danger is elsewhere. This only shows that something is coming.
		Telegraph->ShowCircle(Ground, BodyRadius + 45.f, WindupDuration, Row.Color);
		break;
	}
}

void ARPGBossCharacter::PlaceSweep()
{
	const FRPGEnemyAttack Blow = MakeMoveAttack(TEXT("Sweep"), 1.f, 700.f);
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	const FVector Ground = GetGroundLocation();
	const float Distance = GetBodyRadius() + CurrentMove->Size;
	const int32 Last = FMath::Max(1, CurrentMove->Count - 1);
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		// From its right to its left, like the arm. The one in the middle is struck when the blow lands.
		const float Share = static_cast<float>(Index) / Last;
		const FVector Direction = AttackDirection.RotateAngleAxis(RPGBossTuning::SweepHalfAngle * (1.f - 2.f * Share), FVector::UpVector);
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), Blow, Ground, Ground + Direction * Distance, CurrentMove->Size,
			WindupDuration + CurrentMove->Interval * (Index - Last * 0.5f), Contact));
	}
}

void ARPGBossCharacter::TickMoveWindup(float DeltaSeconds)
{
	const float Alpha = StateTime / FMath::Max(0.05f, WindupDuration);
	if (Alpha < RPGBossTuning::AimLock && !RPGBossTuning::HasFixedMarks(CurrentMove->Pattern))
	{
		AttackDirection = GetTargetDirection();
	}
	if (CurrentMove->Pattern == ERPGBossPattern::Leap && !bLeapMarked && Alpha >= RPGBossTuning::AimLock)
	{
		PlaceLeap();
	}
	TurnTowards(AttackDirection, DeltaSeconds, 720.f);
	Telegraph->Place(GetGroundLocation(), AttackDirection);
	BlinkTelegraph(Alpha);
	if (Alpha >= 1.f)
	{
		StartSteps();
	}
}

void ARPGBossCharacter::StartSteps()
{
	SetState(ERPGEnemyState::Attack);
	NextStep = 0;
	NextStepTime = 0.f;
	switch (CurrentMove->Pattern)
	{
	case ERPGBossPattern::Charge:
		BeginCharge(AttackDirection, CurrentMove->Speed, RPGBossTuning::ChargeLength, MakeMoveAttack(TEXT("Charge"), 1.f, 850.f));
		break;
	case ERPGBossPattern::Leap:
		BeginLeap();
		break;
	case ERPGBossPattern::Whirl:
		BeginWhirl();
		break;
	case ERPGBossPattern::Scream:
		StepCount = CurrentMove->Repeat;
		ScreamGap = 0.f;
		break;
	case ERPGBossPattern::Radial:
	case ERPGBossPattern::Volley:
	case ERPGBossPattern::RootLines:
		StepCount = CurrentMove->Repeat;
		break;
	case ERPGBossPattern::Summon:
	case ERPGBossPattern::Sweep:
	case ERPGBossPattern::Thorns:
	case ERPGBossPattern::Eggs:
	case ERPGBossPattern::Cleave:
		StepCount = 1;
		break;
	default:
		StepCount = CurrentMove->Count;
		break;
	}
}

void ARPGBossCharacter::TickBossCharge(float DeltaSeconds)
{
	// The way out of the court is no wall, but it ends a charge all the same.
	const bool bAtEdge = !IsInArena(GetActorLocation() + AttackDirection * GetBodyRadius());
	const EChargeResult Result = bAtEdge ? EChargeResult::Finished : TickCharge(DeltaSeconds);
	if (bAtEdge)
	{
		GetCharacterMovement()->StopMovementImmediately();
	}
	if (Result == EChargeResult::Running)
	{
		return;
	}
	if (Result == EChargeResult::HitWall)
	{
		// The one opening the player can create.
		EndMove();
		Stagger(1.5f);
		return;
	}

	const int32 Remaining = ChargesLeft - 1;
	if (Remaining > 0)
	{
		BeginMove(*CurrentMove, CurrentMove->Interval);
		ChargesLeft = Remaining;
		return;
	}
	EndMove();
}

void ARPGBossCharacter::TickSteps(float DeltaSeconds)
{
	if (NextStep < StepCount)
	{
		if (StateTime >= NextStepTime)
		{
			PerformStep(NextStep);
			++NextStep;
			NextStepTime = StateTime + CurrentMove->Interval;
		}
	}
	else if (StateTime >= NextStepTime)
	{
		const int32 Remaining = ChargesLeft - 1;
		if ((CurrentMove->Pattern == ERPGBossPattern::Sweep || CurrentMove->Pattern == ERPGBossPattern::Cleave) && Remaining > 0)
		{
			BeginMove(*CurrentMove, CurrentMove->Delay);
			ChargesLeft = Remaining;
			return;
		}
		EndMove();
		return;
	}

	// A scream stays where it was aimed, or its hole could not be found. An axe stays where it struck.
	TurnTowards(CurrentMove->Pattern == ERPGBossPattern::Scream || CurrentMove->Pattern == ERPGBossPattern::Cleave ? AttackDirection : GetTargetDirection(), DeltaSeconds, 240.f);
	// Keeps the pressure up while roots or meteors do the work.
	const bool bWalks = CurrentMove->Pattern == ERPGBossPattern::Eruptions || CurrentMove->Pattern == ERPGBossPattern::Hazards;
	if (bWalks && GetTargetGap() > Row.AttackRange)
	{
		Approach(0.5f);
	}
}

void ARPGBossCharacter::EndMove()
{
	if (CurrentMoveIndex != INDEX_NONE)
	{
		MoveReadyAt[CurrentMoveIndex] = Clock + CurrentMove->Cooldown;
		CurrentMoveIndex = INDEX_NONE;
	}
	NextAttackTime = Clock + Profile->Pause[Phase - 1];
	RecoverTime = FMath::Min(0.5f, Profile->Pause[Phase - 1]);
	SetState(ERPGEnemyState::Recover);
}

void ARPGBossCharacter::PerformStep(int32 Step)
{
	switch (CurrentMove->Pattern)
	{
	case ERPGBossPattern::Slam: StepSlam(Step); break;
	case ERPGBossPattern::Radial: StepRadial(Step); break;
	case ERPGBossPattern::Volley: StepVolley(); break;
	case ERPGBossPattern::Summon: StepSummon(); break;
	case ERPGBossPattern::Hazards: StepHazard(Step); break;
	case ERPGBossPattern::Eruptions: StepEruption(Step); break;
	case ERPGBossPattern::RootLines: StepRootLines(Step); break;
	case ERPGBossPattern::Bombs: StepBomb(Step); break;
	case ERPGBossPattern::Thorns: StepThorns(); break;
	case ERPGBossPattern::Webs: StepWeb(Step); break;
	case ERPGBossPattern::Eggs: StepEggs(); break;
	case ERPGBossPattern::Scream: StepScream(Step); break;
	case ERPGBossPattern::Gallows: StepGallows(Step); break;
	default: break;
	}
}

void ARPGBossCharacter::StepSlam(int32 Step)
{
	const FVector Ground = GetGroundLocation();
	bool bHit = false;
	if (Step == 0 && Target.IsValidTarget())
	{
		const FVector Away = Target.Pawn->GetActorLocation() - Ground;
		bHit = Away.Size2D() <= CurrentMove->Size + RPGEnemyCombat::GetRadius(Target.Pawn) * 0.35f;
		if (bHit)
		{
			RPGEnemyCombat::HitTarget(Target, MakeMoveAttack(TEXT("Slam"), 1.f, 800.f), Away);
		}
	}

	if (CurrentMove->Speed > 0.f)
	{
		// Rings leave from the boss, so that stepping out of the marked circle leaves time to see the ring coming.
		ARPGEnemyHazard* Ring = ARPGEnemyHazard::SpawnShockwave(GetWorld(), MakeMoveAttack(TEXT("Shockwave"), 0.6f, 450.f), Ground,
			GetBodyRadius(), RPGBossTuning::RingMaxRadius, CurrentMove->Speed);
		if (Ring && bHit)
		{
			Ring->MarkContactUsed();
		}
		TrackEffect(Ring);
	}
	if (Step + 1 < StepCount)
	{
		// Leads into the next ring.
		Visual->PlayAction(TEXT("Attack"), CurrentMove->Interval);
		Telegraph->ShowCircle(Ground, GetBodyRadius() + 45.f, CurrentMove->Interval, Row.Color);
	}
}

void ARPGBossCharacter::StepRadial(int32 Step)
{
	const FRPGEnemyAttack Shot = MakeMoveAttack(TEXT("Burst"), 1.f, 250.f);
	const FVector Center = GetGroundLocation() + FVector(0.f, 0.f, RPGBossTuning::ProjectileHeight);
	const float Spacing = 360.f / CurrentMove->Count;
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		// The first wave opens with a gap towards the player.
		const FVector Direction = AttackDirection.RotateAngleAxis(Spacing * (Index + 0.5f) + CurrentMove->Size * Step, FVector::UpVector);
		TrackEffect(ARPGEnemyProjectile::Fire(GetWorld(), Shot, Center + Direction * GetBodyRadius(), Direction,
			CurrentMove->Speed, RPGBossTuning::ProjectileRadius, RPGBossTuning::ProjectileRange));
	}
}

void ARPGBossCharacter::StepVolley()
{
	const FRPGEnemyAttack Shot = MakeMoveAttack(TEXT("Volley"), 1.f, 250.f);
	const FVector Aim = NextStep == 0 ? AttackDirection : GetTargetDirection();
	const FVector Center = GetGroundLocation() + FVector(0.f, 0.f, RPGBossTuning::ProjectileHeight);
	const int32 Count = CurrentMove->Count;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Angle = Count > 1 ? CurrentMove->Size * (static_cast<float>(Index) / (Count - 1) - 0.5f) : 0.f;
		const FVector Direction = Aim.RotateAngleAxis(Angle, FVector::UpVector);
		TrackEffect(ARPGEnemyProjectile::Fire(GetWorld(), Shot, Center + Direction * GetBodyRadius(), Direction,
			CurrentMove->Speed, RPGBossTuning::ProjectileRadius, RPGBossTuning::ProjectileRange));
	}
}

void ARPGBossCharacter::StepHazard(int32 Step)
{
	if (!Target.Pawn)
	{
		return;
	}
	FVector Location = Target.Pawn->GetActorLocation();
	Location.Z = Home.Z;
	// Every third one is aimed, the others cut off the way out.
	if (Step % 3 != 0)
	{
		Location += FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(CurrentMove->Size * 1.2f, 620.f);
	}
	TrackEffect(ARPGEnemyHazard::SpawnCircle(GetWorld(), ERPGEnemyHazardStyle::Falling, MakeMoveAttack(TEXT("Falling"), 1.f, 350.f),
		Location, CurrentMove->Size, CurrentMove->Delay));
}

void ARPGBossCharacter::StepEruption(int32 Step)
{
	if (!Target.Pawn)
	{
		return;
	}
	FVector Location = Target.Pawn->GetActorLocation();
	// Every other one leads the target a little, which punishes running in a straight line.
	if (Step % 2 == 1)
	{
		Location += (Target.Pawn->GetVelocity() * CurrentMove->Delay * 0.6).GetClampedToMaxSize2D(280.0);
	}
	Location.Z = Home.Z;
	TrackEffect(ARPGEnemyHazard::SpawnCircle(GetWorld(), ERPGEnemyHazardStyle::Eruption, MakeMoveAttack(TEXT("Eruption"), 1.f, 300.f),
		Location, CurrentMove->Size, CurrentMove->Delay));
}

void ARPGBossCharacter::StepRootLines(int32 Step)
{
	const FRPGEnemyAttack Eruption = MakeMoveAttack(TEXT("Eruption"), 1.f, 300.f);
	const FVector Ground = GetGroundLocation();
	const float Distance = GetBodyRadius() + CurrentMove->Size * (1.f + 1.8f * Step);
	for (int32 Line = 0; Line < CurrentMove->Count; ++Line)
	{
		const FVector Direction = AttackDirection.RotateAngleAxis(360.f * Line / CurrentMove->Count, FVector::UpVector);
		TrackEffect(ARPGEnemyHazard::SpawnCircle(GetWorld(), ERPGEnemyHazardStyle::Eruption, Eruption, Ground + Direction * Distance,
			CurrentMove->Size, CurrentMove->Delay));
	}
}

void ARPGBossCharacter::StepSummon()
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (!Spawner)
	{
		return;
	}
	const float Distance = GetBodyRadius() + 170.f;
	const float StartAngle = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		FVector Direction = FRotator(0.f, StartAngle + 360.f * Index / CurrentMove->Count, 0.f).Vector();
		// Never behind a wall, where nobody could reach it.
		const auto IsFree = [this, &Direction, Distance]() { return HasClearPath(Direction, Distance + 50.f) && IsInArena(GetActorLocation() + Direction * Distance); };
		constexpr int32 Attempts = 12;
		int32 Attempt = 0;
		while (Attempt < Attempts && !IsFree())
		{
			Direction = Direction.RotateAngleAxis(360.f / Attempts, FVector::UpVector);
			++Attempt;
		}
		if (Attempt == Attempts)
		{
			continue;
		}
		const FTransform SpawnTransform(Direction.Rotation(), GetGroundLocation() + Direction * Distance);
		if (ARPGEnemyCharacter* Minion = Cast<ARPGEnemyCharacter>(Spawner->SpawnEnemy(Profile->MinionId, SpawnTransform)))
		{
			Minions.Add(Minion);
			Minion->Alert();
		}
	}
}

void ARPGBossCharacter::StepBomb(int32 Step)
{
	if (!Target.Pawn)
	{
		return;
	}
	FVector Location = Target.Pawn->GetActorLocation();
	Location.Z = Home.Z;
	// Every other one is aimed, the others fall beside the way out.
	if (Step % 2 == 1)
	{
		Location += FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(CurrentMove->Size * 1.4f, 480.f);
	}
	// Out of the branches.
	const FVector Hand = GetGroundLocation() + FVector(0.f, 0.f, GetHalfHeightFor(Row) * 1.7f) + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * 90.f;
	TrackEffect(ARPGEnemyHazard::SpawnThrown(GetWorld(), MakeMoveAttack(TEXT("Bomb"), 1.f, 450.f), Hand, Location, CurrentMove->Size,
		CurrentMove->Delay, Profile->ThrownId));
}

void ARPGBossCharacter::StepThorns()
{
	const FVector Center = Arena.bIsValid ? FVector(Arena.GetCenter(), Home.Z) : Home;
	const float Widest = Arena.bIsValid ? static_cast<float>(Arena.GetExtent().GetMin()) : RPGBossTuning::OpenArenaRadius;
	AActor* Ring = ARPGEnemyHazard::SpawnThorns(GetWorld(), MakeMoveAttack(TEXT("Thorns"), 1.f, 500.f), Center,
		FMath::Max(Widest, CurrentMove->Size), CurrentMove->Size, CurrentMove->Delay);
	Thorns = Ring;
	TrackEffect(Ring);
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGEnemies", "ThornsClose", "The thorns close in. Stay inside the ring."));
	}
}

void ARPGBossCharacter::StepWeb(int32 Step)
{
	if (!Target.Pawn)
	{
		return;
	}
	FVector Location = Target.Pawn->GetActorLocation();
	Location.Z = Home.Z;
	// The first one is aimed, the others lie where the player would like to go.
	if (Step > 0)
	{
		Location += FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(CurrentMove->Size * 1.5f, 520.f);
	}
	const FVector Mouth = GetGroundLocation() + AttackDirection * GetBodyRadius() + FVector(0.f, 0.f, GetHalfHeightFor(Row) * 1.5f);
	TrackEffect(ARPGEnemyHazard::SpawnWeb(GetWorld(), MakeMoveAttack(TEXT("Web"), 1.f, 0.f), Mouth, Location, CurrentMove->Size,
		CurrentMove->Delay, RPGBossTuning::WebSeconds));
}

void ARPGBossCharacter::StepScream(int32 Step)
{
	const FRPGEnemyAttack Shot = MakeMoveAttack(TEXT("Scream"), 1.f, 250.f);
	const FVector Center = GetGroundLocation() + FVector(0.f, 0.f, RPGBossTuning::ProjectileHeight);
	// The hole starts beside the player and wanders on, always within a step or two.
	ScreamGap = Step == 0 ? RPGBossTuning::ScreamDrift * (FMath::RandBool() ? 1.f : -1.f)
		: FMath::Clamp(ScreamGap + RPGBossTuning::ScreamDrift * (FMath::RandBool() ? 1.f : -1.f), -CurrentMove->Size * 0.3f, CurrentMove->Size * 0.3f);
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		const float Angle = CurrentMove->Size * (static_cast<float>(Index) / FMath::Max(1, CurrentMove->Count - 1) - 0.5f);
		if (FMath::Abs(Angle - ScreamGap) < RPGBossTuning::ScreamHole)
		{
			continue;
		}
		const FVector Direction = AttackDirection.RotateAngleAxis(Angle, FVector::UpVector);
		TrackEffect(ARPGEnemyProjectile::Fire(GetWorld(), Shot, Center + Direction * GetBodyRadius(), Direction,
			CurrentMove->Speed, RPGBossTuning::ProjectileRadius, RPGBossTuning::ProjectileRange));
	}
	if (Step + 1 < StepCount)
	{
		Visual->PlayAction(TEXT("Cast"), CurrentMove->Interval);
	}
}

// --- Axe and chains --------------------------------------------------------------------------------------------------

void ARPGBossCharacter::PlaceCleave()
{
	const FRPGEnemyAttack Blow = MakeMoveAttack(TEXT("Cleave"), 1.f, 650.f);
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		const float Angle = RPGBossTuning::CleaveSpread * (Index - (CurrentMove->Count - 1) * 0.5f);
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Cleave, Blow, GetGroundLocation(),
			AttackDirection.RotateAngleAxis(Angle, FVector::UpVector), RPGBossTuning::CleaveLength, CurrentMove->Size, WindupDuration, Contact));
	}
}

void ARPGBossCharacter::PlaceHooks()
{
	const FRPGEnemyAttack Blow = MakeMoveAttack(TEXT("Hook"), 1.f, 0.f);
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	const TSharedRef<bool> Caught = MakeShared<bool>(false);
	HookCaught = Caught;
	DragUntil = DragEnds = 0.f;
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		const float Angle = RPGBossTuning::HookSpread * (Index - (CurrentMove->Count - 1) * 0.5f);
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Hook, Blow, GetGroundLocation(),
			AttackDirection.RotateAngleAxis(Angle, FVector::UpVector), RPGBossTuning::HookLength, CurrentMove->Size, WindupDuration, Contact, Caught));
	}
}

void ARPGBossCharacter::TickHooks()
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (DragEnds <= 0.f)
	{
		if (HookCaught && *HookCaught && Target.IsValidTarget())
		{
			const ACharacter* Caught = Cast<ACharacter>(Target.Pawn);
			const float Speed = Caught ? Caught->GetCharacterMovement()->MaxWalkSpeed * RPGBossTuning::HookPull : 600.f;
			bDragging = true;
			DragUntil = StateTime + FMath::Clamp(GetTargetGap() / FMath::Max(1.f, Speed), 0.3f, 1.5f);
			DragEnds = DragUntil + RPGBossTuning::DropSeconds;
			AttackDirection = GetTargetDirection();
			if (Spawner)
			{
				Spawner->ReportHold(DragUntil - StateTime);
			}
			// The axe is raised while the chain comes in.
			const float Warning = DragEnds - StateTime;
			Visual->PlayAction(TEXT("Attack"), Warning / URPGVisualComponent::BlowFraction);
			TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Cleave, MakeAttack(TEXT("Cleave"), 1.6f, 650.f), GetGroundLocation(),
				AttackDirection, RPGBossTuning::CleaveLength * 0.75f, 105.f, Warning, MakeShared<bool>(false)));
		}
		else if (StateTime >= CurrentMove->Interval + 0.1f)
		{
			EndMove();
		}
		return;
	}

	if (bDragging)
	{
		const bool bArrived = GetTargetGap() < 45.f;
		if (!RPGEnemyCombat::DragTarget(Target, -GetTargetDirection(), bArrived ? 0.f : RPGBossTuning::HookPull) || StateTime >= DragUntil)
		{
			EndDrag();
		}
		else
		{
			const FVector Hand = RPGEnemyCombat::GetBonePlace(Visual, RPGBossTuning::ChainHand, GetActorLocation() + AttackDirection * GetBodyRadius());
			GetRope(true).Draw(Hand, GetCaughtPlace(), 10.f);
		}
	}
	if (StateTime >= DragEnds + 0.35f)
	{
		EndMove();
	}
}

void ARPGBossCharacter::EndDrag()
{
	// What was marked for it goes on by itself.
	if (bDragging)
	{
		bDragging = false;
		GetRope(true).HideRope();
		if (URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>())
		{
			Spawner->ReportHold(0.f);
		}
	}
}

// --- Bodies and gallows ----------------------------------------------------------------------------------------------

float ARPGBossCharacter::GetWhirlRadius(int32 Round) const
{
	return RPGBossTuning::WhirlRadius + (Round % 2 == 0 ? 0.f : RPGBossTuning::WhirlStep);
}

void ARPGBossCharacter::BeginWhirl()
{
	WhirlCenter = GetGroundLocation();
	// It comes to the player last in the first round.
	WhirlYaw = static_cast<float>(AttackDirection.Rotation().Yaw) + 90.f;
	WhirlRounds = 0;

	Whirler = NewObject<USceneComponent>(this);
	Whirler->SetupAttachment(RootComponent);
	Whirler->SetUsingAbsoluteLocation(true);
	Whirler->SetUsingAbsoluteRotation(true);
	Whirler->RegisterComponent();
	WhirledBody = NewObject<URPGVisualComponent>(this);
	WhirledBody->SetupAttachment(Whirler);
	WhirledBody->RegisterComponent();
	WhirledBody->InitVisual(Profile->ThrownId, 148.f, Row.Color);
	// Arms and legs thrown out, for longer than it flies
	WhirledBody->PlayAction(TEXT("Hit"), 12.f);
	TickWhirl(0.f);
}

void ARPGBossCharacter::PlaceWhirlRound(int32 Round)
{
	const FRPGEnemyAttack Blow = MakeMoveAttack(TEXT("Whirl"), 1.f, 600.f);
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	// As dense in a wide round as in a narrow one.
	const int32 Count = FMath::Max(1, FMath::RoundToInt32(CurrentMove->Count * GetWhirlRadius(Round) / RPGBossTuning::WhirlRadius));
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const float Share = static_cast<float>(Index) / Count;
		const FVector Direction = FRotator(0.f, WhirlYaw + 360.f * Share, 0.f).Vector();
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), Blow, WhirlCenter, WhirlCenter + Direction * GetWhirlRadius(Round), CurrentMove->Size,
			CurrentMove->Delay + CurrentMove->Interval * Share, Contact));
	}
}

void ARPGBossCharacter::TickWhirl(float DeltaSeconds)
{
	const float Round = FMath::Max(0.1f, CurrentMove->Interval);
	if (WhirlRounds < CurrentMove->Repeat && StateTime >= WhirlRounds * Round)
	{
		PlaceWhirlRound(WhirlRounds);
		Visual->PlayAction(TEXT("Cast"), Round);
		++WhirlRounds;
	}
	// Turns is 0 when the first mark is struck, and grows by one with every round.
	const float Turns = (StateTime - CurrentMove->Delay) / Round;
	if (Turns >= CurrentMove->Repeat)
	{
		EndWhirl();
		EndMove();
		return;
	}
	const int32 Now = FMath::Max(0, FMath::FloorToInt32(Turns));
	const float Within = Turns - Now;
	float Distance = GetWhirlRadius(Now);
	if (Turns < 0.f)
	{
		// Picks up speed while the chain runs out.
		Distance = FMath::Lerp(190.f, Distance, FMath::Clamp(StateTime / FMath::Max(0.05f, CurrentMove->Delay), 0.f, 1.f));
	}
	else if (Now > 0 && Within < 0.12f)
	{
		Distance = FMath::Lerp(GetWhirlRadius(Now - 1), Distance, Within / 0.12f);
	}
	const float Yaw = WhirlYaw + 360.f * Turns;
	const FVector Out = FRotator(0.f, Yaw, 0.f).Vector();
	// Hangs outwards by its neck: the head points at the boss, the feet away, and it looks at the sky.
	const FVector Neck = WhirlCenter + Out * (Distance - 65.f) + FVector(0.f, 0.f, RPGBossTuning::WhirlHeight);
	if (Whirler)
	{
		Whirler->SetWorldLocationAndRotation(Neck + Out * 118.f, FRotationMatrix::MakeFromZX(-Out, FVector::UpVector).ToQuat());
	}
	SetActorRotation(FRotator(0.f, FMath::UnwindDegrees(Yaw), 0.f));
	const FVector Hand = RPGEnemyCombat::GetBonePlace(Visual, RPGBossTuning::ChainHand, GetActorLocation() + Out * GetBodyRadius());
	GetRope(true).Draw(Hand, Neck, 8.f);
}

void ARPGBossCharacter::EndWhirl()
{
	if (!Whirler)
	{
		return;
	}
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		const FVector Place = Whirler->GetComponentLocation();
		RPGFX::Debris(*Field, Place, 14, 900.f, 18.f, ERPGFXRamp::Blood);
		RPGFX::Smoke(*Field, Place, 80.f, 4, ERPGFXRamp::Blood, 0.8f);
	}
	// The body is a tree of components: destroying only the first one would leave the rest lying here.
	TArray<USceneComponent*> Parts;
	Whirler->GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts)
	{
		Part->DestroyComponent();
	}
	Whirler->DestroyComponent();
	Whirler = nullptr;
	WhirledBody = nullptr;
	GetRope(true).HideRope();
}

void ARPGBossCharacter::StepGallows(int32 Step)
{
	if (!Target.Pawn)
	{
		return;
	}
	FVector Middle = Target.Pawn->GetActorLocation();
	Middle.Z = Home.Z;
	const bool bRow = CurrentMove->Repeat > 1;
	// A single one may fall beside the player, where they would like to go. Rows are always aimed.
	if (!bRow && Step % 2 == 1)
	{
		Middle += (Target.Pawn->GetVelocity() * CurrentMove->Delay * 0.6).GetClampedToMaxSize2D(330.0);
	}
	const FVector Direction = bRow ? FVector(Target.Pawn->GetActorLocation() - GetActorLocation()).GetSafeNormal2D()
		: FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector();
	const FVector Forward = Direction.IsNearlyZero() ? GetActorForwardVector() : Direction;
	const FVector Across(-Forward.Y, Forward.X, 0.0);
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	const FRPGEnemyAttack Blow = MakeMoveAttack(TEXT("Gallows"), 1.f, 500.f);
	// Never the one above the player: they have to move, but not far.
	const int32 Gap = bRow ? CurrentMove->Repeat / 2 + (FMath::RandBool() ? 1 : -1) : INDEX_NONE;
	const bool bFromLeft = FMath::RandBool();
	for (int32 Index = 0; Index < CurrentMove->Repeat; ++Index)
	{
		if (Index == Gap)
		{
			continue;
		}
		const float Aside = (Index - (CurrentMove->Repeat - 1) * 0.5f) * CurrentMove->Size * RPGBossTuning::GallowsGap;
		const int32 Order = bFromLeft ? Index : CurrentMove->Repeat - 1 - Index;
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Gallows, Blow, Middle - Forward * RPGBossTuning::GallowsLength * 0.55f + Across * Aside,
			Forward, RPGBossTuning::GallowsLength, CurrentMove->Size, CurrentMove->Delay + RPGBossTuning::GallowsRipple * Order, Contact));
	}
	if (Step + 1 < StepCount)
	{
		Visual->PlayAction(TEXT("Cast"), CurrentMove->Interval);
	}
}

// --- Leap ------------------------------------------------------------------------------------------------------------

FVector ARPGBossCharacter::FindLanding(const FVector& Wanted) const
{
	const float BodyRadius = GetBodyRadius();
	const FVector Start = GetGroundLocation();
	FVector Goal(Wanted.X, Wanted.Y, Home.Z);
	if (Arena.bIsValid)
	{
		const FBox2D Inside = Arena.ExpandBy(-FMath::Min<double>(BodyRadius + 20.0, Arena.GetExtent().GetMin() * 0.5));
		const FVector2D Kept = Inside.GetClosestPointTo(FVector2D(Goal));
		Goal = FVector(Kept, Home.Z);
	}
	// Shorter and shorter until there is room, in the worst case straight up.
	const float ProbeRadius = BodyRadius * 0.7f;
	for (int32 Attempt = 0; Attempt < 8; ++Attempt)
	{
		const FVector Point = FMath::Lerp(Goal, Start, Attempt / 8.f);
		const FVector Probe = Point + FVector(0.f, 0.f, ProbeRadius + 12.f);
		FHitResult Hit;
		if (!RPGEnemyCombat::SweepObstacles(this, Probe, Probe + FVector(0.f, 0.f, 10.f), ProbeRadius, Hit))
		{
			return Point;
		}
	}
	return Start;
}

void ARPGBossCharacter::PlaceLeap()
{
	bLeapMarked = true;
	LeapTo = FindLanding(Target.Pawn ? Target.Pawn->GetActorLocation() : GetActorLocation());
	const FVector Way = (LeapTo - GetActorLocation()).GetSafeNormal2D();
	if (!Way.IsNearlyZero())
	{
		AttackDirection = Way;
	}
	// It strikes on its own, at the moment of the landing.
	const float Warning = WindupDuration - StateTime + CurrentMove->Interval;
	TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeMoveAttack(TEXT("Leap"), 1.f, 800.f), LeapTo - AttackDirection, LeapTo,
		CurrentMove->Size, Warning, MakeShared<bool>(false)));
}

void ARPGBossCharacter::BeginLeap()
{
	if (!bLeapMarked)
	{
		PlaceLeap();
	}
	bAirborne = true;
	LeapFrom = GetGroundLocation();
	// Over everybody's head. SetState gives the collision back.
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
}

void ARPGBossCharacter::TickLeap()
{
	const float Alpha = FMath::Clamp(StateTime / FMath::Max(0.1f, CurrentMove->Interval), 0.f, 1.f);
	FVector Location = FMath::Lerp(LeapFrom, LeapTo, Alpha);
	Location.Z = Home.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 4.f * RPGBossTuning::LeapHeight * Alpha * (1.f - Alpha);
	SetActorLocation(Location);
	if (Alpha < 1.f)
	{
		return;
	}

	EndLeap();
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		RPGFX::Slam(*Field, GetGroundLocation(), CurrentMove->Size * 0.8f, Row.Element);
	}
	if (CurrentMove->Speed > 0.f)
	{
		// From its middle, so that whoever got out of the circle in time still sees the ring coming.
		TrackEffect(ARPGEnemyHazard::SpawnShockwave(GetWorld(), MakeMoveAttack(TEXT("Shockwave"), 0.45f, 400.f), GetGroundLocation(),
			20.f, RPGBossTuning::RingMaxRadius * 0.6f, CurrentMove->Speed));
	}
	const int32 Remaining = ChargesLeft - 1;
	if (Remaining > 0)
	{
		BeginMove(*CurrentMove, CurrentMove->Delay);
		ChargesLeft = Remaining;
		return;
	}
	EndMove();
}

void ARPGBossCharacter::EndLeap()
{
	if (!bAirborne)
	{
		return;
	}
	bAirborne = false;
	FVector Location = GetActorLocation();
	Location.Z = Home.Z + GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.f;
	SetActorLocation(Location);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
}

// --- Eggs ------------------------------------------------------------------------------------------------------------

void ARPGBossCharacter::StepEggs()
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	if (!Spawner)
	{
		return;
	}
	const float StartAngle = FMath::FRandRange(0.f, 360.f);
	for (int32 Index = 0; Index < CurrentMove->Count; ++Index)
	{
		const FVector Direction = FRotator(0.f, StartAngle + 360.f * Index / CurrentMove->Count, 0.f).Vector();
		const FVector Ground = FindLanding(GetGroundLocation() + Direction * (GetBodyRadius() + CurrentMove->Size * FMath::FRandRange(0.5f, 1.f)));
		// No room there: better one egg less than one inside of its mother.
		if (FVector::Dist2D(Ground, GetActorLocation()) < GetBodyRadius() + 45.f)
		{
			continue;
		}
		ARPGEnemyCharacter* Shell = Cast<ARPGEnemyCharacter>(Spawner->SpawnEnemy(Profile->EggId, FTransform(Direction.Rotation(), Ground)));
		if (!Shell)
		{
			continue;
		}
		Minions.Add(Shell);
		FEgg& Egg = Eggs.AddDefaulted_GetRef();
		Egg.Shell = Shell;
		Egg.Ground = Ground;
		// One after the other, so that there is always a next one to run to.
		Egg.HatchAt = Clock + CurrentMove->Delay + 1.2f * Index;
		Egg.Brood = CurrentMove->Repeat;
		ARPGFXField* Field = ARPGFXField::Get(this);
		if (Field && Field->HasArt())
		{
			RPGFX::Crash(*Field, Ground, 70.f, Row.Element);
		}
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGEnemies", "EggsLaid", "Her eggs are stirring. Break them before they open."));
	}
}

void ARPGBossCharacter::TickEggs()
{
	for (int32 Index = Eggs.Num() - 1; Index >= 0; --Index)
	{
		FEgg& Egg = Eggs[Index];
		ARPGEnemyCharacter* Shell = Egg.Shell.Get();
		if (!Shell || !Shell->IsEnemyAlive())
		{
			Eggs.RemoveAtSwap(Index);
			continue;
		}
		if (!Egg.bStirs && Clock >= Egg.HatchAt - RPGBossTuning::EggStir)
		{
			Egg.bStirs = true;
			Shell->Stir(RPGBossTuning::EggStir);
		}
		if (Clock >= Egg.HatchAt)
		{
			const FVector Ground = Egg.Ground;
			const int32 Brood = Egg.Brood;
			Eggs.RemoveAtSwap(Index);
			// Nobody killed it, so nobody is rewarded.
			URPGEventSubsystem::PlayCue(Shell, TEXT("BroodEggDeath"));
			Shell->Destroy();
			for (int32 Young = 0; Young < Brood; ++Young)
			{
				Hatch(Ground + FRotator(0.f, 360.f * Young / FMath::Max(1, Brood), 0.f).Vector() * 30.f);
			}
			ARPGFXField* Field = ARPGFXField::Get(this);
			if (Field && Field->HasArt())
			{
				RPGFX::Crash(*Field, Ground, 90.f, Row.Element);
			}
		}
	}
}

void ARPGBossCharacter::Hatch(const FVector& Ground)
{
	URPGEnemySpawnSubsystem* Spawner = GetWorld()->GetSubsystem<URPGEnemySpawnSubsystem>();
	const FTransform SpawnTransform(GetTargetDirection().Rotation(), Ground);
	if (ARPGEnemyCharacter* Young = Spawner ? Cast<ARPGEnemyCharacter>(Spawner->SpawnEnemy(Profile->MinionId, SpawnTransform)) : nullptr)
	{
		Minions.Add(Young);
		Young->Alert();
	}
}

void ARPGBossCharacter::ShowSacs(int32 UpTo, bool bBurst)
{
	if (Profile->Sacs <= 0)
	{
		return;
	}
	ARPGFXField* Field = ARPGFXField::Get(this);
	TInlineComponentArray<USkeletalMeshComponent*> Bodies(this);
	for (USkeletalMeshComponent* Body : Bodies)
	{
		for (int32 Index = 1; Index <= UpTo; ++Index)
		{
			const FName Bone(*FString::Printf(TEXT("sac_%d"), Index));
			if (Body->GetBoneIndex(Bone) == INDEX_NONE || Body->IsBoneHiddenByName(Bone) == bBurst)
			{
				continue;
			}
			if (!bBurst)
			{
				Body->UnHideBoneByName(Bone);
				continue;
			}
			const FVector Wound = Body->GetBoneLocation(Bone);
			// The torn skin underneath is part of the model.
			Body->HideBoneByName(Bone, PBO_None);
			if (Field && Field->HasArt())
			{
				RPGFX::Sparks(*Field, Wound, FVector::UpVector, 65.f, 16, 900.f, FRPGFXLook(Row.Element));
				RPGFX::Smoke(*Field, Wound, 70.f, 4, ERPGFXRamp::Blood, 0.8f);
				RPGFX::Debris(*Field, Wound, 8, 700.f, 20.f, ERPGFXRamp::Blood);
			}
		}
	}
}

// --- Bookkeeping -----------------------------------------------------------------------------------------------------

FRPGEnemyAttack ARPGBossCharacter::MakeMoveAttack(const TCHAR* AttackName, float Scale, float Knockback) const
{
	return MakeAttack(AttackName, CurrentMove->Damage * Scale, Knockback);
}

void ARPGBossCharacter::TrackEffect(AActor* Effect)
{
	if (Effect)
	{
		Effects.RemoveAllSwap([](const TWeakObjectPtr<AActor>& Entry) { return !Entry.IsValid(); });
		Effects.Add(Effect);
	}
}

void ARPGBossCharacter::ClearEffects()
{
	for (const TWeakObjectPtr<AActor>& Effect : Effects)
	{
		if (AActor* Actor = Effect.Get())
		{
			Actor->Destroy();
		}
	}
	Effects.Reset();
}

int32 ARPGBossCharacter::CountMinions() const
{
	int32 Alive = 0;
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Minion : Minions)
	{
		if (Minion.IsValid() && Minion->IsEnemyAlive())
		{
			++Alive;
		}
	}
	return Alive;
}
