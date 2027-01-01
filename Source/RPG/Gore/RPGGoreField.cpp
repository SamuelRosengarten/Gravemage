#include "Gore/RPGGoreField.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Engine/StaticMesh.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace RPGGoreField
{
	constexpr int32 MaxDroplets = 700;
	constexpr int32 MaxChunks = 90;
	constexpr int32 MaxStains = 500;
	constexpr int32 MaxFountains = 24;
	/** Above every ground layer drawn by the zone generator, the highest of which is at 2.2 cm. */
	constexpr float StainHeight = 2.6f;
	constexpr float Gravity = -1900.f;
	constexpr float ChunkLife = 25.f;
	constexpr float ChunkShrinkTime = 1.5f;
	/** What misses the ground falls into the river or the abyss and is gone below this height. */
	constexpr float AbyssHeight = -340.f;
	constexpr float HitStopDilation = 0.03f;
	constexpr double HitStopInterval = 0.18;

	const TCHAR* const Cube = TEXT("/Engine/BasicShapes/Cube.Cube");
	const TCHAR* const Sphere = TEXT("/Engine/BasicShapes/Sphere.Sphere");
	const TCHAR* const Cylinder = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
	const TCHAR* const Cone = TEXT("/Engine/BasicShapes/Cone.Cone");

	/** Unused instances have no volume and sit under the ground. */
	const FTransform Hidden(FQuat::Identity, FVector(0.f, 0.f, -5000.f), FVector::ZeroVector);

	FRotator RandomRotation(float Limit)
	{
		return FRotator(FMath::FRandRange(-Limit, Limit), FMath::FRandRange(-Limit, Limit), FMath::FRandRange(-Limit, Limit));
	}
}

ARPGGoreField::ARPGGoreField()
{
	PrimaryActorTick.bCanEverTick = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ARPGGoreField::BeginPlay()
{
	Super::BeginPlay();

	using namespace RPGGoreField;

	struct FKind
	{
		/** Model in /Game/Gore, made by Tools/Blender/build_courtyard.py. Null for shapes that need none. */
		const TCHAR* Sculpted;
		const TCHAR* Shape;
		const TCHAR* Material;
		FLinearColor Color;
		int32 Capacity;
	};
	// Same order as ERPGGoreChunk.
	const FKind Kinds[] =
	{
		{ nullptr, Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.28f, 0.f, 0.003f), MaxDroplets },
		{ TEXT("SM_Gore_Meat"), Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.22f, 0.012f, 0.015f), MaxChunks },
		{ TEXT("SM_Gore_Bone"), Cylinder, TEXT("M_RPG_Blood"), FLinearColor(0.75f, 0.68f, 0.52f), MaxChunks },
		{ TEXT("SM_Gore_Arm"), Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.5f, 0.2f, 0.14f), MaxChunks / 2 },
		{ TEXT("SM_Gore_Skull"), Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.5f, 0.2f, 0.14f), MaxChunks / 3 },
		{ TEXT("SM_Gore_Ribs"), Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.22f, 0.012f, 0.015f), MaxChunks / 3 },
		{ TEXT("SM_Gore_Guts"), Sphere, TEXT("M_RPG_Blood"), FLinearColor(0.4f, 0.06f, 0.07f), MaxChunks / 3 },
		{ nullptr, Cube, TEXT("M_RPG_Surface"), FLinearColor(0.02f, 0.012f, 0.01f), MaxChunks },
		{ nullptr, Cone, TEXT("M_RPG_Blood"), FLinearColor(0.55f, 0.2f, 0.28f), MaxChunks },
	};
	static_assert(UE_ARRAY_COUNT(Kinds) == static_cast<int32>(ERPGGoreChunk::Count));

	Layers.SetNum(UE_ARRAY_COUNT(Kinds));
	for (int32 Index = 0; Index < Layers.Num(); ++Index)
	{
		const FKind& Kind = Kinds[Index];
		const FString Package = FString(TEXT("/Game/Gore")) / (Kind.Sculpted ? Kind.Sculpted : TEXT("None"));
		FLayer& Layer = Layers[Index];
		Layer.bSculpted = Kind.Sculpted && FPackageName::DoesPackageExist(Package);
		LayerMeshes.Add(Layer.bSculpted
			? AddLayer(*FString::Printf(TEXT("%s.%s"), *Package, Kind.Sculpted), nullptr, Kind.Color, Kind.Capacity)
			: AddLayer(Kind.Shape, Kind.Material, Kind.Color, Kind.Capacity));
		Layer.Pieces.SetNum(Kind.Capacity);
		Layer.Transforms.Init(Hidden, Kind.Capacity);
	}

	StainMesh = AddLayer(Cylinder, TEXT("M_RPG_BloodStain"), FLinearColor(0.2f, 0.f, 0.003f), MaxStains);
	StainMesh->SetCastShadow(false);
	Stains.SetNum(MaxStains);
	StainTransforms.Init(Hidden, MaxStains);
}

