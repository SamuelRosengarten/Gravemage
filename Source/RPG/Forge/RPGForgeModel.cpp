#include "Forge/RPGForgeModel.h"

#include "Components/StaticMeshComponent.h"
#include "Core/RPGFocus.h"
#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGWeaponModel.h"
#include "Engine/StaticMesh.h"
#include "Dom/JsonObject.h"
#include "Forge/RPGForge.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

UStaticMeshComponent* RPGForgeModel::AddMesh(AActor& Host, USceneComponent& Parent, const FString& Path, const FVector& Location, const FRotator& Rotation)
{
	if (!Path.StartsWith(TEXT("/Engine/")) && !FPackageName::DoesPackageExist(Path))
	{
		return nullptr;
	}
	UStaticMesh* Shape = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Path, *FPackageName::GetShortName(Path)));
	if (!Shape)
	{
		return nullptr;
	}
	UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(&Host);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetupAttachment(&Parent);
	Mesh->SetStaticMesh(Shape);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetRelativeLocationAndRotation(Location, Rotation);
	Mesh->RegisterComponent();
	return Mesh;
}

UStaticMeshComponent* RPGForgeModel::AddPart(AActor& Host, USceneComponent& Parent, const FRPGTrophyRow& Part, const FVector& Location, const FRotator& Rotation, float Size)
{
	const FString Id = Part.Id.ToString();
	const FString Name = Part.Slot == ERPGPartSlot::Heart ? Id.Replace(TEXT("Heart"), TEXT("SM_Heart_")) : TEXT("SM_Piece_") + Id;
	UStaticMeshComponent* Mesh = AddMesh(Host, Parent, TEXT("/Game/Weapons/") + Name, Location, Rotation);
	if (!Mesh)
	{
		Mesh = AddMesh(Host, Parent, TEXT("/Engine/BasicShapes/Sphere"), Location, Rotation);
		if (!Mesh)
		{
			return nullptr;
		}
		Mesh->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")));
		if (UMaterialInstanceDynamic* Material = Mesh->CreateDynamicMaterialInstance(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Part.Color * 0.5f);
		}
	}
	const double Widest = Mesh->GetStaticMesh()->GetBoundingBox().GetSize().GetMax();
	Mesh->SetRelativeScale3D(FVector(Size / FMath::Max(1.0, Widest)));
	return Mesh;
}

FBox RPGForgeModel::Measure(const USceneComponent& Parent)
{
	FBox Box(ForceInit);
	TArray<USceneComponent*> Parts;
	Parent.GetChildrenComponents(true, Parts);
	const FTransform Root = Parent.GetComponentTransform();
	for (const USceneComponent* Part : Parts)
	{
		const UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Part);
		if (Mesh && Mesh->GetStaticMesh())
		{
			Box += Mesh->GetStaticMesh()->GetBoundingBox().TransformBy(Mesh->GetComponentTransform().GetRelativeTransform(Root));
		}
	}
	return Box;
}

namespace RPGForgeModelPrivate
{
	struct FSocket
	{
		FVector At = FVector::ZeroVector;
		FVector Way = FVector::UpVector;
	};

	struct FHalf
	{
		FSocket Sockets[RPGForge::Blows];
		float Size = 0.f;
	};

	struct FJoint
	{
		/** From the hand to the place where the halves meet, in cm. */
		float Joint = 0.f;
		FHalf Head;
		FHalf Grip;
	};

