#include "Enemies/RPGLamplighter.h"

#include "Components/CapsuleComponent.h"
#include "Components/PostProcessComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

namespace RPGLamplighterTuning
{
	constexpr int32 LampCount = 3;
	/** From him to a lamp, the best distance first. The narrowest ways are 9 m wide. */
	constexpr float LampDistances[] = { 560.f, 430.f, 300.f };
	constexpr double LampSpacing = 320.0;
	constexpr float LampHeight = 176.f;
	constexpr float FlameHeight = 128.f;
	/** How close, and for how long, the player has to stand to light one. */
	constexpr double LightReach = 150.0;
	constexpr float LightSeconds = 0.65f;
	/** The light that burns him, and how far it reaches in the moment in which it catches. */
	constexpr float PoolRadius = 240.f;
	constexpr float FlareRadius = 420.f;
	constexpr float BurnEvery = 0.4f;
	constexpr float BurnShare = 0.008f;
	constexpr float FlareShare = 0.05f;
	constexpr float FlareDaze = 2.8f;

	constexpr float FirstMeal = 2.2f;
	constexpr float MealEvery = 4.5f;
	/** He stays outside of the warm light while he eats it. */
	constexpr double EatRange = 380.0;
	/** Who cannot get there swallows from where he stands. */
	constexpr float MealPatience = 6.f;
	constexpr float EatWindup = 2.4f;
	constexpr float Moment = 0.8f;
	constexpr float ChokeShare = 0.06f;
	constexpr float ChokeDaze = 4.2f;
	constexpr float MealHeals = 0.02f;

	constexpr int32 StrikesFromDark = 2;
	constexpr float DarkDamage = 0.35f;
	constexpr float FadeSeconds = 0.4f;
	constexpr float SeenAfter = 0.35f;
	constexpr float GoneSeconds = 0.75f;
	constexpr float BesideDistance = 215.f;

	constexpr float SnuffRange = 170.f;
	constexpr float SnuffRadius = 155.f;
	constexpr float SnuffWindup = 1.f;
	constexpr float PoleLength = 560.f;
	constexpr float PoleHalfWidth = 52.f;
	constexpr float PoleWindup = 1.1f;
	constexpr float BelchWindup = 1.6f;
	constexpr float BelchRadius = 330.f;
	constexpr float BelchReach = 950.f;
	constexpr float BelchSpeed = 600.f;
	constexpr float BelchRecover = 2.2f;

	const FLinearColor Shadow(0.07f, 0.13f, 0.20f);
	const FLinearColor GasLight(0.25f, 0.75f, 1.f);
	const FLinearColor FireLight(1.f, 0.48f, 0.16f);

	ARPGFXField* GetField(const UObject* WorldContext)
	{
		ARPGFXField* Field = ARPGFXField::Get(WorldContext);
		return Field && Field->HasArt() ? Field : nullptr;
	}

	FRPGFXLook GetLook(ERPGLampFlame Flame)
	{
		return FRPGFXLook(Flame == ERPGLampFlame::Fire ? ERPGElement::Fire : ERPGElement::Frost);
	}

	/** A spark that is drawn from one place to the other. */
	void Wisp(ARPGFXField& Field, const FVector& From, const FVector& To, const FRPGFXLook& Look, float Size, float Seconds)
	{
		FRPGFXSprite Light;
		Light.Sheet = ERPGFXSheet::Glow;
		Light.SetLook(Look);
		Light.Location = From + FMath::VRand() * 14.0;
		Light.Travel = To - Light.Location;
		Light.bEaseIn = true;
		Light.Ease = 1.8f;
		Light.SetSize(Size, Size * 0.45f);
		Light.Lifetime = Seconds;
		Light.FadeIn = 0.05f;
		Light.Glow = 1.8f;
		Light.Cover = 0.f;
		Light.Pull = 50.f;
		Light.Importance = ERPGFXImportance::Key;
		Field.Spawn(Light);
	}

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs LampCommand(TEXT("rpg.GotoLamp"), TEXT("Moves the player next to the closest cold lamp of the Lamplighter"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const FRPGEnemyTarget Player = RPGEnemyCombat::FindTarget(World);
			const ARPGLampPost* Best = nullptr;
			for (TActorIterator<ARPGLampPost> It(World); It && Player.Pawn; ++It)
			{
				const double Distance = FVector::Dist2D(It->GetActorLocation(), Player.Pawn->GetActorLocation());
				if (!It->IsBurning() && (!Best || Distance < FVector::Dist2D(Best->GetActorLocation(), Player.Pawn->GetActorLocation())))
				{
					Best = *It;
				}
			}
			if (Best)
			{
				const FVector Lamp = Best->GetActorLocation();
				Player.Pawn->SetActorLocation(RPGTerrain::Stand(*Player.Pawn, FVector2D(Lamp.X - 80.0, Lamp.Y)), false, nullptr, ETeleportType::TeleportPhysics);
			}
			UE_LOG(LogRPG, Display, TEXT("Lamp: %s"), Best ? TEXT("there") : TEXT("none is cold"));
		}));
