#include "Forge/RPGForgeScene.h"

#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Forge/RPGForge.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Loot/RPGInventoryComponent.h"
#include "Materials/MaterialInterface.h"
#include "RPG.h"

namespace RPGForgeView
{
	/** Out of sight of everything. */
	const FVector Smithy(0.0, 0.0, 90000.0);
	constexpr float AnvilSize = 1.02f;
	constexpr double AnvilTop = 74.0 * AnvilSize;
	/** The weapon floats a little above the anvil and is struck down onto it. */
	constexpr double Lift = 36.0;
	/** How long every weapon is made, in cm, and how much of the height of the room it may take. */
	constexpr float Length = 150.f;
	constexpr float Broadest = 62.f;
	/** Share of the width of the screen that is taken up by it. */
	constexpr float Across = 0.53f;
	constexpr float Pitch = -24.f;
	/** From the ground up to the camera: how the flat side of the weapon leans towards the eye. */
	constexpr float Lean = 42.f;
	constexpr float StrikeSeconds = 0.5f;
	constexpr float DarkSeconds = 0.13f;
	constexpr float LightSeconds = 0.28f;
	constexpr double PauseSeconds = 1.6;
	constexpr double TryReach = 1500.0;

	TAutoConsoleVariable<float> CVarExposure(TEXT("rpg.Forge.Exposure"), -3.5f, TEXT("Brightness of the smithy, in stops"));

	/** The smithy is lit by nothing but its own lamps. */
	void SetChannels(UPrimitiveComponent& Body) { Body.SetLightingChannels(false, false, true); }

	/** T tries the weapon. Everything else goes on to the game. */
	class FForgeInput : public IInputProcessor
	{
	public:
		explicit FForgeInput(URPGForgeViewComponent& InView) : View(&InView) {}
		virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}
		virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
		{
			URPGForgeViewComponent* Target = View.Get();
			if (Target && SlateApp.IsActive() && InKeyEvent.GetKey() == EKeys::T && !InKeyEvent.IsRepeat() && Target->IsForgeOpen())
			{
				Target->TryIt();
				return true;
			}
			return false;
		}
		virtual const TCHAR* GetDebugName() const override { return TEXT("RPGForge"); }

	private:
		TWeakObjectPtr<URPGForgeViewComponent> View;
	};
}

// --- The smithy ------------------------------------------------------------------------------------------------------

ARPGForgeScene::ARPGForgeScene()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bTickEvenWhenPaused = true;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

void ARPGForgeScene::AddProp(const TCHAR* Path, const FVector& Foot, float Yaw, float Height)
{
	UStaticMeshComponent* Mesh = RPGForgeModel::AddMesh(*this, *RootComponent, Path, Foot, FRotator(0.f, Yaw, 0.f));
	if (!Mesh)
	{
		UE_LOG(LogRPG, Warning, TEXT("Forge: no model %s"), Path);
		return;
	}
	// Wherever its origin is, it stands on its foot and is as high as it is asked to be.
	const FBox Box = Mesh->GetStaticMesh()->GetBoundingBox();
	const double Scale = Height / FMath::Max(1.0, Box.GetSize().Z);
	Mesh->SetRelativeScale3D(FVector(Scale));
	const FVector Off = FRotator(0.f, Yaw, 0.f).RotateVector(FVector(Box.GetCenter().X, Box.GetCenter().Y, Box.Min.Z) * Scale);
	Mesh->SetRelativeLocation(Foot - Off);
}

UPointLightComponent* ARPGForgeScene::AddLight(const FVector& Place, const FLinearColor& Color, float Candelas, float Radius, bool bShadows)
{
	UPointLightComponent* Light = NewObject<UPointLightComponent>(this);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetupAttachment(RootComponent);
	Light->SetRelativeLocation(Place);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(Candelas);
	Light->SetLightColor(Color);
	Light->SetAttenuationRadius(Radius);
	Light->SetCastShadows(bShadows);
	Light->SetVolumetricScatteringIntensity(0.f);
	Light->SetLightingChannels(false, false, true);
	Light->RegisterComponent();
	return Light;
}

