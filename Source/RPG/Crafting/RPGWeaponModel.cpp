#include "Crafting/RPGWeaponModel.h"

#include "Core/RPGFocus.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataRows.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Misc/PackageName.h"

namespace RPGWeaponModelParts
{
	enum class EHead : uint8
	{
		/** A blade with a point. */
		Blade,
		/** A stone at the end of a bar. */
		Slab,
		/** An arrow across the bar, like on a church roof. */
		Vane,
		/** A heavy wedge. */
		Plough,
		/** No point at all, only weight. */
		Cleaver,
		/** A thin bar with a hot end. */
		Poker,
		/** A bent root. */
		Root,
		/** Barely more than a grip. */
		Spoon
	};

	enum class EOff : uint8
	{
		None,
		/** The same once more. */
		Twin,
		RoundShield,
		TowerShield
	};

	struct FDesign
	{
		const TCHAR* Id;
		EHead Head;
		EOff Off;
		float Length;
		float Width;
		FLinearColor Metal;
		FLinearColor Trim;
		/** What glows, bleeds or freezes. */
		FLinearColor Accent;
	};

	const FLinearColor Steel(0.42f, 0.44f, 0.5f);
	const FLinearColor DarkSteel(0.12f, 0.12f, 0.16f);
	const FLinearColor Rust(0.3f, 0.13f, 0.06f);
	const FLinearColor Brass(0.65f, 0.42f, 0.12f);
	const FLinearColor Stone(0.27f, 0.28f, 0.3f);
	const FLinearColor Wood(0.17f, 0.08f, 0.035f);
	const FLinearColor Bark(0.13f, 0.1f, 0.06f);
	const FLinearColor Bone(0.72f, 0.64f, 0.48f);
	const FLinearColor Leather(0.1f, 0.045f, 0.025f);
	const FLinearColor Blood(0.6f, 0.01f, 0.015f);
	const FLinearColor Ember(1.f, 0.3f, 0.03f);
	const FLinearColor Ice(0.35f, 0.75f, 1.f);
	const FLinearColor Spark(0.45f, 0.65f, 1.f);
	const FLinearColor Venom(0.35f, 0.85f, 0.1f);
	const FLinearColor Dusk(0.45f, 0.08f, 0.6f);

