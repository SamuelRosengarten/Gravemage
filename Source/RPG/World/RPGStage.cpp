#include "World/RPGStage.h"

#include "Algo/Find.h"
#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/PlatformTime.h"
#include "JsonObjectConverter.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "RPG.h"

namespace RPGStage
{
	/** Every stage shares the painted materials that Tools/Unreal/import_stage.py makes. They live where the first one was built. */
	const TCHAR* const SharedMaterials = TEXT("/Game/Environment/Courtyard/Materials");

	FVector ToVector(const TArray<double>& Values)
	{
		return Values.Num() == 3 ? FVector(Values[0], Values[1], Values[2]) : FVector::ZeroVector;
	}

	FLinearColor ToColor(const TArray<double>& Values)
	{
		return Values.Num() == 3 ? FLinearColor(Values[0], Values[1], Values[2]) : FLinearColor::White;
	}

	template <typename AssetType>
	AssetType* LoadStageAsset(const FString& Folder, const FString& Name)
	{
		const FString Package = Folder / Name;
		return FPackageName::DoesPackageExist(Package) ? LoadObject<AssetType>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name)) : nullptr;
	}

	/** Plants bend away from the player's feet when they are closer than this, in cm. */
	constexpr float PlantReach = 95.f;

	/** Numbers for each model in FRPGStageInstance::Many, and how many of them are strewn in one step. */
	constexpr int32 ManyStride = 6;
	constexpr int32 ManyAtOnce = 500;
	/** In cm from the camera. Nobody can tell a tuft from the ground any more beyond this. */
	constexpr int32 PlantDistance = 7500;

	/** What crows like to sit on, how high that is, how many fit on it and how often somebody is there. */
	struct FPerch
	{
		const TCHAR* Mesh;
		double Height;
		double Spread;
		int32 Count;
		float Chance;
	};
	const FPerch Perches[] =
	{
		{ TEXT("Corpse"), 24.0, 34.0, 2, 0.5f }, { TEXT("BodyHeap"), 66.0, 42.0, 3, 1.f }, { TEXT("Gibbet"), 328.0, 4.0, 1, 0.7f },
		{ TEXT("Wheel"), 296.0, 20.0, 1, 0.6f }, { TEXT("Cairn"), 32.0, 20.0, 1, 0.6f }, { TEXT("Crate"), 80.0, 18.0, 1, 0.15f },
		{ TEXT("Barrel"), 97.0, 8.0, 1, 0.15f }, { TEXT("Rubble"), 20.0, 30.0, 1, 0.4f }
	};

	UHierarchicalInstancedStaticMeshComponent* CreateMany(AActor& Owner, UStaticMesh& Mesh, const FRPGStageInstance& Instance)
	{
		UHierarchicalInstancedStaticMeshComponent* Component = NewObject<UHierarchicalInstancedStaticMeshComponent>(&Owner);
		Component->SetStaticMesh(&Mesh);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCanEverAffectNavigation(false);
		Component->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
		Component->SetCullDistances(PlantDistance - 1000, PlantDistance);
		// The tone, which the material turns into a colour
		Component->SetNumCustomDataFloats(1);
		if (Instance.Mesh.StartsWith(TEXT("Plant")))
		{
			// Their pictures are dark at the root. Shadows and reflections of every blade would cost more than all the rest.
			Component->SetCastShadow(false);
			Component->SetVisibleInRayTracing(false);
			Component->SetAffectDynamicIndirectLighting(false);
			Component->bAffectDistanceFieldLighting = false;
		}
		return Component;
	}

	/** From First on, at most Count of them. The tree is built once, when everything is there. */
	void AddMany(UHierarchicalInstancedStaticMeshComponent& Component, const TArray<float>& Many, int32 First, int32 Count)
	{
		const int32 End = FMath::Min(First + Count, Many.Num() / ManyStride);
		TArray<FTransform> Transforms;
		Transforms.Reserve(End - First);
		for (int32 Index = First; Index < End; ++Index)
		{
			const float* Values = &Many[Index * ManyStride];
			Transforms.Emplace(FRotator(0.0, Values[3], 0.0), FVector(Values[0], Values[1], Values[2]), FVector(Values[4]));
		}
		Component.bAutoRebuildTreeOnInstanceChanges = false;
		Component.AddInstances(Transforms, false, false, false);
		for (int32 Index = First; Index < End; ++Index)
		{
			Component.SetCustomDataValue(Index, 0, Many[Index * ManyStride + 5], false);
		}
	}

	FString GetFolder(FName StageId) { return TEXT("/Game/Environment") / StageId.ToString(); }
	FString GetMeshName(FName StageId, const FString& Mesh) { return FString::Printf(TEXT("SM_%s_%s"), *StageId.ToString(), *Mesh); }

	/** Flames and lamps. The large lights only stand for the moon and have no source that could glow. */
	bool IsLamp(const FRPGStageLight& Light) { return Light.Toward.IsEmpty() && (Light.Flicker > 0.f || Light.Radius <= 600.f); }

	/** The engine's plane, standing up and facing the camera, which never turns. Its picture is upright. */
	FTransform Card(const FVector& Bottom, double Width, double Height)
	{
		const FMatrix Axes(FVector(0.0, 1.0, 0.0), FVector(0.0, 0.0, -1.0), FVector(-1.0, 0.0, 0.0), FVector::ZeroVector);
		return FTransform(Axes.ToQuat(), Bottom + FVector(0.0, 0.0, Height * 0.5), FVector(Width, Height, 100.0) / 100.0);
	}
}

