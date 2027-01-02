#include "World/RPGOpenWorldComponent.h"

#include "Algo/Reverse.h"
#include "Async/ParallelFor.h"
#include "Components/BoxComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGTerrain.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/PlatformTime.h"
#include "RPG.h"

namespace RPGOpenWorld
{
	/** A place comes when the player is closer than the first and goes when they are further away than the second, in cm. */
	constexpr double LoadRange = 9000.0;
	constexpr double DropRange = 14000.0;
	/** How many are there at once. Tools/Data/world.py checks that no more are ever in sight. */
	constexpr int32 MostPlaces = 3;
	/** While the player is dead or on the way, the places around the fire are added. */
	constexpr int32 MostPlacesWithTwoEyes = 5;
	/** A place only makes room for one that is this much closer, so that two do not take turns. */
	constexpr double Preference = 800.0;
	constexpr double ChoiceInterval = 0.25;
	/** Work in one frame, in seconds. Together with the engine's own time for loading it has to stay below a hitch of 8 ms. */
	constexpr double Slice = 0.002;
	/** Half the way over which the light passes from one place to the next. */
	constexpr double Passing = 1000.0;
	constexpr double WallHeight = 1500.0;

	/** What is left of a wall when a hole is cut into it. */
	void Cut(const FBox2D& Wall, const FBox2D& Hole, TArray<FBox2D>& Out)
	{
		const FVector2D Low = FVector2D::Max(Wall.Min, Hole.Min);
		const FVector2D High = FVector2D::Min(Wall.Max, Hole.Max);
		if (Low.X >= High.X || Low.Y >= High.Y)
		{
			Out.Add(Wall);
			return;
		}
		const FBox2D Pieces[] = {
			FBox2D(Wall.Min, FVector2D(Low.X, Wall.Max.Y)), FBox2D(FVector2D(High.X, Wall.Min.Y), Wall.Max),
			FBox2D(FVector2D(Low.X, Wall.Min.Y), FVector2D(High.X, Low.Y)), FBox2D(FVector2D(Low.X, High.Y), FVector2D(High.X, Wall.Max.Y)) };
		for (const FBox2D& Piece : Pieces)
		{
			if (Piece.Max.X - Piece.Min.X > 1.0 && Piece.Max.Y - Piece.Min.Y > 1.0)
			{
				Out.Add(Piece);
			}
		}
	}

	void Open(FRPGStageData& Stage, const FBox2D& Hole)
	{
		TArray<FRPGStageBlocker> Left;
		for (const FRPGStageBlocker& Blocker : Stage.Blockers)
		{
			TArray<FBox2D> Pieces;
			Cut(FBox2D(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max)), Hole, Pieces);
			for (const FBox2D& Piece : Pieces)
			{
				FRPGStageBlocker& Added = Left.AddDefaulted_GetRef();
				Added.Min = { Piece.Min.X, Piece.Min.Y };
				Added.Max = { Piece.Max.X, Piece.Max.Y };
			}
		}
		Stage.Blockers = MoveTemp(Left);
		Stage.Floors.Append({ Hole.Min.X, Hole.Min.Y, Hole.Max.X, Hole.Max.Y });
	}
}

// --- The ground that can be walked to -----------------------------------------------------------------------------------

void FRPGReach::Reset(const FBox2D& Bounds)
{
	Low = Bounds.Min;
	Size = FIntPoint(FMath::CeilToInt32(Bounds.GetSize().X / Cell) + 1, FMath::CeilToInt32(Bounds.GetSize().Y / Cell) + 1);
	Free.Init(false, Size.X * Size.Y);
	Seen.Init(false, Size.X * Size.Y);
}

void FRPGReach::Set(const FBox2D& Area, bool bFree)
{
	// The cells whose middle lies inside
	const int32 Left = FMath::Max(0, FMath::CeilToInt32((Area.Min.X - Low.X) / Cell - 0.5));
	const int32 Right = FMath::Min(Size.X - 1, FMath::FloorToInt32((Area.Max.X - Low.X) / Cell - 0.5));
	const int32 Bottom = FMath::Max(0, FMath::CeilToInt32((Area.Min.Y - Low.Y) / Cell - 0.5));
	const int32 Top = FMath::Min(Size.Y - 1, FMath::FloorToInt32((Area.Max.Y - Low.Y) / Cell - 0.5));
	for (int32 Y = Bottom; Y <= Top && Left <= Right; ++Y)
	{
		Free.SetRange(Y * Size.X + Left, Right - Left + 1, bFree);
	}
}

