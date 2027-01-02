#include "World/RPGCampEncounterComponent.h"

#include "Components/PointLightComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTerrain.h"
#include "Engine/AssetManager.h"
#include "Engine/StreamableManager.h"
#include "Engine/World.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "RPG.h"
#include "World/RPGBarrierComponent.h"
#include "World/RPGOpenWorldComponent.h"

namespace RPGCamps
{
	/** Groups of guards around a ritual circle. */
	constexpr int32 MostGroups = 3;
	constexpr int32 SpotsPerCamp = 2;
	constexpr int32 LargestPack = 6;
	constexpr int32 SmallestPack = 3;
	constexpr int32 PatrolSize = 2;
	/** Quiet land, in cm. Tools/Data/world.py finds and checks the spots with the same numbers. */
	constexpr double FromFire = 1700.0;
	constexpr double FromCamp = 1450.0;
	/** However many are out tonight, a place teaches about as much as the waves of its stage did. */
	constexpr double LeastXPScale = 0.45;
	constexpr double MostXPScale = 1.3;
	/** Camps that wild land without waves is worth. */
	constexpr double CampsOfWildLand = 4.0;
	/** One patrol walks between this many camps. */
	constexpr int32 CampsPerPatrol = 3;
	/** Those who belong to no camp call each other. */
	constexpr int32 GuestCamp = 20000;
	constexpr double GroupRadius = 230.0;

	/** About one camp in five is a trap. */
	constexpr float AmbushShare = 0.22f;
	/** Who lies sees only who comes this close: below LiesBelow in RPGEnemyCharacter.cpp, or nobody would lie down. Who stands behind something sees a little further. */
	constexpr float LyingNotice = 270.f;
	constexpr float HiddenNotice = 520.f;
	constexpr double CoverNear = 260.0;
	constexpr double CoverFar = 620.0;
	constexpr int32 CoverTries = 40;

	constexpr float NoticeRange = 850.f;
	constexpr float Leash = 2600.f;
	/** A boss sleeps deeply: there is a way around each of them. Shots wake it from anywhere. */
	constexpr float BossNoticeRange = 720.f;

	/** A camp comes to life when the player is this close, and is put away when they are this far and it has given up. */
	constexpr double ComeRange = 5200.0;
	constexpr double AwayRange = 7500.0;
	constexpr double BossComeRange = 7000.0;
	constexpr float SpawnInterval = 0.06f;
	/** Nobody comes back to life in front of the player. They have to go away from it first. */
	constexpr double OutOfSight = 3600.0;
	/** Share of the maximum health that the player gets back for a dead camp. */
	constexpr float ClearHeal = 0.3f;
	/** How far away a Wanderer that got away turns up again. */
	constexpr double MovesAway = 5000.0;
	/** Nobody rests or travels with somebody awake this close. */
	constexpr double FightRange = 3000.0;

	constexpr float RiseTime = 3.f;
	constexpr double RiseRange = 520.0;
	constexpr float CircleGlowEmpty = 0.35f;
	constexpr float CircleGlowFull = 2.6f;
	constexpr float CircleLightFull = 26.f;

	/** The player's body, and a little more. */
	constexpr float PlayerRadius = 50.f;
	constexpr double BodyRadius = 42.0;
	/** Room between the player and the edge of a court before the ring closes, and how far outside it opens again. */
	constexpr double RingInside = 130.0;
	constexpr double RingOutside = 160.0;
	constexpr double RingThickness = 70.0;
	constexpr double RingStep = 20.0;
	constexpr double RingOverlap = 90.0;

	/** For each level above those that Enemies.json was made for, and the other way round below them. */
	constexpr float HealthPerLevel = 1.12f;
	constexpr float DamagePerLevel = 1.07f;
	constexpr float XPPerLevel = 1.12f;

	const FLinearColor SealColor(1.f, 0.05f, 0.03f);

	bool IsPeace()
	{
#if !UE_BUILD_SHIPPING
		static const IConsoleVariable* const Peace = IConsoleManager::Get().FindConsoleVariable(TEXT("rpg.Peace"));
		return Peace && Peace->GetBool();
#else
		return false;
#endif
	}
}

bool URPGCampEncounterComponent::FCamp::IsDead() const
{
	return !Members.ContainsByPredicate([](const FMember& Member) { return !Member.bDead; });
}

double URPGCampEncounterComponent::FCamp::GetDistance(const FVector2D& Point) const
{
	double Best = FVector2D::Distance(At, Point);
	for (const FVector& Stop : Patrol)
	{
		Best = FMath::Min(Best, FVector2D::Distance(FVector2D(Stop), Point));
	}
	return Best;
}

// --- Building --------------------------------------------------------------------------------------------------------

void URPGCampEncounterComponent::StartWorld(URPGOpenWorldComponent& InWorld, int32 Seed, const TSet<FName>& Freed, FName InBigBoss, TArray<TObjectPtr<USceneComponent>>& OutComponents,
	FRPGEncounterSpawn InSpawn)
{
	World = &InWorld;
	Spawn = InSpawn;
	// The steps of a fight in waves are not used.
	Step = EStep::Waiting;
	const TArray<FRPGPlace>& Places = World->GetPlaces();
	Kinds.SetNum(Places.Num());
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		MakeLair(Index, InBigBoss, OutComponents);
	}
	// Afterwards, because the door has a light for every boss but the big one.
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		MakeDoor(Index, OutComponents);
	}
	// A stream for each place, so that a new spot in one of them does not change all others.
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		FRandomStream Random(static_cast<int32>(HashCombine(static_cast<uint32>(Seed), GetTypeHash(Places[Index].Row.Id.ToString()))));
		MakeGuards(Index, Random);
		DrawCamps(Index, Random);
		XPScales.Add(WeighPlace(Index));
	}
	for (FLair& Lair : Lairs)
	{
		Lair.bDead = Freed.Contains(Places[Lair.Place].Row.Id);
	}
	UpdateSeals();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		KilledHandle = Events->OnEnemyKilled.AddUObject(this, &URPGCampEncounterComponent::HandleEnemyKilled);
		Events->GetEnemyStrength.BindUObject(this, &URPGCampEncounterComponent::GetStrength);
	}
	int32 Living = 0;
	for (const FCamp& Camp : Camps)
	{
		Living += Camp.Members.Num();
	}
	UE_LOG(LogRPG, Log, TEXT("World: night %d has %d camps with %d enemies, %d bosses, %d of %d seals broken"), Seed, Camps.Num(), Living, Lairs.Num(), CountBrokenSeals(), CountSeals());
}

void URPGCampEncounterComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.Remove(KilledHandle);
		Events->GetEnemyStrength.Unbind();
	}
	Super::EndPlay(EndPlayReason);
}