	const TMap<FName, FJoint>& GetJoints()
	{
		static const TMap<FName, FJoint> Joints = []()
		{
			TMap<FName, FJoint> Found;
			FString Text;
			TSharedPtr<FJsonObject> File;
			if (!FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Data/ForgeJoints.json")))
				|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), File) || !File.IsValid())
			{
				return Found;
			}
			const auto ReadVector = [](const TSharedPtr<FJsonObject>& Object, const TCHAR* Name)
			{
				const TArray<TSharedPtr<FJsonValue>>* Numbers = nullptr;
				return Object->TryGetArrayField(Name, Numbers) && Numbers->Num() == 3 ? FVector((*Numbers)[0]->AsNumber(), (*Numbers)[1]->AsNumber(), (*Numbers)[2]->AsNumber()) : FVector::ZeroVector;
			};
			const auto ReadHalf = [&ReadVector](const TSharedPtr<FJsonObject>& Weapon, const TCHAR* Name, FHalf& Out)
			{
				const TSharedPtr<FJsonObject>* Half = nullptr;
				const TArray<TSharedPtr<FJsonValue>>* Sockets = nullptr;
				if (!Weapon->TryGetObjectField(Name, Half) || !(*Half)->TryGetArrayField(TEXT("Sockets"), Sockets))
				{
					return;
				}
				Out.Size = static_cast<float>((*Half)->GetNumberField(TEXT("Size")));
				for (int32 Index = 0; Index < RPGForge::Blows && Index < Sockets->Num(); ++Index)
				{
					const TSharedPtr<FJsonObject> Socket = (*Sockets)[Index]->AsObject();
					Out.Sockets[Index] = { ReadVector(Socket, TEXT("At")), ReadVector(Socket, TEXT("Way")).GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector) };
				}
			};
			const TSharedPtr<FJsonObject>* Weapons = nullptr;
			if (File->TryGetObjectField(TEXT("Weapons"), Weapons))
			{
				for (const auto& Entry : (*Weapons)->Values)
				{
					const TSharedPtr<FJsonObject> Weapon = Entry.Value->AsObject();
					FJoint Joint;
					double Number = 0.0;
					Weapon->TryGetNumberField(TEXT("Joint"), Number);
					Joint.Joint = static_cast<float>(Number);
					ReadHalf(Weapon, TEXT("Head"), Joint.Head);
					ReadHalf(Weapon, TEXT("Grip"), Joint.Grip);
					Found.Add(FName(*FString(*Entry.Key)), Joint);
				}
			}
			return Found;
		}();
		return Joints;
	}

	/** The weapon whose handle is shown: its own when it still has the grip it was made with, or the first one that has. */
	FName FindGripSource(const URPGDataSubsystem& Data, const FRPGItemRow& Weapon)
	{
		const FName Own = Weapon.GetLookId();
		const FRPGItemRow* Base = Data.FindItem(Own);
		if (!Base || Weapon.Wand.Grip.IsNone() || Base->Wand.Grip == Weapon.Wand.Grip)
		{
			return Own;
		}
		for (const auto& Entry : GetJoints())
		{
			const FRPGItemRow* Row = Data.FindItem(Entry.Key);
			if (Row && Row->Wand.Family == Weapon.Wand.Family && Row->Wand.Grip == Weapon.Wand.Grip)
			{
				return Entry.Key;
			}
		}
		return Own;
	}

	/** Its own model, or that of its stand-in until there is one. */
	FName FindModel(const URPGDataSubsystem& Data, FName Look)
	{
		const FRPGItemRow* Row = Data.FindItem(Look);
		const bool bBorrows = Row && !Row->StandIn.IsNone() && !FPackageName::DoesPackageExist(TEXT("/Game/Weapons/SM_Weapon_") + Look.ToString());
		return bBorrows ? Row->StandIn : Look;
	}

	UStaticMeshComponent* AddHalf(AActor& Host, USceneComponent& Parent, const FString& Name, float X)
	{
		UStaticMeshComponent* Mesh = RPGForgeModel::AddMesh(Host, Parent, TEXT("/Game/Weapons/SM_Weapon_") + Name, FVector(X, 0.0, 0.0), FRotator::ZeroRotator);
		if (Mesh)
		{
			Mesh->SetCastShadow(false);
			RPGFocus::Mark(*Mesh);
		}
		return Mesh;
	}

	/** Something to hang a whole head on, so that it can be turned and made smaller with everything on it. */
	USceneComponent& AddPivot(AActor& Host, USceneComponent& Parent, const FTransform& Place)
	{
		USceneComponent* Pivot = NewObject<USceneComponent>(&Host);
		Pivot->SetMobility(EComponentMobility::Movable);
		Pivot->SetupAttachment(&Parent);
		Pivot->SetRelativeTransform(Place);
		Pivot->RegisterComponent();
		return *Pivot;
	}

	/** Where the head with this number sits, from 0, when the first one alone would begin at Joint and be Long cm long. */
	FTransform PlaceHead(FName Bond, int32 Index, float Joint, float Back, float Long)
	{
		const FVector Collar(Joint, 0.0, 0.0);
		if (Bond == RPGBond::Twinned)
		{
			const double Side = Index == 0 ? -1.0 : 1.0;
			return FTransform(FRotator(0.0, 9.0 * Side, 0.0), Collar + FVector(0.0, 3.5 * Side, 0.0), FVector(0.9));
		}
		if (Index == 0)
		{
			return FTransform(Collar);
		}
		if (Bond == RPGBond::Chained)
		{
			// On a chain at the other end, looking away from the first. A third hangs beside it.
			return FTransform(FRotator(0.0, Index == 1 ? 180.0 : 150.0, 0.0), FVector(Back - Long * (Index == 1 ? 0.2 : 0.1), Index == 1 ? 0.0 : Long * 0.12, 0.0), FVector(Index == 1 ? 0.55 : 0.42));
		}
		if (Bond == RPGBond::Grafted)
		{
			// Grown out of the side of the first, like a branch.
			return FTransform(FRotator(0.0, 34.0, 20.0), Collar + FVector(Long * 0.36, Long * 0.03, 0.0), FVector(0.5));
		}
		// Through each other, every one turned against the one before.
		return FTransform(FRotator(0.0, 0.0, Index == 1 ? 90.0 : 45.0), Collar, FVector(Index == 1 ? 0.92 : 0.84));
	}

	/** Links between two points. There is no model of a chain yet. */
	void AddChain(AActor& Host, USceneComponent& Parent, const FVector& From, const FVector& To)
	{
		constexpr int32 Links = 5;
		for (int32 Index = 0; Index < Links; ++Index)
		{
			const FVector At = FMath::Lerp(From, To, (Index + 0.5) / Links);
			UStaticMeshComponent* Link = RPGForgeModel::AddMesh(Host, Parent, TEXT("/Engine/BasicShapes/Sphere"), At, FRotator(0.0, 0.0, Index % 2 == 0 ? 0.0 : 90.0));
			if (!Link)
			{
				return;
			}
			const double Step = (To - From).Size() / Links;
			Link->SetRelativeScale3D(FVector(FMath::Max(2.0, Step * 0.95), FMath::Clamp(Step * 0.6, 1.6, 4.5), FMath::Clamp(Step * 0.25, 0.8, 2.0)) / 100.0);
			Link->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")));
			if (UMaterialInstanceDynamic* Material = Link->CreateDynamicMaterialInstance(0))
			{
				Material->SetVectorParameterValue(TEXT("Color"), FLinearColor(0.05f, 0.045f, 0.04f));
			}
			Link->SetCastShadow(false);
		}
	}

	/** The heads after the first one. Whole weapons stand in for those that do not exist in halves. */
	void AddOtherHeads(AActor& Host, USceneComponent& Parent, const FRPGItemRow& Weapon, float Joint, const FBox& Box, bool bOffHand)
	{
		const TArray<FName>& Heads = Weapon.Wand.Heads;
		const float Back = static_cast<float>(Box.Min.X);
		const float Long = static_cast<float>(Box.Max.X - Box.Min.X);
		for (int32 Index = 1; Index < Heads.Num(); ++Index)
		{
			if (bOffHand)
			{
				// Shields lie on each other like scales, or hang side by side.
				const double Size = FMath::Max(Box.GetSize().Y, Box.GetSize().Z);
				const FVector Aside = Weapon.Wand.Bond == RPGBond::Fused ? FVector(2.5 * Index, 0.0, 0.0)
					: Weapon.Wand.Bond == RPGBond::Twinned ? FVector(3.0, Size * 0.35, 0.0) : FVector(3.0, Size * 0.25 * (Index == 1 ? 1.0 : -1.0), -Size * 0.3);
				const double Scale = Weapon.Wand.Bond == RPGBond::Twinned ? 0.9 : Weapon.Wand.Bond == RPGBond::Fused ? 0.8 : 0.55;
				USceneComponent& Pivot = AddPivot(Host, Parent, FTransform(FRotator(0.0, 0.0, Weapon.Wand.Bond == RPGBond::Fused ? 30.0 * Index : 0.0), Aside, FVector(Scale)));
				RPGWeaponModel::AddOff(Host, Pivot, Heads[Index]);
				continue;
			}
			const FTransform Place = PlaceHead(Weapon.Wand.Bond, Index, Joint, Back, Long);
			USceneComponent& Pivot = AddPivot(Host, Parent, Place);
			if (!AddHalf(Host, Pivot, Heads[Index].ToString() + TEXT("_Head"), 0.f))
			{
				RPGWeaponModel::AddMain(Host, Pivot, Heads[Index]);
			}
			if (Weapon.Wand.Bond == RPGBond::Chained)
			{
				AddChain(Host, Parent, FVector(Back + 1.0, 0.0, 0.0), Place.GetLocation());
			}
		}
	}

	void AddPieces(AActor& Host, USceneComponent& Parent, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, const FHalf& Half, float X, float Large)
	{
		for (int32 Blow = 0; Blow < RPGForge::Blows; ++Blow)
		{
			if (const FRPGTrophyRow* Piece = RPGForge::FindPiece(Data, Weapon.Wand, Blow + 1))
			{
				const FSocket& Socket = Half.Sockets[Blow];
				RPGForgeModel::AddPart(Host, Parent, *Piece, Socket.At + FVector(X, 0.0, 0.0), FRotationMatrix::MakeFromZX(Socket.Way, FVector::ForwardVector).Rotator(), Half.Size * Large);
			}
		}
	}
}