void ARPGForgeScene::BeginPlay()
{
	Super::BeginPlay();
	using namespace RPGForgeView;

	const auto MakePivot = [this]()
	{
		USceneComponent* Pivot = NewObject<USceneComponent>(this);
		Pivot->SetMobility(EComponentMobility::Movable);
		Pivot->SetupAttachment(RootComponent);
		Pivot->RegisterComponent();
		return Pivot;
	};
	Workpiece = MakePivot();
	Other = MakePivot();
	Shield = MakePivot();
	if (UStaticMeshComponent* Anvil = RPGForgeModel::AddMesh(*this, *RootComponent, TEXT("/Game/Weapons/SM_Forge_Anvil"), FVector(14.0, 0.0, 0.0), FRotator::ZeroRotator))
	{
		Anvil->SetRelativeScale3D(FVector(AnvilSize));
	}
	Hammer = RPGForgeModel::AddMesh(*this, *RootComponent, TEXT("/Game/Weapons/SM_Forge_Hammer"), FVector::ZeroVector, FRotator::ZeroRotator);

	// The eye looks along X, and Y goes to the right.
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_Pier1"), FVector(430.0, -430.0, -20.0), 20.f, 620.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_Pier2"), FVector(520.0, -60.0, -20.0), -10.f, 660.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_Pier5"), FVector(430.0, 320.0, -20.0), 35.f, 620.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_Brazier"), FVector(190.0, -235.0, 0.0), 0.f, 150.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_CandleBank1"), FVector(215.0, 190.0, 0.0), 200.f, 120.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_CandleFloor1"), FVector(60.0, 130.0, 0.0), 0.f, 34.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_CandleFloor3"), FVector(70.0, -135.0, 0.0), 70.f, 30.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_SkullHeap1"), FVector(110.0, -60.0, 0.0), 160.f, 46.f);
	AddProp(TEXT("/Game/Environment/BloodAltar/SM_BloodAltar_Hooks1"), FVector(260.0, 40.0, 190.0), 0.f, 200.f);
	AddProp(TEXT("/Game/Environment/Courtyard/SM_Courtyard_Barrel"), FVector(170.0, 90.0, 0.0), 40.f, 92.f);
	AddProp(TEXT("/Game/Environment/Courtyard/SM_Courtyard_Wheel"), FVector(330.0, 190.0, 30.0), 80.f, 190.f);
	const auto AddPlane = [this](const TCHAR* Material, const FVector& Location, const FRotator& Rotation, const FVector& Scale)
	{
		if (UStaticMeshComponent* Plane = RPGForgeModel::AddMesh(*this, *RootComponent, TEXT("/Engine/BasicShapes/Cube"), Location, Rotation))
		{
			Plane->SetRelativeScale3D(Scale);
			if (UMaterialInterface* Paint = LoadObject<UMaterialInterface>(nullptr, Material))
			{
				Plane->SetMaterial(0, Paint);
			}
		}
	};
	AddPlane(TEXT("/Game/Environment/Courtyard/Materials/MI_floor_flagstone.MI_floor_flagstone"), FVector(200.0, 0.0, -10.0), FRotator::ZeroRotator, FVector(14.0, 18.0, 0.2));
	AddPlane(TEXT("/Game/Environment/Courtyard/Materials/MI_wall_brick.MI_wall_brick"), FVector(640.0, 0.0, 400.0), FRotator::ZeroRotator, FVector(0.3, 24.0, 10.0));

	// A cold lamp from the side of the window, the coals from behind, and a red edge.
	AddLight(FVector(-120.0, 70.0, 300.0), FLinearColor(1.f, 0.88f, 0.74f), 205.f, 620.f, true);
	AddLight(FVector(-60.0, -190.0, 250.0), FLinearColor(0.45f, 0.58f, 1.f), 130.f, 520.f, false);
	Fire = AddLight(FVector(170.0, -215.0, 170.0), FLinearColor(1.f, 0.40f, 0.10f), 260.f, 760.f, false);
	AddLight(FVector(200.0, 175.0, 150.0), FLinearColor(1.f, 0.62f, 0.28f), 90.f, 420.f, false);
	AddLight(FVector(330.0, 30.0, 320.0), FLinearColor(0.35f, 0.20f, 0.75f), 180.f, 700.f, false);
	HeartLight = AddLight(FVector::ZeroVector, FLinearColor::White, 0.f, 190.f, false);
	HotLight = AddLight(FVector::ZeroVector, FLinearColor(1.f, 0.75f, 0.35f), 0.f, 90.f, false);
	Lighten(*RootComponent);
}