#endif
}

// --- A lamp ----------------------------------------------------------------------------------------------------------

ARPGLampPost::ARPGLampPost()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Body = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Wick = CreateDefaultSubobject<USceneComponent>(TEXT("Wick"));
	Wick->SetupAttachment(Root);
	Wick->SetRelativeLocation(FVector(0.f, 0.f, RPGLamplighterTuning::FlameHeight));
}

ARPGLampPost* ARPGLampPost::Plant(ARPGLamplighter& InKeeper, const FVector& Ground)
{
	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	ARPGLampPost* Lamp = InKeeper.GetWorld()->SpawnActor<ARPGLampPost>(ARPGLampPost::StaticClass(), Ground, FRotator(0.0, 180.0, 0.0), Parameters);
	if (Lamp)
	{
		Lamp->Keeper = &InKeeper;
		Lamp->Body->InitVisual(TEXT("LampPost"), RPGLamplighterTuning::LampHeight, FLinearColor(0.10f, 0.13f, 0.16f));
		Lamp->SetFlame(ERPGLampFlame::Gas);
		if (ARPGFXField* Field = RPGLamplighterTuning::GetField(Lamp))
		{
			RPGFX::Debris(*Field, Ground, 8, 420.f, 14.f, ERPGFXRamp::Rock);
			RPGFX::Smoke(*Field, Ground + FVector(0.f, 0.f, 20.f), 55.f, 4, ERPGFXRamp::Smoke, 0.6f);
		}
	}
	return Lamp;
}

void ARPGLampPost::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	DropFlame();
	Super::EndPlay(EndPlayReason);
}

FVector ARPGLampPost::GetFlamePlace() const
{
	return Wick->GetComponentLocation();
}

void ARPGLampPost::DropFlame()
{
	if (ARPGFXField* Field = RPGLamplighterTuning::GetField(this))
	{
		Field->Release(FlameSprite, 0.15f);
		Field->Release(GlowSprite, 0.25f);
		Field->Release(PoolSprite, 0.4f);
		Field->ReleaseLight(Wick);
	}
}

void ARPGLampPost::SetFlame(ERPGLampFlame NewFlame)
{
	using namespace RPGLamplighterTuning;

	DropFlame();
	Flame = NewFlame;
	Warmth = 0.f;
	FlameLeft = 1.f;

	// A cold lamp is marked like a cold watchfire: there is something to be done here.
	TArray<USceneComponent*> Shapes;
	Body->GetChildrenComponents(true, Shapes);
	for (USceneComponent* Shape : Shapes)
	{
		if (UPrimitiveComponent* Drawn = Cast<UPrimitiveComponent>(Shape))
		{
			if (Flame == ERPGLampFlame::Cold)
			{
				RPGFocus::MarkThing(*Drawn);
			}
			else
			{
				RPGFocus::Clear(*Drawn);
			}
		}
	}
	if (IsBurning())
	{
		PlaceFlame();
	}
}