FRPGStageLook FRPGStageLook::Mix(const FRPGStageLook& A, const FRPGStageLook& B, float Share)
{
	FRPGStageLook Result = A;
	if (Share <= 0.f)
	{
		return Result;
	}
	for (float FRPGStageLook::* const Value : { &FRPGStageLook::MoonPitch, &FRPGStageLook::MoonYaw, &FRPGStageLook::Moon, &FRPGStageLook::Fill, &FRPGStageLook::Sky,
		&FRPGStageLook::Exposure, &FRPGStageLook::Haze, &FRPGStageLook::MoonShafts, &FRPGStageLook::Bloom, &FRPGStageLook::LensFlare, &FRPGStageLook::Vignette, &FRPGStageLook::Blur, &FRPGStageLook::Saturation, &FRPGStageLook::Contrast, &FRPGStageLook::Canopy, &FRPGStageLook::CanopySize, &FRPGStageLook::CanopyOpen })
	{
		Result.*Value = FMath::Lerp(A.*Value, B.*Value, Share);
	}
	for (TArray<double> FRPGStageLook::* const Color : { &FRPGStageLook::MoonColor, &FRPGStageLook::HazeColor, &FRPGStageLook::ShadowTint, &FRPGStageLook::LightTint, &FRPGStageLook::FillColor, &FRPGStageLook::SkyColor })
	{
		const TArray<double>& From = A.*Color;
		const TArray<double>& To = B.*Color;
		for (int32 Index = 0; Index < From.Num() && From.Num() == To.Num(); ++Index)
		{
			(Result.*Color)[Index] = FMath::Lerp(From[Index], To[Index], static_cast<double>(Share));
		}
	}
	return Result;
}

bool FRPGStageData::Load(FName ZoneId, FRPGStageData& Out)
{
	const FString Path = URPGDataSubsystem::FindStageFile(ZoneId);
	FString Text;
	if (Path.IsEmpty() || !FFileHelper::LoadFileToString(Text, *Path))
	{
		return false;
	}
	FText Reason;
	if (!FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Out, 0, 0, false, &Reason))
	{
		UE_LOG(LogRPG, Error, TEXT("%s: %s"), *Path, *Reason.ToString());
		return false;
	}
	return Out.Parts.Num() > 0 || Out.Grey;
}

TArray<FSoftObjectPath> FRPGStageBuilder::ListAssets(const FRPGStageData& Data, FName StageId)
{
	using namespace RPGStage;

	TSet<FString> Names;
	for (const FString& Part : Data.Parts)
	{
		Names.Add(GetFolder(StageId) / GetMeshName(StageId, Part));
	}
	for (const FRPGStageInstance& Instance : Data.Instances)
	{
		Names.Add(GetFolder(StageId) / GetMeshName(StageId, Instance.Mesh));
	}
	for (const TCHAR* Shared : { TEXT("MPC_Stage"), TEXT("MI_fx_flame"), TEXT("MI_fx_smoke") })
	{
		Names.Add(FString(SharedMaterials) / Shared);
	}
	TArray<FSoftObjectPath> Paths;
	for (const FString& Package : Names)
	{
		if (FPackageName::DoesPackageExist(Package))
		{
			Paths.Emplace(FString::Printf(TEXT("%s.%s"), *Package, *FPackageName::GetShortName(Package)));
		}
	}
	return Paths;
}

void FRPGStageBuilder::Build(AActor& Owner, const TSharedRef<const FRPGStageData>& Data, FName StageId, FComponents& OutComponents)
{
	if (ARPGFXField* Field = ARPGFXField::Get(&Owner))
	{
		Field->ClearAmbient();
	}
	Begin(Owner, Data, StageId, FRPGStageSite());
	Advance(OutComponents, UE_DOUBLE_BIG_NUMBER);
}