void ARPGForgeScene::Lighten(USceneComponent& Parent) const
{
	TArray<USceneComponent*> Parts;
	Parent.GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts)
	{
		if (UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Part))
		{
			RPGForgeView::SetChannels(*Body);
		}
	}
}

void ARPGForgeScene::Show(const FRPGItemRow& Weapon, const FRPGItemRow* Second)
{
	using namespace RPGForgeView;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data || !Workpiece)
	{
		return;
	}
	const auto Clear = [](USceneComponent& Parent)
	{
		TArray<USceneComponent*> Old;
		Parent.GetChildrenComponents(true, Old);
		for (USceneComponent* Part : Old)
		{
			Part->DestroyComponent();
		}
	};
	// The long ones are made smaller and the short ones larger.
	const auto Fit = [](const FBox& Box)
	{
		const FVector Extent = Box.IsValid ? Box.GetSize() : FVector(100.0);
		return static_cast<float>(FMath::Min(Length / FMath::Max(1.0, Extent.X), Broadest / FMath::Max(1.0, Extent.Y)));
	};
	if (const FString Wanted = RPGForgeModel::GetLook(Weapon); Wanted != Shown)
	{
		Shown = Wanted;
		Clear(*Workpiece);
		Workpiece->SetWorldTransform(FTransform::Identity);
		Places = RPGForgeModel::BuildMain(*this, *Workpiece, *Data, Weapon);
		Size = Fit(Places.Box);
		Middle = Places.Box.IsValid ? Places.Box.GetCenter() : FVector::ZeroVector;
		Lighten(*Workpiece);
		Clear(*Shield);
		if (Weapon.Wand.Family == ERPGWeaponFamily::SwordShield)
		{
			Shield->SetWorldTransform(FTransform::Identity);
			RPGForgeModel::BuildOff(*this, *Shield, *Data, Weapon);
			Lighten(*Shield);
		}
		const FRPGTrophyRow* Heart = RPGForge::FindHeart(*Data, Weapon.Wand);
		HeartLight->SetLightColor(Heart ? Heart->Color : FLinearColor::White);
		HeartLight->SetIntensity(Heart ? 16.f : 0.f);
	}
	if (const FString Wanted = Second ? RPGForgeModel::GetLook(*Second) : FString(); Wanted != ShownOther)
	{
		ShownOther = Wanted;
		Clear(*Other);
		if (Second)
		{
			Other->SetWorldTransform(FTransform::Identity);
			const FBox Box = RPGForgeModel::BuildMain(*this, *Other, *Data, *Second).Box;
			OtherSize = Fit(Box);
			OtherMiddle = Box.IsValid ? Box.GetCenter() : FVector::ZeroVector;
			Lighten(*Other);
		}
	}
	Place();
}

void ARPGForgeScene::Place()
{
	using namespace RPGForgeView;
	// Struck down, and up again.
	const float Down = SinceStrike < StrikeSeconds ? FMath::Sin(FMath::Min(1.f, SinceStrike / StrikeSeconds) * UE_PI) * Force : 0.f;
	const float Shake = SinceStrike < 0.25f ? FMath::Sin(SinceStrike * 95.f) * (0.25f - SinceStrike) * 9.f * Force : 0.f;
	const float Breath = FMath::Sin(Clock * 1.1f);
	const FVector Root = GetActorLocation();

	// Along the screen from left to right, and the flat side leans to the eye. Turning goes around its own length first.
	const float Tilt = FMath::DegreesToRadians(Lean);
	const FQuat Base = FRotationMatrix::MakeFromXZ(FVector::RightVector, FVector(-FMath::Sin(Tilt), 0.0, FMath::Cos(Tilt))).ToQuat();
	const FQuat Spin = FQuat(FVector::UpVector, FMath::DegreesToRadians(Turned.X)) * Base * FQuat(FVector::ForwardVector, FMath::DegreesToRadians(Turned.Y + Breath * 2.2f));
	const FVector Heart = Root + FVector(0.0, 0.0, AnvilTop + Lift + Breath * 1.2 - Down * (Lift - 12.0) + Shake);
	const auto Lay = [](USceneComponent& Part, const FQuat& Turn, const FVector& At, const FVector& Center, float Scale)
	{
		Part.SetWorldTransform(FTransform(Turn, At - Turn.RotateVector(Center * Scale), FVector(Scale)));
	};
	const bool bPair = !ShownOther.IsEmpty();
	const FQuat Cross(FVector::UpVector, FMath::DegreesToRadians(bPair ? 13.f : 0.f));
	Lay(*Workpiece, Cross * Spin, Heart, Middle, Size);
	Lay(*Other, Cross.Inverse() * Spin, Heart + FVector(16.0, 0.0, 9.0), OtherMiddle, OtherSize);
	// The shield stands behind the anvil and looks at the eye.
	const FVector Behind = Root + FVector(78.0, -52.0, AnvilTop + 34.0);
	Shield->SetWorldTransform(FTransform(FRotator(12.f, 180.f, 0.f), Behind, FVector(1.45f)));

	HeartLight->SetWorldLocation(GetPoint(RPGForgeModel::Heart) + FVector(-14.0, 0.0, 14.0));
	HotLight->SetWorldLocation(GetPoint(Hot) + FVector(-16.0, 0.0, 16.0));
	HotLight->SetIntensity(FMath::FInterpTo(HotLight->Intensity, Hot == INDEX_NONE ? 0.f : 5.f, 0.016f, 9.f));

	if (Hammer)
	{
		Hammer->SetVisibility(SinceStrike < StrikeSeconds);
		const float Up = FMath::Sin(FMath::Min(1.f, SinceStrike / StrikeSeconds * 1.6f) * UE_HALF_PI);
		Hammer->SetWorldLocationAndRotation(StruckAt + FVector(-10.0, 44.0 + 16.0 * Up, 8.0 + 52.0 * Up), FRotator(-8.f + 52.f * Up, -90.f, 0.f));
		Hammer->SetWorldScale3D(FVector(AnvilSize));
	}
}