void ARPGLampPost::PlaceFlame()
{
	using namespace RPGLamplighterTuning;

	ARPGFXField* Field = GetField(this);
	if (!Field)
	{
		return;
	}
	const FRPGFXLook Look = GetLook(Flame);
	const bool bWarm = Flame == ERPGLampFlame::Fire;

	FRPGFXSprite Fire;
	Fire.Sheet = ERPGFXSheet::Flame;
	Fire.SetLook(Look);
	Fire.SetFrames(0, 16, 18.f);
	Fire.FramePhase = FMath::RandHelper(16);
	Fire.Pivot = FVector2f(0.f, 0.44f);
	Fire.Location = GetFlamePlace() - FVector(0.f, 0.f, 12.f);
	Fire.SetSize(bWarm ? 78.f : 62.f);
	Fire.Lifetime = 0.f;
	Fire.FadeIn = 0.1f;
	Fire.Glow = 1.5f;
	Fire.Cover = 0.5f;
	Fire.Pull = 45.f;
	Fire.Importance = ERPGFXImportance::Key;
	FlameSprite = Field->Spawn(Fire);

	FRPGFXSprite Halo;
	Halo.Sheet = ERPGFXSheet::Glow;
	Halo.SetLook(Look);
	Halo.Location = GetFlamePlace();
	Halo.SetSize(bWarm ? 300.f : 210.f);
	Halo.Lifetime = 0.f;
	Halo.FadeIn = 0.15f;
	Halo.Opacity = 0.5f;
	Halo.Cover = 0.f;
	Halo.Pull = 50.f;
	Halo.Importance = ERPGFXImportance::Key;
	GlowSprite = Field->Spawn(Halo);

	if (bWarm)
	{
		FRPGFXSprite Pool;
		Pool.Sheet = ERPGFXSheet::Glow;
		Pool.SetLook(Look);
		Pool.Location = GetActorLocation() + FVector(0.f, 0.f, 3.f);
		// The picture fades towards its edge, so it is a little larger than what it means.
		Pool.SetSize(PoolRadius * 2.5f);
		Pool.bFlat = true;
		Pool.Lifetime = 0.f;
		Pool.FadeIn = 0.25f;
		Pool.Opacity = 0.45f;
		Pool.Cover = 0.f;
		Pool.Importance = ERPGFXImportance::Key;
		PoolSprite = Field->Spawn(Pool);
	}
	Field->AttachLight(Wick, bWarm ? FireLight : GasLight, bWarm ? 75.f : 45.f, bWarm ? 800.f : 600.f);
}

void ARPGLampPost::Draw(float Left)
{
	FlameLeft = FMath::Clamp(Left, 0.f, 1.f);
}

void ARPGLampPost::SinkIn(float Seconds)
{
	Keeper.Reset();
	SinksAt = Age + Seconds;
}

void ARPGLampPost::Tick(float DeltaSeconds)
{
	using namespace RPGLamplighterTuning;

	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	ARPGFXField* Field = GetField(this);

	// Out of the ground, and back into it.
	constexpr float RiseSeconds = 0.35f;
	const float Up = FMath::Min(1.f, Age / RiseSeconds);
	const float Down = SinksAt < 0.f ? 1.f : FMath::Clamp(1.f - (Age - SinksAt) / RiseSeconds, 0.f, 1.f);
	Body->SetRelativeLocation(FVector(0.f, 0.f, -LampHeight * (1.f - FMath::Min(FMath::Sqrt(Up), Down))));
	if (Down <= 0.f)
	{
		Destroy();
		return;
	}
	if (Down < 1.f && IsBurning())
	{
		SetFlame(ERPGLampFlame::Cold);
	}

	if (IsBurning())
	{
		const float Flicker = 1.f + 0.07f * FMath::Sin(Age * 17.f) + 0.05f * FMath::Sin(Age * 29.f);
		const bool bWarm = Flame == ERPGLampFlame::Fire;
		if (FRPGFXSprite* Fire = Field ? Field->Find(FlameSprite) : nullptr)
		{
			Fire->SetSize((bWarm ? 78.f : 62.f) * Flicker * (0.25f + 0.75f * FlameLeft));
		}
		if (FRPGFXSprite* Halo = Field ? Field->Find(GlowSprite) : nullptr)
		{
			Halo->SetSize((bWarm ? 300.f : 210.f) * Flicker * (0.3f + 0.7f * FlameLeft));
		}
		// Burns up again when he was disturbed.
		FlameLeft = FMath::Min(1.f, FlameLeft + DeltaSeconds * 1.5f);
		return;
	}

	ARPGLamplighter* Him = Keeper.Get();
	const FRPGEnemyTarget Player = RPGEnemyCombat::FindTarget(this);
	const bool bClose = Him && Him->IsEnemyAlive() && Player.IsValidTarget() && FVector::Dist2D(Player.Pawn->GetActorLocation(), GetActorLocation()) < LightReach;
	Warmth = bClose ? Warmth + DeltaSeconds / LightSeconds : FMath::Max(0.f, Warmth - DeltaSeconds * 2.f);
	if (Field && Warmth > 0.f)
	{
		FRPGFXSprite Ring;
		Ring.Sheet = ERPGFXSheet::Telegraph;
		Ring.SetFrames(static_cast<int32>(ERPGFXMark::Circle), 1);
		Ring.SetRamps(ERPGFXRamp::Fire, ERPGFXRamp::Fire);
		Ring.Location = GetActorLocation() + FVector(0.f, 0.f, 4.f);
		Ring.SetSize(static_cast<float>(LightReach) * 2.f);
		Ring.ProgressStart = Ring.ProgressEnd = FMath::Min(1.f, Warmth);
		Ring.bFlat = true;
		Ring.Lifetime = 0.08f;
		Ring.Glow = 1.4f;
		Ring.Cover = 0.2f;
		Ring.Importance = ERPGFXImportance::Key;
		Field->Spawn(Ring);
	}
	if (Warmth >= 1.f && Him)
	{
		SetFlame(ERPGLampFlame::Fire);
		URPGEventSubsystem::PlayCue(this, TEXT("LampLit"));
		Him->OnLampLit(*this);
	}
}

