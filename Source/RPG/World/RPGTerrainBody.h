#pragma once

#include "Components/PrimitiveComponent.h"
#include "CoreMinimal.h"
#include "Interfaces/Interface_CollisionDataProvider.h"
#include "RPGTerrainBody.generated.h"

class UBodySetup;

/**
 * The ground that carries everyone where the land has heights: one invisible mesh from the grid of URPGTerrainSubsystem, there from the
 * start. Bodies stand on it. What flies, and every trace for a wall, goes through it, because those follow the ground by themselves.
 */
UCLASS(NotBlueprintable)
class RPG_API URPGTerrainBody : public UPrimitiveComponent, public IInterface_CollisionDataProvider
{
	GENERATED_BODY()

public:
	URPGTerrainBody();
	/** False without heights. */
	bool Build();

	virtual UBodySetup* GetBodySetup() override { return Setup; }
	virtual FBoxSphereBounds CalcBounds(const FTransform& LocalToWorld) const override;

	virtual bool GetPhysicsTriMeshData(FTriMeshCollisionData* CollisionData, bool bInUseAllTriData) override;
	virtual bool ContainsPhysicsTriMeshData(bool bInUseAllTriData) const override { return true; }
	virtual bool WantsNegXTriMesh() override { return false; }

private:
	UPROPERTY(Transient) TObjectPtr<UBodySetup> Setup;
	FBox Box = FBox(ForceInit);
};
