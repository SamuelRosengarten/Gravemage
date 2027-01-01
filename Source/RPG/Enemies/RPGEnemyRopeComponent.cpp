#include "Enemies/RPGEnemyRopeComponent.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Enemies/RPGEnemyCombat.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"

namespace RPGEnemyRope
{
	/** Instances are never removed: those that are not needed have no size. */
	constexpr int32 Capacity = 180;
	constexpr int32 RopeSegments = 18;
	constexpr int32 LoopSegments = 14;
	constexpr float RopeWidth = 5.5f;
	constexpr float ThreadWidth = 7.f;
	constexpr float LinkLength = 34.f;
	constexpr float LinkWidth = 17.f;
	constexpr float LinkIron = 6.f;
	const FLinearColor Hemp(0.42f, 0.30f, 0.17f);
	const FLinearColor Iron(0.16f, 0.145f, 0.15f);
}

URPGEnemyRopeComponent::URPGEnemyRopeComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void URPGEnemyRopeComponent::AddStrand(const FVector& From, const FVector& To, float Width)
{
	const FVector Way = To - From;
	const double Length = Way.Size();
	if (Length > 0.1 && Placed.Num() < RPGEnemyRope::Capacity)
	{
		// The engine's cylinder is 100 cm high and wide.
		Placed.Emplace(FRotationMatrix::MakeFromZ(Way / Length).ToQuat(), (From + To) * 0.5, FVector(Width, Width, Length + Width * 0.5) / 100.0);
	}
}

void URPGEnemyRopeComponent::AddLink(const FVector& From, const FVector& To, bool bUpright)
{
	const FVector Way = (To - From).GetSafeNormal();
	FVector Side = FVector::CrossProduct(FVector::UpVector, Way).GetSafeNormal();
	if (Side.IsNearlyZero())
	{
		Side = FVector::RightVector;
	}
	if (bUpright)
	{
		Side = FVector::CrossProduct(Way, Side);
	}
	const FVector Half = Side * (RPGEnemyRope::LinkWidth * 0.5f);
	// Links reach into each other
	const FVector A = From - Way * 3.0;
	const FVector B = To + Way * 3.0;
	AddStrand(A + Half, B + Half, RPGEnemyRope::LinkIron);
	AddStrand(A - Half, B - Half, RPGEnemyRope::LinkIron);
	AddStrand(A - Half, A + Half, RPGEnemyRope::LinkIron);
	AddStrand(B - Half, B + Half, RPGEnemyRope::LinkIron);
}

void URPGEnemyRopeComponent::Draw(const FVector& Start, const FVector& End, float Sag, float LoopRadius)
{
	namespace Rope = RPGEnemyRope;

	Placed.Reset();
	const auto PointAt = [&Start, &End, Sag](float Alpha)
	{
		return FMath::Lerp(Start, End, Alpha) - FVector(0.0, 0.0, 4.f * Sag * Alpha * (1.f - Alpha));
	};
	const int32 Links = Rope::Capacity / 4;
	const int32 Count = bChain ? FMath::Clamp(FMath::RoundToInt32(FVector::Dist(Start, End) / Rope::LinkLength), 1, Links) : Rope::RopeSegments;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector From = PointAt(static_cast<float>(Index) / Count);
		const FVector To = PointAt(static_cast<float>(Index + 1) / Count);
		if (bChain)
		{
			AddLink(From, To, Index % 2 == 0);
		}
		else
		{
			AddStrand(From, To, bThread ? Rope::ThreadWidth : Rope::RopeWidth);
		}
	}
	if (LoopRadius > 0.f)
	{
		const auto RimAt = [&End, LoopRadius](int32 Index)
		{
			return End + FRotator(0.f, 360.f * Index / RPGEnemyRope::LoopSegments, 0.f).Vector() * LoopRadius;
		};
		for (int32 Index = 0; Index < Rope::LoopSegments; ++Index)
		{
			AddStrand(RimAt(Index), RimAt(Index + 1), Rope::RopeWidth * 1.15f);
		}
	}
	while (Placed.Num() < Rope::Capacity)
	{
		Placed.Emplace(FQuat::Identity, End, FVector::ZeroVector);
	}

	if (Strands)
	{
		Strands->BatchUpdateInstancesTransforms(0, Placed, true, true, true);
		Strands->SetVisibility(true);
		return;
	}
	Strands = NewObject<UInstancedStaticMeshComponent>(GetOwner());
	Strands->SetupAttachment(this);
	Strands->SetUsingAbsoluteLocation(true);
	Strands->SetUsingAbsoluteRotation(true);
	Strands->SetUsingAbsoluteScale(true);
	Strands->SetStaticMesh(RPGEnemyCombat::LoadShape(ERPGEnemyShape::Cylinder));
	Strands->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Strands->SetGenerateOverlapEvents(false);
	Strands->SetAffectDistanceFieldLighting(false);
	Strands->SetVisibleInRayTracing(false);
	Strands->RegisterComponent();
	if (bThread)
	{
		Strands->SetCastShadow(false);
	}
	const TCHAR* PaintName = bThread ? TEXT("/Game/Materials/MI_PropGlow.MI_PropGlow") : TEXT("/Game/Materials/MI_Prop.MI_Prop");
	if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, PaintName))
	{
		UMaterialInstanceDynamic* Look = UMaterialInstanceDynamic::Create(Paint, this);
		Look->SetVectorParameterValue(TEXT("Tint"), bThread ? Glow : bChain ? Rope::Iron : Rope::Hemp);
		Strands->SetMaterial(0, Look);
	}
	Strands->AddInstances(Placed, false, true, false);
}

void URPGEnemyRopeComponent::HideRope()
{
	if (Strands)
	{
		Strands->SetVisibility(false);
	}
}