// --- His signs -------------------------------------------------------------------------------------------------------

ARPGLamplighter::ARPGLamplighter()
{
	Gloom = CreateDefaultSubobject<UPostProcessComponent>(TEXT("Gloom"));
	Gloom->SetupAttachment(RootComponent);
	Gloom->bUnbound = true;
	Gloom->bEnabled = false;
	Gloom->Priority = 20.f;
	Gloom->BlendWeight = 0.f;
	Gloom->Settings.bOverride_ColorGain = true;
	Gloom->Settings.ColorGain = FVector4(0.46, 0.56, 0.76, 1.0);
	Gloom->Settings.bOverride_VignetteIntensity = true;
	Gloom->Settings.VignetteIntensity = 1.1f;
}

ERPGWandererSign ARPGLamplighter::GetSign() const
{
	using namespace RPGLamplighterTuning;
	return !IsWindingUp(Eat) || bChokes ? ERPGWandererSign::None : StateTime < EatWindup - Moment ? ERPGWandererSign::Wait : ERPGWandererSign::Strike;
}

float ARPGLamplighter::GetSecondsToStrike() const
{
	using namespace RPGLamplighterTuning;
	return FMath::Max(0.f, EatWindup - Moment - StateTime);
}

FVector ARPGLamplighter::GetBellyPlace() const
{
	return GetActorLocation() + GetActorForwardVector() * 32.0 + FVector(0.0, 0.0, 16.0);
}

// --- Course ----------------------------------------------------------------------------------------------------------

void ARPGLamplighter::OnFightStarted()
{
	using namespace RPGLamplighterTuning;

	Super::OnFightStarted();
	URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_Lamplighter"));
	NextMeal = Clock + FirstMeal;
	HungrySince = -1.f;
	bChokes = false;
	SetDark(false);
	PlantLamps();
}

void ARPGLamplighter::OnFightEnded()
{
	Super::OnFightEnded();
	Appear();
	SetDark(false);
	RemoveLamps(0.f);
}

void ARPGLamplighter::OnKilled()
{
	using namespace RPGLamplighterTuning;

	Super::OnKilled();
	Appear();
	SetDark(false);
	// Everything that he had eaten is let go.
	for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
	{
		if (Lamp.IsValid())
		{
			Lamp->SetFlame(ERPGLampFlame::Fire);
		}
	}
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Shockwave(*Field, GetGroundLocation(), 420.f, GetLook(ERPGLampFlame::Fire), 0.6f);
		RPGFX::Debris(*Field, GetActorLocation(), 18, 900.f, 16.f, ERPGFXRamp::Blood);
		Field->FlashLight(GetActorLocation(), FireLight, 120.f, 1200.f, 0.8f);
	}
	RemoveLamps(7.f);
}

void ARPGLamplighter::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	RemoveLamps(0.f);
	Super::EndPlay(EndPlayReason);
}

void ARPGLamplighter::Tick(float DeltaSeconds)
{
	using namespace RPGLamplighterTuning;

	Super::Tick(DeltaSeconds);

	const bool bFights = IsEnemyAlive() && IsAwake() && Lamps.Num() > 0;
	const float Wanted = !bFights ? 0.f : FMath::Min(1.f, 0.24f * (Lamps.Num() - CountBurning()) + (bDark ? 0.28f : 0.f));
	Gloom->BlendWeight = FMath::FInterpConstantTo(Gloom->BlendWeight, Wanted, DeltaSeconds, 0.9f);
	Gloom->bEnabled = Gloom->BlendWeight > 0.005f;

	if (!bFights || bVanished || Clock < NextBurn)
	{
		return;
	}
	for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
	{
		if (Lamp.IsValid() && Lamp->GetFlame() == ERPGLampFlame::Fire && FVector::Dist2D(Lamp->GetActorLocation(), GetActorLocation()) < PoolRadius)
		{
			NextBurn = Clock + BurnEvery;
			Burn(BurnShare, TEXT("Lamplighter_Light"));
			if (ARPGFXField* Field = GetField(this))
			{
				RPGFX::Sparks(*Field, GetActorLocation(), FVector::UpVector, 60.f, 6, 360.f, GetLook(ERPGLampFlame::Fire));
				RPGFX::Smoke(*Field, GetActorLocation() + FVector(0.f, 0.f, 50.f), 40.f, 2, ERPGFXRamp::Smoke, 0.5f);
			}
			return;
		}
	}
}

