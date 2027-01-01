#include "Enemies/RPGWandererCharacter.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGBellringer.h"
#include "Enemies/RPGChoir.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Enemies/RPGHuntsman.h"
#include "Enemies/RPGLamplighter.h"
#include "Enemies/RPGNewlywed.h"
#include "Enemies/RPGTaxCollector.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

namespace RPGWanderers
{
	/** Of a dazed one. */
	constexpr float DazedDamage = 1.4f;
	/** Share of its health that it gets back when the player has run away. */
	constexpr float Recovery = 0.3f;
	/** Blows push at least this hard, unlike burning, bleeding and poison. */
	constexpr double BlowKnockback = 50.0;

	constexpr float QuarrelWindup = 0.85f;
	constexpr float QuarrelReach = 90.f;
	constexpr float QuarrelRadius = 120.f;
	/** Of the rival's health. Two that nobody helps need about a minute for each other. */
	constexpr float QuarrelBlow = 0.045f;
	constexpr float QuarrelOnPlayer = 0.7f;
	/** They do not kill each other before the player has taken part. */
	constexpr float QuarrelLeaves = 0.35f;
	constexpr float BowSeconds = 2.4f;

	const FLinearColor Gold(1.f, 0.72f, 0.18f);
	const FLinearColor GoldFlash(3.2f, 2.3f, 0.7f);

	ARPGFXField* GetField(const UObject* WorldContext)
	{
		ARPGFXField* Field = ARPGFXField::Get(WorldContext);
		return Field && Field->HasArt() ? Field : nullptr;
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs TrickCommand(TEXT("rpg.Trick"), TEXT("The next golden sign of every Wanderer is answered with a light blow of the player"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			for (TActorIterator<ARPGWandererCharacter> It(World); It; ++It)
			{
				It->AnswerNextSign();
			}
		}));
#endif
}

UClass* ARPGWandererCharacter::FindClass(FName EnemyId)
{
	static const TMap<FName, UClass*> Classes =
	{
		{ TEXT("Bellringer"), ARPGBellringer::StaticClass() },
		{ TEXT("TaxCollector"), ARPGTaxCollector::StaticClass() },
		{ TEXT("Newlyweds"), ARPGNewlywed::StaticClass() },
		{ TEXT("NewlywedGroom"), ARPGNewlywed::StaticClass() },
		{ TEXT("Lamplighter"), ARPGLamplighter::StaticClass() },
		{ TEXT("Choir"), ARPGChoir::StaticClass() },
		{ TEXT("Huntsman"), ARPGHuntsman::StaticClass() },
		{ TEXT("HuntHound"), ARPGHuntHound::StaticClass() },
	};
	return Classes.FindRef(EnemyId);
}

bool ARPGWandererCharacter::CanQuarrel(FName EnemyId)
{
	const UClass* Class = FindClass(EnemyId);
	return Class && Class->IsChildOf<ARPGWandererCharacter>() && Class != ARPGNewlywed::StaticClass() && Class != ARPGHuntsman::StaticClass();
}

void ARPGWandererCharacter::BeginPlay()
{
	Super::BeginPlay();
	Health->OnFilterDamage.AddUObject(this, &ARPGWandererCharacter::FilterDamage);
}

void ARPGWandererCharacter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	ClearEffects();
	Super::EndPlay(EndPlayReason);
}

void ARPGWandererCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (State == ERPGEnemyState::Staggered && Clock >= NextStars)
	{
		NextStars = Clock + 0.16f;
		if (ARPGFXField* Field = RPGWanderers::GetField(this))
		{
			RPGFX::Glitter(*Field, GetHeadPlace() + FVector(0.f, 0.f, 20.f), FVector(38.f, 38.f, 10.f), 3, FRPGFXLook::FromColor(RPGWanderers::Gold), 0.5f);
		}
	}
	if (bAnswers && GetSign() == ERPGWandererSign::Strike && Target.IsValidTarget())
	{
		bAnswers = false;
		FRPGDamageInfo Info;
		Info.Amount = 1.f;
		Info.SourceTeam = ERPGTeam::Player;
		Info.SourceId = TEXT("Console");
		Info.HitLocation = GetActorLocation();
		Info.Knockback = GetTargetDirection() * -300.f;
		Info.Instigator = Target.Pawn;
		Health->ApplyDamage(Info);
	}
}

// --- Course ----------------------------------------------------------------------------------------------------------

bool ARPGWandererCharacter::ShouldKeepFighting() const
{
	return bQuarrels || bBowing || Super::ShouldKeepFighting();
}

void ARPGWandererCharacter::OnFightEnded()
{
	Super::OnFightEnded();
	Move = NoMove;
	ClearEffects();
}