	/** The first design of a family stands in for weapons that nobody has designed. */
	const TArray<FDesign>& GetDesigns()
	{
		static const TArray<FDesign> Designs =
		{
			{ TEXT("SwordDoorstop"), EHead::Blade, EOff::None, 118.f, 17.f, Steel, Rust, Leather },
			{ TEXT("SwordHeadstone"), EHead::Slab, EOff::None, 112.f, 40.f, Stone, DarkSteel, Venom },
			{ TEXT("SwordWeathervane"), EHead::Vane, EOff::None, 122.f, 12.f, Rust, Brass, Spark },
			{ TEXT("SwordPlough"), EHead::Plough, EOff::None, 104.f, 38.f, Steel, Wood, Blood },
			{ TEXT("SwordHeirloom"), EHead::Blade, EOff::None, 110.f, 14.f, DarkSteel, Brass, Dusk },
			{ TEXT("SwordHeadsman"), EHead::Cleaver, EOff::None, 112.f, 26.f, Steel, DarkSteel, Blood },
			{ TEXT("SwordPoker"), EHead::Poker, EOff::None, 120.f, 9.f, DarkSteel, Brass, Ember },
			{ TEXT("SwordVerdict"), EHead::Blade, EOff::None, 130.f, 20.f, DarkSteel, Brass, Blood },
			{ TEXT("SwordGrandfather"), EHead::Root, EOff::None, 124.f, 20.f, Bark, Bone, Venom },
			{ TEXT("SwordForeleg"), EHead::Root, EOff::None, 122.f, 16.f, DarkSteel, Bone, Blood },
			{ TEXT("SwordToll"), EHead::Cleaver, EOff::None, 126.f, 34.f, DarkSteel, Wood, Blood },

			{ TEXT("ShieldPotlid"), EHead::Blade, EOff::RoundShield, 60.f, 9.f, Steel, Brass, Leather },
			{ TEXT("ShieldTombdoor"), EHead::Blade, EOff::TowerShield, 62.f, 10.f, Stone, DarkSteel, Bone },
			{ TEXT("ShieldDoorman"), EHead::Spoon, EOff::TowerShield, 48.f, 10.f, Wood, Brass, Bone },
			{ TEXT("ShieldRam"), EHead::Poker, EOff::TowerShield, 60.f, 8.f, DarkSteel, Rust, Ember },
			{ TEXT("ShieldPlatter"), EHead::Blade, EOff::RoundShield, 54.f, 7.f, Bone, Steel, Blood },
			{ TEXT("ShieldBanner"), EHead::Blade, EOff::RoundShield, 66.f, 9.f, Brass, Dusk, Dusk },
			{ TEXT("ShieldCellar"), EHead::Cleaver, EOff::RoundShield, 56.f, 13.f, Steel, Wood, Ice },
			{ TEXT("ShieldRefusal"), EHead::Blade, EOff::TowerShield, 72.f, 11.f, DarkSteel, Brass, Blood },
			{ TEXT("ShieldBark"), EHead::Root, EOff::TowerShield, 64.f, 12.f, Bark, Bone, Venom },
			{ TEXT("ShieldEggSac"), EHead::Blade, EOff::RoundShield, 56.f, 8.f, Bone, DarkSteel, Blood },
			{ TEXT("ShieldGallows"), EHead::Poker, EOff::TowerShield, 62.f, 8.f, Wood, DarkSteel, Rust },

			{ TEXT("DaggerSpoons"), EHead::Spoon, EOff::Twin, 40.f, 9.f, Steel, Leather, Blood },
			{ TEXT("DaggerLetters"), EHead::Blade, EOff::Twin, 42.f, 6.f, Brass, Bone, Blood },
			{ TEXT("DaggerNeedles"), EHead::Poker, EOff::Twin, 54.f, 3.5f, Steel, Bone, Steel },
			{ TEXT("DaggerCenser"), EHead::Slab, EOff::Twin, 36.f, 13.f, Brass, DarkSteel, Ember },
			{ TEXT("DaggerRegret"), EHead::Blade, EOff::Twin, 44.f, 8.f, DarkSteel, Leather, Venom },
			{ TEXT("DaggerObituary"), EHead::Cleaver, EOff::Twin, 40.f, 10.f, DarkSteel, Bone, Dusk },
			{ TEXT("DaggerIcicles"), EHead::Blade, EOff::Twin, 46.f, 7.f, Ice, Steel, Ice },
			{ TEXT("DaggerBothSides"), EHead::Blade, EOff::Twin, 52.f, 9.f, DarkSteel, Brass, Blood },
			{ TEXT("DaggerSplinters"), EHead::Root, EOff::Twin, 44.f, 7.f, Bark, Bone, Venom },
			{ TEXT("DaggerWidow"), EHead::Blade, EOff::Twin, 46.f, 8.f, DarkSteel, Bone, Venom },
			{ TEXT("DaggerTrapdoor"), EHead::Poker, EOff::Twin, 48.f, 5.f, DarkSteel, Rust, Leather },
		};
		return Designs;
	}

	const FDesign& FindDesign(FName LookId)
	{
		const TArray<FDesign>& Designs = GetDesigns();
		const FString Id = LookId.ToString();
		if (const FDesign* Known = Designs.FindByPredicate([&Id](const FDesign& Design) { return Id == Design.Id; }))
		{
			return *Known;
		}
		// These have models of their own. Only how long they are is asked for, when they lie on the ground.
		static const FDesign Others[] =
		{
			{ TEXT("Scythe"), EHead::Blade, EOff::None, 130.f, 20.f, Steel, Wood, Blood }, { TEXT("Bell"), EHead::Blade, EOff::None, 55.f, 24.f, Brass, Wood, Bone },
			{ TEXT("Bow"), EHead::Blade, EOff::None, 110.f, 12.f, Wood, Leather, Bone }, { TEXT("Flask"), EHead::Blade, EOff::None, 38.f, 18.f, Steel, Leather, Venom }
		};
		for (const FDesign& Other : Others)
		{
			if (Id.StartsWith(Other.Id))
			{
				return Other;
			}
		}
		const FString Kind = Id.StartsWith(TEXT("Shield")) ? TEXT("Shield") : Id.StartsWith(TEXT("Dagger")) ? TEXT("Dagger") : TEXT("Sword");
		return *Designs.FindByPredicate([&Kind](const FDesign& Design) { return FString(Design.Id).StartsWith(Kind); });
	}

