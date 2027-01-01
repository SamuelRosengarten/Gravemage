#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Layout/Geometry.h"

class FRPGPanelCanvas;
class FRPGUIPicture;
class FSlateWindowElementList;
class UActorComponent;
class UWorld;
struct FPointerEvent;

/**
 * What the upgrade screen and the class screen share. Both draw with FRPGPanelCanvas and RPGPanelSkin, in units of that canvas.
 * Pictures: Content/UI/tree_atlas.png (nodes and stat icons) and class_emblems.png, both drawn by Tools/UI/make_tree.py.
 */
namespace RPGTreeArt
{
	/** The rows of tree_atlas.png that hold the parts of a node. The columns are the values of ERPGUpgradeKind. */
	enum class EPart : uint8
	{
		Plate,
		Rim,
		Fill,
		Glow,
		Cursor
	};

	/** Icons are numbered like ERPGStat. The star of the start follows the last stat. */
	constexpr int32 StarIcon = static_cast<int32>(ERPGStat::HealthRegen) + 1;

	/** Side of a node without zoom, in units. */
	int32 GetNodeSize(ERPGUpgradeKind Kind);

	void DrawNodePart(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Atlas,
		ERPGUpgradeKind Kind, EPart Part, const FIntPoint& Center, int32 Scale, const FLinearColor& Tint);
	void DrawStatIcon(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Atlas, int32 Icon,
		const FIntPoint& Center, int32 Scale, const FLinearColor& Tint);
	/** Index is the place of the class in Classes.json. */
	void DrawEmblem(FSlateWindowElementList& Elements, const FGeometry& Allotted, int32 Layer, const FRPGUIPicture* Emblems, int32 Index,
		const FIntPoint& Center, const FLinearColor& Tint);

	FString GetStatName(ERPGStat Stat);
	/** Shares are shown as percent. */
	bool IsPercent(ERPGStat Stat);
	FString GetWeaponKind(ERPGWeaponFamily Family);

	/** The component of the player that implements IRPGClassSource, or null. */
	UActorComponent* FindClassSource(const UWorld* World);

	/** Size of a widget and the mouse on it, in units of FRPGPanelCanvas. */
	FIntPoint GetCanvasSize(const FGeometry& Geometry);
	FIntPoint GetMouse(const FGeometry& Geometry, const FPointerEvent& MouseEvent);
}
