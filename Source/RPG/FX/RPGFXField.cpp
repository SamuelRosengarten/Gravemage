#include "FX/RPGFXField.h"

#include "Camera/CameraShakeBase.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "RPG.h"
#include "UObject/ConstructorHelpers.h"
#include "UObject/SoftObjectPath.h"

static TAutoConsoleVariable<float> CVarRPGFXBrightness(TEXT("rpg.FXBrightness"), 1.f,
	TEXT("Brightness of all effect sprites. Lower it when effects wash out the fight."));

/** Per instance data. Must match DATA in Tools/FX/create_fx.py. */
enum ERPGFXData : int32
{
	FXData_Frame,
	FXData_RampA,
	FXData_RampB,
	FXData_Opacity,
	FXData_Glow,
	FXData_Cover,
	FXData_Progress,
	FXData_SizeX,
	FXData_SizeY,
	FXData_TintR,
	FXData_TintG,
	FXData_TintB,
	FXData_Count
};

namespace RPGFXField
{
	constexpr int32 MaxSprites = 1500;
	constexpr int32 SheetCount = static_cast<int32>(ERPGFXSheet::Count);
	constexpr int32 MaxLights = 8;
	/** The rest is kept for flashes. */
	constexpr int32 MaxAttachedLights = 5;
	/** Tuned on screen: any brighter and area spells wash the fight out to white. */
	constexpr float LightScale = 0.3f;
	/** The engine plane is 100 cm wide. */
	constexpr float PlaneSize = 100.f;
	/** Above the ground dressing, which goes up to 3 cm, and the blood on it, which goes up to 3.6 cm. */
	constexpr float FlatHeight = 5.f;
	/** Keeps the feet of upright sprites out of the floor. */
	constexpr float FloorGap = 2.f;
	constexpr float MaxPull = 420.f;
	/** Mist parts around the player within this distance, and is pushed out by this much at most. */
	constexpr float ShyRadius = 270.f;
	constexpr float ShyPush = 110.f;

	/** Same order as ERPGFXSheet. */
	const TCHAR* const SheetNames[] =
	{
		TEXT("Glow"), TEXT("Smoke"), TEXT("Flame"), TEXT("Comet"), TEXT("Explosion"), TEXT("Ember"), TEXT("Bolt"), TEXT("Arcs"),
		TEXT("Beam"), TEXT("Ice"), TEXT("Frost"), TEXT("Shard"), TEXT("Sparkle"), TEXT("Arcane"), TEXT("Orb"), TEXT("Void"),
		TEXT("Wisp"), TEXT("Slash"), TEXT("Ring"), TEXT("Impact"), TEXT("Skull"), TEXT("Roots"), TEXT("Boulder"), TEXT("Blob"),
		TEXT("Runes"), TEXT("Aftermath"), TEXT("Arrow"), TEXT("Fog"), TEXT("Nature"), TEXT("Edge"),
		TEXT("Scar"), TEXT("Lance"), TEXT("Splash"), TEXT("Facet"), nullptr
	};
	static_assert(UE_ARRAY_COUNT(SheetNames) == SheetCount, "Every sheet needs a texture name");

	/** The effects do without these. */
	bool IsOptional(ERPGFXSheet Sheet)
	{
		switch (Sheet)
		{
		case ERPGFXSheet::Nature:
		case ERPGFXSheet::Edge:
		case ERPGFXSheet::Scar:
		case ERPGFXSheet::Lance:
		case ERPGFXSheet::Splash:
		case ERPGFXSheet::Facet: return true;
		default: return false;
		}
	}

	/** Frames per row and per column. */
	float GetGrid(ERPGFXSheet Sheet)
	{
		switch (Sheet)
		{
		case ERPGFXSheet::Glow:
		case ERPGFXSheet::Runes:
		case ERPGFXSheet::Aftermath:
		case ERPGFXSheet::Fog: return 2.f;
		default: return 4.f;
		}
	}

	/** Sheets are drawn one after the other. Inside a sheet, sprites are sorted by distance. */
	int32 GetSortPriority(ERPGFXSheet Sheet, bool bFlat)
	{
		if (bFlat)
		{
			switch (Sheet)
			{
			case ERPGFXSheet::Aftermath: return -40;
			case ERPGFXSheet::Scar: return -39;
			case ERPGFXSheet::Splash: return -38;
			case ERPGFXSheet::Glow: return -35;
			case ERPGFXSheet::Runes: return -30;
			case ERPGFXSheet::Telegraph: return -20;
			default: return -25;
			}
		}
		switch (Sheet)
		{
		case ERPGFXSheet::Fog: return 0;
		case ERPGFXSheet::Smoke: return 1;
		case ERPGFXSheet::Glow: return 2;
		case ERPGFXSheet::Roots:
		case ERPGFXSheet::Ice: return 3;
		case ERPGFXSheet::Wisp:
		case ERPGFXSheet::Comet:
		case ERPGFXSheet::Flame: return 4;
		case ERPGFXSheet::Boulder:
		case ERPGFXSheet::Blob:
		case ERPGFXSheet::Skull:
		case ERPGFXSheet::Arrow:
		case ERPGFXSheet::Void:
		case ERPGFXSheet::Nature:
		case ERPGFXSheet::Orb: return 5;
		case ERPGFXSheet::Explosion:
		case ERPGFXSheet::Splash:
		case ERPGFXSheet::Frost: return 6;
		case ERPGFXSheet::Beam: return 7;
		case ERPGFXSheet::Bolt:
		case ERPGFXSheet::Arcs: return 8;
		default: return 9;
		}
	}

	float Ease(const FRPGFXSprite& Sprite, float Alpha)
	{
		return Sprite.bEaseIn ? FMath::Pow(Alpha, Sprite.Ease) : 1.f - FMath::Pow(1.f - Alpha, Sprite.Ease);
	}

	int32 GetFrame(const FRPGFXSprite& Sprite, float Age, float Alpha)
	{
		const int32 Count = FMath::Max(1, Sprite.FrameCount);
		return Sprite.FrameFirst + (Sprite.FrameRate > 0.f
			? (FMath::FloorToInt32(Age * Sprite.FrameRate) + Sprite.FramePhase) % Count
			: FMath::Min(Count - 1, FMath::FloorToInt32(Alpha * Count)));
	}
}

ARPGFXField::ARPGFXField()
{
	PrimaryActorTick.bCanEverTick = true;
	// After everything that sprites are attached to has moved, and after the camera.
	PrimaryActorTick.TickGroup = TG_PostUpdateWork;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent->SetMobility(EComponentMobility::Movable);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	PlaneMesh = Plane.Object;
}

ARPGFXField* ARPGFXField::Get(const UObject* WorldContext)
{
	UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	if (!World || !World->IsGameWorld() || World->bIsTearingDown)
	{
		return nullptr;
	}

	TActorIterator<ARPGFXField> Existing(World);
	if (Existing)
	{
		return *Existing;
	}

	FActorSpawnParameters Parameters;
	Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	return World->SpawnActor<ARPGFXField>(FVector::ZeroVector, FRotator::ZeroRotator, Parameters);
}

UObject* ARPGFXField::LoadArt(const TCHAR* Name)
{
	const FString Package = FString(TEXT("/Game/FX")) / Name;
	if (!FPackageName::DoesPackageExist(Package))
	{
		return nullptr;
	}
	return LoadObject<UObject>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *FPackageName::GetShortName(Package)));
}

void ARPGFXField::PostInitializeComponents()
{
	Super::PostInitializeComponents();

	const int32 SheetCount = RPGFXField::SheetCount;
	Batches.SetNum(SheetCount * 2);
	BatchMeshes.SetNum(SheetCount * 2);
	SheetTextures.SetNum(SheetCount);

	SpriteMaterial = Cast<UMaterialInterface>(LoadArt(TEXT("M_FX_Sprite")));
	GroundMaterial = Cast<UMaterialInterface>(LoadArt(TEXT("M_FX_Ground")));
	TelegraphMaterial = Cast<UMaterialInterface>(LoadArt(TEXT("M_FX_Telegraph")));
	bHasArt = PlaneMesh && SpriteMaterial && GroundMaterial && TelegraphMaterial;
	for (int32 Index = 0; bHasArt && Index < SheetCount; ++Index)
	{
		if (const TCHAR* SheetName = RPGFXField::SheetNames[Index])
		{
			SheetTextures[Index] = Cast<UTexture2D>(LoadArt(*FString::Printf(TEXT("Textures/T_FX_%s"), SheetName)));
			bHasArt = SheetTextures[Index] != nullptr || RPGFXField::IsOptional(static_cast<ERPGFXSheet>(Index));
		}
	}
	if (!bHasArt)
	{
		UE_LOG(LogRPG, Log, TEXT("Effect art is missing, using plain shapes. See Tools/FX/create_fx.py"));
	}
}