FVector ARPGForgeScene::GetPoint(int32 Place) const
{
	return Workpiece ? Workpiece->GetComponentTransform().TransformPosition(Place >= 0 && Place < RPGForgeModel::PlaceCount ? Places.Points[Place] : Middle) : GetActorLocation();
}

void ARPGForgeScene::Strike(int32 Place, bool bHard)
{
	StruckAt = GetPoint(Place);
	StruckAt.Z -= 10.0;
	SinceStrike = 0.f;
	Force = bHard ? 1.f : 0.65f;
	if (ARPGFXField* Field = ARPGFXField::Get(this))
	{
		RPGFX::Sparks(*Field, StruckAt + FVector(-8.0, 0.0, 6.0), FVector(-0.35, 0.0, 1.0), 66.f, bHard ? 60 : 30, bHard ? 520.f : 380.f, FRPGFXLook(ERPGElement::Fire));
	}
	HotLight->SetWorldLocation(StruckAt + FVector(-20.0, 0.0, 24.0));
	HotLight->SetIntensity(bHard ? 160.f : 80.f);
}

void ARPGForgeScene::SetHeat(float Share)
{
	if (FMath::IsNearlyEqual(Heat, Share, 0.01f))
	{
		return;
	}
	Heat = Share;
	// Dark red, then orange, then nearly white.
	const FLinearColor Glow = FMath::Lerp(FLinearColor(1.f, 0.08f, 0.02f), FLinearColor(1.f, 0.75f, 0.4f), FMath::Clamp(Share, 0.f, 1.f));
	for (USceneComponent* Part : { Workpiece.Get(), Other.Get() })
	{
		if (Part)
		{
			RPGWeaponModel::SetGlow(*Part, Glow, Share <= 0.02f ? 0.f : 0.4f + 2.6f * Share);
		}
	}
}

void ARPGForgeScene::Turn(const FVector2f& Degrees)
{
	WantedTurn.X = FMath::Clamp(WantedTurn.X + Degrees.X, -38.f, 38.f);
	WantedTurn.Y += Degrees.Y;
}

void ARPGForgeScene::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Now = GetWorld()->GetRealTimeSeconds();
	const float Delta = FMath::Clamp(static_cast<float>(Now - Ticked), 0.f, 0.05f);
	Ticked = Now;
	Clock += Delta;
	SinceStrike += Delta;
	Turned.X = FMath::FInterpTo(Turned.X, WantedTurn.X, Delta, 10.f);
	Turned.Y = FMath::FInterpTo(Turned.Y, WantedTurn.Y, Delta, 10.f);
	Fire->SetIntensity(260.f * (0.86f + 0.09f * FMath::Sin(Clock * 9.1f) + 0.07f * FMath::Sin(Clock * 23.7f + 1.3f)));
	Place();
}

