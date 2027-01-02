#include "Player/RPGWardrobeComponent.h"

#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/Console.h"
#include "Engine/Engine.h"
#include "Engine/GameViewportClient.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "FX/RPGFXTypes.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/PlayerController.h"
#include "GenericPlatform/ICursor.h"
#include "HAL/IConsoleManager.h"
#include "Input/Events.h"
#include "Interfaces/Interface_PostProcessVolume.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootStyle.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "Player/RPGHeldWeaponComponent.h"
#include "RPG.h"
#include "UObject/UObjectIterator.h"

namespace RPGWardrobe
{
	// The flight
	constexpr float InSeconds = 0.55f;
	constexpr float OutSeconds = 0.4f;
	/** Once the camera is this near, what stands in the way is gone. */
	constexpr float ClearAt = 0.4f;

	// The view. In cm, for a body of 140 with a hat.
	constexpr float Middle = 84.f;
	constexpr float HalfHeight = 107.f;
	constexpr float Pitch = -5.f;
	/** Whatever is further in front of the body than this is cut away by the near plane. Blades reach 85. */
	constexpr float Margin = 105.f;
	/** Degrees that the body is turned from the camera towards the window. */
	constexpr float Aside = 16.f;

	// Where clothes sit, in cm from the feet of the model at rest, X forward and Y to its right. Blender has Y to the left.
	// Tools/Blender/wardrobe_sheet.py reads this table, so its pictures show what the game does.
	struct FFit
	{
		const TCHAR* Body;
		FVector Hat;
		float HatScale;
		float HatPitch;
		const TCHAR* RingBone;
		FVector Ring;
		/** Along an open finger. Those of a fist are upright. */
		float RingPitch;
	};

	constexpr TCHAR MageId[] = TEXT("Mage");

	const FFit& GetFit(FName BodyId)
	{
		static const FFit Fits[] =
		{
			{ MageId, FVector(0.4, 0.0, 131.0), 1.f, -5.f, TEXT("fist_l"), FVector(19.8, -31.7, 55.8), 42.f },
			{ TEXT("Warrior"), FVector(0.5, 0.0, 136.5), 1.06f, -5.f, TEXT("fist_l"), FVector(15.7, -42.8, 62.0), 0.f },
			{ TEXT("Guardian"), FVector(0.4, 0.0, 137.0), 1.12f, -4.f, TEXT("fist_r"), FVector(16.7, 39.8, 64.0), 0.f },
			{ TEXT("Assassin"), FVector(0.6, 0.0, 133.0), 1.f, -5.f, TEXT("fist_l"), FVector(14.4, -32.0, 65.2), 0.f },
			{ TEXT("Reaper"), FVector(1.0, 0.0, 135.5), 1.04f, -5.f, TEXT("fist_l"), FVector(15.5, -35.2, 61.1), 0.f },
			{ TEXT("Summoner"), FVector(0.6, 0.0, 125.0), 0.96f, -5.f, TEXT("fist_l"), FVector(20.0, -30.7, 50.5), 42.f },
			{ TEXT("Ranger"), FVector(0.4, 0.0, 133.0), 1.f, -5.f, TEXT("fist_l"), FVector(14.4, -33.5, 64.6), 0.f },
			{ TEXT("Alchemist"), FVector(0.6, 0.0, 122.0), 1.08f, -5.f, TEXT("fist_l"), FVector(20.4, -36.2, 48.4), 42.f },
		};
		for (const FFit& Fit : Fits)
		{
			if (BodyId == Fit.Body)
			{
				return Fit;
			}
		}
		return Fits[0];
	}

	// The acts. Moments are shares of the clips of Tools/Blender/dressing.py, and both must be changed together.
	struct FActLook
	{
		const TCHAR* Clip;
		float Seconds;
		/** The piece is there. */
		float Appears;
		/** It sits. */
		float Lands;
		const TCHAR* Sound;
		const TCHAR* LandSound;
	};

	const FActLook& GetActLook(int32 Place)
	{
		static const FActLook Looks[URPGWardrobeComponent::PlaceCount] =
		{
			{ TEXT("DonHat"), 0.95f, 0.14f, 0.56f, TEXT("PickupCommon"), TEXT("ItemPlace") },
			{ TEXT("DonRobe"), 1.05f, 0.24f, 0.52f, TEXT("Dash"), TEXT("PickupCommon") },
			{ TEXT("DonRing"), 1.1f, 0.3f, 0.62f, TEXT("Hover"), TEXT("PickupUncommon") },
			{ TEXT("Heft"), 1.0f, 0.f, 0.5f, TEXT("PickupCommon"), TEXT("ItemPlace") },
		};
		return Looks[FMath::Clamp(Place, 0, URPGWardrobeComponent::PlaceCount - 1)];
	}

	/** Between the raised hands and the head. */
	constexpr float HatLift = 24.f;
	constexpr float RingLift = 9.f;
	constexpr float RobeWidth = 0.34f;
	constexpr float HitStop = 0.045f;

	const FName PaintTint(TEXT("Tint"));
	const FName HeadJoint(TEXT("head"));
	const FName ChestJoint(TEXT("body"));
	const FName WeaponJoint(TEXT("weapon"));

