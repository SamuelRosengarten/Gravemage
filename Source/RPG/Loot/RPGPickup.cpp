#include "Loot/RPGPickup.h"

#include "Core/RPGFocus.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootStyle.h"
#include "Loot/RPGLootSubsystem.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "RPG.h"

namespace RPGPickupPrivate
{
	/** Air between the hovering item and the ground. */
	constexpr float HoverGap = 13.f;
	constexpr float CollectDistance = 70.f;
	/** Wait before trying again when the bag was full. */
	constexpr float FullBagDelay = 2.f;
	constexpr float TurnSpeed = 42.f;
	/** The bounces: seconds and height of the first and the second hop. */
	constexpr float FirstHop = 0.26f;
	constexpr float FirstHopHeight = 24.f;
	constexpr float SecondHop = 0.16f;
	constexpr float SecondHopHeight = 8.f;
	constexpr float SettleTime = 0.45f;
	constexpr float FadeOutTime = 0.18f;
	/** How far the first touch is from the landing point. Less than the free ground that the subsystem asks for. */
	constexpr float BounceTravel = 30.f;
	/** Brightness of all light around loot. */
	constexpr float LightScale = 1.5f;
	/** Lowest light on the ground. Loot lies in blood, and the stains of the gore field reach up to 3.8 cm. */
	constexpr float LightHeight = 4.6f;
	/** Turns the pieces of light, which face -X, up towards the camera. */
	const FRotator FaceCamera(-33.f, 0.f, 0.f);
	const FRotator FaceUp(-90.f, 0.f, 0.f);

	const FName ColorParameter(TEXT("Color"));
	const FName GlowParameter(TEXT("Glow"));

	/** What a rarity looks like on the ground, in cm. Tools/Blender/build_loot.py draws its preview with the same numbers. */
	struct FRarityLook
	{
		float ShaftWidth;
		float ShaftHeight;
		float ShaftStrength;
		float RingRadius;
		int32 Sparks;
		float Candelas;
		float LightRadius;
	};
	constexpr FRarityLook Looks[] =
	{
		{ 0.f, 0.f, 0.f, 0.f, 0, 0.f, 0.f },
		{ 46.f, 120.f, 0.6f, 0.f, 0, 1.6f, 200.f },
		{ 56.f, 180.f, 0.9f, 46.f, 0, 3.f, 260.f },
		{ 64.f, 230.f, 1.2f, 50.f, 10, 4.5f, 310.f },
		{ 74.f, 280.f, 1.5f, 56.f, 18, 6.5f, 360.f }
	};
	static_assert(UE_ARRAY_COUNT(Looks) == static_cast<int32>(ERPGRarity::Legendary) + 1);

	const FRarityLook& GetLook(ERPGRarity Rarity)
	{
		return Looks[FMath::Clamp(static_cast<int32>(Rarity), 0, static_cast<int32>(UE_ARRAY_COUNT(Looks)) - 1)];
	}

	UStaticMesh* LoadShape(const TCHAR* Path)
	{
		return LoadObject<UStaticMesh>(nullptr, Path);
	}
	UStaticMesh* Cube() { return LoadShape(TEXT("/Engine/BasicShapes/Cube.Cube")); }
	UStaticMesh* Sphere() { return LoadShape(TEXT("/Engine/BasicShapes/Sphere.Sphere")); }
	UStaticMesh* Cylinder() { return LoadShape(TEXT("/Engine/BasicShapes/Cylinder.Cylinder")); }
	UStaticMesh* Cone() { return LoadShape(TEXT("/Engine/BasicShapes/Cone.Cone")); }

	/** Null when Tools/Unreal/import_loot.py has not made it yet. */
	UStaticMesh* LoadLoot(const FString& Name)
	{
		const FString Package = TEXT("/Game/Loot/SM_Loot_") + Name;
		return FPackageName::DoesPackageExist(Package)
			? LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.SM_Loot_%s"), *Package, *Name))
			: nullptr;
	}

	/** The arc of a throw or a hop: 0 at both ends, 1 in the middle. */
	float ArcHeight(float Alpha)
	{
		return 4.f * Alpha * (1.f - Alpha);
	}
}