void ARPGFXField::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	TickLights(DeltaSeconds);
	if (bHasArt)
	{
		ReadCamera();
		TickAmbient(DeltaSeconds);
		TickBodies(DeltaSeconds);
		TickSprites(DeltaSeconds);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Sprites

int32 ARPGFXField::AcquireSlot(ERPGFXImportance Importance)
{
	if (!FreeSlots.IsEmpty())
	{
		return FreeSlots.Pop();
	}
	if (Slots.Num() < RPGFXField::MaxSprites)
	{
		return Slots.AddDefaulted();
	}

	// Full: the least important sprite that is closest to its end makes room.
	int32 Best = INDEX_NONE;
	float BestScore = -1.f;
	for (int32 Index = 0; Index < Slots.Num(); ++Index)
	{
		const FSlot& Slot = Slots[Index];
		if (Slot.Sprite.Importance > Importance || Slot.Sprite.Lifetime <= 0.f)
		{
			continue;
		}
		const float Progress = FMath::Clamp(Slot.Age / Slot.Sprite.Lifetime, 0.f, 1.f);
		const float Score = Progress + 2.f * (static_cast<int32>(ERPGFXImportance::Key) - static_cast<int32>(Slot.Sprite.Importance));
		if (Score > BestScore)
		{
			BestScore = Score;
			Best = Index;
		}
	}
	return Best;
}

FRPGFXHandle ARPGFXField::Spawn(const FRPGFXSprite& Sprite)
{
	FRPGFXHandle Handle;
	if (RPGFXField::IsOptional(Sprite.Sheet) && !HasSheet(Sprite.Sheet))
	{
		return Handle;
	}
	const int32 Index = bHasArt ? AcquireSlot(Sprite.Importance) : INDEX_NONE;
	if (Index == INDEX_NONE)
	{
		return Handle;
	}

	FSlot& Slot = Slots[Index];
	Slot.Sprite = Sprite;
	Slot.Age = -FMath::Max(0.f, Sprite.Delay);
	Slot.Serial = NextSerial++;
	Slot.bActive = true;
	Slot.Anchor = FVector::ZeroVector;
	if (const USceneComponent* Target = Sprite.Follow.Get())
	{
		Slot.Anchor = Target->GetComponentLocation();
	}

	Slot.LandTime = -1.f;
	const double Ground = Sprite.Gravity > 0.f || Sprite.bLands ? RPGTerrain::GetZ(this, FVector2D(Sprite.Location + Slot.Anchor), 0.0) : 0.0;
	if (Sprite.Gravity > 0.f)
	{
		// Rubble stops where it lands: solve z + v t - g t^2 / 2 = floor.
		const float Rise = static_cast<float>(Sprite.Velocity.Z);
		const float Height = FMath::Max(0.f, static_cast<float>(Sprite.Location.Z + Slot.Anchor.Z - Ground) - RPGFXField::FlatHeight);
		Slot.LandTime = (Rise + FMath::Sqrt(Rise * Rise + 2.f * Sprite.Gravity * Height)) / Sprite.Gravity;
	}
	else if (Sprite.bLands && Sprite.Velocity.Z < 0.0)
	{
		const double Height = FMath::Max(0.0, Sprite.Location.Z + Slot.Anchor.Z - Ground - RPGFXField::FlatHeight);
		Slot.LandTime = static_cast<float>(Height / -Sprite.Velocity.Z);
	}

	Handle.Index = Index;
	Handle.Serial = Slot.Serial;
	return Handle;
}

FRPGFXSprite* ARPGFXField::Find(const FRPGFXHandle& Handle)
{
	if (!Slots.IsValidIndex(Handle.Index))
	{
		return nullptr;
	}
	FSlot& Slot = Slots[Handle.Index];
	return Slot.bActive && Slot.Serial == Handle.Serial ? &Slot.Sprite : nullptr;
}

void ARPGFXField::Release(FRPGFXHandle& Handle, float FadeSeconds)
{
	if (FRPGFXSprite* Sprite = Find(Handle))
	{
		FSlot& Slot = Slots[Handle.Index];
		if (FadeSeconds <= 0.f || Slot.Age < 0.f)
		{
			EndSlot(Handle.Index);
		}
		else
		{
			// Everything that depends on the lifetime is frozen where it is now.
			const float Alpha = Sprite->Lifetime > 0.f ? FMath::Clamp(Slot.Age / Sprite->Lifetime, 0.f, 1.f) : 0.f;
			const float Eased = RPGFXField::Ease(*Sprite, Alpha);
			Sprite->Location += Sprite->Travel * Eased;
			Sprite->Travel = FVector::ZeroVector;
			Sprite->SizeStart = Sprite->SizeEnd = FMath::Lerp(Sprite->SizeStart, Sprite->SizeEnd, Eased);
			if (Sprite->ProgressTime <= 0.f)
			{
				Sprite->ProgressStart = Sprite->ProgressEnd = FMath::Lerp(Sprite->ProgressStart, Sprite->ProgressEnd, Alpha);
			}
			if (Sprite->FrameRate <= 0.f)
			{
				Sprite->FrameFirst = RPGFXField::GetFrame(*Sprite, Slot.Age, Alpha);
				Sprite->FrameCount = 1;
			}
			Sprite->Lifetime = Slot.Age + FadeSeconds;
			Sprite->FadeOut = FadeSeconds;
		}
	}
	Handle = FRPGFXHandle();
}

bool ARPGFXField::Extend(const FRPGFXHandle& Handle, float Seconds)
{
	FRPGFXSprite* Sprite = Find(Handle);
	if (Sprite && Sprite->Lifetime > 0.f)
	{
		Sprite->Lifetime = FMath::Max(Sprite->Lifetime, Slots[Handle.Index].Age + Seconds);
	}
	return Sprite != nullptr;
}

void ARPGFXField::EndSlot(int32 Index)
{
	Slots[Index].bActive = false;
	Slots[Index].Sprite.Follow.Reset();
	FreeSlots.Add(Index);
}

void ARPGFXField::ReadCamera()
{
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (!Player || !Player->PlayerCameraManager)
	{
		return;
	}
	ViewLocation = Player->PlayerCameraManager->GetCameraLocation();
	// Without the roll of camera shakes, so that pixels stay upright.
	FRotator View = Player->PlayerCameraManager->GetCameraRotation();
	View.Roll = 0.0;
	const FRotationMatrix Axes(View);
	TowardsCamera = -Axes.GetUnitAxis(EAxis::X);
	ScreenRight = Axes.GetUnitAxis(EAxis::Y);
	ScreenUp = Axes.GetUnitAxis(EAxis::Z);
	if (const APawn* Pawn = Player->GetPawn())
	{
		PlayerLocation = Pawn->GetActorLocation();
	}
}

void ARPGFXField::TickSprites(float DeltaSeconds)
{
	const float WantedBrightness = CVarRPGFXBrightness.GetValueOnGameThread();
	if (Brightness != WantedBrightness)
	{
		Brightness = WantedBrightness;
		for (UInstancedStaticMeshComponent* Mesh : BatchMeshes)
		{
			if (UMaterialInstanceDynamic* Material = Mesh ? Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(0)) : nullptr)
			{
				Material->SetScalarParameterValue(TEXT("Brightness"), Brightness);
			}
		}
	}

	for (int32 Index = 0; Index < Slots.Num(); ++Index)
	{
		FSlot& Slot = Slots[Index];
		if (!Slot.bActive)
		{
			continue;
		}

		FRPGFXSprite& Sprite = Slot.Sprite;
		Slot.Age += DeltaSeconds;
		if (Sprite.Lifetime > 0.f && Slot.Age >= Sprite.Lifetime)
		{
			EndSlot(Index);
			continue;
		}

		if (!Sprite.Follow.IsExplicitlyNull())
		{
			if (const USceneComponent* Target = Sprite.Follow.Get())
			{
				Slot.Anchor = Target->GetComponentLocation();
			}
			else if (Sprite.Lifetime <= 0.f)
			{
				// Nobody is left to release it.
				EndSlot(Index);
				continue;
			}
		}
		if (Slot.Age >= 0.f)
		{
			DrawSprite(Slot);
		}
	}

	for (int32 Index = 0; Index < Batches.Num(); ++Index)
	{
		FlushBatch(Index);
	}
}

void ARPGFXField::DrawSprite(const FSlot& Slot)
{
	const FRPGFXSprite& Sprite = Slot.Sprite;
	const bool bForever = Sprite.Lifetime <= 0.f;
	const float Alpha = bForever ? 0.f : FMath::Clamp(Slot.Age / Sprite.Lifetime, 0.f, 1.f);
	const float Eased = RPGFXField::Ease(Sprite, Alpha);
	const float MoveTime = Slot.LandTime >= 0.f ? FMath::Min(Slot.Age, Slot.LandTime) : Slot.Age;

	float Opacity = Sprite.Opacity;
	if (Sprite.FadeIn > 0.f)
	{
		Opacity *= FMath::Min(1.f, Slot.Age / Sprite.FadeIn);
	}
	if (Sprite.FadeOut > 0.f && !bForever)
	{
		Opacity *= FMath::Min(1.f, (Sprite.Lifetime - Slot.Age) / Sprite.FadeOut);
	}
	FVector2f Size = FMath::Lerp(Sprite.SizeStart, Sprite.SizeEnd, Eased);
	if (Opacity <= 0.005f || Size.X < 0.5f || Size.Y < 0.5f)
	{
		return;
	}

	FVector Location = Slot.Anchor + Sprite.Location + Sprite.Travel * Eased + Sprite.Velocity * MoveTime;
	Location.Z -= 0.5f * Sprite.Gravity * MoveTime * MoveTime;
	if (Sprite.SwayRate != 0.f)
	{
		// On the ground it lies still.
		const float Swing = Sprite.SwayRate * MoveTime + Sprite.SwayPhase;
		Location += Sprite.Sway * FMath::Sin(Swing) + Sprite.Orbit * FMath::Cos(Swing);
	}
	if (Sprite.bShy)
	{
		const FVector2D Away = FVector2D(Location - PlayerLocation);
		const double Distance = Away.Size();
		if (Distance < RPGFXField::ShyRadius)
		{
			const double Push = 1.0 - Distance / RPGFXField::ShyRadius;
			Location += FVector(Away / FMath::Max(1.0, Distance) * (Push * RPGFXField::ShyPush), 0.0);
			Opacity *= 1.f - 0.9f * static_cast<float>(Push);
		}
	}

	const int32 SheetIndex = static_cast<int32>(Sprite.Sheet);
	FDrawn& Drawn = Batches[SheetIndex + (Sprite.bFlat ? RPGFXField::SheetCount : 0)].Drawn.AddDefaulted_GetRef();
	const float Roll = FMath::DegreesToRadians(Sprite.Roll + Sprite.RollSpeed * MoveTime);
	const FVector2f TrueSize = Size;

	if (Sprite.bFlat)
	{
		// Pictures lie with their right side towards the right of the screen. Telegraphs run along +X.
		double Yaw = Sprite.Sheet == ERPGFXSheet::Telegraph ? 0.0 : UE_DOUBLE_HALF_PI;
		if (!Sprite.Heading.IsNearlyZero())
		{
			Yaw = FMath::Atan2(Sprite.Heading.Y, Sprite.Heading.X);
		}
		// On a slope it leans with the ground below all of it.
		const FQuat Lie = RPGTerrain::LayFlat(this, Location, FMath::RadiansToDegrees(Yaw + Roll), 0.35 * FMath::Max(Size.X, Size.Y));
		Location.Z += RPGFXField::FlatHeight;
		Drawn.Transform = FTransform(Lie, Location,
			FVector(Size.X / RPGFXField::PlaneSize, Size.Y / RPGFXField::PlaneSize, 1.0));
		// New marks lie on top of old ones.
		Drawn.Depth = Slot.Age;
	}
	else
	{
		FVector AxisX = ScreenRight;
		if (!Sprite.Heading.IsNearlyZero())
		{
			const FVector Heading = Sprite.Heading.GetSafeNormal();
			if (Sprite.bStretched)
			{
				AxisX = Heading;
			}
			else
			{
				const FVector Flattened = Heading - TowardsCamera * (Heading | TowardsCamera);
				const double Length = Flattened.Size();
				if (Length > 0.05)
				{
					AxisX = Flattened / Length;
				}
				// Things flying away from the camera look a little shorter.
				Size.X *= 0.55f + 0.45f * static_cast<float>(Length);
			}
		}
		FVector AxisY = (TowardsCamera ^ AxisX).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, -ScreenUp);
		if (Sprite.bStretched && !Sprite.Side.IsNearlyZero())
		{
			const FVector Top = (Sprite.Side - AxisX * (Sprite.Side | AxisX)).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, -AxisY);
			// A sheet that the camera sees from its edge turns towards it, or a blow straight up the screen would be invisible.
			const FVector Faced = (AxisY | Top) >= -0.05 ? AxisY : -AxisY;
			const double Open = FMath::Abs((AxisX ^ Top) | TowardsCamera);
			AxisY = -FMath::Lerp(Faced, Top, FMath::Clamp(Open / 0.45, 0.0, 1.0)).GetSafeNormal(UE_DOUBLE_SMALL_NUMBER, Faced);
		}
		if (Roll != 0.f)
		{
			const FVector Turned = AxisX * FMath::Cos(Roll) + AxisY * FMath::Sin(Roll);
			AxisY = AxisY * FMath::Cos(Roll) - AxisX * FMath::Sin(Roll);
			AxisX = Turned;
		}
		const float Mirror = Sprite.bFlipped ? -1.f : 1.f;
		Location -= AxisX * (Sprite.Pivot.X * Size.X) + AxisY * (Sprite.Pivot.Y * Size.Y * Mirror);
		Drawn.Depth = -static_cast<float>(Location | TowardsCamera);

		// Closer to the camera along the line of sight and smaller by the same amount: it looks the same, but its lower half
		// no longer sinks into the floor.
		const double HalfHeight = 0.5 * (FMath::Abs(AxisX.Z) * Size.X + FMath::Abs(AxisY.Z) * Size.Y);
		const FVector ToView = ViewLocation - Location;
		const double Distance = ToView.Size();
		double Pull = Sprite.Pull;
		// Mist may sink into the floor: brought forward it would drift in front of everyone.
		if (!Sprite.bStretched && Sprite.Sheet != ERPGFXSheet::Fog)
		{
			// With a flat view the way to clear the floor gets long, so the climb per centimetre is kept sane.
			const double Climb = FMath::Max(0.2, ToView.Z / FMath::Max(1.0, Distance));
			Pull = FMath::Max(Pull, (RPGFXField::FloorGap + RPGTerrain::GetZ(this, FVector2D(Location), 0.0) - (Location.Z - HalfHeight)) / Climb);
		}
		Pull = FMath::Min3(Pull, static_cast<double>(RPGFXField::MaxPull), Distance * 0.5);
		if (Pull > 0.0 && Distance > 1.0)
		{
			Location += ToView * (Pull / Distance);
			Size *= static_cast<float>(1.0 - Pull / Distance);
		}

		Drawn.Transform = FTransform(FRotationMatrix::MakeFromXY(AxisX, AxisY).ToQuat(), Location,
			FVector(Size.X / RPGFXField::PlaneSize, Mirror * Size.Y / RPGFXField::PlaneSize, 1.0));
	}

	const float ProgressAlpha = Sprite.ProgressTime > 0.f ? FMath::Clamp(Slot.Age / Sprite.ProgressTime, 0.f, 1.f) : Alpha;
	Drawn.Data[FXData_Frame] = static_cast<float>(RPGFXField::GetFrame(Sprite, Sprite.bLands ? MoveTime : Slot.Age, Alpha));
	Drawn.Data[FXData_RampA] = static_cast<float>(Sprite.First);
	Drawn.Data[FXData_RampB] = static_cast<float>(Sprite.Second);
	Drawn.Data[FXData_Opacity] = Opacity;
	Drawn.Data[FXData_Glow] = Sprite.Glow;
	Drawn.Data[FXData_Cover] = Sprite.Cover;
	Drawn.Data[FXData_Progress] = FMath::Lerp(Sprite.ProgressStart, Sprite.ProgressEnd, ProgressAlpha);
	Drawn.Data[FXData_SizeX] = TrueSize.X;
	Drawn.Data[FXData_SizeY] = TrueSize.Y;
	Drawn.Data[FXData_TintR] = Sprite.Tint.R;
	Drawn.Data[FXData_TintG] = Sprite.Tint.G;
	Drawn.Data[FXData_TintB] = Sprite.Tint.B;
}

