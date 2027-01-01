#include "Core/RPGVisualComponent.h"

#include "Core/RPGFigureAnimInstance.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Animation/AnimSequence.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"
#include "Rendering/SkeletalMeshRenderData.h"

namespace
{
	const FName ActionIdle(TEXT("Idle"));
	const FName ActionWalk(TEXT("Walk"));
	const FName ActionDeath(TEXT("Death"));
	const FName ActionShow(TEXT("Show"));
	/** Of the engine's BasicShapeMaterial. */
	const FName ColorParameter(TEXT("Color"));
	/** Of the master material made by Tools/Unreal/import_assets.py. Multiplies the vertex colours. */
	const FName TintParameter(TEXT("Tint"));

	/** Of all characters that carry something, see human_bones in Tools/Blender/courtiers.py. */
	const FName WeaponBone(TEXT("weapon"));
	const FName LeftHandBone(TEXT("palm_l"));

	/** Of the figure, in seconds. */
	constexpr float FigureBlend = 0.28f;
	constexpr float FigureActBlend = 0.12f;

	/** Of the painted material, see build_painted in Tools/Unreal/import_assets.py. */
	const FName RimStrengthParameter(TEXT("RimStrength"));
	const FName RimColorParameter(TEXT("RimColor"));
	/** Whoever is struck. Known to M_RPG_Pixelate, like the kinds of RPGFocus. */
	constexpr int32 StruckStencil = 4;
	const FLinearColor StruckTint(1.28f, 0.78f, 0.7f);
	const FLinearColor StruckRim(1.f, 0.86f, 0.68f);
	constexpr float StruckRimStrength = 5.5f;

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

const FName URPGVisualComponent::PartHeadgear(TEXT("Headgear"));
const FName URPGVisualComponent::PartDress(TEXT("Dress"));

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
	bFigure = false;
	Rims.Reset();
	RimRemaining = 0.f;
	++BodyNumber;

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