int32 FRPGReach::Walk(const FVector2D& From)
{
	TArray<FIntPoint> Open;
	int32 Count = 0;
	const auto Visit = [this, &Open, &Count](const FIntPoint& At)
	{
		const int32 Index = ToIndex(At);
		if (Index != INDEX_NONE && Free[Index] && !Seen[Index])
		{
			Seen[Index] = true;
			++Count;
			Open.Add(At);
		}
	};
	// The point itself may be a little too close to a wall.
	const FIntPoint Middle = ToCell(From);
	for (int32 Y = -1; Y <= 1; ++Y)
	{
		for (int32 X = -1; X <= 1; ++X)
		{
			Visit(Middle + FIntPoint(X, Y));
		}
	}
	while (Open.Num() > 0)
	{
		const FIntPoint At = Open.Pop(EAllowShrinking::No);
		Visit(At + FIntPoint(1, 0));
		Visit(At + FIntPoint(-1, 0));
		Visit(At + FIntPoint(0, 1));
		Visit(At + FIntPoint(0, -1));
	}
	return Count;
}

bool FRPGReach::Has(const FVector2D& Point) const
{
	const int32 Index = ToIndex(ToCell(Point));
	return Index != INDEX_NONE && Seen[Index];
}

// --- Places ----------------------------------------------------------------------------------------------------------

bool FRPGPlace::HasFloor(const FVector2D& Point) const
{
	return Floors.ContainsByPredicate([&Point](const FBox2D& Floor) { return Floor.IsInsideOrOn(Point); });
}

double FRPGPlace::GetDistance(const FVector2D& Point) const
{
	double Best = TNumericLimits<double>::Max();
	for (const FBox2D& Floor : Floors)
	{
		Best = FMath::Min(Best, Floor.ComputeSquaredDistanceToPoint(Point));
	}
	return FMath::Sqrt(Best);
}

bool FRPGPlace::IsOpen(const FVector2D& Point, double Body) const
{
	const FVector2D Own = Point - Origin;
	return HasFloor(Point) && (!Reach || Reach->Has(Point)) && !Stage->Blockers.ContainsByPredicate([&Own, Body](const FRPGStageBlocker& Blocker)
	{
		return FBox2D(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max)).ExpandBy(Body).IsInsideOrOn(Own);
	});
}

FVector2D FRPGPlace::FindOpen(const FVector2D& Point, double Within, double Body) const
{
	constexpr double StepLength = 70.0;
	for (double Radius = 0.0; Radius <= Within; Radius += StepLength)
	{
		const int32 Count = Radius <= 0.0 ? 1 : FMath::CeilToInt32(UE_DOUBLE_TWO_PI * Radius / StepLength);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const double Angle = UE_DOUBLE_TWO_PI * Index / Count;
			const FVector2D Spot = Point + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Radius;
			if (IsOpen(Spot, Body))
			{
				return Spot;
			}
		}
	}
	return Point;
}

FBox2D FRPGPlace::BoxToWorld(const TArray<double>& Area, int32 First) const
{
	const FBox2D Own = FRPGEncounterData::ToBox(Area, First);
	return Own.bIsValid ? Own.ShiftBy(Origin) : Own;
}

URPGOpenWorldComponent::URPGOpenWorldComponent()
{
	// The zone generator ticks it, because it also decides when the player is somewhere else.
	PrimaryComponentTick.bCanEverTick = false;
}

