#include "World/RPGBarrierComponent.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Math/RandomStream.h"
#include "Misc/PackageName.h"

namespace RPGBarrier
{
	constexpr double Height = 1500.0;
	/** Thin rectangles are still thick enough to stop a dash. */
	constexpr double MinThickness = 60.0;
	/** Between two plants. */
	constexpr double Spacing = 62.0;
	constexpr int32 MaxPlants = 160;
	/** How far below the ground the thorns wait. */
	constexpr double Depth = 230.0;
	constexpr float GrowTime = 0.45f;

	/** Small copies of the courtyard's dead trees make a thicket, and its stakes with skulls stand between them. */
	struct FKind
	{
		const TCHAR* Path;
		double MinScale;
		double MaxScale;
	};
	const FKind Kinds[] = {
		{ TEXT("/Game/Environment/Courtyard/SM_Courtyard_DeadTree1"), 0.3, 0.44 },
		{ TEXT("/Game/Environment/Courtyard/SM_Courtyard_DeadTree2"), 0.26, 0.38 },
		{ TEXT("/Game/Environment/Courtyard/SM_Courtyard_Spike1"), 0.85, 1.1 } };
	/** In this order along the barrier. */
	constexpr int32 Pattern[] = { 0, 1, 2, 1, 0 };
}

URPGBarrierComponent::URPGBarrierComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void URPGBarrierComponent::Setup(const FBox2D& InArea, int32 InFight, TArray<TObjectPtr<USceneComponent>>& OutComponents)
{
	using namespace RPGBarrier;

	Fight = InFight;
	const FVector2D Half = FVector2D::Max(InArea.GetExtent(), FVector2D(MinThickness * 0.5, MinThickness * 0.5));
	const FVector2D Middle = InArea.GetCenter();
	Area = FBox2D(Middle - Half, Middle + Half);

	// The same as the blockers of a stage, but without a body until it is closed.
	SetCollisionEnabled(ECollisionEnabled::NoCollision);
	SetCollisionObjectType(ECC_WorldStatic);
	SetCollisionResponseToAllChannels(ECR_Block);
	SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	SetCanEverAffectNavigation(false);
	SetBoxExtent(FVector(Half.X, Half.Y, Height * 0.5), false);
	SetRelativeLocation(FVector(Middle.X, Middle.Y, RPGTerrain::GetZ(this, Middle, 0.0) + Height * 0.5 - 50.0));

	TArray<FTransform> Plants[UE_ARRAY_COUNT(Kinds)];
	FRandomStream Random(int32(HashCombine(GetTypeHash(Middle.X), GetTypeHash(Middle.Y))));
	const int32 Rows = FMath::Max(1, FMath::RoundToInt32(Half.X * 2.0 / Spacing));
	const int32 Columns = FMath::Max(1, FMath::RoundToInt32(Half.Y * 2.0 / Spacing));
	// A deep exit is only planted thinner, it stays closed all the same.
	const int32 Skip = FMath::Max(1, FMath::DivideAndRoundUp(Rows * Columns, MaxPlants));
	for (int32 Index = 0; Index < Rows * Columns; Index += Skip)
	{
		const FVector2D Cell((Index / Columns + 0.5) / Rows * 2.0 - 1.0, (Index % Columns + 0.5) / Columns * 2.0 - 1.0);
		const FVector2D Point = Middle + Cell * Half + FVector2D(Random.FRandRange(-14.0, 14.0), Random.FRandRange(-14.0, 14.0));
		const int32 Kind = Pattern[(Index / Skip) % UE_ARRAY_COUNT(Pattern)];
		Plants[Kind].Emplace(FRotator(Random.FRandRange(-9.0, 9.0), Random.FRandRange(0.0, 360.0), Random.FRandRange(-9.0, 9.0)), RPGTerrain::Drop(this, FVector(Point, 0.0)),
			FVector(Random.FRandRange(Kinds[Kind].MinScale, Kinds[Kind].MaxScale)));
	}

	for (int32 Kind = 0; Kind < UE_ARRAY_COUNT(Kinds); ++Kind)
	{
		if (Plants[Kind].IsEmpty())
		{
			continue;
		}
		const FString Package = Kinds[Kind].Path;
		// Without the art of the courtyard, cones do.
		UStaticMesh* Mesh = FPackageName::DoesPackageExist(Package)
			? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *FPackageName::GetShortName(Package)))
			: LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cone.Cone"));
		UInstancedStaticMeshComponent* Model = NewObject<UInstancedStaticMeshComponent>(GetOwner());
		Model->SetStaticMesh(Mesh);
		Model->SetMobility(EComponentMobility::Movable);
		Model->SetupAttachment(GetOwner()->GetRootComponent());
		Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Model->SetCanEverAffectNavigation(false);
		Model->RegisterComponent();
		Model->AddInstances(Plants[Kind], false, false, false);
		Models.Add(Model);
		OutComponents.Add(Model);
	}
	PlaceModels();
}

void URPGBarrierComponent::SetClosed(bool bInClosed)
{
	if (bClosed != bInClosed)
	{
		bClosed = bInClosed;
		// Solid at once, whatever the thorns still have to grow.
		SetCollisionEnabled(bClosed ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
		SetComponentTickEnabled(true);
	}
}

void URPGBarrierComponent::PlaceModels()
{
	const double Down = -RPGBarrier::Depth * (1.0 - FMath::InterpEaseOut(0.0, 1.0, Growth, 2.f));
	for (UInstancedStaticMeshComponent* Model : Models)
	{
		if (Model)
		{
			Model->SetVisibility(Growth > 0.f);
			Model->SetRelativeLocation(FVector(0.0, 0.0, Down));
		}
	}
}

void URPGBarrierComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	Growth = FMath::Clamp(Growth + (bClosed ? DeltaTime : -DeltaTime) / RPGBarrier::GrowTime, 0.f, 1.f);
	PlaceModels();
	if (Growth == (bClosed ? 1.f : 0.f))
	{
		SetComponentTickEnabled(false);
	}
}
