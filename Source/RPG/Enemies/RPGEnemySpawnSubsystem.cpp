#include "Enemies/RPGEnemySpawnSubsystem.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGTerrain.h"
#include "Enemies/RPGBossCharacter.h"
#include "Enemies/RPGCoffin.h"
#include "Enemies/RPGEnemyAttackTable.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Enemies/RPGEnemyCombat.h"
#include "Enemies/RPGWandererCharacter.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "RPG.h"

namespace RPGEnemySpawning
{
	constexpr int32 MaxSimultaneousAttackers = 2;
	constexpr int32 MaxSimultaneousShots = 1;
	/** Who waits around the player: how far away, and how many degrees they want between each other. */
	constexpr double Surrounds = 1000.0;
	constexpr double ApartDegrees = 65.0;
	constexpr double InTheWayDegrees = 20.0;
	/** Slower than this the player is not on the way to anywhere. */
	constexpr double WalksSpeed = 200.0;
	/** Seconds after a grip during which the hands of the others only hit. */
	constexpr float PauseBetweenHolds = 5.f;
	/** Free space wanted between two bodies, in cm. */
	constexpr float PersonalSpace = 60.f;
	/** How far a call carries to others of the same camp, and to strangers. */
	constexpr float CampCall = 1300.f;
	constexpr float StrangerCall = 420.f;
	/** Passages between floors are entered this far before and left this far behind their middle. */
	constexpr double PassageDepth = 160.0;
	/** Anyone further from the middle of a passage than this lines up in front of it first. */
	constexpr double PassageHalfWidth = 110.0;

	/** The floor under a point, or the closest one. */
	int32 FindFloor(const TArray<FBox2D>& Floors, const FVector2D& Point)
	{
		int32 Closest = INDEX_NONE;
		double BestDistance = TNumericLimits<double>::Max();
		for (int32 Index = 0; Index < Floors.Num(); ++Index)
		{
			const double Distance = Floors[Index].ComputeSquaredDistanceToPoint(Point);
			if (Distance < BestDistance)
			{
				BestDistance = Distance;
				Closest = Index;
			}
		}
		return Closest;
	}
}

bool URPGEnemySpawnSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void URPGEnemySpawnSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->SpawnEnemy.BindUObject(this, &URPGEnemySpawnSubsystem::SpawnEnemy);
	}

	for (const ERPGEnemyShape Shape : { ERPGEnemyShape::Cube, ERPGEnemyShape::Sphere, ERPGEnemyShape::Cylinder, ERPGEnemyShape::Cone })
	{
		PreloadedShapes.Add(RPGEnemyCombat::LoadShape(Shape));
	}
	PreloadedShapes.Add(RPGEnemyCombat::LoadShapeMaterial());
}

AActor* URPGEnemySpawnSubsystem::SpawnEnemy(FName EnemyId, const FTransform& GroundTransform)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGEnemyRow* Row = Data ? Data->FindEnemy(EnemyId) : nullptr;
	if (!Row)
	{
		UE_LOG(LogRPG, Error, TEXT("Cannot spawn enemy: unknown id '%s'"), *EnemyId.ToString());
		return nullptr;
	}

	static const FName Mourner(TEXT("Mourner"));
	UClass* EnemyClass = EnemyId == Mourner ? ARPGMourner::StaticClass() : ARPGWandererCharacter::FindClass(EnemyId);
	if (!EnemyClass)
	{
		EnemyClass = Row->Behavior == ERPGEnemyBehavior::Boss ? ARPGBossCharacter::StaticClass() : ARPGEnemyCharacter::StaticClass();
	}

	// Upright and unscaled: the size comes from the row.
	const FRotator Facing(0.0, GroundTransform.Rotator().Yaw, 0.0);
	const FVector Location = RPGTerrain::Drop(this, GroundTransform.GetLocation()) + FVector(0.0, 0.0, ARPGEnemyCharacter::GetHalfHeightFor(*Row));
	const FTransform SpawnTransform(Facing, Location);

	ARPGEnemyCharacter* Enemy = GetWorld()->SpawnActorDeferred<ARPGEnemyCharacter>(EnemyClass, SpawnTransform, nullptr, nullptr,
		ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!Enemy)
	{
		UE_LOG(LogRPG, Error, TEXT("Could not spawn enemy '%s'"), *EnemyId.ToString());
		return nullptr;
	}
	FRPGEnemyRow Own = *Row;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && Events->GetEnemyStrength.IsBound())
	{
		const FRPGEnemyStrength Strength = Events->GetEnemyStrength.Execute(GroundTransform.GetLocation());
		Own.MaxHealth *= Strength.Health;
		Own.Damage *= Strength.Damage;
		Own.XP = FMath::RoundToInt32(Own.XP * Strength.XP);
	}
	Enemy->Configure(Own);
	Enemy->FinishSpawning(SpawnTransform);
	return Enemy;
}