	TAutoConsoleVariable<float> CVarDark(TEXT("rpg.Bag.Dark"), 1.9f, TEXT("How many stops darker the world is behind the figure"));
	TAutoConsoleVariable<float> CVarLight(TEXT("rpg.Bag.Light"), 1.f, TEXT("Strength of the lights on the figure"));
	TAutoConsoleVariable<float> CVarFstop(TEXT("rpg.Bag.Fstop"), 1.f, TEXT("Lens behind the figure. Smaller is softer"));

	float Soft(float T)
	{
		T = FMath::Clamp(T, 0.f, 1.f);
		return T * T * T * (T * (T * 6.f - 15.f) + 10.f);
	}

	template <typename AssetType>
	AssetType* LoadOptional(const FString& Name)
	{
		const FString Package = TEXT("/Game/Wardrobe/") + Name;
		return FPackageName::DoesPackageExist(Package) ? LoadObject<AssetType>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name)) : nullptr;
	}

	void Tint(UMeshComponent& Mesh, const FLinearColor& Color)
	{
		for (int32 Index = 0; Index < Mesh.GetNumMaterials(); ++Index)
		{
			if (UMaterialInstanceDynamic* Material = Cast<UMaterialInstanceDynamic>(Mesh.GetMaterial(Index)))
			{
				Material->SetVectorParameterValue(PaintTint, Color);
			}
		}
	}

	/** The brightness that the area has chosen, in stops. */
	float GetWorldExposure(const UWorld& World)
	{
		for (IInterface_PostProcessVolume* Volume : World.PostProcessVolumes)
		{
			const FPostProcessVolumeProperties Properties = Volume ? Volume->GetProperties() : FPostProcessVolumeProperties();
			if (Volume && Properties.bIsEnabled && Properties.bIsUnbound && Properties.Settings && Properties.Settings->bOverride_AutoExposureBias)
			{
				return Properties.Settings->AutoExposureBias;
			}
		}
		return 0.f;
	}

	/** While the figure is shown, attacks and the dash only bring the game back. Everything else is heard as always. */
	class FLeaveInput : public IInputProcessor
	{
	public:
		explicit FLeaveInput(URPGWardrobeComponent& InWardrobe) : Wardrobe(&InWardrobe) {}

		virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}

		virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
		{
			URPGWardrobeComponent* Target = Wardrobe.Get();
			const UWorld* World = Target ? Target->GetWorld() : nullptr;
			const UGameViewportClient* Viewport = World ? World->GetGameViewport() : nullptr;
			if (!Viewport || !Target->IsWindowOpen() || !SlateApp.IsActive() || (Viewport->ViewportConsole && Viewport->ViewportConsole->ConsoleActive()))
			{
				return false;
			}
			const FKey Key = InKeyEvent.GetKey();
			const URPGInventoryComponent* Bag = Target->GetOwner() ? Target->GetOwner()->FindComponentByClass<URPGInventoryComponent>() : nullptr;
			if (Key.IsMouseButton() || (Bag && Bag->IsInventoryOpen() && RPGKeys::IsMenuKey(Key)))
			{
				return false;
			}
			for (const ERPGAction Action : { ERPGAction::Dash, ERPGAction::Weapon1, ERPGAction::Weapon2 })
			{
				if (RPGKeys::Matches(Action, Key))
				{
					// Nobody dodges or strikes with the bag in their hands.
					return true;
				}
			}
			return false;
		}

		virtual const TCHAR* GetDebugName() const override { return TEXT("RPGWardrobe"); }

	private:
		TWeakObjectPtr<URPGWardrobeComponent> Wardrobe;
	};

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs GiveItemCommand(TEXT("rpg.GiveItem"),
		TEXT("rpg.GiveItem <ItemId> [Count]. Into the bag, or onto the body when nothing is worn there"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			URPGInventoryComponent* Bag = PC && PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<URPGInventoryComponent>() : nullptr;
			if (Bag && Args.Num() > 0)
			{
				const int32 Left = Bag->AddItem(FName(*Args[0]), Args.Num() > 1 ? FCString::Atoi(*Args[1]) : 1);
				UE_LOG(LogRPG, Display, TEXT("rpg.GiveItem: %s, %d did not fit"), *Args[0], Left);
			}
		}));
#endif
}

bool URPGWardrobeCamera::ModifyCamera(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	if (const URPGWardrobeComponent* Owner = Wardrobe.Get(); Owner && CameraOwner)
	{
		Owner->ModifyView(InOutPOV, *CameraOwner);
	}
	return false;
}

// ---------------------------------------------------------------------------------------------------------------------

URPGWardrobeComponent::URPGWardrobeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// Before the animation of this frame. It has clocks of its own, because a menu may open while the camera is under way.
	PrimaryComponentTick.TickGroup = TG_PrePhysics;
	PrimaryComponentTick.bTickEvenWhenPaused = true;
}

void URPGWardrobeComponent::BeginPlay()
{
	Super::BeginPlay();
	Visual = GetOwner()->FindComponentByClass<URPGVisualComponent>();
	Inventory = GetOwner()->FindComponentByClass<URPGInventoryComponent>();
	Ticked = GetWorld()->GetRealTimeSeconds();
	QuietUntil = Ticked + 1.5;
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDamaged.AddUObject(this, &URPGWardrobeComponent::HandleDamaged);
	}
	if (FSlateApplication::IsInitialized())
	{
		Input = MakeShared<RPGWardrobe::FLeaveInput>(*this);
		FSlateApplication::Get().RegisterInputPreProcessor(Input);
	}
}

void URPGWardrobeComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (bShown)
	{
		EndView();
	}
	HoldStill(false);
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	Super::EndPlay(Reason);
}

URPGWardrobeComponent* URPGWardrobeComponent::Find(const AActor* Player)
{
	return Player ? Player->FindComponentByClass<URPGWardrobeComponent>() : nullptr;
}

bool URPGWardrobeComponent::IsShown(const AActor* Player)
{
	const URPGWardrobeComponent* Wardrobe = Find(Player);
	return Wardrobe && (Wardrobe->IsShown() || (Wardrobe->Inventory && Wardrobe->Inventory->IsCraftingOpen()));
}

bool URPGWardrobeComponent::IsShown() const
{
	return bShown && !bLeft && IsWindowOpen();
}

float URPGWardrobeComponent::GetNearness() const
{
	return RPGWardrobe::Soft(Blend);
}

APlayerController* URPGWardrobeComponent::GetPlayer() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Cast<APlayerController>(Pawn->GetController()) : nullptr;
}

FName URPGWardrobeComponent::GetBodyId() const
{
	const FRPGClassRow* Class = RPGClasses::FindRow(GetOwner());
	return Class ? Class->VisualId : FName(RPGWardrobe::MageId);
}

bool URPGWardrobeComponent::IsWindowOpen() const
{
	return Inventory && (Inventory->IsInventoryOpen() || Inventory->IsCraftingOpen());
}

bool URPGWardrobeComponent::IsHunted() const
{
	for (const UActorComponent* Component : GetOwner()->GetComponents())
	{
		if (const IRPGFightSense* Source = Cast<IRPGFightSense>(Component))
		{
			return Source->IsInFight();
		}
	}
	return false;
}

void URPGWardrobeComponent::HandleDamaged(const FRPGDamageInfo& Info, float Applied)
{
	if (IsWindowOpen())
	{
		Close();
	}
}

void URPGWardrobeComponent::Close()
{
	bLeft = true;
	if (Inventory)
	{
		Inventory->CloseInventory();
	}
}

void URPGWardrobeComponent::Arrange(const AActor* Player, float WindowLeft, const FVector2f& Screen, const FVector2f& Mouse)
{
	URPGWardrobeComponent* Wardrobe = Find(Player);
	if (Wardrobe && Screen.X > 1.f && Screen.Y > 1.f)
	{
		Wardrobe->Center = FMath::Clamp(WindowLeft * 0.5f / Screen.X, 0.1f, 0.5f);
		// Far outside means that there is no mouse.
		Wardrobe->Cursor = Mouse.X > -500.f ? Mouse / Screen : FVector2f(Wardrobe->Center, 0.35f);
	}
}

void URPGWardrobeComponent::SetTarget(int32 Place, float Strength)
{
	Target = Place;
	TargetStrength = Strength;
}

void URPGWardrobeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const double Now = GetWorld()->GetRealTimeSeconds();
	const float Delta = FMath::Clamp(static_cast<float>(Now - Ticked), 0.f, 0.05f);
	Ticked = Now;
	if (!Visual || !Inventory)
	{
		return;
	}
	UpdateView(Delta);
	UpdateClothes(Delta);
	UpdateAct(Delta);
	UpdateGlow(Delta);
	// The window says it again in every frame.
	SetTarget(INDEX_NONE, 0.f);
}

// ---------------------------------------------------------------------------------------------------------------------
// The view

void URPGWardrobeComponent::UpdateView(float Delta)
{
	using namespace RPGWardrobe;

	const bool bWasHunted = bHunted;
	bHunted = IsHunted();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner());
	// The close view and its window come and go together. Who is found by an enemy with the bag open puts it away.
	if (IsWindowOpen() && bWasOpen && ((bHunted && !bWasHunted) || !Health || !Health->IsAlive()))
	{
		Close();
	}
	const bool bOpen = IsWindowOpen();
	if (bOpen && !bWasOpen)
	{
		// In a fight the window opens over the game, without the close view.
		bLeft = bHunted;
		WantedSpin = 0.f;
	}
	bWasOpen = bOpen;
	HoldStill(bOpen);

	// The forge has a room of its own, see URPGForgeViewComponent.
	const bool bWanted = bOpen && Inventory->IsInventoryOpen() && !bLeft && GetPlayer();
	if (bWanted && !bShown)
	{
		BeginView();
	}
	if (!bShown)
	{
		return;
	}
	const float Before = Blend;
	Blend = FMath::Clamp(Blend + (bWanted ? Delta / InSeconds : -Delta / OutSeconds), 0.f, 1.f);
	if (Before < ClearAt && Blend >= ClearAt)
	{
		HideObstacles();
	}
	else if (Before >= ClearAt && Blend < ClearAt)
	{
		ShowObstacles();
	}
	if (!bWanted && Blend <= 0.f)
	{
		EndView();
		return;
	}
	Visual->SetFigureShow(bWanted);
	UpdateFigure(Delta);
	UpdateLights(GetNearness());
}

void URPGWardrobeComponent::HoldStill(bool bHold)
{
	// The controller counts these, so each one is taken back exactly once.
	if (bHold && !Still.IsValid())
	{
		Still = GetPlayer();
		if (Still.IsValid())
		{
			Still->SetIgnoreMoveInput(true);
		}
	}
	else if (!bHold && Still.IsValid())
	{
		Still->SetIgnoreMoveInput(false);
		Still.Reset();
	}
}