UInstancedStaticMeshComponent* ARPGFXField::AddBatchMesh(int32 Index)
{
	const bool bFlat = Index >= RPGFXField::SheetCount;
	const int32 SheetIndex = Index % RPGFXField::SheetCount;
	const ERPGFXSheet Sheet = static_cast<ERPGFXSheet>(SheetIndex);

	UInstancedStaticMeshComponent* Mesh = NewObject<UInstancedStaticMeshComponent>(this);
	Mesh->SetupAttachment(RootComponent);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetStaticMesh(PlaneMesh);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->bDisableCollision = true;
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetCastShadow(false);
	Mesh->SetReceivesDecals(false);
	Mesh->SetVisibleInRayTracing(false);
	Mesh->SetAffectDynamicIndirectLighting(false);
	Mesh->SetTranslucentSortPriority(RPGFXField::GetSortPriority(Sheet, bFlat));
	Mesh->SetNumCustomDataFloats(FXData_Count);

	UMaterialInterface* Base = Sheet == ERPGFXSheet::Telegraph ? TelegraphMaterial : (bFlat ? GroundMaterial : SpriteMaterial);
	UMaterialInstanceDynamic* Material = UMaterialInstanceDynamic::Create(Base, this);
	if (SheetTextures[SheetIndex])
	{
		Material->SetTextureParameterValue(TEXT("Sheet"), SheetTextures[SheetIndex]);
		Material->SetScalarParameterValue(TEXT("Columns"), RPGFXField::GetGrid(Sheet));
		Material->SetScalarParameterValue(TEXT("Rows"), RPGFXField::GetGrid(Sheet));
	}
	Material->SetScalarParameterValue(TEXT("Brightness"), Brightness);
	Mesh->SetMaterial(0, Material);
	Mesh->RegisterComponent();
	return Mesh;
}

void ARPGFXField::FlushBatch(int32 Index)
{
	FBatch& Batch = Batches[Index];
	const int32 Count = Batch.Drawn.Num();
	if (Count == 0 && Batch.Shown == 0)
	{
		return;
	}
	if (!BatchMeshes[Index])
	{
		BatchMeshes[Index] = AddBatchMesh(Index);
	}
	UInstancedStaticMeshComponent* Mesh = BatchMeshes[Index];

	// The renderer keeps the order of translucent instances, so the farthest goes first.
	Batch.Order.SetNumUninitialized(Count);
	for (int32 Item = 0; Item < Count; ++Item)
	{
		Batch.Order[Item] = Item;
	}
	Batch.Order.Sort([&Batch](int32 A, int32 B) { return Batch.Drawn[A].Depth > Batch.Drawn[B].Depth; });

	Batch.Transforms.Reset();
	Batch.Data.Reset();
	for (const int32 Item : Batch.Order)
	{
		Batch.Transforms.Add(Batch.Drawn[Item].Transform);
		Batch.Data.Append(Batch.Drawn[Item].Data, static_cast<int32>(FXData_Count));
	}
	// What is no longer used loses its size, but stays near the others to keep the bounds small.
	const FVector Rest = Count > 0 ? Batch.Transforms[0].GetLocation() : FVector::ZeroVector;
	const FTransform Hidden(FQuat::Identity, Rest, FVector::ZeroVector);
	for (int32 Item = Count; Item < Batch.Shown; ++Item)
	{
		Batch.Transforms.Add(Hidden);
	}

	const int32 Missing = Batch.Transforms.Num() - Mesh->GetInstanceCount();
	if (Missing > 0)
	{
		TArray<FTransform> Fresh;
		Fresh.Init(Hidden, FMath::DivideAndRoundUp(Missing, 32) * 32);
		Mesh->AddInstances(Fresh, false, false, false);
	}
	// The component never leaves the origin, so world space is its own space.
	Mesh->BatchUpdateInstancesTransforms(0, Batch.Transforms, false, false, true);
	if (Count > 0)
	{
		Mesh->SetCustomData(0, Count - 1, TConstArrayView<float>(Batch.Data), false);
	}
	Batch.Shown = Count;
	Batch.Drawn.Reset();
}

// ---------------------------------------------------------------------------------------------------------------------
// Bodies

void ARPGFXField::Attach(USceneComponent* Target, ERPGFXBody Kind, const FRPGFXLook& Look, float Size, bool bSizeFromScale)
{
	if (!Target || !bHasArt)
	{
		return;
	}

	FBody& Body = Bodies.AddDefaulted_GetRef();
	Body.Target = Target;
	Body.Look = Look;
	Body.Size = Size;
	Body.bSizeFromScale = bSizeFromScale;
	Body.LastLocation = Target->GetComponentLocation();
	Body.Heading = Target->GetForwardVector();
	Body.Kind = Kind;
	if (Kind == ERPGFXBody::Auto)
	{
		switch (Look.Element)
		{
		case ERPGElement::Fire: Body.Kind = ERPGFXBody::Comet; break;
		case ERPGElement::Frost: Body.Kind = ERPGFXBody::IceShard; break;
		case ERPGElement::Lightning: Body.Kind = ERPGFXBody::Orb; break;
		case ERPGElement::Nature: Body.Kind = ERPGFXBody::Blob; break;
		case ERPGElement::Arcane: Body.Kind = ERPGFXBody::Dart; break;
		default: Body.Kind = ERPGFXBody::Skull; break;
		}
	}
}

void ARPGFXField::Detach(const USceneComponent* Target)
{
	for (int32 Index = Bodies.Num() - 1; Index >= 0; --Index)
	{
		if (Bodies[Index].Target.Get() == Target)
		{
			for (FRPGFXHandle& Handle : Bodies[Index].Sprites)
			{
				Release(Handle, 0.08f);
			}
			Bodies.RemoveAtSwap(Index);
		}
	}
}

namespace RPGFXField
{
	/** Main pieces, as opposed to what only decorates them. */
	bool IsCarrier(ERPGFXBody Kind)
	{
		return Kind != ERPGFXBody::Halo && Kind != ERPGFXBody::Rock && Kind != ERPGFXBody::GroundDisc && Kind != ERPGFXBody::Splinter;
	}
}

const FRPGFXLook* ARPGFXField::FindLook(const AActor* Host) const
{
	for (const FBody& Body : Bodies)
	{
		const USceneComponent* Target = Body.Target.Get();
		if (Target && RPGFXField::IsCarrier(Body.Kind) && Target->GetOwner() == Host)
		{
			return &Body.Look;
		}
	}
	return nullptr;
}

bool ARPGFXField::Fuse(const AActor* Host, ERPGElement Second)
{
	for (FBody& Body : Bodies)
	{
		const USceneComponent* Target = Body.Target.Get();
		if (Target && RPGFXField::IsCarrier(Body.Kind) && Target->GetOwner() == Host)
		{
			Body.Look.Second = Second;
			for (const FRPGFXHandle& Handle : Body.Sprites)
			{
				if (FRPGFXSprite* Sprite = Find(Handle))
				{
					Sprite->Second = Body.Look.Other();
				}
			}
			return true;
		}
	}
	return false;
}

void ARPGFXField::HeatRocks(const AActor* Host, const FRPGFXLook& Look)
{
	for (FBody& Body : Bodies)
	{
		const USceneComponent* Target = Body.Target.Get();
		if (Target && Body.Kind == ERPGFXBody::Rock && Target->GetOwner() == Host)
		{
			Body.Look = Look;
		}
	}
}

void ARPGFXField::TickBodies(float DeltaSeconds)
{
	for (int32 Index = Bodies.Num() - 1; Index >= 0; --Index)
	{
		FBody& Body = Bodies[Index];
		const USceneComponent* Target = Body.Target.Get();
		if (!Target || !Target->GetVisibleFlag())
		{
			for (FRPGFXHandle& Handle : Body.Sprites)
			{
				Release(Handle, 0.06f);
			}
			Body.Sprites.Reset();
			if (!Target)
			{
				Bodies.RemoveAtSwap(Index);
			}
			continue;
		}
		if (Body.Kind == ERPGFXBody::Rush)
		{
			// Has no picture of its own, only what it leaves behind.
			const double Speed = DeltaSeconds > UE_SMALL_NUMBER ? FVector::Dist2D(Target->GetComponentLocation(), Body.LastLocation) / DeltaSeconds : 0.0;
			if (Body.Age > 0.35f && Speed < 350.0)
			{
				Bodies.RemoveAtSwap(Index);
				continue;
			}
		}
		else if (Body.Sprites.IsEmpty())
		{
			Body.LastLocation = Target->GetComponentLocation();
			Body.Age = 0.f;
			Body.NextPuff = 0.f;
			BuildBody(Body);
		}
		UpdateBody(Body, DeltaSeconds);
	}
}

