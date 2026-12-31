#include "World/RPGStage.h"

#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "JsonObjectConverter.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "RPG.h"

namespace RPGStage
{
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

	/** The engine's plane, standing up and facing the camera, which never turns. Its picture is upright. */
	FTransform Card(const FVector& Bottom, double Width, double Height)
	{
		const FMatrix Axes(FVector(0.0, 1.0, 0.0), FVector(0.0, 0.0, -1.0), FVector(-1.0, 0.0, 0.0), FVector::ZeroVector);
		return FTransform(Axes.ToQuat(), Bottom + FVector(0.0, 0.0, Height * 0.5), FVector(Width, Height, 100.0) / 100.0);
	}
}

bool FRPGStageData::Load(FName ZoneId, FRPGStageData& Out)
{
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / ZoneId.ToString() + TEXT(".json");
	FString Text;
	if (!FPaths::FileExists(Path) || !FFileHelper::LoadFileToString(Text, *Path))
	{
		return false;
	}
	FText Reason;
	if (!FJsonObjectConverter::JsonObjectStringToUStruct(Text, &Out, 0, 0, false, &Reason))
	{
		UE_LOG(LogRPG, Error, TEXT("%s: %s"), *Path, *Reason.ToString());
		return false;
	}
	return Out.Parts.Num() > 0;
}

void FRPGStageBuilder::Build(AActor& Owner, const FRPGStageData& Data, FName ZoneId, TArray<TObjectPtr<USceneComponent>>& OutComponents)
{
	using namespace RPGStage;

	const FString Folder = TEXT("/Game/Environment") / ZoneId.ToString();
	const FString Prefix = FString::Printf(TEXT("SM_%s_"), *ZoneId.ToString());
	USceneComponent* Root = Owner.GetRootComponent();
	Reset();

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
		Add(Component);
		if (Part == TEXT("Decals"))
		{
			Circle = Component->CreateDynamicMaterialInstance(0);
		}
	}

	TMap<FString, TArray<FTransform>> Props;
	for (const FRPGStageInstance& Instance : Data.Instances)
	{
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

	for (const FRPGStageLight& Light : Data.Lights)
	{
		UPointLightComponent* Component = NewObject<UPointLightComponent>(&Owner);
		Component->SetRelativeLocation(ToVector(Light.At));
		Component->SetIntensityUnits(ELightUnits::Candelas);
		Component->SetIntensity(Light.Candelas);
		Component->SetLightColor(ToColor(Light.Color));
		Component->SetAttenuationRadius(Light.Radius);
		Component->SetSourceRadius(9.f);
		Component->SetCastShadows(Light.Shadows);
		Component->SetVolumetricScatteringIntensity(1.6f);
		Add(Component);
		if (Light.Tag == TEXT("ritual"))
		{
			CircleLight = Component;
		}
		if (Light.Flicker > 0.f)
		{
			Flames.Add({ Component, Light.Candelas, Light.Flicker, Flames.Num() * 17.3f });
		}
	}

	UStaticMesh* Plane = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Plane.Plane"));
	UMaterialInterface* FlameMaterial = LoadStageAsset<UMaterialInterface>(Folder / TEXT("Materials"), TEXT("MI_fx_flame"));
	UMaterialInterface* SmokeMaterial = LoadStageAsset<UMaterialInterface>(Folder / TEXT("Materials"), TEXT("MI_fx_smoke"));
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
		}
	}
	if (Data.Ritual.Num() == 2)
	{
		const FVector Middle(Data.Ritual[0], Data.Ritual[1], 0.0);
		AddAmbient(ERPGFXAmbient::Fog, Middle + FVector(0.0, 0.0, 30.0), FVector(800.0, 1100.0, 12.0), 10, 1.f);
		AddAmbient(ERPGFXAmbient::Dust, Middle + FVector(0.0, 0.0, 200.0), FVector(900.0, 1300.0, 200.0), 40, 1.f);
	}
	UE_LOG(LogRPG, Log, TEXT("Built stage %s: %d parts, %d kinds of props, %d lights"), *ZoneId.ToString(), Data.Parts.Num(), Props.Num(), Data.Lights.Num());
}

void FRPGStageBuilder::Reset()
{
	Flames.Reset();
	Circle.Reset();
	CircleLight.Reset();
}

void FRPGStageBuilder::Tick(double Time)
{
	for (const FFlame& Flame : Flames)
	{
		if (UPointLightComponent* Light = Flame.Light.Get())
		{
			const float Dance = FMath::PerlinNoise1D(Time * 7.0 + Flame.Phase) + 0.5f * FMath::PerlinNoise1D(Time * 17.0 + Flame.Phase * 3.0);
			Light->SetIntensity(Flame.Candelas * (1.f + Flame.Flicker * Dance));
		}
	}
}
