#include "World/RPGLandmarkComponent.h"

#include "Components/PrimitiveComponent.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "RPG.h"
#include "World/RPGCampEncounterComponent.h"
#include "World/RPGOpenWorldComponent.h"
#include "World/RPGWorldProgressComponent.h"

namespace RPGLandmarks
{
	/** The folder of their models, made by Tools/Blender/landmarks.py. */
	const FName Art(TEXT("Landmark"));

	constexpr double FireReach = 210.0;
	constexpr double ThingReach = 160.0;
	/** Seconds at a burning fire until the player rests. */
	constexpr float RestSeconds = 2.5f;
	/** From the fire to where the player wakes up, down the screen. */
	constexpr double StandBelow = 130.0;

	FRPGStageLight MakeLight(double Height, TArray<double> Color, float Candelas, float Radius, float Flicker)
	{
		FRPGStageLight Light;
		Light.At = { 0.0, 0.0, Height };
		Light.Color = MoveTemp(Color);
		Light.Candelas = Candelas;
		Light.Radius = Radius;
		Light.Flicker = Flicker;
		return Light;
	}

	void AddModel(FRPGStageData& Data, const TCHAR* Mesh, double X, double Y, double Yaw, double Scale)
	{
		FRPGStageInstance& Instance = Data.Instances.AddDefaulted_GetRef();
		Instance.Mesh = Mesh;
		Instance.At = { X, Y, 0.0 };
		Instance.Yaw = Yaw;
		Instance.Scale = Scale;
	}

	/** A stage of one or two models around the origin. */
	TSharedRef<const FRPGStageData> Make(ERPGLandmark Kind, bool bDone)
	{
		const TSharedRef<FRPGStageData> Data = MakeShared<FRPGStageData>();
		Data->Look.Crows = 0.f;
		switch (Kind)
		{
		case ERPGLandmark::Watchfire:
			AddModel(*Data, TEXT("Watchfire"), 0.0, 0.0, 0.0, 1.0);
			if (bDone)
			{
				FRPGStageEffect& Flame = Data->Effects.AddDefaulted_GetRef();
				Flame.Kind = TEXT("flame");
				Flame.At = { 0.0, 0.0, 92.0 };
				Flame.Size = 150.0;
				Flame.Color = { 1.0, 0.45, 0.12 };
				Data->Lights.Add(MakeLight(180.0, { 1.0, 0.55, 0.22 }, 30.f, 1300.f, 0.16f));
			}
			else
			{
				// What still glows under the ash, so that it is found in the dark.
				Data->Lights.Add(MakeLight(135.0, { 1.0, 0.34, 0.14 }, 5.f, 420.f, 0.1f));
			}
			break;
		case ERPGLandmark::Chest:
			AddModel(*Data, bDone ? TEXT("ChestOpen") : TEXT("Chest"), 0.0, 0.0, 12.0, 0.9);
			if (!bDone)
			{
				Data->Lights.Add(MakeLight(150.0, { 1.0, 0.72, 0.25 }, 5.f, 400.f, 0.f));
			}
			break;
		case ERPGLandmark::Shrine:
			AddModel(*Data, TEXT("Shrine"), 0.0, 0.0, 0.0, 1.0);
			if (!bDone)
			{
				Data->Lights.Add(MakeLight(210.0, { 0.75, 0.35, 1.0 }, 6.f, 560.f, 0.08f));
			}
			break;
		}
		return Data;
	}

	FVector2D FindStand(const FRPGPlace& Place, const FVector2D& At)
	{
		return Place.FindOpen(At - FVector2D(StandBelow, 0.0), 300.0, 50.0);
	}
}

URPGLandmarkComponent::URPGLandmarkComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

bool URPGLandmarkComponent::FindStand(const URPGOpenWorldComponent& InWorld, FName FireId, FVector2D& OutPoint)
{
	for (const FRPGPlace& Place : InWorld.GetPlaces())
	{
		for (const FRPGPlaceSpot& Spot : Place.Row.Watchfires)
		{
			if (Spot.Id == FireId && !FireId.IsNone())
			{
				OutPoint = RPGLandmarks::FindStand(Place, Place.ToWorld(Spot.At));
				return true;
			}
		}
	}
	return false;
}