void URPGWardrobeComponent::BeginView()
{
	bShown = true;
	FigureYaw = static_cast<float>(GetOwner()->GetActorRotation().Yaw);
	CurrentSpin = WantedSpin = 0.f;
	Look = FRotator::ZeroRotator;
	Visual->BeginFigure();
	const APlayerController* Player = GetPlayer();
	if (Player && Player->PlayerCameraManager)
	{
		Camera = Cast<URPGWardrobeCamera>(Player->PlayerCameraManager->AddNewCameraModifier(URPGWardrobeCamera::StaticClass()));
		if (Camera)
		{
			Camera->Wardrobe = this;
		}
	}
	if (Lights.IsEmpty())
	{
		for (const FLinearColor& Color : { FLinearColor(1.f, 0.80f, 0.58f), FLinearColor(0.42f, 0.55f, 1.f), FLinearColor(1.f, 0.22f, 0.30f) })
		{
			UPointLightComponent* Light = NewObject<UPointLightComponent>(GetOwner());
			Light->SetupAttachment(GetOwner()->GetRootComponent());
			Light->SetUsingAbsoluteLocation(true);
			Light->SetUsingAbsoluteRotation(true);
			Light->SetIntensityUnits(ELightUnits::Candelas);
			Light->SetIntensity(0.f);
			Light->SetLightColor(Color);
			Light->SetAttenuationRadius(430.f);
			Light->SetCastShadows(false);
			Light->SetVolumetricScatteringIntensity(0.f);
			Light->SetLightingChannels(false, true, false);
			Light->RegisterComponent();
			Lights.Add(Light);
		}
	}
}

void URPGWardrobeComponent::EndView()
{
	bShown = false;
	Blend = 0.f;
	FinishAct();
	ShowObstacles();
	UpdateLights(0.f);
	if (Visual)
	{
		Visual->EndFigure();
		Visual->SetRelativeRotation(FRotator::ZeroRotator);
	}
	if (Camera && Camera->GetOuter())
	{
		if (APlayerCameraManager* Manager = Camera->GetTypedOuter<APlayerCameraManager>())
		{
			Manager->RemoveCameraModifier(Camera);
		}
	}
	Camera = nullptr;
}

void URPGWardrobeComponent::UpdateFigure(float Delta)
{
	using namespace RPGWardrobe;

	// Turning begins a little before the camera arrives and is done with it.
	const float Near = Soft(FMath::Min(1.f, Blend * 1.15f));
	CurrentSpin = FMath::FInterpTo(CurrentSpin, WantedSpin, Delta, 9.f);
	const FVector Feet = Visual->GetComponentLocation();
	float ToCamera = 180.f;
	const APlayerController* Player = GetPlayer();
	if (Player && Player->PlayerCameraManager && Blend > 0.9f)
	{
		ToCamera = static_cast<float>((Player->PlayerCameraManager->GetCameraCacheView().Location - Feet).Rotation().Yaw);
	}
	const float Shown = ToCamera - Aside + CurrentSpin;
	FigureYaw = FMath::FInterpTo(FigureYaw, FigureYaw + FMath::FindDeltaAngleDegrees(FigureYaw, Shown), Delta, 12.f);
	const float ActorYaw = static_cast<float>(GetOwner()->GetActorRotation().Yaw);
	Visual->SetRelativeRotation(FRotator(0.f, FMath::FindDeltaAngleDegrees(ActorYaw, FigureYaw) * Near, 0.f));

	// The head finds the camera and then the cursor. Not when it would have to look over its own back.
	FRotator Wanted = FRotator::ZeroRotator;
	FVector2f Head;
	const float ToFront = FMath::FindDeltaAngleDegrees(FigureYaw, ToCamera);
	if (GetPlace(Hat, Head) && FMath::Abs(ToFront) < 80.f)
	{
		Wanted.Yaw = FMath::Clamp(ToFront - (Cursor.X - Head.X) * 62.f, -46.f, 46.f);
		Wanted.Pitch = FMath::Clamp((Head.Y - Cursor.Y) * 34.f, -20.f, 16.f);
	}
	Look = FMath::RInterpTo(Look, Wanted, Delta, 5.5f);
	Visual->SetFigureLook(Look * Near);

	NudgeTime += Delta;
	Nudge = FMath::FInterpTo(Nudge, 0.f, Delta, 9.f);

	// Hands change what they hold, and every new piece has to be lit as well.
	TArray<USceneComponent*> Parts;
	Visual->GetChildrenComponents(true, Parts);
	for (USceneComponent* Part : Parts)
	{
		UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Part);
		if (Body && !Body->LightingChannels.bChannel1)
		{
			Body->SetLightingChannels(true, true, false);
		}
	}
}

void URPGWardrobeComponent::UpdateLights(float Strength)
{
	using namespace RPGWardrobe;
	// X away from the camera, Y to the right of the screen. The key stands on the side of the window, as if that were the lamp.
	static const FVector Places[] = { FVector(-165.0, 125.0, 190.0), FVector(125.0, -120.0, 190.0), FVector(130.0, 105.0, 125.0) };
	static const float Candelas[] = { 105.f, 130.f, 120.f };
	const FVector Feet = Visual ? Visual->GetComponentLocation() : FVector::ZeroVector;
	for (int32 Index = 0; Index < Lights.Num(); ++Index)
	{
		if (Lights[Index])
		{
			Lights[Index]->SetWorldLocation(Feet + Places[Index]);
			Lights[Index]->SetIntensity(Candelas[Index] * Strength * CVarLight.GetValueOnGameThread());
			Lights[Index]->SetVisibility(Strength > 0.f);
		}
	}
}