void FRPGStageBuilder::Begin(AActor& Owner, const TSharedRef<const FRPGStageData>& Data, FName StageId, const FRPGStageSite& InSite)
{
	using namespace RPGStage;

	Reset();
	Zone = &Owner;
	Site = InSite;
	Values = LoadStageAsset<UMaterialParameterCollection>(SharedMaterials, TEXT("MPC_Stage"));
	const FString Folder = GetFolder(StageId);

	if (Site.bGreyBoxes)
	{
		Steps.Add([Data](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildGreyBoxes(*Data, Out); });
	}
	for (const FString& Part : Data->Parts)
	{
		Steps.Add([Mesh = Folder / GetMeshName(StageId, Part), Part](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildPart(Mesh, Part, Out); });
	}

	TMap<FString, TArray<FTransform>> Props;
	int32 Plants = 0;
	for (int32 Index = 0; Index < Data->Instances.Num(); ++Index)
	{
		const FRPGStageInstance& Instance = Data->Instances[Index];
		const int32 Count = Instance.Many.Num() / ManyStride;
		if (Count == 0)
		{
			Props.FindOrAdd(Instance.Mesh).Emplace(FRotator(0.0, Instance.Yaw, 0.0), ToVector(Instance.At), FVector(Instance.Scale));
			continue;
		}
		Plants += Count;
		Steps.Add([Data, Index, Folder, Name = GetMeshName(StageId, Instance.Mesh)](FRPGStageBuilder& Self, FComponents& Out)
		{
			Self.Strewn.Reset();
			if (UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(Folder, Name))
			{
				UHierarchicalInstancedStaticMeshComponent* Component = CreateMany(*Self.Zone, *Mesh, Data->Instances[Index]);
				Component->SetRelativeLocation(Self.Site.Origin);
				Self.AddComponent(Component, Out);
				Self.Strewn = Component;
			}
		});
		for (int32 First = 0; First < Count; First += ManyAtOnce)
		{
			Steps.Add([Data, Index, First, bLast = First + ManyAtOnce >= Count](FRPGStageBuilder& Self, FComponents& Out)
			{
				if (UHierarchicalInstancedStaticMeshComponent* Component = Self.Strewn.Get())
				{
					AddMany(*Component, Data->Instances[Index].Many, First, ManyAtOnce);
					if (bLast)
					{
						Component->BuildTreeIfOutdated(true, true);
						Component->MarkRenderStateDirty();
					}
				}
			});
		}
	}
	for (TPair<FString, TArray<FTransform>>& Prop : Props)
	{
		Steps.Add([Mesh = Folder / GetMeshName(StageId, Prop.Key), Places = MoveTemp(Prop.Value)](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildProps(Mesh, Places, Out); });
	}

	if (Site.bWalls)
	{
		for (int32 Index = 0; Index < Data->Blockers.Num(); ++Index)
		{
			Steps.Add([Data, Index](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildBlocker(Data->Blockers[Index], Out); });
		}
	}
	for (int32 Index = 0; Index < Data->Lights.Num(); ++Index)
	{
		Steps.Add([Data, Index](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildLight(*Data, Data->Lights[Index], Out); });
	}
	for (int32 Index = 0; Index < Data->Lights.Num(); ++Index)
	{
		if (IsLamp(Data->Lights[Index]) && Data->Look.Halos > 0.f)
		{
			Steps.Add([Data, Index](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildHalo(*Data, Data->Lights[Index]); });
		}
	}
	Steps.Add([Data](FRPGStageBuilder& Self, FComponents& Out)
	{
		if (ARPGFXField* Field = ARPGFXField::Get(Self.Zone.Get()))
		{
			Self.AddLife(*Field, *Data);
		}
	});
	for (int32 Index = 0; Index < Data->Effects.Num(); ++Index)
	{
		Steps.Add([Data, Index](FRPGStageBuilder& Self, FComponents& Out) { Self.BuildEffect(*Data, Data->Effects[Index], Out); });
	}
	if (Data->Ritual.Num() == 2)
	{
		Steps.Add([Data](FRPGStageBuilder& Self, FComponents& Out)
		{
			if (ARPGFXField* Field = ARPGFXField::Get(Self.Zone.Get()))
			{
				FRPGFXAmbientArea Area;
				Area.Kind = ERPGFXAmbient::Fog;
				Area.Center = FVector(Data->Ritual[0], Data->Ritual[1], 30.0);
				Area.Extent = FVector(800.0, 1100.0, 12.0);
				Area.Count = 10;
				Self.AddAmbient(*Field, Area);
				Area.Kind = ERPGFXAmbient::Dust;
				Area.Center.Z = 200.0;
				Area.Extent = FVector(900.0, 1300.0, 200.0);
				Area.Count = 40;
				Self.AddAmbient(*Field, Area);
			}
		});
	}

	// Who frightens the crows
	const FRPGEncounterData& Encounter = Data->Encounter;
	const FVector2D Shift(Site.Origin);
	if (Encounter.IsPath())
	{
		for (int32 Index = 0; Index <= Encounter.Fights.Num(); ++Index)
		{
			const FRPGFight& Fight = Encounter.GetFight(Index);
			Alarms.Add({ FRPGEncounterData::ToBox(Fight.Trigger).ShiftBy(Shift), FRPGEncounterData::ToBox(Fight.Court).ExpandBy(500.0).ShiftBy(Shift) });
		}
	}
	else if (Encounter.Waves.Num() > 0)
	{
		constexpr double Far = 100000.0;
		const FBox2D Court(FVector2D(Site.Weather.bIsValid ? Site.Weather.Min.X : -Far, Encounter.StartY + Shift.Y), Site.Weather.bIsValid ? Site.Weather.Max : FVector2D(Far, Far));
		Alarms.Add({ Court, Court });
	}
	UE_CLOG(Data->Parts.Num() > 0 || Data->Grey, LogRPG, Log, TEXT("Building stage %s in %d steps: %d parts, %d kinds of props, %d plants, %d lights"), *StageId.ToString(), Steps.Num(), Data->Parts.Num(), Props.Num(), Plants,
		Data->Lights.Num());
}