ARPGPickup::ARPGPickup()
{
	Tags.Add(RPGFocus::LootTag);
	PrimaryActorTick.bCanEverTick = true;

	SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot"));
	RootComponent = SceneRoot;
	Body = CreateDefaultSubobject<USceneComponent>(TEXT("Body"));
	Body->SetupAttachment(SceneRoot);
	Glow = CreateDefaultSubobject<USceneComponent>(TEXT("Glow"));
	Glow->SetupAttachment(SceneRoot);
}

void ARPGPickup::Preload(TArray<TObjectPtr<UObject>>& OutAssets)
{
	const auto Keep = [&OutAssets](const TCHAR* Name)
	{
		if (UStaticMesh* Mesh = RPGPickupPrivate::LoadLoot(Name))
		{
			OutAssets.Add(Mesh);
		}
	};
	for (const TCHAR* Name : { TEXT("GoldCoin"), TEXT("GoldSmall"), TEXT("GoldLarge"), TEXT("Shaft"), TEXT("Halo"), TEXT("Runes"), TEXT("Spark") })
	{
		Keep(Name);
	}
	for (const RPGLootStyle::FItemModel& Entry : RPGLootStyle::ItemModels)
	{
		Keep(Entry.Model);
	}
}

void ARPGPickup::InitPickup(const FRPGItemRow& Row, int32 InCount, const FVector& InLandingPoint)
{
	ItemId = Row.Id;
	ItemType = Row.Type;
	Rarity = Row.Rarity;
	bManaPotion = Row.ManaAmount > Row.HealAmount;
	bBeats = Row.Id == FName(TEXT("MatBeatingHeart"));
	Count = FMath::Max(1, InCount);
	Yaw = FMath::FRandRange(-25.f, 25.f);

	// Equipment stays long enough on the ground to be admired.
	const bool bEquipment = URPGInventoryComponent::GetEquipmentIndex(ItemType) != INDEX_NONE;
	HomingDelay = bEquipment ? 1.2f : 0.25f;
	HomingRadius = bEquipment ? 320.f : 480.f;

	BuildModel(Row);
	BuildGlow();
	SetGlowLevel(0.f);
	StartBurst(GetActorLocation(), InLandingPoint);
}

void ARPGPickup::AddCount(int32 Amount)
{
	Count += Amount;
	if (Model && ItemType == ERPGItemType::Gold)
	{
		FRPGItemRow Row;
		Row.Type = ItemType;
		if (UStaticMesh* Mesh = RPGPickupPrivate::LoadLoot(RPGLootStyle::ModelName(Row, Count)))
		{
			Model->SetStaticMesh(Mesh);
			RestHeight = -Mesh->GetBoundingBox().Min.Z;
		}
	}
}

void ARPGPickup::BuildModel(const FRPGItemRow& Row)
{
	if (Row.Type == ERPGItemType::Staff && Row.Wand.Family != ERPGWeaponFamily::Wand)
	{
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
		const FRPGItemRow* Look = Data ? Data->FindItem(Row.GetLookId()) : nullptr;
		const bool bBorrows = Look && !Look->StandIn.IsNone() && !FPackageName::DoesPackageExist(TEXT("/Game/Weapons/SM_Weapon_") + Look->Id.ToString());
		const FRPGItemRow* StandIn = bBorrows ? Data->FindItem(Look->StandIn) : nullptr;
		RPGWeaponModel::AddPile(*this, *Body, StandIn ? *StandIn : Row);
		RestHeight = 34.f;
		return;
	}
	UStaticMesh* Mesh = RPGPickupPrivate::LoadLoot(RPGLootStyle::ModelName(Row, Count));
	if (!Mesh)
	{
		BuildShapes();
		return;
	}
	Model = NewObject<UStaticMeshComponent>(this);
	Model->SetupAttachment(Body);
	Model->SetStaticMesh(Mesh);
	Model->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	// The zone generator clears away what lies around by this channel
	Model->SetCollisionObjectType(ECC_RPGPickup);
	Model->SetCanEverAffectNavigation(false);
	// Dozens of turning things would redraw the shadow maps every frame
	Model->SetCastShadow(false);
	RPGFocus::Mark(*Model);
	Model->RegisterComponent();
	RestHeight = -Mesh->GetBoundingBox().Min.Z;
}