void ARPGWandererCharacter::OnKilled()
{
	Super::OnKilled();
	ClearEffects();
}

void ARPGWandererCharacter::TickCorpse(float DeltaSeconds)
{
	// The gore hides whoever it tears apart.
	SetActorHiddenInGame(false);
}

void ARPGWandererCharacter::RecoverHealth()
{
	Health->Heal(Row.MaxHealth * RPGWanderers::Recovery);
}

void ARPGWandererCharacter::TickFight(float DeltaSeconds)
{
	if (bBowing)
	{
		TickFarewell();
		return;
	}
	if (bQuarrels)
	{
		TickQuarrel(DeltaSeconds);
		return;
	}
	switch (State)
	{
	case ERPGEnemyState::Chase:
		TickStalk(DeltaSeconds);
		break;

	case ERPGEnemyState::Windup:
		TickWarning(DeltaSeconds);
		// It may have ended early.
		if (State == ERPGEnemyState::Windup && StateTime >= WindupSeconds)
		{
			SetState(ERPGEnemyState::Attack);
			if (bBlow)
			{
				CallOut(TEXT("Attack"));
			}
			PerformMove();
		}
		break;

	case ERPGEnemyState::Attack:
		TickMove(DeltaSeconds);
		break;

	case ERPGEnemyState::Recover:
		if (StateTime >= RecoverSeconds)
		{
			SetState(ERPGEnemyState::Chase);
		}
		break;

	default:
		break;
	}
}

void ARPGWandererCharacter::BeginMove(int32 InMove, const TCHAR* Clip, float Seconds)
{
	SetState(ERPGEnemyState::Windup);
	GetCharacterMovement()->StopMovementImmediately();
	Move = InMove;
	WindupSeconds = Seconds;
	AimShare = 0.5f;
	AttackDirection = GetTargetDirection();
	bBlow = Clip != nullptr;
	if (Clip)
	{
		CallOut(TEXT("Windup"));
		Visual->PlayAction(Clip, Seconds / URPGVisualComponent::BlowFraction);
	}
}

void ARPGWandererCharacter::CallOut(const TCHAR* Moment) const
{
	if (bCallsOut)
	{
		URPGEventSubsystem::PlayCue(this, FName(*(Row.Id.ToString() + Moment)));
	}
}

void ARPGWandererCharacter::TickWarning(float DeltaSeconds)
{
	if (GetWindupShare() < AimShare)
	{
		AttackDirection = GetTargetDirection();
	}
	TurnTowards(AttackDirection, DeltaSeconds, 600.f);
}

void ARPGWandererCharacter::EndMove(float InRecoverSeconds, float PauseSeconds)
{
	Move = NoMove;
	RecoverSeconds = InRecoverSeconds;
	NextAttackTime = Clock + InRecoverSeconds + PauseSeconds;
	SetState(ERPGEnemyState::Recover);
}

void ARPGWandererCharacter::Daze(float Seconds)
{
	Move = NoMove;
	ClearEffects();
	GetCharacterMovement()->StopMovementImmediately();
	Stagger(Seconds);
	Visual->PlayAction(TEXT("Wake"), Seconds);
}

// --- Blows that it takes ---------------------------------------------------------------------------------------------

void ARPGWandererCharacter::FilterDamage(const FRPGDamageInfo& Info, float& Amount)
{
	if (bQuarrels && Info.SourceTeam != ERPGTeam::Player && PlayerWounds <= 0.f && !(Rival.IsValid() && Rival->PlayerWounds > 0.f))
	{
		Amount = FMath::Min(Amount, Health->GetHealth() - Row.MaxHealth * RPGWanderers::QuarrelLeaves);
	}
	else if (State == ERPGEnemyState::Staggered)
	{
		Amount *= RPGWanderers::DazedDamage;
	}
}

void ARPGWandererCharacter::ReactToHit(const FRPGDamageInfo& Info, float Applied)
{
	if (Info.SourceTeam != ERPGTeam::Player)
	{
		return;
	}
	PlayerWounds += bQuarrels ? Applied : 0.f;
	// A companion strikes whenever it likes. The moment belongs to the player.
	if (!bQuarrels && !bBowing && Info.Knockback.Size2D() > RPGWanderers::BlowKnockback && Target.Pawn && Info.Instigator.Get() == Target.Pawn)
	{
		OnStruck(Info, Applied);
	}
}

// --- Helpers ---------------------------------------------------------------------------------------------------------

void ARPGWandererCharacter::WalkTo(const FVector& Goal, float SpeedFraction)
{
	Steer(GetPathDirection(Goal), static_cast<float>(FVector::Dist2D(Goal, GetActorLocation())), SpeedFraction);
}

