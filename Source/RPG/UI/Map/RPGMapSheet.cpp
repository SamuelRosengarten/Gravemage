#include "UI/Map/RPGMapSheet.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGMapGrid.h"
#include "Misc/Paths.h"

namespace RPGMapSheetPrivate
{
	/** OVERLAP of make_world_map.py, in shares of the panel. */
	constexpr float OverlapX = 32.f / 3840.f;
	constexpr float OverlapY = 32.f / 2160.f;
	/** Of the mesh, for each cell of the grid. */
	constexpr int32 Fine = 2;
	constexpr int32 Rings = 14;
	constexpr int32 Spokes = 56;
}

FRPGMapSheet::FRPGMapSheet(FName ZoneId)
{
	using namespace RPGMapSheetPrivate;
	const FString Folder = FPaths::ProjectContentDir() / TEXT("UI");
	const FString Name = TEXT("map_") + ZoneId.ToString();
	for (int32 Index = 0; Index < 4; ++Index)
	{
		const FString File = FString::Printf(TEXT("%s_%d.jpg"), *Name, Index);
		if (!FPaths::FileExists(Folder / File))
		{
			break;
		}
		FTile& Tile = Tiles.AddDefaulted_GetRef();
		Tile.Picture = MakeUnique<FRPGUIPicture>(File);
		const bool bRight = Index % 2 == 1;
		const bool bLow = Index / 2 == 1;
		Tile.Covers = FBox2f(FVector2f(bRight ? 0.5f - OverlapX : 0.f, bLow ? 0.5f - OverlapY : 0.f), FVector2f(bRight ? 1.f : 0.5f + OverlapX, bLow ? 1.f : 0.5f + OverlapY));
	}
	if (Tiles.Num() != 4)
	{
		// A land that was not painted yet has one small sheet.
		Tiles.Reset();
		const FString Small = Name + TEXT(".png");
		FTile& Tile = Tiles.AddDefaulted_GetRef();
		Tile.Picture = MakeUnique<FRPGUIPicture>(FPaths::FileExists(Folder / Small) ? Small : FString(TEXT("map_biome1.png")));
		Tile.Covers = FBox2f(FVector2f(0.f, 0.f), FVector2f(1.f, 1.f));
	}
	if (FPaths::FileExists(Folder / (Name + TEXT("_wood.jpg"))))
	{
		Wood = MakeUnique<FRPGUIPicture>(Name + TEXT("_wood.jpg"));
	}
	if (Tiles.ContainsByPredicate([](const FTile& Tile) { return !Tile.Picture->IsReady(); }))
	{
		Tiles.Reset();
	}
}

float FRPGMapSheet::GetSeen(const FRPGWorldMapView& View, const FVector2f& Share)
{
	const float X = Share.X * FRPGMapGrid::Columns - 0.5f;
	const float Y = Share.Y * FRPGMapGrid::Rows - 0.5f;
	const int32 Left = FMath::FloorToInt32(X);
	const int32 Top = FMath::FloorToInt32(Y);
	const auto Cell = [&View](int32 Column, int32 Row) { return FRPGMapGrid::IsSeen(View.Seen, Column, Row) ? 1.f : 0.f; };
	return FMath::BiLerp(Cell(Left, Top), Cell(Left + 1, Top), Cell(Left, Top + 1), Cell(Left + 1, Top + 1), X - Left, Y - Top);
}

FName FRPGMapSheet::FindFace(const UObject* WorldContext, FName ZoneId, const FString& PlaceName)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(WorldContext);
	const TArray<FRPGPlaceRow>* World = Data ? Data->FindWorld(ZoneId) : nullptr;
	const FRPGPlaceRow* Place = World ? World->FindByPredicate([&PlaceName](const FRPGPlaceRow& Row) { return Row.Name == PlaceName && !Row.Boss.IsNone(); }) : nullptr;
	const FRPGEnemyRow* Enemy = Place ? Data->FindEnemy(Place->Boss) : nullptr;
	return Enemy ? Enemy->GetVisualId() : Place ? Place->Boss : NAME_None;
}

void FRPGMapSheet::Spread(FRPGArtPainter& Painter, TConstArrayView<FVector2f> Places, TConstArrayView<FVector2f> Shares, TConstArrayView<FLinearColor> Colors, TConstArrayView<uint32> Order) const
{
	TArray<FVector2f> Own;
	Own.SetNumUninitialized(Shares.Num());
	for (int32 Index = 0; Index < Tiles.Num(); ++Index)
	{
		const FTile& Tile = Tiles[Index];
		const FVector2f Size = Tile.Covers.GetSize();
		TArray<uint32> Corners;
		for (int32 First = 0; First + 2 < Order.Num(); First += 3)
		{
			const FVector2f Middle = (Shares[Order[First]] + Shares[Order[First + 1]] + Shares[Order[First + 2]]) / 3.f;
			const int32 Home = Tiles.Num() == 1 ? 0 : (Middle.X >= 0.5f ? 1 : 0) + (Middle.Y >= 0.5f ? 2 : 0);
			// Nothing of a triangle that cannot be seen, and nothing from beyond the panel.
			const bool bShown = Colors[Order[First]].A + Colors[Order[First + 1]].A + Colors[Order[First + 2]].A > 0.01f;
			if (Home == Index && bShown && Middle.X > 0.f && Middle.X < 1.f && Middle.Y > 0.f && Middle.Y < 1.f)
			{
				Corners.Append({ Order[First], Order[First + 1], Order[First + 2] });
			}
		}
		if (Corners.IsEmpty())
		{
			continue;
		}
		for (int32 Point = 0; Point < Shares.Num(); ++Point)
		{
			Own[Point] = (Shares[Point] - Tile.Covers.Min) / Size;
		}
		Painter.Mesh(*Tile.Picture, Places, Own, Colors, MoveTemp(Corners));
	}
}