UStaticMeshComponent* ARPGPickup::AddLight(USceneComponent* Parent, const TCHAR* Name, float Strength, const FVector& Location,
	const FVector& Scale, const FRotator& Rotation, UClass* Class)
{
	UStaticMesh* Mesh = RPGPickupPrivate::LoadLoot(Name);
	if (!Mesh)
	{
		return nullptr;
	}
	UStaticMeshComponent* Piece = NewObject<UStaticMeshComponent>(this, Class ? Class : UStaticMeshComponent::StaticClass());
	Piece->SetMobility(EComponentMobility::Movable);
	Piece->SetupAttachment(Parent);
	Piece->SetStaticMesh(Mesh);
	Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Piece->SetCanEverAffectNavigation(false);
	Piece->SetCastShadow(false);
	Piece->SetVisibleInRayTracing(false);
	Piece->SetRelativeLocationAndRotation(Location, Rotation);
	Piece->SetRelativeScale3D(Scale);
	Piece->RegisterComponent();
	if (UMaterialInstanceDynamic* Material = Piece->CreateDynamicMaterialInstance(0))
	{
		Material->SetVectorParameterValue(RPGPickupPrivate::ColorParameter, RPGLootStyle::RarityColor(Rarity) * (Strength * RPGPickupPrivate::LightScale));
		Material->SetScalarParameterValue(RPGPickupPrivate::GlowParameter, 1.f);
		if (Parent == Glow.Get())
		{
			GlowMaterials.Add(Material);
		}
	}
	return Piece;
}

void ARPGPickup::BuildGlow()
{
	using namespace RPGPickupPrivate;

	const FRarityLook& Look = GetLook(Rarity);
	const bool bPlain = ItemType == ERPGItemType::Gold || ItemType == ERPGItemType::Potion || ItemType == ERPGItemType::Material;
	const float Size = bPlain ? 0.75f : 1.f;

	// The pool of light on the ground. Common things get little more than that.
	if (!AddLight(Glow, TEXT("Halo"), Rarity == ERPGRarity::Common ? 0.16f : 0.3f, FVector(0.f, 0.f, LightHeight), FVector(1.f, 0.9f * Size, 0.9f * Size), FaceUp))
	{
		BuildShapeGlow();
		return;
	}
	Aura = AddLight(SceneRoot, TEXT("Halo"), Rarity == ERPGRarity::Common ? 0.06f : 0.18f, FVector(18.f, 0.f, 0.f), FVector(1.f, 0.7f * Size, 0.7f * Size), FaceCamera);
	if (Look.ShaftHeight > 0.f)
	{
		// Behind the item, so that it does not wash it out
		AddLight(Glow, TEXT("Shaft"), Look.ShaftStrength, FVector(14.f, 0.f, LightHeight), FVector(1.f, Look.ShaftWidth * Size / 100.f, Look.ShaftHeight * Size / 100.f));
	}
	if (Look.RingRadius > 0.f)
	{
		RingScale = Look.RingRadius * (bPlain ? 0.85f : 1.f) / 50.f;
		Ring = AddLight(Glow, TEXT("Runes"), 1.3f, FVector(0.f, 0.f, LightHeight + 0.8f), FVector(RingScale, RingScale, 1.f));
		if (Rarity == ERPGRarity::Legendary)
		{
			InnerRing = AddLight(Glow, TEXT("Runes"), 0.9f, FVector(0.f, 0.f, LightHeight + 1.6f), FVector(RingScale * 0.5f, RingScale * 0.5f, 1.f));
		}
	}
	if (Look.Sparks > 0)
	{
		Sparks = Cast<UInstancedStaticMeshComponent>(AddLight(Glow, TEXT("Spark"), 4.f, FVector::ZeroVector, FVector::OneVector,
			FRotator::ZeroRotator, UInstancedStaticMeshComponent::StaticClass()));
	}
	if (Sparks)
	{
		SparkHeight = Look.ShaftHeight * 0.55f;
		for (int32 Index = 0; Index < Look.Sparks; ++Index)
		{
			SparkStates.Add({ FMath::FRand(), FMath::FRandRange(0.35f, 0.7f), FMath::FRandRange(0.f, UE_TWO_PI), FMath::FRandRange(18.f, 42.f), FMath::FRandRange(0.7f, 1.3f) });
			SparkTransforms.Add(FTransform::Identity);
		}
		Sparks->AddInstances(SparkTransforms, false);
		TickSparks();
	}
}