void ARPGForgeScene::Frame(FMinimalViewInfo& View, APlayerCameraManager& Manager, const FVector2f& Share) const
{
	using namespace RPGForgeView;
	const APlayerController* Player = Manager.GetOwningPlayerController();
	int32 Width = 0;
	int32 Height = 0;
	if (Player)
	{
		Player->GetViewportSize(Width, Height);
	}
	if (Width <= 0 || Height <= 0)
	{
		return;
	}
	// The engine keeps either the height or the width of a view when the screen has another shape.
	const float Wide = static_cast<float>(Width) / Height;
	const ULocalPlayer* Local = Player->GetLocalPlayer();
	const bool bKeepsWidth = Local && (Local->AspectRatioAxisConstraint == AspectRatio_MaintainXFOV || (Local->AspectRatioAxisConstraint == AspectRatio_MajorAxisFOV && Wide > 1.f));
	const float HalfTan = FMath::Tan(FMath::DegreesToRadians(FMath::Max(5.f, View.FOV) * 0.5f));
	const double UpTan = HalfTan / (bKeepsWidth ? Wide : FMath::Max(0.1f, View.AspectRatio));
	const double SideTan = UpTan * Wide;

	const FRotator Eye(Pitch, 0.f, 0.f);
	const double Distance = Length / Across * 0.5 / SideTan;
	const FVector Aim = GetActorLocation() + FVector(0.0, 0.0, AnvilTop + Lift);
	View.Location = Aim - Eye.Vector() * Distance + FVector::RightVector * (1.0 - 2.0 * Share.X) * Distance * SideTan
		- FRotationMatrix(Eye).GetScaledAxis(EAxis::Z) * (1.0 - 2.0 * Share.Y) * Distance * UpTan;
	View.Rotation = Eye;
	View.PerspectiveNearClipPlane = GNearClippingPlane;

	FPostProcessSettings Settings;
	Settings.bOverride_AutoExposureMinBrightness = true;
	Settings.AutoExposureMinBrightness = 0.f;
	Settings.bOverride_AutoExposureMaxBrightness = true;
	Settings.AutoExposureMaxBrightness = 0.f;
	Settings.bOverride_AutoExposureBias = true;
	Settings.AutoExposureBias = CVarExposure.GetValueOnGameThread();
	View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	View.PostProcessSettings.DepthOfFieldFocalDistance = static_cast<float>(Distance);
	View.PostProcessBlendWeight = 1.f;
	Settings.bOverride_DepthOfFieldFstop = true;
	Settings.DepthOfFieldFstop = 2.8f;
	Settings.bOverride_DepthOfFieldSensorWidth = true;
	Settings.DepthOfFieldSensorWidth = 60.f;
	Settings.bOverride_VignetteIntensity = true;
	Settings.VignetteIntensity = 0.85f;
	Settings.bOverride_MotionBlurAmount = true;
	Settings.MotionBlurAmount = 0.f;
	Manager.AddCachedPPBlend(Settings, 1.f);
}

bool URPGForgeCamera::ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	if (const URPGForgeViewComponent* Owner = View.Get(); Owner && CameraOwner)
	{
		Owner->ModifyView(InOutPOV, *CameraOwner);
	}
	return false;
}

// --- The straw man ---------------------------------------------------------------------------------------------------