void FRPGMapSheet::Draw(FRPGArtPainter& Painter, const FVector2f& Corner, const FVector2f& Size, TFunctionRef<float(const FVector2f&)> Paint) const
{
	using namespace RPGMapSheetPrivate;
	if (Wood.IsValid())
	{
		Painter.Sheet(*Wood, Corner.X, Corner.Y, Size.X, Size.Y);
	}
	constexpr int32 Columns = FRPGMapGrid::Columns * Fine;
	constexpr int32 Rows = FRPGMapGrid::Rows * Fine;
	TArray<FVector2f> Places;
	TArray<FVector2f> Shares;
	TArray<FLinearColor> Colors;
	TArray<uint32> Order;
	const int32 Count = (Columns + 1) * (Rows + 1);
	Places.Reserve(Count);
	Shares.Reserve(Count);
	Colors.Reserve(Count);
	for (int32 Row = 0; Row <= Rows; ++Row)
	{
		for (int32 Column = 0; Column <= Columns; ++Column)
		{
			const FVector2f Share(static_cast<float>(Column) / Columns, static_cast<float>(Row) / Rows);
			Shares.Add(Share);
			Places.Add(Corner + Share * Size);
			// The paint ends before the panel does.
			const float Rim = FMath::Min(FMath::Min(Column, Columns - Column), FMath::Min(Row, Rows - Row)) / (1.5f * Fine);
			Colors.Add(FLinearColor(1.f, 1.f, 1.f, FMath::Clamp(Paint(Share), 0.f, 1.f) * FMath::Clamp(Rim, 0.f, 1.f)));
		}
	}
	for (int32 Row = 0; Row < Rows; ++Row)
	{
		for (int32 Column = 0; Column < Columns; ++Column)
		{
			const uint32 First = Row * (Columns + 1) + Column;
			const uint32 Below = First + Columns + 1;
			Order.Append({ First, First + 1, Below + 1, First, Below + 1, Below });
		}
	}
	Spread(Painter, Places, Shares, Colors, Order);
}

void FRPGMapSheet::DrawRound(FRPGArtPainter& Painter, const FVector2f& Middle, float Radius, const FVector2f& Share, const FVector2f& Reach, TFunctionRef<float(const FVector2f&)> Paint) const
{
	using namespace RPGMapSheetPrivate;
	TArray<FVector2f> Places;
	TArray<FVector2f> Shares;
	TArray<FLinearColor> Painted;
	TArray<FLinearColor> Bare;
	TArray<uint32> Order;
	const auto Add = [&](const FVector2f& Out)
	{
		// Darker towards the rim, like the bottom of a bowl.
		const float Light = 1.f - 0.45f * FMath::Pow(Out.Size(), 4.f);
		Places.Add(Middle + Out * Radius);
		Shares.Add(Share + Out * Reach);
		Painted.Add(FLinearColor(Light, Light, Light, FMath::Clamp(Paint(Shares.Last()), 0.f, 1.f)));
		Bare.Add(FLinearColor(Light, Light, Light, 1.f));
	};
	Add(FVector2f::ZeroVector);
	for (int32 Ring = 1; Ring <= Rings; ++Ring)
	{
		for (int32 Spoke = 0; Spoke < Spokes; ++Spoke)
		{
			const float Angle = 2.f * UE_PI * Spoke / Spokes;
			Add(FVector2f(FMath::Cos(Angle), FMath::Sin(Angle)) * (static_cast<float>(Ring) / Rings));
		}
	}
	for (uint32 Spoke = 0; Spoke < static_cast<uint32>(Spokes); ++Spoke)
	{
		const uint32 Next = (Spoke + 1) % Spokes;
		Order.Append({ 0u, 1 + Spoke, 1 + Next });
		for (uint32 Ring = 1; Ring < static_cast<uint32>(Rings); ++Ring)
		{
			const uint32 In = 1 + (Ring - 1) * Spokes;
			const uint32 Out = In + Spokes;
			Order.Append({ In + Spoke, Out + Spoke, Out + Next, In + Spoke, Out + Next, In + Next });
		}
	}
	if (Wood.IsValid())
	{
		// Beyond its edge the panel has to go on.
		TArray<FVector2f> Held = Shares;
		for (FVector2f& Point : Held)
		{
			Point = FVector2f(FMath::Clamp(Point.X, 0.002f, 0.998f), FMath::Clamp(Point.Y, 0.002f, 0.998f));
		}
		Painter.Mesh(*Wood, Places, Held, Bare, CopyTemp(Order));
	}
	Spread(Painter, Places, Shares, Painted, Order);
}