TArray<FName> URPGCampEncounterComponent::TakeFrom(TArray<FRPGWaveGroup>& Groups, int32 Wanted)
{
	TArray<FName> Taken;
	TArray<int32> Counts;
	int32 Total = 0;
	for (const FRPGWaveGroup& Group : Groups)
	{
		Counts.Add(Group.Count);
		Total += Group.Count;
	}
	Wanted = FMath::Min(Wanted, Total);
	while (Taken.Num() < Wanted)
	{
		// Whoever is furthest behind its share of the whole.
		int32 Best = INDEX_NONE;
		double BestLag = -TNumericLimits<double>::Max();
		for (int32 Index = 0; Index < Groups.Num(); ++Index)
		{
			const double Lag = static_cast<double>(Counts[Index]) * (Taken.Num() + 1) / Total - (Counts[Index] - Groups[Index].Count);
			if (Groups[Index].Count > 0 && Lag > BestLag)
			{
				BestLag = Lag;
				Best = Index;
			}
		}
		--Groups[Best].Count;
		Taken.Add(Groups[Best].Enemy);
	}
	return Taken;
}

URPGCampEncounterComponent::FCamp& URPGCampEncounterComponent::AddCamp(int32 PlaceIndex, const FVector2D& At, double Radius, const TArray<FName>& Enemies,
	const TArray<FVector2D>& Round, const FString& Text, FRandomStream& Random)
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	FCamp& Camp = Camps.AddDefaulted_GetRef();
	Camp.Place = PlaceIndex;
	Camp.At = At;
	Camp.Text = Text;
	for (const FVector2D& Stop : Round)
	{
		Camp.Patrol.Add(RPGTerrain::Drop(this, FVector(Place.FindOpen(Stop, 400.0), 0.0)));
	}
	// A ring around the fire. A patrol sets out in a bunch.
	const double First = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
	for (int32 Index = 0; Index < Enemies.Num(); ++Index)
	{
		const double Angle = First + UE_DOUBLE_TWO_PI * Index / Enemies.Num();
		FMember& Member = Camp.Members.AddDefaulted_GetRef();
		Member.Enemy = Enemies[Index];
		Member.Spot = Place.FindOpen(At + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * (Round.Num() > 0 ? 90.0 : Radius), 300.0);
	}
	return Camp;
}

bool URPGCampEncounterComponent::FindCover(const FRPGPlace& Place, const FVector2D& Middle, FRandomStream& Random, FVector2D& OutSpot)
{
	using namespace RPGCamps;

	for (int32 Try = 0; Try < CoverTries; ++Try)
	{
		const double Angle = Random.FRandRange(0.0, UE_DOUBLE_TWO_PI);
		const FVector2D Spot = Middle + FVector2D(FMath::Cos(Angle), FMath::Sin(Angle)) * Random.FRandRange(CoverNear, CoverFar);
		if (!Place.IsOpen(Spot, 60.0))
		{
			continue;
		}
		// Something solid on the way, but not at either end.
		constexpr int32 Looks = 12;
		for (int32 Look = 2; Look < Looks - 1; ++Look)
		{
			if (!Place.IsOpen(FMath::Lerp(Middle, Spot, static_cast<double>(Look) / Looks), 10.0))
			{
				OutSpot = Spot;
				return true;
			}
		}
	}
	return false;
}

void URPGCampEncounterComponent::MakeAmbush(FCamp& Camp, FRandomStream& Random) const
{
	using namespace RPGCamps;

	const FRPGPlace& Place = World->GetPlaces()[Camp.Place];
	const URPGDataSubsystem* Rows = URPGDataSubsystem::Get(this);
	// Slimes and crows leave no bodies that could lie here.
	const auto HasBody = [Rows](FName Enemy)
	{
		const FRPGEnemyRow* Row = Rows ? Rows->FindEnemy(Enemy) : nullptr;
		static const TSet<FName> Bodiless = { TEXT("Slime"), TEXT("CrowSwarm"), TEXT("SporeShroom") };
		return Row && !Bodiless.Contains(Row->GetVisualId());
	};
	EAmbush Kind = static_cast<EAmbush>(Random.RandRange(1, 3));
	int32 Covered = 0;
	for (int32 Index = 0; Index < Camp.Members.Num(); ++Index)
	{
		FMember& Member = Camp.Members[Index];
		if (Kind == EAmbush::Bait && Index == 0)
		{
			Member.Spot = Place.FindOpen(Camp.At, 300.0);
			continue;
		}
		FVector2D Cover;
		if (Kind != EAmbush::Dead && FindCover(Place, Camp.At, Random, Cover))
		{
			Member.Spot = Cover;
			Member.Notice = HiddenNotice;
			++Covered;
		}
		else if (HasBody(Member.Enemy))
		{
			Member.Notice = LyingNotice;
			++Covered;
		}
	}
	static const TCHAR* const Names[] = { TEXT("no ambush"), TEXT("among the dead"), TEXT("behind cover"), TEXT("around a bait") };
	static const TCHAR* const Texts[] = { TEXT(""), TEXT("Not all of the dead here are dead."), TEXT("They were waiting behind the corner."), TEXT("It was not alone.") };
	if (Covered == 0)
	{
		return;
	}
	Camp.Text = Texts[static_cast<int32>(Kind)];
	UE_LOG(LogRPG, Log, TEXT("World: an ambush of %d %s in %s at X %.0f Y %.0f"), Camp.Members.Num(), Names[static_cast<int32>(Kind)], *Place.Row.Id.ToString(), Camp.At.X, Camp.At.Y);
}

TArray<FName> URPGCampEncounterComponent::DrawPack(int32 PlaceIndex, int32 Most, FRandomStream& Random) const
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	TArray<FRPGWaveGroup> Groups;
	if (Place.Row.Packs.Num() > 0)
	{
		for (const TPair<FName, int32>& Kind : Place.Row.Packs[Random.RandRange(0, Place.Row.Packs.Num() - 1)].Enemies)
		{
			FRPGWaveGroup& Group = Groups.AddDefaulted_GetRef();
			Group.Enemy = Kind.Key;
			Group.Count = Kind.Value;
		}
	}
	else
	{
		TArray<const FRPGWave*> Sources;
		for (const FRPGFight& Fight : Place.Stage->Encounter.Fights)
		{
			for (const FRPGWave& Source : Fight.Waves)
			{
				Sources.Add(&Source);
			}
		}
		for (const FRPGWave& Source : Place.Stage->Encounter.Waves)
		{
			Sources.Add(&Source);
		}
		if (Sources.Num() > 0)
		{
			const FRPGWave& Source = *Sources[Random.RandRange(0, Sources.Num() - 1)];
			Groups = Source.Groups;
			Most = FMath::Min(Most, Source.AtOnce > 0 ? Source.AtOnce : Most);
		}
	}
	return TakeFrom(Groups, Most);
}