bool ARPGWandererCharacter::FindRoom(float Angle, float Distance, FVector& OutPoint) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	constexpr int32 Tries = 12;
	for (int32 Try = 0; Try < Tries; ++Try)
	{
		const FVector Direction = FRotator(0.f, Angle + 360.f * Try / Tries, 0.f).Vector();
		const FVector Point = GetGroundLocation() + Direction * Distance;
		if (HasClearPath(Direction, Distance + 50.f) && (!Events || Events->HasFloor(Point)))
		{
			OutPoint = Point;
			return true;
		}
	}
	return false;
}

float ARPGWandererCharacter::MeasureGround(const UObject* WorldContext, const FVector& From, const FVector& Direction, float Most, float Radius)
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(WorldContext);
	constexpr float Step = 40.f;
	float Length = 0.f;
	while (Length < Most && (!Events || Events->HasFloor(From + Direction * (Length + Step + Radius))))
	{
		Length += Step;
	}
	return FMath::Min(Length, Most);
}

FVector ARPGWandererCharacter::GetHeadPlace() const
{
	static const FName Head(TEXT("head"));
	return RPGEnemyCombat::GetBonePlace(Visual, Head, GetActorLocation() + FVector(0.f, 0.f, GetHalfHeightFor(Row) * 0.8f));
}

void ARPGWandererCharacter::Shine(const FVector& Where, float Strength)
{
	const bool bNow = Strength >= 1.f;
	if (bNow)
	{
		Visual->Flash(RPGWanderers::GoldFlash, 0.06f);
	}
	ARPGFXField* Field = RPGWanderers::GetField(this);
	if (!Field)
	{
		return;
	}
	FRPGFXSprite Light;
	Light.Sheet = ERPGFXSheet::Glow;
	Light.SetRamps(ERPGFXRamp::Gold, ERPGFXRamp::Gold);
	Light.Location = Where;
	Light.SetSize(bNow ? 330.f : 60.f + 110.f * Strength);
	Light.Lifetime = 0.09f;
	Light.FadeOut = 0.05f;
	Light.Opacity = bNow ? 1.f : 0.25f + 0.3f * Strength;
	Light.Glow = bNow ? 2.f : 1.f;
	Light.Cover = 0.f;
	Light.Pull = 60.f;
	Light.Importance = ERPGFXImportance::Key;
	Field->Spawn(Light);
	if (bNow && Clock >= NextRing)
	{
		// Rings that close in on it, large enough to be seen from the edge of the screen.
		NextRing = Clock + 0.17f;
		FRPGFXSprite Ring;
		Ring.Sheet = ERPGFXSheet::Telegraph;
		Ring.SetFrames(static_cast<int32>(ERPGFXMark::Circle), 1);
		Ring.SetRamps(ERPGFXRamp::Gold, ERPGFXRamp::Gold);
		Ring.Location = FVector(Where.X, Where.Y, Home.Z + 4.0);
		Ring.SetSize(600.f, 150.f);
		Ring.ProgressStart = Ring.ProgressEnd = 0.02f;
		Ring.bFlat = true;
		Ring.Lifetime = 0.34f;
		Ring.FadeIn = 0.05f;
		Ring.Glow = 1.9f;
		Ring.Cover = 0.2f;
		Ring.Importance = ERPGFXImportance::Key;
		Field->Spawn(Ring);
	}
}

void ARPGWandererCharacter::Celebrate(const FVector& Where, float Radius) const
{
	if (const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnHitStop.Broadcast(0.09f);
	}
	if (ARPGFXField* Field = RPGWanderers::GetField(this))
	{
		const FRPGFXLook Look = FRPGFXLook::FromColor(RPGWanderers::Gold);
		const FVector Ground(Where.X, Where.Y, Home.Z);
		RPGFX::Shockwave(*Field, Ground, Radius, Look, 0.5f);
		RPGFX::Shockwave(*Field, Ground, Radius * 0.6f, Look, 0.5f, 0.12f);
		RPGFX::Sparks(*Field, Where, FVector::UpVector, 85.f, 26, 1000.f, Look);
		Field->FlashLight(Where, RPGWanderers::Gold, 90.f, 1100.f, 0.45f);
		Field->Shake(1.f);
	}
}

void ARPGWandererCharacter::TrackEffect(AActor* Effect)
{
	Effects.RemoveAllSwap([](const TWeakObjectPtr<AActor>& Entry) { return !Entry.IsValid(); });
	if (Effect)
	{
		Effects.Add(Effect);
	}
}

void ARPGWandererCharacter::ClearEffects()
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

// --- Quarrels --------------------------------------------------------------------------------------------------------