void URPGWardrobeComponent::HideObstacles()
{
	using namespace RPGWardrobe;

	APlayerController* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	const FVector Feet = Visual->GetComponentLocation();
	// From the near plane to the back of the body. What is lower than the knees may stay: grass, rubble and the dead.
	const FBox Space(Feet + FVector(-Margin - 15.0, -125.0, 34.0), Feet + FVector(34.0, 125.0, 215.0));
	for (TObjectIterator<UStaticMeshComponent> It; It; ++It)
	{
		UStaticMeshComponent* Mesh = *It;
		const AActor* Owner = Mesh->GetOwner();
		if (Mesh->GetWorld() != GetWorld() || !Mesh->IsRegistered() || !Mesh->IsVisible() || !Owner || Owner == GetOwner() || Owner->IsA<ARPGFXField>()
			|| !Mesh->Bounds.GetBox().Intersect(Space))
		{
			continue;
		}
		const UInstancedStaticMeshComponent* Many = Cast<UInstancedStaticMeshComponent>(Mesh);
		// A large single mesh is the ground or a wall of the area. Whatever of it is in front is cut away by the near plane.
		if (Many ? Many->GetInstancesOverlappingBox(Space).Num() > 0 : Mesh->Bounds.BoxExtent.GetMax() < 400.0)
		{
			Obstacles.Add(Mesh);
			Player->HiddenPrimitiveComponents.AddUnique(Mesh);
		}
	}
}

void URPGWardrobeComponent::ShowObstacles()
{
	if (APlayerController* Player = GetPlayer())
	{
		Player->HiddenPrimitiveComponents.RemoveAll([this](const TWeakObjectPtr<UPrimitiveComponent>& Hidden) { return !Hidden.IsValid() || Obstacles.Contains(Hidden); });
	}
	Obstacles.Reset();
}

bool URPGWardrobeComponent::GetPlace(int32 Place, FVector2f& OutShare) const
{
	const APlayerController* Player = GetPlayer();
	FVector2D Point;
	int32 Width = 0;
	int32 Height = 0;
	if (!Player || !bShown || bLeft || Blend < 0.8f)
	{
		return false;
	}
	Player->GetViewportSize(Width, Height);
	if (Width <= 0 || Height <= 0 || !Player->ProjectWorldLocationToScreen(GetPlaceLocation(Place), Point))
	{
		return false;
	}
	OutShare = FVector2f(static_cast<float>(Point.X) / Width, static_cast<float>(Point.Y) / Height);
	return true;
}

void URPGWardrobeComponent::ModifyView(FMinimalViewInfo& View, APlayerCameraManager& Manager) const
{
	using namespace RPGWardrobe;

	const float Near = GetNearness();
	const APlayerController* Player = Manager.GetOwningPlayerController();
	int32 Width = 0;
	int32 Height = 0;
	if (Player)
	{
		Player->GetViewportSize(Width, Height);
	}
	if (Near <= 0.f || !Visual || Width <= 0 || Height <= 0)
	{
		return;
	}

	const FVector Body = Visual->GetComponentLocation() + FVector(0.0, 0.0, Middle);
	const FVector Ahead = View.Rotation.Vector();
	const double Far = FMath::Max(100.0, FVector::DotProduct(Body - View.Location, Ahead));
	const FVector Seen = View.Location + Ahead * Far;

	// The engine keeps either the height or the width of a view when the screen has another shape.
	const float Wide = static_cast<float>(Width) / Height;
	const ULocalPlayer* Local = Player->GetLocalPlayer();
	const bool bKeepsWidth = Local && (Local->AspectRatioAxisConstraint == AspectRatio_MaintainXFOV || (Local->AspectRatioAxisConstraint == AspectRatio_MajorAxisFOV && Wide > 1.f));
	const float HalfTan = FMath::Tan(FMath::DegreesToRadians(FMath::Max(5.f, View.FOV) * 0.5f));
	const float UpTan = HalfTan / (bKeepsWidth ? Wide : FMath::Max(0.1f, View.AspectRatio));
	const float SideTan = UpTan * Wide;

	const double Close = HalfHeight / UpTan;
	const double Shake = Nudge * FMath::Sin(NudgeTime * 46.f);
	// The camera stands so far to the right that the body is in the middle of its side.
	const FVector Wanted = Body + FVector(0.0, (1.0 - 2.0 * Center) * Close * SideTan, Shake);
	const FRotator Level(Pitch, 0.f, 0.f);

	const FQuat Turn = FQuat::Slerp(View.Rotation.Quaternion(), Level.Quaternion(), Near);
	// Equal steps of the eye, not of the metre
	const double Distance = FMath::Exp(FMath::Lerp(FMath::Loge(Far), FMath::Loge(Close), static_cast<double>(Near)));
	View.Location = FMath::Lerp(Seen, Wanted, static_cast<double>(Near)) - Turn.GetForwardVector() * Distance;
	View.Rotation = Turn.Rotator();
	View.PerspectiveNearClipPlane = FMath::Lerp(GNearClippingPlane, static_cast<float>(Distance) - Margin, FMath::SmoothStep(ClearAt, 0.95f, Near));

	View.PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	View.PostProcessSettings.DepthOfFieldFocalDistance = static_cast<float>(Distance);
	View.PostProcessBlendWeight = 1.f;
	FPostProcessSettings Settings;
	Settings.bOverride_DepthOfFieldFstop = true;
	Settings.DepthOfFieldFstop = CVarFstop.GetValueOnGameThread();
	Settings.bOverride_DepthOfFieldSensorWidth = true;
	Settings.DepthOfFieldSensorWidth = 60.f;
	Settings.bOverride_AutoExposureBias = true;
	Settings.AutoExposureBias = GetWorldExposure(*GetWorld()) - CVarDark.GetValueOnGameThread();
	Settings.bOverride_VignetteIntensity = true;
	Settings.VignetteIntensity = 0.9f;
	Settings.bOverride_MotionBlurAmount = true;
	Settings.MotionBlurAmount = 0.f;
	Manager.AddCachedPPBlend(Settings, Near);
}