void URPGCampEncounterComponent::DrawCamps(int32 PlaceIndex, FRandomStream& Random)
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	TArray<FVector2D> Spots;
	for (int32 First = 0; First + 1 < Place.Row.Spots.Num(); First += 2)
	{
		Spots.Add(Place.Origin + FVector2D(Place.Row.Spots[First], Place.Row.Spots[First + 1]));
	}
	for (int32 Index = Spots.Num() - 1; Index > 0; --Index)
	{
		Spots.Swap(Index, Random.RandRange(0, Index));
	}

	TArray<FVector2D> Fires;
	for (const FRPGPlace& Other : World->GetPlaces())
	{
		for (const FRPGPlaceSpot& Fire : Other.Row.Watchfires)
		{
			Fires.Add(Other.ToWorld(Fire.At));
		}
	}
	const int32 Wanted = Place.Row.Camps > 0 ? Place.Row.Camps : FMath::DivideAndRoundUp(Spots.Num(), RPGCamps::SpotsPerCamp);
	TArray<FVector2D> Drawn;
	for (const FVector2D& Spot : Spots)
	{
		const bool bQuiet = !Fires.ContainsByPredicate([&Spot](const FVector2D& Fire) { return FVector2D::Distance(Fire, Spot) < RPGCamps::FromFire; })
			&& !Camps.ContainsByPredicate([&Spot](const FCamp& Camp) { return Camp.Patrol.IsEmpty() && FVector2D::Distance(Camp.At, Spot) < RPGCamps::FromCamp; });
		if (!bQuiet || Drawn.Num() >= Wanted)
		{
			continue;
		}
		const TArray<FName> Pack = DrawPack(PlaceIndex, RPGCamps::LargestPack, Random);
		if (Pack.Num() > 0)
		{
			Drawn.Add(Spot);
			FCamp& Camp = AddCamp(PlaceIndex, Spot, RPGCamps::GroupRadius, Pack, {}, ChooseText(Place, Pack), Random);
			// The first camp of the game plays fair.
			if (Camps.Num() > 1 && Random.FRand() < RPGCamps::AmbushShare)
			{
				MakeAmbush(Camp, Random);
			}
		}
	}
	// A few of them are always on their way from one fire to the next, or to a place where there might have been one.
	TArray<FVector2D> Round = Drawn;
	if (Round.Num() == 1)
	{
		const FVector2D* const Other = Spots.FindByPredicate([&Drawn](const FVector2D& Spot) { return FVector2D::Distance(Spot, Drawn[0]) > 800.0; });
		if (Other)
		{
			Round.Add(*Other);
		}
	}
	Round.Sort([](const FVector2D& A, const FVector2D& B) { return A.Y < B.Y; });
	for (int32 First = 0; First + 1 < Round.Num(); First += RPGCamps::CampsPerPatrol)
	{
		// A patrol on each stretch of the land, and never one between two places that are only on its border.
		const TArray<FVector2D> Way(Round.GetData() + First, FMath::Min(RPGCamps::CampsPerPatrol, Round.Num() - First));
		const FVector2D Start = Place.FindOpen((Way[0] + Way[1]) * 0.5, 900.0);
		AddCamp(PlaceIndex, Start, 0.0, DrawPack(PlaceIndex, RPGCamps::PatrolSize, Random), Way, FString(), Random);
	}
}

FString URPGCampEncounterComponent::ChooseText(const FRPGPlace& Place, const TArray<FName>& Pack)
{
	// The line that was written for the company that looks most like this one.
	FString Best;
	int32 MostShared = 0;
	const auto Look = [&Best, &MostShared, &Pack](const FString& Text, TFunctionRef<bool(FName)> Has)
	{
		int32 Shared = 0;
		for (const FName& Enemy : Pack)
		{
			Shared += Has(Enemy) ? 1 : 0;
		}
		if (Shared > MostShared)
		{
			MostShared = Shared;
			Best = Text;
		}
	};
	for (const FRPGPackRow& Row : Place.Row.Packs)
	{
		Look(Row.Text, [&Row](FName Enemy) { return Row.Enemies.Contains(Enemy); });
	}
	for (const FRPGFight& Fight : Place.Stage->Encounter.Fights)
	{
		for (const FRPGWave& Source : Fight.Waves)
		{
			Look(Source.Text, [&Source](FName Enemy) { return Source.Groups.ContainsByPredicate([Enemy](const FRPGWaveGroup& Group) { return Group.Enemy == Enemy; }); });
		}
	}
	return Best;
}

void URPGCampEncounterComponent::MakeGuards(int32 PlaceIndex, FRandomStream& Random)
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	const TArray<FRPGWave>& Waves = Place.Stage->Encounter.Waves;
	const FLair* const Lair = Lairs.FindByPredicate([PlaceIndex](const FLair& Candidate) { return Candidate.Place == PlaceIndex && Candidate.bRises; });
	if (!Lair || Waves.IsEmpty() || !Lair->Court.bIsValid)
	{
		return;
	}
	const int32 Groups = FMath::Min(RPGCamps::MostGroups, Waves.Num());
	const FVector2D Size = Lair->Court.GetSize();
	for (int32 Group = 0; Group < Groups; ++Group)
	{
		// Of more waves than groups, the later ones: they are the harder ones.
		const FRPGWave& Source = Waves[(Group + 1) * Waves.Num() / Groups - 1];
		TArray<FRPGWaveGroup> Left = Source.Groups;
		// On either side of the middle, so that there is a way past each of them.
		const FVector2D Share(Random.FRand() < 0.5f ? 0.28 : 0.72, (Group + 0.5) / Groups);
		AddCamp(PlaceIndex, Place.FindOpen(Lair->Court.Min + Size * Share, 500.0), RPGCamps::GroupRadius, TakeFrom(Left, Source.AtOnce > 0 ? FMath::Clamp(Source.AtOnce, RPGCamps::SmallestPack, RPGCamps::LargestPack) : RPGCamps::LargestPack), {},
			Source.Text, Random);
	}
}

float URPGCampEncounterComponent::WeighPlace(int32 PlaceIndex) const
{
	const URPGDataSubsystem* Rows = URPGDataSubsystem::Get(this);
	const auto GetXP = [Rows](FName Enemy)
	{
		const FRPGEnemyRow* Row = Rows ? Rows->FindEnemy(Enemy) : nullptr;
		return Row ? static_cast<double>(Row->XP) : 0.0;
	};
	const FRPGEncounterData& Encounter = World->GetPlaces()[PlaceIndex].Stage->Encounter;
	double Full = 0.0;
	const auto AddWaves = [&Full, &GetXP](const TArray<FRPGWave>& Waves)
	{
		for (const FRPGWave& Source : Waves)
		{
			for (const FRPGWaveGroup& Group : Source.Groups)
			{
				Full += GetXP(Group.Enemy) * Group.Count;
			}
		}
	};
	AddWaves(Encounter.Waves);
	for (const FRPGFight& Fight : Encounter.Fights)
	{
		AddWaves(Fight.Waves);
	}
	double Drawn = 0.0;
	int32 Standing = 0;
	for (const FCamp& Camp : Camps)
	{
		Standing += Camp.Place == PlaceIndex && Camp.Wanderer.IsNone() && Camp.Patrol.IsEmpty() ? 1 : 0;
		for (const FMember& Member : Camp.Members)
		{
			Drawn += Camp.Place == PlaceIndex && Camp.Wanderer.IsNone() ? GetXP(Member.Enemy) : 0.0;
		}
	}
	const double Share = Full > 0.0 && Drawn > 0.0 ? Full / Drawn : RPGCamps::CampsOfWildLand / FMath::Max(1, Standing);
	return static_cast<float>(FMath::Clamp(Share, RPGCamps::LeastXPScale, Full > 0.0 ? RPGCamps::MostXPScale : 1.0));
}