bool URPGOpenWorldComponent::Build(const TArray<FRPGPlaceRow>& Rows, TArray<TObjectPtr<USceneComponent>>& OutWalls)
{
	const double Begun = FPlatformTime::Seconds();
	const URPGTerrainSubsystem* Terrain = GetWorld()->GetSubsystem<URPGTerrainSubsystem>();
	const bool bHeights = Terrain && Terrain->IsThere();
	TArray<TSharedPtr<FRPGStageData>> Stages;
	Stages.SetNum(Rows.Num());
	ParallelFor(Rows.Num(), [&Rows, &Stages](int32 Index)
	{
		const TSharedRef<FRPGStageData> Stage = MakeShared<FRPGStageData>();
		if (FRPGStageData::Load(Rows[Index].Stage, *Stage))
		{
			Stages[Index] = Stage;
		}
	});

	Places.Reset();
	Bounds = FBox2D(ForceInit);
	for (int32 Index = 0; Index < Rows.Num(); ++Index)
	{
		if (!Stages[Index])
		{
			UE_LOG(LogRPG, Error, TEXT("The stage of %s could not be read"), *Rows[Index].Id.ToString());
			continue;
		}
		FRPGStageData& Stage = *Stages[Index];
		FRPGPlace& Place = Places.AddDefaulted_GetRef();
		Place.Row = Rows[Index];
		Place.Origin = FRPGEncounterData::ToPoint(Place.Row.At);
		for (const FRPGPlaceOpening& Opening : Place.Row.Open)
		{
			const FBox2D Hole = FRPGEncounterData::ToBox(Opening.Area);
			const bool bLeadsSomewhere = Opening.To.IsNone() || Rows.ContainsByPredicate([&Opening](const FRPGPlaceRow& Row) { return Row.Id == Opening.To; });
			if (Hole.bIsValid && bLeadsSomewhere)
			{
				RPGOpenWorld::Open(Stage, Hole);
			}
		}
		for (int32 First = 0; First + 3 < Stage.Floors.Num(); First += 4)
		{
			const FBox2D Floor = Place.BoxToWorld(Stage.Floors, First);
			Place.Floors.Add(Floor);
			Place.Box += Floor;
		}
		Bounds += Place.Box;
		Place.Assets = FRPGStageBuilder::ListAssets(Stage, Place.Row.Stage);

		// The walls stay for good.
		for (const FRPGStageBlocker& Blocker : Stage.Blockers)
		{
			if (Blocker.Min.Num() != 2 || Blocker.Max.Num() != 2)
			{
				continue;
			}
			const FBox2D Area = FBox2D(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max)).ShiftBy(Place.Origin);
			UBoxComponent* Box = NewObject<UBoxComponent>(GetOwner());
			// A long wall on a slope reaches down to its lower end.
			const double Sunk = bHeights ? FMath::Min(400.0, 0.6 * FMath::Max(Area.GetSize().X, Area.GetSize().Y)) : 0.0;
			Box->SetBoxExtent(FVector(Area.GetExtent(), (RPGOpenWorld::WallHeight + Sunk) * 0.5), false);
			Box->SetRelativeLocation(FVector(Area.GetCenter(), RPGTerrain::GetZ(this, Area.GetCenter(), 0.0) + RPGOpenWorld::WallHeight * 0.5 - 50.0 - Sunk * 0.5));
			Box->SetMobility(EComponentMobility::Movable);
			Box->SetCollisionObjectType(ECC_WorldStatic);
			Box->SetCollisionResponseToAllChannels(ECR_Block);
			Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
			Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
			Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
			Box->SetCanEverAffectNavigation(false);
			Box->SetupAttachment(GetOwner()->GetRootComponent());
			Box->RegisterComponent();
			OutWalls.Add(Box);
		}
		Place.Stage = Stages[Index];
	}

	// Who can walk where. All floors first, then all walls: a neighbour's wall counts as well.
	const TSharedRef<FRPGReach> Reach = MakeShared<FRPGReach>();
	if (Places.Num() > 0)
	{
		Reach->Reset(Bounds);
		for (const FRPGPlace& Place : Places)
		{
			for (const FBox2D& Floor : Place.Floors)
			{
				Reach->Set(Floor, true);
			}
		}
		for (const FRPGPlace& Place : Places)
		{
			for (const FRPGStageBlocker& Blocker : Place.Stage->Blockers)
			{
				if (Blocker.Min.Num() == 2 && Blocker.Max.Num() == 2)
				{
					Reach->Set(FBox2D(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max)).ShiftBy(Place.Origin).ExpandBy(FRPGReach::Body), false);
				}
			}
		}
		Reach->Walk(GetStart());
		for (FRPGPlace& Place : Places)
		{
			for (int32 First = 0; First + 1 < Place.Row.Spots.Num(); First += 2)
			{
				const FVector2D Spot = Place.Origin + FVector2D(Place.Row.Spots[First], Place.Row.Spots[First + 1]);
				if (!Reach->Has(Spot) && Reach->Walk(Spot) > 0)
				{
					UE_LOG(LogRPG, Warning, TEXT("World: the spot %.0f %.0f in %s cannot be walked to"), Spot.X - Place.Origin.X, Spot.Y - Place.Origin.Y, *Place.Row.Id.ToString());
				}
			}
			Place.Reach = Reach;
		}
	}

	// The road map
	Floors.Reset();
	for (const FRPGPlace& Place : Places)
	{
		Floors.Append(Place.Floors);
	}
	Joints.Reset();
	Joints.SetNum(Floors.Num());
	for (int32 A = 0; A < Floors.Num(); ++A)
	{
		for (int32 B = A + 1; B < Floors.Num(); ++B)
		{
			if (Floors[A].Intersect(Floors[B]))
			{
				const FVector2D Point = (FVector2D::Max(Floors[A].Min, Floors[B].Min) + FVector2D::Min(Floors[A].Max, Floors[B].Max)) * 0.5;
				Joints[A].Add({ B, Point });
				Joints[B].Add({ A, Point });
			}
		}
	}
	UE_LOG(LogRPG, Log, TEXT("World: %d places, %d floors and %d walls in %.0f ms"), Places.Num(), Floors.Num(), OutWalls.Num(), (FPlatformTime::Seconds() - Begun) * 1000.0);
	return Places.Num() > 0;
}

