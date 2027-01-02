#include "World/RPGSceneryComponent.h"

#include "Components/BoxComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Magic/RPGSpellCombat.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "RPG.h"

namespace RPGScenery
{
	constexpr float LookInterval = 0.7f;
	/** What moves, burns or is frozen at the same time. */
	constexpr int32 MostOut = 40;
	constexpr int32 MostBurning = 14;
	/** Of one strike, the nearest. */
	constexpr int32 MostAnswers = 12;
	constexpr int32 MostGrass = 46;
	constexpr double GrassInterval = 0.12;
	/** Fire is felt this much further than its blast. */
	constexpr float WarmReach = 1.9f;

	constexpr float ShakeSeconds = 0.9f;
	constexpr float ShakeRate = 23.f;
	constexpr float CrackSeconds = 0.45f;
	constexpr float FallPull = 3.1f;
	constexpr float LieAngle = 86.f;
	constexpr float LieSeconds = 9.f;
	/** Of the height of a tree: how far from its trunk it hits when it comes down. */
	constexpr float FallWidth = 130.f;
	constexpr float FallDamage = 90.f;

	constexpr float SmokeSeconds = 5.f;
	constexpr float CoolPerSecond = 0.09f;
	constexpr float FrozenSeconds = 12.f;
	constexpr float ShatterForce = 1.5f;
	constexpr float JumpInterval = 3.2f;
	constexpr double JumpReach = 330.0;
	constexpr float EndSeconds = 1.6f;

	const FLinearColor Soot(0.012f, 0.010f, 0.011f);
	const FLinearColor Ice(0.52f, 0.74f, 0.92f);
	const FName Source(TEXT("Scenery"));

	bool IsHot(ERPGElement Element) { return Element == ERPGElement::Fire; }

	bool Has(const FRPGWorldStrike& Strike, ERPGElement Element) { return Strike.Element == Element || Strike.Infusions.Contains(Element); }

#if !UE_BUILD_SHIPPING
	FAutoConsoleCommandWithWorldAndArgs StrikeCommand(TEXT("rpg.Strike"), TEXT("rpg.Strike <Element> [Force] [Radius] [Ahead] [Arc]. Something strikes the world in front of the player, up the screen"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			APawn* Player = PC ? PC->GetPawn() : nullptr;
			URPGEventSubsystem* Events = World ? URPGEventSubsystem::Get(World) : nullptr;
			const int64 Element = Args.Num() > 0 ? StaticEnum<ERPGElement>()->GetValueByNameString(Args[0]) : INDEX_NONE;
			if (!Player || !Events || Element == INDEX_NONE)
			{
				return;
			}
			FRPGWorldStrike Strike;
			Strike.Element = static_cast<ERPGElement>(Element);
			Strike.Force = Args.Num() > 1 ? FCString::Atof(*Args[1]) : 1.f;
			Strike.Radius = Args.Num() > 2 ? FCString::Atof(*Args[2]) : 250.f;
			Strike.Location = Player->GetActorLocation() + FVector(Args.Num() > 3 ? FCString::Atof(*Args[3]) : 0.f, 0.0, 0.0);
			Strike.Arc = Args.Num() > 4 ? FCString::Atof(*Args[4]) : 360.f;
			Strike.Direction = Strike.Arc < 360.f ? FVector::ForwardVector : FVector::ZeroVector;
			Strike.bDirect = Strike.Force >= 2.f;
			Strike.Instigator = Player;
			Events->OnWorldStruck.Broadcast(Strike);
		}));
#endif
}

URPGSceneryComponent::URPGSceneryComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGSceneryComponent::BeginPlay()
{
	Super::BeginPlay();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	Rows = Data ? Data->GetScenery() : TArray<FRPGSceneryRow>();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		StruckHandle = Events->OnWorldStruck.AddUObject(this, &URPGSceneryComponent::Answer);
	}
	// It never grows beyond this, so that a pointer into it stays good.
	Loose.Reserve(RPGScenery::MostOut);
	// Before the first fight, because nothing may be read from the disk in one.
	LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_RPG_Touch.M_RPG_Touch"));
}

void URPGSceneryComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnWorldStruck.Remove(StruckHandle);
	}
	Super::EndPlay(EndPlayReason);
}

double URPGSceneryComponent::Now() const
{
	return GetWorld() ? GetWorld()->GetTimeSeconds() : 0.0;
}

ARPGFXField* URPGSceneryComponent::GetField() const
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	return Field && Field->HasArt() ? Field : nullptr;
}

ERPGFXRamp URPGSceneryComponent::GetRamp(const FRPGSceneryRow& Row)
{
	static const TMap<FName, ERPGFXRamp> Ramps = {
		{ TEXT("Blood"), ERPGFXRamp::Blood }, { TEXT("Nature"), ERPGFXRamp::Nature }, { TEXT("Bark"), ERPGFXRamp::Bark }, { TEXT("Smoke"), ERPGFXRamp::Smoke },
		{ TEXT("Rock"), ERPGFXRamp::Rock }, { TEXT("Bone"), ERPGFXRamp::Bone } };
	const ERPGFXRamp* Found = Ramps.Find(Row.Debris);
	return Found ? *Found : ERPGFXRamp::Bark;
}

// --- What is there ---------------------------------------------------------------------------------------------------

int32 URPGSceneryComponent::FindKind(const FString& ModelName) const
{
	// SM_<Stage>_<Model>
	FString Stage;
	FString Name;
	if (!ModelName.StartsWith(TEXT("SM_")) || !ModelName.RightChop(3).Split(TEXT("_"), &Stage, &Name))
	{
		return INDEX_NONE;
	}
	return Rows.IndexOfByPredicate([&Name](const FRPGSceneryRow& Row)
	{
		return Row.Names.ContainsByPredicate([&Name](const FString& Beginning) { return Name.StartsWith(Beginning, ESearchCase::CaseSensitive); });
	});
}

