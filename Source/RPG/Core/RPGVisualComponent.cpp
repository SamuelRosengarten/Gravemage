#include "Core/RPGVisualComponent.h"

#include "Core/RPGFocus.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace
{
	const FName ActionIdle(TEXT("Idle"));
	const FName ActionWalk(TEXT("Walk"));
	const FName ActionDeath(TEXT("Death"));
	/** Of the engine's BasicShapeMaterial. */
	const FName ColorParameter(TEXT("Color"));
	/** Of the master material made by Tools/Unreal/import_assets.py. Multiplies the vertex colours. */
	const FName TintParameter(TEXT("Tint"));

	/** Of all characters that carry something, see human_bones in Tools/Blender/courtiers.py. */
	const FName WeaponBone(TEXT("weapon"));
	const FName LeftHandBone(TEXT("palm_l"));

	/** Loads an asset without logging a warning when it has not been imported yet. */
	template <typename AssetType>
	AssetType* LoadOptional(const FString& Folder, const FString& Name)
	{
		const FString Package = Folder / Name;
		return FPackageName::DoesPackageExist(Package)
			? LoadObject<AssetType>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name))
			: nullptr;
	}
}

URPGVisualComponent::URPGVisualComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGVisualComponent::InitVisual(FName VisualId, float Height, const FLinearColor& Color, bool bWizardHat)
{
	const FString Id = VisualId.ToString();
	const FString Folder = TEXT("/Game/Characters") / Id;
	for (USceneComponent* Old : { static_cast<USceneComponent*>(Skeletal), static_cast<USceneComponent*>(Twin) })
	{
		if (Old)
		{
			Old->DestroyComponent();
		}
	}
	Skeletal = nullptr;
	Twin = nullptr;
	Materials.Reset();
	RestColors.Reset();
	Animations.Reset();
	CurrentLoop = NAME_None;
	CurrentAction = NAME_None;

	if (USkeletalMesh* Mesh = LoadOptional<USkeletalMesh>(Folder, TEXT("SK_") + Id))
	{
		Skeletal = AddBody(Mesh);

		FlashParameter = TintParameter;
		for (int32 Index = 0; Index < Skeletal->GetNumMaterials(); ++Index)
		{
			if (UMaterialInstanceDynamic* Material = Skeletal->CreateDynamicMaterialInstance(Index))
			{
				Materials.Add(Material);
				RestColors.Add(FLinearColor::White);
			}
		}

		for (const TCHAR* Action : { TEXT("Idle"), TEXT("Walk"), TEXT("Attack"), TEXT("Cast"), TEXT("Hit"), TEXT("Death"), TEXT("Sleep"), TEXT("Wake") })
		{
			if (UAnimSequence* Animation = LoadOptional<UAnimSequence>(Folder, FString::Printf(TEXT("A_%s_%s"), *Id, Action)))
			{
				Animations.Add(FName(Action), Animation);
			}
		}
		PlayLoop(ActionIdle);
		return;
	}

	FlashParameter = ColorParameter;
	ShapeRoot = NewObject<USceneComponent>(GetOwner());
	ShapeRoot->SetupAttachment(this);
	ShapeRoot->RegisterComponent();

	// Engine shapes are 100 cm wide with a centred pivot. Chibi proportions: the head is a third of the body.
	const float Unit = Height / 100.f;
	AddShape(TEXT("/Engine/BasicShapes/Cone.Cone"), FVector(0, 0, Height * 0.35f), FVector(0.55f, 0.55f, 0.7f) * Unit, Color);
	AddShape(TEXT("/Engine/BasicShapes/Sphere.Sphere"), FVector(0, 0, Height * 0.72f), FVector(0.42f) * Unit, FLinearColor(0.85f, 0.6f, 0.45f));
	if (bWizardHat)
	{
		AddShape(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"), FVector(0, 0, Height * 0.86f), FVector(0.65f, 0.65f, 0.03f) * Unit, Color);
		AddShape(TEXT("/Engine/BasicShapes/Cone.Cone"), FVector(0, 0, Height * 1.08f), FVector(0.4f, 0.4f, 0.45f) * Unit, Color);
	}
}

USkeletalMeshComponent* URPGVisualComponent::AddBody(USkeletalMesh* Mesh)
{
	USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(GetOwner());
	Body->SetupAttachment(this);
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetSkeletalMesh(Mesh);
	RPGFocus::Mark(*Body);
	Body->RegisterComponent();
	return Body;
}

void URPGVisualComponent::SetTint(const FLinearColor& Color)
{
	// The shapes have colours of their own, the model is painted and only tinted.
	if (Skeletal)
	{
		for (int32 Index = 0; Index < Materials.Num(); ++Index)
		{
			RestColors[Index] = Color;
			Materials[Index]->SetVectorParameterValue(FlashParameter, Color);
		}
	}
}

void URPGVisualComponent::AttachToHand(USceneComponent& Item, bool bLeft)
{
	const FName Bone = bLeft ? LeftHandBone : WeaponBone;
	const USkeletalMesh* Mesh = Skeletal ? Skeletal->GetSkeletalMeshAsset() : nullptr;
	const int32 BoneIndex = Mesh ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (BoneIndex == INDEX_NONE)
	{
		Item.AttachToComponent(this, FAttachmentTransformRules::KeepRelativeTransform);
		Item.SetRelativeLocationAndRotation(FVector(12.f, bLeft ? -34.f : 34.f, 48.f), FRotator::ZeroRotator);
		return;
	}

	if (!bLeft && !Twin)
	{
		Twin = AddBody(Skeletal->GetSkeletalMeshAsset());
		Twin->SetVisibility(false);
		Twin->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		// Both start the next loop together.
		CurrentLoop = NAME_None;
	}
	if (!bLeft)
	{
		Skeletal->HideBoneByName(Bone, PBO_None);
	}

	// At rest the weapon of the model points along X. Whatever way the bone itself was turned on export, this undoes it.
	const FReferenceSkeleton& Skeleton = Mesh->GetRefSkeleton();
	FTransform Rest = Skeleton.GetRefBonePose()[BoneIndex];
	for (int32 Parent = Skeleton.GetParentIndex(BoneIndex); Parent != INDEX_NONE; Parent = Skeleton.GetParentIndex(Parent))
	{
		Rest = Rest * Skeleton.GetRefBonePose()[Parent];
	}
	Item.AttachToComponent(bLeft ? Skeletal : Twin, FAttachmentTransformRules::KeepRelativeTransform, Bone);
	Item.SetUsingAbsoluteScale(true);
	Item.SetRelativeLocationAndRotation(FVector::ZeroVector, Rest.GetRotation().Inverse());
}

void URPGVisualComponent::ShowOwnWeapon()
{
	if (Skeletal && Skeletal->IsBoneHiddenByName(WeaponBone))
	{
		Skeletal->UnHideBoneByName(WeaponBone);
	}
}

UStaticMeshComponent* URPGVisualComponent::AddShape(const TCHAR* MeshPath, const FVector& Location, const FVector& Scale, const FLinearColor& Color)
{
	UStaticMeshComponent* Shape = NewObject<UStaticMeshComponent>(GetOwner());
	Shape->SetupAttachment(ShapeRoot);
	Shape->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, MeshPath));
	Shape->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Shape->SetRelativeLocation(Location);
	Shape->SetRelativeScale3D(Scale);
	Shape->RegisterComponent();

	UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	Shape->SetMaterial(0, Base);
	if (UMaterialInstanceDynamic* Material = Shape->CreateDynamicMaterialInstance(0))
	{
		Material->SetVectorParameterValue(ColorParameter, Color);
		Materials.Add(Material);
		RestColors.Add(Color);
	}
	return Shape;
}

