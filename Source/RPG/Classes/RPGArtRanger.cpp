#include "Classes/RPGArtRanger.h"

#include "Classes/RPGArtKit.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Forge/RPGForgeComponent.h"
#include "Magic/RPGMeleeCombat.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellProjectile.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGRangerTuning
{
	/** Shorter than this is a tap. */
	constexpr float Tap = 0.24f;
	constexpr float AimRange = 1900.f;
	constexpr float ShotSpeed = 4800.f;
	constexpr float ShotRadius = 30.f;
	constexpr float ShotPush = 520.f;
	/** Arrows need room, see BowRoom in RPGWandBeltComponent.cpp. */
	constexpr double Room = 230.0;
	constexpr float TooClose = 0.55f;
	constexpr float LeastFocus = 0.15f;
	/** How far over the body the weak spot wanders, and how fast, in radians per second. */
	constexpr double SpotWay = 0.72;
	constexpr double SpotRate = 2.1;
	constexpr float HawkFrom = 420.f;
}

void URPGArtRanger::End()
{
	StopAiming();
	HawkDives = 0;
	for (ARPGDashTrap* Trap : Traps)
	{
		if (IsValid(Trap))
		{
			Trap->Destroy();
		}
	}
	Traps.Reset();
}

void URPGArtRanger::BeginPath(FName PathId)
{
	End();
}

void URPGArtRanger::OnRest()
{
	End();
}

void URPGArtRanger::StopAiming()
{
	PressedAt = -1.0;
	Focus = 0.f;
	HideSpot();
	Quarry = nullptr;
	if (bAims)
	{
		bAims = false;
		if (ARPGMageCharacter* Player = GetPlayer())
		{
			Player->SetMoveScale(1.f);
		}
	}
}

void URPGArtRanger::OnRoll()
{
	StopAiming();
	FreeUntil = RPGArtKit::Now(GetPlayer()) + Number(TEXT("RollWalk"), 0.f);
}

void URPGArtRanger::OnHurt(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam == ERPGTeam::Enemy && bAims)
	{
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: a wound spoils the aim"));
		StopAiming();
		RefusedAt = GetWorld()->GetRealTimeSeconds();
	}
}

// --- The key ---------------------------------------------------------------------------------------------------------

bool URPGArtRanger::Press()
{
	if (GetPlayer()->IsHindered())
	{
		return false;
	}
	PressedAt = RPGArtKit::Now(GetPlayer());
	return true;
}

void URPGArtRanger::Release(float Held)
{
	// A roll or a wound has already ended it.
	const bool bMeant = PressedAt >= 0.0;
	if (bMeant && bAims)
	{
		Shoot();
	}
	else if (bMeant && Held < RPGRangerTuning::Tap && GetPlayer()->GetHealth()->IsAlive() && !LayTrap())
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
	}
	StopAiming();
}

void URPGArtRanger::Tick(float DeltaTime)
{
	using namespace RPGRangerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	if (!Player->GetHealth()->IsAlive() || (bAims && Player->IsHindered()))
	{
		StopAiming();
		HawkDives = 0;
		return;
	}
	TickHawk();
	const double Now = RPGArtKit::Now(Player);
	if (PressedAt < 0.0 || Now - PressedAt < Tap)
	{
		return;
	}
	if (!bAims)
	{
		bAims = true;
		URPGEventSubsystem::PlayCue(Player, TEXT("RangerDraw"));
	}
	Player->FaceAim(0.2f);
	Player->SetMoveScale(Now < FreeUntil ? 1.f : Number(TEXT("FocusWalk"), 0.3f));
	if (!Player->IsStriking())
	{
		if (Focus < 1.f)
		{
			Focus = FMath::Min(1.f, Focus + DeltaTime / FMath::Max(0.2f, Number(TEXT("FocusSeconds"), 1.35f)));
		}
		if (!Player->GetStats()->TrySpendMana(Number(TEXT("FocusEnergy"), 20.f) * DeltaTime))
		{
			// The arm gives way.
			Shoot();
			StopAiming();
			return;
		}
	}
	AActor* Aimed = RPGMeleeCombat::FindAimed(*Player, AimRange);
	if (Aimed != Quarry.Get())
	{
		HideSpot();
		Quarry = Aimed;
	}
	TickSpot();
}

