#include "World/RPGTerrainBody.h"

#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "Interface_CollisionDataProviderCore.h"
#include "PhysicsEngine/BodySetup.h"
#include "RPG.h"

URPGTerrainBody::URPGTerrainBody()
{
	PrimaryComponentTick.bCanEverTick = false;
	Mobility = EComponentMobility::Movable;
	SetCanEverAffectNavigation(false);
	SetGenerateOverlapEvents(false);
	SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	// Not WorldStatic, which is what everybody asks for who looks for a wall.
	SetCollisionObjectType(ECC_WorldDynamic);
	SetCollisionResponseToAllChannels(ECR_Block);
	SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Ignore);
	SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
}

bool URPGTerrainBody::Build()
{
	const URPGTerrainSubsystem* Terrain = GetWorld()->GetSubsystem<URPGTerrainSubsystem>();
	if (!Terrain || !Terrain->IsThere())
	{
		return false;
	}
	const double Begun = FPlatformTime::Seconds();
	Box = FBox(ForceInit);
	for (int32 X = 0; X < Terrain->GetSize().X; ++X)
	{
		for (int32 Y = 0; Y < Terrain->GetSize().Y; ++Y)
		{
			Box += Terrain->GetNode(X, Y);
		}
	}
	Setup = NewObject<UBodySetup>(this);
	Setup->BodySetupGuid = FGuid::NewGuid();
	Setup->bGenerateMirroredCollision = false;
	Setup->bDoubleSidedGeometry = true;
	Setup->CollisionTraceFlag = CTF_UseComplexAsSimple;
	Setup->bHasCookedCollisionData = true;
	Setup->CreatePhysicsMeshes();
	RecreatePhysicsState();
	UpdateBounds();
	UE_LOG(LogRPG, Log, TEXT("Terrain: the ground goes from %.0f to %.0f cm, made in %.0f ms"), Box.Min.Z, Box.Max.Z, (FPlatformTime::Seconds() - Begun) * 1000.0);
	return true;
}

FBoxSphereBounds URPGTerrainBody::CalcBounds(const FTransform& LocalToWorld) const
{
	return Box.IsValid ? FBoxSphereBounds(Box).TransformBy(LocalToWorld) : FBoxSphereBounds(LocalToWorld.GetLocation(), FVector(1.0), 1.0);
}

bool URPGTerrainBody::GetPhysicsTriMeshData(FTriMeshCollisionData* CollisionData, bool bInUseAllTriData)
{
	const URPGTerrainSubsystem* Terrain = GetWorld() ? GetWorld()->GetSubsystem<URPGTerrainSubsystem>() : nullptr;
	if (!Terrain || !Terrain->IsThere())
	{
		return false;
	}
	const FIntPoint Size = Terrain->GetSize();
	CollisionData->Vertices.Reserve(Size.X * Size.Y);
	CollisionData->Indices.Reserve((Size.X - 1) * (Size.Y - 1) * 2);
	for (int32 X = 0; X < Size.X; ++X)
	{
		for (int32 Y = 0; Y < Size.Y; ++Y)
		{
			CollisionData->Vertices.Add(FVector3f(Terrain->GetNode(X, Y)));
		}
	}
	const auto Add = [CollisionData](int32 A, int32 B, int32 C)
	{
		FTriIndices Triangle;
		Triangle.v0 = A;
		Triangle.v1 = B;
		Triangle.v2 = C;
		CollisionData->Indices.Add(Triangle);
	};
	for (int32 X = 0; X + 1 < Size.X; ++X)
	{
		for (int32 Y = 0; Y + 1 < Size.Y; ++Y)
		{
			const int32 Corner = X * Size.Y + Y;
			Add(Corner, Corner + 1, Corner + Size.Y);
			Add(Corner + 1, Corner + Size.Y + 1, Corner + Size.Y);
		}
	}
	CollisionData->bFlipNormals = true;
	CollisionData->bDeformableMesh = false;
	CollisionData->bFastCook = true;
	return true;
}