void ARPGLamplighter::Burn(float Share, FName SourceId)
{
	if (!IsEnemyAlive())
	{
		return;
	}
	FRPGDamageInfo Info;
	Info.Amount = Row.MaxHealth * Share;
	Info.Element = ERPGElement::Fire;
	Info.SourceTeam = ERPGTeam::Player;
	Info.SourceId = SourceId;
	Info.HitLocation = GetBellyPlace();
	Info.Instigator = Target.Pawn;
	Health->ApplyDamage(Info);
}

// --- Lamps -----------------------------------------------------------------------------------------------------------

void ARPGLamplighter::PlantLamps()
{
	using namespace RPGLamplighterTuning;

	RemoveLamps(0.f);
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	constexpr int32 Ways = 12;
	const float First = static_cast<float>(GetTargetDirection().Rotation().Yaw) + 60.f;
	TArray<FVector> Places;
	for (const float Distance : LampDistances)
	{
		for (int32 Way = 0; Way < Ways; ++Way)
		{
			const FVector Direction = FRotator(0.f, First + 360.f * Way / Ways, 0.f).Vector();
			const FVector Place = GetGroundLocation() + Direction * Distance;
			if (HasClearPath(Direction, Distance + 30.f) && (!Events || Events->HasFloor(Place)))
			{
				Places.Add(Place);
			}
		}
	}
	// As far from each other as the ground allows, and never on top of the player.
	for (int32 Count = 0; Count < LampCount; ++Count)
	{
		const FVector* Best = nullptr;
		double BestRoom = 0.0;
		for (const FVector& Place : Places)
		{
			double Room = Target.Pawn ? FMath::Min(700.0, FVector::Dist2D(Place, Target.Pawn->GetActorLocation()) + 150.0) : 700.0;
			for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
			{
				Room = Lamp.IsValid() ? FMath::Min(Room, FVector::Dist2D(Place, Lamp->GetActorLocation())) : Room;
			}
			if (Room > BestRoom)
			{
				BestRoom = Room;
				Best = &Place;
			}
		}
		if (!Best || (Count > 0 && BestRoom < LampSpacing * 0.6))
		{
			break;
		}
		if (ARPGLampPost* Lamp = ARPGLampPost::Plant(*this, *Best))
		{
			Lamps.Add(Lamp);
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Lamplighter puts up %d lamps"), Lamps.Num());
}

void ARPGLamplighter::RemoveLamps(float Seconds)
{
	for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
	{
		if (Lamp.IsValid())
		{
			Lamp->SinkIn(Seconds);
		}
	}
	Lamps.Reset();
	Meal.Reset();
}

int32 ARPGLamplighter::CountBurning() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
	{
		Count += Lamp.IsValid() && Lamp->IsBurning() ? 1 : 0;
	}
	return Count;
}

ARPGLampPost* ARPGLamplighter::FindMeal() const
{
	ARPGLampPost* Best = nullptr;
	double BestDistance = 0.0;
	for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
	{
		if (!Lamp.IsValid() || !Lamp->IsBurning())
		{
			continue;
		}
		// Those that burn him have to go first.
		const double Distance = FVector::Dist2D(Lamp->GetActorLocation(), GetActorLocation()) - (Lamp->GetFlame() == ERPGLampFlame::Fire ? 600.0 : 0.0);
		if (!Best || Distance < BestDistance)
		{
			Best = Lamp.Get();
			BestDistance = Distance;
		}
	}
	return Best;
}

void ARPGLamplighter::OnLampLit(ARPGLampPost& Lamp)
{
	using namespace RPGLamplighterTuning;

	if (!IsEnemyAlive())
	{
		return;
	}
	const FVector Ground = Lamp.GetActorLocation();
	const bool bNear = FVector::Dist2D(Ground, bVanished && bSeen ? Beside : GetActorLocation()) < FlareRadius;
	UE_LOG(LogRPG, Log, TEXT("Wanderer: a lamp burns again, %s"), bNear ? TEXT("and the Lamplighter with it") : TEXT("far from the Lamplighter"));
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Shockwave(*Field, Ground, FlareRadius, GetLook(ERPGLampFlame::Fire), 0.45f);
		RPGFX::Sparks(*Field, Lamp.GetFlamePlace(), FVector::UpVector, 80.f, 22, 720.f, GetLook(ERPGLampFlame::Fire));
		Field->FlashLight(Lamp.GetFlamePlace(), FireLight, 110.f, 1200.f, 0.5f);
	}
	// Nobody is one with the dark next to a light.
	Appear();
	SetDark(false);
	if (!bNear)
	{
		if (Move == Fade)
		{
			EndMove(0.3f, 0.6f);
		}
		return;
	}
	Celebrate(GetActorLocation(), 380.f);
	bChokes = false;
	NextMeal = Clock + FlareDaze + 1.5f;
	Daze(FlareDaze);
	Burn(FlareShare, TEXT("Lamplighter_Flare"));
}