void ARPGFXField::BuildBody(FBody& Body)
{
	// Position, direction and size follow in UpdateBody. Pictures start at a random frame, so that a fan of shots is not a pattern.
	const auto Add = [this, &Body](ERPGFXSheet Sheet, float Glow, float Cover, int32 FrameCount, float FrameRate)
	{
		FRPGFXSprite Sprite;
		Sprite.Sheet = Sheet;
		Sprite.SetLook(Body.Look);
		Sprite.SetFrames(0, FrameCount, FrameRate);
		Sprite.FramePhase = FMath::RandHelper(16);
		Sprite.Glow = Glow;
		Sprite.Cover = Cover;
		Sprite.Lifetime = 0.f;
		Sprite.FadeIn = 0.05f;
		Sprite.Importance = ERPGFXImportance::Key;
		Body.Sprites.Add(Spawn(Sprite));
		return Find(Body.Sprites.Last());
	};
	const auto AddHalo = [&Add](float Opacity)
	{
		if (FRPGFXSprite* Halo = Add(ERPGFXSheet::Glow, 0.8f, 0.f, 1, 0.f))
		{
			Halo->Opacity = Opacity;
		}
	};

	// A torn tail behind everything that is thrown, in the second colour, and its light on the ground below.
	const auto AddTail = [&Add, &Body](float Opacity, float Glow)
	{
		if (FRPGFXSprite* Tail = Add(ERPGFXSheet::Wisp, Glow, 0.55f, 16, 26.f))
		{
			Tail->SetRamps(Body.Look.First(), Body.Look.Other());
			Tail->Opacity = Opacity;
		}
		if (FRPGFXSprite* Shine = Add(ERPGFXSheet::Glow, 0.7f, 0.f, 1, 0.f))
		{
			Shine->bFlat = true;
			Shine->Opacity = 0.34f;
		}
	};

	switch (Body.Kind)
	{
	case ERPGFXBody::Dart:
		AddHalo(0.4f);
		AddTail(0.85f, 1.5f);
		Add(ERPGFXSheet::Arcane, 1.5f, 0.8f, 16, 24.f);
		break;
	case ERPGFXBody::IceShard:
		AddHalo(0.4f);
		AddTail(0.8f, 1.3f);
		if (FRPGFXSprite* Shard = Add(ERPGFXSheet::Shard, 1.25f, 0.95f, 4, 12.f))
		{
			Shard->FrameFirst = 4 * FMath::RandHelper(3);
		}
		break;
	case ERPGFXBody::Orb:
		AddHalo(0.5f);
		AddTail(0.7f, 1.4f);
		Add(ERPGFXSheet::Orb, 1.3f, 0.8f, 16, 20.f);
		Add(ERPGFXSheet::Arcs, 1.4f, 0.3f, 16, 18.f);
		break;
	case ERPGFXBody::Blob:
		AddHalo(0.35f);
		AddTail(0.8f, 1.1f);
		Add(ERPGFXSheet::Blob, 1.f, 1.f, 16, 14.f);
		break;
	case ERPGFXBody::Skull:
	{
		// Physical shots burn blood red. Everything else burns in its own colour.
		const ERPGFXRamp Fire = Body.Look.Element == ERPGElement::Physical ? ERPGFXRamp::Blood : Body.Look.First();
		AddHalo(0.4f);
		if (FRPGFXSprite* Halo = Find(Body.Sprites[0]))
		{
			Halo->SetRamps(Fire, Fire);
		}
		if (FRPGFXSprite* Tail = Add(ERPGFXSheet::Wisp, 1.1f, 0.7f, 16, 20.f))
		{
			Tail->SetRamps(Fire, Body.Look.IsFused() ? Body.Look.Other() : Fire);
		}
		if (FRPGFXSprite* Skull = Add(ERPGFXSheet::Skull, 1.05f, 1.f, 16, 16.f))
		{
			Skull->SetRamps(ERPGFXRamp::Bone, Fire);
		}
		break;
	}
	case ERPGFXBody::Arrow:
	{
		const ERPGFXRamp Fire = Body.Look.Element == ERPGElement::Physical ? ERPGFXRamp::Blood : Body.Look.First();
		AddHalo(0.4f);
		if (FRPGFXSprite* Halo = Find(Body.Sprites[0]))
		{
			Halo->SetRamps(Fire, Fire);
		}
		if (FRPGFXSprite* Arrow = Add(ERPGFXSheet::Arrow, 1.1f, 1.f, 16, 20.f))
		{
			Arrow->SetRamps(ERPGFXRamp::Bone, Fire);
		}
		break;
	}
	case ERPGFXBody::Boulder:
		AddHalo(0.5f);
		Add(ERPGFXSheet::Comet, 1.2f, 0.6f, 16, 20.f);
		[[fallthrough]];
	case ERPGFXBody::Rock:
		if (FRPGFXSprite* Rock = Add(ERPGFXSheet::Boulder, 1.1f, 1.f, 16, 16.f))
		{
			Rock->SetRamps(Body.Look.Element == ERPGElement::Frost ? ERPGFXRamp::Ice : ERPGFXRamp::Rock, Body.Look.First());
		}
		break;
	case ERPGFXBody::Halo:
		AddHalo(0.5f);
		break;
	case ERPGFXBody::VoidHeart:
		AddHalo(0.35f);
		// Other elements gather into a sphere instead of a hole.
		if (Body.Look.Has(ERPGElement::Void))
		{
			Add(ERPGFXSheet::Void, 1.2f, 0.95f, 16, 16.f);
		}
		else
		{
			Add(ERPGFXSheet::Orb, 1.2f, 0.7f, 16, 18.f);
		}
		break;
	case ERPGFXBody::GroundDisc:
		if (FRPGFXSprite* Scar = Add(ERPGFXSheet::Aftermath, 1.4f, 0.6f, 1, 0.f))
		{
			Scar->bFlat = true;
			Scar->FrameFirst = 2;
			if (HasSheet(ERPGFXSheet::Scar) && (Body.Look.Element == ERPGElement::Void || Body.Look.Element == ERPGElement::Arcane))
			{
				Scar->Sheet = ERPGFXSheet::Scar;
				Scar->FrameFirst = Body.Look.Element == ERPGElement::Void ? 10 : 8;
				Scar->First = Scar->Second;
			}
			Scar->RollSpeed = -60.f;
			Scar->Opacity = 0.8f;
		}
		if (FRPGFXSprite* Rune = Add(ERPGFXSheet::Runes, 0.9f, 0.3f, 1, 0.f))
		{
			Rune->bFlat = true;
			Rune->FrameFirst = 2;
			Rune->Opacity = 0.7f;
			Rune->RollSpeed = -26.f;
			Rune->ProgressStart = 0.f;
			Rune->ProgressTime = 0.3f;
		}
		break;
	case ERPGFXBody::Splinter:
		if (FRPGFXSprite* Shard = Add(ERPGFXSheet::Shard, 1.3f, 0.9f, 4, 6.f))
		{
			Shard->FrameFirst = 4 * FMath::RandHelper(4);
		}
		break;
	default:
		AddHalo(0.45f);
		Add(ERPGFXSheet::Comet, 1.4f, 0.8f, 16, 22.f);
		break;
	}
}

void ARPGFXField::UpdateBody(FBody& Body, float DeltaSeconds)
{
	const USceneComponent* Target = Body.Target.Get();
	const FVector Location = Target->GetComponentLocation();
	const FVector Move = Location - Body.LastLocation;
	const double Step = Move.Size();
	Body.LastLocation = Location;
	Body.Age += DeltaSeconds;

	if (Body.Kind == ERPGFXBody::Splinter)
	{
		Body.Heading = Target->GetForwardVector();
	}
	else if (Step > 0.5)
	{
		Body.Heading = Move / Step;
	}

	const FVector Scale = Target->GetComponentScale().GetAbs() * 100.0;
	float Size = Body.Size;
	if (Body.bSizeFromScale)
	{
		Size *= static_cast<float>(Body.Kind == ERPGFXBody::Flames || Body.Kind == ERPGFXBody::Halo ? Scale.GetMin() : Scale.GetMax());
	}

	for (const FRPGFXHandle& Handle : Body.Sprites)
	{
		FRPGFXSprite* Sprite = Find(Handle);
		if (!Sprite)
		{
			continue;
		}
		Sprite->Location = Location;
		switch (Sprite->Sheet)
		{
		case ERPGFXSheet::Glow:
			if (Sprite->bFlat)
			{
				Sprite->SetSize(Size * 7.f);
				Sprite->Location.Z = 3.0;
				break;
			}
			Sprite->SetSize(Size * (Body.Kind == ERPGFXBody::Halo ? 1.6f : (Body.Kind == ERPGFXBody::Dart ? 5.f : 3.2f)) * (1.f + 0.06f * FMath::Sin(Body.Age * 23.f)));
			break;
		case ERPGFXSheet::Comet:
			Sprite->SetSize(Size * (Body.Kind == ERPGFXBody::Boulder ? 4.2f : 3.5f));
			Sprite->Heading = Body.Heading;
			Sprite->Pivot = FVector2f(0.3f, 0.f);
			break;
		case ERPGFXSheet::Arcane:
			Sprite->SetSize(Size * 6.4f);
			Sprite->Heading = Body.Heading;
			Sprite->Pivot = FVector2f(0.2f, 0.f);
			break;
		case ERPGFXSheet::Shard:
			Sprite->SetSize(Size * (Body.Kind == ERPGFXBody::Splinter ? 1.5f : 3.f));
			Sprite->Heading = Body.Heading;
			break;
		case ERPGFXSheet::Arrow:
			// As long as the shot is dangerous, whatever its width.
			Sprite->SetSize(FMath::Max(Size * 2.7f, 105.f));
			Sprite->Heading = Body.Heading;
			break;
		case ERPGFXSheet::Aftermath:
		case ERPGFXSheet::Scar:
			Sprite->SetSize(Size * 1.12f);
			break;
		case ERPGFXSheet::Orb:
			Sprite->SetSize(Size * 2.2f);
			break;
		case ERPGFXSheet::Arcs:
			Sprite->SetSize(Size * 3.f);
			break;
		case ERPGFXSheet::Blob:
			Sprite->SetSize(Size * 1.9f);
			Sprite->Roll = 8.f * FMath::Sin(Body.Age * 9.f);
			break;
		case ERPGFXSheet::Wisp:
			Sprite->SizeStart = Sprite->SizeEnd = Body.Kind == ERPGFXBody::Skull ? FVector2f(Size * 4.2f, Size * 2.3f) : FVector2f(Size * FMath::Min(6.f, 1.5f + Body.Age * 45.f), Size * 2.4f);
			Sprite->Heading = Body.Heading;
			Sprite->Pivot = FVector2f(0.42f, 0.f);
			break;
		case ERPGFXSheet::Skull:
		{
			// Faces the way it flies but never turns upside down. Turned half around and mirrored is the same as looking left.
			const bool bLeft = (Body.Heading | ScreenRight) < -0.05;
			const float Nod = -24.f * static_cast<float>(Body.Heading | ScreenUp) + 5.f * FMath::Sin(Body.Age * 11.f);
			Sprite->SetSize(Size * 2.35f);
			Sprite->bFlipped = bLeft;
			Sprite->Roll = bLeft ? 180.f - Nod : Nod;
			break;
		}
		case ERPGFXSheet::Boulder:
			Sprite->SetSize(Size * 1.45f);
			break;
		case ERPGFXSheet::Void:
			Sprite->SetSize(Size * 2.9f);
			break;
		case ERPGFXSheet::Runes:
			Sprite->SetSize(Size);
			break;
		default:
			break;
		}
		if (Sprite->bFlat)
		{
			Sprite->Location.Z = FMath::Max(0.0, Location.Z - 3.0);
		}
	}
	PuffBody(Body, Size);
}

