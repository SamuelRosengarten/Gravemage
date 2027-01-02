#include "Gore/RPGGoreField.h"

#include "Animation/AnimSingleNodeInstance.h"
#include "Animation/AnimationAsset.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "FX/RPGFXField.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformTime.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

static TAutoConsoleVariable<float> CVarRPGTimeScale(TEXT("rpg.TimeScale"), 1.f,
	TEXT("Speed of the whole game, for test scripts that want to see a blow frame by frame. Hit stops and slow motion still work on top of it"));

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
	/** A stop that is this much longer than the last one does not wait for the interval. */
	constexpr float HeavierStop = 1.5f;

	constexpr int32 MaxHalves = 5;
	constexpr float HalfLife = 14.f;
	constexpr float HalfShrink = 0.6f;
	/** How high the waist of a half lies on the ground, and how far it has turned then. */
	constexpr float HalfRest = 15.f;
	constexpr float HalfDegrees = 94.f;
	constexpr float HalfTurn = 250.f;

	/** Of everyone with two legs, see human_bones in Tools/Blender/courtiers.py. */
	const FName UpperBone(TEXT("body"));
	const FName HeadBone(TEXT("head"));
	const FName LegBones[] = { FName(TEXT("leg_l")), FName(TEXT("leg_r")) };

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

	Halves.SetNum(MaxHalves);
	for (int32 Index = 0; Index < MaxHalves; ++Index)
	{
		USkeletalMeshComponent* Half = NewObject<USkeletalMeshComponent>(this);
		Half->SetupAttachment(RootComponent);
		Half->SetUsingAbsoluteLocation(true);
		Half->SetUsingAbsoluteRotation(true);
		Half->SetUsingAbsoluteScale(true);
		Half->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Half->SetVisibility(false);
		Half->RegisterComponent();
		HalfBodies.Add(Half);
	}
	if (ARPGFXField* Effects = ARPGFXField::Get(this))
	{
		Effects->OnSlowMotion.AddUObject(this, &ARPGGoreField::SlowDown);
	}
}

void ARPGGoreField::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (TimeSpeed != 1.f)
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
	Stain.Position = FVector(Position.X, Position.Y, RPGTerrain::GetZ(this, FVector2D(Position), 0.0) + RPGGoreField::StainHeight + NextStain * (1.f / RPGGoreField::MaxStains));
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
	if (Now < NextHitStop && RealSeconds < LastHitStop * RPGGoreField::HeavierStop)
	{
		return;
	}
	LastHitStop = RealSeconds;
	NextHitStop = Now + RealSeconds + RPGGoreField::HitStopInterval;
	HitStopEnd = Now + RealSeconds;
	UpdateTime();
}

void ARPGGoreField::SlowDown(float RealSeconds, float Speed)
{
	SlowStart = FPlatformTime::Seconds();
	SlowEnd = SlowStart + FMath::Max(0.01f, RealSeconds);
	SlowSpeed = FMath::Clamp(Speed, 0.05f, 1.f);
	UpdateTime();
}