bool FRPGStageBuilder::Advance(FComponents& OutComponents, double Seconds)
{
	const double End = FPlatformTime::Seconds() + Seconds;
	while (NextStep < Steps.Num() && Zone.IsValid())
	{
		// Kept here, so that it lives while it runs.
		const FStep Step = MoveTemp(Steps[NextStep++]);
		Step(*this, OutComponents);
		if (FPlatformTime::Seconds() >= End)
		{
			break;
		}
	}
	if (NextStep < Steps.Num())
	{
		return false;
	}
	Steps.Reset();
	NextStep = 0;
	return true;
}

// --- Steps -----------------------------------------------------------------------------------------------------------

void FRPGStageBuilder::AddComponent(USceneComponent* Component, FComponents& Out) const
{
	Component->SetMobility(EComponentMobility::Movable);
	Component->SetupAttachment(Zone->GetRootComponent());
	Component->RegisterComponent();
	Out.Add(Component);
}

void FRPGStageBuilder::AddAmbient(ARPGFXField& Field, const FRPGFXAmbientArea& Area)
{
	FRPGFXAmbientArea Moved = Area;
	if (!Moved.bAroundView)
	{
		Moved.Center += Site.Origin;
	}
	if (Moved.Within.bIsValid)
	{
		Moved.Within = Moved.Within.ShiftBy(FVector2D(Site.Origin));
	}
	if (Site.Weather.bIsValid && Moved.bAroundView)
	{
		const FBox2D Shared = Moved.Within.bIsValid ? Moved.Within.Overlap(Site.Weather) : Site.Weather;
		if (!Shared.bIsValid)
		{
			return;
		}
		Moved.Within = Shared;
	}
	Ambients.Add(Field.AddAmbient(Moved));
}

void FRPGStageBuilder::BuildPart(const FString& MeshName, const FString& Part, FComponents& Out)
{
	using namespace RPGStage;

	UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(FPackageName::GetLongPackagePath(MeshName), FPackageName::GetShortName(MeshName));
	if (!Mesh)
	{
		UE_LOG(LogRPG, Warning, TEXT("Stage part %s has not been imported"), *MeshName);
		return;
	}
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(Zone.Get());
	Component->SetStaticMesh(Mesh);
	Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Component->SetCanEverAffectNavigation(false);
	Component->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
	if (Part.StartsWith(TEXT("River")))
	{
		// The water asks for the closest surface to know where its shore is, and must not find itself.
		Component->bAffectDistanceFieldLighting = false;
	}
	Component->SetRelativeLocation(Site.Origin);
	AddComponent(Component, Out);
	Parts.Add(Part, Component);
	if (Part == TEXT("Decals"))
	{
		Circle = Component->CreateDynamicMaterialInstance(0);
	}
}