// --- For the night director ------------------------------------------------------------------------------------------

void URPGCampEncounterComponent::AddWanderer(int32 PlaceIndex, const FVector2D& At, const FRPGWandererRow& Row)
{
	FRandomStream Random(GetTypeHash(Row.Id));
	FCamp& Camp = AddCamp(PlaceIndex, At, 0.0, { Row.Enemy }, {}, Row.Text, Random);
	Camp.Wanderer = Row.Id;
	Camp.Extra.Health = Row.Health;
	Camp.Extra.Damage = Row.Damage;
	Camp.Extra.XP = Row.XP;
	// Its model has to be loaded as well.
	Kinds[PlaceIndex].Reset();
}

bool URPGCampEncounterComponent::FindWanderer(FName WandererId, FVector2D& OutAt) const
{
	const FCamp* const Camp = Camps.FindByPredicate([WandererId](const FCamp& Candidate) { return Candidate.Wanderer == WandererId && !Candidate.IsDead(); });
	if (Camp)
	{
		const AActor* Body = Camp->Members[0].Body.Get();
		OutAt = Body ? FVector2D(Body->GetActorLocation()) : Camp->At;
	}
	return Camp != nullptr;
}

TArray<URPGCampEncounterComponent::FSpot> URPGCampEncounterComponent::ListFreeSpots(double FromCamps, double FromBosses) const
{
	TArray<FSpot> Result;
	const TArray<FRPGPlace>& Places = World->GetPlaces();
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		for (int32 First = 0; First + 1 < Places[Index].Row.Spots.Num(); First += 2)
		{
			const FVector2D Spot = Places[Index].Origin + FVector2D(Places[Index].Row.Spots[First], Places[Index].Row.Spots[First + 1]);
			if (!Camps.ContainsByPredicate([&Spot, FromCamps](const FCamp& Camp) { return Camp.Patrol.IsEmpty() && FVector2D::Distance(Camp.At, Spot) < FromCamps; })
				&& !Lairs.ContainsByPredicate([&Spot, FromBosses](const FLair& Lair) { return FVector2D::Distance(Lair.At, Spot) < FromBosses; }))
			{
				Result.Add({ Index, Spot });
			}
		}
	}
	return Result;
}

AActor* URPGCampEncounterComponent::SpawnGuest(FName Enemy, const FVector2D& At, const FVector2D& Middle, bool bAlert)
{
	AActor* Body = Spawn.IsBound() ? Spawn.Execute(Enemy, At) : nullptr;
	if (IRPGCampMember* Member = Cast<IRPGCampMember>(Body))
	{
		FRPGCampOrders Orders;
		Orders.Camp = RPGCamps::GuestCamp;
		Orders.NoticeRange = RPGCamps::NoticeRange;
		Orders.Leash = RPGCamps::Leash;
		Orders.Middle = RPGTerrain::Drop(this, FVector(Middle, 0.0));
		Member->SetCampOrders(Orders);
		if (bAlert)
		{
			Member->Alert();
		}
		Guests.Add(Body);
	}
	return Body;
}

void URPGCampEncounterComponent::DismissGuests()
{
	for (TWeakObjectPtr<AActor>& Guest : Guests)
	{
		Dismiss(Guest);
	}
	Guests.Reset();
}

TArray<AActor*> URPGCampEncounterComponent::ListBodies(const FVector2D& Around, double Radius) const
{
	TArray<AActor*> Bodies;
	const auto Add = [&Bodies, &Around, Radius](const TWeakObjectPtr<AActor>& Body)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Body.Get());
		if (Health && Health->IsAlive() && FVector2D::Distance(FVector2D(Body->GetActorLocation()), Around) < Radius)
		{
			Bodies.Add(Body.Get());
		}
	};
	for (const FCamp& Camp : Camps)
	{
		for (const FMember& Member : Camp.Members)
		{
			Add(Member.Body);
		}
	}
	for (const TWeakObjectPtr<AActor>& Guest : Guests)
	{
		Add(Guest);
	}
	return Bodies;
}

bool URPGCampEncounterComponent::IsInLair(const FVector2D& Point) const
{
	return Lairs.ContainsByPredicate([&Point](const FLair& Lair) { return Lair.Court.bIsValid && Lair.Court.ExpandBy(300.0).IsInsideOrOn(Point); });
}

bool URPGCampEncounterComponent::CanReach(const FVector2D& From, const FVector2D& To) const
{
	if (IsDoorOpen())
	{
		return true;
	}
	FVector2D Last = From;
	for (const FVector2D& Point : World->FindPassages(From, To))
	{
		const int32 Steps = FMath::Max(1, FMath::CeilToInt32(FVector2D::Distance(Last, Point) / 60.0));
		for (int32 Index = 0; Index <= Steps; ++Index)
		{
			if (Door->Touches(FMath::Lerp(Last, Point, static_cast<double>(Index) / Steps), 40.f))
			{
				return false;
			}
		}
		Last = Point;
	}
	return true;
}

// --- Bosses ----------------------------------------------------------------------------------------------------------

TArray<FBox2D> URPGCampEncounterComponent::MakeRing(const FRPGPlace& Place, const FBox2D& Court) const
{
	using namespace RPGCamps;

	TArray<FBox2D> Ring;
	for (int32 Side = 0; Side < 4; ++Side)
	{
		// The first two sides run along Y, the others along X.
		const bool bAlongY = Side < 2;
		const double Half = RingThickness * 0.5;
		const double Line = Side == 0 ? Court.Min.X - Half : Side == 1 ? Court.Max.X + Half : Side == 2 ? Court.Min.Y - Half : Court.Max.Y + Half;
		const double First = bAlongY ? Court.Min.Y : Court.Min.X;
		const double Last = bAlongY ? Court.Max.Y : Court.Max.X;
		TOptional<double> Begun;
		for (double At = First; At <= Last + RingStep; At += RingStep)
		{
			const bool bOpen = At <= Last && Place.IsOpen(bAlongY ? FVector2D(Line, At) : FVector2D(At, Line), BodyRadius);
			if (bOpen && !Begun.IsSet())
			{
				Begun = At;
			}
			else if (!bOpen && Begun.IsSet())
			{
				const double Low = Begun.GetValue() - RingOverlap;
				const double High = At + RingOverlap;
				Ring.Add(bAlongY ? FBox2D(FVector2D(Line - Half, Low), FVector2D(Line + Half, High)) : FBox2D(FVector2D(Low, Line - Half), FVector2D(High, Line + Half)));
				Begun.Reset();
			}
		}
	}
	return Ring;
}