void URPGOpenWorldComponent::Clear()
{
	for (FRPGPlace& Place : Places)
	{
		if (Place.IsLive())
		{
			Leave(Place);
		}
		TearDown(Place, TNumericLimits<double>::Max());
	}
	Places.Reset();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->Floors.Reset();
		Events->Flames.Reset();
		Events->Waters.Reset();
	}
}

const FRPGPlace* URPGOpenWorldComponent::FindPlace(FName PlaceId) const
{
	return Places.FindByPredicate([PlaceId](const FRPGPlace& Place) { return Place.Row.Id == PlaceId; });
}

const FRPGPlace* URPGOpenWorldComponent::FindPlaceAt(const FVector2D& Point, FName Keep) const
{
	const FRPGPlace* Kept = Keep.IsNone() ? nullptr : FindPlace(Keep);
	if (Kept && Kept->HasFloor(Point))
	{
		return Kept;
	}
	const FRPGPlace* Best = nullptr;
	double BestDistance = TNumericLimits<double>::Max();
	for (const FRPGPlace& Place : Places)
	{
		const double Distance = Place.GetDistance(Point);
		if (Distance < BestDistance)
		{
			BestDistance = Distance;
			Best = &Place;
		}
	}
	return Best;
}

FVector2D URPGOpenWorldComponent::GetStart() const
{
	return Places.Num() > 0 ? Places[0].ToWorld(Places[0].Stage->Encounter.Start) : FVector2D::ZeroVector;
}

URPGOpenWorldComponent::FMix URPGOpenWorldComponent::GetMix(const FVector2D& Point) const
{
	FMix Mix;
	double Nearest = TNumericLimits<double>::Max();
	double Second = TNumericLimits<double>::Max();
	for (const FRPGPlace& Place : Places)
	{
		const double Distance = Place.GetDistance(Point);
		if (Distance < Nearest)
		{
			Second = Nearest;
			Mix.Other = Mix.Main;
			Nearest = Distance;
			Mix.Main = &Place;
		}
		else if (Distance < Second)
		{
			Second = Distance;
			Mix.Other = &Place;
		}
	}
	const double Near = FMath::Max(0.05, 1.0 - Nearest / RPGOpenWorld::Passing);
	const double Far = Mix.Other ? FMath::Clamp(1.0 - Second / RPGOpenWorld::Passing, 0.0, 1.0) : 0.0;
	Mix.Share = static_cast<float>(Far / (Near + Far));
	return Mix;
}

// --- Coming and going ------------------------------------------------------------------------------------------------

void URPGOpenWorldComponent::Start(FRPGPlace& Place)
{
	Place.State = ERPGPlaceState::Loading;
	if (Place.Assets.Num() > 0)
	{
		Place.Load = UAssetManager::GetStreamableManager().RequestAsyncLoad(Place.Assets);
	}
}