void URPGVisualComponent::PlayOnBody(UAnimSequence* Animation, float Rate, bool bLoop)
{
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (Body)
		{
			Body->PlayAnimation(Animation, bLoop);
			Body->SetPlayRate(Rate);
		}
	}
}

void URPGVisualComponent::PlayLoop(FName Action)
{
	if (CurrentLoop == Action)
	{
		return;
	}
	CurrentLoop = Action;
	if (UAnimSequence* Animation = Animations.FindRef(Action))
	{
		PlayOnBody(Animation, 1.f, true);
	}
}

void URPGVisualComponent::PlayAction(FName Action, float Duration)
{
	if (CurrentAction == ActionDeath)
	{
		return;
	}
	CurrentAction = Action;
	ActionElapsed = 0.f;
	if (Action == ActionDeath && Skeletal)
	{
		// The dead belong to the scenery.
		RPGFocus::Clear(*Skeletal);
	}
	ActionDuration = FMath::Max(0.05f, Duration);

	if (Skeletal)
	{
		if (UAnimSequence* Animation = Animations.FindRef(Action))
		{
			PlayOnBody(Animation, Animation->GetPlayLength() / ActionDuration, false);
			CurrentLoop = NAME_None;
		}
	}
}

void URPGVisualComponent::ResetActions()
{
	CurrentAction = NAME_None;
	CurrentLoop = NAME_None;
	if (Skeletal)
	{
		Skeletal->SetPlayRate(1.f);
		RPGFocus::Mark(*Skeletal);
	}
}

void URPGVisualComponent::Flash(const FLinearColor& Color, float Duration)
{
	FlashRemaining = Duration;
	for (UMaterialInstanceDynamic* Material : Materials)
	{
		Material->SetVectorParameterValue(FlashParameter, Color);
	}
}

void URPGVisualComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (FlashRemaining > 0.f)
	{
		FlashRemaining -= DeltaTime;
		if (FlashRemaining <= 0.f)
		{
			for (int32 Index = 0; Index < Materials.Num(); ++Index)
			{
				Materials[Index]->SetVectorParameterValue(FlashParameter, RestColors[Index]);
			}
		}
	}

	if (!CurrentAction.IsNone())
	{
		ActionElapsed += DeltaTime;
		if (ActionElapsed >= ActionDuration && CurrentAction != ActionDeath)
		{
			CurrentAction = NAME_None;
		}
	}

	const float Speed = GetOwner() ? GetOwner()->GetVelocity().Size2D() : 0.f;
	if (Skeletal)
	{
		if (CurrentAction.IsNone())
		{
			PlayLoop(Speed > 10.f ? ActionWalk : ActionIdle);
		}
		return;
	}
	if (!ShapeRoot)
	{
		return;
	}

	// Procedural stand-in animation: hop while walking, lean into actions, fall over on death.
	WalkPhase += DeltaTime * (Speed > 10.f ? 12.f : 2.f);
	const float Hop = Speed > 10.f ? FMath::Abs(FMath::Sin(WalkPhase)) * 8.f : FMath::Sin(WalkPhase) * 1.5f;
	const float Alpha = CurrentAction.IsNone() ? 0.f : FMath::Clamp(ActionElapsed / ActionDuration, 0.f, 1.f);
	const float Pitch = CurrentAction == ActionDeath ? 90.f * Alpha : -25.f * FMath::Sin(Alpha * UE_PI);
	ShapeRoot->SetRelativeLocationAndRotation(FVector(0.f, 0.f, Hop), FRotator(Pitch, 0.f, 0.f));
}