void URPGEnemySpawnSubsystem::RegisterEnemy(ARPGEnemyCharacter* Enemy)
{
	Enemies.AddUnique(Enemy);
}

void URPGEnemySpawnSubsystem::UnregisterEnemy(ARPGEnemyCharacter* Enemy)
{
	Enemies.Remove(Enemy);
}

FVector URPGEnemySpawnSubsystem::GetSeparation(const ARPGEnemyCharacter* Enemy) const
{
	const FVector Location = Enemy->GetActorLocation();
	const float Radius = RPGEnemyCombat::GetRadius(Enemy);
	FVector Result = FVector::ZeroVector;
	for (const ARPGEnemyCharacter* Other : Enemies)
	{
		if (!IsValid(Other) || Other == Enemy)
		{
			continue;
		}
		const FVector Away = Location - Other->GetActorLocation();
		const float Wanted = Radius + RPGEnemyCombat::GetRadius(Other) + RPGEnemySpawning::PersonalSpace;
		const double DistanceSquared = Away.SizeSquared2D();
		if (DistanceSquared < FMath::Square(static_cast<double>(Wanted)))
		{
			Result += Away.GetSafeNormal2D() * (1.0 - FMath::Sqrt(DistanceSquared) / Wanted);
		}
	}
	return Result;
}

void URPGEnemySpawnSubsystem::AlertNearby(const ARPGEnemyCharacter* Source, float Radius)
{
	const FVector Location = Source->GetActorLocation();
	for (int32 Index = 0; Index < Enemies.Num(); ++Index)
	{
		ARPGEnemyCharacter* Other = Enemies[Index];
		if (!IsValid(Other) || Other == Source || Other->IsBoss())
		{
			continue;
		}
		const float Reach = Source->GetCamp() == INDEX_NONE ? Radius : Source->GetCamp() == Other->GetCamp() ? RPGEnemySpawning::CampCall : RPGEnemySpawning::StrangerCall;
		if (FVector::Dist2D(Location, Other->GetActorLocation()) < Reach)
		{
			Other->Alert();
		}
	}
}

bool URPGEnemySpawnSubsystem::MayWake() const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events || Events->MostAwake <= 0)
	{
		return true;
	}
	int32 Awake = 0;
	for (const ARPGEnemyCharacter* Enemy : Enemies)
	{
		Awake += IsValid(Enemy) && !Enemy->IsBoss() && Enemy->IsAwake() ? 1 : 0;
	}
	return Awake < Events->MostAwake;
}

bool URPGEnemySpawnSubsystem::HasFloors() const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	return Events && Events->Floors.Num() > 0;
}

bool URPGEnemySpawnSubsystem::SharesFloor(const FVector& A, const FVector& B) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	return !Events || Events->Floors.IsEmpty()
		|| RPGEnemySpawning::FindFloor(Events->Floors, FVector2D(A)) == RPGEnemySpawning::FindFloor(Events->Floors, FVector2D(B));
}

FVector URPGEnemySpawnSubsystem::GetWaypoint(const FVector& From, const FVector& To) const
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events || Events->Floors.Num() < 2)
	{
		return To;
	}
	const TArray<FBox2D>& Floors = Events->Floors;
	const int32 Start = RPGEnemySpawning::FindFloor(Floors, FVector2D(From));
	const int32 Goal = RPGEnemySpawning::FindFloor(Floors, FVector2D(To));
	if (Start == Goal)
	{
		return To;
	}

	// From the goal outwards, so that the floor which reaches the start is the next one to walk to.
	TArray<int32, TInlineAllocator<8>> Open;
	TArray<bool, TInlineAllocator<8>> Seen;
	Seen.Init(false, Floors.Num());
	Open.Add(Goal);
	Seen[Goal] = true;
	for (int32 Head = 0; Head < Open.Num(); ++Head)
	{
		const int32 Next = Open[Head];
		if (!Floors[Next].Intersect(Floors[Start]))
		{
			for (int32 Other = 0; Other < Floors.Num(); ++Other)
			{
				if (!Seen[Other] && Floors[Next].Intersect(Floors[Other]))
				{
					Seen[Other] = true;
					Open.Add(Other);
				}
			}
			continue;
		}

		// The passage is where the two floors touch: a line, so its thin side says which way leads through.
		const FVector2D Low = FVector2D::Max(Floors[Start].Min, Floors[Next].Min);
		const FVector2D High = FVector2D::Min(Floors[Start].Max, Floors[Next].Max);
		const FVector2D Middle = (Low + High) * 0.5;
		const FVector2D Onwards = Floors[Next].GetCenter() - Middle;
		const bool bAlongX = High.X - Low.X < High.Y - Low.Y;
		const FVector2D Through = bAlongX ? FVector2D(FMath::Sign(Onwards.X), 0.0) : FVector2D(0.0, FMath::Sign(Onwards.Y));
		const FVector2D FromMiddle = FVector2D(From) - Middle;
		const double Aside = FMath::Abs(bAlongX ? FromMiddle.Y : FromMiddle.X);
		const FVector2D Point = Middle + Through * (Aside > RPGEnemySpawning::PassageHalfWidth ? -RPGEnemySpawning::PassageDepth : RPGEnemySpawning::PassageDepth);
		return FVector(Point, To.Z);
	}
	return To;
}