void ARPGGoreField::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (bInHitStop)
	{
		UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	}
	Super::EndPlay(EndPlayReason);
}

UInstancedStaticMeshComponent* ARPGGoreField::AddLayer(const TCHAR* MeshPath, const TCHAR* MaterialName, const FLinearColor& Color, int32 Capacity)
{
	UInstancedStaticMeshComponent* Mesh = NewObject<UInstancedStaticMeshComponent>(this);
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, MeshPath));
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// Hundreds of instances move every frame: keep them out of the ray tracing scene and of indirect lighting.
	Mesh->SetVisibleInRayTracing(false);
	Mesh->SetAffectDynamicIndirectLighting(false);
	Mesh->RegisterComponent();

	// Sculpted pieces bring their own materials.
	if (MaterialName)
	{
		// Made by Tools/Unreal/create_materials.py. The engine's material has the same Color parameter.
		const FString Package = FString(TEXT("/Game/Materials")) / MaterialName;
		Mesh->SetMaterial(0, FPackageName::DoesPackageExist(Package)
			? LoadObject<UMaterialInterface>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, MaterialName))
			: LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")));
		if (UMaterialInstanceDynamic* Material = Mesh->CreateDynamicMaterialInstance(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
		}
	}

	TArray<FTransform> Instances;
	Instances.Init(RPGGoreField::Hidden, Capacity);
	Mesh->AddInstances(Instances, false, true);
	return Mesh;
}

ARPGGoreField::FPiece& ARPGGoreField::AddPiece(ERPGGoreChunk Kind)
{
	FLayer& Layer = Layers[static_cast<int32>(Kind)];
	FPiece& Piece = Layer.Pieces[Layer.Next];
	Layer.Next = (Layer.Next + 1) % Layer.Pieces.Num();
	Layer.bActive = true;
	Piece = FPiece();
	Piece.bFlying = true;
	return Piece;
}

void ARPGGoreField::Spray(const FVector& Location, const FVector& Direction, int32 Count, float Force)
{
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector Spread = FMath::VRand();
		FPiece& Piece = AddPiece(ERPGGoreChunk::Blood);
		Piece.Position = Location + Spread * 10.f;
		Piece.Velocity = (Direction * FMath::FRandRange(150.f, 850.f) + Spread * FMath::FRandRange(80.f, 380.f)) * Force;
		Piece.Velocity.Z = FMath::Abs(Piece.Velocity.Z) + FMath::FRandRange(100.f, 450.f);
		Piece.Scale = FVector(FMath::FRandRange(0.03f, 0.11f));
		Piece.Life = 3.f;
	}
}