void URPGOpenWorldComponent::Leave(FRPGPlace& Place)
{
	Place.Builder.Reset();
	Place.State = ERPGPlaceState::Leaving;
}

void URPGOpenWorldComponent::BeginBuilding(FRPGPlace& Place)
{
	FRPGStageSite Site;
	Site.Origin = FVector(Place.Origin, 0.0);
	Site.bWalls = false;
	Site.bGreyBoxes = Place.Stage->Grey;
	Site.Weather = Place.Box.ExpandBy(RPGOpenWorld::Passing);
	Place.Builder.Begin(*GetOwner(), Place.Stage.ToSharedRef(), Place.Row.Stage, Site);
	Place.State = ERPGPlaceState::Building;
}

void URPGOpenWorldComponent::FinishBuilding(FRPGPlace& Place)
{
	Place.State = ERPGPlaceState::Here;
	UE_LOG(LogRPG, Log, TEXT("World: %s is there, %d components"), *Place.Row.Id.ToString(), Place.Scenery.Num());
	Publish();
}

bool URPGOpenWorldComponent::TearDown(FRPGPlace& Place, double End)
{
	while (Place.Scenery.Num() > 0)
	{
		if (USceneComponent* Component = Place.Scenery.Pop(EAllowShrinking::No))
		{
			Component->DestroyComponent();
		}
		if (FPlatformTime::Seconds() >= End)
		{
			break;
		}
	}
	if (Place.Scenery.Num() > 0)
	{
		return false;
	}
	if (Place.Load)
	{
		// Also stops a load that is still under way.
		Place.Load->CancelHandle();
		Place.Load.Reset();
	}
	Place.State = ERPGPlaceState::Away;
	return true;
}

void URPGOpenWorldComponent::Choose(const FVector2D& Eye, const FVector2D* Second, bool bAtOnce)
{
	using namespace RPGOpenWorld;

	TArray<int32, TInlineAllocator<16>> Order;
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		Places[Index].Distance = FMath::Min(Places[Index].GetDistance(Eye), Second ? Places[Index].GetDistance(*Second) : TNumericLimits<double>::Max());
		Order.Add(Index);
	}
	Order.Sort([this](int32 A, int32 B) { return Places[A].Distance < Places[B].Distance; });

	const int32 Most = Second ? MostPlacesWithTwoEyes : MostPlaces;
	bool bChanged = false;
	const auto IsWanted = [&](int32 Rank) { return Rank < Most && Places[Order[Rank]].Distance < LoadRange; };
	int32 Live = 0;
	for (int32 Rank = 0; Rank < Order.Num(); ++Rank)
	{
		FRPGPlace& Place = Places[Order[Rank]];
		if (Place.IsLive() && (Place.Distance > DropRange || (bAtOnce && !IsWanted(Rank))))
		{
			Leave(Place);
			bChanged = true;
		}
		Live += Place.IsLive() ? 1 : 0;
	}
	for (int32 Rank = 0; Rank < Order.Num() && IsWanted(Rank); ++Rank)
	{
		FRPGPlace& Place = Places[Order[Rank]];
		if (Place.State != ERPGPlaceState::Away)
		{
			// Whoever is leaving has to be gone before it can come again.
			continue;
		}
		for (int32 Last = Order.Num() - 1; Live >= Most && Last > Rank; --Last)
		{
			FRPGPlace& Furthest = Places[Order[Last]];
			if (Furthest.IsLive() && Furthest.Distance > Place.Distance + Preference)
			{
				Leave(Furthest);
				--Live;
				bChanged = true;
			}
		}
		if (Live < Most)
		{
			Start(Place);
			++Live;
			bChanged = true;
		}
	}
	if (bChanged)
	{
		Publish();
	}
}