void FRPGStageBuilder::BuildProps(const FString& MeshName, const TArray<FTransform>& Places, FComponents& Out)
{
	using namespace RPGStage;

	if (UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(FPackageName::GetLongPackagePath(MeshName), FPackageName::GetShortName(MeshName)))
	{
		UInstancedStaticMeshComponent* Component = NewObject<UInstancedStaticMeshComponent>(Zone.Get());
		Component->SetStaticMesh(Mesh);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCanEverAffectNavigation(false);
		// Without this the wind would draw every shadow of the stage anew in every frame.
		Component->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
		Component->SetRelativeLocation(Site.Origin);
		AddComponent(Component, Out);
		Component->AddInstances(Places, false, false);
	}
}

void FRPGStageBuilder::BuildBlocker(const FRPGStageBlocker& Blocker, FComponents& Out)
{
	if (Blocker.Min.Num() != 2 || Blocker.Max.Num() != 2)
	{
		return;
	}
	constexpr double Height = 1500.0;
	UBoxComponent* Box = NewObject<UBoxComponent>(Zone.Get());
	Box->SetBoxExtent(FVector(Blocker.Max[0] - Blocker.Min[0], Blocker.Max[1] - Blocker.Min[1], Height) * 0.5, false);
	Box->SetRelativeLocation(Site.Origin + FVector((Blocker.Max[0] + Blocker.Min[0]) * 0.5, (Blocker.Max[1] + Blocker.Min[1]) * 0.5, Height * 0.5 - 50.0));
	Box->SetCollisionObjectType(ECC_WorldStatic);
	Box->SetCollisionResponseToAllChannels(ECR_Block);
	Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Box->SetCanEverAffectNavigation(false);
	AddComponent(Box, Out);
}

void FRPGStageBuilder::BuildLight(const FRPGStageData& Data, const FRPGStageLight& Light, FComponents& Out)
{
	using namespace RPGStage;

	// The last sun of the evening, which stands low behind a ruin, or whatever else shines through a gap.
	USpotLightComponent* const Beam = Light.Toward.Num() == 3 ? NewObject<USpotLightComponent>(Zone.Get()) : nullptr;
	UPointLightComponent* Component = Beam ? Beam : NewObject<UPointLightComponent>(Zone.Get());
	Component->SetRelativeLocation(Site.Origin + ToVector(Light.At));
	if (Beam)
	{
		Beam->SetRelativeRotation((ToVector(Light.Toward) - ToVector(Light.At)).Rotation());
		Beam->SetOuterConeAngle(Light.Cone);
		Beam->SetInnerConeAngle(Light.Cone * 0.72f);
	}
	Component->SetIntensityUnits(ELightUnits::Candelas);
	const float Candelas = Light.Candelas * (IsLamp(Light) ? Data.Look.Lamps : 1.f);
	Component->SetIntensity(Candelas);
	Component->SetLightColor(ToColor(Light.Color));
	Component->SetAttenuationRadius(Light.Radius);
	Component->SetSourceRadius(Beam ? 14.f : 9.f);
	Component->SetCastShadows(Light.Shadows);
	// A beam is seen in the air, all the way from the gap to the ground.
	Component->SetVolumetricScatteringIntensity(Data.Look.LightShafts * (Beam ? 0.55f : 1.f));
	AddComponent(Component, Out);
	if (Light.Tag == TEXT("ritual"))
	{
		CircleLight = Component;
	}
	if (Light.Flicker > 0.f)
	{
		Flames.Add({ Component, Candelas, Light.Flicker, Flames.Num() * 17.3f });
	}
}

void FRPGStageBuilder::BuildHalo(const FRPGStageData& Data, const FRPGStageLight& Light)
{
	using namespace RPGStage;

	if (ARPGFXField* Field = ARPGFXField::Get(Zone.Get()))
	{
		const FLinearColor Tint = ToColor(Light.Color);
		FRPGFXAmbientArea Area;
		Area.Kind = ERPGFXAmbient::Halo;
		Area.Center = ToVector(Light.At);
		Area.Extent = FVector::ZeroVector;
		Area.Wind = FVector::ZeroVector;
		Area.Count = 2;
		Area.Scale = FMath::Clamp(Light.Radius / 700.f, 0.35f, 1.3f);
		Area.Tint = Tint / FMath::Max(0.01f, Tint.GetMax());
		Area.Opacity = Data.Look.Halos * FMath::Clamp(Light.Candelas / 20.f, 0.35f, 1.f);
		AddAmbient(*Field, Area);
	}
}