void ARPGPickup::SetLit(bool bLit)
{
	if (bLit && !Lamp)
	{
		const RPGPickupPrivate::FRarityLook& Look = RPGPickupPrivate::GetLook(Rarity);
		Lamp = NewObject<UPointLightComponent>(this);
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetupAttachment(SceneRoot);
		// Above the item and a little towards the camera, where it lights the side that is seen
		Lamp->SetRelativeLocation(FVector(-18.f, 0.f, 62.f));
		Lamp->SetCastShadows(false);
		Lamp->SetIntensityUnits(ELightUnits::Candelas);
		Lamp->SetIntensity(Look.Candelas);
		Lamp->SetLightColor(RPGLootStyle::RarityColor(Rarity));
		Lamp->SetAttenuationRadius(Look.LightRadius);
		Lamp->RegisterComponent();
	}
	if (Lamp)
	{
		Lamp->SetVisibility(bLit);
	}
}

void ARPGPickup::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed)
	{
		// Its light goes to the next best item
		if (URPGLootSubsystem* Loot = GetWorld() ? GetWorld()->GetSubsystem<URPGLootSubsystem>() : nullptr)
		{
			Loot->ShareLights();
		}
	}
	Super::EndPlay(EndPlayReason);
}

UStaticMeshComponent* ARPGPickup::AddShape(USceneComponent* Parent, UStaticMesh* Mesh, UMaterialInterface* Material,
	const FVector& Location, const FVector& Scale, const FLinearColor& Color, const FRotator& Rotation)
{
	UStaticMeshComponent* Shape = NewObject<UStaticMeshComponent>(this);
	Shape->SetupAttachment(Parent);
	Shape->SetStaticMesh(Mesh);
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shape->SetCollisionObjectType(ECC_RPGPickup);
	Shape->SetCastShadow(false);
	Shape->SetRelativeLocationAndRotation(Location, Rotation);
	Shape->SetRelativeScale3D(Scale);
	Shape->SetMaterial(0, Material);
	RPGFocus::Mark(*Shape);
	Shape->RegisterComponent();
	if (UMaterialInstanceDynamic* Dynamic = Shape->CreateDynamicMaterialInstance(0))
	{
		Dynamic->SetVectorParameterValue(RPGPickupPrivate::ColorParameter, Color);
	}
	return Shape;
}

void ARPGPickup::BuildShapes()
{
	using namespace RPGPickupPrivate;

	RestHeight = 24.f;
	UMaterialInterface* Solid = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	const FLinearColor Tint = RPGLootStyle::RarityColor(Rarity);
	const FLinearColor Wood(0.16f, 0.07f, 0.025f);
	const FLinearColor Metal(0.9f, 0.55f, 0.08f);

	switch (ItemType)
	{
	case ERPGItemType::Gold:
		AddShape(Body, Cylinder(), Solid, FVector(0, 0, -6), FVector(0.26f, 0.26f, 0.05f), Metal);
		AddShape(Body, Cylinder(), Solid, FVector(6, 4, 0), FVector(0.24f, 0.24f, 0.05f), Metal * 1.3f);
		AddShape(Body, Cylinder(), Solid, FVector(-3, 2, 6), FVector(0.22f, 0.22f, 0.05f), Metal, FRotator(20.f, 0.f, 12.f));
		break;
	case ERPGItemType::Potion:
	{
		const ERPGResource Resource = RPGClasses::GetResource(UGameplayStatics::GetPlayerPawn(this, 0));
		// Mana keeps its deep blue. The others shine in the colour of their bar.
		const FLinearColor Other = Resource == ERPGResource::Mana ? FLinearColor(0.04f, 0.15f, 1.f) : RPGClasses::GetResourceColor(Resource);
		const FLinearColor Liquid = bManaPotion ? Other : FLinearColor(0.8f, 0.01f, 0.02f);
		AddShape(Body, Sphere(), Solid, FVector::ZeroVector, FVector(0.28f), Liquid);
		AddShape(Body, Cylinder(), Solid, FVector(0, 0, 16), FVector(0.1f, 0.1f, 0.12f), Liquid * 0.6f);
		AddShape(Body, Cylinder(), Solid, FVector(0, 0, 23), FVector(0.13f, 0.13f, 0.05f), Wood);
		break;
	}
	case ERPGItemType::Staff:
		AddShape(Body, Cylinder(), Solid, FVector::ZeroVector, FVector(0.06f, 0.06f, 0.8f), Wood, FRotator(18.f, 0.f, 0.f));
		AddShape(Body, Sphere(), Solid, FVector(-13, 0, 40), FVector(0.2f), Tint);
		break;
	case ERPGItemType::Hat:
		AddShape(Body, Cylinder(), Solid, FVector(0, 0, -10), FVector(0.55f, 0.55f, 0.03f), Tint * 0.6f);
		AddShape(Body, Cone(), Solid, FVector(0, 0, 9), FVector(0.32f, 0.32f, 0.38f), Tint);
		break;
	case ERPGItemType::Robe:
		AddShape(Body, Cone(), Solid, FVector::ZeroVector, FVector(0.42f, 0.42f, 0.55f), Tint);
		AddShape(Body, Cylinder(), Solid, FVector(0, 0, -4), FVector(0.3f, 0.3f, 0.04f), Metal);
		break;
	case ERPGItemType::Ring:
		AddShape(Body, Cylinder(), Solid, FVector::ZeroVector, FVector(0.26f, 0.26f, 0.06f), Metal, FRotator(90.f, 0.f, 0.f));
		AddShape(Body, Sphere(), Solid, FVector(0, 0, 16), FVector(0.13f), Tint);
		break;
	default:
		// A lump of something. The red side is the honest one.
		AddShape(Body, Sphere(), Solid, FVector::ZeroVector, FVector(0.24f, 0.18f, 0.16f), FLinearColor(0.45f, 0.02f, 0.02f));
		AddShape(Body, Cube(), Solid, FVector(5, 3, 5), FVector(0.1f, 0.1f, 0.16f), Tint, FRotator(30.f, 15.f, 0.f));
		break;
	}
}