void URPGOpenWorldComponent::Stream(const FVector2D& Eye, const FVector2D* Second)
{
	const double Begun = FPlatformTime::Seconds();
	const double End = Begun + RPGOpenWorld::Slice;
	if (Begun >= NextChoice)
	{
		NextChoice = Begun + RPGOpenWorld::ChoiceInterval;
		Choose(Eye, Second, false);
	}

	// One thing at a time, and what is closest first.
	FRPGPlace* Next = nullptr;
	for (FRPGPlace& Place : Places)
	{
		const bool bReady = Place.State == ERPGPlaceState::Building || (Place.State == ERPGPlaceState::Loading && (!Place.Load || Place.Load->HasLoadCompleted()));
		if (bReady && (!Next || Place.Distance < Next->Distance))
		{
			Next = &Place;
		}
	}
	if (Next && Next->State == ERPGPlaceState::Loading)
	{
		BeginBuilding(*Next);
	}
	else if (Next && Next->Builder.Advance(Next->Scenery, RPGOpenWorld::Slice))
	{
		FinishBuilding(*Next);
	}
	for (FRPGPlace& Place : Places)
	{
		if (Place.State == ERPGPlaceState::Leaving && FPlatformTime::Seconds() < End)
		{
			TearDown(Place, End);
		}
		else if (Place.State == ERPGPlaceState::Building || Place.State == ERPGPlaceState::Here)
		{
			Place.Builder.Tick(GetWorld()->GetTimeSeconds());
		}
	}
	WorstSlice = FMath::Max(WorstSlice, FPlatformTime::Seconds() - Begun);
}

void URPGOpenWorldComponent::LoadAround(const FVector2D& Eye)
{
	const double Begun = FPlatformTime::Seconds();
	// Twice, because a place that is still leaving cannot come back in the same breath.
	for (int32 Pass = 0; Pass < 2; ++Pass)
	{
		Choose(Eye, nullptr, true);
		for (FRPGPlace& Place : Places)
		{
			if (Place.State == ERPGPlaceState::Leaving)
			{
				TearDown(Place, TNumericLimits<double>::Max());
			}
		}
	}
	for (FRPGPlace& Place : Places)
	{
		if (Place.State == ERPGPlaceState::Loading)
		{
			if (Place.Load)
			{
				Place.Load->WaitUntilComplete();
			}
			BeginBuilding(Place);
		}
		if (Place.State == ERPGPlaceState::Building)
		{
			Place.Builder.Advance(Place.Scenery, UE_DOUBLE_BIG_NUMBER);
			FinishBuilding(Place);
		}
	}
	Publish();
	UE_LOG(LogRPG, Log, TEXT("World: loaded around %s in %.0f ms"), *Eye.ToString(), (FPlatformTime::Seconds() - Begun) * 1000.0);
}

double URPGOpenWorldComponent::TakeWorstSlice()
{
	const double Result = WorstSlice;
	WorstSlice = 0.0;
	return Result;
}

void URPGOpenWorldComponent::Publish() const
{
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Events)
	{
		return;
	}
	Events->Floors.Reset();
	Events->Flames.Reset();
	Events->Waters.Reset();
	for (const FRPGPlace& Place : Places)
	{
		if (!Place.IsLive())
		{
			continue;
		}
		Events->Floors.Append(Place.Floors);
		Place.Builder.ListWaters(Events->Waters);
		const FVector Origin(Place.Origin, 0.0);
		for (const FRPGStageEffect& Effect : Place.Stage->Effects)
		{
			if (Effect.Kind == TEXT("flame") && Effect.At.Num() == 3)
			{
				Events->Flames.Add(Origin + FVector(Effect.At[0], Effect.At[1], Effect.At[2]));
			}
		}
	}
}

// --- Roads -----------------------------------------------------------------------------------------------------------

bool FRPGReach::IsWide(const FVector2D& Point) const
{
	return Has(Point) && Has(Point + FVector2D(Cell, 0.0)) && Has(Point - FVector2D(Cell, 0.0)) && Has(Point + FVector2D(0.0, Cell)) && Has(Point - FVector2D(0.0, Cell));
}

bool FRPGReach::IsClear(const FVector2D& From, const FVector2D& To) const
{
	const int32 Steps = FMath::Max(1, FMath::CeilToInt32(FVector2D::Distance(From, To) / (Cell * 0.5)));
	for (int32 Index = 1; Index < Steps; ++Index)
	{
		if (!IsWide(FMath::Lerp(From, To, static_cast<double>(Index) / Steps)))
		{
			return false;
		}
	}
	return true;
}