void URPGCampEncounterComponent::MakeLair(int32 PlaceIndex, FName BigBoss, TArray<TObjectPtr<USceneComponent>>& OutComponents)
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	const FRPGEncounterData& Encounter = Place.Stage->Encounter;
	if (Place.Row.Boss.IsNone())
	{
		return;
	}
	FLair Lair;
	Lair.Place = PlaceIndex;
	Lair.Enemy = Place.Row.Boss;
	Lair.bBig = Lair.Enemy == BigBoss;
	if (Encounter.IsPath())
	{
		Lair.At = Place.ToWorld(Encounter.Boss.At);
		Lair.Court = Place.BoxToWorld(Encounter.Boss.Court);
		Lair.Hides = Encounter.Boss.Hides;
	}
	else if (Place.Stage->Ritual.Num() == 2)
	{
		Lair.At = Place.ToWorld(Place.Stage->Ritual);
		Lair.bRises = true;
		if (const FBox2D* Floor = Place.Floors.FindByPredicate([&Lair](const FBox2D& Candidate) { return Candidate.IsInsideOrOn(Lair.At); }))
		{
			Lair.Court = *Floor;
		}
	}
	else
	{
		UE_LOG(LogRPG, Error, TEXT("World: %s has a boss, but its stage has no place for one"), *Place.Row.Id.ToString());
		return;
	}
	if (Lair.Court.bIsValid)
	{
		for (const FBox2D& Area : MakeRing(Place, Lair.Court))
		{
			URPGBarrierComponent* Barrier = NewObject<URPGBarrierComponent>(GetOwner());
			Barrier->SetMobility(EComponentMobility::Movable);
			Barrier->SetupAttachment(GetOwner()->GetRootComponent());
			Barrier->RegisterComponent();
			OutComponents.Add(Barrier);
			Barrier->Setup(Area, PlaceIndex, OutComponents);
			Lair.Ring.Add(Barrier);
		}
	}
	Lairs.Add(MoveTemp(Lair));
}

void URPGCampEncounterComponent::MakeDoor(int32 PlaceIndex, TArray<TObjectPtr<USceneComponent>>& OutComponents)
{
	const FRPGPlace& Place = World->GetPlaces()[PlaceIndex];
	const FBox2D Area = Place.BoxToWorld(Place.Row.Door);
	if (!Area.bIsValid || Door.IsValid())
	{
		return;
	}
	URPGBarrierComponent* Barrier = NewObject<URPGBarrierComponent>(GetOwner());
	Barrier->SetMobility(EComponentMobility::Movable);
	Barrier->SetupAttachment(GetOwner()->GetRootComponent());
	Barrier->RegisterComponent();
	OutComponents.Add(Barrier);
	Barrier->Setup(Area, INDEX_NONE, OutComponents);
	Barrier->SetClosed(true);
	Door = Barrier;

	// A light for each seal, side by side along the door.
	const int32 Seals = CountSeals();
	const FVector2D Size = Area.GetSize();
	for (int32 Index = 0; Index < Seals; ++Index)
	{
		const double Along = (Index + 0.5) / Seals;
		const FVector2D Point = Area.Min + Size * (Size.X > Size.Y ? FVector2D(Along, 0.5) : FVector2D(0.5, Along));
		UPointLightComponent* Light = NewObject<UPointLightComponent>(GetOwner());
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetupAttachment(GetOwner()->GetRootComponent());
		Light->SetRelativeLocation(FVector(Point, 150.0));
		Light->SetCastShadows(false);
		Light->SetIntensityUnits(ELightUnits::Candelas);
		Light->SetIntensity(24.f);
		Light->SetLightColor(RPGCamps::SealColor);
		Light->SetAttenuationRadius(520.f);
		Light->RegisterComponent();
		OutComponents.Add(Light);
		SealLights.Add(Light);
	}
}

// --- Course ----------------------------------------------------------------------------------------------------------

bool URPGCampEncounterComponent::IsAwake(const AActor* Body)
{
	const IRPGCampMember* Member = Cast<IRPGCampMember>(Body);
	return Member && Member->IsAwake();
}

void URPGCampEncounterComponent::Dismiss(TWeakObjectPtr<AActor>& Body)
{
	// The dead lie where they fell.
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Body.Get());
	if (Health && Health->IsAlive())
	{
		Body->Destroy();
	}
	Body.Reset();
}

bool URPGCampEncounterComponent::AreKindsLoaded(int32 PlaceIndex)
{
	TSharedPtr<FStreamableHandle>& Handle = Kinds[PlaceIndex];
	if (Handle)
	{
		return Handle->HasLoadCompleted();
	}
	const URPGDataSubsystem* Rows = URPGDataSubsystem::Get(this);
	TSet<FName> Visuals;
	const auto Add = [Rows, &Visuals](FName Enemy)
	{
		if (const FRPGEnemyRow* Row = Rows ? Rows->FindEnemy(Enemy) : nullptr)
		{
			Visuals.Add(Row->GetVisualId());
		}
	};
	for (const FCamp& Camp : Camps)
	{
		for (const FMember& Member : Camp.Members)
		{
			if (Camp.Place == PlaceIndex)
			{
				Add(Member.Enemy);
			}
		}
	}
	for (const FLair& Lair : Lairs)
	{
		if (Lair.Place == PlaceIndex && !Lair.bDead)
		{
			Add(Lair.Enemy);
		}
	}
	TArray<FSoftObjectPath> Paths;
	for (const FName Visual : Visuals)
	{
		const FString Id = Visual.ToString();
		TArray<FString> Names = { TEXT("SK_") + Id };
		for (const TCHAR* Action : { TEXT("Idle"), TEXT("Walk"), TEXT("Attack"), TEXT("Cast"), TEXT("Hit"), TEXT("Death"), TEXT("Sleep"), TEXT("Wake") })
		{
			Names.Add(FString::Printf(TEXT("A_%s_%s"), *Id, Action));
		}
		for (const FString& Name : Names)
		{
			const FString Package = TEXT("/Game/Characters") / Id / Name;
			if (FPackageName::DoesPackageExist(Package))
			{
				Paths.Emplace(FString::Printf(TEXT("%s.%s"), *Package, *Name));
			}
		}
	}
	if (Paths.IsEmpty())
	{
		return true;
	}
	Handle = UAssetManager::GetStreamableManager().RequestAsyncLoad(Paths);
	return !Handle;
}

void URPGCampEncounterComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	// Not that of the fight in waves.
	UActorComponent::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!World)
	{
		return;
	}
	if (bCountSeals)
	{
		bCountSeals = false;
		UpdateSeals();
	}
	APawn* Player = FindPlayer();
	if (!Player)
	{
		return;
	}
	NextSpawn -= DeltaTime;
	TickCamps(Player);
	for (FLair& Lair : Lairs)
	{
		TickLair(Lair, Player, DeltaTime);
	}
}

void URPGCampEncounterComponent::MoveWanderer(FCamp& Camp, const FVector2D& Eye)
{
	FMember& Member = Camp.Members[0];
	Member.Body.Reset();
	Camp.bNoticed = false;
	Camp.bWaits = true;
	const TArray<FSpot> Spots = ListFreeSpots(RPGCamps::FromCamp, RPGCamps::FightRange * 2.0).FilterByPredicate([this, &Eye](const FSpot& Spot)
	{
		return FVector2D::Distance(Spot.At, Eye) > RPGCamps::MovesAway && CanReach(Eye, Spot.At);
	});
	if (Spots.Num() > 0)
	{
		const FSpot& Where = Spots[FMath::RandHelper(Spots.Num())];
		Camp.Place = Where.Place;
		Camp.At = Where.At;
		Member.Spot = World->GetPlaces()[Where.Place].FindOpen(Where.At, 300.0);
		Kinds[Where.Place].Reset();
	}
	UE_LOG(LogRPG, Log, TEXT("World: %s got away, and is in %s now"), *Camp.Wanderer.ToString(), *World->GetPlaces()[Camp.Place].Row.Id.ToString());
}

