#include "Enemies/RPGCoffin.h"

#include "Components/PrimitiveComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"
#include "RPG.h"

namespace RPGCoffinTuning
{
	constexpr float Shoulder = 104.f;
	constexpr float Gravity = 1500.f;
	constexpr int32 LeastBearers = 3;
	/** How far a bearer may lag behind before the others wait. */
	constexpr double Lag = 95.0;
	constexpr float PicksUpAfter = 1.2f;
	constexpr float SlowestPace = 30.f;
	constexpr float FastestPace = 125.f;
	constexpr double RowLength = 78.0;
	constexpr double SideWidth = 47.0;
	const FLinearColor Cloth(0.20f, 0.19f, 0.25f);

	TAutoConsoleVariable<float> CVarHurry(TEXT("rpg.ProcessionHurry"), 1.f, TEXT("How many times faster the procession walks, for tests"));
}

// --- Mourners --------------------------------------------------------------------------------------------------------

void ARPGMourner::SetBurden(ARPGCoffin* InCoffin, int32 InPlace)
{
	Coffin = InCoffin;
	Place = InPlace;
}

void ARPGMourner::SetCampOrders(const FRPGCampOrders& InOrders)
{
	// Blind with grief. Only a blow wakes them, and then all of them.
	FRPGCampOrders Own = InOrders;
	Own.NoticeRange = 0.f;
	Super::SetCampOrders(Own);
}

void ARPGMourner::BeginPlay()
{
	Super::BeginPlay();
	Visual->SetTint(RPGCoffinTuning::Cloth);
}

bool ARPGMourner::TickRest(float DeltaSeconds)
{
	if (!Coffin.IsValid() || Coffin->IsFree() || Coffin->HasArrived())
	{
		return false;
	}
	// Wherever it goes is where they belong.
	Home = GetGroundLocation();
	const FVector Way = (Coffin->GetBearerPlace(Place) - GetActorLocation()) * FVector(1.0, 1.0, 0.0);
	const bool bHurry = RPGCoffinTuning::CVarHurry.GetValueOnGameThread() > 1.f;
	if (bHurry)
	{
		// Only in tests.
		SetActorLocation(GetActorLocation() + Way);
	}
	else if (Way.Size2D() > 130.0)
	{
		WalkTo(Way);
		TurnTowards(Way.GetSafeNormal2D(), DeltaSeconds);
		return true;
	}
	// In step with the others. Steering around each other would tear the row apart.
	const FVector Wanted = (Coffin->GetStride() + Way * 2.5).GetClampedToMaxSize2D(Row.MoveSpeed);
	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->Velocity = FVector(Wanted.X, Wanted.Y, Movement->Velocity.Z);
	AddMovementInput(Wanted.GetSafeNormal2D(), FMath::Clamp(static_cast<float>(Wanted.Size2D()) / FMath::Max(1.f, Row.MoveSpeed), 0.f, 1.f));
	TurnTowards(Coffin->GetActorForwardVector(), DeltaSeconds, 180.f);
	return true;
}

void ARPGMourner::WalkTo(const FVector& Way)
{
	Steer(GetPathDirection(GetActorLocation() + Way), static_cast<float>(Way.Size2D()), 0.8f);
}

// --- Coffin ----------------------------------------------------------------------------------------------------------

ARPGCoffin::ARPGCoffin()
{
	PrimaryActorTick.bCanEverTick = true;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Body = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Grave = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Grave"));
	Grave->SetupAttachment(Root);
	Grave->SetUsingAbsoluteLocation(true);
	Grave->SetUsingAbsoluteRotation(true);
}

void ARPGCoffin::Begin(const TArray<FVector>& InRoad, float Seconds)
{
	using namespace RPGCoffinTuning;

	Road = InRoad;
	double Length = 0.0;
	for (int32 Index = 1; Index < Road.Num(); ++Index)
	{
		Length += FVector::Dist2D(Road[Index - 1], Road[Index]);
	}
	Speed = FMath::Clamp(static_cast<float>(Length) / FMath::Max(1.f, Seconds), SlowestPace, FastestPace);
	Height = Shoulder;
	Body->InitVisual(TEXT("Coffin"), 46.f, FLinearColor(0.16f, 0.09f, 0.06f));
	Grave->InitVisual(TEXT("OpenGrave"), 40.f, FLinearColor(0.05f, 0.03f, 0.03f));
	Grave->SetWorldLocation(GetGrave());
	for (const URPGVisualComponent* Part : { Body.Get(), Grave.Get() })
	{
		TArray<USceneComponent*> Shapes;
		Part->GetChildrenComponents(true, Shapes);
		for (USceneComponent* Shape : Shapes)
		{
			if (UPrimitiveComponent* Drawn = Cast<UPrimitiveComponent>(Shape))
			{
				RPGFocus::MarkThing(*Drawn);
			}
		}
	}
	if (Road.Num() > 1)
	{
		SetActorRotation(FRotator(0.0, (Road[1] - Road[0]).Rotation().Yaw, 0.0));
	}
	SetActorLocation(FVector(GetActorLocation().X, GetActorLocation().Y, Height));
}

void ARPGCoffin::AddBearer(ARPGMourner& Bearer)
{
	Bearer.SetBurden(this, Bearers.Num());
	Bearers.Add(&Bearer);
}

FVector ARPGCoffin::GetBearerPlace(int32 Place) const
{
	using namespace RPGCoffinTuning;
	const FVector Offset((1 - Place / 2) * RowLength, Place % 2 == 0 ? SideWidth : -SideWidth, 0.0);
	const FVector Point = GetActorLocation() + FRotator(0.0, GetActorRotation().Yaw, 0.0).RotateVector(Offset);
	return FVector(Point.X, Point.Y, 0.0);
}