void URPGSceneryComponent::FindThings()
{
	TInlineComponentArray<UInstancedStaticMeshComponent*> Models(GetOwner());
	for (UInstancedStaticMeshComponent* Model : Models)
	{
		const UStaticMesh* Mesh = Model->GetStaticMesh();
		if (!Mesh || Model->GetInstanceCount() == 0)
		{
			continue;
		}
		if (Model->IsA<UHierarchicalInstancedStaticMeshComponent>())
		{
			// Plants come in portions while the place is being built.
			FGrass* Patch = Grass.FindByPredicate([Model](const FGrass& Entry) { return Entry.Model == Model; });
			if (!Patch)
			{
				Patch = &Grass.AddDefaulted_GetRef();
				Patch->Model = Model;
				const FString Name = Mesh->GetName();
				Patch->bStone = Name.Contains(TEXT("Pebbles")) || Name.Contains(TEXT("Scraps"));
			}
			if (Patch->Places.Num() != Model->GetInstanceCount())
			{
				Patch->Places.SetNumUninitialized(Model->GetInstanceCount());
				FTransform Place;
				for (int32 Index = 0; Index < Patch->Places.Num(); ++Index)
				{
					Model->GetInstanceTransform(Index, Place, true);
					Patch->Places[Index] = FVector3f(Place.GetLocation());
				}
			}
			continue;
		}
		if (Known.Contains(Model))
		{
			continue;
		}
		Known.Add(Model);
		const int32 Kind = FindKind(Mesh->GetName());
		if (Kind == INDEX_NONE)
		{
			continue;
		}
		const FBox Box = Mesh->GetBoundingBox();
		for (int32 Index = 0; Index < Model->GetInstanceCount(); ++Index)
		{
			FThing& Thing = Things.AddDefaulted_GetRef();
			Thing.Model = Model;
			Thing.Instance = Index;
			Thing.Kind = Kind;
			Model->GetInstanceTransform(Index, Thing.Place, true);
			const FVector Scale = Thing.Place.GetScale3D();
			Thing.Height = static_cast<float>(Box.Max.Z * Scale.Z);
			// The crown of a tree is no part of what can be struck.
			const double Wide = FMath::Max(Box.GetExtent().X, Box.GetExtent().Y) * Scale.X;
			Thing.Girth = static_cast<float>(Rows[Kind].Kind == ERPGSceneryKind::Tree ? FMath::Min(Wide * 0.3, 90.0) : Wide * 0.8);
		}
	}
}

void URPGSceneryComponent::Forget()
{
	// A place that the player has left takes its props with it.
	bool bLost = false;
	for (FThing& Thing : Things)
	{
		if (!Thing.Model.IsValid() && !Thing.bGone)
		{
			bLost = true;
			if (Loose.IsValidIndex(Thing.Out))
			{
				FOut& Out = Loose[Thing.Out];
				Thing.bGone = true;
				Remove(Out);
			}
		}
	}
	if (!bLost)
	{
		return;
	}
	TArray<int32> Moved;
	Moved.Init(INDEX_NONE, Things.Num());
	TArray<FThing> Left;
	for (int32 Index = 0; Index < Things.Num(); ++Index)
	{
		if (Things[Index].Model.IsValid())
		{
			Moved[Index] = Left.Add(Things[Index]);
		}
	}
	for (FOut& Out : Loose)
	{
		Out.Thing = Moved.IsValidIndex(Out.Thing) ? Moved[Out.Thing] : INDEX_NONE;
	}
	Things = MoveTemp(Left);
	Grass.RemoveAll([](const FGrass& Patch) { return !Patch.Model.IsValid(); });
	for (auto It = Known.CreateIterator(); It; ++It)
	{
		if (!It->IsValid())
		{
			It.RemoveCurrent();
		}
	}
}

FVector URPGSceneryComponent::GetTop(const FThing& Thing, float Share) const
{
	return Thing.Place.GetLocation() + Thing.Place.GetRotation().GetUpVector() * Thing.Height * Share;
}

int32 URPGSceneryComponent::CountBurning() const
{
	int32 Count = 0;
	for (const FOut& Out : Loose)
	{
		Count += Out.bInUse && Out.Burnt >= 0.f ? 1 : 0;
	}
	return Count;
}

// --- Out and back ----------------------------------------------------------------------------------------------------

URPGSceneryComponent::FOut* URPGSceneryComponent::TakeOut(int32 Index)
{
	FThing& Thing = Things[Index];
	if (Loose.IsValidIndex(Thing.Out))
	{
		return &Loose[Thing.Out];
	}
	UInstancedStaticMeshComponent* Model = Thing.Model.Get();
	if (!Model || Thing.bGone)
	{
		return nullptr;
	}
	int32 Slot = Loose.IndexOfByPredicate([](const FOut& Out) { return !Out.bInUse; });
	if (Slot == INDEX_NONE)
	{
		if (Loose.Num() >= RPGScenery::MostOut)
		{
			return nullptr;
		}
		Slot = Loose.AddDefaulted();
		Kept.SetNum(Loose.Num() * 3);
	}
	FOut& Out = Loose[Slot];
	Out = FOut();
	Out.bInUse = true;
	Out.Thing = Index;
	Thing.Out = Slot;

	UStaticMeshComponent* Body = NewObject<UStaticMeshComponent>(GetOwner());
	Body->SetStaticMesh(Model->GetStaticMesh());
	for (int32 Material = 0; Material < Model->GetNumMaterials(); ++Material)
	{
		Body->SetMaterial(Material, Model->GetMaterial(Material));
	}
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCanEverAffectNavigation(false);
	Body->SetWorldTransform(Thing.Place);
	Body->RegisterComponent();
	Out.Body = Body;
	Kept[Slot * 3] = Body;

	FTransform Hidden = Thing.Place;
	Hidden.SetScale3D(FVector(0.001));
	Model->UpdateInstanceTransform(Thing.Instance, Hidden, true, true, true);
	return &Out;
}

void URPGSceneryComponent::PutBack(FOut& Out)
{
	if (Things.IsValidIndex(Out.Thing))
	{
		FThing& Thing = Things[Out.Thing];
		if (UInstancedStaticMeshComponent* Model = Thing.Model.Get())
		{
			Thing.Place = Out.Body.IsValid() ? Out.Body->GetComponentTransform() : Thing.Place;
			Model->UpdateInstanceTransform(Thing.Instance, Thing.Place, true, true, true);
		}
	}
	Remove(Out);
}

void URPGSceneryComponent::Remove(FOut& Out)
{
	const int32 Slot = static_cast<int32>(&Out - Loose.GetData());
	if (ARPGFXField* Field = GetField(); Field && Out.Body.IsValid())
	{
		Field->ReleaseLight(Out.Body.Get());
	}
	if (Out.Body.IsValid())
	{
		Out.Body->DestroyComponent();
	}
	if (Out.Box.IsValid())
	{
		Out.Box->DestroyComponent();
	}
	if (Things.IsValidIndex(Out.Thing))
	{
		Things[Out.Thing].Out = INDEX_NONE;
	}
	for (int32 Index = 0; Index < 3; ++Index)
	{
		Kept[Slot * 3 + Index] = nullptr;
	}
	Out = FOut();
}