// --- The dark --------------------------------------------------------------------------------------------------------

void ARPGLamplighter::SetDark(bool bInDark)
{
	if (bDark == bInDark)
	{
		return;
	}
	bDark = bInDark;
	DarkStrikes = bDark ? RPGLamplighterTuning::StrikesFromDark : 0;
	Visual->SetTint(bDark ? RPGLamplighterTuning::Shadow : FLinearColor::White);
}

void ARPGLamplighter::Vanish()
{
	bVanished = true;
	bSeen = false;
	URPGEventSubsystem::PlayCue(this, TEXT("LamplighterFades"));
	if (ARPGFXField* Field = RPGLamplighterTuning::GetField(this))
	{
		RPGFX::Smoke(*Field, GetActorLocation(), 90.f, 8, ERPGFXRamp::Smoke, 0.85f);
	}
	SetActorHiddenInGame(true);
	Health->SetInvulnerable(true);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
}

void ARPGLamplighter::Appear()
{
	if (!bVanished)
	{
		return;
	}
	bVanished = false;
	SetActorHiddenInGame(false);
	Health->SetInvulnerable(false);
	GetCapsuleComponent()->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
	if (bSeen)
	{
		const double Height = GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.0;
		SetActorLocation(FVector(Beside.X, Beside.Y, RPGTerrain::GetZ(this, FVector2D(Beside.X, Beside.Y), Home.Z) + Height), false, nullptr, ETeleportType::TeleportPhysics);
	}
	if (ARPGFXField* Field = RPGLamplighterTuning::GetField(this))
	{
		RPGFX::Smoke(*Field, GetActorLocation(), 80.f, 6, ERPGFXRamp::Smoke, 0.8f);
	}
}

bool ARPGLamplighter::FindPlaceBeside(FVector& OutPoint) const
{
	using namespace RPGLamplighterTuning;

	if (!Target.Pawn)
	{
		return false;
	}
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const FVector Player = FVector(Target.Pawn->GetActorLocation().X, Target.Pawn->GetActorLocation().Y, Home.Z);
	const float Radius = GetBodyRadius() * 0.85f;
	const FVector Lift(0.f, 0.f, Radius + 12.f);
	// Rather behind the back.
	const float First = static_cast<float>(Target.Pawn->GetActorRotation().Yaw) + 180.f + FMath::FRandRange(-50.f, 50.f);
	constexpr int32 Tries = 12;
	for (int32 Try = 0; Try < Tries; ++Try)
	{
		const float Side = Try % 2 == 0 ? 1.f : -1.f;
		const FVector Point = Player + FRotator(0.f, First + Side * 30.f * ((Try + 1) / 2), 0.f).Vector() * BesideDistance;
		FHitResult Hit;
		if ((!Events || Events->HasFloor(Point)) && !RPGEnemyCombat::SweepObstacles(this, Player + Lift, Point + Lift, Radius, Hit))
		{
			OutPoint = Point;
			return true;
		}
	}
	return false;
}

// --- Moves -----------------------------------------------------------------------------------------------------------

void ARPGLamplighter::TickStalk(float DeltaSeconds)
{
	using namespace RPGLamplighterTuning;

	const float Gap = GetTargetGap();
	const bool bReady = Clock >= NextAttackTime;
	if (bReady && bDark)
	{
		BeginMove(Fade, nullptr, FadeSeconds);
		URPGEventSubsystem::PlayCue(this, TEXT("LamplighterFadeWindup"));
		return;
	}
	if (bReady && Lamps.Num() > 0 && CountBurning() == 0)
	{
		BeginMove(Belch, TEXT("Sleep"), BelchWindup);
		AimShare = 1.f;
		TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Belch"), 1.3f, 620.f), GetGroundLocation(), GetGroundLocation(),
			BelchRadius, BelchWindup, MakeShared<bool>(false)));
		return;
	}
	if (bReady && Clock >= NextMeal)
	{
		if (ARPGLampPost* Lamp = FindMeal())
		{
			HungrySince = HungrySince < 0.f ? Clock : HungrySince;
			const FVector Way = Lamp->GetActorLocation() - GetActorLocation();
			if (Way.Size2D() < EatRange || Clock > HungrySince + MealPatience)
			{
				BeginMeal(*Lamp);
				return;
			}
			WalkTo(Lamp->GetActorLocation(), 1.f);
			TurnTowards(Way.GetSafeNormal2D(), DeltaSeconds, 300.f);
			return;
		}
	}
	if (bReady && Gap < SnuffRange)
	{
		BeginSnuff(SnuffWindup);
		return;
	}
	if (bReady && Gap < PoleLength * 0.8f && HasLineOfSight())
	{
		BeginMove(Pole, TEXT("Attack"), PoleWindup);
		AimShare = 0.f;
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Cleave, MakeAttack(TEXT("Pole"), 1.f, 420.f), GetGroundLocation(),
			AttackDirection, PoleLength, PoleHalfWidth, PoleWindup, MakeShared<bool>(false)));
		return;
	}
	TurnTowards(GetTargetDirection(), DeltaSeconds, 300.f);
	if (Gap > SnuffRange * 0.6f && Target.Pawn)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