ARPGStrawMan* ARPGStrawMan::Set(UWorld& World, const FVector& Ground, float Yaw)
{
	FRPGEnemyRow Straw;
	Straw.Id = TEXT("StrawMan");
	Straw.DisplayName = TEXT("Straw man");
	Straw.MaxHealth = 100000.f;
	Straw.Damage = 0.f;
	Straw.MoveSpeed = 0.f;
	Straw.AggroRange = 0.f;
	Straw.XP = 0;
	const FTransform At(FRotator(0.f, Yaw, 0.f), Ground + FVector(0.0, 0.0, GetHalfHeightFor(Straw)));
	ARPGStrawMan* Man = World.SpawnActorDeferred<ARPGStrawMan>(StaticClass(), At, nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (Man)
	{
		Man->Tags.Add(TEXT("Straw"));
		Man->Configure(Straw);
		Man->FinishSpawning(At);
	}
	return Man;
}

void ARPGStrawMan::BeginPlay()
{
	Super::BeginPlay();
	Foot = GetActorLocation();
	Visual->SetVisibility(false, true);
	Wear(0);
	static const IConsoleVariable* const Steady = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.Steady"));
	if (Steady && Steady->GetInt() > 0)
	{
		GetCharacterMovement()->DisableMovement();
	}
}

void ARPGStrawMan::Wear(int32 Step)
{
	if (Worn == Step)
	{
		return;
	}
	Worn = Step;
	if (Body)
	{
		Body->DestroyComponent();
	}
	const FString Path = Step == 0 ? FString(TEXT("/Game/Weapons/SM_StrawMan")) : FString::Printf(TEXT("/Game/Weapons/SM_StrawMan_Hit%d"), Step);
	const FVector Down(0.0, 0.0, -GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight());
	Body = RPGForgeModel::AddMesh(*this, *RootComponent, Path, Down, FRotator::ZeroRotator);
	if (!Body)
	{
		// Until there is one
		Body = RPGForgeModel::AddMesh(*this, *RootComponent, TEXT("/Game/Environment/GallowsGate/SM_GallowsGate_Spike1"), Down, FRotator::ZeroRotator);
	}
}

void ARPGStrawMan::OnFightStarted()
{
	SetState(ERPGEnemyState::Idle);
}

void ARPGStrawMan::ReactToHit(const FRPGDamageInfo& Info, float Applied)
{
	Rock = FMath::Min(1.f, Rock + 0.55f);
	RockTime = 0.f;
	RockWay = Info.Knockback.IsNearlyZero() ? GetActorForwardVector() : Info.Knockback.GetSafeNormal2D();
	if (ARPGFXField* Field = ARPGFXField::Get(this))
	{
		RPGFX::Debris(*Field, GetActorLocation() + FVector(0.0, 0.0, 25.0), Info.bCritical ? 12 : 6, 240.f, 7.f, ERPGFXRamp::Bone);
	}
	SinceHit = 0.f;
	++Hits;
	Wear(Hits < 14 ? 0 : Hits < 34 ? 1 : 2);
}

void ARPGStrawMan::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	// It can be pulled and thrown, and hops back to its hole when it is left alone.
	constexpr float Patience = 0.9f;
	SinceHit += DeltaSeconds;
	if (SinceHit > Patience && FVector::DistSquared2D(GetActorLocation(), Foot) > 4.0)
	{
		SetActorLocation(FMath::VInterpConstantTo(GetActorLocation(), FVector(Foot.X, Foot.Y, GetActorLocation().Z), DeltaSeconds, 520.f));
	}
	Health->Heal(Health->GetMaxHealth());
	RockTime += DeltaSeconds;
	Rock = FMath::FInterpTo(Rock, 0.f, DeltaSeconds, 2.6f);
	if (Body)
	{
		const float Angle = Rock * 15.f * FMath::Cos(RockTime * 15.f);
		const FVector Axis = GetActorTransform().InverseTransformVectorNoScale(FVector::CrossProduct(FVector::UpVector, RockWay));
		Body->SetRelativeRotation(FQuat(Axis, FMath::DegreesToRadians(Angle)));
	}
}

// --- Of the player ---------------------------------------------------------------------------------------------------

URPGForgeViewComponent::URPGForgeViewComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bTickEvenWhenPaused = true;
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
}

URPGForgeViewComponent* URPGForgeViewComponent::Find(const AActor* Player)
{
	return Player ? Player->FindComponentByClass<URPGForgeViewComponent>() : nullptr;
}

void URPGForgeViewComponent::BeginPlay()
{
	Super::BeginPlay();
	Inventory = GetOwner()->FindComponentByClass<URPGInventoryComponent>();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		DamageHandle = Events->OnDamageDealt.AddUObject(this, &URPGForgeViewComponent::HandleDamage);
	}
	if (FSlateApplication::IsInitialized())
	{
		Input = MakeShared<RPGForgeView::FForgeInput>(*this);
		FSlateApplication::Get().RegisterInputPreProcessor(Input);
	}
}

void URPGForgeViewComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	SetInside(false);
	PutAway();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.Remove(DamageHandle);
	}
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	if (Scene)
	{
		Scene->Destroy();
	}
	Super::EndPlay(Reason);
}

APlayerController* URPGForgeViewComponent::GetPlayer() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
}

bool URPGForgeViewComponent::IsForgeOpen() const
{
	return Inventory && Inventory->IsCraftingOpen();
}