void URPGCampEncounterComponent::TickCamps(const APawn* Player)
{
	using namespace RPGCamps;

	const FVector2D Eye(Player->GetActorLocation());
	const TArray<FRPGPlace>& Places = World->GetPlaces();
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		if (Places[Index].State == ERPGPlaceState::Away)
		{
			Kinds[Index].Reset();
		}
	}
	for (int32 Index = 0; Index < Camps.Num(); ++Index)
	{
		FCamp& Camp = Camps[Index];
		if (!Camp.Wanderer.IsNone() && !Camp.IsDead() && Camp.Members[0].Body.IsStale())
		{
			// Not put away by anyone here, and not killed either.
			MoveWanderer(Camp, Eye);
		}
		const bool bHere = Places[Camp.Place].State == ERPGPlaceState::Here;
		const double Distance = Camp.GetDistance(Eye);
		bool bAwake = false;
		for (const FMember& Member : Camp.Members)
		{
			bAwake |= IsAwake(Member.Body.Get());
		}
		if (bAwake && !Camp.bNoticed)
		{
			Camp.bNoticed = true;
			Announce(FText::FromString(Camp.Text));
		}
		if ((Distance > AwayRange && !bAwake) || !Places[Camp.Place].IsLive())
		{
			for (FMember& Member : Camp.Members)
			{
				Dismiss(Member.Body);
			}
			if (bAwake && !Camp.Wanderer.IsNone())
			{
				// The player left in the middle of it.
				MoveWanderer(Camp, Eye);
			}
			continue;
		}
		Camp.bWaits &= Distance < OutOfSight;
		if (!bHere || Camp.bWaits || Distance > ComeRange || NextSpawn > 0.f || Camp.IsDead() || IsPeace() || !AreKindsLoaded(Camp.Place))
		{
			continue;
		}
		// One in every few frames. Their models are large.
		FMember* const Next = Camp.Members.FindByPredicate([](const FMember& Member) { return !Member.bDead && !Member.Body.IsValid(); });
		if (!Next)
		{
			continue;
		}
		NextSpawn = SpawnInterval;
		AActor* Body = Spawn.IsBound() ? Spawn.Execute(Next->Enemy, Next->Spot) : nullptr;
		IRPGCampMember* Member = Cast<IRPGCampMember>(Body);
		if (!Member)
		{
			UE_LOG(LogRPG, Warning, TEXT("World: '%s' could not be spawned. Its camp goes on without it."), *Next->Enemy.ToString());
			Next->bDead = true;
			continue;
		}
		Next->Body = Body;
		FRPGCampOrders Orders;
		Orders.Camp = Index;
		Orders.NoticeRange = Next->Notice;
		Orders.Leash = Leash;
		Orders.Middle = RPGTerrain::Drop(this, FVector(Camp.At, 0.0));
		Orders.Patrol = Camp.Patrol;
		Member->SetCampOrders(Orders);
		if (!Camp.Wanderer.IsNone())
		{
			Member->Strengthen(Camp.Extra.Health, Camp.Extra.Damage, Camp.Extra.XP);
		}
	}
	Guests.RemoveAll([&Eye](TWeakObjectPtr<AActor>& Guest)
	{
		if (Guest.IsValid() && !IsAwake(Guest.Get()) && FVector2D::Distance(FVector2D(Guest->GetActorLocation()), Eye) > AwayRange)
		{
			Dismiss(Guest);
		}
		return !Guest.IsValid();
	});
}

void URPGCampEncounterComponent::SpawnBoss(FLair& Lair)
{
	bSpawnsBoss = true;
	AActor* Body = Spawn.IsBound() ? Spawn.Execute(Lair.Enemy, Lair.At) : nullptr;
	bSpawnsBoss = false;
	IRPGCampMember* Member = Cast<IRPGCampMember>(Body);
	if (!Member)
	{
		// Without its boss the world still has to go on.
		UE_LOG(LogRPG, Error, TEXT("World: the boss '%s' could not be spawned and counts as dead"), *Lair.Enemy.ToString());
		Lair.bDead = true;
		bCountSeals = true;
		OnPlaceFreed.ExecuteIfBound(World->GetPlaces()[Lair.Place].Row.Id);
		return;
	}
	Lair.Body = Body;
	FRPGCampOrders Orders;
	// Its own number, far from those of the camps.
	Orders.Camp = 10000 + Lair.Place;
	Orders.NoticeRange = RPGCamps::BossNoticeRange;
	Orders.Middle = RPGTerrain::Drop(this, FVector(Lair.At, 0.0));
	Member->SetCampOrders(Orders);
	if (Lair.bRises)
	{
		// The player called it.
		Member->Alert();
	}
}

void URPGCampEncounterComponent::CloseRing(FLair& Lair, bool bClose)
{
	if (Lair.bClosed == bClose)
	{
		return;
	}
	Lair.bClosed = bClose;
	for (const TWeakObjectPtr<URPGBarrierComponent>& Barrier : Lair.Ring)
	{
		if (Barrier.IsValid())
		{
			Barrier->SetClosed(bClose);
		}
	}
}

