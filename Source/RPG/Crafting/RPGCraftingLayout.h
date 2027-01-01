#pragma once

#include "CoreMinimal.h"
#include "Core/RPGClasses.h"
#include "Crafting/RPGPanelSkin.h"
#include "Loot/RPGInventoryComponent.h"

/** Where everything is in the crafting window. Only for the files of SRPGCraftingPanel. */
namespace RPGCraftingPanelPrivate
{
	using RPGPanelSkin::EText;
	using RPGPanelSkin::ETone;

	// Everything below is relative to the window, in pixels of the art: the screen is 540 high at 1080p.
	constexpr float WindowWidth = 680.f;
	constexpr float WindowHeight = 360.f;
	/** First line below the title. */
	constexpr float HeadY = 44.f;

	// On the left, what the player has.
	constexpr float LeftX = 20.f;
	constexpr float LeftWidth = 236.f;
	constexpr int32 Columns = 6;
	constexpr int32 Rows = 4;
	constexpr float Cell = RPGPanelSkin::CellSize;
	constexpr float CellStep = 40.f;
	constexpr float BeltY = HeadY + 13.f;
	constexpr float GridY = 123.f;
	constexpr float RecipesY = 288.f;
	constexpr float SplitX = 276.f;

	// On the right, the table: two wands and what they become, each above its own column of numbers.
	constexpr float RightX = 296.f;
	constexpr float RightWidth = 364.f;
	constexpr float ColumnX[3] = { 442.f, 524.f, 612.f };
	constexpr float SocketSize = RPGPanelSkin::SlotSize;
	constexpr float SocketY = 85.f;
	constexpr float NamesY = 141.f;
	constexpr float NumbersY = 170.f;
	constexpr float ButtonX = 548.f;
	constexpr float ButtonY = 306.f;
	constexpr float ButtonWidth = 112.f;
	constexpr float ButtonHeight = 28.f;

	// The anvil, for families with oaths: three pages in the place of the table. The page of heirs keeps its sockets.
	constexpr int32 PageCount = 3;
	constexpr int32 OathPage = 0;
	constexpr int32 HeirPage = 1;
	constexpr int32 FamilyPage = 2;
	constexpr float TabY = 42.f;
	constexpr float TabWidth = 80.f;
	constexpr float TabHeight = 22.f;
	constexpr float TabStep = 86.f;
	constexpr float PageY = 72.f;
	constexpr float SealSize = 15.f;

	constexpr float TooltipWidth = 212.f;
	constexpr float DragDistance = 4.f;
	/** Of the place that a dragged wand came from. */
	constexpr float LiftedOpacity = 0.3f;
	/** As long as the sound of the charge. */
	constexpr double MergeSeconds = 0.7;

	inline FVector2f GetGridCell(int32 Index)
	{
		return FVector2f(LeftX + (Index % Columns) * CellStep, GridY + (Index / Columns) * CellStep);
	}

	inline FVector2f GetSocket(int32 Index)
	{
		return FVector2f(ColumnX[Index] - SocketSize * 0.5f, SocketY);
	}

	/** Stands on the same line as the sockets. */
	inline FVector2f GetResultCorner()
	{
		return FVector2f(ColumnX[2] - RPGPanelSkin::LargeSize * 0.5f, SocketY + SocketSize - RPGPanelSkin::LargeSize);
	}

	inline FVector2f GetBeltCell(int32 Index)
	{
		return FVector2f(LeftX + Index * CellStep, BeltY);
	}

	/** What the player's class calls its weapons. */
	inline const TCHAR* GetNoun(const URPGInventoryComponent* Inventory, bool bPlural)
	{
		return RPGClasses::GetWeaponNoun(RPGClasses::GetFamily(Inventory ? Inventory->GetOwner() : nullptr), bPlural);
	}

	inline bool IsWithin(const FVector2f& Point, float X, float Y, float Width, float Height)
	{
		return Point.X >= X && Point.X < X + Width && Point.Y >= Y && Point.Y < Y + Height;
	}

	inline int32 GetMaxScroll(int32 WandCount)
	{
		return FMath::Max(0, FMath::DivideAndRoundUp(WandCount, Columns) - Rows);
	}
}