void FRPGStageBuilder::AddCard(UMaterialInterface* Material, const FVector& Bottom, double Width, double Height, const FLinearColor& Color, float Opacity, FComponents& Out)
{
	if (!Material)
	{
		return;
	}
	UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(Zone.Get());
	Component->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane")));
	Component->SetMaterial(0, Material);
	Component->SetRelativeTransform(RPGStage::Card(Site.Origin + Bottom, Width, Height));
	Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Component->SetCastShadow(false);
	Component->SetVisibleInRayTracing(false);
	AddComponent(Component, Out);
	if (UMaterialInstanceDynamic* Dynamic = Component->CreateDynamicMaterialInstance(0))
	{
		Dynamic->SetVectorParameterValue(TEXT("Color"), Color);
		Dynamic->SetScalarParameterValue(TEXT("Offset"), FMath::Frac(++CardSeed * 0.618f));
		if (Opacity > 0.f)
		{
			Dynamic->SetScalarParameterValue(TEXT("Opacity"), Opacity);
		}
	}
}

void FRPGStageBuilder::BuildEffect(const FRPGStageData& Data, const FRPGStageEffect& Effect, FComponents& Out)
{
	using namespace RPGStage;

	UMaterialInterface* FlameMaterial = LoadStageAsset<UMaterialInterface>(SharedMaterials, TEXT("MI_fx_flame"));
	UMaterialInterface* SmokeMaterial = LoadStageAsset<UMaterialInterface>(SharedMaterials, TEXT("MI_fx_smoke"));
	// The shared sprite field draws embers, fog and dust. Without its textures, mist falls back to a card.
	ARPGFXField* Field = ARPGFXField::Get(Zone.Get());
	const auto AddDrift = [this, Field](ERPGFXAmbient Kind, const FVector& Center, const FVector& Extent, int32 Count, float Scale)
	{
		if (Field)
		{
			FRPGFXAmbientArea Area;
			Area.Kind = Kind;
			Area.Center = Center;
			Area.Extent = Extent;
			Area.Count = Count;
			Area.Scale = Scale;
			AddAmbient(*Field, Area);
		}
	};

	const FVector At = ToVector(Effect.At);
	const FLinearColor Color = ToColor(Effect.Color);
	if (Effect.Kind == TEXT("flame"))
	{
		// A tall tongue between two short ones fills the whole bowl.
		AddCard(FlameMaterial, At + FVector(6.0, -0.17 * Effect.Size, 0.0), Effect.Size * 0.8, Effect.Size * 0.72, Color, 0.f, Out);
		AddCard(FlameMaterial, At + FVector(4.0, 0.18 * Effect.Size, 0.0), Effect.Size * 0.8, Effect.Size * 0.66, Color, 0.f, Out);
		AddCard(FlameMaterial, At, Effect.Size, Effect.Size * 1.08, Color, 0.f, Out);
		AddDrift(ERPGFXAmbient::Embers, At + FVector(0.0, 0.0, 130.0), FVector(45.0, 45.0, 110.0), 6, 0.8f);
	}
	else if (Effect.Kind == TEXT("smoke"))
	{
		for (int32 Puff = 0; Puff < 4; ++Puff)
		{
			const double Size = Effect.Size * (0.6 + 0.35 * Puff);
			AddCard(SmokeMaterial, At + FVector(0.0, Puff * Puff * 14.0, Puff * Effect.Size * 0.42 - Size * 0.2), Size, Size, Color, 0.34f - 0.07f * Puff, Out);
		}
	}
	else
	{
		AddCard(SmokeMaterial, At - FVector(0.0, 0.0, Effect.Size * 0.25), Effect.Size * 1.9, Effect.Size * 0.6, Color, 0.14f, Out);
		AddDrift(ERPGFXAmbient::Fog, At, FVector(320.0, 320.0, 30.0), 5, 1.2f);
		if (Field && Data.Look.Motes > 0.f)
		{
			FRPGFXAmbientArea Area;
			Area.Kind = ERPGFXAmbient::Dust;
			Area.Center = FVector(At.X, At.Y, 160.0);
			Area.Extent = FVector(620.0, 620.0, 130.0);
			Area.Count = FMath::RoundToInt32(12.f * Data.Look.Motes);
			Area.Scale = 1.1f;
			Area.Tint = ToColor(Data.Look.MoteColor);
			AddAmbient(*Field, Area);
		}
	}
}

