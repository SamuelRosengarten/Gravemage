#include "Core/RPGTerrain.h"

#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/MemoryReader.h"

namespace RPGTerrainPrivate
{
	constexpr int32 Magic = 0x52504748;
	/** Whoever is further from the ground than this is somewhere else. */
	constexpr double Elsewhere = 4000.0;

	const URPGTerrainSubsystem* Find(const UObject* WorldContext)
	{
		const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
		const URPGTerrainSubsystem* Terrain = World ? World->GetSubsystem<URPGTerrainSubsystem>() : nullptr;
		return Terrain && Terrain->IsThere() ? Terrain : nullptr;
	}
}

double RPGTerrain::GetZ(const UObject* WorldContext, const FVector2D& Point, double NearZ)
{
	const URPGTerrainSubsystem* Terrain = RPGTerrainPrivate::Find(WorldContext);
	const double Height = Terrain ? Terrain->GetHeight(Point) : NearZ;
	return FMath::Abs(Height - NearZ) > RPGTerrainPrivate::Elsewhere ? NearZ : Height;
}

FVector RPGTerrain::Drop(const UObject* WorldContext, const FVector& Point)
{
	return FVector(Point.X, Point.Y, GetZ(WorldContext, FVector2D(Point), Point.Z));
}

FVector RPGTerrain::Stand(const AActor& Body, const FVector2D& Point)
{
	const double Half = Body.GetSimpleCollisionHalfHeight();
	return FVector(Point, GetZ(&Body, Point, Body.GetActorLocation().Z - Half) + Half + 2.0);
}

bool RPGTerrain::Rescue(AActor& Body)
{
	constexpr double Deepest = 45.0;
	const FVector Place = Body.GetActorLocation();
	const FVector Right = RPGTerrainPrivate::Find(&Body) ? Stand(Body, FVector2D(Place)) : Place;
	if (Place.Z > Right.Z - Deepest)
	{
		return false;
	}
	UE_LOG(LogRPG, Warning, TEXT("Terrain: %s was %.0f cm below the ground at %s"), *Body.GetName(), Right.Z - Place.Z, *Place.ToCompactString());
	Body.SetActorLocation(Right, false, nullptr, ETeleportType::TeleportPhysics);
	return true;
}

FVector RPGTerrain::Follow(const UObject* WorldContext, const FVector& Start, const FVector& End)
{
	const double Climb = GetZ(WorldContext, FVector2D(End), End.Z) - GetZ(WorldContext, FVector2D(Start), Start.Z);
	return RPGTerrainPrivate::Find(WorldContext) ? FVector(End.X, End.Y, End.Z + Climb) : End;
}

FVector RPGTerrain::GetNormal(const UObject* WorldContext, const FVector& Point, double Reach)
{
	if (!RPGTerrainPrivate::Find(WorldContext))
	{
		return FVector::UpVector;
	}
	const double Step = FMath::Max(30.0, Reach);
	const FVector2D At(Point);
	const double X = GetZ(WorldContext, At + FVector2D(Step, 0.0), Point.Z) - GetZ(WorldContext, At - FVector2D(Step, 0.0), Point.Z);
	const double Y = GetZ(WorldContext, At + FVector2D(0.0, Step), Point.Z) - GetZ(WorldContext, At - FVector2D(0.0, Step), Point.Z);
	return FVector(-X, -Y, 2.0 * Step).GetSafeNormal();
}

FQuat RPGTerrain::LayFlat(const UObject* WorldContext, const FVector& Point, double Yaw, double Reach)
{
	return FQuat::FindBetweenNormals(FVector::UpVector, GetNormal(WorldContext, Point, Reach)) * FQuat(FVector::UpVector, FMath::DegreesToRadians(Yaw));
}

bool RPGTerrain::Hit(const UObject* WorldContext, const FVector& From, const FVector& Direction, double NearZ, FVector& Out)
{
	if (Direction.Z > -0.01)
	{
		return false;
	}
	// First on the level of whoever asks, and from there to the real ground. The camera looks down steeply, so this ends quickly.
	double Z = NearZ;
	for (int32 Round = 0; Round < 8; ++Round)
	{
		Out = From + Direction * ((Z - From.Z) / Direction.Z);
		const double Ground = GetZ(WorldContext, FVector2D(Out), NearZ);
		if (FMath::Abs(Ground - Z) < 1.0)
		{
			break;
		}
		Z = FMath::Lerp(Z, Ground, 0.7);
	}
	return true;
}

bool URPGTerrainSubsystem::Load(FName ZoneId, const FVector2D& At)
{
	Clear();
	const FString File = FPaths::ProjectContentDir() / TEXT("Data") / FString::Printf(TEXT("Terrain_%s.bin"), *ZoneId.ToString());
	TArray<uint8> Bytes;
	if (!FPaths::FileExists(File) || !FFileHelper::LoadFileToArray(Bytes, *File))
	{
		return false;
	}
	FMemoryReader Reader(Bytes);
	int32 Magic = 0;
	float CellSize = 0.f;
	float X = 0.f;
	float Y = 0.f;
	Reader << Magic << Size.X << Size.Y << CellSize << X << Y;
	const int64 Count = static_cast<int64>(Size.X) * Size.Y;
	if (Magic != RPGTerrainPrivate::Magic || Size.X < 2 || Size.Y < 2 || CellSize <= 0.f || Bytes.Num() - Reader.Tell() != Count * static_cast<int64>(sizeof(int16)))
	{
		UE_LOG(LogRPG, Error, TEXT("Terrain: %s is not a file of heights"), *File);
		return false;
	}
	Cell = CellSize;
	Origin = FVector2D(X, Y) - At;
	Heights.SetNumUninitialized(static_cast<int32>(Count));
	Reader.Serialize(Heights.GetData(), Count * sizeof(int16));
	UE_LOG(LogRPG, Log, TEXT("Terrain: %d x %d heights, one every %.0f cm"), Size.X, Size.Y, Cell);
	return true;
}

double URPGTerrainSubsystem::GetHeight(const FVector2D& Point) const
{
	if (!IsThere())
	{
		return 0.0;
	}
	const double X = FMath::Clamp((Point.X - Origin.X) / Cell, 0.0, Size.X - 1.001);
	const double Y = FMath::Clamp((Point.Y - Origin.Y) / Cell, 0.0, Size.Y - 1.001);
	const int32 Low = FMath::FloorToInt32(X);
	const int32 Left = FMath::FloorToInt32(Y);
	const auto At = [this](int32 Row, int32 Column) { return static_cast<double>(Heights[Row * Size.Y + Column]); };
	return FMath::BiLerp(At(Low, Left), At(Low + 1, Left), At(Low, Left + 1), At(Low + 1, Left + 1), X - Low, Y - Left);
}

FVector URPGTerrainSubsystem::GetNode(int32 X, int32 Y) const
{
	return FVector(Origin.X + X * Cell, Origin.Y + Y * Cell, Heights[X * Size.Y + Y]);
}