	void Prepare(UStaticMeshComponent& Mesh, USceneComponent& Parent)
	{
		Mesh.SetMobility(EComponentMobility::Movable);
		Mesh.SetupAttachment(&Parent);
		Mesh.SetCollisionEnabled(ECollisionEnabled::NoCollision);
		// The zone generator clears away what lies around by channels, and must not take a weapon for a rock.
		Mesh.SetGenerateOverlapEvents(false);
		Mesh.SetCanEverAffectNavigation(false);
		Mesh.SetCastShadow(false);
		Mesh.SetVisibleInRayTracing(false);
		RPGFocus::Mark(Mesh);
	}

	/** Size in cm. Engine shapes are 100 cm wide with a centred pivot, and cones and cylinders stand along Z. */
	void AddShape(AActor& Host, USceneComponent& Parent, const TCHAR* Shape, const FVector& Location, const FVector& Size, const FLinearColor& Color,
		const FRotator& Rotation = FRotator::ZeroRotator)
	{
		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(&Host);
		Prepare(*Mesh, Parent);
		Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Engine/BasicShapes/%s.%s"), Shape, Shape)));
		Mesh->SetMaterial(0, LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial")));
		Mesh->SetRelativeLocationAndRotation(Location, Rotation);
		Mesh->SetRelativeScale3D(Size / 100.0);
		Mesh->RegisterComponent();
		if (UMaterialInstanceDynamic* Material = Mesh->CreateDynamicMaterialInstance(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
		}
	}

	/** Lays something that stands along Z down along X. */
	const FRotator Along(-90.f, 0.f, 0.f);

	bool AddArt(AActor& Host, USceneComponent& Parent, const FString& Name)
	{
		const FString Package = TEXT("/Game/Weapons/") + Name;
		if (!FPackageName::DoesPackageExist(Package))
		{
			return false;
		}
		UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(&Host);
		Prepare(*Mesh, Parent);
		Mesh->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name)));
		Mesh->RegisterComponent();
		return true;
	}

	void AddGrip(AActor& Host, USceneComponent& Parent, const FDesign& Design)
	{
		const float Grip = FMath::Clamp(Design.Length * 0.26f, 13.f, 30.f);
		AddShape(Host, Parent, TEXT("Cylinder"), FVector(-Grip * 0.2f, 0.f, 0.f), FVector(4.5f, 4.5f, Grip), Leather, Along);
		AddShape(Host, Parent, TEXT("Sphere"), FVector(-Grip * 0.75f, 0.f, 0.f), FVector(7.f), Design.Trim);
	}

	void AddHead(AActor& Host, USceneComponent& Parent, const FDesign& Design)
	{
		const float Start = FMath::Clamp(Design.Length * 0.08f, 4.f, 10.f);
		const float Length = Design.Length - Start;
		const float Middle = Start + Length * 0.5f;
		const float Width = Design.Width;
		switch (Design.Head)
		{
		case EHead::Blade:
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start, 0.f, 0.f), FVector(5.f, Width * 2.3f, 6.f), Design.Trim);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.42f, 0.f, 0.f), FVector(Length * 0.84f, Width, 3.5f), Design.Metal);
			// Turned on its corner, half of a cube is the point.
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.84f, 0.f, 0.f), FVector(Width * 0.72f, Width * 0.72f, 3.4f), Design.Metal, FRotator(0.f, 45.f, 0.f));
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.4f, 0.f, 0.f), FVector(Length * 0.7f, Width * 0.22f, 4.6f), Design.Accent);
			break;
		case EHead::Slab:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Middle * 0.6f, 0.f, 0.f), FVector(6.f, 6.f, Length * 0.7f), Design.Trim, Along);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.72f, 0.f, 0.f), FVector(Length * 0.42f, Width, Width * 0.32f), Design.Metal);
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Start + Length * 0.93f, 0.f, 0.f), FVector(Width, Width, Width * 0.32f), Design.Metal);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.76f, 0.f, 0.f), FVector(Length * 0.2f, Width * 0.14f, Width * 0.36f), Design.Accent);
			break;
		case EHead::Vane:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Middle, 0.f, 0.f), FVector(5.f, 5.f, Length), Design.Metal, Along);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.72f, 0.f, 0.f), FVector(5.f, Length * 0.55f, 4.f), Design.Trim);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.72f, Length * 0.28f, 0.f), FVector(15.f, 15.f, 3.f), Design.Metal, FRotator(0.f, 45.f, 0.f));
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.72f, -Length * 0.26f, 0.f), FVector(19.f, 9.f, 3.f), Design.Metal);
			AddShape(Host, Parent, TEXT("Cone"), FVector(Start + Length, 0.f, 0.f), FVector(11.f, 11.f, 26.f), Design.Accent, Along);
			break;
		case EHead::Plough:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Middle * 0.7f, 0.f, 0.f), FVector(7.f, 7.f, Length * 0.8f), Design.Trim, Along);
			AddShape(Host, Parent, TEXT("Cone"), FVector(Start + Length * 0.74f, 0.f, 0.f), FVector(12.f, Width, Length * 0.55f), Design.Metal, Along);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start + Length * 0.52f, 0.f, 0.f), FVector(5.f, Width * 1.1f, 9.f), Design.Accent);
			break;
		case EHead::Cleaver:
			AddShape(Host, Parent, TEXT("Cube"), FVector(Start, 0.f, 0.f), FVector(5.f, Width * 1.4f, 6.f), Design.Trim);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Middle, 0.f, 0.f), FVector(Length, Width, 4.f), Design.Metal);
			AddShape(Host, Parent, TEXT("Cube"), FVector(Middle, Width * 0.48f, 0.f), FVector(Length * 0.94f, Width * 0.12f, 4.8f), Design.Accent);
			break;
		case EHead::Poker:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Middle, 0.f, 0.f), FVector(Width, Width, Length), Design.Metal, Along);
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Start + Length * 0.82f, 0.f, 0.f), FVector(Width * 1.15f, Width * 1.15f, Length * 0.36f), Design.Accent, Along);
			AddShape(Host, Parent, TEXT("Cone"), FVector(Start + Length + Width * 0.6f, 0.f, 0.f), FVector(Width * 1.2f, Width * 1.2f, Width * 1.6f), Design.Accent, Along);
			break;
		case EHead::Root:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Start + Length * 0.25f, 0.f, 0.f), FVector(Width * 0.62f, Width * 0.62f, Length * 0.55f), Design.Metal, FRotator(-90.f, 7.f, 0.f));
			AddShape(Host, Parent, TEXT("Cone"), FVector(Start + Length * 0.7f, 0.f, 0.f), FVector(Width * 0.8f, Width * 0.8f, Length * 0.62f), Design.Metal, FRotator(-90.f, -9.f, 0.f));
			AddShape(Host, Parent, TEXT("Cone"), FVector(Start + Length * 0.5f, Width * 0.7f, 0.f), FVector(Width * 0.3f, Width * 0.3f, Length * 0.3f), Design.Trim, FRotator(-90.f, 52.f, 0.f));
			AddShape(Host, Parent, TEXT("Sphere"), FVector(Start + Length * 0.46f, 0.f, Width * 0.2f), FVector(Width * 0.5f), Design.Accent);
			break;
		case EHead::Spoon:
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(Middle * 0.8f, 0.f, 0.f), FVector(3.5f, 3.5f, Length * 0.8f), Design.Metal, Along);
			AddShape(Host, Parent, TEXT("Sphere"), FVector(Start + Length * 0.82f, 0.f, 0.f), FVector(Width * 1.7f, Width, 4.f), Design.Metal);
			AddShape(Host, Parent, TEXT("Sphere"), FVector(Start + Length * 0.9f, 0.f, 1.f), FVector(Width * 0.8f, Width * 0.6f, 4.f), Design.Accent);
			break;
		}
	}

	/** Its front looks along X, away from the arm. */
	void AddShield(AActor& Host, USceneComponent& Parent, const FDesign& Design, float Size)
	{
		if (Design.Off == EOff::RoundShield)
		{
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(9.f, 0.f, 0.f), FVector(Size, Size, 5.f), Design.Trim, Along);
			AddShape(Host, Parent, TEXT("Cylinder"), FVector(10.f, 0.f, 0.f), FVector(Size * 0.82f, Size * 0.82f, 5.5f), Design.Metal, Along);
			AddShape(Host, Parent, TEXT("Sphere"), FVector(13.f, 0.f, 0.f), FVector(10.f, Size * 0.28f, Size * 0.28f), Design.Accent);
			return;
		}
		AddShape(Host, Parent, TEXT("Cube"), FVector(9.f, 0.f, 0.f), FVector(5.f, Size * 0.86f, Size * 1.3f), Design.Trim);
		AddShape(Host, Parent, TEXT("Cube"), FVector(10.f, 0.f, 0.f), FVector(5.5f, Size * 0.68f, Size * 1.12f), Design.Metal);
		AddShape(Host, Parent, TEXT("Cube"), FVector(12.f, 0.f, Size * 0.08f), FVector(5.f, Size * 0.12f, Size * 0.74f), Design.Accent);
		AddShape(Host, Parent, TEXT("Cube"), FVector(12.f, 0.f, Size * 0.22f), FVector(5.f, Size * 0.42f, Size * 0.12f), Design.Accent);
	}

	constexpr float ShieldSize = 58.f;

	USceneComponent* AddPivot(AActor& Host, USceneComponent& Parent, const FVector& Location, const FRotator& Rotation, float Scale)
	{
		USceneComponent* Pivot = NewObject<USceneComponent>(&Host);
		Pivot->SetMobility(EComponentMobility::Movable);
		Pivot->SetupAttachment(&Parent);
		Pivot->SetRelativeLocationAndRotation(Location, Rotation);
		Pivot->SetRelativeScale3D(FVector(Scale));
		Pivot->RegisterComponent();
		return Pivot;
	}
}