void ARPGFXField::PuffBody(FBody& Body, float Size)
{
	if (Body.Kind == ERPGFXBody::Halo || Body.Kind == ERPGFXBody::Rock || Body.Kind == ERPGFXBody::GroundDisc || Body.Kind == ERPGFXBody::Splinter || Body.Age < Body.NextPuff)
	{
		return;
	}
	// A few times per second for each shot, whatever the frame rate. Dozens of shots can be in the air.
	Body.NextPuff = Body.Age + (Size > 60.f ? 0.022f : 0.03f);
	++Body.Puffs;
	const FVector Before = Body.Puffs > 1 ? Body.PuffLocation : Body.LastLocation;
	Body.PuffLocation = Body.LastLocation;
	const bool bMoves = FVector::DistSquared(Before, Body.LastLocation) > 64.0;
	if (bMoves && (Body.Kind == ERPGFXBody::Dart || Body.Kind == ERPGFXBody::IceShard || Body.Kind == ERPGFXBody::Orb || Body.Kind == ERPGFXBody::Blob))
	{
		// The way itself stays in the air for a moment: a thread of lightning, or a fading streak.
		const bool bBolt = Body.Look.Has(ERPGElement::Lightning);
		FRPGFXSprite Streak;
		Streak.Sheet = bBolt ? ERPGFXSheet::Bolt : ERPGFXSheet::Ember;
		Streak.SetRamps(Body.Look.First(), Body.Look.Other());
		Streak.SetFrames(bBolt ? FMath::RandRange(0, 10) : 4, bBolt ? 1 : 3);
		Streak.Location = (Before + Body.LastLocation) * 0.5;
		Streak.Heading = Body.LastLocation - Before;
		Streak.bStretched = true;
		const float Long = static_cast<float>(FVector::Dist(Before, Body.LastLocation)) * 1.25f;
		Streak.SizeStart = FVector2f(Long, Size * (bBolt ? 2.2f : 1.1f));
		Streak.SizeEnd = FVector2f(Long, Size * (bBolt ? 1.4f : 0.2f));
		Streak.Lifetime = bBolt ? 0.2f : 0.26f;
		Streak.FadeOut = Streak.Lifetime * 0.8f;
		Streak.Glow = 1.3f;
		Streak.Cover = 0.3f;
		Spawn(Streak);
	}

	FRPGFXSprite Puff;
	Puff.SetLook(Body.Look);
	Puff.Importance = ERPGFXImportance::Dust;
	Puff.Location = Body.LastLocation - Body.Heading * Size * 0.6f + FMath::VRand() * Size * 0.35f;
	Puff.Travel = -Body.Heading * Size * 0.5f + FMath::VRand() * Size * 0.7f;
	Puff.Ease = 2.f;
	Puff.Cover = 0.2f;
	Puff.Glow = 1.5f;
	Puff.Roll = FMath::FRandRange(0.f, 360.f);

	switch (Body.Kind)
	{
	case ERPGFXBody::Comet:
	case ERPGFXBody::Flames:
	case ERPGFXBody::Boulder:
		if (Body.Puffs % 4 == 0)
		{
			Puff.Sheet = ERPGFXSheet::Smoke;
			Puff.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
			Puff.SetFrames(2, 14);
			Puff.SetSize(Size * 0.9f, Size * 2.f);
			Puff.Travel += FVector(0.f, 0.f, Size * 0.8f);
			Puff.Opacity = 0.5f;
			Puff.Glow = 0.6f;
			Puff.Cover = 0.7f;
			Puff.Lifetime = FMath::FRandRange(0.45f, 0.7f);
		}
		else if (Body.Puffs % 2 == 0)
		{
			Puff.Sheet = ERPGFXSheet::Flame;
			Puff.SetFrames(FMath::RandHelper(8), 8);
			Puff.SetSize(Size * 1.5f, Size * 0.4f);
			Puff.Roll = 0.f;
			Puff.Heading = FVector::ZeroVector;
			Puff.Cover = 0.5f;
			Puff.Lifetime = FMath::FRandRange(0.2f, 0.34f);
		}
		else
		{
			Puff.Sheet = ERPGFXSheet::Ember;
			Puff.SetFrames(0, 4);
			Puff.SetSize(FMath::FRandRange(14.f, 24.f), 8.f);
			Puff.Velocity = FVector(0.f, 0.f, 60.f);
			Puff.Lifetime = FMath::FRandRange(0.35f, 0.7f);
		}
		break;

	case ERPGFXBody::Dart:
		Puff.Sheet = ERPGFXSheet::Sparkle;
		Puff.SetFrames(Body.Puffs % 3 == 0 ? 12 : 0, 4);
		Puff.SetSize(Size * FMath::FRandRange(0.9f, 1.7f));
		Puff.Roll = 0.f;
		Puff.Lifetime = FMath::FRandRange(0.25f, 0.5f);
		if (Body.Puffs % 3 == 1)
		{
			// Splinters of the gem turn over in its wake.
			Puff.Sheet = ERPGFXSheet::Facet;
			Puff.SetFrames(4 * FMath::RandHelper(4), 4, 14.f);
			Puff.SetSize(Size * 0.95f, Size * 0.35f);
			Puff.Cover = 0.8f;
			Puff.Glow = 1.2f;
		}
		break;

	case ERPGFXBody::IceShard:
		if (Body.Puffs % 3 == 0)
		{
			Puff.Sheet = ERPGFXSheet::Smoke;
			Puff.SetRamps(ERPGFXRamp::Frost, ERPGFXRamp::Frost);
			Puff.SetFrames(4, 12);
			Puff.SetSize(Size * 0.8f, Size * 1.6f);
			Puff.Opacity = 0.35f;
			Puff.Glow = 0.8f;
			Puff.Lifetime = 0.4f;
		}
		else
		{
			Puff.Sheet = ERPGFXSheet::Sparkle;
			Puff.SetFrames(Body.Puffs % 2 == 0 ? 8 : 4, 4);
			Puff.SetSize(FMath::FRandRange(18.f, 34.f));
			Puff.Roll = 0.f;
			Puff.Lifetime = FMath::FRandRange(0.3f, 0.55f);
		}
		break;

	case ERPGFXBody::Orb:
		Puff.Sheet = Body.Puffs % 3 == 0 ? ERPGFXSheet::Arcs : ERPGFXSheet::Ember;
		if (Puff.Sheet == ERPGFXSheet::Arcs)
		{
			Puff.SetFrames(FMath::RandHelper(14), 2);
			Puff.SetSize(Size * 1.7f);
			Puff.Lifetime = 0.12f;
		}
		else
		{
			Puff.SetFrames(8, 4);
			Puff.SetSize(FMath::FRandRange(14.f, 24.f));
			Puff.Lifetime = 0.3f;
		}
		break;

	case ERPGFXBody::Blob:
		Puff.Sheet = ERPGFXSheet::Ember;
		Puff.SetFrames(0, 4);
		Puff.SetSize(FMath::FRandRange(14.f, 26.f), 8.f);
		Puff.Gravity = 700.f;
		Puff.Glow = 1.f;
		Puff.Cover = 0.8f;
		Puff.Lifetime = 0.5f;
		if (Body.Puffs % 2 == 0)
		{
			// Spores hang in the air and glow.
			Puff.Sheet = ERPGFXSheet::Sparkle;
			Puff.SetFrames(12, 4);
			Puff.SetSize(FMath::FRandRange(18.f, 32.f));
			Puff.Gravity = 0.f;
			Puff.Glow = 1.5f;
			Puff.Cover = 0.1f;
			Puff.Roll = 0.f;
			Puff.Lifetime = FMath::FRandRange(0.5f, 0.9f);
		}
		break;

	case ERPGFXBody::Skull:
	case ERPGFXBody::Arrow:
	{
		const ERPGFXRamp Fire = Body.Look.Element == ERPGElement::Physical ? ERPGFXRamp::Blood : Body.Look.First();
		if (Body.Puffs % 3 != 0)
		{
			Puff.Sheet = ERPGFXSheet::Ember;
			Puff.SetRamps(Fire, Fire);
			Puff.SetFrames(0, 4);
			Puff.SetSize(FMath::FRandRange(12.f, 22.f), 8.f);
		}
		else
		{
			Puff.Sheet = ERPGFXSheet::Smoke;
			Puff.SetRamps(Fire, ERPGFXRamp::Smoke);
			Puff.SetFrames(4, 12);
			Puff.SetSize(Size * 0.7f, Size * 1.5f);
			Puff.Opacity = 0.45f;
			Puff.Glow = 0.5f;
			Puff.Cover = 0.8f;
		}
		Puff.Lifetime = FMath::FRandRange(0.3f, 0.5f);
		break;
	}

	case ERPGFXBody::Rush:
	{
		const ERPGFXRamp Fire = Body.Look.Element == ERPGElement::Physical ? ERPGFXRamp::Blood : Body.Look.First();
		const FVector Side = FVector(-Body.Heading.Y, Body.Heading.X, 0.0) * FMath::FRandRange(-0.55f, 0.55f) * Size;
		Puff.Importance = ERPGFXImportance::Normal;
		Puff.Location = RPGTerrain::Drop(this, FVector(Body.LastLocation.X, Body.LastLocation.Y, 0.0)) - Body.Heading * Size * 0.3f + Side;
		Puff.Travel = FVector(0.f, 0.f, FMath::FRandRange(20.f, 70.f)) - Body.Heading * FMath::FRandRange(20.f, 90.f);
		if (Body.Puffs % 2 == 0)
		{
			Puff.Sheet = ERPGFXSheet::Flame;
			Puff.SetRamps(Fire, Fire);
			Puff.SetFrames(FMath::RandHelper(8), 8);
			Puff.SetSize(Size * FMath::FRandRange(0.8f, 1.2f), Size * 0.3f);
			Puff.Pivot = FVector2f(0.f, 0.42f);
			Puff.Roll = 0.f;
			Puff.Glow = 1.2f;
			Puff.Cover = 0.6f;
			Puff.Lifetime = FMath::FRandRange(0.35f, 0.6f);
		}
		else
		{
			Puff.Sheet = ERPGFXSheet::Smoke;
			Puff.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
			Puff.SetFrames(1, 15);
			Puff.SetSize(Size * 0.7f, Size * 1.5f);
			Puff.Glow = 0.8f;
			Puff.Cover = 0.8f;
			Puff.Opacity = 0.6f;
			Puff.Lifetime = FMath::FRandRange(0.5f, 0.8f);
		}
		break;
	}

	case ERPGFXBody::VoidHeart:
	{
		// Motes spiral in from all sides.
		const FVector Out = FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector();
		const float Reach = Size * FMath::FRandRange(1.6f, 2.8f);
		Puff.Sheet = ERPGFXSheet::Ember;
		Puff.SetFrames(4, 1);
		Puff.Location = Body.LastLocation + Out * Reach + FVector(0.f, 0.f, FMath::FRandRange(-60.f, 60.f));
		Puff.Travel = Body.LastLocation - Puff.Location;
		Puff.Heading = Puff.Travel;
		Puff.Roll = 0.f;
		Puff.SetSize(18.f, 46.f);
		Puff.Ease = 2.4f;
		Puff.bEaseIn = true;
		Puff.FadeIn = 0.1f;
		Puff.Lifetime = FMath::FRandRange(0.4f, 0.6f);
		if (Body.Puffs % 3 == 0)
		{
			// Longer threads of light bend over the ground towards it.
			Puff.Location.Z = 14.0;
			Puff.Travel = FVector(Body.LastLocation.X, Body.LastLocation.Y, 40.0) - Puff.Location;
			Puff.Heading = Puff.Travel;
			Puff.Sheet = ERPGFXSheet::Wisp;
			Puff.SetFrames(FMath::RandHelper(8), 8);
			Puff.SizeStart = FVector2f(Size * 1.5f, Size * 0.4f);
			Puff.SizeEnd = FVector2f(Size * 0.5f, Size * 0.16f);
			Puff.Opacity = 0.7f;
			Puff.Importance = ERPGFXImportance::Normal;
		}
		break;
	}

	default:
		return;
	}
	Spawn(Puff);
}

