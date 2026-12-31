#pragma once

#include "CoreMinimal.h"

namespace RPGZone
{
	struct FCamp
	{
		FVector2D Centre = FVector2D::ZeroVector;
		/** Where its trail leaves the main path. */
		FVector2D Entrance = FVector2D::ZeroVector;
		float Radius = 0.f;
	};

	/**
	 * Deterministic plan of a zone, seen from above. The start clearing is always at the world origin, because the player
	 * respawns there, so the square play area is shifted along +X instead of being centred on the origin.
	 */
	struct FLayout
	{
		static constexpr float PathHalfWidth = 220.f;
		static constexpr float TrailHalfWidth = 150.f;
		static constexpr float StartRadius = 620.f;

		FVector2D Centre = FVector2D::ZeroVector;
		float HalfExtent = 0.f;
		/** Roughly every metre from the start to the arena. */
		TArray<FVector2D> Path;
		TArray<FCamp> Camps;
		FVector2D Arena = FVector2D::ZeroVector;
		float ArenaRadius = 0.f;
		FVector2D Pond = FVector2D::ZeroVector;
		float PondRadius = 0.f;

		void Build(int32 Seed, float InHalfExtent);

		/** Distance to the nearest path, trail or clearing. Negative inside one. */
		float GetClearance(const FVector2D& Point) const;

		/** False if a prop of this height would hide a path or clearing from the camera, which looks down 52 degrees from -X. */
		bool KeepsViewOpen(const FVector2D& Point, float Height) const;

		bool IsInside(const FVector2D& Point, float Margin) const;
	};
}