void URPGForgeViewComponent::SetInside(bool bWanted)
{
	APlayerController* Player = GetPlayer();
	APlayerCameraManager* Manager = Player ? Player->PlayerCameraManager.Get() : nullptr;
	if (bWanted == bInside || (bWanted && !Manager))
	{
		return;
	}
	bInside = bWanted;
	// Whoever stands at the anvil sees everything that was found.
	Finds.Reset();
	FoundAt = 0.0;
	if (bWanted)
	{
		if (!Scene)
		{
			FActorSpawnParameters Parameters;
			Parameters.ObjectFlags |= RF_Transient;
			Scene = GetWorld()->SpawnActor<ARPGForgeScene>(RPGForgeView::Smithy, FRotator::ZeroRotator, Parameters);
		}
		Camera = Cast<URPGForgeCamera>(Manager->AddNewCameraModifier(URPGForgeCamera::StaticClass()));
		if (Camera)
		{
			Camera->View = this;
		}
	}
	else if (Camera)
	{
		if (APlayerCameraManager* Old = Camera->GetTypedOuter<APlayerCameraManager>())
		{
			Old->RemoveCameraModifier(Camera);
		}
		Camera = nullptr;
	}
	if (Scene)
	{
		Scene->SetActorHiddenInGame(!bInside);
		Scene->SetActorTickEnabled(bInside);
	}
	if (Manager)
	{
		Manager->SetGameCameraCutThisFrame();
	}
}

void URPGForgeViewComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	using namespace RPGForgeView;
	const double Now = GetWorld()->GetRealTimeSeconds();
	const float Delta = FMath::Clamp(static_cast<float>(Now - Ticked), 0.f, 0.05f);
	Ticked = Now;

	// The eye closes, is somewhere else, and opens again.
	const bool bWanted = IsForgeOpen();
	const float Before = Dark;
	if (bWanted != bInside)
	{
		Dark = FMath::Min(1.f, Dark + Delta / DarkSeconds);
		if (Dark >= 1.f)
		{
			SetInside(bWanted);
		}
	}
	else
	{
		Dark = FMath::Max(0.f, Dark - Delta / LightSeconds);
	}
	const APlayerController* Player = GetPlayer();
	if (Player && Player->PlayerCameraManager && (Dark > 0.f || Before > 0.f))
	{
		if (Dark > 0.f)
		{
			Player->PlayerCameraManager->SetManualCameraFade(Dark, FLinearColor::Black, false);
		}
		else
		{
			Player->PlayerCameraManager->StopCameraFade();
		}
	}

	if (StrawMen.Num() > 0 && (bWanted || FVector::Dist2D(TriedAt, GetOwner()->GetActorLocation()) > TryReach))
	{
		PutAway();
	}
	// Not in the smithy: there it would lie over the sockets.
	if (Finds.Num() > 0 && !bInside)
	{
		FoundAt = FoundAt <= 0.0 ? Now : FoundAt;
		if (Now - FoundAt > FoundSeconds)
		{
			Finds.RemoveAt(0);
			FoundAt = 0.0;
		}
	}
	if (Chain > 0.f && Now - LastHit > PauseSeconds && StrawMen.IsEmpty())
	{
		Chain = 0.f;
	}
}

void URPGForgeViewComponent::Found(FName Part, int32 Rank)
{
	constexpr int32 MostWaiting = 4;
	if (Finds.Num() < MostWaiting)
	{
		Finds.Add({ Part, Rank });
	}
}

FName URPGForgeViewComponent::GetFound(float& OutAge, int32& OutRank) const
{
	if (Finds.IsEmpty() || FoundAt <= 0.0 || bInside)
	{
		return NAME_None;
	}
	OutAge = static_cast<float>(GetWorld()->GetRealTimeSeconds() - FoundAt);
	OutRank = Finds[0].Rank;
	return Finds[0].Part;
}

void URPGForgeViewComponent::ModifyView(FMinimalViewInfo& View, APlayerCameraManager& Manager) const
{
	if (bInside && Scene)
	{
		Scene->Frame(View, Manager, MiddleShare);
	}
}

bool URPGForgeViewComponent::GetPlace(int32 Place, FVector2f& OutShare) const
{
	const APlayerController* Player = GetPlayer();
	FVector2D Point;
	int32 Width = 0;
	int32 Height = 0;
	if (!Player || !GetScene())
	{
		return false;
	}
	Player->GetViewportSize(Width, Height);
	if (Width <= 0 || Height <= 0 || !Player->ProjectWorldLocationToScreen(Scene->GetPoint(Place), Point))
	{
		return false;
	}
	OutShare = FVector2f(static_cast<float>(Point.X) / Width, static_cast<float>(Point.Y) / Height);
	return true;
}