// ---------------------------------------------------------------------------------------------------------------------
// Ambient

namespace RPGFXAmbient
{
	/** Nobody sees what is farther from the middle of the view than this. */
	constexpr double VisibleDistance = 2600.0;

	float GetMeanLife(ERPGFXAmbient Kind)
	{
		switch (Kind)
		{
		case ERPGFXAmbient::Embers: return 3.f;
		case ERPGFXAmbient::Fog: return 11.f;
		case ERPGFXAmbient::Halo: return 5.f;
		case ERPGFXAmbient::Leaves: return 10.f;
		case ERPGFXAmbient::Ash: return 9.f;
		case ERPGFXAmbient::Fireflies: return 4.5f;
		case ERPGFXAmbient::Drips: return 1.f;
		case ERPGFXAmbient::Mist: return 9.f;
		case ERPGFXAmbient::Sparks: return 1.1f;
		case ERPGFXAmbient::Moths: return 6.f;
		case ERPGFXAmbient::Rain: return 0.42f;
		case ERPGFXAmbient::Snow: return 7.f;
		default: return 7.f;
		}
	}

	/** Frames of the Nature sheet. */
	constexpr int32 LeafFrame = 0;
	constexpr int32 MothFrame = 4;
	constexpr int32 FlyingFrame = 8;
	constexpr int32 SittingFrame = 12;
	constexpr int32 DropFrame = 14;
	constexpr int32 SplashFrame = 15;

	bool NeedsNature(ERPGFXAmbient Kind)
	{
		return Kind == ERPGFXAmbient::Leaves || Kind == ERPGFXAmbient::Drips || Kind == ERPGFXAmbient::Moths || Kind == ERPGFXAmbient::Crows;
	}

	/** A crow lets nobody come closer than this. */
	constexpr double CrowPatience = 330.0;
	constexpr float CrowSize = 46.f;
}

int32 ARPGFXField::AddAmbient(const FRPGFXAmbientArea& Area)
{
	FAmbient& Ambient = Ambients.AddDefaulted_GetRef();
	Ambient.Area = Area;
	Ambient.Id = NextAmbientId++;
	if (Area.Kind == ERPGFXAmbient::Crows)
	{
		PlaceCrows(Ambient);
	}
	else if (!Area.bAroundView)
	{
		// Starts full, as if it had always been there.
		for (int32 Index = 0; Index < Area.Count; ++Index)
		{
			SpawnAmbient(Area, true);
		}
	}
	return Ambient.Id;
}

void ARPGFXField::RemoveAmbient(int32 Id)
{
	for (FAmbient& Ambient : Ambients)
	{
		if (Ambient.Id == Id)
		{
			ReleaseCrows(Ambient);
		}
	}
	Ambients.RemoveAll([Id](const FAmbient& Ambient) { return Ambient.Id == Id; });
}

bool ARPGFXField::HasAmbient(int32 Id) const
{
	return Ambients.ContainsByPredicate([Id](const FAmbient& Ambient) { return Ambient.Id == Id; });
}

void ARPGFXField::ClearAmbient()
{
	for (FAmbient& Ambient : Ambients)
	{
		ReleaseCrows(Ambient);
	}
	Ambients.Reset();
}

void ARPGFXField::TickAmbient(float DeltaSeconds)
{
	if (Ambients.IsEmpty())
	{
		return;
	}
	// Where the middle of the view meets the ground.
	FVector Focus = ViewLocation - TowardsCamera * (ViewLocation.Z / FMath::Max(0.1, TowardsCamera.Z));
	if (!RPGTerrain::Hit(this, ViewLocation, -TowardsCamera, 0.0, Focus))
	{
		Focus.Z = 0.0;
	}
	for (FAmbient& Ambient : Ambients)
	{
		if (Ambient.Area.Kind == ERPGFXAmbient::Crows)
		{
			TickCrows(Ambient, DeltaSeconds);
			continue;
		}
		FRPGFXAmbientArea Area = Ambient.Area;
		if (Area.bAroundView)
		{
			Area.Center += Focus;
			if (!Ambient.bFilled)
			{
				Ambient.bFilled = true;
				for (int32 Index = 0; Index < Area.Count; ++Index)
				{
					SpawnAmbient(Area, true);
				}
			}
		}
		const FVector2D Away = (FVector2D(Focus - Area.Center).GetAbs() - FVector2D(Area.Extent)).ComponentMax(FVector2D::ZeroVector);
		if (Away.Size() > RPGFXAmbient::VisibleDistance)
		{
			continue;
		}
		Ambient.Owed += DeltaSeconds * Area.Count / RPGFXAmbient::GetMeanLife(Area.Kind);
		for (; Ambient.Owed >= 1.f; Ambient.Owed -= 1.f)
		{
			SpawnAmbient(Area, false);
		}
	}
}

