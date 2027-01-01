#pragma once

#include "CoreMinimal.h"

/**
 * The map of an open world as a grid of cells that the player has seen or not. World X is up on the map and world Y is to the right.
 * The saves hold one bit for each cell: changing the numbers forgets what was seen.
 */
struct FRPGMapGrid
{
	static constexpr int32 Columns = 64;
	static constexpr int32 Rows = 36;

	/** The part of the world that the picture shows. */
	FBox2D Area = FBox2D(ForceInit);

	FRPGMapGrid() = default;
	/** MapArea of a zone: lowest X and Y, highest X and Y. */
	explicit FRPGMapGrid(const TArray<double>& MapArea)
	{
		if (MapArea.Num() == 4)
		{
			Area = FBox2D(FVector2D(MapArea[0], MapArea[1]), FVector2D(MapArea[2], MapArea[3]));
		}
	}

	bool IsValid() const { return Area.bIsValid && Area.GetArea() > 0.0; }

	/** From the top left of the picture, 0 to 1. */
	FVector2D ToMap(const FVector2D& World) const
	{
		const FVector2D Size = Area.GetSize();
		return FVector2D((World.Y - Area.Min.Y) / Size.Y, (Area.Max.X - World.X) / Size.X);
	}

	static bool IsSeen(const TArray<uint8>& Seen, int32 Column, int32 Row)
	{
		const int32 Bit = Row * Columns + Column;
		return Column >= 0 && Column < Columns && Row >= 0 && Row < Rows && Seen.IsValidIndex(Bit / 8) && (Seen[Bit / 8] & (1 << (Bit % 8))) != 0;
	}

	/** Uncovers everything around a point. True when something new was seen. */
	bool See(TArray<uint8>& Seen, const FVector2D& World, double Radius) const
	{
		constexpr int32 Bytes = (Columns * Rows + 7) / 8;
		if (!IsValid())
		{
			return false;
		}
		if (Seen.Num() != Bytes)
		{
			Seen.Init(0, Bytes);
		}
		const FVector2D Cell(Area.GetSize().X / Rows, Area.GetSize().Y / Columns);
		const int32 Reach = FMath::CeilToInt32(Radius / FMath::Min(Cell.X, Cell.Y));
		const FVector2D Middle = ToMap(World) * FVector2D(Columns, Rows);
		bool bNew = false;
		for (int32 Row = FMath::Max(0, FMath::FloorToInt32(Middle.Y) - Reach); Row <= FMath::Min(Rows - 1, FMath::FloorToInt32(Middle.Y) + Reach); ++Row)
		{
			for (int32 Column = FMath::Max(0, FMath::FloorToInt32(Middle.X) - Reach); Column <= FMath::Min(Columns - 1, FMath::FloorToInt32(Middle.X) + Reach); ++Column)
			{
				const FVector2D Away = (FVector2D(Column + 0.5, Row + 0.5) - Middle) * FVector2D(Cell.Y, Cell.X);
				if (Away.Size() <= Radius && !IsSeen(Seen, Column, Row))
				{
					const int32 Bit = Row * Columns + Column;
					Seen[Bit / 8] |= static_cast<uint8>(1 << (Bit % 8));
					bNew = true;
				}
			}
		}
		return bNew;
	}
};