void URPGForgeViewComponent::TryIt()
{
	if (!Inventory || !Inventory->CanChangeWands(true))
	{
		return;
	}
	PutAway();
	Inventory->CloseInventory();
	URPGEventSubsystem::PlayCue(this, TEXT("MenuClose"));

	// In front of the player, or wherever there is room for three.
	UWorld* World = GetWorld();
	const FVector Me = GetOwner()->GetActorLocation();
	const float Yaw = static_cast<float>(GetOwner()->GetActorRotation().Yaw);
	FCollisionQueryParams Ignored(SCENE_QUERY_STAT(RPGStrawMen), false, GetOwner());
	const double Feet = Me.Z - GetOwner()->GetSimpleCollisionHalfHeight();
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const auto FindGround = [World, Events, Feet, &Me, &Ignored](const FVector& Spot, FVector& OutGround)
	{
		OutGround = FVector(Spot.X, Spot.Y, RPGTerrain::GetZ(World, FVector2D(Spot), Feet));
		// As high above the ground there as the player is here.
		const FVector There = OutGround + FVector(0.0, 0.0, Me.Z - Feet);
		FHitResult Wall;
		return (!Events || Events->HasFloor(Spot))
			&& !World->SweepSingleByChannel(Wall, Me, There, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(38.f), Ignored);
	};
	const FVector Spots[] = { FVector(165.0, 0.0, 0.0), FVector(255.0, -100.0, 0.0), FVector(255.0, 100.0, 0.0) };
	TArray<FVector> Best;
	float BestYaw = Yaw;
	for (const float Aside : { 0.f, 40.f, -40.f, 80.f, -80.f, 125.f, -125.f, 180.f })
	{
		TArray<FVector> Found;
		for (const FVector& Spot : Spots)
		{
			FVector Ground;
			if (FindGround(Me + FRotator(0.f, Yaw + Aside, 0.f).RotateVector(Spot), Ground))
			{
				Found.Add(Ground);
			}
		}
		if (Found.Num() > Best.Num())
		{
			Best = Found;
			BestYaw = Yaw + Aside;
		}
		if (Best.Num() == UE_ARRAY_COUNT(Spots))
		{
			break;
		}
	}
	for (const FVector& Ground : Best)
	{
		if (ARPGStrawMan* Man = ARPGStrawMan::Set(*World, Ground, BestYaw + 180.f))
		{
			StrawMen.Add(Man);
		}
	}
	TriedAt = Me;
	const FRPGItemRow* Weapon = Inventory->GetSwornWeapon();
	Tried = Weapon ? RPGForgeModel::GetLook(*Weapon) : FString();
	Chain = BestChain = Total = 0.f;
	UE_LOG(LogRPG, Log, TEXT("Forge: %d straw men"), StrawMen.Num());
}

void URPGForgeViewComponent::PutAway()
{
	if (StrawMen.Num() > 0 && Total > 0.f)
	{
		const double Seconds = FMath::Max(0.5, LastHit - FirstHit);
		UE_LOG(LogRPG, Log, TEXT("Forge: %d harm in %.1f s, %d men, best chain %d | %s"), FMath::RoundToInt32(Total), Seconds, StrawMen.Num(),
			FMath::RoundToInt32(BestChain), *Tried);
	}
	for (ARPGStrawMan* Man : StrawMen)
	{
		if (IsValid(Man))
		{
			if (ARPGFXField* Field = ARPGFXField::Get(this))
			{
				RPGFX::Smoke(*Field, Man->GetActorLocation(), 70.f, 6, ERPGFXRamp::Smoke);
			}
			Man->Destroy();
		}
	}
	StrawMen.Reset();
}

void URPGForgeViewComponent::HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	// The command that kills everybody is not a blow.
	constexpr float Impossible = 50000.f;
	if (!Cast<ARPGStrawMan>(Victim) || Applied >= Impossible)
	{
		return;
	}
	const double Now = GetWorld()->GetRealTimeSeconds();
	Chain = Now - LastHit > RPGForgeView::PauseSeconds ? Applied : Chain + Applied;
	FirstHit = Total <= 0.f ? Now : FirstHit;
	Total += Applied;
	LastHit = Now;
	BestChain = FMath::Max(BestChain, Chain);
}