void URPGLandmarkComponent::StartWorld(URPGOpenWorldComponent& InWorld, URPGCampEncounterComponent& InCamps)
{
	World = &InWorld;
	Camps = &InCamps;
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnRestWanted.AddWeakLambda(this, [this]() { bWantsRest = true; });
	}
	const TArray<FRPGPlace>& Places = World->GetPlaces();
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		const FRPGPlace& Place = Places[Index];
		const auto Add = [this, &Place, Index](ERPGLandmark Kind, const TArray<FRPGPlaceSpot>& Spots)
		{
			for (const FRPGPlaceSpot& Spot : Spots)
			{
				FRPGLandmark& Landmark = Landmarks.AddDefaulted_GetRef();
				Landmark.Kind = Kind;
				Landmark.Id = Spot.Id;
				Landmark.Name = Spot.Name;
				Landmark.Loot = Spot.Loot;
				Landmark.Place = Index;
				Landmark.At = Place.ToWorld(Spot.At);
				Landmark.Stand = RPGLandmarks::FindStand(Place, Landmark.At);
			}
		};
		Add(ERPGLandmark::Watchfire, Place.Row.Watchfires);
		Add(ERPGLandmark::Chest, Place.Row.Chests);
		Add(ERPGLandmark::Shrine, Place.Row.Shrines);
	}
	for (const ERPGLandmark Kind : { ERPGLandmark::Watchfire, ERPGLandmark::Chest, ERPGLandmark::Shrine })
	{
		for (const FSoftObjectPath& Path : FRPGStageBuilder::ListAssets(*RPGLandmarks::Make(Kind, true), RPGLandmarks::Art))
		{
			Kept.Add(Path.TryLoad());
		}
	}
}

void URPGLandmarkComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	for (FRPGLandmark& Landmark : Landmarks)
	{
		Hide(Landmark);
	}
	Super::EndPlay(EndPlayReason);
}

URPGWorldProgressComponent* URPGLandmarkComponent::FindProgress() const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Player = PC ? PC->GetPawn() : nullptr;
	return Player ? Player->FindComponentByClass<URPGWorldProgressComponent>() : nullptr;
}

bool URPGLandmarkComponent::IsDone(const FRPGLandmark& Landmark) const
{
	const URPGWorldProgressComponent* Progress = FindProgress();
	return Progress && (Landmark.Kind == ERPGLandmark::Watchfire ? Progress->IsFireLit(Landmark.Id) : Progress->IsFound(Landmark.Id));
}

void URPGLandmarkComponent::Hide(FRPGLandmark& Landmark)
{
	Landmark.Builder.Reset();
	for (USceneComponent* Component : Landmark.Scenery)
	{
		if (Component)
		{
			Component->DestroyComponent();
		}
	}
	Landmark.Scenery.Reset();
	Landmark.bShown = false;
}

void URPGLandmarkComponent::Show(FRPGLandmark& Landmark, bool bDone)
{
	Hide(Landmark);
	FRPGStageSite Site;
	Site.Origin = RPGTerrain::Drop(this, FVector(Landmark.At, 0.0));
	Landmark.Builder.Begin(*GetOwner(), RPGLandmarks::Make(Landmark.Kind, bDone), RPGLandmarks::Art, Site);
	Landmark.Builder.Advance(Landmark.Scenery, UE_DOUBLE_BIG_NUMBER);
	Landmark.bShown = true;
	Landmark.bShownDone = bDone;
	// Like loot, it stands out from the scenery as long as there is something to be had.
	for (USceneComponent* Component : Landmark.Scenery)
	{
		UPrimitiveComponent* Body = Cast<UPrimitiveComponent>(Component);
		if (Body && !bDone)
		{
			RPGFocus::MarkThing(*Body);
		}
	}
}

void URPGLandmarkComponent::Announce(const FText& Text) const
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(Text);
	}
}

void URPGLandmarkComponent::Rest(const FRPGLandmark& Fire, APawn& Player)
{
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(&Player))
	{
		Health->Heal(Health->GetMaxHealth());
	}
	URPGStatsComponent* Stats = URPGStatsComponent::Find(&Player);
	if (Stats && Stats->GetResource() == ERPGResource::Mana)
	{
		Stats->RestoreMana(Stats->GetMaxMana());
	}
	if (Stats)
	{
		// Stamina, both flasks, and what is given once between two fires
		Stats->Rest();
	}
	Camps->Rest(true, Fire.At);
	Camps->SetCheckpoint(Fire.Stand);
	if (URPGWorldProgressComponent* Progress = FindProgress())
	{
		Progress->RestAt(Fire.Id);
	}
	UE_LOG(LogRPG, Log, TEXT("World: rested at %s"), *Fire.Id.ToString());
}

