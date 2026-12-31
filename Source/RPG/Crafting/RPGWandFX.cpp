#include "Crafting/RPGWandFX.h"

#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataRows.h"
#include "Crafting/RPGSpellFusion.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellFXManager.h"
#include "Misc/PackageName.h"

namespace RPGWandFXParts
{
	const FLinearColor BloodLight(5.f, 0.25f, 0.15f);

	ARPGFXField* FindField(const UWorld* World)
	{
		ARPGFXField* Field = World ? ARPGFXField::Get(World) : nullptr;
		return Field && Field->HasArt() ? Field : nullptr;
	}

	FRPGFXSprite MakeBlood(ERPGFXSheet Sheet, const FVector& Location, float Lifetime)
	{
		FRPGFXSprite Sprite;
		Sprite.Sheet = Sheet;
		Sprite.SetRamps(ERPGFXRamp::Blood, ERPGFXRamp::Blood);
		Sprite.Location = Location;
		Sprite.Lifetime = FMath::Max(0.03f, Lifetime);
		return Sprite;
	}
}

FRPGFXLook RPGWandFX::MakeLook(const FRPGSpellRow& Row)
{
	FRPGFXLook Look(Row.Element, Row.Color);
	const ERPGElement Second = RPGSpellFusion::GetSecondElement(Row);
	if (Second != Row.Element)
	{
		Look.Second = Second;
		// The mixed row colour is no longer the element's own. Only bone and blood need their tint to be told apart.
		if (Row.Element != ERPGElement::Physical)
		{
			Look.Tint = FLinearColor::White;
		}
	}
	return Look;
}

void RPGWandFX::BloodStream(UWorld* World, const FVector& Start, const FVector& End, float Width, float Lifetime)
{
	using namespace RPGWandFXParts;

	const FVector Line = End - Start;
	const float Length = static_cast<float>(Line.Size());
	ARPGFXField* Field = FindField(World);
	if (Length < 1.f)
	{
		return;
	}
	if (!Field)
	{
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
		{
			FX->Beam(Start, End, BloodLight, Width, Lifetime);
		}
		return;
	}

	const float Height = FMath::Clamp(Width * 2.2f, 26.f, 200.f);
	const int32 Tiles = FMath::Clamp(FMath::RoundToInt32(Length / Height), 1, 24);
	const int32 Frame = FMath::RandHelper(8);
	for (int32 Index = 0; Index < Tiles; ++Index)
	{
		FRPGFXSprite Tile = MakeBlood(ERPGFXSheet::Beam, Start + Line * ((Index + 0.5f) / Tiles), Lifetime * 1.3f);
		Tile.SizeStart = FVector2f(Length / Tiles, Height);
		Tile.SizeEnd = FVector2f(Length / Tiles, Height * 0.6f);
		Tile.Heading = Line;
		Tile.bStretched = true;
		Tile.SetFrames(Frame, 8);
		Tile.FadeOut = Lifetime * 0.5f;
		Tile.Glow = 0.8f;
		Tile.Cover = 0.95f;
		Tile.Pull = 40.f;
		Tile.Importance = ERPGFXImportance::Key;
		Field->Spawn(Tile);
	}

	// Tendons are drawn anew every frame and stay clean.
	if (Width < 20.f)
	{
		return;
	}
	// Drops fall out of it all along the way.
	const int32 Drops = FMath::Clamp(FMath::RoundToInt32(Length / 160.f), 1, 7);
	for (int32 Index = 0; Index < Drops; ++Index)
	{
		FRPGFXSprite Drop = MakeBlood(ERPGFXSheet::Ember, Start + Line * FMath::FRand(), FMath::FRandRange(0.35f, 0.6f));
		Drop.SetFrames(0, 4);
		Drop.SetSize(FMath::FRandRange(14.f, 26.f), 8.f);
		Drop.Velocity = Line / Length * 260.0 + FVector(0.f, 0.f, FMath::FRandRange(60.f, 220.f));
		Drop.Gravity = 900.f;
		Drop.Glow = 0.8f;
		Drop.Cover = 0.95f;
		Drop.Importance = ERPGFXImportance::Dust;
		Field->Spawn(Drop);
	}
	RPGFX::Smoke(*Field, End, Width * 1.1f, 2, ERPGFXRamp::Blood, 0.55f);
}