// ---------------------------------------------------------------------------------------------------------------------
// Clothes

UMeshComponent* URPGWardrobeComponent::GetPiece(int32 Place) const
{
	return Place == Hat ? static_cast<UMeshComponent*>(HatMesh) : Place == Robe ? static_cast<UMeshComponent*>(RobeMesh) : Place == Ring ? static_cast<UMeshComponent*>(RingMesh) : nullptr;
}

FVector URPGWardrobeComponent::GetPlaceLocation(int32 Place) const
{
	using namespace RPGWardrobe;
	switch (Place)
	{
	case Hat: return Visual->GetBoneLocation(HeadJoint) + FVector(0.0, 0.0, 22.0);
	case Robe: return Visual->GetBoneLocation(ChestJoint) + FVector(0.0, 0.0, 20.0);
	case Ring: return RingMesh ? RingMesh->GetComponentLocation() : Visual->GetBoneLocation(FName(GetFit(GetBodyId()).RingBone));
	default: return Visual->GetBoneLocation(WeaponJoint);
	}
}

void URPGWardrobeComponent::SetLook(int32 Place, FName ItemId)
{
	using namespace RPGWardrobe;

	const FName BodyId = GetBodyId();
	const FFit& Fit = GetFit(BodyId);
	const auto Remove = [](auto& Component)
	{
		if (Component)
		{
			Component->DestroyComponent();
			Component = nullptr;
		}
	};
	const auto Hang = [this](TObjectPtr<USceneComponent>& Pivot, TObjectPtr<UStaticMeshComponent>& Mesh, UStaticMesh& Art, FName Bone, const FVector& Point)
	{
		Pivot = NewObject<USceneComponent>(GetOwner());
		Pivot->SetMobility(EComponentMobility::Movable);
		Pivot->RegisterComponent();
		if (!Visual->AttachToBone(*Pivot, Bone, Point))
		{
			Pivot->DestroyComponent();
			Pivot = nullptr;
			return;
		}
		Mesh = NewObject<UStaticMeshComponent>(GetOwner());
		Mesh->SetMobility(EComponentMobility::Movable);
		Mesh->SetupAttachment(Pivot);
		Mesh->SetStaticMesh(&Art);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Mesh->SetGenerateOverlapEvents(false);
		Mesh->SetCanEverAffectNavigation(false);
		RPGFocus::Mark(*Mesh);
		Mesh->RegisterComponent();
		Visual->FlashTogether(*Mesh);
	};

	const FString Id = ItemId.ToString();
	if (Place == Hat)
	{
		Remove(HatMesh);
		Remove(HatPivot);
		UStaticMesh* Art = ItemId.IsNone() ? nullptr : LoadOptional<UStaticMesh>(TEXT("SM_Worn_") + Id);
		if (Art)
		{
			Hang(HatPivot, HatMesh, *Art, HeadJoint, Fit.Hat);
		}
		if (HatMesh)
		{
			HatMesh->SetRelativeScale3D(FVector(Fit.HatScale));
		}
		Visual->ShowPart(URPGVisualComponent::PartHeadgear, HatMesh == nullptr);
	}
	else if (Place == Ring)
	{
		Remove(RingMesh);
		Remove(RingPivot);
		if (UStaticMesh* Art = ItemId.IsNone() ? nullptr : LoadOptional<UStaticMesh>(TEXT("SM_Worn_") + Id))
		{
			// Its ornament is made for the left hand
			Hang(RingPivot, RingMesh, *Art, FName(Fit.RingBone), Fit.Ring);
			RingYaw = Fit.Ring.Y > 0.0 ? 180.f : 0.f;
		}
	}
	else if (Place == Robe)
	{
		Remove(RobeMesh);
		if (USkeletalMesh* Art = ItemId.IsNone() ? nullptr : LoadOptional<USkeletalMesh>(FString::Printf(TEXT("SK_Worn_%s_%s"), *BodyId.ToString(), *Id)))
		{
			RobeMesh = Visual->AddWorn(*Art);
		}
		Visual->ShowPart(URPGVisualComponent::PartDress, RobeMesh == nullptr);
	}
	PosePiece(Place, 0.f);
}