void URPGSceneryComponent::SetSkin(FOut& Out, const FLinearColor& Color, float Cover, float Climb, float Ember, float Roughness)
{
	UStaticMeshComponent* Body = Out.Body.Get();
	if (!Body || !Things.IsValidIndex(Out.Thing))
	{
		return;
	}
	UMaterialInstanceDynamic* Skin = Out.Skin.Get();
	if (!Skin)
	{
		UMaterialInterface* Base = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Materials/M_RPG_Touch.M_RPG_Touch"));
		if (!Base)
		{
			return;
		}
		Skin = UMaterialInstanceDynamic::Create(Base, Body);
		Body->SetOverlayMaterial(Skin);
		Out.Skin = Skin;
		Kept[static_cast<int32>(&Out - Loose.GetData()) * 3 + 2] = Skin;
	}
	const FThing& Thing = Things[Out.Thing];
	Skin->SetVectorParameterValue(TEXT("Color"), Color);
	Skin->SetScalarParameterValue(TEXT("Ground"), Thing.Place.GetLocation().Z);
	Skin->SetScalarParameterValue(TEXT("Height"), FMath::Max(40.f, Thing.Height));
	Skin->SetScalarParameterValue(TEXT("Cover"), Cover);
	Skin->SetScalarParameterValue(TEXT("Climb"), Climb);
	Skin->SetScalarParameterValue(TEXT("Ember"), Ember);
	Skin->SetScalarParameterValue(TEXT("Roughness"), Roughness);
}

// --- A strike --------------------------------------------------------------------------------------------------------

void URPGSceneryComponent::Answer(const FRPGWorldStrike& Strike)
{
	using namespace RPGScenery;

	const bool bHot = Has(Strike, ERPGElement::Fire);
	const double Reach = Strike.Radius * (bHot ? WarmReach : 1.0);
	const double HalfArc = FMath::Cos(FMath::DegreesToRadians(FMath::Min(Strike.Arc, 360.f) * 0.5f));
	struct FNear
	{
		int32 Index;
		float Share;
	};
	TArray<FNear, TInlineAllocator<64>> Near;
	for (int32 Index = 0; Index < Things.Num(); ++Index)
	{
		const FThing& Thing = Things[Index];
		if (Thing.bGone)
		{
			continue;
		}
		const FVector Way = Thing.Place.GetLocation() - Strike.Location;
		const double Distance = FMath::Max(0.0, Way.Size2D() - Thing.Girth);
		if (Distance > Reach || (Strike.Arc < 360.f && Distance > 30.0 && (Way.GetSafeNormal2D() | Strike.Direction) < HalfArc))
		{
			continue;
		}
		// 1 in the middle, 0 at the edge of the blast, below 0 outside of it
		Near.Add({ Index, static_cast<float>(1.0 - Distance / FMath::Max(1.f, Strike.Radius)) });
	}
	Near.Sort([](const FNear& A, const FNear& B) { return A.Share > B.Share; });
	for (int32 Index = 0; Index < FMath::Min(Near.Num(), MostAnswers); ++Index)
	{
		AnswerOne(Near[Index].Index, Strike, Near[Index].Share);
	}
	AnswerGrass(Strike);
}

void URPGSceneryComponent::AnswerOne(int32 Index, const FRPGWorldStrike& Strike, float Share)
{
	using namespace RPGScenery;

	FThing& Thing = Things[Index];
	const FRPGSceneryRow& Row = GetRow(Thing);
	ARPGFXField* Field = GetField();
	const FVector Foot = Thing.Place.GetLocation();
	const FVector Struck = FVector(Foot.X, Foot.Y, FMath::Min<double>(Strike.Location.Z, Foot.Z + Thing.Height * 0.6));
	FVector Way = (Foot - (Strike.Arc < 360.f && Strike.Instigator.IsValid() ? Strike.Instigator->GetActorLocation() : Strike.Location)).GetSafeNormal2D();
	Way = Way.IsNearlyZero() ? FVector::ForwardVector : Way;

	if (Share < 0.f)
	{
		// Only the heat of it gets here.
		Warm(Index, 0.55f * FMath::Clamp((1.f + Share / (WarmReach - 1.f)), 0.2f, 1.f) * FMath::Min(1.5f, 0.5f + Strike.Force * 0.25f));
		return;
	}

	const bool bFrozen = Loose.IsValidIndex(Thing.Out) && Loose[Thing.Out].FrozenLeft > 0.f;
	if (bFrozen && !Has(Strike, ERPGElement::Frost) && (Strike.Force >= ShatterForce || (Row.Kind != ERPGSceneryKind::Tree && Row.Kind != ERPGSceneryKind::Stone)) && Row.Toughness > 0.f)
	{
		Break(Loose[Thing.Out], Way, ERPGFXRamp::Ice);
		return;
	}

	// What the element does
	if (Has(Strike, ERPGElement::Fire))
	{
		const bool bCatches = Strike.bDirect || Strike.Force >= 2.f || Share > 0.45f;
		bCatches ? Ignite(Index) : Warm(Index, 0.7f);
	}
	if (Has(Strike, ERPGElement::Frost))
	{
		Freeze(Index);
	}
	if (Has(Strike, ERPGElement::Lightning) && (Strike.bDirect || Share > 0.5f) && Strike.Force >= 1.f)
	{
		if (Field)
		{
			RPGFX::Sparks(*Field, GetTop(Thing, 0.7f), FVector::UpVector, 90.f, 9, 520.f, FRPGFXLook(ERPGElement::Lightning));
		}
		if (Row.Burns > 0.f && (Strike.bDirect || FMath::FRand() < 0.4f))
		{
			Ignite(Index);
		}
	}
	if (Has(Strike, ERPGElement::Nature) && Field && Row.Kind != ERPGSceneryKind::Bush)
	{
		RPGFX::Sprout(*Field, ERPGFXSheet::Roots, FVector(Foot.X, Foot.Y, 0.0) - Way * Thing.Girth, 120.f, ERPGFXRamp::Nature, ERPGFXRamp::Bark, 0.f, 1.4f);
	}
	if (Has(Strike, ERPGElement::Void))
	{
		Way = -Way;
	}

	// What the blow does
	if (Field)
	{
		const int32 Pieces = FMath::Clamp(FMath::RoundToInt32(2.f + Strike.Force * 1.6f), 2, 11);
		RPGFX::Debris(*Field, Row.Kind == ERPGSceneryKind::Tree ? GetTop(Thing, 0.55f) : Struck, Pieces, 260.f + 90.f * Strike.Force, Row.Kind == ERPGSceneryKind::Tree ? 9.f : 8.f, GetRamp(Row));
		if (Row.Kind == ERPGSceneryKind::Stone && Strike.Element == ERPGElement::Physical)
		{
			RPGFX::Sparks(*Field, Struck - Way * Thing.Girth * 0.7f, -Way, 60.f, 5, 480.f, FRPGFXLook(ERPGElement::Fire));
		}
	}
	if (Strike.Element == ERPGElement::Physical && Row.Kind != ERPGSceneryKind::Bush)
	{
		URPGEventSubsystem::PlayCueAt(this, Row.Kind == ERPGSceneryKind::Stone ? TEXT("HitStone") : TEXT("HitWood"), GetTop(Thing, 0.3f));
	}
	if (Row.Toughness <= 0.f || Strike.Force < 0.5f)
	{
		return;
	}
	Thing.Worn += Strike.Force * (0.6f + 0.4f * Share);
	FOut* Out = TakeOut(Index);
	if (!Out || Out->Fate == EFate::Falls || Out->Fate == EFate::Ends)
	{
		return;
	}
	const bool bEnough = Thing.Worn >= Row.Toughness * (Out->bCharred ? 0.4f : 1.f);
	if (bEnough && Row.Kind == ERPGSceneryKind::Tree && Out->Fate == EFate::Stands)
	{
		Fell(*Out, Way, Strike.Instigator.Get());
	}
	else if (bEnough)
	{
		Break(*Out, Way, GetRamp(Row));
	}
	else if (Row.bLoose)
	{
		Push(*Out, Way, Strike.Force);
	}
	else if (Out->Fate == EFate::Stands)
	{
		Shake(*Out, Way, Strike.Force);
	}
}