// --- The weak spot ---------------------------------------------------------------------------------------------------

FVector URPGArtRanger::GetSpot(const AActor& Prey) const
{
	using namespace RPGRangerTuning;
	const FVector There = Prey.GetActorLocation();
	const FVector Way = (There - GetPlayer()->GetActorLocation()).GetSafeNormal2D();
	const double Aside = FMath::Sin(RPGArtKit::Now(GetPlayer()) * SpotRate + Prey.GetUniqueID() % 7) * Prey.GetSimpleCollisionRadius() * SpotWay;
	// On the side that looks at the player, or the body would hide it.
	return There + FVector(-Way.Y, Way.X, 0.0) * Aside - Way * Prey.GetSimpleCollisionRadius() * 0.6;
}

void URPGArtRanger::TickSpot()
{
	const AActor* Prey = Quarry.Get();
	ARPGFXField* Field = RPGArtKit::GetField(GetPlayer());
	if (!Prey || !Field)
	{
		return;
	}
	const FVector Spot = GetSpot(*Prey) + FVector(0.0, 0.0, 25.0);
	FRPGFXSprite* Sign = Field->Find(SpotSign);
	if (!Sign)
	{
		FRPGFXSprite Fresh;
		Fresh.Sheet = ERPGFXSheet::Sparkle;
		Fresh.SetRamps(ERPGFXRamp::Gold, ERPGFXRamp::White);
		Fresh.SetFrames(0, 4, 12.f);
		Fresh.Location = Spot;
		Fresh.Lifetime = 0.f;
		Fresh.FadeIn = 0.08f;
		Fresh.Glow = 2.f;
		Fresh.Pull = 90.f;
		Fresh.Importance = ERPGFXImportance::Key;
		SpotSign = Field->Spawn(Fresh);
		Sign = Field->Find(SpotSign);
	}
	if (Sign)
	{
		Sign->Location = Spot;
		// It closes in as the arm is drawn.
		Sign->SetSize(FMath::Lerp(84.f, 40.f, Focus));
	}
}

void URPGArtRanger::HideSpot()
{
	if (SpotSign.Index == INDEX_NONE)
	{
		return;
	}
	if (ARPGFXField* Field = RPGArtKit::GetField(GetPlayer()))
	{
		Field->Release(SpotSign, 0.1f);
	}
	SpotSign = FRPGFXHandle();
}

