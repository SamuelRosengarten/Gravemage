#include "Enemies/RPGBossCharacter.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGEnemyProjectile.h"
#include "Enemies/RPGEnemySpawnSubsystem.h"
#include "Enemies/RPGEnemyTelegraphComponent.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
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
	Thorns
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
	/** Warning time of each circle for Hazards, Eruptions, RootLines and Bombs. */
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
	/** Sleeps until someone comes, tears itself out of the ground, and falls like a tree when it dies. */
	bool bTree = false;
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
	/** Half the width of the thorns in an area without floors. */
	constexpr float OpenArenaRadius = 1000.f;
	const FLinearColor RageFlash(5.f, 0.1f, 0.05f);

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
	if (Profile->bTree)
	{
		AwakeAt = Clock + RPGBossTuning::WakeSeconds;
		NextAttackTime = AwakeAt + 0.4f;
		Visual->PlayAction(TEXT("Wake"), RPGBossTuning::WakeSeconds);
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
	ClearEffects();
	NextMinionDeath = Clock + 0.5f;
	SetLifeSpan(RPGBossTuning::CorpseSeconds);
	SetFightActive(false);
}

bool ARPGBossCharacter::TickRest(float DeltaSeconds)
{
	if (!Profile->bTree)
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
	return Profile && Profile->bTree ? RPGBossTuning::TreeFallSeconds : Super::GetDeathSeconds();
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
	if (State == ERPGEnemyState::Windup && CurrentMove->Pattern == ERPGBossPattern::Sweep)
	{
		// The arm never comes down, so its marks must not strike.
		ClearEffects();
	}
	if (Phase == 3)
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnNotification.Broadcast(FText::Format(NSLOCTEXT("RPGEnemies", "BossEnraged", "{0} is enraged!"), FText::FromString(Row.DisplayName)));
		}
	}
	BeginMove(RPGBossTuning::PhaseRoar, RPGBossTuning::PhaseRoar.Windup);
	return true;
}

void ARPGBossCharacter::TickFight(float DeltaSeconds)
{
	WatchPlayerLeaving();
	if (UpdatePhase())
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

	const bool bSweep = Move.Pattern == ERPGBossPattern::Sweep;
	const bool bBodyAttack = bSweep || Move.Pattern == ERPGBossPattern::Slam || Move.Pattern == ERPGBossPattern::Charge;
	Visual->PlayAction(bBodyAttack ? TEXT("Attack") : TEXT("Cast"), WindupDuration / URPGVisualComponent::BlowFraction);
	PlaceMoveTelegraph();
	if (bSweep)
	{
		PlaceSweep();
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
	// The marks of a sweep already lie on the ground.
	if (Alpha < RPGBossTuning::AimLock && CurrentMove->Pattern != ERPGBossPattern::Sweep)
	{
		AttackDirection = GetTargetDirection();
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
	case ERPGBossPattern::Radial:
	case ERPGBossPattern::Volley:
	case ERPGBossPattern::RootLines:
		StepCount = CurrentMove->Repeat;
		break;
	case ERPGBossPattern::Summon:
	case ERPGBossPattern::Sweep:
	case ERPGBossPattern::Thorns:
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
		if (CurrentMove->Pattern == ERPGBossPattern::Sweep && Remaining > 0)
		{
			BeginMove(*CurrentMove, CurrentMove->Delay);
			ChargesLeft = Remaining;
			return;
		}
		EndMove();
		return;
	}

	TurnTowards(GetTargetDirection(), DeltaSeconds, 240.f);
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