		for (const TCHAR* Action : { TEXT("Idle"), TEXT("Walk"), TEXT("Attack"), TEXT("Attack2"), TEXT("Cast"), TEXT("Hit"), TEXT("Death"), TEXT("Sleep"), TEXT("Wake"), TEXT("Tear"),
			TEXT("DonHat"), TEXT("DonRobe"), TEXT("DonRing"), TEXT("Heft"), TEXT("Show"),
			TEXT("Swing1"), TEXT("Swing2"), TEXT("Finisher"), TEXT("DashStrike"), TEXT("Dodge"), TEXT("Guard"), TEXT("Heavy"), TEXT("Roll") })
		{
			if (UAnimSequence* Animation = LoadOptional<UAnimSequence>(Folder, FString::Printf(TEXT("A_%s_%s"), *Id, Action)))
			{
				Animations.Add(FName(Action), Animation);
			}
		}
		// The clips of a fight, which only the heroes may have. Enemies are spared the search, because they appear in the middle of one.
		const URPGHealthComponent* Life = URPGHealthComponent::Find(GetOwner());
		if (Life && Life->Team == ERPGTeam::Player)
		{
			for (const TCHAR* Action : { TEXT("Swing1"), TEXT("Swing2"), TEXT("Finisher"), TEXT("DashStrike"), TEXT("Dodge"), TEXT("Roll"), TEXT("Guard"), TEXT("Heavy") })
			{
				if (UAnimSequence* Animation = LoadOptional<UAnimSequence>(Folder, FString::Printf(TEXT("A_%s_%s"), *Id, Action)))
				{
					Animations.Add(FName(Action), Animation);
				}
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
	const FTransform Rest = GetRestTransform(*Mesh, BoneIndex);
	Item.AttachToComponent(bLeft ? Skeletal : Twin, FAttachmentTransformRules::KeepRelativeTransform, Bone);
	Item.SetUsingAbsoluteScale(true);
	Item.SetRelativeLocationAndRotation(FVector::ZeroVector, Rest.GetRotation().Inverse());
}

bool URPGVisualComponent::GetWeaponLine(bool bLeft, float Length, FVector& OutHilt, FVector& OutTip) const
{
	const FName Bone = bLeft ? LeftHandBone : WeaponBone;
	// The hidden hand of the model is no longer animated, its twin is.
	const USkeletalMeshComponent* Body = !bLeft && Twin ? Twin.Get() : Skeletal.Get();
	const USkeletalMesh* Mesh = Body ? Body->GetSkeletalMeshAsset() : nullptr;
	const int32 BoneIndex = Mesh ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (BoneIndex == INDEX_NONE)
	{
		return false;
	}
	const FTransform Hand = Body->GetSocketTransform(Bone);
	const FVector Forward = (Hand.GetRotation() * GetRestTransform(*Mesh, BoneIndex).GetRotation().Inverse()).RotateVector(FVector::ForwardVector);
	OutHilt = Hand.GetLocation();
	OutTip = OutHilt + Forward * Length * Body->GetComponentScale().X;
	return true;
}

void URPGVisualComponent::ShowOwnWeapon()
{
	if (Skeletal && Skeletal->IsBoneHiddenByName(WeaponBone))
	{
		Skeletal->UnHideBoneByName(WeaponBone);
	}
}

FTransform URPGVisualComponent::GetRestTransform(const USkeletalMesh& Mesh, int32 BoneIndex)
{
	const FReferenceSkeleton& Skeleton = Mesh.GetRefSkeleton();
	FTransform Rest = Skeleton.GetRefBonePose()[BoneIndex];
	for (int32 Parent = Skeleton.GetParentIndex(BoneIndex); Parent != INDEX_NONE; Parent = Skeleton.GetParentIndex(Parent))
	{
		Rest = Rest * Skeleton.GetRefBonePose()[Parent];
	}
	return Rest;
}

// ---------------------------------------------------------------------------------------------------------------------
// Clothes

int32 URPGVisualComponent::FindPart(FName Part) const
{
	const USkeletalMesh* Mesh = Skeletal ? Skeletal->GetSkeletalMeshAsset() : nullptr;
	return Mesh ? Mesh->GetMaterials().IndexOfByPredicate([Part](const FSkeletalMaterial& Material)
	{
		return Material.MaterialSlotName == Part;
	}) : INDEX_NONE;
}

bool URPGVisualComponent::HasPart(FName Part) const
{
	return FindPart(Part) != INDEX_NONE;
}

void URPGVisualComponent::ShowPart(FName Part, bool bShow)
{
	const int32 Slot = FindPart(Part);
	const USkeletalMesh* Mesh = Slot != INDEX_NONE ? Skeletal->GetSkeletalMeshAsset() : nullptr;
	const FSkeletalMeshRenderData* Render = Mesh ? Mesh->GetResourceForRendering() : nullptr;
	for (int32 Lod = 0; Render && Lod < Render->LODRenderData.Num(); ++Lod)
	{
		const FSkeletalMeshLODInfo* Info = Mesh->GetLODInfo(Lod);
		const TArray<FSkelMeshRenderSection>& Sections = Render->LODRenderData[Lod].RenderSections;
		for (int32 Index = 0; Index < Sections.Num(); ++Index)
		{
			const bool bMapped = Info && Info->LODMaterialMap.IsValidIndex(Index) && Info->LODMaterialMap[Index] != INDEX_NONE;
			if ((bMapped ? Info->LODMaterialMap[Index] : static_cast<int32>(Sections[Index].MaterialIndex)) == Slot)
			{
				Skeletal->ShowMaterialSection(Slot, Index, bShow, Lod);
			}
		}
	}
}

void URPGVisualComponent::TintPart(FName Part, const FLinearColor& Color)
{
	const int32 Slot = FindPart(Part);
	UMaterialInstanceDynamic* Material = Slot != INDEX_NONE ? Cast<UMaterialInstanceDynamic>(Skeletal->GetMaterial(Slot)) : nullptr;
	if (Material && FlashRemaining <= 0.f)
	{
		const int32 Index = Materials.IndexOfByKey(Material);
		Material->SetVectorParameterValue(TintParameter, RestColors.IsValidIndex(Index) ? RestColors[Index] * Color : Color);
	}
}

bool URPGVisualComponent::AttachToBone(USceneComponent& Item, FName Bone, const FVector& Point)
{
	const USkeletalMesh* Mesh = Skeletal ? Skeletal->GetSkeletalMeshAsset() : nullptr;
	const int32 BoneIndex = Mesh ? Mesh->GetRefSkeleton().FindBoneIndex(Bone) : INDEX_NONE;
	if (BoneIndex == INDEX_NONE)
	{
		return false;
	}
	const FTransform Rest = GetRestTransform(*Mesh, BoneIndex);
	Item.AttachToComponent(Skeletal, FAttachmentTransformRules::KeepRelativeTransform, Bone);
	Item.SetUsingAbsoluteScale(true);
	Item.SetRelativeLocationAndRotation(Rest.InverseTransformPosition(Point), Rest.GetRotation().Inverse());
	return true;
}

USkeletalMeshComponent* URPGVisualComponent::AddWorn(USkeletalMesh& Mesh)
{
	if (!Skeletal)
	{
		return nullptr;
	}
	USkeletalMeshComponent* Worn = AddBody(&Mesh);
	Worn->SetLeaderPoseComponent(Skeletal);
	FlashTogether(*Worn);
	return Worn;
}

void URPGVisualComponent::FlashTogether(UMeshComponent& Mesh)
{
	// Those of clothes that were taken off
	for (int32 Index = Materials.Num() - 1; Index >= 0; --Index)
	{
		const UMeshComponent* Owner = Materials[Index] ? Cast<UMeshComponent>(Materials[Index]->GetOuter()) : nullptr;
		if (!Materials[Index] || (Owner && Owner->IsBeingDestroyed()))
		{
			Materials.RemoveAt(Index);
			RestColors.RemoveAt(Index);
		}
	}
	for (int32 Index = 0; Index < Mesh.GetNumMaterials(); ++Index)
	{
		if (UMaterialInstanceDynamic* Material = Mesh.CreateDynamicMaterialInstance(Index))
		{
			Materials.Add(Material);
			RestColors.Add(FLinearColor::White);
		}
	}
}

FVector URPGVisualComponent::GetBoneLocation(FName Bone) const
{
	return Skeletal && Skeletal->GetBoneIndex(Bone) != INDEX_NONE ? Skeletal->GetBoneLocation(Bone) : GetComponentLocation();
}

// ---------------------------------------------------------------------------------------------------------------------
// The figure

void URPGVisualComponent::BeginFigure()
{
	if (!Skeletal || bFigure || CurrentAction == ActionDeath)
	{
		return;
	}
	// Goes on exactly where the game was.
	FigureLoop = CurrentLoop.IsNone() ? ActionIdle : CurrentLoop;
	FigureLoopTime = CurrentLoop.IsNone() ? 0.0 : Skeletal->GetPosition();
	FigureFrom = CurrentLoop.IsNone() ? CurrentAction : FName();
	FigureFromTime = Skeletal->GetPosition();
	FigureFromWeight = FigureFrom.IsNone() ? 0.f : 1.f;
	FigureAct = NAME_None;
	bFigureShow = false;
	FigureLook = FRotator::ZeroRotator;
	FigureTicked = GetWorld()->GetRealTimeSeconds();
	CurrentAction = NAME_None;
	bFigure = true;
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (Body)
		{
			Body->SetPlayRate(1.f);
			Body->SetAnimInstanceClass(URPGFigureAnimInstance::StaticClass());
		}
	}
	TickFigure(0.f);
	RefreshBodies();
}

void URPGVisualComponent::RefreshBodies()
{
	// The bodies may have moved already in this frame, and would stand at rest until the next one.
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (Body)
		{
			Body->TickAnimation(0.f, false);
			Body->RefreshBoneTransforms();
		}
	}
}