void ARPGGoreField::ThrowChunks(const FVector& Location, const FVector& Direction, int32 Count, ERPGGoreChunk Kind, float Force, float Size)
{
	const bool bSculpted = Layers[static_cast<int32>(Kind)].bSculpted;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector Spread = FMath::VRand();
		FPiece& Piece = AddPiece(Kind);
		Piece.Position = Location + Spread * 25.f;
		Piece.Velocity = (Direction * FMath::FRandRange(200.f, 700.f) + Spread * FMath::FRandRange(150.f, 500.f)) * Force;
		Piece.Velocity.Z = FMath::FRandRange(350.f, 950.f) * Force;
		Piece.Rotation = RPGGoreField::RandomRotation(180.f);
		Piece.Spin = RPGGoreField::RandomRotation(900.f);
		Piece.Life = RPGGoreField::ChunkLife * FMath::FRandRange(0.7f, 1.f);

		const float Vary = FMath::FRandRange(0.8f, 1.2f) * Size;
		if (bSculpted)
		{
			// Slightly larger than life, to read at the size of a sprite.
			Piece.Scale = FVector(1.25f * Vary);
			continue;
		}
		switch (Kind)
		{
		case ERPGGoreChunk::Bone:
			Piece.Scale = FVector(0.05f, 0.05f, 0.32f) * Vary;
			break;
		case ERPGGoreChunk::Meat:
			Piece.Scale = FVector(FMath::FRandRange(0.1f, 0.24f), FMath::FRandRange(0.08f, 0.18f), FMath::FRandRange(0.07f, 0.14f)) * Vary;
			break;
		default:
			Piece.Scale = FVector(0.15f, 0.12f, 0.17f) * Vary;
			break;
		}
	}
}

void ARPGGoreField::Dismember(const FVector& Location, const FVector& Direction, ERPGElement Element, float Size, bool bHuman)
{
	const FVector Center = Location + FVector(0.f, 0.f, 60.f * Size);
	const auto Scaled = [Size](int32 Count) { return FMath::CeilToInt(Count * Size); };

	Spray(Center, Direction, Scaled(90), 1.2f);
	Spray(Center, FVector::ZeroVector, Scaled(50), 1.f);
	const float PieceSize = FMath::Sqrt(Size);
	ThrowChunks(Center, Direction, Scaled(7), ERPGGoreChunk::Meat, 1.f, PieceSize);
	if (bHuman)
	{
		ThrowChunks(Center, Direction, Scaled(5), ERPGGoreChunk::Bone, 1.f, PieceSize);
		ThrowChunks(Center, Direction, 2, ERPGGoreChunk::Arm, 1.f, PieceSize);
		ThrowChunks(Center, Direction, 1, ERPGGoreChunk::Ribs, 0.7f, PieceSize);
	}
	ThrowChunks(Center, Direction, Scaled(1), ERPGGoreChunk::Guts, 0.6f, PieceSize);

	if (Element == ERPGElement::Fire || Element == ERPGElement::Lightning)
	{
		ThrowChunks(Center, Direction, Scaled(10), ERPGGoreChunk::Char, 1.1f);
	}
	else if (Element == ERPGElement::Frost)
	{
		ThrowChunks(Center, Direction, Scaled(14), ERPGGoreChunk::Ice, 1.2f);
	}

	AddFountain(Location + FVector(0.f, 0.f, 25.f), FVector::ZeroVector, 1.2f * Size);
	if (!bHuman)
	{
		return;
	}
	// The head goes straight up and trails blood all the way.
	FPiece& Head = AddPiece(ERPGGoreChunk::Skull);
	Head.Position = Center + FVector(0.f, 0.f, 40.f * Size);
	Head.Velocity = Direction * 260.f + FVector(FMath::FRandRange(-120.f, 120.f), FMath::FRandRange(-120.f, 120.f), 1150.f);
	Head.Spin = RPGGoreField::RandomRotation(720.f);
	Head.Scale = Layers[static_cast<int32>(ERPGGoreChunk::Skull)].bSculpted ? FVector(1.35f * PieceSize) : FVector(0.4f * Size);
	Head.Life = RPGGoreField::ChunkLife;
}

void ARPGGoreField::AddFountain(const FVector& Location, const FVector& Direction, float Duration)
{
	if (Fountains.Num() >= RPGGoreField::MaxFountains)
	{
		Fountains.RemoveAt(0);
	}
	FFountain& Fountain = Fountains.AddDefaulted_GetRef();
	Fountain.Location = Location;
	Fountain.Direction = Direction;
	Fountain.Remaining = Duration;
}

