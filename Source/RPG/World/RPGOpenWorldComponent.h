#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataRows.h"
#include "World/RPGStage.h"
#include "RPGOpenWorldComponent.generated.h"

struct FStreamableHandle;

enum class ERPGPlaceState : uint8
{
	/** Only its walls and its ground are there. */
	Away,
	/** The disk is reading. */
	Loading,
	/** A few models more in every frame. */
	Building,
	Here,
	/** A few models less in every frame. */
	Leaving
};

/** The ground of a whole world that can be walked to. Behind the trees there is floor too, and nobody may ever stand on it. */
struct FRPGReach
{
	static constexpr double Cell = 50.0;
	/** Half the width of the one who walks. */
	static constexpr double Body = 42.0;

	FVector2D Low = FVector2D::ZeroVector;
	FIntPoint Size = FIntPoint::ZeroValue;
	TBitArray<> Free;
	TBitArray<> Seen;

	void Reset(const FBox2D& Bounds);
	void Set(const FBox2D& Area, bool bFree);
	/** Everything that can be walked to from a point. Returns how many cells were new. */
	int32 Walk(const FVector2D& From);
	bool Has(const FVector2D& Point) const;
	/** No wall within a step: where a way should rather lead. */
	bool IsWide(const FVector2D& Point) const;
	/** Everything between two points can be walked on, with room to both sides. */
	bool IsClear(const FVector2D& From, const FVector2D& To) const;
	/** The closest point that can be walked to, or the point itself. */
	FVector2D Snap(const FVector2D& Point, double Within) const;
	/** Adds the corners of the way around whatever lies between two points, without From and with To. Looks no further than Room around them. */
	bool AddWay(const FVector2D& From, const FVector2D& To, double Room, TArray<FVector2D>& Out) const;

private:
	FIntPoint ToCell(const FVector2D& Point) const { return FIntPoint(FMath::FloorToInt32((Point.X - Low.X) / Cell), FMath::FloorToInt32((Point.Y - Low.Y) / Cell)); }
	int32 ToIndex(const FIntPoint& At) const { return At.X >= 0 && At.Y >= 0 && At.X < Size.X && At.Y < Size.Y ? At.Y * Size.X + At.X : INDEX_NONE; }
};

/** One place of an open world: a stage that stands somewhere. */
USTRUCT()
struct FRPGPlace
{
	GENERATED_BODY()

	UPROPERTY() FRPGPlaceRow Row;
	/** Everything that can be seen of it. */
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Scenery;

	/** As in its file, in its own coordinates, but with the openings cut into its walls and added to its floors. */
	TSharedPtr<const FRPGStageData> Stage;
	FVector2D Origin = FVector2D::ZeroVector;
	/** In the coordinates of the world. */
	TArray<FBox2D> Floors;
	FBox2D Box = FBox2D(ForceInit);
	/** The same one for all places. */
	TSharedPtr<const FRPGReach> Reach;

	TArray<FSoftObjectPath> Assets;
	TSharedPtr<FStreamableHandle> Load;
	FRPGStageBuilder Builder;
	ERPGPlaceState State = ERPGPlaceState::Away;
	/** From the player to its nearest floor, when that was last looked at. */
	double Distance = 0.0;

	bool IsLive() const { return State != ERPGPlaceState::Away && State != ERPGPlaceState::Leaving; }
	bool HasFloor(const FVector2D& Point) const;
	double GetDistance(const FVector2D& Point) const;
	/** On ground that can be walked to and away from every wall, with room for a body around it. */
	bool IsOpen(const FVector2D& Point, double Body) const;
	/** The open ground closest to a point, or the point itself when there is none that close. */
	FVector2D FindOpen(const FVector2D& Point, double Within, double Body = 70.0) const;
	/** From two or four numbers in the coordinates of the stage. */
	FVector2D ToWorld(const TArray<double>& Point) const { return Origin + FRPGEncounterData::ToPoint(Point); }
	FBox2D BoxToWorld(const TArray<double>& Area, int32 First = 0) const;
};

/**
 * The places of an open world. All walls and all ground are there from the start, so nobody ever falls out of it. What can be seen of a
 * place comes when the player is close and goes when they are far away, a little in every frame.
 */
UCLASS()
class RPG_API URPGOpenWorldComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGOpenWorldComponent();

	/** Reads every stage and puts up the walls, which OutWalls owns. False when there is not a single place. */
	bool Build(const TArray<FRPGPlaceRow>& Rows, TArray<TObjectPtr<USceneComponent>>& OutWalls);
	/** Takes everything away that can be seen. */
	void Clear();

	/** Call it in every frame. Second is another point that will soon matter, such as the fire where the dead wake up. */
	void Stream(const FVector2D& Eye, const FVector2D* Second);
	/** What is around a point, now and however long it takes. For a black screen. */
	void LoadAround(const FVector2D& Eye);

	const TArray<FRPGPlace>& GetPlaces() const { return Places; }
	/** A part of the stage that is not there any more. Forgotten when the place goes. */
	void HidePart(int32 PlaceIndex, const FString& Part) { Places[PlaceIndex].Builder.HidePart(Part); }
	const FRPGPlace* FindPlace(FName PlaceId) const;
	/** The place whose ground is under a point, or the nearest one. Keep wins where two overlap. */
	const FRPGPlace* FindPlaceAt(const FVector2D& Point, FName Keep = NAME_None) const;
	/** Of the whole world. */
	const FBox2D& GetBounds() const { return Bounds; }
	/** Where a new game begins. */
	FVector2D GetStart() const;

	/** The light and the air at a point. Near a border it is a mixture of both sides. */
	struct FMix
	{
		const FRPGPlace* Main = nullptr;
		const FRPGPlace* Other = nullptr;
		/** Share of Other, 0 to 0.5. */
		float Share = 0.f;
	};
	FMix GetMix(const FVector2D& Point) const;

	/** Points to walk to one after the other, through the passages between floors and around walls and banks of rock. Ends with To. */
	TArray<FVector2D> FindRoad(const FVector2D& From, const FVector2D& To) const;
	/** About how long that road is. Cheap: walls are not looked at. */
	double GetRoadLength(const FVector2D& From, const FVector2D& To) const;
	/** Only from floor to floor, without a look at what stands on them. */
	TArray<FVector2D> FindPassages(const FVector2D& From, const FVector2D& To) const;

	/** The longest time in seconds that Stream has taken in one frame since the last call. */
	double TakeWorstSlice();

private:
	void Choose(const FVector2D& Eye, const FVector2D* Second, bool bAtOnce);
	void Start(FRPGPlace& Place);
	void Leave(FRPGPlace& Place);
	void BeginBuilding(FRPGPlace& Place);
	void FinishBuilding(FRPGPlace& Place);
	/** True when nothing is left. */
	bool TearDown(FRPGPlace& Place, double End);
	/** Tells the others where the ground, the fires and the water are. */
	void Publish() const;

	UPROPERTY(Transient) TArray<FRPGPlace> Places;
	FBox2D Bounds = FBox2D(ForceInit);
	double NextChoice = 0.0;
	double WorstSlice = 0.0;

	/** All floors of all places, and where they meet. */
	struct FJoint
	{
		int32 Floor = 0;
		FVector2D Point = FVector2D::ZeroVector;
	};
	TArray<FBox2D> Floors;
	TArray<TArray<FJoint>> Joints;
};