void RPGWandFX::BloodBurst(UWorld* World, const FVector& Location, float Radius)
{
	using namespace RPGWandFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	RPGFX::Smoke(*Field, Location, Radius * 0.7f, FMath::Clamp(FMath::RoundToInt32(Radius / 28.f), 2, 7), ERPGFXRamp::Blood, 0.7f);
	RPGFX::Debris(*Field, Location, FMath::Clamp(FMath::RoundToInt32(Radius / 22.f), 3, 9), 900.f, 18.f, ERPGFXRamp::Blood);
	Field->FlashLight(Location + FVector(0.f, 0.f, 60.f), BloodLight, 140.f, FMath::Clamp(Radius * 4.f, 300.f, 1100.f), 0.25f);
}

void RPGWandFX::Eruption(UWorld* World, const FVector& Ground, float Radius, const FRPGFXLook& Look, float Shake)
{
	using namespace RPGWandFXParts;

	constexpr float Hold = 0.55f;
	const FVector Foot(Ground.X, Ground.Y, 0.0);
	if (ARPGFXField* Field = FindField(World))
	{
		RPGFX::Eruption(*Field, Foot, Radius, Look.Element, Hold);
		if (Look.IsFused())
		{
			// The second element breaks out around the first.
			const FVector Side = FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * Radius * 0.6f;
			RPGFX::Eruption(*Field, Foot + Side, Radius * 0.6f, Look.Second, Hold);
		}
		if (Shake > 0.f)
		{
			Field->Shake(Shake);
		}
		return;
	}
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(World))
	{
		FX->Explosion(Foot + FVector(0.f, 0.f, 40.f), Radius, Look, 0.9f);
	}
}

void RPGWandFX::LifeDrain(UWorld* World, const FVector& From, const FVector& To)
{
	using namespace RPGWandFXParts;

	ARPGFXField* Field = FindField(World);
	if (!Field)
	{
		return;
	}
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const FVector Spot = From + FVector(FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-30.f, 30.f), FMath::FRandRange(-10.f, 50.f));
		FRPGFXSprite Drop = MakeBlood(ERPGFXSheet::Ember, Spot, FMath::FRandRange(0.35f, 0.55f));
		Drop.SetFrames(4, 1);
		Drop.Travel = To - Spot;
		Drop.Heading = Drop.Travel;
		Drop.SetSize(26.f, 44.f);
		Drop.Ease = 2.f;
		Drop.bEaseIn = true;
		Drop.Delay = 0.05f * Index;
		Drop.Glow = 1.3f;
		Drop.Pull = 30.f;
		Field->Spawn(Drop);
	}
}

UStaticMeshComponent* RPGWandFX::AddGore(AActor* Host, const TCHAR* Name, float Length)
{
	const FString Package = FString(TEXT("/Game/Gore")) / Name;
	if (!Host || !FPackageName::DoesPackageExist(Package))
	{
		return nullptr;
	}
	UStaticMesh* Model = LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, Name));
	if (!Model)
	{
		return nullptr;
	}

	UStaticMeshComponent* Mesh = NewObject<UStaticMeshComponent>(Host);
	Mesh->SetMobility(EComponentMobility::Movable);
	Mesh->SetStaticMesh(Model);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetVisibleInRayTracing(false);
	Mesh->SetAffectDynamicIndirectLighting(false);
	Mesh->SetupAttachment(Host->GetRootComponent());
	const double Longest = FMath::Max(1.0, Model->GetBounds().BoxExtent.GetMax() * 2.0);
	Mesh->SetRelativeScale3D(FVector(Length / Longest));
	Mesh->RegisterComponent();
	return Mesh;
}