void ARPGLamplighter::BeginSnuff(float Seconds)
{
	using namespace RPGLamplighterTuning;

	BeginMove(Snuff, TEXT("Attack"), Seconds);
	AimShare = 0.f;
	TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Snuff"), 1.2f, 520.f), GetGroundLocation(),
		GetGroundLocation() + AttackDirection * (GetBodyRadius() + SnuffRadius * 0.7f), SnuffRadius, Seconds, MakeShared<bool>(false)));
}

void ARPGLamplighter::BeginMeal(ARPGLampPost& Lamp)
{
	using namespace RPGLamplighterTuning;

	Meal = &Lamp;
	bChokes = false;
	HungrySince = -1.f;
	NextWisp = 0.f;
	BeginMove(Eat, TEXT("Cast"), EatWindup);
	AimShare = 0.f;
	AttackDirection = (Lamp.GetActorLocation() - GetActorLocation()).GetSafeNormal2D();
	URPGEventSubsystem::PlayCue(this, TEXT("LamplighterEats"));
}

void ARPGLamplighter::TickWarning(float DeltaSeconds)
{
	using namespace RPGLamplighterTuning;

	Super::TickWarning(DeltaSeconds);
	if (Move != Eat)
	{
		return;
	}
	if (bChokes)
	{
		Choke();
		return;
	}
	ARPGLampPost* Lamp = Meal.Get();
	if (!Lamp || !Lamp->IsBurning())
	{
		EndMove(0.3f, 0.4f);
		return;
	}
	const float Start = EatWindup - Moment;
	const bool bNow = StateTime >= Start;
	Lamp->Draw(1.f - 0.9f * FMath::Min(1.f, StateTime / Start));
	Shine(GetBellyPlace(), bNow ? 1.f : 0.8f * StateTime / Start);
	ARPGFXField* Field = GetField(this);
	if (Field && !bNow && StateTime >= NextWisp)
	{
		// The flame crosses over, in more and more pieces.
		NextWisp = StateTime + FMath::Lerp(0.09f, 0.035f, StateTime / Start);
		Wisp(*Field, Lamp->GetFlamePlace(), GetHeadPlace() + GetActorForwardVector() * 18.0, GetLook(Lamp->GetFlame()), FMath::FRandRange(30.f, 58.f), 0.42f);
	}
}

void ARPGLamplighter::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	// On his next step, because this blow is still on its way through everyone who hears of it.
	bChokes |= GetSign() == ERPGWandererSign::Strike;
}

void ARPGLamplighter::FilterDamage(const FRPGDamageInfo& Info, float& Amount)
{
	Super::FilterDamage(Info, Amount);
	Amount *= bDark ? RPGLamplighterTuning::DarkDamage : 1.f;
}

void ARPGLamplighter::Choke()
{
	using namespace RPGLamplighterTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Lamplighter chokes on the flame"));
	bChokes = false;
	NextMeal = Clock + ChokeDaze + MealEvery;
	URPGEventSubsystem::PlayCue(this, TEXT("LamplighterChokes"));
	Celebrate(GetBellyPlace(), 460.f);
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Debris(*Field, GetBellyPlace(), 16, 820.f, 14.f, ERPGFXRamp::Blood);
		RPGFX::Smoke(*Field, GetHeadPlace(), 60.f, 7, ERPGFXRamp::Smoke, 0.8f);
	}
	if (ARPGLampPost* Lamp = Meal.Get())
	{
		// It goes back to where it came from, and it is not his any more.
		Lamp->SetFlame(ERPGLampFlame::Fire);
	}
	Meal.Reset();
	Daze(ChokeDaze);
	Burn(ChokeShare, TEXT("Lamplighter_Choke"));
}