FVector2D FRPGReach::Snap(const FVector2D& Point, double Within) const
{
	if (Has(Point))
	{
		return Point;
	}
	FVector2D Best = Point;
	double BestDistance = TNumericLimits<double>::Max();
	const int32 Most = FMath::CeilToInt32(Within / Cell);
	for (int32 X = -Most; X <= Most; ++X)
	{
		for (int32 Y = -Most; Y <= Most; ++Y)
		{
			const FVector2D Near = Point + FVector2D(X, Y) * Cell;
			const double Distance = FVector2D::DistSquared(Near, Point);
			if (Distance < BestDistance && Has(Near))
			{
				Best = Near;
				BestDistance = Distance;
			}
		}
	}
	return Best;
}

bool FRPGReach::AddWay(const FVector2D& From, const FVector2D& To, double Room, TArray<FVector2D>& Out) const
{
	const FIntPoint A = ToCell(From);
	const FIntPoint B = ToCell(To);
	const int32 More = FMath::CeilToInt32(Room / Cell);
	const FIntPoint First(FMath::Max(0, FMath::Min(A.X, B.X) - More), FMath::Max(0, FMath::Min(A.Y, B.Y) - More));
	const FIntPoint Last(FMath::Min(Size.X - 1, FMath::Max(A.X, B.X) + More), FMath::Min(Size.Y - 1, FMath::Max(A.Y, B.Y) + More));
	const FIntPoint Wide(Last.X - First.X + 1, Last.Y - First.Y + 1);
	if (ToIndex(A) == INDEX_NONE || ToIndex(B) == INDEX_NONE)
	{
		return false;
	}

	struct FOpen
	{
		float Rank;
		int32 Index;
		bool operator<(const FOpen& Other) const { return Rank < Other.Rank; }
	};
	const auto ToLocal = [&First, &Wide](const FIntPoint& At) { return (At.Y - First.Y) * Wide.X + At.X - First.X; };
	const auto IsFree = [this, &First, &Last](const FIntPoint& At)
	{
		return At.X >= First.X && At.Y >= First.Y && At.X <= Last.X && At.Y <= Last.Y && Seen[At.Y * Size.X + At.X];
	};
	TArray<float> Cost;
	Cost.Init(TNumericLimits<float>::Max(), Wide.X * Wide.Y);
	TArray<int32> Before;
	Before.Init(INDEX_NONE, Wide.X * Wide.Y);
	TArray<FOpen> Heap;
	const int32 Goal = ToLocal(B);
	Cost[ToLocal(A)] = 0.f;
	Heap.HeapPush({ 0.f, ToLocal(A) });
	while (Heap.Num() > 0)
	{
		FOpen Next;
		Heap.HeapPop(Next, EAllowShrinking::No);
		if (Next.Index == Goal)
		{
			break;
		}
		const FIntPoint Here(First.X + Next.Index % Wide.X, First.Y + Next.Index / Wide.X);
		const float Paid = Cost[Next.Index];
		if (Next.Rank > Paid + FVector2f(Here - B).Size() + 0.01f)
		{
			continue;
		}
		for (int32 X = -1; X <= 1; ++X)
		{
			for (int32 Y = -1; Y <= 1; ++Y)
			{
				const FIntPoint There = Here + FIntPoint(X, Y);
				// Never across a corner
				if ((X == 0 && Y == 0) || !IsFree(There) || !IsFree(Here + FIntPoint(X, 0)) || !IsFree(Here + FIntPoint(0, Y)))
				{
					continue;
				}
				const int32 Index = ToLocal(There);
				// Through a gap between two rocks only when the way around is long
				const bool bTight = !IsFree(There + FIntPoint(1, 0)) || !IsFree(There - FIntPoint(1, 0)) || !IsFree(There + FIntPoint(0, 1)) || !IsFree(There - FIntPoint(0, 1));
				const float Price = Paid + (X != 0 && Y != 0 ? UE_SQRT_2 : 1.f) * (bTight ? 5.f : 1.f);
				if (Price < Cost[Index])
				{
					Cost[Index] = Price;
					Before[Index] = Next.Index;
					Heap.HeapPush({ Price + FVector2f(There - B).Size(), Index });
				}
			}
		}
	}
	if (Before[Goal] == INDEX_NONE)
	{
		return Goal == ToLocal(A);
	}

	// From the cells only the corners are kept
	TArray<FVector2D> Cells;
	for (int32 Index = Goal; Index != INDEX_NONE; Index = Before[Index])
	{
		Cells.Add(Low + (FVector2D(First.X + Index % Wide.X, First.Y + Index / Wide.X) + 0.5) * Cell);
	}
	Algo::Reverse(Cells);
	Cells.Last() = To;
	for (int32 Index = 0; Index < Cells.Num() - 1;)
	{
		int32 Far = Index + 1;
		while (Far + 1 < Cells.Num() && IsClear(Cells[Index], Cells[Far + 1]))
		{
			++Far;
		}
		Out.Add(Cells[Far]);
		Index = Far;
	}
	return true;
}