void URPGEnemySpawnSubsystem::ReportHold(float Seconds)
{
	HeldUntil = GetWorld()->GetTimeSeconds() + Seconds;
}

bool URPGEnemySpawnSubsystem::CanTakeHold() const
{
	return HeldUntil <= 0.0 || GetWorld()->GetTimeSeconds() > HeldUntil + RPGEnemySpawning::PauseBetweenHolds;
}

bool URPGEnemySpawnSubsystem::MayStrike(const ARPGEnemyCharacter& Who, bool bShot) const
{
	if (GetWorld()->GetTimeSeconds() < HeldUntil)
	{
		return false;
	}
	int32 Strikes = 0;
	int32 Shots = 0;
	for (const ARPGEnemyCharacter* Enemy : Enemies)
	{
		if (!IsValid(Enemy) || Enemy == &Who || !Enemy->TakesTurn())
		{
			continue;
		}
		// The whole attack of a boss counts as one strike, whatever it is made of.
		const FRPGEnemyAttackRow* Attack = Enemy->IsBoss() ? nullptr : Enemy->GetAct();
		++(Attack && RPGEnemyAttackTable::IsShot(*Attack) ? Shots : Strikes);
	}
	return bShot ? Shots < RPGEnemySpawning::MaxSimultaneousShots : Strikes < RPGEnemySpawning::MaxSimultaneousAttackers;
}

float URPGEnemySpawnSubsystem::GetWayAround(const ARPGEnemyCharacter& Who, const AActor& Player) const
{
	using namespace RPGEnemySpawning;

	const auto GetAngle = [&Player](const FVector& Point) { return (Point - Player.GetActorLocation()).Rotation().Yaw; };
	const double Mine = GetAngle(Who.GetActorLocation());
	double Nearest = 360.0;
	for (const ARPGEnemyCharacter* Other : Enemies)
	{
		if (!IsValid(Other) || Other == &Who || !Other->IsAwake() || FVector::Dist2D(Other->GetActorLocation(), Player.GetActorLocation()) > Surrounds)
		{
			continue;
		}
		const double Apart = FRotator::NormalizeAxis(GetAngle(Other->GetActorLocation()) - Mine);
		Nearest = FMath::Abs(Apart) < FMath::Abs(Nearest) ? Apart : Nearest;
	}
	if (FMath::Abs(Nearest) < ApartDegrees)
	{
		return Nearest > 0.0 ? -1.f : 1.f;
	}
	const FVector Velocity = Player.GetVelocity();
	if (Velocity.Size2D() < WalksSpeed)
	{
		return 0.f;
	}
	const double ToHeading = FRotator::NormalizeAxis(Velocity.Rotation().Yaw - Mine);
	return FMath::Abs(ToHeading) < InTheWayDegrees ? 0.f : ToHeading > 0.0 ? 1.f : -1.f;
}

void URPGEnemySpawnSubsystem::Rally(const ARPGEnemyCharacter& Caller, float Radius)
{
	for (int32 Index = 0; Index < Enemies.Num(); ++Index)
	{
		ARPGEnemyCharacter* Other = Enemies[Index];
		if (IsValid(Other) && Other != &Caller && !Other->IsBoss() && FVector::Dist2D(Caller.GetActorLocation(), Other->GetActorLocation()) < Radius)
		{
			Other->Alert();
			Other->Hurry();
		}
	}
}