void RPGWeaponModel::AddMain(AActor& Host, USceneComponent& Parent, FName LookId)
{
	using namespace RPGWeaponModelParts;
	if (!AddArt(Host, Parent, FString::Printf(TEXT("SM_Weapon_%s"), *LookId.ToString())))
	{
		const FDesign& Design = FindDesign(LookId);
		AddGrip(Host, Parent, Design);
		AddHead(Host, Parent, Design);
	}
}

void RPGWeaponModel::AddOff(AActor& Host, USceneComponent& Parent, FName LookId)
{
	using namespace RPGWeaponModelParts;
	const FDesign& Design = FindDesign(LookId);
	if (Design.Off == EOff::None || AddArt(Host, Parent, FString::Printf(TEXT("SM_Weapon_%s_Off"), *LookId.ToString())))
	{
		return;
	}
	if (Design.Off == EOff::Twin)
	{
		AddMain(Host, Parent, LookId);
		return;
	}
	AddShield(Host, Parent, Design, ShieldSize);
}

void RPGWeaponModel::AddPile(AActor& Host, USceneComponent& Parent, const FRPGItemRow& Row)
{
	using namespace RPGWeaponModelParts;
	const FName LookId = Row.GetLookId();
	const FDesign& Design = FindDesign(LookId);
	// Upright and leaning, with its middle in the middle of the pickup. Long ones are shown smaller, so that no light is lost behind them.
	const float Scale = FMath::Clamp(78.f / Design.Length, 0.6f, 1.25f);
	const auto AddLeaning = [&Host, &Parent, &Design, Scale](float Degrees, float Behind) -> USceneComponent&
	{
		const float Radians = FMath::DegreesToRadians(Degrees);
		const FVector Up(0.f, FMath::Sin(Radians), FMath::Cos(Radians));
		return *AddPivot(Host, Parent, FVector(Behind, 0.f, 0.f) - Up * Design.Length * 0.4f * Scale,
			FRotationMatrix::MakeFromXZ(Up, -FVector::ForwardVector).Rotator(), Scale);
	};
	AddMain(Host, AddLeaning(24.f, 0.f), LookId);
	if (Design.Off == EOff::Twin)
	{
		AddOff(Host, AddLeaning(-24.f, 5.f), LookId);
	}
	else if (Design.Off != EOff::None)
	{
		// The shield stands in front and looks at the camera.
		AddOff(Host, *AddPivot(Host, Parent, FVector(-4.f, -8.f, -6.f), FRotator(0.f, 180.f, 0.f), 0.8f), LookId);
	}
}