void ARPGPickup::BuildShapeGlow()
{
	using namespace RPGPickupPrivate;

	UMaterialInterface* Light = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/EngineDebugMaterials/M_SimpleUnlitTranslucent.M_SimpleUnlitTranslucent"));
	if (!Light)
	{
		return;
	}
	const FLinearColor Tint = RPGLootStyle::RarityColor(Rarity);
	const int32 Tier = static_cast<int32>(Rarity);
	const bool bPlain = ItemType == ERPGItemType::Gold || ItemType == ERPGItemType::Potion || ItemType == ERPGItemType::Material;
	const float BeamHeight = (bPlain ? 70.f : 130.f) + 95.f * Tier;
	FLinearColor BeamColor = Tint * (1.5f + Tier);
	BeamColor.A = 0.22f + 0.06f * Tier;
	FLinearColor CoreColor = Tint * (4.f + 2.f * Tier);
	CoreColor.A = 0.6f;

	// Engine cylinders are 100 cm tall with a centred pivot.
	const float Width = bPlain ? 0.5f : 1.f;
	AddShape(Glow, Cylinder(), Light, FVector(0, 0, BeamHeight * 0.5f), FVector(0.16f * Width, 0.16f * Width, BeamHeight / 100.f), BeamColor);
	AddShape(Glow, Cylinder(), Light, FVector(0, 0, BeamHeight * 0.5f), FVector(0.04f * Width, 0.04f * Width, BeamHeight / 100.f), CoreColor);
	AddShape(Glow, Cylinder(), Light, FVector(0, 0, 2.f), FVector(0.75f * Width, 0.75f * Width, 0.01f), BeamColor);
}

void ARPGPickup::SetBodyHeight(float Height)
{
	BodyHeight = Height;
	Body->SetRelativeLocation(FVector(0.f, 0.f, Height));
	if (Aura)
	{
		Aura->SetRelativeLocation(FVector(18.f, 0.f, Height));
	}
}

void ARPGPickup::SetGlowLevel(float Level)
{
	const bool bShown = Level > 0.f;
	if (Glow->GetVisibleFlag() != bShown)
	{
		Glow->SetVisibility(bShown, true);
	}
	if (bShown)
	{
		for (UMaterialInstanceDynamic* Material : GlowMaterials)
		{
			Material->SetScalarParameterValue(RPGPickupPrivate::GlowParameter, Level);
		}
	}
}