void FRPGStageBuilder::BuildGreyBoxes(const FRPGStageData& Data, FComponents& Out)
{
	using namespace RPGStage;

	UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	UMaterialInterface* Surface = LoadStageAsset<UMaterialInterface>(TEXT("/Game/Materials"), TEXT("M_RPG_Surface"));
	if (!Surface)
	{
		Surface = LoadObject<UMaterialInterface>(nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	}
	const auto AddBoxes = [&](const TArray<FTransform>& Boxes, const FLinearColor& Color)
	{
		UInstancedStaticMeshComponent* Component = NewObject<UInstancedStaticMeshComponent>(Zone.Get());
		Component->SetStaticMesh(Cube);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCanEverAffectNavigation(false);
		Component->SetRelativeLocation(Site.Origin);
		if (UMaterialInstanceDynamic* Material = Component->CreateDynamicMaterialInstance(0, Surface))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
			Material->SetScalarParameterValue(TEXT("Roughness"), 0.95f);
		}
		AddComponent(Component, Out);
		Component->AddInstances(Boxes, false, false);
	};

	constexpr double WallHeight = 90.0;
	constexpr double FloorDepth = 20.0;
	TArray<FTransform> Floors;
	for (int32 First = 0; First + 3 < Data.Floors.Num(); First += 4)
	{
		const FBox2D Area = FRPGEncounterData::ToBox(Data.Floors, First);
		// Each a little lower than the one before, because they overlap.
		Floors.Emplace(FRotator::ZeroRotator, FVector(Area.GetCenter(), -FloorDepth * 0.5 - First * 0.05), FVector(Area.GetSize().X, Area.GetSize().Y, FloorDepth) / 100.0);
	}
	TArray<FTransform> Walls;
	for (const FRPGStageBlocker& Blocker : Data.Blockers)
	{
		const FBox2D Area(FRPGEncounterData::ToPoint(Blocker.Min), FRPGEncounterData::ToPoint(Blocker.Max));
		Walls.Emplace(FRotator::ZeroRotator, FVector(Area.GetCenter(), WallHeight * 0.5), FVector(Area.GetSize().X, Area.GetSize().Y, WallHeight) / 100.0);
	}
	AddBoxes(Floors, FLinearColor(0.045f, 0.035f, 0.032f));
	AddBoxes(Walls, FLinearColor(0.09f, 0.085f, 0.09f));
}

void FRPGStageBuilder::AddLife(ARPGFXField& Field, const FRPGStageData& Data)
{
	using namespace RPGStage;

	const FRPGStageLook& Look = Data.Look;
	const FVector Wind = ToVector(Look.Wind);

	struct FKind
	{
		const TCHAR* Name;
		ERPGFXAmbient Kind;
		/** Between which heights they appear. */
		double Low;
		double High;
	};
	static const FKind Kinds[] =
	{
		{ TEXT("Leaves"), ERPGFXAmbient::Leaves, 120.0, 560.0 }, { TEXT("Ash"), ERPGFXAmbient::Ash, 60.0, 420.0 }, { TEXT("Fireflies"), ERPGFXAmbient::Fireflies, 30.0, 170.0 },
		{ TEXT("Drips"), ERPGFXAmbient::Drips, 260.0, 460.0 }, { TEXT("Mist"), ERPGFXAmbient::Mist, 12.0, 34.0 }
	};
	for (const FRPGStageLife& Life : Look.Life)
	{
		const FKind* Kind = Algo::FindByPredicate(Kinds, [&Life](const FKind& Candidate) { return Life.Kind == Candidate.Name; });
		if (!Kind)
		{
			UE_LOG(LogRPG, Warning, TEXT("Life of a stage knows no %s"), *Life.Kind);
			continue;
		}
		FRPGFXAmbientArea Area;
		Area.Kind = Kind->Kind;
		Area.bAroundView = true;
		Area.Center = FVector(150.0, 0.0, (Kind->Low + Kind->High) * 0.5);
		Area.Extent = FVector(1350.0, 1250.0, (Kind->High - Kind->Low) * 0.5);
		Area.Count = Life.Count;
		Area.Scale = Life.Scale;
		Area.Opacity = Life.Opacity;
		Area.Tint = ToColor(Life.Color);
		Area.Wind = Wind;
		if (Life.Blood)
		{
			Area.bOwnRamp = true;
			Area.Ramp = ERPGFXRamp::Blood;
		}
		if (Life.Area.Num() == 4)
		{
			Area.Within = FRPGEncounterData::ToBox(Life.Area);
		}
		AddAmbient(Field, Area);
	}

	// Lanterns: warm lights that flicker and have no open flame next to them
	for (const FRPGStageLight& Light : Data.Lights)
	{
		const FVector At = ToVector(Light.At);
		const FLinearColor Color = ToColor(Light.Color);
		const bool bFire = Data.Effects.ContainsByPredicate([&At](const FRPGStageEffect& Effect)
		{
			return Effect.Kind == TEXT("flame") && FVector::DistSquared2D(ToVector(Effect.At), At) < FMath::Square(160.0);
		});
		if (bFire || Light.Flicker <= 0.f || Light.Candelas < 5.f || Color.R < Color.B * 2.f || Color.G < 0.3f)
		{
			continue;
		}
		FRPGFXAmbientArea Area;
		Area.Center = At;
		Area.Extent = FVector(6.0, 10.0, 22.0);
		Area.Wind = FVector::ZeroVector;
		Area.Kind = ERPGFXAmbient::Moths;
		Area.Count = FMath::RoundToInt32(3.f * Look.Moths);
		if (Area.Count > 0)
		{
			AddAmbient(Field, Area);
		}
		if (Look.Sparks > 0.f)
		{
			Area.Kind = ERPGFXAmbient::Sparks;
			Area.Count = 1;
			Area.Scale = 0.8f + 0.2f * Look.Sparks;
			Area.Opacity = FMath::Min(1.f, Look.Sparks);
			AddAmbient(Field, Area);
		}
	}

	// The same crows every time, so that a picture can be repeated
	FRandomStream Random(7);
	for (const FRPGStageInstance& Instance : Data.Instances)
	{
		const FPerch* Perch = Instance.Many.IsEmpty() ? Algo::FindByPredicate(Perches, [&Instance](const FPerch& Candidate) { return Instance.Mesh.StartsWith(Candidate.Mesh); }) : nullptr;
		if (!Perch || Random.FRand() >= Perch->Chance * Look.Crows)
		{
			continue;
		}
		FRPGFXAmbientArea Area;
		Area.Kind = ERPGFXAmbient::Crows;
		Area.Center = ToVector(Instance.At) + FVector(0.0, 0.0, Perch->Height * Instance.Scale);
		Area.Extent = FVector(Perch->Spread, Perch->Spread, 0.0);
		Area.Count = Random.RandRange(1, Perch->Count);
		AddAmbient(Field, Area);
	}
}