void RPGWeaponModel::AddThrown(AActor& Host, USceneComponent& Parent, FName LookId, ERPGWeaponFamily Family, bool bPlain)
{
	using namespace RPGWeaponModelParts;
	const FDesign& Design = FindDesign(LookId);
	if (Family == ERPGWeaponFamily::SwordShield)
	{
		// Flat, like a plate.
		USceneComponent& Flat = *AddPivot(Host, Parent, FVector::ZeroVector, FRotator(90.f, 0.f, 0.f), 1.f);
		if (bPlain)
		{
			AddShape(Host, Flat, TEXT("Cylinder"), FVector::ZeroVector, FVector(34.f, 34.f, 5.f), Design.Metal, Along);
			return;
		}
		AddOff(Host, Flat, LookId);
		return;
	}
	if (bPlain)
	{
		AddShape(Host, Parent, TEXT("Cube"), FVector::ZeroVector, FVector(34.f, 6.f, 3.f), Design.Metal);
		return;
	}
	// Turns around its middle and not around its grip.
	AddMain(Host, *AddPivot(Host, Parent, FVector(-Design.Length * 0.42f, 0.f, 0.f), FRotator::ZeroRotator, 1.f), LookId);
}

namespace RPGWeaponModelParts
{
	/** The rim light of shields. Null while it has not been imported. */
	UMaterialInterface* LoadGlow()
	{
		const TCHAR* const Package = TEXT("/Game/FX/M_FX_Shield");
		return FPackageName::DoesPackageExist(Package) ? LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/FX/M_FX_Shield.M_FX_Shield")) : nullptr;
	}