FString RPGForgeModel::GetLook(const FRPGItemRow& Weapon)
{
	const FString Heads = Weapon.Wand.Bond.ToString() + FString::JoinBy(Weapon.Wand.Heads, TEXT("+"), [](const FName& Head) { return Head.ToString(); });
	return FString::Printf(TEXT("%s %s %s %s %s %s %s"), *Weapon.GetLookId().ToString(), *Heads, *Weapon.Wand.Grip.ToString(), *Weapon.Wand.Heart.ToString(),
		*Weapon.Wand.GetPiece(1).ToString(), *Weapon.Wand.GetPiece(2).ToString(), *Weapon.Wand.GetPiece(3).ToString());
}

RPGForgeModel::FPlaces RPGForgeModel::BuildMain(AActor& Host, USceneComponent& Parent, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Large)
{
	using namespace RPGForgeModelPrivate;
	FPlaces Places;
	const FName Look = Weapon.GetLookId();
	const FName Source = FindGripSource(Data, Weapon);
	const FJoint* Top = GetJoints().Find(Look);
	const FJoint* Handle = GetJoints().Find(Source);
	// The guardian's blade is the grip and hangs on nothing. The head is the shield in the other hand.
	const bool bShield = Weapon.Wand.Family == ERPGWeaponFamily::SwordShield;
	const float Joint = Handle && !bShield ? Handle->Joint : 0.f;
	const bool bMerged = Weapon.Wand.Heads.Num() > 1 && !bShield;
	// Twins both lean away from the middle, every other first head sits where it always does.
	USceneComponent& First = bMerged && Weapon.Wand.Bond == RPGBond::Twinned ? AddPivot(Host, Parent, PlaceHead(Weapon.Wand.Bond, 0, Joint, 0.f, 0.f)) : Parent;
	const float Ahead = &First == &Parent ? Joint : 0.f;
	const bool bHalves = Top && Handle && AddHalf(Host, Parent, Source.ToString() + TEXT("_Grip"), Joint) && (bShield || AddHalf(Host, First, Look.ToString() + TEXT("_Head"), Ahead));
	if (!bHalves)
	{
		RPGWeaponModel::AddMain(Host, First, FindModel(Data, Look));
	}
	// The places are those of the first head, and the box that is looked at is that of all of them.
	Places.Box = Measure(Parent);
	const FBox Alone = Places.Box;
	if (bMerged && Alone.IsValid)
	{
		AddOtherHeads(Host, Parent, Weapon, bHalves ? Joint : static_cast<float>(FMath::Lerp(Alone.Min.X, Alone.Max.X, 0.25)), Alone, false);
	}
	if (!Places.Box.IsValid)
	{
		return Places;
	}
	const double Back = Places.Box.Min.X;
	const double Long = Places.Box.Max.X - Back;
	FHalf Half = !bHalves ? FHalf() : bShield ? Handle->Grip : Top->Head;
	// Just before the collar, where the blade begins.
	FVector Core(Joint + Half.Size * 0.75, 0.0, Half.Size * 0.28);
	if (!bHalves)
	{
		constexpr double Shares[RPGForge::Blows] = { 0.42, 0.61, 0.80 };
		for (int32 Blow = 0; Blow < RPGForge::Blows; ++Blow)
		{
			Half.Sockets[Blow].At = FVector(Back + Long * Shares[Blow], 0.0, 2.0);
		}
		Half.Size = FMath::Clamp(static_cast<float>(Long) * 0.11f, 4.f, 15.f);
		Core.X = Back + Long * 0.25;
	}
	AddPieces(Host, Parent, Data, Weapon, Half, Joint, Large);
	if (const FRPGTrophyRow* Burning = RPGForge::FindHeart(Data, Weapon.Wand))
	{
		AddPart(Host, Parent, *Burning, Core, FRotator::ZeroRotator, Half.Size * 0.95f * Large);
	}
	for (int32 Blow = 0; Blow < RPGForge::Blows; ++Blow)
	{
		Places.Points[FirstBlow + Blow] = Half.Sockets[Blow].At + FVector(Joint, 0.0, 0.0);
	}
	Places.Points[Heart] = Core;
	Places.Points[Grip] = FVector(FMath::Lerp(Back, Core.X, 0.35), 0.0, 0.0);
	Places.Points[Head] = FVector(Back + Long * 0.96, 0.0, 0.0);
	if (bMerged)
	{
		Places.Box = Measure(Parent);
	}
	return Places;
}