void FRPGStageBuilder::ListWaters(TArray<FBox>& Out) const
{
	for (const TPair<FString, TWeakObjectPtr<UStaticMeshComponent>>& Part : Parts)
	{
		if (Part.Value.IsValid() && (Part.Key.StartsWith(TEXT("River")) || Part.Key.StartsWith(TEXT("Moat"))))
		{
			Out.Add(Part.Value->Bounds.GetBox());
		}
	}
}

void FRPGStageBuilder::HidePart(const FString& Part)
{
	UPrimitiveComponent* Component = Part.IsEmpty() ? nullptr : Parts.FindRef(Part).Get();
	if (Component && Component->IsVisible())
	{
		Component->SetVisibility(false);
	}
}

void FRPGStageBuilder::Reset()
{
	if (Ambients.Num() > 0 && Zone.IsValid() && Zone->GetWorld() && !Zone->GetWorld()->bIsTearingDown)
	{
		if (ARPGFXField* Field = ARPGFXField::Get(Zone.Get()))
		{
			for (const int32 Id : Ambients)
			{
				Field->RemoveAmbient(Id);
			}
		}
	}
	Ambients.Reset();
	Steps.Reset();
	NextStep = 0;
	CardSeed = 0;
	Strewn.Reset();
	Site = FRPGStageSite();
	Flames.Reset();
	Parts.Reset();
	Circle.Reset();
	CircleLight.Reset();
	Zone.Reset();
	Values.Reset();
	Alarms.Reset();
}

void FRPGStageBuilder::Tick(double Time)
{
	UWorld* World = Zone.IsValid() ? Zone->GetWorld() : nullptr;
	const APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	const APawn* Player = Controller ? Controller->GetPawn() : nullptr;
	if (Player)
	{
		const FVector2D Place(Player->GetActorLocation());
		for (int32 Index = Alarms.Num() - 1; Index >= 0; --Index)
		{
			if (Alarms[Index].Trigger.bIsValid && Alarms[Index].Trigger.IsInsideOrOn(Place))
			{
				if (ARPGFXField* Field = ARPGFXField::Get(Player))
				{
					Field->Startle(Alarms[Index].Court);
				}
				Alarms.RemoveAt(Index);
			}
		}
	}
	if (Player && Values.IsValid())
	{
		if (UMaterialParameterCollectionInstance* Collection = World->GetParameterCollectionInstance(Values.Get()))
		{
			const FVector Place = Player->GetActorLocation();
			Collection->SetVectorParameterValue(TEXT("Player"), FLinearColor(Place.X, Place.Y, Place.Z, RPGStage::PlantReach));
		}
	}
	for (const FFlame& Flame : Flames)
	{
		if (UPointLightComponent* Light = Flame.Light.Get())
		{
			const float Dance = FMath::PerlinNoise1D(Time * 7.0 + Flame.Phase) + 0.5f * FMath::PerlinNoise1D(Time * 17.0 + Flame.Phase * 3.0);
			Light->SetIntensity(Flame.Candelas * (1.f + Flame.Flicker * Dance));
		}
	}
}