void ARPGFXField::SpawnAmbient(const FRPGFXAmbientArea& Area, bool bPartWay)
{
	if (RPGFXAmbient::NeedsNature(Area.Kind) && !SheetTextures[static_cast<int32>(ERPGFXSheet::Nature)])
	{
		return;
	}
	FRPGFXSprite Sprite;
	Sprite.Importance = ERPGFXImportance::Dust;
	Sprite.Location = Area.Center + FVector(FMath::FRandRange(-Area.Extent.X, Area.Extent.X), FMath::FRandRange(-Area.Extent.Y, Area.Extent.Y),
		FMath::FRandRange(-Area.Extent.Z, Area.Extent.Z));
	if (Area.Within.bIsValid && !Area.Within.IsInsideOrOn(FVector2D(Sprite.Location)))
	{
		return;
	}
	Sprite.Lifetime = RPGFXAmbient::GetMeanLife(Area.Kind) * FMath::FRandRange(0.7f, 1.3f);
	Sprite.SwayPhase = FMath::FRandRange(0.f, UE_TWO_PI);

	ERPGFXRamp Ramp = ERPGFXRamp::Fire;
	switch (Area.Kind)
	{
	case ERPGFXAmbient::Embers:
		Sprite.Sheet = ERPGFXSheet::Ember;
		// Burns down from a bright spark to a dim one.
		Sprite.SetFrames(4 * (FMath::RandBool() ? 0 : 2), 4);
		Sprite.SetSize(FMath::FRandRange(20.f, 38.f) * Area.Scale, 14.f * Area.Scale);
		Sprite.Velocity = Area.Wind + FVector(FMath::FRandRange(-14.f, 14.f), FMath::FRandRange(-14.f, 14.f), FMath::FRandRange(45.f, 110.f));
		Sprite.Travel = FVector(FMath::FRandRange(-40.f, 40.f), FMath::FRandRange(-60.f, 60.f), 0.f);
		Sprite.Ease = 2.f;
		Sprite.bEaseIn = true;
		Sprite.Glow = 2.f;
		Sprite.Cover = 0.2f;
		Sprite.Opacity = Area.Opacity;
		Sprite.FadeIn = 0.2f;
		Sprite.FadeOut = 0.5f;
		break;

	case ERPGFXAmbient::Fog:
	{
		Ramp = ERPGFXRamp::Smoke;
		const float Width = FMath::FRandRange(620.f, 1050.f) * Area.Scale;
		Sprite.Sheet = ERPGFXSheet::Fog;
		Sprite.SetFrames(FMath::RandHelper(4), 1);
		Sprite.SizeStart = FVector2f(Width, Width * 0.42f);
		Sprite.SizeEnd = Sprite.SizeStart * 1.25f;
		Sprite.Velocity = Area.Wind * FMath::FRandRange(0.6f, 1.4f);
		Sprite.bFlipped = FMath::RandBool();
		// Night mist: cold, and only a little brighter than the stones.
		Sprite.Tint = FLinearColor(0.6f, 0.75f, 1.25f) * Area.Tint;
		Sprite.Glow = 1.5f;
		Sprite.Cover = 0.7f;
		Sprite.Opacity = 0.5f * Area.Opacity;
		Sprite.FadeIn = Sprite.Lifetime * 0.35f;
		Sprite.FadeOut = Sprite.Lifetime * 0.35f;
		break;
	}

	case ERPGFXAmbient::Halo:
		Ramp = ERPGFXRamp::White;
		Sprite.Sheet = ERPGFXSheet::Glow;
		Sprite.SetSize(520.f * Area.Scale, 580.f * Area.Scale);
		Sprite.Glow = 0.5f;
		Sprite.Cover = 0.f;
		Sprite.Opacity = 0.34f * Area.Opacity;
		// One fades in while the other fades out.
		Sprite.FadeIn = Sprite.Lifetime * 0.5f;
		Sprite.FadeOut = Sprite.Lifetime * 0.5f;
		break;

	case ERPGFXAmbient::Leaves:
	{
		Ramp = ERPGFXRamp::Blood;
		Sprite.Sheet = ERPGFXSheet::Nature;
		Sprite.SetFrames(RPGFXAmbient::LeafFrame, 4, FMath::FRandRange(5.f, 9.f));
		Sprite.FramePhase = FMath::RandHelper(4);
		Sprite.SetSize(FMath::FRandRange(17.f, 29.f) * Area.Scale);
		const float Fall = FMath::FRandRange(38.f, 72.f);
		Sprite.Velocity = Area.Wind * FMath::FRandRange(1.2f, 3.f) - FVector(0.0, 0.0, Fall);
		Sprite.bLands = true;
		Sprite.Sway = FVector(FMath::FRandRange(-20.f, 20.f), FMath::FRandRange(30.f, 65.f), FMath::FRandRange(6.f, 14.f));
		Sprite.SwayRate = FMath::FRandRange(1.5f, 2.9f);
		Sprite.Roll = FMath::FRandRange(0.f, 360.f);
		Sprite.RollSpeed = FMath::FRandRange(-70.f, 70.f);
		Sprite.Lifetime = static_cast<float>(FMath::Max(0.0, Sprite.Location.Z)) / Fall + FMath::FRandRange(2.f, 5.f);
		// The sheet shines by itself. This is about as bright as the leaves on the trees.
		Sprite.Glow = 0.34f;
		Sprite.Cover = 1.f;
		Sprite.Opacity = Area.Opacity;
		Sprite.FadeIn = 0.5f;
		Sprite.FadeOut = 1.2f;
		break;
	}

	case ERPGFXAmbient::Ash:
	{
		const bool bGlows = FMath::FRand() < 0.16f;
		Ramp = bGlows ? ERPGFXRamp::Fire : ERPGFXRamp::White;
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(FMath::RandBool() ? 2 : 10, 1);
		Sprite.SetSize(FMath::FRandRange(8.f, 15.f) * Area.Scale);
		Sprite.Velocity = Area.Wind * FMath::FRandRange(0.8f, 2.f) - FVector(0.0, 0.0, FMath::FRandRange(16.f, 34.f));
		Sprite.bLands = true;
		Sprite.Sway = FVector(FMath::FRandRange(-14.f, 14.f), FMath::FRandRange(14.f, 34.f), 5.f);
		Sprite.SwayRate = FMath::FRandRange(0.8f, 1.8f);
		Sprite.Glow = bGlows ? 1.8f : 0.3f;
		Sprite.Cover = bGlows ? 0.1f : 0.8f;
		Sprite.Opacity = 0.85f * Area.Opacity;
		Sprite.FadeIn = 1.f;
		Sprite.FadeOut = 1.5f;
		break;
	}

	case ERPGFXAmbient::Rain:
		// The mote fills only a small part of its frame
		Ramp = ERPGFXRamp::White;
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(2, 1);
		Sprite.SizeStart = Sprite.SizeEnd = FVector2f(FMath::FRandRange(150.f, 240.f), 15.f) * Area.Scale;
		Sprite.Velocity = Area.Wind * 4.0 - FVector(0.0, 0.0, FMath::FRandRange(1500.f, 1900.f));
		Sprite.Heading = Sprite.Velocity;
		Sprite.bStretched = true;
		Sprite.Glow = 0.6f;
		Sprite.Cover = 0.3f;
		Sprite.Opacity = 0.5f * Area.Opacity;
		Sprite.FadeIn = 0.05f;
		Sprite.FadeOut = 0.08f;
		break;

	case ERPGFXAmbient::Snow:
		Ramp = ERPGFXRamp::White;
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(FMath::RandBool() ? 2 : 10, 1);
		Sprite.SetSize(FMath::FRandRange(20.f, 38.f) * Area.Scale);
		Sprite.Velocity = Area.Wind * FMath::FRandRange(0.9f, 2.2f) - FVector(0.0, 0.0, FMath::FRandRange(55.f, 95.f));
		Sprite.bLands = true;
		Sprite.Sway = FVector(FMath::FRandRange(-18.f, 18.f), FMath::FRandRange(-22.f, 22.f), 0.f);
		Sprite.SwayRate = FMath::FRandRange(0.6f, 1.5f);
		Sprite.Glow = 0.5f;
		Sprite.Cover = 0.6f;
		Sprite.Opacity = 0.8f * Area.Opacity;
		Sprite.FadeIn = 0.8f;
		Sprite.FadeOut = 1.2f;
		break;

	case ERPGFXAmbient::Fireflies:
	{
		Ramp = ERPGFXRamp::Nature;
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(2, 1);
		Sprite.SetSize(FMath::FRandRange(12.f, 18.f) * Area.Scale);
		Sprite.Velocity = Area.Wind * 0.3f + FMath::VRand() * 14.f;
		Sprite.Sway = FVector(FMath::FRandRange(20.f, 55.f), FMath::FRandRange(25.f, 70.f), 8.f);
		Sprite.Orbit = FVector(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-20.f, 20.f), FMath::FRandRange(8.f, 24.f));
		Sprite.SwayRate = FMath::FRandRange(0.6f, 1.5f) * (FMath::RandBool() ? 1.f : -1.f);
		Sprite.Glow = 2.6f;
		Sprite.Cover = 0.f;
		Sprite.Opacity = Area.Opacity;
		// Comes and goes, and is never on for long
		Sprite.FadeIn = Sprite.Lifetime * 0.4f;
		Sprite.FadeOut = Sprite.Lifetime * 0.45f;
		if (bPartWay)
		{
			// The first ones start at different ages, and their shine would not.
			break;
		}
		FRPGFXSprite Shine = Sprite;
		Shine.Sheet = ERPGFXSheet::Glow;
		Shine.SetFrames(0, 1);
		Shine.SetSize(95.f * Area.Scale);
		Shine.Glow = 0.5f;
		Shine.Opacity = 0.3f * Area.Opacity;
		Shine.First = Shine.Second = Area.bOwnRamp ? Area.Ramp : Ramp;
		Shine.Tint = Area.Tint;
		Spawn(Shine);
		break;
	}

	case ERPGFXAmbient::Drips:
		SpawnDrip(Sprite, Area);
		return;

	case ERPGFXAmbient::Mist:
	{
		Ramp = ERPGFXRamp::Smoke;
		const float Width = FMath::FRandRange(260.f, 480.f) * Area.Scale;
		Sprite.Sheet = ERPGFXSheet::Fog;
		Sprite.SetFrames(FMath::RandHelper(4), 1);
		Sprite.SizeStart = FVector2f(Width, Width * 0.36f);
		Sprite.SizeEnd = Sprite.SizeStart * 1.3f;
		Sprite.Velocity = Area.Wind * FMath::FRandRange(0.7f, 1.7f);
		Sprite.bFlipped = FMath::RandBool();
		Sprite.bShy = true;
		Sprite.Glow = 1.35f;
		Sprite.Cover = 0.6f;
		Sprite.Opacity = 0.34f * Area.Opacity;
		Sprite.FadeIn = Sprite.Lifetime * 0.35f;
		Sprite.FadeOut = Sprite.Lifetime * 0.35f;
		break;
	}

	case ERPGFXAmbient::Sparks:
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(0, 4);
		Sprite.SetSize(FMath::FRandRange(9.f, 15.f) * Area.Scale, 6.f * Area.Scale);
		Sprite.Velocity = FVector(FMath::FRandRange(-45.f, 15.f), FMath::FRandRange(-38.f, 38.f), FMath::FRandRange(10.f, 80.f));
		Sprite.Gravity = 190.f;
		Sprite.Glow = 2.6f;
		Sprite.Cover = 0.f;
		Sprite.Opacity = Area.Opacity;
		Sprite.FadeOut = 0.3f;
		break;

	case ERPGFXAmbient::Moths:
		Ramp = ERPGFXRamp::Bone;
		Sprite.Sheet = ERPGFXSheet::Nature;
		Sprite.SetFrames(RPGFXAmbient::MothFrame, 4, FMath::FRandRange(13.f, 19.f));
		Sprite.FramePhase = FMath::RandHelper(4);
		Sprite.SetSize(FMath::FRandRange(13.f, 19.f) * Area.Scale);
		Sprite.Sway = FVector(0.f, FMath::FRandRange(22.f, 62.f), FMath::FRandRange(-14.f, 14.f));
		Sprite.Orbit = FVector(FMath::FRandRange(16.f, 44.f), 0.f, FMath::FRandRange(6.f, 20.f));
		Sprite.SwayRate = FMath::FRandRange(1.9f, 3.8f) * (FMath::RandBool() ? 1.f : -1.f);
		Sprite.Glow = 0.8f;
		Sprite.Cover = 1.f;
		Sprite.Opacity = Area.Opacity;
		Sprite.FadeIn = 0.7f;
		Sprite.FadeOut = 0.7f;
		break;

	default:
		Ramp = ERPGFXRamp::Gold;
		Sprite.Sheet = ERPGFXSheet::Ember;
		Sprite.SetFrames(FMath::RandBool() ? 2 : 10, 1);
		Sprite.SetSize(FMath::FRandRange(13.f, 21.f) * Area.Scale);
		Sprite.Velocity = Area.Wind * 0.5f + FMath::VRand() * 9.f;
		Sprite.Travel = FMath::VRand() * 35.f;
		Sprite.Glow = 1.2f;
		Sprite.Cover = 0.1f;
		Sprite.Opacity = 0.8f * Area.Opacity;
		Sprite.FadeIn = 1.6f;
		Sprite.FadeOut = 1.6f;
		break;
	}

	if (Area.bOwnRamp)
	{
		Ramp = Area.Ramp;
	}
	Sprite.First = Sprite.Second = Ramp;
	if (Area.Kind == ERPGFXAmbient::Mist)
	{
		Sprite.Tint = FLinearColor(0.6f, 0.75f, 1.25f) * Area.Tint;
	}
	else if (Area.Kind != ERPGFXAmbient::Fog)
	{
		Sprite.Tint = Area.Tint;
	}

	const FRPGFXHandle Handle = Spawn(Sprite);
	if (bPartWay && Find(Handle))
	{
		Slots[Handle.Index].Age = FMath::FRandRange(0.f, Sprite.Lifetime * 0.9f);
	}
}

void ARPGFXField::SpawnDrip(const FRPGFXSprite& Base, const FRPGFXAmbientArea& Area)
{
	constexpr float Gravity = 900.f;
	FRPGFXSprite Drop = Base;
	Drop.First = Drop.Second = Area.bOwnRamp ? Area.Ramp : ERPGFXRamp::Frost;
	Drop.Tint = Area.Tint;
	Drop.Sheet = ERPGFXSheet::Nature;
	Drop.SetFrames(RPGFXAmbient::DropFrame, 1);
	Drop.SetSize(26.f * Area.Scale);
	Drop.Gravity = Gravity;
	Drop.Lifetime = FMath::Sqrt(2.f * FMath::Max(1.f, static_cast<float>(Base.Location.Z)) / Gravity);
	Drop.Glow = 0.55f;
	Drop.Cover = 0.7f;
	Drop.Opacity = 0.8f * Area.Opacity;
	Drop.FadeIn = 0.12f;
	Spawn(Drop);

	FRPGFXSprite Splash = Drop;
	Splash.Location.Z = 1.0;
	Splash.Gravity = 0.f;
	Splash.Delay = Drop.Lifetime;
	Splash.FadeIn = 0.f;
	Splash.SetFrames(RPGFXAmbient::SplashFrame, 1);
	Splash.SetSize(12.f * Area.Scale, 30.f * Area.Scale);
	Splash.Pivot = FVector2f(0.f, 0.4f);
	Splash.Lifetime = 0.18f;
	Splash.FadeOut = 0.08f;
	Spawn(Splash);

	FRPGFXSprite Ring = Splash;
	Ring.Sheet = ERPGFXSheet::Ring;
	Ring.SetFrames(0, 16);
	Ring.bFlat = true;
	Ring.Pivot = FVector2f::ZeroVector;
	Ring.SetSize(8.f * Area.Scale, 54.f * Area.Scale);
	Ring.Lifetime = 0.55f;
	Ring.FadeOut = 0.4f;
	Ring.Opacity = 0.45f * Area.Opacity;
	Spawn(Ring);
}