void ARPGWandererCharacter::StartQuarrel(ARPGWandererCharacter& InRival)
{
	Rival = &InRival;
	bQuarrels = true;
	PlayerWounds = 0.f;
	Move = NoMove;
	SetState(ERPGEnemyState::Chase);
	NextAttackTime = Clock + FMath::FRandRange(0.8f, 1.6f);
}

void ARPGWandererCharacter::TickQuarrel(float DeltaSeconds)
{
	using namespace RPGWanderers;

	const ARPGWandererCharacter* Other = Rival.Get();
	if (!Other || !Other->IsEnemyAlive())
	{
		// Whoever watches over the quarrel says how it ends.
		return;
	}
	const FVector Way = Other->GetActorLocation() - GetActorLocation();
	const FVector Direction = Way.GetSafeNormal2D();
	const float Gap = static_cast<float>(Way.Size2D()) - GetBodyRadius() - Other->GetBodyRadius();
	switch (State)
	{
	case ERPGEnemyState::Windup:
		TurnTowards(AttackDirection, DeltaSeconds, 600.f);
		if (StateTime >= WindupSeconds)
		{
			StrikeRival();
		}
		break;

	case ERPGEnemyState::Recover:
		if (StateTime >= RecoverSeconds)
		{
			SetState(ERPGEnemyState::Chase);
		}
		break;

	case ERPGEnemyState::Chase:
		TurnTowards(Direction, DeltaSeconds);
		if (Gap > QuarrelReach)
		{
			WalkTo(Other->GetActorLocation(), 1.f);
		}
		else if (Clock >= NextAttackTime)
		{
			BeginMove(NoMove, TEXT("Attack"), QuarrelWindup);
			AttackDirection = Direction;
			// Whoever stands between two who quarrel gets something as well.
			TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Quarrel"), QuarrelOnPlayer, 320.f), GetGroundLocation(),
				GetGroundLocation() + Direction * (GetBodyRadius() + QuarrelReach), QuarrelRadius, QuarrelWindup, MakeShared<bool>(false)));
		}
		else
		{
			// Around each other.
			Steer(FVector(-Direction.Y, Direction.X, 0.f), 200.f, 0.35f);
		}
		break;

	default:
		SetState(ERPGEnemyState::Chase);
		break;
	}
}

void ARPGWandererCharacter::StrikeRival()
{
	using namespace RPGWanderers;

	EndMove(0.45f, FMath::FRandRange(0.5f, 1.3f));
	ARPGWandererCharacter* Other = Rival.Get();
	const FVector Center = GetActorLocation() + AttackDirection * (GetBodyRadius() + QuarrelReach);
	if (Other && Other->IsEnemyAlive() && FVector::Dist2D(Center, Other->GetActorLocation()) < QuarrelRadius + Other->GetBodyRadius())
	{
		FRPGDamageInfo Info;
		Info.Amount = Other->Row.MaxHealth * QuarrelBlow * FMath::FRandRange(0.7f, 1.3f);
		// Of no team, or it would not hurt one of their own.
		Info.SourceTeam = ERPGTeam::Neutral;
		Info.SourceId = TEXT("Quarrel");
		Info.HitLocation = Other->GetActorLocation() - AttackDirection * Other->GetBodyRadius();
		Info.Knockback = AttackDirection * 300.f;
		Info.Instigator = this;
		Other->Health->ApplyDamage(Info);
	}
}

void ARPGWandererCharacter::EndQuarrel(bool bBows)
{
	bQuarrels = false;
	Rival.Reset();
	ClearEffects();
	if (!IsEnemyAlive())
	{
		return;
	}
	if (!bBows)
	{
		// As if it had met the player just now.
		SetState(ERPGEnemyState::Chase);
		NextAttackTime = Clock + 1.f;
		ForcedAggroUntil = Clock + 8.f;
		OnFightStarted();
		return;
	}
	bBowing = true;
	Health->SetInvulnerable(true);
	// Shots fly on, and companions put down their weapons.
	Health->Team = ERPGTeam::Neutral;
	SetState(ERPGEnemyState::Recover);
	GetCharacterMovement()->StopMovementImmediately();
	Visual->PlayAction(TEXT("Tear"), RPGWanderers::BowSeconds);
}

void ARPGWandererCharacter::TickFarewell()
{
	TurnTowards(GetTargetDirection(), GetWorld()->GetDeltaSeconds(), 400.f);
	if (StateTime < RPGWanderers::BowSeconds)
	{
		return;
	}
	if (ARPGFXField* Field = RPGWanderers::GetField(this))
	{
		RPGFX::Smoke(*Field, GetActorLocation(), 90.f, 9, ERPGFXRamp::Smoke, 0.85f);
	}
	Destroy();
}