void ARPGGoreField::AddPool(const FVector& Location, float Radius)
{
	AddStain(Location, Radius, Radius / 3.f, FVector::ZeroVector);
	for (int32 Index = 0; Index < 5; ++Index)
	{
		const FVector Offset = FMath::VRand().GetSafeNormal2D() * Radius * FMath::FRandRange(0.5f, 1.1f);
		AddStain(Location + Offset, Radius * FMath::FRandRange(0.2f, 0.45f), Radius / 5.f, FVector::ZeroVector);
	}
}

void ARPGGoreField::AddStain(const FVector& Position, float Radius, float GrowSpeed, const FVector& Direction)
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && !Events->HasFloor(Position))
	{
		return;
	}
	FStain& Stain = Stains[NextStain];
	// Every stain gets its own height within one centimetre, so overlapping ones do not flicker.
	Stain.Position = FVector(Position.X, Position.Y, RPGGoreField::StainHeight + NextStain * (1.f / RPGGoreField::MaxStains));
	Stain.Yaw = Direction.IsNearlyZero() ? FMath::FRandRange(0.f, 360.f) : Direction.Rotation().Yaw;
	Stain.Stretch = Direction.IsNearlyZero() ? FMath::FRandRange(1.f, 1.35f) : FMath::FRandRange(1.4f, 2.6f);
	Stain.TargetRadius = Radius;
	Stain.Radius = GrowSpeed > 0.f ? Radius * 0.15f : Radius;
	Stain.GrowSpeed = GrowSpeed;
	NextStain = (NextStain + 1) % Stains.Num();
	bStainsActive = true;
}

void ARPGGoreField::HitStop(float RealSeconds)
{
	const double Now = FPlatformTime::Seconds();
	if (Now < NextHitStop)
	{
		return;
	}
	NextHitStop = Now + RealSeconds + RPGGoreField::HitStopInterval;
	HitStopEnd = Now + RealSeconds;
	bInHitStop = true;
	UGameplayStatics::SetGlobalTimeDilation(this, RPGGoreField::HitStopDilation);
}

void ARPGGoreField::Clear()
{
	Fountains.Reset();
	for (FLayer& Layer : Layers)
	{
		for (FPiece& Piece : Layer.Pieces)
		{
			Piece = FPiece();
		}
		Layer.bActive = true;
	}
	for (FStain& Stain : Stains)
	{
		Stain = FStain();
	}
	bStainsActive = true;
}

void ARPGGoreField::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (bInHitStop && FPlatformTime::Seconds() >= HitStopEnd)
	{
		bInHitStop = false;
		UGameplayStatics::SetGlobalTimeDilation(this, 1.f);
	}

	TickFountains(DeltaSeconds);
	for (int32 Index = 0; Index < Layers.Num(); ++Index)
	{
		TickPieces(static_cast<ERPGGoreChunk>(Index), DeltaSeconds);
	}
	TickStains(DeltaSeconds);
}

void ARPGGoreField::TickFountains(float DeltaSeconds)
{
	for (int32 Index = Fountains.Num() - 1; Index >= 0; --Index)
	{
		FFountain& Fountain = Fountains[Index];
		Fountain.Remaining -= DeltaSeconds;
		if (Fountain.Remaining <= 0.f)
		{
			Fountains.RemoveAtSwap(Index);
			continue;
		}

		// Two heartbeats per second, weakening as it bleeds out.
		const float Pulse = FMath::Square(FMath::Sin(Fountain.Remaining * UE_TWO_PI));
		Fountain.Accumulator += DeltaSeconds * 90.f * Pulse;
		const int32 Count = FMath::FloorToInt(Fountain.Accumulator);
		if (Count > 0)
		{
			Fountain.Accumulator -= Count;
			Spray(Fountain.Location, Fountain.Direction * 0.4f, Count, 0.5f + 0.3f * FMath::Min(Fountain.Remaining, 2.f));
		}
	}
}