void URPGWardrobeComponent::PosePiece(int32 Place, float Away)
{
	using namespace RPGWardrobe;
	if (Place == Hat && HatMesh)
	{
		const FFit& Fit = GetFit(GetBodyId());
		HatMesh->SetRelativeLocationAndRotation(FVector(3.0 * Away, 0.0, HatLift * Away), FRotator(Fit.HatPitch + 16.f * Away, 0.f, 0.f));
	}
	else if (Place == Robe && RobeMesh)
	{
		// Blown up like a sheet over a bed, then it falls close
		const float Wide = 1.f + RobeWidth * Away;
		RobeMesh->SetRelativeScale3D(FVector(Wide, Wide, 1.f + 0.05f * Away));
	}
	else if (Place == Ring && RingMesh)
	{
		// Turned onto the finger like a screw
		const FQuat Along = FRotator(GetFit(GetBodyId()).RingPitch, 0.f, 0.f).Quaternion();
		RingMesh->SetRelativeLocationAndRotation(Along.RotateVector(FVector(0.0, 0.0, -RingLift * Away)), Along * FRotator(0.f, RingYaw + 300.f * Away, 0.f).Quaternion());
	}
}

void URPGWardrobeComponent::UpdateClothes(float Delta)
{
	const double Now = GetWorld()->GetRealTimeSeconds();
	if (BodyNumber != Visual->GetBodyNumber())
	{
		// Another class. Its clothes hung on a body that is gone.
		BodyNumber = Visual->GetBodyNumber();
		Act = FAct();
		QuietUntil = Now + 1.5;
		for (int32 Place = 0; Place < UE_ARRAY_COUNT(Worn); ++Place)
		{
			Worn[Place] = Inventory->GetEquipped(Place);
			SetLook(Place, Worn[Place]);
		}
		if (bShown)
		{
			Visual->BeginFigure();
		}
	}
	for (int32 Place = 0; Place < UE_ARRAY_COUNT(Worn); ++Place)
	{
		const FName Wanted = Inventory->GetEquipped(Place);
		if (Worn[Place] == Wanted)
		{
			continue;
		}
		if (Visual->IsFigure() && !bLeft && Now > QuietUntil)
		{
			StartAct(Place, Wanted);
			continue;
		}
		FinishAct();
		Worn[Place] = Wanted;
		SetLook(Place, Wanted);
		if (Now > QuietUntil)
		{
			// In the middle of a fight it is on at once.
			Dust(Place, 3, 0.45f);
		}
	}

	const URPGHeldWeaponComponent* Held = GetOwner()->FindComponentByClass<URPGHeldWeaponComponent>();
	const FName Shown = Held ? Held->GetShown() : FName();
	if (Shown != WeaponShown)
	{
		WeaponShown = Shown;
		if (Visual->IsFigure() && !bLeft && !Shown.IsNone() && Now > QuietUntil)
		{
			StartAct(Weapon, Shown);
		}
	}
}

void URPGWardrobeComponent::StartAct(int32 Place, FName To)
{
	using namespace RPGWardrobe;
	FinishAct();
	const FActLook& Shape = GetActLook(Place);
	Act = FAct();
	Act.Place = Place;
	Act.To = To;
	// Off is the same way back, and quicker.
	Act.Duration = Shape.Seconds * (To.IsNone() ? 0.7f : 1.f);
	if (Place != Weapon)
	{
		const bool bSwap = !To.IsNone() && !Worn[Place].IsNone();
		Worn[Place] = To;
		if (bSwap && Place != Robe)
		{
			// The old one is thrown off, and the head stays bare until the new one sits. A robe stays on until the next is over it.
			SetLook(Place, FName());
			Visual->ShowPart(URPGVisualComponent::PartHeadgear, Place != Hat && HatMesh == nullptr);
			Dust(Place, 3, 0.4f);
		}
	}
	// Without clips, as long as they have not been imported, the piece still comes down and lands.
	Visual->PlayFigureAct(Shape.Clip, Act.Duration, To.IsNone());
	URPGEventSubsystem::PlayCue(this, Shape.Sound);
}

void URPGWardrobeComponent::UpdateAct(float Delta)
{
	using namespace RPGWardrobe;
	if (Act.Place == INDEX_NONE)
	{
		return;
	}
	if (!Visual->IsFigure())
	{
		FinishAct();
		return;
	}
	const FActLook& Shape = GetActLook(Act.Place);
	Act.Elapsed += Delta;
	const float Share = FMath::Clamp(Act.Elapsed / Act.Duration, 0.f, 1.f);
	const bool bOff = Act.To.IsNone();
	const float Clip = bOff ? 1.f - Share : Share;
	const float Way = FMath::Clamp((Clip - Shape.Appears) / FMath::Max(0.01f, Shape.Lands - Shape.Appears), 0.f, 1.f);
	// It waits in the hands for a moment and then comes down fast.
	const float Away = 1.f - FMath::Square(FMath::Clamp((Way - 0.35f) / 0.65f, 0.f, 1.f));
	if (bOff)
	{
		PosePiece(Act.Place, Away);
		if (!Act.bShown && Clip <= Shape.Appears)
		{
			Act.bShown = true;
			Dust(Act.Place, 3, 0.4f);
			SetLook(Act.Place, FName());
		}
	}
	else
	{
		if (!Act.bShown && Clip >= Shape.Appears)
		{
			Act.bShown = true;
			if (Act.Place != Weapon)
			{
				SetLook(Act.Place, Act.To);
			}
		}
		// One small spring back after it sits
		const float After = FMath::Max(0.f, Clip - Shape.Lands);
		PosePiece(Act.Place, Act.bLanded ? 0.10f * FMath::Exp(-After * 22.f) * FMath::Sin(After * 60.f) : Away);
		if (!Act.bLanded && Clip >= Shape.Lands)
		{
			Act.bLanded = true;
			Land(Act.Place, Act.To);
		}
	}
	if (Share >= 1.f)
	{
		FinishAct();
	}
}