TArray<FVector2D> URPGOpenWorldComponent::FindRoad(const FVector2D& From, const FVector2D& To) const
{
	// Not from floor to floor: behind a wall there is floor as well, and the way around it would lead back to where it began
	const FRPGReach* Reach = Places.Num() > 0 ? Places[0].Reach.Get() : nullptr;
	if (!Reach)
	{
		return FindPassages(From, To);
	}
	const FVector2D First = Reach->Snap(From, 300.0);
	const FVector2D Last = Reach->Snap(To, 400.0);
	TArray<FVector2D> Road;
	if (!Reach->IsClear(First, Last))
	{
		// Most ways are short. The whole land is only searched when nothing closer leads there.
		for (const double Room : { 1500.0, 6000.0, 1.0e6 })
		{
			if (Reach->AddWay(First, Last, Room, Road))
			{
				break;
			}
			Road.Reset();
		}
	}
	if (Road.IsEmpty())
	{
		Road.Add(Last);
	}
	if (Reach->IsClear(Last, To))
	{
		Road.Last() = To;
	}
	return Road;
}

TArray<FVector2D> URPGOpenWorldComponent::FindPassages(const FVector2D& From, const FVector2D& To) const
{
	TArray<FVector2D> Road;
	if (Floors.IsEmpty())
	{
		return { To };
	}
	const auto FindFloor = [this](const FVector2D& Point)
	{
		int32 Best = 0;
		for (int32 Index = 1; Index < Floors.Num(); ++Index)
		{
			if (Floors[Index].ComputeSquaredDistanceToPoint(Point) < Floors[Best].ComputeSquaredDistanceToPoint(Point))
			{
				Best = Index;
			}
		}
		return Best;
	};
	const int32 Goal = FindFloor(To);
	const int32 First = FindFloor(From);

	// The shortest way over the floors, each entered where it meets the one before. There are about a hundred.
	struct FNode
	{
		double Cost = TNumericLimits<double>::Max();
		FVector2D Entry = FVector2D::ZeroVector;
		int32 Before = INDEX_NONE;
		bool bDone = false;
	};
	TArray<FNode> Nodes;
	Nodes.SetNum(Floors.Num());
	Nodes[First].Cost = 0.0;
	Nodes[First].Entry = From;
	while (true)
	{
		int32 Here = INDEX_NONE;
		for (int32 Index = 0; Index < Nodes.Num(); ++Index)
		{
			if (!Nodes[Index].bDone && Nodes[Index].Cost < TNumericLimits<double>::Max() && (Here == INDEX_NONE || Nodes[Index].Cost < Nodes[Here].Cost))
			{
				Here = Index;
			}
		}
		if (Here == INDEX_NONE || Here == Goal)
		{
			break;
		}
		Nodes[Here].bDone = true;
		for (const FJoint& Joint : Joints[Here])
		{
			const double Cost = Nodes[Here].Cost + FVector2D::Distance(Nodes[Here].Entry, Joint.Point);
			if (Cost < Nodes[Joint.Floor].Cost)
			{
				Nodes[Joint.Floor].Cost = Cost;
				Nodes[Joint.Floor].Entry = Joint.Point;
				Nodes[Joint.Floor].Before = Here;
			}
		}
	}
	Road.Add(To);
	for (int32 Index = Goal; Index != First && Nodes[Index].Before != INDEX_NONE; Index = Nodes[Index].Before)
	{
		Road.Add(Nodes[Index].Entry);
	}
	Algo::Reverse(Road);
	return Road;
}

double URPGOpenWorldComponent::GetRoadLength(const FVector2D& From, const FVector2D& To) const
{
	double Length = 0.0;
	FVector2D Last = From;
	for (const FVector2D& Point : FindPassages(From, To))
	{
		Length += FVector2D::Distance(Last, Point);
		Last = Point;
	}
	return Length;
}
