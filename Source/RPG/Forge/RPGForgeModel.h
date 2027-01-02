#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"

class AActor;
class URPGDataSubsystem;
class USceneComponent;
class UStaticMeshComponent;

/**
 * A weapon with everything that is in it: its own head, the grip, the heart and the three pieces. On the anvil and in the hand.
 * Everything hangs on Parent, the weapon points along +X as in RPGWeaponModel. Every weapon exists in two halves that fit all others of its
 * class (Tools/Blender/halves.py), and Content/Data/ForgeJoints.json says where they meet and where pieces sit. Without them it stays whole.
 * A merged weapon shows every head that is in it, and how they are bound: fused through each other, the next one on a chain at the other end,
 * grafted onto the side of the first, or twinned beside it.
 */
namespace RPGForgeModel
{
	/** The six places of a weapon, in the order of the window of the forge. */
	enum EPlace : int32
	{
		Head,
		Grip,
		Heart,
		FirstBlow,
		PlaceCount = FirstBlow + 3
	};

	struct FPlaces
	{
		/** Relative to Parent. */
		FVector Points[PlaceCount];
		/** The whole thing. */
		FBox Box = FBox(ForceInit);
	};

	/** What the right hand holds. Large makes the pieces a little bigger than they are, so that they are seen from far above. */
	FPlaces BuildMain(AActor& Host, USceneComponent& Parent, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Large = 1.f);
	/** The shield or the second dagger, if there is one. */
	void BuildOff(AActor& Host, USceneComponent& Parent, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Large = 1.f);
	/** Changes when the weapon looks different. */
	FString GetLook(const FRPGItemRow& Weapon);

	/** One piece or heart, Size cm large. */
	UStaticMeshComponent* AddPart(AActor& Host, USceneComponent& Parent, const FRPGTrophyRow& Part, const FVector& Location, const FRotator& Rotation, float Size);

	/** A mesh by its path, or null when it does not exist. */
	UStaticMeshComponent* AddMesh(AActor& Host, USceneComponent& Parent, const FString& Path, const FVector& Location, const FRotator& Rotation);
	/** What all meshes below Parent take up, relative to it. */
	FBox Measure(const USceneComponent& Parent);
}