void URPGCampEncounterComponent::TickLair(FLair& Lair, APawn* Player, float DeltaTime)
{
	using namespace RPGCamps;

	const FRPGPlace& Place = World->GetPlaces()[Lair.Place];
	const FVector2D Eye(Player->GetActorLocation());
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	const bool bAlive = Health && Health->IsAlive();
	const double Distance = FVector2D::Distance(Eye, Lair.At);
	if (Place.State != ERPGPlaceState::Here)
	{
		if (!Place.IsLive())
		{
			Dismiss(Lair.Body);
			CloseRing(Lair, false);
			Lair.Rising = -1.f;
		}
		return;
	}
	if (Lair.bDead || Lair.Body.IsValid())
	{
		// Cheap, and right again after every time that the place was built anew.
		World->HidePart(Lair.Place, Lair.Hides);
	}

	if (Lair.bRises)
	{
		int32 Camped = 0;
		int32 Fallen = 0;
		for (const FCamp& Camp : Camps)
		{
			if (Camp.Place == Lair.Place && Lair.Court.IsInsideOrOn(Camp.At))
			{
				++Camped;
				Fallen += Camp.IsDead() ? 1 : 0;
			}
		}
		const bool bFull = Fallen >= Camped;
		if (!Lair.bDead && !Lair.Body.IsValid() && !IsPeace() && bFull && bAlive)
		{
			if (Lair.Rising < 0.f && Distance < RiseRange && AreKindsLoaded(Lair.Place))
			{
				Lair.Rising = RiseTime;
				Announce(NSLOCTEXT("RPGEncounter", "Rising", "The circle has drunk enough."));
				Ritual = Lair.At;
				ClearCircle(Player);
			}
			else if (Lair.Rising >= 0.f)
			{
				Lair.Rising -= DeltaTime;
				if (Lair.Rising < 0.f)
				{
					Ritual = Lair.At;
					ClearCircle(Player);
					SpawnBoss(Lair);
				}
			}
		}
		else
		{
			Lair.Rising = -1.f;
		}
		// Every fallen camp lights the circle further.
		const float Flare = Lair.Rising >= 0.f ? 1.f + 1.6f * FMath::Square(1.f - Lair.Rising / RiseTime) : 1.f;
		Lair.Charge = FMath::FInterpTo(Lair.Charge, Lair.bDead ? 0.f : Flare * Fallen / FMath::Max(1, Camped), DeltaTime, 1.8f);
		if (UMaterialInstanceDynamic* Glow = Place.Builder.GetCircle())
		{
			Glow->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(CircleGlowEmpty, CircleGlowFull, Lair.Charge));
		}
		if (UPointLightComponent* Light = Place.Builder.GetCircleLight())
		{
			Light->SetIntensity(CircleLightFull * Lair.Charge);
		}
	}
	else if (!Lair.bDead && !Lair.Body.IsValid() && Distance < BossComeRange && !IsPeace() && AreKindsLoaded(Lair.Place))
	{
		SpawnBoss(Lair);
	}

	// The ring
	const bool bFights = !Lair.bDead && bAlive && (IsAwake(Lair.Body.Get()) || Lair.Rising >= 0.f);
	if (!bFights || !Lair.Court.ExpandBy(RingOutside).IsInsideOrOn(Eye))
	{
		CloseRing(Lair, false);
	}
	else if (!Lair.bClosed && Lair.Court.ExpandBy(-RingInside).IsInsideOrOn(Eye)
		&& !Lair.Ring.ContainsByPredicate([&Eye](const TWeakObjectPtr<URPGBarrierComponent>& Barrier) { return Barrier.IsValid() && Barrier->Touches(Eye, PlayerRadius); }))
	{
		CloseRing(Lair, true);
	}
}

void URPGCampEncounterComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	const AActor* Body = Event.Enemy.Get();
	for (FLair& Lair : Lairs)
	{
		if (!Lair.bDead && Body && Lair.Body.Get() == Body)
		{
			Lair.bDead = true;
			CloseRing(Lair, false);
			// After everyone has heard of the death, the seal breaks.
			bCountSeals = true;
			const FName PlaceId = World->GetPlaces()[Lair.Place].Row.Id;
			UE_LOG(LogRPG, Log, TEXT("World: %s is dead, %s is free"), *Lair.Enemy.ToString(), *PlaceId.ToString());
			OnPlaceFreed.ExecuteIfBound(PlaceId);
			return;
		}
	}
	for (FCamp& Camp : Camps)
	{
		FMember* const Member = Body ? Camp.Members.FindByPredicate([Body](const FMember& Candidate) { return Candidate.Body.Get() == Body; }) : nullptr;
		if (!Member)
		{
			continue;
		}
		Member->bDead = true;
		if (!Camp.Wanderer.IsNone())
		{
			OnWandererKilled.ExecuteIfBound(Camp.Wanderer, Event.Location);
			return;
		}
		if (Camp.IsDead() && !Camp.bCleared)
		{
			Camp.bCleared = true;
			UE_LOG(LogRPG, Log, TEXT("World: a camp of %d in %s is dead"), Camp.Members.Num(), *World->GetPlaces()[Camp.Place].Row.Id.ToString());
			if (URPGHealthComponent* Health = URPGHealthComponent::Find(FindPlayer()))
			{
				Health->Heal(Health->GetMaxHealth() * RPGCamps::ClearHeal);
			}
		}
		return;
	}
}

void URPGCampEncounterComponent::Rest(bool bHealBosses, const FVector2D& Eye)
{
	for (FCamp& Camp : Camps)
	{
		// Whoever dies under a boss that has risen does not have to call it again.
		const bool bStaysDead = (!Camp.Wanderer.IsNone() && Camp.IsDead()) || (!bHealBosses && Camp.IsDead()
			&& Lairs.ContainsByPredicate([&Camp](const FLair& Lair) { return Lair.bRises && Lair.Place == Camp.Place && (Lair.Body.IsValid() || Lair.Rising >= 0.f); }));
		if (bStaysDead)
		{
			continue;
		}
		// Nobody appears or disappears in sight of the fire. But who guards a circle is back at once: on the way from the nearest fire nobody
		// ever gets out of their sight, and without them its boss cannot be called.
		const bool bGuards = Lairs.ContainsByPredicate([&Camp](const FLair& Lair) { return Lair.bRises && Lair.Place == Camp.Place && Lair.Court.IsInsideOrOn(Camp.At); });
		Camp.bWaits = !bGuards && Camp.GetDistance(Eye) < RPGCamps::OutOfSight;
		for (FMember& Member : Camp.Members)
		{
			if (!Camp.bWaits || Member.bDead)
			{
				Dismiss(Member.Body);
			}
			Member.bDead = false;
		}
		Camp.bNoticed = false;
		Camp.bCleared = false;
	}
	for (FLair& Lair : Lairs)
	{
		CloseRing(Lair, false);
		Lair.Rising = -1.f;
		const URPGHealthComponent* Wounds = URPGHealthComponent::Find(Lair.Body.Get());
		if (bHealBosses && !Lair.bDead && Wounds && (Lair.bRises || Wounds->GetHealthFraction() < 1.f))
		{
			Dismiss(Lair.Body);
		}
	}
	DismissGuests();
	OnRest.Broadcast();
}

// --- Seals -----------------------------------------------------------------------------------------------------------

int32 URPGCampEncounterComponent::CountSeals() const
{
	int32 Count = 0;
	for (const FLair& Lair : Lairs)
	{
		Count += Lair.bBig ? 0 : 1;
	}
	return Count;
}

int32 URPGCampEncounterComponent::CountBrokenSeals() const
{
	int32 Count = 0;
	for (const FLair& Lair : Lairs)
	{
		Count += !Lair.bBig && Lair.bDead ? 1 : 0;
	}
	return Count;
}

bool URPGCampEncounterComponent::IsDoorOpen() const
{
	return !Door.IsValid() || !Door->IsClosed();
}

void URPGCampEncounterComponent::UpdateSeals()
{
	const int32 Broken = CountBrokenSeals();
	const int32 Left = CountSeals() - Broken;
	int32 Burning = 0;
	for (const TWeakObjectPtr<UPointLightComponent>& Light : SealLights)
	{
		Burning += Light.IsValid() && Light->IsVisible() ? 1 : 0;
	}
	for (int32 Index = 0; Index < SealLights.Num(); ++Index)
	{
		if (SealLights[Index].IsValid())
		{
			SealLights[Index]->SetVisibility(Index >= Broken);
		}
	}
	if (Door.IsValid())
	{
		Door->SetClosed(Left > 0);
	}
	// Silent when a saved world begins.
	if (!KilledHandle.IsValid() || Burning <= Left)
	{
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("SealBreaks"));
	if (ARPGFXField* Field = ARPGFXField::Get(this))
	{
		Field->Shake(1.2f);
	}
	Announce(Left > 0
		? FText::Format(NSLOCTEXT("RPGEncounter", "SealBreaks", "Far away a seal breaks. {0} {0}|plural(one=still holds,other=still hold)."), Left)
		: NSLOCTEXT("RPGEncounter", "LastSeal", "The last seal breaks. The door of the castle stands open."));
}