int32 ARPGCoffin::CountLiving() const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ARPGMourner>& Bearer : Bearers)
	{
		Count += Bearer.IsValid() && Bearer->IsEnemyAlive() ? 1 : 0;
	}
	return Count;
}

bool ARPGCoffin::IsFoughtOver() const
{
	return Bearers.ContainsByPredicate([](const TWeakObjectPtr<ARPGMourner>& Bearer) { return Bearer.IsValid() && Bearer->IsEnemyAlive() && Bearer->IsAwake(); });
}

bool ARPGCoffin::IsFree() const
{
	// One or two cannot lift it, and do not want to be seen with it.
	return Step == EStep::Lies && !IsFoughtOver() && CountLiving() < RPGCoffinTuning::LeastBearers;
}

void ARPGCoffin::SetStep(EStep NewStep)
{
	Step = NewStep;
	StepTime = 0.f;
	Stride = FVector::ZeroVector;
}

void ARPGCoffin::Open()
{
	if (Step != EStep::Opened)
	{
		SetStep(EStep::Opened);
		Body->PlayAction(TEXT("Death"), 0.7f);
		URPGEventSubsystem::PlayCue(this, TEXT("CoffinOpens"));
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Smoke(*Field, GetActorLocation() + FVector(0.f, 0.f, 30.f), 80.f, 6, ERPGFXRamp::Smoke, 0.7f);
			RPGFX::Debris(*Field, GetActorLocation(), 12, 520.f, 16.f, ERPGFXRamp::Bark);
		}
		SetLifeSpan(25.f);
	}
}

void ARPGCoffin::Bury()
{
	if (Step != EStep::Buried)
	{
		SetStep(EStep::Buried);
		SetLifeSpan(20.f);
	}
}

void ARPGCoffin::Tick(float DeltaSeconds)
{
	using namespace RPGCoffinTuning;

	Super::Tick(DeltaSeconds);
	StepTime += DeltaSeconds;
	Age += DeltaSeconds;
	FVector Point = GetActorLocation();
	FRotator Turn(0.0, GetActorRotation().Yaw, 0.0);
	switch (Step)
	{
	case EStep::Carried:
	{
		if (IsFoughtOver() || CountLiving() < LeastBearers)
		{
			FallSpeed = 0.f;
			SetStep(EStep::Falls);
			return;
		}
		Height = FMath::FInterpTo(Height, Shoulder, DeltaSeconds, 4.f);
		double Worst = 0.0;
		for (int32 Index = 0; Index < Bearers.Num(); ++Index)
		{
			if (Bearers[Index].IsValid() && Bearers[Index]->IsEnemyAlive())
			{
				Worst = FMath::Max(Worst, FVector::Dist2D(Bearers[Index]->GetActorLocation(), GetBearerPlace(Index)));
			}
		}
		if (!Road.IsValidIndex(NextCorner))
		{
			SetStep(EStep::Arrived);
			return;
		}
		const FVector Way = (Road[NextCorner] - Point) * FVector(1.0, 1.0, 0.0);
		const double Pace = Speed * CVarHurry.GetValueOnGameThread() * (CVarHurry.GetValueOnGameThread() > 1.f ? 1.0 : FMath::Clamp(1.6 - Worst / Lag, 0.0, 1.0));
		if (Way.Size2D() <= FMath::Max(6.0, Pace * DeltaSeconds))
		{
			++NextCorner;
			return;
		}
		Stride = Way.GetSafeNormal2D() * Pace;
		Point += Stride * DeltaSeconds;
		// Six people never lift at the same time.
		Turn.Yaw = FMath::FixedTurn(static_cast<float>(Turn.Yaw), static_cast<float>(Way.Rotation().Yaw), 45.f * DeltaSeconds * CVarHurry.GetValueOnGameThread());
		Turn.Roll = 3.2 * FMath::Sin(Age * 2.9) + 2.5 * (Bearers.Num() - CountLiving());
		Turn.Pitch = 2.0 * FMath::Sin(Age * 2.1 + 1.0);
		Point.Z = RPGTerrain::GetZ(this, FVector2D(Point), Point.Z) + Height + 3.0 * FMath::Sin(Age * 5.8);
		break;
	}

	case EStep::Falls:
		FallSpeed += Gravity * DeltaSeconds;
		Height = FMath::Max(0.f, Height - FallSpeed * DeltaSeconds);
		Point.Z = RPGTerrain::GetZ(this, FVector2D(Point), 0.0) + Height;
		Turn.Roll = 9.0 * Height / Shoulder;
		if (Height <= 0.f)
		{
			if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
			{
				RPGFX::Slam(*Field, RPGTerrain::Drop(this, Point), 130.f, ERPGElement::Physical);
				Field->Shake(0.4f);
			}
			SetStep(EStep::Lies);
		}
		break;

	case EStep::Lies:
		// Somebody inside knocks.
		Turn.Roll = FMath::Fmod(Age, 2.6f) < 0.35f ? 1.6 * FMath::Sin(Age * 60.0) : 0.0;
		if (!IsFoughtOver() && CountLiving() >= LeastBearers)
		{
			if (StepTime > PicksUpAfter)
			{
				SetStep(EStep::Carried);
			}
		}
		else
		{
			StepTime = 0.f;
		}
		break;

	case EStep::Buried:
		Point.Z = RPGTerrain::GetZ(this, FVector2D(Point), 0.0) + FMath::Lerp(static_cast<double>(Height), -60.0, FMath::Min(1.0, StepTime / 1.8));
		break;

	default:
		break;
	}
	SetActorLocationAndRotation(Point, Turn);
}