void URPGSceneryComponent::AnswerGrass(const FRPGWorldStrike& Strike)
{
	using namespace RPGScenery;

	const bool bHot = Has(Strike, ERPGElement::Fire);
	const bool bCold = Has(Strike, ERPGElement::Frost);
	const bool bCuts = Strike.Arc < 360.f && Strike.Element == ERPGElement::Physical;
	if (Now() < NextGrass || (!bHot && !bCuts && !bCold && Strike.Force < 3.f))
	{
		return;
	}
	NextGrass = Now() + GrassInterval;
	const FVector3f Center(Strike.Location);
	const float Reach = Strike.Radius * (bCuts ? 0.95f : 0.7f);
	const float HalfArc = FMath::Cos(FMath::DegreesToRadians(FMath::Min(Strike.Arc, 360.f) * 0.5f));
	const FVector3f Ahead(Strike.Direction);
	ARPGFXField* Field = GetField();
	int32 Left = MostGrass;
	int32 Shown = 0;
	for (FGrass& Patch : Grass)
	{
		UInstancedStaticMeshComponent* Model = Patch.Model.Get();
		if (!Model || Patch.bStone || Left <= 0)
		{
			continue;
		}
		const FBoxSphereBounds Bounds = Model->Bounds;
		if (Bounds.GetBox().ComputeSquaredDistanceToPoint(FVector(Strike.Location.X, Strike.Location.Y, Bounds.Origin.Z)) > FMath::Square<double>(Reach))
		{
			continue;
		}
		bool bChanged = false;
		for (int32 Index = 0; Index < Patch.Places.Num() && Left > 0; ++Index)
		{
			FVector3f& Place = Patch.Places[Index];
			const FVector3f Way(Place.X - Center.X, Place.Y - Center.Y, 0.f);
			const float Distance = Way.Size();
			if (Distance > Reach || (Strike.Arc < 360.f && ((Way / FMath::Max(1.f, Distance)) | Ahead) < HalfArc))
			{
				continue;
			}
			FTransform Now3D;
			Model->GetInstanceTransform(Index, Now3D, true);
			const FVector Scale = Now3D.GetScale3D();
			// Fire takes it, a blade leaves the stubble, ice only bends it down.
			Now3D.SetScale3D(bHot ? FVector(0.001) : bCuts ? Scale * FVector(0.9, 0.9, 0.34) : Scale * FVector(1.05, 1.05, 0.6));
			Model->UpdateInstanceTransform(Index, Now3D, true, false, true);
			if (Field && Shown < 9 && (Shown == 0 || FMath::FRand() < 0.35f))
			{
				++Shown;
				const FVector At = FVector(Place) + FVector(0.0, 0.0, 14.0);
				bHot ? RPGFX::Smoke(*Field, At, 34.f, 1, ERPGFXRamp::Smoke, 0.5f) : RPGFX::Debris(*Field, At, 2, 230.f, 5.f, bCold ? ERPGFXRamp::Ice : ERPGFXRamp::Nature);
			}
			if (bHot || bCuts)
			{
				// It does not grow back, and is not cut twice.
				Place.X += 1.0e7f;
			}
			bChanged = true;
			--Left;
		}
		if (bChanged)
		{
			Model->MarkRenderStateDirty();
		}
	}
	if (Field && bHot && Shown > 0)
	{
		RPGFX::Aftermath(*Field, RPGTerrain::Drop(this, FVector(Strike.Location.X, Strike.Location.Y, 0.0)), FMath::Min(520.f, Reach * 1.7f), FRPGFXLook(ERPGElement::Fire), 28.f);
	}
	if (bCuts && !bHot && Shown > 0)
	{
		URPGEventSubsystem::PlayCueAt(this, TEXT("GrassCut"), Strike.Location);
	}
}

// --- Blows -----------------------------------------------------------------------------------------------------------

void URPGSceneryComponent::Shake(FOut& Out, const FVector& Way, float Force)
{
	const FThing& Thing = Things[Out.Thing];
	Out.ShakeLeft = RPGScenery::ShakeSeconds;
	// The higher it is, the less it takes to be seen.
	const float Most = GetRow(Thing).Kind == ERPGSceneryKind::Bush ? 16.f : 6.5f;
	Out.ShakeSize = FMath::Clamp(1.6f + Force * 1.5f, 1.f, Most) * (Thing.Height > 700.f ? 0.7f : 1.f);
	Out.ShakeWay = Way;
	if (GetRow(Thing).Kind == ERPGSceneryKind::Tree || GetRow(Thing).Kind == ERPGSceneryKind::Bush)
	{
		URPGEventSubsystem::PlayCueAt(this, TEXT("LeafShake"), GetTop(Thing, 0.3f));
	}
}