// --- Strength --------------------------------------------------------------------------------------------------------

FRPGEnemyStrength URPGCampEncounterComponent::GetStrength(const FVector& Location) const
{
	FRPGEnemyStrength Strength;
	const FRPGPlace* Place = World ? World->FindPlaceAt(FVector2D(Location)) : nullptr;
	if (!Place || Place->Row.RowLevels.Num() != 2)
	{
		return Strength;
	}
	int32 Level = 1;
	if (const APawn* Player = FindPlayer())
	{
		for (const UActorComponent* Component : Player->GetComponents())
		{
			if (const IRPGProgressSource* Source = Cast<IRPGProgressSource>(Component))
			{
				Level = Source->GetProgress().Level;
			}
		}
	}
	Level = FMath::Clamp(Level, Place->Row.LevelMin, FMath::Max(Place->Row.LevelMin, Place->Row.LevelMax));
	const int32 Steps = Level > Place->Row.RowLevels[1] ? Level - Place->Row.RowLevels[1] : FMath::Min(0, Level - Place->Row.RowLevels[0]);
	Strength.Health = FMath::Pow(RPGCamps::HealthPerLevel, static_cast<float>(Steps));
	Strength.Damage = FMath::Pow(RPGCamps::DamagePerLevel, static_cast<float>(Steps));
	Strength.XP = FMath::Pow(RPGCamps::XPPerLevel, static_cast<float>(Steps));
	const int32 PlaceIndex = World->GetPlaces().IndexOfByPredicate([Place](const FRPGPlace& Candidate) { return &Candidate == Place; });
	// Bosses and their brood stand in their court. Their row is right as it is.
	const bool bInLair = Lairs.ContainsByPredicate([PlaceIndex, &Location](const FLair& Lair)
	{
		return Lair.Place == PlaceIndex && !Lair.bRises && Lair.Court.bIsValid && Lair.Court.IsInsideOrOn(FVector2D(Location));
	});
	Strength.XP *= !bInLair && !bSpawnsBoss && XPScales.IsValidIndex(PlaceIndex) ? XPScales[PlaceIndex] : 1.f;
	return Strength;
}

// --- Questions -------------------------------------------------------------------------------------------------------

bool URPGCampEncounterComponent::IsFightRunning() const
{
	const APawn* Player = FindPlayer();
	if (!Player)
	{
		return false;
	}
	const auto IsNear = [Player](const AActor* Body)
	{
		return IsAwake(Body) && FVector::Dist2D(Body->GetActorLocation(), Player->GetActorLocation()) < RPGCamps::FightRange;
	};
	return Lairs.ContainsByPredicate([&IsNear](const FLair& Lair) { return Lair.bClosed || Lair.Rising >= 0.f || IsNear(Lair.Body.Get()); })
		|| Guests.ContainsByPredicate([&IsNear](const TWeakObjectPtr<AActor>& Guest) { return IsNear(Guest.Get()); })
		|| Camps.ContainsByPredicate([&IsNear](const FCamp& Camp)
		{
			return Camp.Members.ContainsByPredicate([&IsNear](const FMember& Member) { return IsNear(Member.Body.Get()); });
		});
}

FVector2D URPGCampEncounterComponent::GetMiddle() const
{
	const APawn* Player = FindPlayer();
	const FVector2D Eye = Player ? FVector2D(Player->GetActorLocation()) : FVector2D::ZeroVector;
	for (const FLair& Lair : Lairs)
	{
		if (Lair.bClosed && Lair.Court.bIsValid)
		{
			return Lair.Court.GetCenter();
		}
	}
	FVector2D Best = Eye;
	double Closest = TNumericLimits<double>::Max();
	for (const FCamp& Camp : Camps)
	{
		for (const FMember& Member : Camp.Members)
		{
			if (IsAwake(Member.Body.Get()) && FVector2D::Distance(Camp.At, Eye) < Closest)
			{
				Closest = FVector2D::Distance(Camp.At, Eye);
				Best = Camp.At;
			}
		}
	}
	return Best;
}

bool URPGCampEncounterComponent::GetCheckpoint(FVector2D& OutPoint) const
{
	if (!Checkpoint.IsSet())
	{
		return false;
	}
	OutPoint = Checkpoint.GetValue();
	return true;
}

TArray<URPGCampEncounterComponent::FTarget> URPGCampEncounterComponent::ListTargets() const
{
	TArray<FTarget> Targets;
	for (const FLair& Lair : Lairs)
	{
		if (!Lair.bDead && (!Lair.bBig || IsDoorOpen()))
		{
			Targets.Add({ World->GetPlaces()[Lair.Place].Row.Id, Lair.At, true });
		}
	}
	for (const FCamp& Camp : Camps)
	{
		const FRPGPlace& Place = World->GetPlaces()[Camp.Place];
		const bool bBehindDoor = Lairs.ContainsByPredicate([&Camp](const FLair& Lair) { return Lair.bBig && Lair.Place == Camp.Place; });
		if (!Camp.IsDead() && (!bBehindDoor || IsDoorOpen()))
		{
			// Somebody may have walked away from it.
			const FMember* const Left = Camp.Members.FindByPredicate([](const FMember& Member) { return !Member.bDead && Member.Body.IsValid(); });
			if (!Left && Camp.bWaits)
			{
				// Nobody comes back while the player stands there.
				continue;
			}
			Targets.Add({ Place.Row.Id, Left ? FVector2D(Left->Body->GetActorLocation()) : Camp.At, false });
		}
	}
	return Targets;
}

void URPGCampEncounterComponent::SkipToBoss()
{
	APawn* Player = FindPlayer();
	if (!Player)
	{
		return;
	}
	const FVector2D Eye(Player->GetActorLocation());
	FLair* Best = nullptr;
	for (FLair& Lair : Lairs)
	{
		if (!Lair.bDead && (!Best || FVector2D::Distance(Lair.At, Eye) < FVector2D::Distance(Best->At, Eye)))
		{
			Best = &Lair;
		}
	}
	if (!Best)
	{
		return;
	}
	for (FCamp& Camp : Camps)
	{
		if (Camp.Place == Best->Place)
		{
			for (FMember& Member : Camp.Members)
			{
				Dismiss(Member.Body);
				Member.bDead = true;
			}
		}
	}
	const FVector2D Point = World->GetPlaces()[Best->Place].FindOpen(Best->At - FVector2D(360.0, 0.0), 600.0);
	World->LoadAround(Point);
	Player->SetActorLocation(RPGTerrain::Stand(*Player, Point), false, nullptr, ETeleportType::TeleportPhysics);
}