void URPGLandmarkComponent::Reach(const FRPGLandmark& Landmark, APawn& Player)
{
	URPGWorldProgressComponent* Progress = FindProgress();
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Progress || !Events)
	{
		return;
	}
	const FVector Ground = RPGTerrain::Drop(this, FVector(Landmark.At, 0.0));
	ARPGFXField* Field = ARPGFXField::Get(this);
	UE_LOG(LogRPG, Log, TEXT("World: the player reaches %s"), *Landmark.Id.ToString());
	switch (Landmark.Kind)
	{
	case ERPGLandmark::Watchfire:
		// Resting writes the save, so the fire has to burn before.
		Progress->LightFire(Landmark.Id);
		Rest(Landmark, Player);
		bRested = true;
		URPGEventSubsystem::PlayCue(this, TEXT("WatchfireLit"));
		if (Field && Field->HasArt())
		{
			RPGFX::Sparks(*Field, Ground + FVector(0.0, 0.0, 130.0), FVector::UpVector, 40.f, 26, 420.f, FRPGFXLook(ERPGElement::Fire));
		}
		Events->OnNotification.Broadcast(FText::Format(NSLOCTEXT("RPGLandmarks", "Lit", "{0}: the watchfire burns."), FText::FromString(Landmark.Name)));
		break;
	case ERPGLandmark::Chest:
		Progress->MarkFound(Landmark.Id);
		Events->OnChestOpened.Broadcast(Landmark.Loot, Ground);
		URPGEventSubsystem::PlayCue(this, TEXT("ChestOpens"));
		break;
	case ERPGLandmark::Shrine:
		Progress->MarkFound(Landmark.Id);
		if (Field && Field->HasArt())
		{
			RPGFX::Glitter(*Field, Ground + FVector(0.0, 0.0, 90.0), FVector(90.0, 90.0, 80.0), 30, FRPGFXLook(ERPGElement::Arcane), 1.6f);
		}
		URPGEventSubsystem::PlayCue(this, TEXT("ShrineWakes"));
		Events->OnNotification.Broadcast(NSLOCTEXT("RPGLandmarks", "Shrine", "The shrine remembers you: one more upgrade point"));
		break;
	}
}

void URPGLandmarkComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!World || !Camps)
	{
		return;
	}
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	APawn* Player = PC ? PC->GetPawn() : nullptr;
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	const bool bAlive = Health && Health->IsAlive();
	const FVector2D Eye = Player ? FVector2D(Player->GetActorLocation()) : FVector2D::ZeroVector;
	if (!bAlive)
	{
		bWoke = true;
		Near = NAME_None;
	}

	const TArray<FRPGPlace>& Places = World->GetPlaces();
	const FRPGLandmark* Reached = nullptr;
	const FRPGLandmark* Fire = nullptr;
	bool bShownOne = false;
	for (FRPGLandmark& Landmark : Landmarks)
	{
		const bool bDone = IsDone(Landmark);
		if (!Places[Landmark.Place].IsLive())
		{
			if (Landmark.bShown)
			{
				Hide(Landmark);
			}
			continue;
		}
		if (Places[Landmark.Place].State == ERPGPlaceState::Here && (!Landmark.bShown || Landmark.bShownDone != bDone) && !bShownOne)
		{
			// One in a frame is enough.
			bShownOne = true;
			Show(Landmark, bDone);
		}
		Landmark.Builder.Tick(GetWorld()->GetTimeSeconds());

		const double Distance = FVector2D::Distance(Eye, Landmark.At);
		if (bAlive && Distance < (Landmark.Kind == ERPGLandmark::Watchfire ? RPGLandmarks::FireReach : RPGLandmarks::ThingReach))
		{
			Reached = bDone ? Reached : &Landmark;
			Fire = Landmark.Kind == ERPGLandmark::Watchfire ? &Landmark : Fire;
		}
	}

	// Nobody lights a fire or rests in the middle of a fight.
	const bool bFight = (Reached || Fire) && Camps->IsFightRunning();
	if (Reached && (Reached->Kind != ERPGLandmark::Watchfire || !bFight))
	{
		Reach(*Reached, *Player);
	}
	const FName FireId = Fire ? Fire->Id : NAME_None;
	if (URPGWorldProgressComponent* Progress = FindProgress())
	{
		// Only here blood becomes levels, and nobody thinks about that in the middle of a fight.
		Progress->SetFire(Fire && !bFight && IsDone(*Fire) ? FireId : NAME_None);
	}
	if (FireId != Near)
	{
		Near = FireId;
		Stayed = 0.f;
		if (!Reached)
		{
			// Whoever has just come back from the dead has not rested: the boss keeps its wounds.
			bRested = bWoke;
			bWoke = false;
			if (Fire && !bFight && !bRested)
			{
				Announce(NSLOCTEXT("RPGLandmarks", "Stay", "Stay by the fire to rest."));
			}
		}
	}
	else if (Fire && (!bRested || bWantsRest) && !bFight && IsDone(*Fire))
	{
		// Only whoever stands still.
		Stayed = Player->GetVelocity().Size2D() < 20.0 ? Stayed + DeltaTime : 0.f;
		if (Stayed >= RPGLandmarks::RestSeconds || bWantsRest)
		{
			bRested = true;
			Rest(*Fire, *Player);
			URPGEventSubsystem::PlayCue(this, TEXT("WatchfireRest"));
			Announce(NSLOCTEXT("RPGLandmarks", "Rested", "You have rested. So have they."));
		}
	}
	bWantsRest = false;
}