void ARPGPickup::StartBurst(const FVector& From, const FVector& To)
{
	Phase = EPhase::Burst;
	PhaseTime = 0.f;
	HomingSpeed = 0.f;
	LandingPoint = To;
	StartHeight = From.Z - To.Z;
	BurstStart = FVector(From.X, From.Y, To.Z);

	const FVector Path = LandingPoint - BurstStart;
	const float Distance = Path.Size2D();
	const FVector Direction = Path.GetSafeNormal2D();
	BouncePoint = LandingPoint - Direction * FMath::Min(Distance * 0.15f, RPGPickupPrivate::BounceTravel);
	BurstDuration = FMath::Max(FMath::FRandRange(0.5f, 0.75f), Distance / 900.f);
	BurstHeight = FMath::FRandRange(140.f, 260.f);

	// Rolls the way it flies, and is upright again when it touches the ground.
	TumbleAxis = Direction.IsNearlyZero() ? FVector::RightVector : FVector::UpVector.Cross(Direction);
	TumbleDegrees = 360.f * FMath::RandRange(1, 2);

	SetActorLocation(BurstStart);
	SetBodyHeight(StartHeight);
}

void ARPGPickup::EnterGround(const FVector& Location)
{
	const float WorldHeight = GetActorLocation().Z + BodyHeight;
	Phase = EPhase::Ground;
	PhaseTime = 0.f;
	HomingSpeed = 0.f;
	LandingPoint = FVector(Location.X, Location.Y, LandingPoint.Z);
	SetActorLocation(LandingPoint);
	SettleHeight = WorldHeight - LandingPoint.Z;
	SetBodyHeight(SettleHeight);
}

void ARPGPickup::Drop()
{
	const FVector Location = GetActorLocation();
	const URPGLootSubsystem* Loot = GetWorld()->GetSubsystem<URPGLootSubsystem>();
	if (!Loot || Loot->CanLandAt(Location))
	{
		EnterGround(Location);
		return;
	}
	SetGlowLevel(0.f);
	StartBurst(Location + FVector(0.f, 0.f, BodyHeight), LandingPoint);
}

APawn* ARPGPickup::FindLivingPlayer() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Player = PC ? PC->GetPawn() : nullptr;
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	return Health && Health->IsAlive() ? Player : nullptr;
}

void ARPGPickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	Age += DeltaSeconds;
	PhaseTime += DeltaSeconds;
	Yaw = FMath::Fmod(Yaw + DeltaSeconds * RPGPickupPrivate::TurnSpeed, 360.f);
	Body->SetRelativeRotation(FRotator(0.f, Yaw, 0.f));
	if (bBeats)
	{
		// Two quick beats, then a rest
		const float Beat = FMath::Frac(Age * 1.1f);
		const float Pulse = FMath::Exp(-FMath::Square((Beat - 0.12f) * 16.f)) + 0.7f * FMath::Exp(-FMath::Square((Beat - 0.34f) * 16.f));
		Body->SetRelativeScale3D(FVector(1.f + 0.14f * Pulse));
	}

	if (Phase == EPhase::Burst)
	{
		TickBurst();
		return;
	}

	APawn* Player = FindLivingPlayer();
	if (Phase == EPhase::Ground)
	{
		TickGround();
		if (Player && PhaseTime >= HomingDelay && FVector::Dist2D(Player->GetActorLocation(), GetActorLocation()) < HomingRadius)
		{
			Phase = EPhase::Homing;
			PhaseTime = 0.f;
		}
		return;
	}

	if (!Player)
	{
		Drop();
		return;
	}
	TickHoming(*Player, DeltaSeconds);
}

void ARPGPickup::TickBurst()
{
	using namespace RPGPickupPrivate;

	float Time = PhaseTime;
	if (Time < BurstDuration)
	{
		const float Alpha = Time / BurstDuration;
		SetActorLocation(FMath::Lerp(BurstStart, BouncePoint, Alpha));
		SetBodyHeight(FMath::Lerp(StartHeight, RestHeight, Alpha) + BurstHeight * ArcHeight(Alpha));
		const FQuat Tumble(TumbleAxis, FMath::DegreesToRadians(TumbleDegrees * (Alpha - 1.f)));
		Body->SetRelativeRotation(Tumble * FRotator(0.f, Yaw, 0.f).Quaternion());
		return;
	}
	Time -= BurstDuration;
	if (Time < FirstHop)
	{
		const float Alpha = Time / FirstHop;
		SetActorLocation(FMath::Lerp(BouncePoint, LandingPoint, Alpha * 0.75f));
		SetBodyHeight(RestHeight + FirstHopHeight * ArcHeight(Alpha));
		return;
	}
	Time -= FirstHop;
	if (Time < SecondHop)
	{
		const float Alpha = Time / SecondHop;
		SetActorLocation(FMath::Lerp(BouncePoint, LandingPoint, 0.75f + 0.25f * Alpha));
		SetBodyHeight(RestHeight + SecondHopHeight * ArcHeight(Alpha));
		return;
	}
	SetActorLocation(LandingPoint);
	SetBodyHeight(RestHeight);
	EnterGround(LandingPoint);
}