	/** The colour decides how strong the rim is as well, see SHIELD in Tools/FX/create_fx.py. This keeps it to one thing. */
	void PaintGlow(UMaterialInstanceDynamic& Material, const FLinearColor& Color, float Strength)
	{
		const float Peak = FMath::Max(0.01f, FMath::Max3(Color.R, Color.G, Color.B));
		Material.SetVectorParameterValue(TEXT("Color"), FLinearColor(Color.R / Peak, Color.G / Peak, Color.B / Peak) * 0.5f);
		Material.SetScalarParameterValue(TEXT("Brightness"), Strength);
	}

	TArray<UStaticMeshComponent*> FindMeshes(const USceneComponent& Parent)
	{
		TArray<USceneComponent*> Parts;
		Parent.GetChildrenComponents(true, Parts);
		TArray<UStaticMeshComponent*> Meshes;
		for (USceneComponent* Part : Parts)
		{
			if (UStaticMeshComponent* Mesh = Cast<UStaticMeshComponent>(Part))
			{
				Meshes.Add(Mesh);
			}
		}
		return Meshes;
	}
}

void RPGWeaponModel::SetGlow(USceneComponent& Parent, const FLinearColor& Color, float Strength)
{
	using namespace RPGWeaponModelParts;
	for (UStaticMeshComponent* Mesh : FindMeshes(Parent))
	{
		UMaterialInstanceDynamic* Glow = Cast<UMaterialInstanceDynamic>(Mesh->GetOverlayMaterial());
		if (Strength <= 0.f)
		{
			if (Glow)
			{
				Mesh->SetOverlayMaterial(nullptr);
			}
			continue;
		}
		if (!Glow)
		{
			UMaterialInterface* Base = LoadGlow();
			if (!Base)
			{
				return;
			}
			Glow = UMaterialInstanceDynamic::Create(Base, Mesh);
			Mesh->SetOverlayMaterial(Glow);
		}
		PaintGlow(*Glow, Color, Strength);
	}
}

void RPGWeaponModel::MakeGhost(USceneComponent& Parent, const FLinearColor& Color, float Strength)
{
	using namespace RPGWeaponModelParts;
	UMaterialInterface* Base = LoadGlow();
	if (!Base)
	{
		return;
	}
	for (UStaticMeshComponent* Mesh : FindMeshes(Parent))
	{
		UMaterialInstanceDynamic* Glow = UMaterialInstanceDynamic::Create(Base, Mesh);
		PaintGlow(*Glow, Color, Strength);
		for (int32 Slot = 0; Slot < Mesh->GetNumMaterials(); ++Slot)
		{
			Mesh->SetMaterial(Slot, Glow);
		}
	}
}

void RPGWeaponModel::AddBanner(AActor& Host, USceneComponent& Parent, const FLinearColor& Color)
{
	using namespace RPGWeaponModelParts;
	const float Peak = FMath::Max3(Color.R, Color.G, Color.B);
	const FLinearColor Cloth = Peak > 0.6f ? Color * (0.6f / Peak) : Color;
	AddShape(Host, Parent, TEXT("Cylinder"), FVector(0.f, 0.f, 105.f), FVector(7.f, 7.f, 210.f), Wood);
	AddShape(Host, Parent, TEXT("Cone"), FVector(0.f, 0.f, 222.f), FVector(13.f, 13.f, 26.f), Brass);
	AddShape(Host, Parent, TEXT("Cube"), FVector(-1.f, 36.f, 160.f), FVector(3.f, 68.f, 78.f), Cloth);
	AddShape(Host, Parent, TEXT("Cube"), FVector(-1.f, 14.f, 108.f), FVector(3.f, 22.f, 30.f), Cloth);
	AddShape(Host, Parent, TEXT("Cube"), FVector(-1.f, 56.f, 112.f), FVector(3.f, 20.f, 24.f), Cloth);
	AddShape(Host, Parent, TEXT("Sphere"), FVector(-3.f, 36.f, 164.f), FVector(4.f, 28.f, 30.f), Bone);
}
