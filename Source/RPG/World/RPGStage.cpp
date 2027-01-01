#include "World/RPGStage.h"

#include "Algo/Find.h"
#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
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

	/** Numbers for each model in FRPGStageInstance::Many. */
	constexpr int32 ManyStride = 6;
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

	void FillMany(UHierarchicalInstancedStaticMeshComponent& Component, const TArray<float>& Many)
	{
		const int32 Count = Many.Num() / ManyStride;
		TArray<FTransform> Transforms;
		Transforms.Reserve(Count);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const float* Values = &Many[Index * ManyStride];
			Transforms.Emplace(FRotator(0.0, Values[3], 0.0), FVector(Values[0], Values[1], Values[2]), FVector(Values[4]));
		}
		// The tree is built once, when everything is there.
		Component.bAutoRebuildTreeOnInstanceChanges = false;
		Component.AddInstances(Transforms, false, true, false);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Component.SetCustomDataValue(Index, 0, Many[Index * ManyStride + 5], false);
		}
		Component.BuildTreeIfOutdated(true, true);
		Component.MarkRenderStateDirty();
	}

	/** The engine's plane, standing up and facing the camera, which never turns. Its picture is upright. */
	FTransform Card(const FVector& Bottom, double Width, double Height)
	{
		const FMatrix Axes(FVector(0.0, 1.0, 0.0), FVector(0.0, 0.0, -1.0), FVector(-1.0, 0.0, 0.0), FVector::ZeroVector);
		return FTransform(Axes.ToQuat(), Bottom + FVector(0.0, 0.0, Height * 0.5), FVector(Width, Height, 100.0) / 100.0);
	}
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

