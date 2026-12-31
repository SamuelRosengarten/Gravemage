#include "World/RPGZoneLayout.h"

#include "Math/RandomStream.h"

namespace RPGZoneLayoutBuild
{
	FVector2D CatmullRom(const FVector2D& A, const FVector2D& B, const FVector2D& C, const FVector2D& D, double T)
	{
		const double T2 = T * T;
		const double T3 = T2 * T;
		return (B * 2.0 + (C - A) * T + (A * 2.0 - B * 5.0 + C * 4.0 - D) * T2 + (B * 3.0 - A - C * 3.0 + D) * T3) * 0.5;
	}

	double DistanceToSegment(const FVector2D& Point, const FVector2D& Start, const FVector2D& End)
	{
		const FVector2D Segment = End - Start;
		const double Length = Segment.SizeSquared();
		const double T = Length > 1.0 ? FMath::Clamp(((Point - Start) | Segment) / Length, 0.0, 1.0) : 0.0;
		return (Point - (Start + Segment * T)).Size();
	}
}

void RPGZone::FLayout::Build(int32 Seed, float InHalfExtent)
{
	FRandomStream Random(Seed);

	HalfExtent = FMath::Clamp(InHalfExtent, 4000.f, 15000.f);
	const float StartMargin = 1500.f;
	Centre = FVector2D(HalfExtent - StartMargin, 0.0);
	ArenaRadius = 1150.f;
	Arena = FVector2D(Centre.X + HalfExtent - ArenaRadius - 350.f, 0.0);

	// Bends alternate left and right between the start and the arena.
	const double FirstX = 1250.0;
	const double LastX = Arena.X - ArenaRadius - 700.0;
	const int32 NumBends = FMath::Clamp(FMath::RoundToInt32((LastX - FirstX) / 1250.0) + 1, 3, 9);
	const float CampRadius = 470.f;
	const double MaxBend = HalfExtent - CampRadius * 2.0 - 900.0;
	double Side = Random.FRand() < 0.5f ? -1.0 : 1.0;

	TArray<FVector2D> Points;
	Points.Add(FVector2D(-600.0, 0.0));
	Points.Add(FVector2D::ZeroVector);
	TArray<FVector2D> Bends;
	TArray<double> Sides;
	for (int32 Index = 0; Index < NumBends; ++Index)
	{
		const double X = FMath::Lerp(FirstX, LastX, double(Index) / double(NumBends - 1)) + Random.FRandRange(-120.f, 120.f);
		const double Y = Side * FMath::Min(double(Random.FRandRange(0.16f, 0.34f)) * HalfExtent, MaxBend);
		Bends.Add(FVector2D(X, Y));
		Sides.Add(Side);
		Points.Add(Bends.Last());
		Side = -Side;
	}
	Points.Add(Arena);
	Points.Add(Arena + FVector2D(600.0, 0.0));

	Path.Reset();
	for (int32 Index = 1; Index + 2 < Points.Num(); ++Index)
	{
		const int32 Steps = FMath::Max(1, FMath::CeilToInt32((Points[Index + 1] - Points[Index]).Size() / 100.0));
		for (int32 Step = 0; Step < Steps; ++Step)
		{
			Path.Add(RPGZoneLayoutBuild::CatmullRom(Points[Index - 1], Points[Index], Points[Index + 1], Points[Index + 2], double(Step) / Steps));
		}
	}
	Path.Add(Arena);

	// One side clearing outside each bend: a camp, or the pond at one of the middle bends.
	Camps.Reset();
	const int32 PondBend = Random.RandRange(1, NumBends - 2);
	for (int32 Index = 0; Index < NumBends; ++Index)
	{
		const FVector2D& Bend = Bends[Index];
		if (Index == PondBend)
		{
			PondRadius = 330.f;
			Pond = Bend + FVector2D(0.0, Sides[Index] * (PathHalfWidth + PondRadius + 160.0));
			continue;
		}
		FCamp& Camp = Camps.AddDefaulted_GetRef();
		Camp.Radius = CampRadius * float(Random.FRandRange(0.88, 1.1));
		Camp.Entrance = Bend;
		Camp.Centre = Bend + FVector2D(Random.FRandRange(-150.f, 150.f), Sides[Index] * (PathHalfWidth + Camp.Radius + Random.FRandRange(120.f, 380.f)));
	}
}

float RPGZone::FLayout::GetClearance(const FVector2D& Point) const
{
	double Best = Point.Size() - StartRadius;
	Best = FMath::Min(Best, (Point - Arena).Size() - ArenaRadius);
	Best = FMath::Min(Best, (Point - Pond).Size() - PondRadius);
	for (const FCamp& Camp : Camps)
	{
		Best = FMath::Min(Best, (Point - Camp.Centre).Size() - Camp.Radius);
		Best = FMath::Min(Best, RPGZoneLayoutBuild::DistanceToSegment(Point, Camp.Entrance, Camp.Centre) - TrailHalfWidth);
	}
	double PathSquared = TNumericLimits<double>::Max();
	for (const FVector2D& Sample : Path)
	{
		PathSquared = FMath::Min(PathSquared, (Point - Sample).SizeSquared());
	}
	return float(FMath::Min(Best, FMath::Sqrt(PathSquared) - PathHalfWidth));
}

bool RPGZone::FLayout::KeepsViewOpen(const FVector2D& Point, float Height) const
{
	if (Height < 150.f)
	{
		return true;
	}
	// The hidden strip is Height / tan(52). A little overlap at its far end is fine.
	const double Hidden = Height * 0.65;
	return GetClearance(Point + FVector2D(Hidden * 0.5, 0.0)) > 0.f && GetClearance(Point + FVector2D(Hidden, 0.0)) > 0.f;
}

bool RPGZone::FLayout::IsInside(const FVector2D& Point, float Margin) const
{
	const FVector2D Offset = Point - Centre;
	return FMath::Abs(Offset.X) < HalfExtent - Margin && FMath::Abs(Offset.Y) < HalfExtent - Margin;
}