void URPGWardrobeComponent::FinishAct()
{
	if (Act.Place == INDEX_NONE)
	{
		return;
	}
	const FAct Done = Act;
	Act = FAct();
	if (Done.Place != Weapon)
	{
		if (!Done.bShown)
		{
			SetLook(Done.Place, Done.To);
		}
		PosePiece(Done.Place, 0.f);
	}
	if (Visual)
	{
		Visual->StopFigureAct();
	}
}

void URPGWardrobeComponent::Land(int32 Place, FName ItemId)
{
	using namespace RPGWardrobe;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(ItemId) : nullptr;
	PulseColor = RPGLootStyle::RarityColor(Row ? Row->Rarity : ERPGRarity::Common);
	Pulse[Place] = 1.f;
	Nudge = Place == Ring ? 0.25f : 1.1f;
	NudgeTime = 0.f;
	URPGEventSubsystem::PlayCue(this, GetActLook(Place).LandSound);
	Dust(Place, Place == Robe ? 7 : Place == Hat ? 5 : 0, 0.55f);
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && Place != Ring)
	{
		Events->OnHitStop.Broadcast(HitStop);
	}
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt() && (Place == Ring || Place == Weapon))
	{
		FRPGFXSprite Glint;
		Glint.Sheet = ERPGFXSheet::Sparkle;
		Glint.SetRamps(ERPGFXRamp::White, ERPGFXRamp::Gold);
		Glint.SetFrames(0, 4);
		Glint.Tint = FLinearColor::LerpUsingHSV(FLinearColor::White, PulseColor, 0.5f);
		Glint.Location = GetPlaceLocation(Place);
		Glint.SetSize(Place == Ring ? 26.f : 40.f, 8.f);
		Glint.Lifetime = 0.5f;
		Glint.Glow = 2.2f;
		Glint.Cover = 0.f;
		Glint.Pull = 30.f;
		Field->Spawn(Glint);
	}
}

void URPGWardrobeComponent::Dust(int32 Place, int32 Number, float Opacity) const
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (!Field || !Field->HasArt())
	{
		return;
	}
	const FVector Middle = GetPlaceLocation(Place);
	const double Tall = Place == Robe ? 44.0 : 9.0;
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const double Side = Index % 2 == 0 ? 1.0 : -1.0;
		FRPGFXSprite Puff;
		Puff.Sheet = ERPGFXSheet::Smoke;
		Puff.SetRamps(ERPGFXRamp::Bone, ERPGFXRamp::Smoke);
		Puff.SetFrames(0, 16);
		Puff.Location = Middle + FVector(FMath::FRandRange(-14.0, 8.0), Side * FMath::FRandRange(8.0, 22.0), FMath::FRandRange(-Tall, Tall * 0.4));
		Puff.Travel = FVector(0.0, Side * FMath::FRandRange(14.0, 34.0), FMath::FRandRange(2.0, 18.0));
		Puff.Ease = 2.4f;
		Puff.SetSize(FMath::FRandRange(14.f, 22.f), FMath::FRandRange(30.f, 46.f));
		Puff.Roll = FMath::FRandRange(-60.f, 60.f);
		Puff.bFlipped = Index % 3 == 0;
		Puff.Lifetime = FMath::FRandRange(0.5f, 0.9f);
		Puff.FadeOut = 0.4f;
		Puff.Opacity = Opacity;
		Puff.Glow = 0.6f;
		Puff.Cover = 0.7f;
		Puff.Importance = ERPGFXImportance::Dust;
		Field->Spawn(Puff);
	}
}

void URPGWardrobeComponent::UpdateGlow(float Delta)
{
	using namespace RPGWardrobe;
	for (int32 Place = 0; Place < PlaceCount; ++Place)
	{
		const float Breath = 0.75f + 0.25f * FMath::Sin(static_cast<float>(Ticked) * 7.f);
		const float Wanted = bShown && Place == Target ? TargetStrength * Breath : 0.f;
		const float Before = Glow[Place] + Pulse[Place];
		Glow[Place] = FMath::FInterpTo(Glow[Place], Wanted, Delta, 14.f);
		Pulse[Place] = FMath::Max(0.f, Pulse[Place] - Delta * 2.6f);
		const float Now = Glow[Place] + Pulse[Place];
		if (Now < 0.005f && Before < 0.005f)
		{
			continue;
		}
		// Paint brightens only above 1, see build_painted in Tools/Unreal/import_assets.py.
		const FLinearColor Gold(1.0f, 0.72f, 0.3f);
		const FLinearColor Light = Gold * (Glow[Place] * 1.5f) + PulseColor * (Pulse[Place] * 2.2f);
		const FLinearColor Color = Now < 0.005f ? FLinearColor::White : FLinearColor(1.f + Light.R, 1.f + Light.G, 1.f + Light.B);
		if (UMeshComponent* Piece = GetPiece(Place))
		{
			Tint(*Piece, Color);
		}
		if (Place == Hat || Place == Robe)
		{
			Visual->TintPart(Place == Hat ? URPGVisualComponent::PartHeadgear : URPGVisualComponent::PartDress, Color);
		}
	}
}