void FRPGStageBuilder::Build(AActor& Owner, const FRPGStageData& Data, FName ZoneId, TArray<TObjectPtr<USceneComponent>>& OutComponents)
{
	using namespace RPGStage;

	const FString Folder = TEXT("/Game/Environment") / ZoneId.ToString();
	const FString Prefix = FString::Printf(TEXT("SM_%s_"), *ZoneId.ToString());
	USceneComponent* Root = Owner.GetRootComponent();
	Reset();
	Zone = &Owner;
	Values = LoadStageAsset<UMaterialParameterCollection>(SharedMaterials, TEXT("MPC_Stage"));

	const auto Add = [&](USceneComponent* Component)
	{
		Component->SetMobility(EComponentMobility::Movable);
		Component->SetupAttachment(Root);
		Component->RegisterComponent();
		OutComponents.Add(Component);
	};

	for (const FString& Part : Data.Parts)
	{
		UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(Folder, Prefix + Part);
		if (!Mesh)
		{
			UE_LOG(LogRPG, Warning, TEXT("Stage part %s%s has not been imported"), *Prefix, *Part);
			continue;
		}
		UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(&Owner);
		Component->SetStaticMesh(Mesh);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCanEverAffectNavigation(false);
		Component->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
		if (Part.StartsWith(TEXT("River")))
		{
			// The water asks for the closest surface to know where its shore is, and must not find itself.
			Component->bAffectDistanceFieldLighting = false;
		}
		Add(Component);
		Parts.Add(Part, Component);
		if (Part == TEXT("Decals"))
		{
			Circle = Component->CreateDynamicMaterialInstance(0);
		}
	}

	TMap<FString, TArray<FTransform>> Props;
	int32 Strewn = 0;
	for (const FRPGStageInstance& Instance : Data.Instances)
	{
		if (Instance.Many.Num() >= ManyStride)
		{
			if (UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(Folder, Prefix + Instance.Mesh))
			{
				UHierarchicalInstancedStaticMeshComponent* Component = CreateMany(Owner, *Mesh, Instance);
				Add(Component);
				FillMany(*Component, Instance.Many);
				Strewn += Instance.Many.Num() / ManyStride;
			}
			continue;
		}
		Props.FindOrAdd(Instance.Mesh).Emplace(FRotator(0.0, Instance.Yaw, 0.0), ToVector(Instance.At), FVector(Instance.Scale));
	}
	for (const TPair<FString, TArray<FTransform>>& Prop : Props)
	{
		if (UStaticMesh* Mesh = LoadStageAsset<UStaticMesh>(Folder, Prefix + Prop.Key))
		{
			UInstancedStaticMeshComponent* Component = NewObject<UInstancedStaticMeshComponent>(&Owner);
			Component->SetStaticMesh(Mesh);
			Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Component->SetCanEverAffectNavigation(false);
			// Without this the wind would draw every shadow of the stage anew in every frame.
			Component->ShadowCacheInvalidationBehavior = EShadowCacheInvalidationBehavior::Rigid;
			Add(Component);
			Component->AddInstances(Prop.Value, false, true);
		}
	}

	for (const FRPGStageBlocker& Blocker : Data.Blockers)
	{
		if (Blocker.Min.Num() != 2 || Blocker.Max.Num() != 2)
		{
			continue;
		}
		constexpr double Height = 1500.0;
		UBoxComponent* Box = NewObject<UBoxComponent>(&Owner);
		Box->SetBoxExtent(FVector(Blocker.Max[0] - Blocker.Min[0], Blocker.Max[1] - Blocker.Min[1], Height) * 0.5, false);
		Box->SetRelativeLocation(FVector((Blocker.Max[0] + Blocker.Min[0]) * 0.5, (Blocker.Max[1] + Blocker.Min[1]) * 0.5, Height * 0.5 - 50.0));
		Box->SetCollisionObjectType(ECC_WorldStatic);
		Box->SetCollisionResponseToAllChannels(ECR_Block);
		Box->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
		Box->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Box->SetCanEverAffectNavigation(false);
		Add(Box);
	}

	// Flames and lamps. The large lights only stand for the moon and have no source that could glow.
	const auto IsLamp = [](const FRPGStageLight& Light) { return Light.Flicker > 0.f || Light.Radius <= 600.f; };
	for (const FRPGStageLight& Light : Data.Lights)
	{
		UPointLightComponent* Component = NewObject<UPointLightComponent>(&Owner);
		Component->SetRelativeLocation(ToVector(Light.At));
		Component->SetIntensityUnits(ELightUnits::Candelas);
		const float Candelas = Light.Candelas * (IsLamp(Light) ? Data.Look.Lamps : 1.f);
		Component->SetIntensity(Candelas);
		Component->SetLightColor(ToColor(Light.Color));
		Component->SetAttenuationRadius(Light.Radius);
		Component->SetSourceRadius(9.f);
		Component->SetCastShadows(Light.Shadows);
		Component->SetVolumetricScatteringIntensity(Data.Look.LightShafts);
		Add(Component);
		if (Light.Tag == TEXT("ritual"))
		{
			CircleLight = Component;
		}
		if (Light.Flicker > 0.f)
		{
			Flames.Add({ Component, Candelas, Light.Flicker, Flames.Num() * 17.3f });
		}
	}

	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* FlameMaterial = LoadStageAsset<UMaterialInterface>(SharedMaterials, TEXT("MI_fx_flame"));
	UMaterialInterface* SmokeMaterial = LoadStageAsset<UMaterialInterface>(SharedMaterials, TEXT("MI_fx_smoke"));
	// The shared sprite field draws embers, fog and dust. Without its textures, mist falls back to a card.
	ARPGFXField* Field = ARPGFXField::Get(&Owner);
	const auto AddAmbient = [Field](ERPGFXAmbient Kind, const FVector& Center, const FVector& Extent, int32 Count, float Scale)
	{
		if (Field)
		{
			FRPGFXAmbientArea Area;
			Area.Kind = Kind;
			Area.Center = Center;
			Area.Extent = Extent;
			Area.Count = Count;
			Area.Scale = Scale;
			Field->AddAmbient(Area);
		}
	};
	if (Field)
	{
		Field->ClearAmbient();
	}

	if (Field && Data.Look.Halos > 0.f)
	{
		for (const FRPGStageLight& Light : Data.Lights)
		{
			if (!IsLamp(Light))
			{
				continue;
			}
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
			Field->AddAmbient(Area);
		}
	}

	if (Field)
	{
		AddLife(*Field, Data);
	}
	if (Data.Encounter.IsPath())
	{
		for (int32 Index = 0; Index <= Data.Encounter.Fights.Num(); ++Index)
		{
			const FRPGFight& Fight = Data.Encounter.GetFight(Index);
			Alarms.Add({ FRPGEncounterData::ToBox(Fight.Trigger), FRPGEncounterData::ToBox(Fight.Court).ExpandBy(500.0) });
		}
	}
	else if (Data.Encounter.Waves.Num() > 0)
	{
		constexpr double Far = 100000.0;
		const FBox2D Court(FVector2D(-Far, Data.Encounter.StartY), FVector2D(Far, Far));
		Alarms.Add({ Court, Court });
	}

	int32 Seed = 0;
	const auto AddCard = [&](UMaterialInterface* Material, const FVector& Bottom, double Width, double Height, const FLinearColor& Color, float Opacity)
	{
		if (!Material)
		{
			return;
		}
		UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(&Owner);
		Component->SetStaticMesh(Plane);
		Component->SetMaterial(0, Material);
		Component->SetRelativeTransform(Card(Bottom, Width, Height));
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetCastShadow(false);
		Component->SetVisibleInRayTracing(false);
		Add(Component);
		if (UMaterialInstanceDynamic* Dynamic = Component->CreateDynamicMaterialInstance(0))
		{
			Dynamic->SetVectorParameterValue(TEXT("Color"), Color);
			Dynamic->SetScalarParameterValue(TEXT("Offset"), FMath::Frac(++Seed * 0.618f));
			if (Opacity > 0.f)
			{
				Dynamic->SetScalarParameterValue(TEXT("Opacity"), Opacity);
			}
		}
	};
	for (const FRPGStageEffect& Effect : Data.Effects)
	{
		const FVector At = ToVector(Effect.At);
		const FLinearColor Color = ToColor(Effect.Color);
		if (Effect.Kind == TEXT("flame"))
		{
			// A tall tongue between two short ones fills the whole bowl.
			AddCard(FlameMaterial, At + FVector(6.0, -0.17 * Effect.Size, 0.0), Effect.Size * 0.8, Effect.Size * 0.72, Color, 0.f);
			AddCard(FlameMaterial, At + FVector(4.0, 0.18 * Effect.Size, 0.0), Effect.Size * 0.8, Effect.Size * 0.66, Color, 0.f);
			AddCard(FlameMaterial, At, Effect.Size, Effect.Size * 1.08, Color, 0.f);
			AddAmbient(ERPGFXAmbient::Embers, At + FVector(0.0, 0.0, 130.0), FVector(45.0, 45.0, 110.0), 6, 0.8f);
		}
		else if (Effect.Kind == TEXT("smoke"))
		{
			for (int32 Puff = 0; Puff < 4; ++Puff)
			{
				const double Size = Effect.Size * (0.6 + 0.35 * Puff);
				AddCard(SmokeMaterial, At + FVector(0.0, Puff * Puff * 14.0, Puff * Effect.Size * 0.42 - Size * 0.2), Size, Size, Color, 0.34f - 0.07f * Puff);
			}
		}
		else
		{
			AddCard(SmokeMaterial, At - FVector(0.0, 0.0, Effect.Size * 0.25), Effect.Size * 1.9, Effect.Size * 0.6, Color, 0.14f);
			AddAmbient(ERPGFXAmbient::Fog, At, FVector(320.0, 320.0, 30.0), 5, 1.2f);
			if (Field && Data.Look.Motes > 0.f)
			{
				FRPGFXAmbientArea Area;
				Area.Kind = ERPGFXAmbient::Dust;
				Area.Center = FVector(At.X, At.Y, 160.0);
				Area.Extent = FVector(620.0, 620.0, 130.0);
				Area.Count = FMath::RoundToInt32(12.f * Data.Look.Motes);
				Area.Scale = 1.1f;
				Area.Tint = ToColor(Data.Look.MoteColor);
				Field->AddAmbient(Area);
			}
		}
	}
	if (Data.Ritual.Num() == 2)
	{
		const FVector Middle(Data.Ritual[0], Data.Ritual[1], 0.0);
		AddAmbient(ERPGFXAmbient::Fog, Middle + FVector(0.0, 0.0, 30.0), FVector(800.0, 1100.0, 12.0), 10, 1.f);
		AddAmbient(ERPGFXAmbient::Dust, Middle + FVector(0.0, 0.0, 200.0), FVector(900.0, 1300.0, 200.0), 40, 1.f);
	}
	UE_LOG(LogRPG, Log, TEXT("Built stage %s: %d parts, %d kinds of props, %d plants, %d lights"), *ZoneId.ToString(), Data.Parts.Num(), Props.Num(), Strewn, Data.Lights.Num());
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
		Field.AddAmbient(Area);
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
			Field.AddAmbient(Area);
		}
		if (Look.Sparks > 0.f)
		{
			Area.Kind = ERPGFXAmbient::Sparks;
			Area.Count = 1;
			Area.Scale = 0.8f + 0.2f * Look.Sparks;
			Area.Opacity = FMath::Min(1.f, Look.Sparks);
			Field.AddAmbient(Area);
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
		Field.AddAmbient(Area);
	}
}

void FRPGStageBuilder::HidePart(const FString& Part)
{
	if (UPrimitiveComponent* Component = Parts.FindRef(Part).Get())
	{
		Component->SetVisibility(false);
	}
}

void FRPGStageBuilder::Reset()
{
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