void ARPGLamplighter::Swallow()
{
	using namespace RPGLamplighterTuning;

	if (ARPGLampPost* Lamp = Meal.Get())
	{
		Lamp->SetFlame(ERPGLampFlame::Cold);
		URPGEventSubsystem::PlayCue(this, TEXT("LampOut"));
	}
	Meal.Reset();
	NextMeal = Clock + MealEvery;
	Health->Heal(Row.MaxHealth * MealHeals);
	SetDark(true);
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Shockwave(*Field, GetGroundLocation(), 260.f, GetLook(ERPGLampFlame::Gas), 0.4f);
		RPGFX::Smoke(*Field, GetActorLocation(), 110.f, 8, ERPGFXRamp::Smoke, 0.8f);
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: the Lamplighter has eaten a lamp, %d burn"), CountBurning());
	EndMove(0.35f, 0.25f);
}

void ARPGLamplighter::PerformMove()
{
	using namespace RPGLamplighterTuning;

	ARPGFXField* Field = GetField(this);
	switch (Move)
	{
	case Eat:
		if (bChokes)
		{
			Choke();
		}
		else
		{
			Swallow();
		}
		break;

	case Fade:
		Vanish();
		break;

	case Belch:
		// Everything that he had eaten lights the lamps again, in his colour.
		URPGEventSubsystem::PlayCue(this, TEXT("LamplighterBelches"));
		RPGEnemyCombat::StrikeWorld(*this, GetActorLocation(), BelchRadius, ERPGElement::Fire, 4.f);
		if (Field)
		{
			RPGFX::Explosion(*Field, GetActorLocation(), BelchRadius, GetLook(ERPGLampFlame::Gas), 1.2f);
		}
		TrackEffect(ARPGEnemyHazard::SpawnShockwave(GetWorld(), MakeAttack(TEXT("Wave"), 0.9f, 420.f), GetGroundLocation(), BelchRadius, BelchReach, BelchSpeed));
		for (const TWeakObjectPtr<ARPGLampPost>& Lamp : Lamps)
		{
			if (Lamp.IsValid())
			{
				if (Field)
				{
					Wisp(*Field, GetHeadPlace(), Lamp->GetFlamePlace(), GetLook(ERPGLampFlame::Gas), 90.f, 0.35f);
				}
				Lamp->SetFlame(ERPGLampFlame::Gas);
			}
		}
		NextMeal = Clock + BelchRecover + MealEvery;
		EndMove(BelchRecover, 0.6f);
		break;

	default:
		if (Move == Snuff)
		{
			RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation() + AttackDirection * (GetBodyRadius() + SnuffRadius * 0.7f), SnuffRadius, Row.Element, 4.f);
		}
		if (Field && Move == Snuff)
		{
			RPGFX::Slam(*Field, GetGroundLocation() + AttackDirection * (GetBodyRadius() + SnuffRadius * 0.7f), SnuffRadius, Row.Element);
		}
		if (bDark && --DarkStrikes <= 0)
		{
			SetDark(false);
			NextMeal = Clock + MealEvery;
		}
		EndMove(0.8f, bDark ? 0.1f : FMath::FRandRange(0.6f, 1.2f));
		break;
	}
}

void ARPGLamplighter::TickMove(float DeltaSeconds)
{
	using namespace RPGLamplighterTuning;

	if (Move != Fade)
	{
		Super::TickMove(DeltaSeconds);
		return;
	}
	if (!bSeen && StateTime >= SeenAfter)
	{
		if (!FindPlaceBeside(Beside))
		{
			// Nowhere to go. He is still where he was.
			Beside = GetGroundLocation();
		}
		bSeen = true;
	}
	if (bSeen)
	{
		// The light in his belly is there before he is.
		if (ARPGFXField* Field = GetField(this))
		{
			FRPGFXSprite Light;
			Light.Sheet = ERPGFXSheet::Glow;
			Light.SetLook(GetLook(ERPGLampFlame::Gas));
			Light.Location = Beside + FVector(0.f, 0.f, 120.f);
			Light.SetSize(60.f + 200.f * FMath::Clamp((StateTime - SeenAfter) / (GoneSeconds - SeenAfter), 0.f, 1.f));
			Light.Lifetime = 0.09f;
			Light.Glow = 1.6f;
			Light.Cover = 0.f;
			Light.Pull = 50.f;
			Light.Importance = ERPGFXImportance::Key;
			Field->Spawn(Light);
		}
	}
	if (StateTime >= GoneSeconds)
	{
		Appear();
		SetActorRotation(FRotator(0.0, GetTargetDirection().Rotation().Yaw, 0.0));
		BeginSnuff(SnuffWindup);
	}
}