void RPGForgeModel::BuildOff(AActor& Host, USceneComponent& Parent, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Large)
{
	using namespace RPGForgeModelPrivate;
	const FName Look = Weapon.GetLookId();
	const FName Source = FindGripSource(Data, Weapon);
	const FJoint* Top = GetJoints().Find(Look);
	const FJoint* Handle = GetJoints().Find(Source);
	if (Weapon.Wand.Family == ERPGWeaponFamily::Dagger && Top && Handle)
	{
		if (AddHalf(Host, Parent, Source.ToString() + TEXT("_Grip"), Handle->Joint)
			&& (AddHalf(Host, Parent, Look.ToString() + TEXT("_Head_Off"), Handle->Joint) || AddHalf(Host, Parent, Look.ToString() + TEXT("_Head"), Handle->Joint)))
		{
			AddPieces(Host, Parent, Data, Weapon, Top->Head, Handle->Joint, Large);
			return;
		}
	}
	if (Weapon.Wand.Family >= ERPGWeaponFamily::Bell)
	{
		// One weapon, whatever its stand-in has in the other hand. A bow may have its arrow there.
		AddMesh(Host, Parent, FString::Printf(TEXT("/Game/Weapons/SM_Weapon_%s_Off"), *Look.ToString()), FVector::ZeroVector, FRotator::ZeroRotator);
		return;
	}
	RPGWeaponModel::AddOff(Host, Parent, Look);
	if (Weapon.Wand.Family == ERPGWeaponFamily::SwordShield && Weapon.Wand.Heads.Num() > 1)
	{
		if (const FBox Box = Measure(Parent); Box.IsValid)
		{
			AddOtherHeads(Host, Parent, Weapon, 0.f, Box, true);
		}
	}
}