void ARPGGoreField::TickPieces(ERPGGoreChunk Kind, float DeltaSeconds)
{
	const int32 LayerIndex = static_cast<int32>(Kind);
	FLayer& Layer = Layers[LayerIndex];
	if (!Layer.bActive)
	{
		return;
	}

	const bool bBlood = Kind == ERPGGoreChunk::Blood;
	const bool bBleeds = Kind == ERPGGoreChunk::Meat || Kind == ERPGGoreChunk::Arm || Kind == ERPGGoreChunk::Skull || Kind == ERPGGoreChunk::Ribs || Kind == ERPGGoreChunk::Guts;
	bool bAnyAlive = false;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);

	for (int32 Index = 0; Index < Layer.Pieces.Num(); ++Index)
	{
		FPiece& Piece = Layer.Pieces[Index];
		if (Piece.Life <= 0.f)
		{
			Layer.Transforms[Index] = RPGGoreField::Hidden;
			continue;
		}
		bAnyAlive = true;
		Piece.Life -= DeltaSeconds;

		if (Piece.bFlying)
		{
			Piece.Velocity.Z += RPGGoreField::Gravity * DeltaSeconds;
			Piece.Position += Piece.Velocity * DeltaSeconds;
			Piece.Rotation += Piece.Spin * DeltaSeconds;

			if (bBleeds)
			{
				Piece.NextDrip -= DeltaSeconds;
				if (Piece.NextDrip <= 0.f)
				{
					Piece.NextDrip = 0.05f;
					Spray(Piece.Position, FVector::ZeroVector, 1, 0.3f);
				}
			}

			const float RestHeight = Piece.Scale.GetMin() * (Layer.bSculpted ? 7.f : 50.f);
			if (Piece.Position.Z < RPGGoreField::AbyssHeight)
			{
				Piece.Life = 0.f;
			}
			// Below the ground it is already falling past the edge, and does not climb back.
			else if (Piece.Position.Z <= RestHeight && Piece.Position.Z > -60.f && Piece.Velocity.Z < 0.f && (!Events || Events->HasFloor(Piece.Position)))
			{
				Piece.Position.Z = RestHeight;
				const FVector Travel = Piece.Velocity.GetSafeNormal2D();
				if (bBlood)
				{
					AddStain(Piece.Position, Piece.Scale.X * FMath::FRandRange(120.f, 260.f), 0.f, Travel);
					Piece.Life = 0.f;
				}
				else
				{
					if (bBleeds)
					{
						AddStain(Piece.Position, FMath::FRandRange(12.f, 30.f), 20.f, Travel);
					}
					Piece.Velocity *= FVector(0.5f, 0.5f, -0.35f);
					Piece.Spin *= 0.5f;
					Piece.bFlying = Piece.Velocity.Z > 60.f;
				}
			}
		}

		const float Shrink = bBlood ? 1.f : FMath::Clamp(Piece.Life / RPGGoreField::ChunkShrinkTime, 0.f, 1.f);
		Layer.Transforms[Index] = FTransform(Piece.Rotation, Piece.Position, Piece.Scale * Shrink);
	}

	// One more update after the last piece dies hides it, then the layer sleeps.
	Layer.bActive = bAnyAlive;
	LayerMeshes[LayerIndex]->BatchUpdateInstancesTransforms(0, Layer.Transforms, true, true, true);
}

void ARPGGoreField::TickStains(float DeltaSeconds)
{
	if (!bStainsActive)
	{
		return;
	}
	bStainsActive = false;

	for (int32 Index = 0; Index < Stains.Num(); ++Index)
	{
		FStain& Stain = Stains[Index];
		if (Stain.TargetRadius <= 0.f)
		{
			StainTransforms[Index] = RPGGoreField::Hidden;
			continue;
		}
		if (Stain.Radius < Stain.TargetRadius)
		{
			Stain.Radius = FMath::Min(Stain.TargetRadius, Stain.Radius + Stain.GrowSpeed * DeltaSeconds);
			bStainsActive = true;
		}
		const float Width = Stain.Radius / 50.f;
		StainTransforms[Index] = FTransform(FRotator(0.f, Stain.Yaw, 0.f), Stain.Position, FVector(Width * Stain.Stretch, Width, 0.004f));
	}
	StainMesh->BatchUpdateInstancesTransforms(0, StainTransforms, true, true, true);
}