void ARPGGoreField::UpdateTime()
{
	const double Now = FPlatformTime::Seconds();
	float Wanted = 1.f;
	if (Now < SlowEnd)
	{
		// The second half of it speeds up again.
		const float Share = static_cast<float>((Now - SlowStart) / (SlowEnd - SlowStart));
		Wanted = FMath::Lerp(SlowSpeed, 1.f, FMath::SmoothStep(0.5f, 1.f, Share));
	}
	Wanted = (Now < HitStopEnd ? RPGGoreField::HitStopDilation : Wanted) * FMath::Clamp(CVarRPGTimeScale.GetValueOnGameThread(), 0.02f, 1.f);
	if (Wanted != TimeSpeed)
	{
		TimeSpeed = Wanted;
		UGameplayStatics::SetGlobalTimeDilation(this, Wanted);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Finishers

USkeletalMeshComponent* ARPGGoreField::FindBody(const AActor& Victim, FName Bone)
{
	// Every character also has an empty one from the engine.
	TInlineComponentArray<USkeletalMeshComponent*> Bodies(&Victim);
	for (USkeletalMeshComponent* Body : Bodies)
	{
		if (Body && Body->GetSkeletalMeshAsset() && Body->GetBoneIndex(Bone) != INDEX_NONE)
		{
			return Body;
		}
	}
	return nullptr;
}

bool ARPGGoreField::CutInTwo(AActor& Victim, const FVector& Way)
{
	using namespace RPGGoreField;

	USkeletalMeshComponent* Legs = FindBody(Victim, UpperBone);
	if (!Legs || Legs->GetBoneIndex(LegBones[0]) == INDEX_NONE || !HalfBodies.IsValidIndex(NextHalf))
	{
		return false;
	}
	USkeletalMeshComponent* Upper = HalfBodies[NextHalf];
	FHalf& Half = Halves[NextHalf];
	NextHalf = (NextHalf + 1) % HalfBodies.Num();

	if (Upper->GetSkeletalMeshAsset() != Legs->GetSkeletalMeshAsset())
	{
		Upper->SetSkeletalMesh(Legs->GetSkeletalMeshAsset());
	}
	for (int32 Index = 0; Index < Legs->GetNumMaterials(); ++Index)
	{
		Upper->SetMaterial(Index, Legs->GetMaterial(Index));
	}
	// Stiff in the pose in which the blow met it. It falls as one piece.
	UAnimSingleNodeInstance* Playing = Legs->GetSingleNodeInstance();
	if (UAnimationAsset* Pose = Playing ? Playing->GetCurrentAsset() : nullptr)
	{
		Upper->PlayAnimation(Pose, false);
		Upper->SetPosition(Legs->GetPosition(), false);
		Upper->SetPlayRate(0.f);
	}
	const FVector Waist = Legs->GetBoneLocation(UpperBone);
	for (const FName& Leg : LegBones)
	{
		Upper->HideBoneByName(Leg, PBO_None);
	}
	Legs->HideBoneByName(UpperBone, PBO_None);

	Half = FHalf();
	Half.Rest = Legs->GetComponentTransform();
	Half.Waist = Half.Position = Waist;
	const FVector Out = Way.IsNearlyZero() ? -Victim.GetActorForwardVector() : Way.GetSafeNormal2D();
	Half.Axis = FVector::UpVector ^ Out;
	Half.Velocity = Out * FMath::FRandRange(230.f, 340.f) + FVector(0.f, 0.f, FMath::FRandRange(300.f, 420.f));
	Half.Life = HalfLife;
	Half.bFlying = true;
	Upper->SetWorldTransform(Half.Rest);
	Upper->SetVisibility(true);

	Spray(Waist, Out, 70, 1.15f);
	Spray(Waist, FVector::UpVector * 0.6f, 45, 1.f);
	ThrowChunks(Waist, Out, 1, ERPGGoreChunk::Guts, 0.5f);
	ThrowChunks(Waist, Out, 3, ERPGGoreChunk::Meat, 0.7f);
	AddFountain(Waist, FVector::ZeroVector, 0.7f);
	return true;
}

bool ARPGGoreField::Behead(AActor& Victim, const FVector& Way)
{
	USkeletalMeshComponent* Body = FindBody(Victim, RPGGoreField::HeadBone);
	if (!Body)
	{
		return false;
	}
	const FVector Neck = Body->GetBoneLocation(RPGGoreField::HeadBone);
	Body->HideBoneByName(RPGGoreField::HeadBone, PBO_None);

	FPiece& Head = AddPiece(ERPGGoreChunk::Skull);
	Head.Position = Neck + FVector(0.f, 0.f, 14.f);
	Head.Velocity = Way * FMath::FRandRange(240.f, 380.f) + FVector(FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(-70.f, 70.f), FMath::FRandRange(820.f, 980.f));
	Head.Spin = RPGGoreField::RandomRotation(800.f);
	Head.Scale = Layers[static_cast<int32>(ERPGGoreChunk::Skull)].bSculpted ? FVector(1.35f) : FVector(0.4f);
	Head.Life = RPGGoreField::ChunkLife;

	Spray(Neck, FVector::UpVector, 60, 1.25f);
	Spray(Neck, Way, 35, 1.f);
	// The body does not stand for longer than this.
	AddFountain(Neck, FVector::UpVector, 0.6f);
	return true;
}

bool ARPGGoreField::Crush(AActor& Victim, const FVector& Way)
{
	USceneComponent* Body = Victim.FindComponentByClass<URPGVisualComponent>();
	if (!Body)
	{
		return false;
	}
	Body->SetRelativeScale3D(Body->GetRelativeScale3D() * FVector(1.35f, 1.35f, 0.15f));

	const FVector Foot(Victim.GetActorLocation().X, Victim.GetActorLocation().Y, 25.0);
	constexpr int32 Jets = 7;
	for (int32 Index = 0; Index < Jets; ++Index)
	{
		Spray(Foot, FRotator(0.f, 360.f * Index / Jets + FMath::FRandRange(-15.f, 15.f), 0.f).Vector(), 16, 0.95f);
	}
	ThrowChunks(Foot, Way * 0.4f, 2, ERPGGoreChunk::Guts, 0.45f);
	ThrowChunks(Foot, Way * 0.4f, 5, ERPGGoreChunk::Bone, 0.6f);
	ThrowChunks(Foot, Way * 0.4f, 5, ERPGGoreChunk::Meat, 0.6f);
	return true;
}

void ARPGGoreField::TickHalves(float DeltaSeconds)
{
	using namespace RPGGoreField;

	for (int32 Index = 0; Index < Halves.Num(); ++Index)
	{
		FHalf& Half = Halves[Index];
		if (Half.Life <= 0.f)
		{
			continue;
		}
		USkeletalMeshComponent* Upper = HalfBodies[Index];
		Half.Life -= DeltaSeconds;
		if (Half.Life <= 0.f)
		{
			Upper->SetVisibility(false);
			continue;
		}
		const bool bShrinks = Half.Life < HalfShrink;
		if (!Half.bFlying && !bShrinks)
		{
			continue;
		}
		if (Half.bFlying)
		{
			Half.Velocity.Z += Gravity * DeltaSeconds;
			Half.Position += Half.Velocity * DeltaSeconds;
			Half.Degrees = FMath::Min(HalfDegrees, Half.Degrees + HalfTurn * DeltaSeconds);
			Half.NextDrip -= DeltaSeconds;
			if (Half.NextDrip <= 0.f)
			{
				Half.NextDrip = 0.035f;
				Spray(Half.Position, FVector::ZeroVector, 2, 0.4f);
			}
			const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
			const bool bGround = !Events || Events->HasFloor(Half.Position);
			const double Ground = RPGTerrain::GetZ(this, FVector2D(Half.Position), 0.0);
			if (bGround && Half.Position.Z <= Ground + HalfRest && Half.Velocity.Z < 0.0)
			{
				Half.Position.Z = Ground + HalfRest;
				Half.Degrees = HalfDegrees;
				Half.bFlying = false;
				AddPool(Half.Position, 75.f);
				Spray(Half.Position, FVector::ZeroVector, 18, 0.6f);
			}
			else if (Half.Position.Z < Ground + AbyssHeight)
			{
				Half.Life = 0.f;
				Upper->SetVisibility(false);
				continue;
			}
		}
		const FQuat Turn(Half.Axis, FMath::DegreesToRadians(Half.Degrees));
		const double Size = bShrinks ? FMath::Max(0.01f, Half.Life / HalfShrink) : 1.0;
		Upper->SetWorldTransform(FTransform(Turn * Half.Rest.GetRotation(), Half.Position + Turn.RotateVector(Half.Rest.GetLocation() - Half.Waist) * Size,
			Half.Rest.GetScale3D() * Size));
	}
}

void ARPGGoreField::Clear()
{
	Fountains.Reset();
	for (int32 Index = 0; Index < Halves.Num(); ++Index)
	{
		Halves[Index] = FHalf();
		HalfBodies[Index]->SetVisibility(false);
	}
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

	UpdateTime();
	TickHalves(DeltaSeconds);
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

			const double Ground = RPGTerrain::GetZ(this, FVector2D(Piece.Position), 0.0);
			const double RestHeight = Ground + Piece.Scale.GetMin() * (Layer.bSculpted ? 7.f : 50.f);
			if (Piece.Position.Z < Ground + RPGGoreField::AbyssHeight)
			{
				Piece.Life = 0.f;
			}
			// Below the ground it is already falling past the edge, and does not climb back.
			else if (Piece.Position.Z <= RestHeight && Piece.Position.Z > Ground - 60.0 && Piece.Velocity.Z < 0.f && (!Events || Events->HasFloor(Piece.Position)))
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
		StainTransforms[Index] = FTransform(RPGTerrain::LayFlat(this, Stain.Position, Stain.Yaw, Stain.Radius), Stain.Position, FVector(Width * Stain.Stretch, Width, 0.004f));
	}
	StainMesh->BatchUpdateInstancesTransforms(0, StainTransforms, true, true, true);
}