void ARPGPickup::TickGround()
{
	using namespace RPGPickupPrivate;

	const float Rise = FMath::SmoothStep(0.f, 1.f, PhaseTime / SettleTime);
	SetBodyHeight(FMath::Lerp(SettleHeight, RestHeight + HoverGap, Rise) + 4.f * Rise * FMath::Sin(PhaseTime * 2.4f));

	// A flash when it comes to rest, then a slow pulse
	const float Flash = 1.4f * FMath::Exp(-PhaseTime * 4.5f);
	SetGlowLevel(FMath::Min(1.f, PhaseTime / 0.1f) * (1.f + Flash + 0.12f * FMath::Sin(Age * 2.6f)));

	const float Open = FMath::InterpEaseOut(0.25f, 1.f, FMath::Clamp(PhaseTime / 0.4f, 0.f, 1.f), 3.f);
	if (Ring)
	{
		Ring->SetRelativeScale3D(FVector(RingScale * Open, RingScale * Open, 1.f));
		Ring->SetRelativeRotation(FRotator(0.f, FMath::Fmod(Age * 24.f, 360.f), 0.f));
	}
	if (InnerRing)
	{
		InnerRing->SetRelativeScale3D(FVector(RingScale * 0.5f * Open, RingScale * 0.5f * Open, 1.f));
		InnerRing->SetRelativeRotation(FRotator(0.f, -FMath::Fmod(Age * 40.f, 360.f), 0.f));
	}
	TickSparks();
}

void ARPGPickup::TickSparks()
{
	if (!Sparks)
	{
		return;
	}
	const FQuat Facing = RPGPickupPrivate::FaceCamera.Quaternion();
	for (int32 Index = 0; Index < SparkStates.Num(); ++Index)
	{
		// Rises in a narrowing spiral, grows and shrinks away
		const FSpark& Spark = SparkStates[Index];
		const float Life = FMath::Frac(Spark.Phase + Age * Spark.Speed);
		const float Angle = Spark.Angle + Life * 2.6f;
		const float Radius = Spark.Radius * (1.f - 0.55f * Life);
		const float Size = FMath::Max(0.01f, Spark.Size * FMath::Sin(UE_PI * Life));
		SparkTransforms[Index] = FTransform(Facing, FVector(FMath::Cos(Angle) * Radius, FMath::Sin(Angle) * Radius, 6.f + SparkHeight * Life), FVector(Size));
	}
	Sparks->BatchUpdateInstancesTransforms(0, SparkTransforms, false, true, true);
}

void ARPGPickup::TickHoming(APawn& Player, float DeltaSeconds)
{
	using namespace RPGPickupPrivate;

	SetGlowLevel(1.f - PhaseTime / FadeOutTime);
	HomingSpeed = FMath::Min(2600.f, HomingSpeed + 4200.f * DeltaSeconds);
	const FVector Target = Player.GetActorLocation() - FVector(0.f, 0.f, BodyHeight);
	SetActorLocation(FMath::VInterpConstantTo(GetActorLocation(), Target, DeltaSeconds, HomingSpeed));
	if (FVector::Dist(GetActorLocation(), Target) < CollectDistance && !TryCollect())
	{
		HomingDelay = FullBagDelay;
		Drop();
	}
}

bool ARPGPickup::TryCollect()
{
	APawn* Player = FindLivingPlayer();
	URPGInventoryComponent* Inventory = Player ? Player->FindComponentByClass<URPGInventoryComponent>() : nullptr;
	if (!Inventory)
	{
		return false;
	}
	Count = Inventory->AddItem(ItemId, Count);
	if (Count > 0)
	{
		return false;
	}
	Destroy();
	return true;
}