void URPGSceneryComponent::OpenWay(const FThing& Thing) const
{
	// The walls of trunks, rocks and crates are boxes of the stage. Long ones belong to the land and stay.
	constexpr float MostOfOne = 90.f;
	const FVector Foot = Thing.Place.GetLocation();
	TInlineComponentArray<UBoxComponent*> Walls(GetOwner());
	for (UBoxComponent* Wall : Walls)
	{
		const FVector Extent = Wall->GetScaledBoxExtent();
		if (Wall->GetCollisionObjectType() == ECC_WorldStatic && Extent.X < MostOfOne && Extent.Y < MostOfOne && FVector::Dist2D(Wall->GetComponentLocation(), Foot) < 45.0)
		{
			Wall->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
}

void URPGSceneryComponent::Fell(FOut& Out, const FVector& Way, AActor* Feller)
{
	OpenWay(Things[Out.Thing]);
	Out.Fate = EFate::Falls;
	Out.Age = 0.f;
	Out.FallWay = Way;
	Out.Feller = Feller;
	Out.ShakeLeft = RPGScenery::CrackSeconds;
	Out.ShakeSize = 2.5f;
	Out.ShakeWay = FVector::CrossProduct(Way, FVector::UpVector);
	URPGEventSubsystem::PlayCueAt(this, TEXT("TreeFall"), GetTop(Things[Out.Thing], 0.3f));
	UE_LOG(LogRPG, Log, TEXT("Scenery: a %s falls"), *GetRow(Things[Out.Thing]).Id.ToString());
	if (ARPGFXField* Field = GetField())
	{
		const FVector Foot = Things[Out.Thing].Place.GetLocation() + FVector(0.0, 0.0, 45.0);
		RPGFX::Debris(*Field, Foot, 9, 420.f, 11.f, ERPGFXRamp::Bark);
	}
}

void URPGSceneryComponent::Push(FOut& Out, const FVector& Way, float Force)
{
	UStaticMeshComponent* Body = Out.Body.Get();
	if (!Body)
	{
		return;
	}
	UBoxComponent* Box = Out.Box.Get();
	if (!Box)
	{
		OpenWay(Things[Out.Thing]);
		const FBoxSphereBounds Bounds = Body->Bounds;
		Box = NewObject<UBoxComponent>(GetOwner());
		Box->SetBoxExtent((Bounds.BoxExtent * 0.86).ComponentMax(FVector(8.0)), false);
		Box->SetWorldLocation(Bounds.Origin + FVector(0.0, 0.0, 4.0));
		Box->SetCollisionObjectType(ECC_PhysicsBody);
		Box->SetCollisionResponseToAllChannels(ECR_Ignore);
		Box->SetCollisionResponseToChannel(ECC_WorldStatic, ECR_Block);
		Box->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Block);
		Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Box->SetCanEverAffectNavigation(false);
		Box->RegisterComponent();
		Box->SetSimulatePhysics(true);
		Box->SetMassOverrideInKg(NAME_None, 60.f);
		Box->SetAngularDamping(1.2f);
		Box->SetLinearDamping(0.5f);
		Body->AttachToComponent(Box, FAttachmentTransformRules::KeepWorldTransform);
		Out.Box = Box;
		Kept[static_cast<int32>(&Out - Loose.GetData()) * 3 + 1] = Box;
	}
	Out.Fate = EFate::Tumbles;
	Out.Age = 0.f;
	const FVector Impulse = (Way * (230.0 + 130.0 * Force) + FVector(0.0, 0.0, 150.0 + 60.0 * Force)).GetClampedToMaxSize(1100.0);
	Box->WakeAllRigidBodies();
	Box->AddImpulse(Impulse, NAME_None, true);
	Box->AddAngularImpulseInDegrees(FVector::CrossProduct(FVector::UpVector, Way) * 200.0 * FMath::FRandRange(0.7f, 1.6f) + FMath::VRand() * 60.0, NAME_None, true);
	URPGEventSubsystem::PlayCueAt(this, TEXT("CrateTumble"), GetTop(Things[Out.Thing], 0.3f));
}

void URPGSceneryComponent::Break(FOut& Out, const FVector& Way, ERPGFXRamp Ramp)
{
	FThing& Thing = Things[Out.Thing];
	OpenWay(Thing);
	if (ARPGFXField* Field = GetField())
	{
		const FVector Middle = Out.Body.IsValid() ? Out.Body->Bounds.Origin : GetTop(Thing, 0.5f);
		const bool bIce = Ramp == ERPGFXRamp::Ice;
		const float Size = FMath::Clamp(Thing.Height * 0.09f, 10.f, 26.f);
		for (int32 Part = 0; Part < (Thing.Height > 350.f ? 3 : 1); ++Part)
		{
			RPGFX::Debris(*Field, Middle + FVector(0.0, 0.0, Thing.Height * 0.28f * (Part - 0.5f)), 9, 620.f, Size, Ramp);
		}
		RPGFX::Smoke(*Field, Middle, 80.f, 3, bIce ? ERPGFXRamp::Ice : ERPGFXRamp::Smoke, 0.45f);
		if (bIce)
		{
			RPGFX::Glitter(*Field, Middle, FVector(70.0, 70.0, Thing.Height * 0.4), 14, FRPGFXLook(ERPGElement::Frost), 0.9f);
		}
		Field->Shake(bIce && Thing.Height > 350.f ? 0.45f : 0.2f);
	}
	URPGEventSubsystem::PlayCueAt(this, Ramp == ERPGFXRamp::Ice ? TEXT("IceShatter") : GetRow(Thing).Kind == ERPGSceneryKind::Stone ? TEXT("StoneBreak") : TEXT("WoodBreak"), GetTop(Thing, 0.3f));
	UE_LOG(LogRPG, Log, TEXT("Scenery: a %s %s"), *GetRow(Thing).Id.ToString(), Ramp == ERPGFXRamp::Ice ? TEXT("shatters") : TEXT("breaks"));
	Thing.bGone = true;
	Remove(Out);
}

// --- Fire and ice ----------------------------------------------------------------------------------------------------

void URPGSceneryComponent::Warm(int32 Index, float Heat)
{
	FThing& Thing = Things[Index];
	if (GetRow(Thing).Burns <= 0.f || (Loose.IsValidIndex(Thing.Out) && Loose[Thing.Out].Burnt >= 0.f))
	{
		return;
	}
	if (Loose.IsValidIndex(Thing.Out) && Loose[Thing.Out].FrozenLeft > 0.f)
	{
		Quench(Loose[Thing.Out]);
		return;
	}
	const float Left = FMath::Max(0.f, Thing.Heat - static_cast<float>(Now() - Thing.HeatSince) * RPGScenery::CoolPerSecond);
	Thing.Heat = Left + Heat;
	Thing.HeatSince = Now();
	if (Thing.Heat >= 1.f)
	{
		Ignite(Index);
		return;
	}
	UE_LOG(LogRPG, Verbose, TEXT("Scenery: a %s smokes"), *GetRow(Thing).Id.ToString());
}

void URPGSceneryComponent::Ignite(int32 Index)
{
	using namespace RPGScenery;

	FThing& Thing = Things[Index];
	const FRPGSceneryRow& Row = GetRow(Thing);
	FOut* Out = Row.Burns > 0.f && (Loose.IsValidIndex(Thing.Out) || CountBurning() < MostBurning) ? TakeOut(Index) : nullptr;
	if (!Out || Out->Burnt >= 0.f || Out->bCharred || Out->Fate == EFate::Ends)
	{
		return;
	}
	if (Out->FrozenLeft > 0.f)
	{
		Quench(*Out);
		return;
	}
	Out->Burnt = 0.f;
	Out->NextFlame = 0.f;
	Out->NextJump = JumpInterval;
	Thing.Heat = 0.f;
	URPGEventSubsystem::PlayCueAt(this, TEXT("FireCatch"), GetTop(Thing, 0.3f));
	UE_LOG(LogRPG, Log, TEXT("Scenery: a %s burns"), *Row.Id.ToString());
	if (ARPGFXField* Field = GetField(); Field && CountBurning() <= 6)
	{
		Field->AttachLight(Out->Body.Get(), FLinearColor(1.f, 0.45f, 0.14f), Row.Kind == ERPGSceneryKind::Tree ? 130.f : 60.f, Row.Kind == ERPGSceneryKind::Tree ? 950.f : 620.f);
	}
}

void URPGSceneryComponent::Freeze(int32 Index)
{
	using namespace RPGScenery;

	FOut* Out = TakeOut(Index);
	if (!Out || Out->Fate == EFate::Ends)
	{
		return;
	}
	if (Out->Burnt >= 0.f)
	{
		Quench(*Out);
	}
	if (Out->FrozenLeft <= 0.f)
	{
		UE_LOG(LogRPG, Log, TEXT("Scenery: a %s freezes"), *GetRow(Things[Index]).Id.ToString());
		URPGEventSubsystem::PlayCueAt(this, TEXT("IceCreep"), GetTop(Things[Index], 0.3f));
	}
	Out->FrozenLeft = FrozenSeconds;
	Out->ShakeLeft = 0.f;
	if (ARPGFXField* Field = GetField())
	{
		RPGFX::Glitter(*Field, GetTop(Things[Index], 0.5f), FVector(60.0, 60.0, Things[Index].Height * 0.4), 7, FRPGFXLook(ERPGElement::Frost), 0.8f);
	}
}

void URPGSceneryComponent::Quench(FOut& Out)
{
	const FThing& Thing = Things[Out.Thing];
	if (Out.Burnt >= 0.f)
	{
		URPGEventSubsystem::PlayCueAt(this, TEXT("FireDies"), GetTop(Thing, 0.3f));
	}
	Out.bCharred |= Out.Burnt > GetRow(Thing).Burns * 0.35f;
	Out.Burnt = -1.f;
	Out.FrozenLeft = 0.f;
	if (ARPGFXField* Field = GetField())
	{
		Field->ReleaseLight(Out.Body.Get());
		// Steam
		RPGFX::Smoke(*Field, GetTop(Thing, 0.4f), 110.f, 5, ERPGFXRamp::White, 0.5f);
	}
	if (Out.bCharred)
	{
		SetSkin(Out, RPGScenery::Soot, 0.9f, 1.f, 0.f, 0.95f);
	}
	else if (Out.Body.IsValid())
	{
		Out.Body->SetOverlayMaterial(nullptr);
		Out.Skin.Reset();
	}
}

void URPGSceneryComponent::Smoke(const FVector& Where, float Size, float Opacity) const
{
	if (ARPGFXField* Field = GetField())
	{
		FRPGFXSprite Puff;
		Puff.Sheet = ERPGFXSheet::Smoke;
		Puff.SetRamps(ERPGFXRamp::Smoke, ERPGFXRamp::Smoke);
		Puff.SetFrames(0, 16);
		Puff.Location = Where + FVector(0.0, FMath::FRandRange(-20.f, 20.f), 0.0);
		Puff.Travel = FVector(0.0, FMath::FRandRange(20.f, 70.f), FMath::FRandRange(130.f, 230.f));
		Puff.SetSize(Size * 0.6f, Size * 1.7f);
		Puff.Roll = FMath::FRandRange(-40.f, 40.f);
		Puff.bFlipped = FMath::RandBool();
		Puff.Lifetime = FMath::FRandRange(1.5f, 2.3f);
		Puff.FadeIn = 0.25f;
		Puff.FadeOut = 0.9f;
		Puff.Opacity = Opacity;
		Puff.Glow = 0.7f;
		Puff.Cover = 0.85f;
		Puff.Importance = ERPGFXImportance::Dust;
		Field->Spawn(Puff);
	}
}

void URPGSceneryComponent::TickFire(FOut& Out, float DeltaTime)
{
	using namespace RPGScenery;

	FThing& Thing = Things[Out.Thing];
	const FRPGSceneryRow& Row = GetRow(Thing);
	Out.Burnt += DeltaTime;
	const float Share = FMath::Clamp(Out.Burnt / Row.Burns, 0.f, 1.f);
	// From the bottom up. The glow in the cracks is strongest in the middle of it.
	SetSkin(Out, Soot, 0.97f, FMath::Min(1.f, 0.05f + Share * 1.5f), 2.6f * FMath::Sin(UE_PI * FMath::Min(1.f, 0.12f + Share * 0.88f)), 0.95f);

	ARPGFXField* Field = GetField();
	Out.NextFlame -= DeltaTime;
	if (Field && Out.NextFlame <= 0.f && Out.Body.IsValid())
	{
		const bool bTree = Row.Kind == ERPGSceneryKind::Tree;
		Out.NextFlame = bTree ? 0.035f : 0.12f;
		const FTransform Body = Out.Body->GetComponentTransform();
		const float Most = FMath::Min(1.f, 0.18f + Share * 1.5f);
		const float At = FMath::FRandRange(0.f, Most);
		const float Wide = FMath::Max(18.f, Thing.Girth) * (bTree ? 0.4f + 0.7f * At : 0.8f);
		// In front of the needles, which stand out further at the foot of a tree than at its top
		const double Before = bTree ? 18.0 + FMath::Min(130.0, 0.6 * Out.Body->Bounds.BoxExtent.X) * (1.f - At) : 14.0;
		const FVector Up = Body.GetRotation().GetUpVector();
		const FVector Spot = Body.GetLocation() + Up * Thing.Height * At * 0.85f + FVector(-Before, FMath::FRandRange(-Wide, Wide), 0.0);
		const float Fade = Share > 0.8f ? (1.f - Share) / 0.2f : 1.f;
		const float Size = FMath::Clamp(Thing.Height * 0.34f, 70.f, 190.f) * FMath::FRandRange(0.7f, 1.15f) * (0.45f + 0.55f * Fade);
		FRPGFXSprite Flame;
		Flame.Sheet = ERPGFXSheet::Flame;
		Flame.SetLook(FRPGFXLook(ERPGElement::Fire));
		Flame.SetFrames(0, 16, 16.f);
		Flame.FramePhase = FMath::RandHelper(16);
		Flame.Location = Spot;
		Flame.Travel = FVector(0.0, 0.0, 34.0);
		Flame.SetSize(Size, Size * 0.5f);
		Flame.Pivot = FVector2f(0.f, 0.44f);
		Flame.Lifetime = FMath::FRandRange(0.55f, 0.9f);
		Flame.FadeIn = 0.1f;
		Flame.FadeOut = 0.25f;
		Flame.Glow = 1.25f;
		Flame.Cover = 0.55f;
		Flame.bFlipped = FMath::RandBool();
		Field->Spawn(Flame);
		if (FMath::FRand() < 0.3f)
		{
			Smoke(Body.GetLocation() + Up * Thing.Height * FMath::Min(1.f, Most + 0.1f), FMath::Clamp(Thing.Height * 0.4f, 80.f, 210.f), 0.42f);
		}
		if (FMath::FRand() < 0.12f)
		{
			RPGFX::Sparks(*Field, Spot, FVector::UpVector, 40.f, 3, 260.f, FRPGFXLook(ERPGElement::Fire));
		}
	}

	Out.NextJump -= DeltaTime;
	if (Out.NextJump <= 0.f)
	{
		Out.NextJump = JumpInterval * FMath::FRandRange(0.8f, 1.4f);
		// The nearest thing that could burn gets warmer. Most of the time that is not enough.
		int32 Best = INDEX_NONE;
		double BestDistance = JumpReach;
		for (int32 Index = 0; Index < Things.Num(); ++Index)
		{
			const FThing& Other = Things[Index];
			const bool bCan = Index != Out.Thing && !Other.bGone && GetRow(Other).Burns > 0.f && (!Loose.IsValidIndex(Other.Out) || (Loose[Other.Out].Burnt < 0.f && !Loose[Other.Out].bCharred));
			const double Distance = bCan ? FVector::Dist2D(Other.Place.GetLocation(), Thing.Place.GetLocation()) - Other.Girth : BestDistance;
			if (Distance < BestDistance)
			{
				Best = Index;
				BestDistance = Distance;
			}
		}
		if (Best != INDEX_NONE)
		{
			Warm(Best, FMath::FRandRange(0.25f, 0.6f));
		}
		// Warm may have taken something out, and Out may be somewhere else by now.
		return;
	}
	if (Share >= 1.f)
	{
		EndFire(Out);
	}
}

void URPGSceneryComponent::EndFire(FOut& Out)
{
	FThing& Thing = Things[Out.Thing];
	const FRPGSceneryRow& Row = GetRow(Thing);
	Out.Burnt = -1.f;
	Out.bCharred = true;
	if (ARPGFXField* Field = GetField(); Field && Out.Body.IsValid())
	{
		Field->ReleaseLight(Out.Body.Get());
		const FVector Foot = Out.Body->GetComponentLocation();
		RPGFX::Aftermath(*Field, RPGTerrain::Drop(this, FVector(Foot.X, Foot.Y, 0.0)), FMath::Clamp(Thing.Girth * 3.f, 130.f, 360.f), FRPGFXLook(ERPGElement::Fire), 40.f);
	}
	SetSkin(Out, RPGScenery::Soot, 0.97f, 1.f, 0.35f, 0.95f);
	UE_LOG(LogRPG, Log, TEXT("Scenery: a %s has burnt down"), *Row.Id.ToString());
	URPGEventSubsystem::PlayCueAt(this, TEXT("FireDies"), GetTop(Thing, 0.3f));
	if (Row.Kind == ERPGSceneryKind::Tree && Out.Fate == EFate::Stands)
	{
		// What is left of the trunk gives way.
		Fell(Out, FVector(FMath::FRandRange(-0.4f, 0.4f), FMath::RandBool() ? 1.0 : -1.0, 0.0).GetSafeNormal(), nullptr);
		return;
	}
	Out.Fate = EFate::Ends;
	Out.Age = 0.f;
}

// --- Every frame -----------------------------------------------------------------------------------------------------

void URPGSceneryComponent::TickFall(FOut& Out, float DeltaTime)
{
	using namespace RPGScenery;

	const FThing& Thing = Things[Out.Thing];
	if (Out.Age < CrackSeconds)
	{
		return;
	}
	// A rod on its foot: the further it leans, the faster it goes.
	const float Lean = FMath::Max(3.f, Out.FallAngle);
	Out.FallSpeed += FMath::RadiansToDegrees(FallPull * FMath::Sin(FMath::DegreesToRadians(Lean))) * DeltaTime * FMath::Clamp(520.f / FMath::Max(200.f, Thing.Height), 0.6f, 1.5f);
	Out.FallAngle += Out.FallSpeed * DeltaTime;
	if (Out.FallAngle >= LieAngle)
	{
		Out.FallAngle = LieAngle;
		if (Out.Bounces == 0)
		{
			Land(Out);
		}
		if (++Out.Bounces <= 2 && Out.FallSpeed > 14.f)
		{
			Out.FallSpeed *= -0.17f;
		}
		else
		{
			Out.Fate = EFate::Lies;
			Out.Age = 0.f;
		}
	}
}

void URPGSceneryComponent::Land(FOut& Out)
{
	using namespace RPGScenery;

	const FThing& Thing = Things[Out.Thing];
	const FVector Foot = Thing.Place.GetLocation();
	const FVector Ground = RPGTerrain::Drop(this, FVector(Foot.X, Foot.Y, 0.0));
	if (ARPGFXField* Field = GetField())
	{
		for (const float Along : { 0.35f, 0.65f, 0.95f })
		{
			const FVector At = Ground + Out.FallWay * Thing.Height * Along;
			RPGFX::Smoke(*Field, At + FVector(0.0, 0.0, 20.0), 120.f, 4, ERPGFXRamp::Smoke, 0.5f);
			RPGFX::Debris(*Field, At + FVector(0.0, 0.0, 25.0), 7, 520.f, 11.f, Out.bCharred ? ERPGFXRamp::Smoke : GetRamp(GetRow(Thing)));
		}
		Field->Shake(FMath::Clamp(Thing.Height / 700.f, 0.35f, 1.1f));
		Field->Startle(FBox2D(FVector2D(Ground) - 900.0, FVector2D(Ground) + 900.0));
	}
	URPGEventSubsystem::PlayCueAt(this, Thing.Height > 520.f ? TEXT("TreeLandLarge") : TEXT("TreeLandSmall"), GetTop(Thing, 0.3f));

	// Whoever stood under it
	const AActor* Feller = Out.Feller.Get();
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(Feller);
	FRPGSpellCast Blow;
	Blow.Row.Shape = ERPGSpellShape::Slam;
	Blow.Row.Element = Out.bCharred ? ERPGElement::Fire : ERPGElement::Physical;
	Blow.Row.Damage = FallDamage;
	Blow.Row.Color = FLinearColor(0.6f, 0.4f, 0.25f);
	Blow.Look = FRPGFXLook(Blow.Row.Element);
	Blow.WandId = Source;
	Blow.Caster = Out.Feller;
	Blow.SpellPower = Stats ? FMath::Max(0.f, Stats->GetStat(ERPGStat::SpellPower)) : 1.f;
	int32 Hits = 0;
	for (const TWeakObjectPtr<AActor>& Victim : RPGSpellCombat::FindTargetsOnLine(GetWorld(), Ground + FVector(0.0, 0.0, 60.0), Ground + Out.FallWay * Thing.Height + FVector(0.0, 0.0, 60.0), FallWidth))
	{
		if (Victim.IsValid())
		{
			RPGSpellCombat::Hit(Blow, Victim.Get(), Victim->GetActorLocation(), Out.FallWay * 300.0 + FVector(0.0, 0.0, 200.0));
			++Hits;
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Scenery: it hits the ground and %d below it"), Hits);
}

void URPGSceneryComponent::TickOut(FOut& Out, float DeltaTime)
{
	using namespace RPGScenery;

	FThing& Thing = Things[Out.Thing];
	UStaticMeshComponent* Body = Out.Body.Get();
	if (!Body)
	{
		Remove(Out);
		return;
	}
	Out.Age += DeltaTime;

	// Ice melts
	if (Out.FrozenLeft > 0.f)
	{
		Out.FrozenLeft -= DeltaTime;
		const float Share = FMath::Clamp(Out.FrozenLeft / 2.5f, 0.f, 1.f);
		SetSkin(Out, Ice, 0.82f * Share, FMath::Clamp((FrozenSeconds - Out.FrozenLeft) / 0.5f, 0.f, 1.f), 0.f, 0.22f);
		if (Out.FrozenLeft <= 0.f)
		{
			Body->SetOverlayMaterial(nullptr);
			Out.Skin.Reset();
		}
	}

	if (Out.Fate == EFate::Falls)
	{
		TickFall(Out, DeltaTime);
	}
	if (Out.Fate == EFate::Tumbles)
	{
		UBoxComponent* Box = Out.Box.Get();
		if (!Box || Out.Age > 7.f || (Out.Age > 0.8f && Box->GetPhysicsLinearVelocity().SizeSquared() < 30.0))
		{
			// It has come to rest. What burns goes on burning there.
			Body->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
			if (Box)
			{
				Box->DestroyComponent();
			}
			Out.Box.Reset();
			Thing.Place = Body->GetComponentTransform();
			Out.Fate = EFate::Stands;
		}
	}
	else
	{
		// Where it stands, or how far it has fallen, and how it trembles
		FTransform Place = Thing.Place;
		FQuat Turn = FQuat::Identity;
		if (Out.FallAngle > 0.f)
		{
			Turn = FQuat(FVector::CrossProduct(FVector::UpVector, Out.FallWay), FMath::DegreesToRadians(Out.FallAngle));
		}
		if (Out.ShakeLeft > 0.f)
		{
			Out.ShakeLeft = FMath::Max(0.f, Out.ShakeLeft - DeltaTime);
			const float Left = Out.ShakeLeft / ShakeSeconds;
			const float Angle = Out.ShakeSize * Left * Left * FMath::Cos((ShakeSeconds - Out.ShakeLeft) * ShakeRate);
			Turn = FQuat(FVector::CrossProduct(FVector::UpVector, Out.ShakeWay), FMath::DegreesToRadians(Angle)) * Turn;
		}
		Place.SetRotation(Turn * Place.GetRotation());
		if (Out.Fate == EFate::Ends)
		{
			const float Share = FMath::Clamp(Out.Age / EndSeconds, 0.f, 1.f);
			Place.SetScale3D(Thing.Place.GetScale3D() * FVector(1.0, 1.0, FMath::Max(0.02f, 1.f - Share)));
			if (FMath::FRand() < DeltaTime * 9.f)
			{
				Smoke(Place.GetLocation() + FVector(0.0, 0.0, 25.0), 90.f, 0.45f);
			}
			if (Share >= 1.f)
			{
				Thing.bGone = true;
				Remove(Out);
				return;
			}
		}
		Body->SetWorldTransform(Place);
	}

	if (Out.Burnt >= 0.f)
	{
		const int32 Slot = Thing.Out;
		TickFire(Out, DeltaTime);
		if (!Loose.IsValidIndex(Slot))
		{
			return;
		}
	}
	else if (Out.Fate == EFate::Lies && Out.Age > LieSeconds)
	{
		if (Out.bCharred || Out.FrozenLeft > 0.f)
		{
			Thing.Place = Body->GetComponentTransform();
			Out.FallAngle = 0.f;
			Out.Fate = EFate::Ends;
			Out.Age = 0.f;
		}
		else
		{
			// From now on it is an instance again, only that it lies.
			PutBack(Out);
			Thing.bGone = true;
		}
	}
	else if (Out.Fate == EFate::Stands && Out.ShakeLeft <= 0.f && Out.FrozenLeft <= 0.f && !Out.bCharred)
	{
		Body->SetWorldTransform(Thing.Place);
		PutBack(Out);
	}
}

void URPGSceneryComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	NextLook -= DeltaTime;
	if (NextLook <= 0.f)
	{
		NextLook = RPGScenery::LookInterval;
		Forget();
		FindThings();
		// What has been warmed smokes for a while.
		for (const FThing& Thing : Things)
		{
			if (Thing.Heat > 0.f && Now() - Thing.HeatSince < RPGScenery::SmokeSeconds && !Thing.bGone)
			{
				Smoke(GetTop(Thing, 0.55f), FMath::Clamp(Thing.Height * 0.35f, 70.f, 170.f), 0.4f);
			}
		}
	}
	// By index, because a fire that jumps over takes something else out.
	for (int32 Index = 0; Index < Loose.Num(); ++Index)
	{
		if (Loose[Index].bInUse && Things.IsValidIndex(Loose[Index].Thing))
		{
			TickOut(Loose[Index], DeltaTime);
		}
	}
}