void URPGVisualComponent::EndFigure()
{
	if (!bFigure)
	{
		return;
	}
	bFigure = false;
	CurrentLoop = NAME_None;
	// The game has no such stance. Whoever ends the view in peace has left it long before.
	if (FigureLoop == ActionShow)
	{
		FigureLoop = ActionIdle;
		FigureLoopTime = 0.0;
	}
	PlayLoop(FigureLoop);
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (Body && Animations.Contains(FigureLoop))
		{
			Body->SetPosition(static_cast<float>(FigureLoopTime), false);
		}
	}
	RefreshBodies();
}

bool URPGVisualComponent::PlayFigureAct(FName Clip, float Duration, bool bBackwards)
{
	if (!bFigure || !Animations.Contains(Clip))
	{
		return false;
	}
	FigureAct = Clip;
	FigureActElapsed = 0.f;
	FigureActDuration = FMath::Max(0.1f, Duration);
	bFigureActBackwards = bBackwards;
	return true;
}

void URPGVisualComponent::StopFigureAct()
{
	// Lets it fade out from where it is
	FigureActElapsed = FMath::Max(FigureActElapsed, FigureActDuration - FigureActBlend);
}

void URPGVisualComponent::TickFigure(float Speed)
{
	// Real time, because the blow of a hat freezes the game for a moment and the bag may lie under a menu.
	const double Now = GetWorld()->GetRealTimeSeconds();
	const float Delta = FMath::Clamp(static_cast<float>(Now - FigureTicked), 0.f, 0.05f);
	FigureTicked = Now;

	const FName Wanted = Speed > 10.f ? ActionWalk : bFigureShow && Animations.Contains(ActionShow) ? ActionShow : ActionIdle;
	if (Wanted != FigureLoop)
	{
		FigureFrom = FigureLoop;
		FigureFromTime = FigureLoopTime;
		FigureFromWeight = 1.f;
		FigureLoop = Wanted;
		FigureLoopTime = 0.0;
	}
	const auto Advance = [Delta](const UAnimSequence* Clip, double Time)
	{
		const double Length = Clip ? Clip->GetPlayLength() : 0.0;
		return Length > 0.0 ? FMath::Fmod(Time + Delta, Length) : 0.0;
	};

	FRPGFigurePose Pose;
	Pose.Loop = Animations.FindRef(FigureLoop);
	FigureLoopTime = Advance(Pose.Loop, FigureLoopTime);
	Pose.LoopTime = FigureLoopTime;
	FigureFromWeight = FMath::Max(0.f, FigureFromWeight - Delta / FigureBlend);
	if (FigureFromWeight > 0.f)
	{
		Pose.From = Animations.FindRef(FigureFrom);
		Pose.FromTime = FigureFromTime;
		Pose.FromWeight = FMath::SmoothStep(0.f, 1.f, FigureFromWeight);
	}
	if (const UAnimSequence* Act = FigureAct.IsNone() ? nullptr : Animations.FindRef(FigureAct).Get())
	{
		FigureActElapsed += Delta;
		const float Share = FMath::Clamp(FigureActElapsed / FigureActDuration, 0.f, 1.f);
		Pose.Act = Act;
		Pose.ActTime = (bFigureActBackwards ? 1.f - Share : Share) * Act->GetPlayLength();
		Pose.ActWeight = FMath::SmoothStep(0.f, 1.f, FMath::Min(1.f, FMath::Min(FigureActElapsed, FigureActDuration - FigureActElapsed) / FigureActBlend));
		if (Share >= 1.f)
		{
			FigureAct = NAME_None;
		}
	}
	Pose.Look = FigureLook;
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (URPGFigureAnimInstance* Figure = Body ? Cast<URPGFigureAnimInstance>(Body->GetAnimInstance()) : nullptr)
		{
			Figure->Pose = Pose;
		}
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
	EndFigure();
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

void URPGVisualComponent::PlayBlow(FName Action, FName Fallback, float Duration, float BlowIn)
{
	PlayAction(HasAction(Action) ? Action : Fallback, Duration);
	const float Skipped = FMath::Max(0.f, BlowFraction * ActionDuration - BlowIn);
	const UAnimSequence* Animation = Animations.FindRef(CurrentAction);
	if (Skipped <= 0.f || CurrentAction == ActionDeath)
	{
		return;
	}
	ActionElapsed = Skipped;
	for (USkeletalMeshComponent* Body : { Skeletal.Get(), Twin.Get() })
	{
		if (Body && Animation)
		{
			Body->SetPosition(Skipped / ActionDuration * Animation->GetPlayLength(), false);
		}
	}
}

void URPGVisualComponent::StopAction()
{
	if (CurrentAction != ActionDeath)
	{
		CurrentAction = NAME_None;
	}
}

void URPGVisualComponent::ResetActions()
{
	EndFigure();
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

void URPGVisualComponent::HitFlash(float Strength)
{
	const float Share = FMath::Clamp(Strength, 0.f, 1.f);
	const FLinearColor Tint = FMath::Lerp(FLinearColor::White, StruckTint, 0.5f + 0.5f * Share);
	FlashRemaining = 0.07f + 0.04f * Share;
	for (int32 Index = 0; Index < Materials.Num(); ++Index)
	{
		if (Materials[Index])
		{
			Materials[Index]->SetVectorParameterValue(FlashParameter, RestColors[Index] * Tint);
		}
	}
	if (!Skeletal)
	{
		return;
	}

	if (Rims.IsEmpty())
	{
		RestStencil = Skeletal->CustomDepthStencilValue;
		for (UMaterialInstanceDynamic* Material : Materials)
		{
			if (Material)
			{
				FRim& Rim = Rims.AddDefaulted_GetRef();
				Rim.Material = Material;
				Rim.Color = Material->K2_GetVectorParameterValue(RimColorParameter);
				Rim.Strength = Material->K2_GetScalarParameterValue(RimStrengthParameter);
			}
		}
	}
	RimRemaining = 0.1f + 0.07f * Share;
	for (const FRim& Rim : Rims)
	{
		if (UMaterialInstanceDynamic* Material = Rim.Material.Get())
		{
			Material->SetScalarParameterValue(RimStrengthParameter, StruckRimStrength * (0.55f + 0.45f * Share));
			Material->SetVectorParameterValue(RimColorParameter, StruckRim);
		}
	}
	Skeletal->SetCustomDepthStencilValue(StruckStencil);
}

void URPGVisualComponent::EndRim()
{
	for (const FRim& Rim : Rims)
	{
		if (UMaterialInstanceDynamic* Material = Rim.Material.Get())
		{
			Material->SetScalarParameterValue(RimStrengthParameter, Rim.Strength);
			Material->SetVectorParameterValue(RimColorParameter, Rim.Color);
		}
	}
	Rims.Reset();
	RimRemaining = 0.f;
	if (Skeletal)
	{
		Skeletal->SetCustomDepthStencilValue(RestStencil);
	}
}

void URPGVisualComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (RimRemaining > 0.f)
	{
		RimRemaining -= DeltaTime;
		if (RimRemaining <= 0.f)
		{
			EndRim();
		}
	}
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
	if (bFigure)
	{
		TickFigure(Speed);
		return;
	}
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