void URPGArtRanger::Shoot()
{
	using namespace RPGRangerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (Focus < LeastFocus || !Player->GetStats()->TrySpendStamina(Number(TEXT("FocusStamina"), 18.f), true))
	{
		RefusedAt = GetWorld()->GetRealTimeSeconds();
		return;
	}
	const FVector Me = Player->GetActorLocation();
	const FVector Way = Player->GetAimDirection();
	// The last part of the draw is worth the most.
	const float Strikes = FMath::Lerp(Number(TEXT("FocusLeast"), 0.7f), Number(TEXT("FocusMost"), 2.5f), Focus * Focus);
	FRPGSpellCast Shot = RPGArtKit::MakeBlow(*Player, ERPGElement::Physical, Strikes, ShotPush, Focus >= 0.95f ? ERPGBlowWeight::Finisher : ERPGBlowWeight::Heavy);
	Shot.Row.Family = ERPGWeaponFamily::Bow;
	Shot.Row.Shape = ERPGSpellShape::Projectile;
	Shot.Row.Body = ERPGSpellBody::Arrow;
	Shot.Row.Range = AimRange + 300.f;
	Shot.Row.Radius = ShotRadius;
	Shot.Row.Speed = ShotSpeed;
	Shot.Row.Pierces = FMath::RoundToInt32(Number(TEXT("Pierces"), 0.f));
	Shot.Row.Twist = Number(TEXT("CaughtShot"), 0.f) > 0.f ? ERPGSpellTwist::ThermalShock : ERPGSpellTwist::None;
	Shot.Death = ERPGBlowDeath::Head;

	bool bSpot = false;
	if (AActor* Prey = Quarry.Get(); RPGSpellCombat::IsTarget(Prey))
	{
		const FVector ToSpot = (GetSpot(*Prey) - Me) * FVector(1.0, 1.0, 0.0);
		const double Beside = FMath::Abs(ToSpot.X * Way.Y - ToSpot.Y * Way.X);
		// Somebody in front of the prey catches the arrow, and then it was nobody's weak spot.
		const RPGSpellCombat::FTargets OnWay = RPGSpellCombat::FindTargetsOnLine(GetWorld(), Me, Me + Way * (ToSpot.Size2D() + 60.0), ShotRadius);
		const bool bFree = OnWay.IsEmpty() || OnWay[0].Get() == Prey;
		bSpot = bFree && FVector::DotProduct(ToSpot, Way) > 0.0 && Beside <= Number(TEXT("SpotWidth"), 17.f);
		if (bSpot)
		{
			Shot.CritChance = 1.f;
			Shot.PostureScale *= Number(TEXT("SpotPosture"), 2.5f);
			if (const int32 Dives = FMath::RoundToInt32(Number(TEXT("HawkDives"), 0.f)); Dives > 0)
			{
				HawkPrey = Prey;
				HawkDives = Dives;
				NextDive = RPGArtKit::Now(Player) + 0.6;
			}
		}
		Shot.SpellPower *= FVector::Dist2D(Me, Prey->GetActorLocation()) < Room ? TooClose : 1.f;
	}
	Player->GetVisual()->PlayBlow(TEXT("Finisher"), TEXT("Attack"), 0.5f, 0.05f);
	Player->Commit(0.f, 0.32f, 0.2f);
	URPGEventSubsystem::PlayCue(Player, TEXT("BowHeavyShot"));
	ARPGSpellProjectile::Launch(GetWorld(), Shot, Me + FVector(0.0, 0.0, 10.0), Way);
	if (ARPGFXField* Field = RPGArtKit::GetField(Player))
	{
		RPGFX::Release(*Field, Me + Way * 50.0, Way, FRPGFXLook(ERPGElement::Physical), 0.8f + Focus);
		Field->Shake(0.15f + 0.25f * Focus);
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: an aimed shot of %.1f strikes%s"), Strikes, bSpot ? TEXT(" into the weak spot") : TEXT(""));
}

void URPGArtRanger::TickHawk()
{
	using namespace RPGRangerTuning;
	ARPGMageCharacter* Player = GetPlayer();
	if (HawkDives <= 0 || RPGArtKit::Now(Player) < NextDive)
	{
		return;
	}
	AActor* Prey = HawkPrey.Get();
	if (!RPGSpellCombat::IsTarget(Prey))
	{
		// It looks for somebody else close to where it was.
		Prey = RPGSpellCombat::FindNearest(GetWorld(), Player->GetActorLocation(), 900.f, {});
		HawkPrey = Prey;
	}
	if (!Prey)
	{
		HawkDives = 0;
		return;
	}
	--HawkDives;
	NextDive = RPGArtKit::Now(Player) + Number(TEXT("HawkEvery"), 0.9f);
	const FVector There = Prey->GetActorLocation();
	const FVector Way = FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector();
	FRPGSpellCast Dive = RPGArtKit::MakeBlow(*Player, ERPGElement::Physical, Number(TEXT("HawkStrikes"), 0.38f), 120.f, ERPGBlowWeight::Light);
	Dive.Kind = ERPGBlowKind::Stab;
	Dive.Row.Infusions = { ERPGElement::Physical };
	URPGEventSubsystem::PlayCueAt(Player, TEXT("HawkDive"), There);
	RPGMeleeFX::Streak(GetWorld(), There - Way * 260.0 + FVector(0.0, 0.0, HawkFrom), There, 26.f, FRPGFXLook(ERPGElement::Void));
	RPGMeleeFX::Streak(GetWorld(), There, There + Way * 200.0 + FVector(0.0, 0.0, HawkFrom * 0.6f), 18.f, FRPGFXLook(ERPGElement::Void));
	RPGSpellCombat::Hit(Dive, Prey, There + FVector(0.0, 0.0, 40.0), Way * 120.0);
}

// --- Traps -----------------------------------------------------------------------------------------------------------

int32 URPGArtRanger::CountTraps() const
{
	int32 Count = 0;
	for (const ARPGDashTrap* Trap : Traps)
	{
		Count += IsValid(Trap) && Trap->IsWaiting() ? 1 : 0;
	}
	return Count;
}

bool URPGArtRanger::LayTrap()
{
	ARPGMageCharacter* Player = GetPlayer();
	const int32 Most = FMath::Clamp(FMath::RoundToInt32(Number(TEXT("Traps"), 3.f)), 1, 5);
	while (Traps.Num() < Most)
	{
		FActorSpawnParameters Parameters;
		Parameters.Owner = Player;
		Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ARPGDashTrap* Trap = GetWorld()->SpawnActor<ARPGDashTrap>(ARPGDashTrap::StaticClass(), FTransform::Identity, Parameters);
		if (!Trap)
		{
			return false;
		}
		Trap->LoadModel();
		Traps.Add(Trap);
	}
	if (!RPGArtKit::Pay(*Player, Number(TEXT("TrapEnergy"), 34.f)))
	{
		return false;
	}
	// One that lies nowhere, or the oldest.
	ARPGDashTrap* Chosen = nullptr;
	for (ARPGDashTrap* Trap : Traps)
	{
		if (!Trap->IsWaiting())
		{
			Chosen = Trap;
			break;
		}
		Chosen = !Chosen || Trap->GetAge() > Chosen->GetAge() ? Trap : Chosen;
	}
	FRPGSpellCast Bite = RPGArtKit::MakeBlow(*Player, ERPGElement::Physical, Number(TEXT("TrapStrikes"), 1.1f), 0.f, ERPGBlowWeight::Heavy);
	Bite.Kind = ERPGBlowKind::Stab;
	if (Number(TEXT("TrapBleeds"), 0.f) > 0.f)
	{
		Bite.Row.Infusions = { ERPGElement::Physical };
	}
	const FVector Ground = RPGArtKit::GetGround(*Player);
	Chosen->Open(Ground, Bite);
	Chosen->SetActorRotation(RPGTerrain::LayFlat(Player, Ground, FMath::FRandRange(0.0, 360.0)));
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: a trap is laid, %d of %d wait"), CountTraps(), Most);
	return true;
}

// --- For others ------------------------------------------------------------------------------------------------------

void URPGArtRanger::Describe(FRPGArtView& View) const
{
	View.Gathered = CountTraps();
	View.Most = FMath::Clamp(FMath::RoundToInt32(Number(TEXT("Traps"), 3.f)), 1, 5);
	View.Cost = Number(TEXT("TrapEnergy"), 34.f);
	View.Charge = bAims ? Focus : -1.f;
	View.bPrimed = bAims && Focus >= 1.f;
	View.RefusedAt = FMath::Max(View.RefusedAt, RefusedAt);
}

float URPGArtRanger::WantsKey(const AActor& Prey) const
{
	const ARPGMageCharacter* Player = GetPlayer();
	const double Distance = FVector::Dist2D(Player->GetActorLocation(), Prey.GetActorLocation());
	const float Energy = Player->GetStats()->GetMana();
	if (Distance < 380.0)
	{
		return CountTraps() < 2 && Energy > Number(TEXT("TrapEnergy"), 34.f) ? 0.1f : -1.f;
	}
	return Distance > 560.0 && Energy > 45.f ? Number(TEXT("FocusSeconds"), 1.35f) + 0.35f : -1.f;
}