// Crows

void ARPGFXField::PlaceCrows(FAmbient& Ambient)
{
	if (!bHasArt || !SheetTextures[static_cast<int32>(ERPGFXSheet::Nature)])
	{
		return;
	}
	const FRPGFXAmbientArea& Area = Ambient.Area;
	for (int32 Index = 0; Index < Area.Count; ++Index)
	{
		FRPGFXSprite Sprite;
		Sprite.Sheet = ERPGFXSheet::Nature;
		Sprite.SetFrames(RPGFXAmbient::SittingFrame + FMath::RandHelper(2), 1);
		Sprite.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
		Sprite.Tint = Area.Tint;
		Sprite.Location = Area.Center + FVector(FMath::FRandRange(-Area.Extent.X, Area.Extent.X), FMath::FRandRange(-Area.Extent.Y, Area.Extent.Y), 0.0);
		Sprite.SetSize(RPGFXAmbient::CrowSize * Area.Scale * FMath::FRandRange(0.88f, 1.08f));
		// Its feet are near the lower edge of the picture.
		Sprite.Pivot = FVector2f(0.f, 0.41f);
		if (FMath::RandBool())
		{
			// Upside down and mirrored: it looks to the left.
			Sprite.Roll = 180.f;
			Sprite.bFlipped = true;
		}
		Sprite.Lifetime = 0.f;
		Sprite.Glow = 0.75f;
		Sprite.Cover = 1.f;
		Sprite.Opacity = Area.Opacity;
		FCrow& Crow = Ambient.Crows.AddDefaulted_GetRef();
		Crow.Place = Sprite.Location;
		Crow.Sprite = Spawn(Sprite);
	}
}

void ARPGFXField::TickCrows(FAmbient& Ambient, float DeltaSeconds)
{
	for (int32 Index = Ambient.Crows.Num() - 1; Index >= 0; --Index)
	{
		FCrow& Crow = Ambient.Crows[Index];
		if (Crow.FlyIn < 0.f)
		{
			if (FVector2D(Crow.Place - PlayerLocation).SizeSquared() < FMath::Square(RPGFXAmbient::CrowPatience))
			{
				Crow.FlyIn = FMath::FRandRange(0.f, 0.3f);
			}
			else if (FMath::FRand() < DeltaSeconds * 0.9f)
			{
				// Pecks, or looks up again.
				if (FRPGFXSprite* Sprite = Find(Crow.Sprite))
				{
					Sprite->FrameFirst = RPGFXAmbient::SittingFrame + FMath::RandHelper(2);
				}
			}
			continue;
		}
		Crow.FlyIn -= DeltaSeconds;
		if (Crow.FlyIn < 0.f)
		{
			Release(Crow.Sprite);
			FlyUp(Crow);
			Ambient.Crows.RemoveAtSwap(Index);
		}
	}
}

void ARPGFXField::FlyUp(const FCrow& Crow)
{
	const float Side = Crow.Place.Y >= PlayerLocation.Y ? 1.f : -1.f;
	FRPGFXSprite Bird;
	Bird.Sheet = ERPGFXSheet::Nature;
	Bird.SetFrames(RPGFXAmbient::FlyingFrame, 4, FMath::FRandRange(10.f, 13.f));
	Bird.FramePhase = FMath::RandHelper(4);
	Bird.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
	Bird.Location = Crow.Place + FVector(0.0, 0.0, 24.0);
	Bird.SetSize(RPGFXAmbient::CrowSize * 1.2f, RPGFXAmbient::CrowSize * 1.5f);
	Bird.Velocity = FVector(FMath::FRandRange(20.f, 190.f), Side * FMath::FRandRange(210.f, 380.f), FMath::FRandRange(150.f, 270.f));
	Bird.Sway = FVector(0.f, 0.f, 9.f);
	Bird.SwayRate = 9.f;
	if (Side < 0.f)
	{
		Bird.Roll = 180.f;
		Bird.bFlipped = true;
	}
	Bird.Lifetime = FMath::FRandRange(2.8f, 3.8f);
	Bird.FadeOut = 0.6f;
	Bird.Glow = 0.75f;
	Bird.Cover = 1.f;
	Spawn(Bird);

	// A feather stays behind.
	FRPGFXSprite Feather;
	Feather.Importance = ERPGFXImportance::Dust;
	Feather.Sheet = ERPGFXSheet::Nature;
	Feather.SetFrames(RPGFXAmbient::LeafFrame, 4, 6.f);
	Feather.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
	Feather.Location = Crow.Place + FVector(0.0, 0.0, 70.0);
	Feather.SetSize(17.f);
	Feather.Velocity = FVector(0.f, Side * 20.f, -32.f);
	Feather.bLands = true;
	Feather.Sway = FVector(0.f, 24.f, 5.f);
	Feather.SwayRate = 2.6f;
	Feather.Lifetime = static_cast<float>(FMath::Max(0.0, Feather.Location.Z)) / 32.f + 2.f;
	Feather.FadeOut = 1.f;
	Feather.Glow = 0.6f;
	Feather.Cover = 1.f;
	Spawn(Feather);
}

void ARPGFXField::ReleaseCrows(FAmbient& Ambient)
{
	for (FCrow& Crow : Ambient.Crows)
	{
		Release(Crow.Sprite);
	}
	Ambient.Crows.Reset();
}

void ARPGFXField::Startle(const FBox2D& Where)
{
	for (FAmbient& Ambient : Ambients)
	{
		for (FCrow& Crow : Ambient.Crows)
		{
			if (Crow.FlyIn < 0.f && Where.IsInsideOrOn(FVector2D(Crow.Place)))
			{
				Crow.FlyIn = FMath::FRandRange(0.f, 0.6f);
			}
		}
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Camera shake

void ARPGFXField::Shake(float Scale)
{
	// The player's setting, registered by Graphics. By name, for the same reason as the shake itself.
	static const IConsoleVariable* const Strength = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.ScreenShake"));
	Scale *= Strength ? Strength->GetFloat() : 1.f;
	if (Scale <= 0.f)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	if (Now < NextShakeTime && Scale <= LastShakeScale * 1.2f)
	{
		return;
	}
	NextShakeTime = Now + 0.12;
	LastShakeScale = Scale;

	// By name, because this folder does not include the feature folders.
	static const FSoftClassPath ShakePath(FString(TEXT("/Script/RPG.RPGSpellCameraShake")));
	UClass* ShakeClass = ShakePath.TryLoadClass<UCameraShakeBase>();
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && ShakeClass)
	{
		Player->ClientStartCameraShake(ShakeClass, Scale);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Lights

int32 ARPGFXField::AcquireLight(bool bForAttachment)
{
	int32 Attached = 0;
	int32 Free = INDEX_NONE;
	int32 OldestFlash = INDEX_NONE;
	float OldestProgress = -1.f;
	for (int32 Index = 0; Index < LightSlots.Num(); ++Index)
	{
		const FLight& Slot = LightSlots[Index];
		if (!Slot.bActive)
		{
			Free = Index;
		}
		else if (Slot.bAttached)
		{
			++Attached;
		}
		else if (Slot.Age / Slot.Lifetime > OldestProgress)
		{
			OldestProgress = Slot.Age / Slot.Lifetime;
			OldestFlash = Index;
		}
	}

	if (bForAttachment && Attached >= RPGFXField::MaxAttachedLights)
	{
		return INDEX_NONE;
	}
	if (Free != INDEX_NONE)
	{
		return Free;
	}
	if (LightSlots.Num() < RPGFXField::MaxLights)
	{
		UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetCastShadows(false);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetSourceRadius(20.f);
		Light->SetVisibility(false);
		Light->SetupAttachment(RootComponent);
		Light->RegisterComponent();
		Lights.Add(Light);
		return LightSlots.AddDefaulted();
	}
	return OldestFlash;
}

void ARPGFXField::StartLight(int32 Index, const FVector& Location, const FLinearColor& Color, float Candelas, float Radius)
{
	// Light colours are clamped to 1. Brightness comes from the intensity only.
	const float Peak = FMath::Max(0.001f, FMath::Max3(Color.R, Color.G, Color.B));
	UPointLightComponent* Light = Lights[Index];
	Light->SetWorldLocation(Location);
	Light->SetLightColor(FLinearColor(Color.R / Peak, Color.G / Peak, Color.B / Peak));
	Light->SetAttenuationRadius(Radius);
	// Trees, ruins and bodies throw moving shadows in the light of a blast. It hangs a little above the ground, or it would only see feet.
	constexpr float CastsFrom = 55.f;
	Light->SetCastShadows(Candelas >= CastsFrom);
	Light->SetVolumetricScatteringIntensity(2.5f);
	Light->SetIntensity(Candelas * RPGFXField::LightScale);
	Light->SetVisibility(true);

	FLight& Slot = LightSlots[Index];
	Slot.Candelas = Candelas * RPGFXField::LightScale;
	Slot.Age = 0.f;
	Slot.bActive = true;
}

void ARPGFXField::FlashLight(const FVector& Location, const FLinearColor& Color, float Candelas, float Radius, float Lifetime)
{
	const int32 Index = AcquireLight(false);
	if (Index != INDEX_NONE)
	{
		StartLight(Index, Location, Color, Candelas, Radius);
		LightSlots[Index].Lifetime = FMath::Max(0.02f, Lifetime);
		LightSlots[Index].bAttached = false;
		LightSlots[Index].Target.Reset();
	}
}

void ARPGFXField::AttachLight(const USceneComponent* Target, const FLinearColor& Color, float Candelas, float Radius)
{
	const int32 Index = Target ? AcquireLight(true) : INDEX_NONE;
	if (Index != INDEX_NONE)
	{
		StartLight(Index, Target->GetComponentLocation(), Color, Candelas, Radius);
		LightSlots[Index].Lifetime = 1.f;
		LightSlots[Index].bAttached = true;
		LightSlots[Index].Target = Target;
	}
}

void ARPGFXField::ReleaseLight(const USceneComponent* Target)
{
	for (FLight& Slot : LightSlots)
	{
		if (Slot.bActive && Slot.bAttached && Slot.Target.Get() == Target)
		{
			// The next tick switches it off.
			Slot.Target.Reset();
		}
	}
}

void ARPGFXField::TickLights(float DeltaSeconds)
{
	for (int32 Index = 0; Index < LightSlots.Num(); ++Index)
	{
		FLight& Slot = LightSlots[Index];
		if (!Slot.bActive)
		{
			continue;
		}
		Slot.Age += DeltaSeconds;

		UPointLightComponent* Light = Lights[Index];
		if (Slot.bAttached)
		{
			if (const USceneComponent* Target = Slot.Target.Get())
			{
				Light->SetWorldLocation(Target->GetComponentLocation());
				Light->SetIntensity(Slot.Candelas * (0.85f + 0.3f * FMath::PerlinNoise1D(Slot.Age * 14.f + Index * 11.3f)));
				continue;
			}
		}
		else if (Slot.Age < Slot.Lifetime)
		{
			Light->SetIntensity(Slot.Candelas * FMath::Square(1.f - Slot.Age / Slot.Lifetime));
			continue;
		}
		Slot.bActive = false;
		Light->SetVisibility(false);
	}
}
