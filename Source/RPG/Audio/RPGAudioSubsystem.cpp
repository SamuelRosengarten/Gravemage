#include "Audio/RPGAudioSubsystem.h"

#include "Audio/RPGAudioMixer.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/WorldSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/UnrealType.h"

namespace RPGAudioTuning
{
	constexpr float PlayerStrideLength = 165.f;
	constexpr float KnightStrideLength = 125.f;
	constexpr float BossStrideLength = 190.f;
	/** Creatures with steps of their own. */
	constexpr float BeastStrideLength = 130.f;
	/** Only the dash is this fast. Knockback is not. */
	constexpr float DashSpeed = 1400.f;
	constexpr float BossChargeSpeed = 1000.f;
	constexpr float HazardFallTime = 0.5f;

	constexpr float LowHealth = 0.35f;
	constexpr float HearingRange = 2600.f;
	/** A foe that starts to move this close to the player has seen them. */
	constexpr float NoticeRange = 1400.f;
	/** How long after the last blow the calm of a place returns, and how long it takes to come back. */
	constexpr float FightSeconds = 5.f;
	constexpr float CalmFadeSeconds = 9.f;
	/** Old places to stand still at: standing stones, ruins and great mushrooms, each only where enough of them stand together. */
	constexpr int32 QuietKinds = 3;
	constexpr int32 QuietNeeds[QuietKinds] = { 4, 2, 2 };
	constexpr double QuietSpread[QuietKinds] = { 700.0, 900.0, 700.0 };
	/** A glade has no tree this close. */
	constexpr double GladeRadius = 550.0;
	constexpr int32 FireLoops = 3;
	const ANSICHAR* const FireKeys[FireLoops] = { "Fire0", "Fire1", "Fire2" };
	const ANSICHAR* const BurnKeys[FireLoops] = { "Burn0", "Burn1", "Burn2" };
	/** What the scenery has set alight glows this much in its cracks, and what has burnt down glows less. */
	constexpr float BurningEmber = 0.45f;
	/** Without a zone for this long, the game must be showing its title. */
	constexpr float TitleAfterSeconds = 1.5f;

	bool IsNamed(const AActor& Actor, const TCHAR* Part)
	{
		return Actor.GetClass()->GetName().Contains(Part);
	}

	FString ElementName(ERPGElement Element)
	{
		return StaticEnum<ERPGElement>()->GetNameStringByValue(static_cast<int64>(Element));
	}

	UActorComponent* FindTelegraph(const AActor& Actor)
	{
		for (UActorComponent* Component : Actor.GetComponents())
		{
			if (Component && Component->GetClass()->GetName().Contains(TEXT("TelegraphComponent")))
			{
				return Component;
			}
		}
		return nullptr;
	}

	/** Enemies keep their data row in a property called Row. */
	const FRPGEnemyRow* FindEnemyRow(const AActor& Actor)
	{
		const FStructProperty* Property = CastField<FStructProperty>(Actor.GetClass()->FindPropertyByName(TEXT("Row")));
		return Property && Property->Struct == FRPGEnemyRow::StaticStruct() ? Property->ContainerPtrToValuePtr<FRPGEnemyRow>(&Actor) : nullptr;
	}

	/** Variants wear the model of another enemy and should sound like it. */
	FName GetLook(const FRPGEnemyRow& Row)
	{
		const FNameProperty* Property = CastField<FNameProperty>(FRPGEnemyRow::StaticStruct()->FindPropertyByName(TEXT("VisualId")));
		const FName Look = Property ? Property->GetPropertyValue_InContainer(&Row) : NAME_None;
		return Look.IsNone() ? Row.Id : Look;
	}

	void PlayCommand(const TArray<FString>& Args, UWorld* World)
	{
		URPGAudioSubsystem* Audio = URPGAudioSubsystem::Get(World);
		if (Audio && Args.Num() == 1)
		{
			Audio->PlayCue(FName(*Args[0]));
		}
	}

	void TitleCommand(const TArray<FString>& Args, UWorld* World)
	{
		URPGAudioSubsystem* Audio = URPGAudioSubsystem::Get(World);
		if (Audio && Args.Num() == 1)
		{
			Audio->SetTitleScreen(FCString::Atoi(*Args[0]) != 0);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs SoundCommand(
		TEXT("rpg.Sound"),
		TEXT("Plays a sound, for testing: rpg.Sound <Cue>"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&PlayCommand));

	FAutoConsoleCommandWithWorldAndArgs TitleMusicCommand(
		TEXT("rpg.TitleMusic"),
		TEXT("Switches the title music on (1) or off (0)"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&TitleCommand));
}

// --- Life ------------------------------------------------------------------------------------------------------------

URPGAudioSubsystem* URPGAudioSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<URPGAudioSubsystem>() : nullptr;
}

bool URPGAudioSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

bool URPGAudioSubsystem::ShouldCreateSubsystem(UObject* Outer) const
{
	// False with -nosound, on servers and in commandlets.
	return FApp::CanEverRenderAudio() && Super::ShouldCreateSubsystem(Outer);
}

void URPGAudioSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);

	if (URPGEventSubsystem* Events = Collection.InitializeDependency<URPGEventSubsystem>())
	{
		Events->OnDamageDealt.AddUObject(this, &URPGAudioSubsystem::HandleDamage);
		Events->OnEnemyKilled.AddUObject(this, &URPGAudioSubsystem::HandleKill);
		Events->OnBossStateChanged.AddUObject(this, &URPGAudioSubsystem::HandleBossState);
		Events->OnZoneEntered.AddUObject(this, &URPGAudioSubsystem::HandleZoneEntered);
		Events->OnPlaceEntered.AddUObject(this, &URPGAudioSubsystem::HandlePlaceEntered);
		Events->OnSoundCue.AddUObject(this, &URPGAudioSubsystem::HandleSoundCue);
		Events->OnSoundCueAt.AddWeakLambda(this, [this](FName Name, const FVector& Location) { Play(Name, Location); });
		Events->OnTitleScreen.AddUObject(this, &URPGAudioSubsystem::SetTitleScreen);
		Events->OnItemPickedUp.AddUObject(this, &URPGAudioSubsystem::HandlePickup);
		Events->OnLevelUp.AddUObject(this, &URPGAudioSubsystem::HandleLevelUp);
		Events->OnNotification.AddUObject(this, &URPGAudioSubsystem::HandleNotification);
	}
	if (const UWorld* World = GetWorld())
	{
		SpawnedHandle = World->AddOnActorSpawnedHandler(FOnActorSpawned::FDelegate::CreateUObject(this, &URPGAudioSubsystem::HandleActorSpawned));
		DestroyedHandle = World->AddOnActorDestroyedHandler(FOnActorDestroyed::FDelegate::CreateUObject(this, &URPGAudioSubsystem::HandleActorDestroyed));
	}
}

void URPGAudioSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);

	Mixer = NewObject<URPGAudioMixer>(this);
	Mixer->Startup();
	FireSlots.Init(INDEX_NONE, RPGAudioTuning::FireLoops);
	LastRealTime = InWorld.GetRealTimeSeconds();
}

void URPGAudioSubsystem::Deinitialize()
{
	ForgetPlayer();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnBossStateChanged.RemoveAll(this);
		Events->OnZoneEntered.RemoveAll(this);
		Events->OnPlaceEntered.RemoveAll(this);
		Events->OnSoundCue.RemoveAll(this);
		Events->OnSoundCueAt.RemoveAll(this);
		Events->OnTitleScreen.RemoveAll(this);
		Events->OnItemPickedUp.RemoveAll(this);
		Events->OnLevelUp.RemoveAll(this);
		Events->OnNotification.RemoveAll(this);
	}
	if (const UWorld* World = GetWorld())
	{
		World->RemoveOnActorSpawnedHandler(SpawnedHandle);
		World->RemoveOnActorDestroyedHandler(DestroyedHandle);
	}
	Later.Reset();
	if (Mixer)
	{
		Mixer->Shutdown();
		Mixer = nullptr;
	}
	Super::Deinitialize();
}

TStatId URPGAudioSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(URPGAudioSubsystem, STATGROUP_Tickables);
}

void URPGAudioSubsystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	UWorld* World = GetWorld();
	if (!Mixer || !World)
	{
		return;
	}
	const double Now = World->GetRealTimeSeconds();
	const float RealDelta = FMath::Clamp(static_cast<float>(Now - LastRealTime), 0.f, 0.1f);
	LastRealTime = Now;

	RunLater();
	WatchPlayer(Now);
	WatchNewActors();
	WatchFlights();
	WatchFields();
	WatchStream();
	WatchFoes();
	WatchBoss();
	WatchBarriers();
	UpdateListener(World->GetFirstPlayerController());
	UpdateMusic(RealDelta);
	UpdateAmbience(Now);

	const URPGHealthComponent* Health = PlayerHealth.Get();
	const bool bHurting = Health && Health->IsAlive() && Health->GetHealthFraction() < RPGAudioTuning::LowHealth;
	const float Danger = bHurting ? 1.f - Health->GetHealthFraction() / RPGAudioTuning::LowHealth : 0.f;
	if (bHurting && Now >= NextHeartbeat && !World->IsPaused())
	{
		NextHeartbeat = Now + FMath::Lerp(1.05f, 0.58f, Danger);
		Play(Cue("Heartbeat"), GetPlayerLocation(), 0.55f + 0.45f * Danger);
	}

	const AWorldSettings* Settings = World->GetWorldSettings();
	Mixer->Update(RealDelta, Settings ? Settings->GetEffectiveTimeDilation() : 1.f, Danger * 0.8f);
}

// --- Helpers ---------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::Play(FName Name, const FVector& Location, float Volume, float Pitch)
{
	if (Mixer)
	{
		Mixer->Play(Name, Location, Volume, Pitch);
	}
}

void URPGAudioSubsystem::PlayCue(FName Name)
{
	Play(Name, GetPlayerLocation());
}

void URPGAudioSubsystem::SetTitleScreen(bool bShown)
{
	if (bTitleRequested && !bShown)
	{
		Play(Cue("TitleStart"), GetPlayerLocation());
	}
	bTitleKnown = true;
	bTitleRequested = bShown;
}

void URPGAudioSubsystem::After(float Seconds, TFunction<void()>&& Action)
{
	if (const UWorld* World = GetWorld())
	{
		FLater& Entry = Later.AddDefaulted_GetRef();
		Entry.Time = World->GetTimeSeconds() + Seconds;
		Entry.Action = MoveTemp(Action);
	}
}

void URPGAudioSubsystem::RunLater()
{
	const double Time = GetWorld()->GetTimeSeconds();
	TArray<FLater> Due;
	for (int32 Index = 0; Index < Later.Num();)
	{
		if (Later[Index].Time <= Time)
		{
			Due.Add(MoveTemp(Later[Index]));
			Later.RemoveAt(Index);
		}
		else
		{
			++Index;
		}
	}
	// Only now, because an action may plan further ones.
	for (const FLater& Entry : Due)
	{
		Entry.Action();
	}
}

APawn* URPGAudioSubsystem::GetPlayerPawn() const
{
	const UWorld* World = GetWorld();
	const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
	return Player ? Player->GetPawn() : nullptr;
}

FVector URPGAudioSubsystem::GetPlayerLocation() const
{
	const APawn* Pawn = GetPlayerPawn();
	return Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
}

void URPGAudioSubsystem::UpdateListener(APlayerController* Player) const
{
	const APawn* Pawn = Player ? Player->GetPawn() : nullptr;
	if (Pawn)
	{
		// The camera is far away behind a long lens, where everything is equally loud and in the middle. The ears stand just
		// behind the player instead and look up the screen like the camera, so right is right.
		Player->SetAudioListenerOverride(nullptr, Pawn->GetActorLocation() + FVector(-260.0, 0.0, 160.0), FRotator::ZeroRotator);
	}
	else if (Player)
	{
		Player->ClearAudioListenerOverride();
	}
}

URPGAudioSubsystem::EFoe URPGAudioSubsystem::ClassifyFoe(FName EnemyId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGEnemyRow* Row = Data ? Data->FindEnemy(EnemyId) : nullptr;
	if (!Row)
	{
		return EFoe::Beast;
	}
	if (Row->Behavior == ERPGEnemyBehavior::Boss)
	{
		return EFoe::Boss;
	}
	const FString Look = RPGAudioTuning::GetLook(*Row).ToString();
	return Look.Contains(TEXT("Knight")) ? EFoe::Knight : (Look.Contains(TEXT("Archer")) ? EFoe::Archer : EFoe::Beast);
}

const URPGAudioSubsystem::FWatched* URPGAudioSubsystem::FindWatched(const AActor* Actor) const
{
	return Watched.FindByPredicate([Actor](const FWatched& Entry) { return Entry.Actor.Get() == Actor; });
}

// --- Whose sound -----------------------------------------------------------------------------------------------------

const FRPGAudioArea* URPGAudioSubsystem::GetArea() const
{
	return Mixer ? Mixer->FindArea(ZoneId) : nullptr;
}

FName URPGAudioSubsystem::FindFoeCue(const ANSICHAR* Moment, FName EnemyId, FName Look) const
{
	// Only areas with sounds of their own have voices for their enemies, so that the older lands and the courtyard stay as they were.
	if (!GetArea())
	{
		return NAME_None;
	}
	for (const FName Who : { EnemyId, Look })
	{
		const FName Own = Who.IsNone() ? FName() : FName(*(Who.ToString() + FString(Moment)));
		if (!Own.IsNone() && Mixer->HasCue(Own))
		{
			return Own;
		}
	}
	return NAME_None;
}

FName URPGAudioSubsystem::BossVariant(FName Common, FName EnemyId) const
{
	const FName Own = EnemyId.IsNone() ? FName() : FName(*(Common.ToString() + TEXT("_") + EnemyId.ToString()));
	return !Own.IsNone() && Mixer && Mixer->HasCue(Own) ? Own : Common;
}

FName URPGAudioSubsystem::GetLookOf(FName EnemyId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGEnemyRow* Row = Data ? Data->FindEnemy(EnemyId) : nullptr;
	return Row ? RPGAudioTuning::GetLook(*Row) : EnemyId;
}

// --- Events ----------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Victim);
	if (!Health)
	{
		return;
	}
	FightUntil = GetWorld()->GetTimeSeconds() + RPGAudioTuning::FightSeconds;
	if (Victim == PlayerPawn.Get())
	{
		HandlePlayerDamage(Info);
		return;
	}

	const FVector Location = Info.HitLocation.IsNearlyZero() ? Victim->GetActorLocation() : Info.HitLocation;
	const float Severity = FMath::Clamp(Applied / FMath::Max(1.f, Health->GetMaxHealth()), 0.f, 1.f);
	const FWatched* Entry = FindWatched(Victim);
	const EFoe Foe = Entry ? Entry->Foe : EFoe::Beast;
	const FName FoeId = Entry ? Entry->Id : FName();

	const FRPGSpellRow* Attack = FindAttack(Info.SourceId);
	const FRPGSpellRow* Part = Attack ? &GetPart(*Attack, Info.Element) : nullptr;
	// Wounds that burn, rot or bleed name the wand as well, but nothing touches the victim.
	const bool bAilment = Attack && Info.Knockback.IsNearlyZero() && !Info.bCritical;
	if (Attack && !bAilment)
	{
		LastHitSpell = Attack;
		LastHitLocation = Location;
		LastHitFrame = GFrameCounter;
		if (Attack->LifeSteal > 0.f || Part->LifeSteal > 0.f)
		{
			StolenUntil = GetWorld()->GetRealTimeSeconds() + 0.3;
		}
		const bool bInstant = Part->Shape == ERPGSpellShape::Nova || Part->Shape == ERPGSpellShape::Chain || Part->Shape == ERPGSpellShape::Beam;
		if (bInstant && Part != &GetCarrier(*Attack))
		{
			PlayBlast(*Part, Location);
		}
	}

	// Streams, fields and wounds only sizzle.
	const bool bStream = Part && Part->Shape == ERPGSpellShape::Beam && Part->Duration > 0.f;
	const bool bField = Part && Part->Shape == ERPGSpellShape::GroundArea && Part->Count <= 1;
	const bool bTick = bAilment || ((bStream || bField) && Severity < 0.15f)
		|| (Info.Knockback.IsNearlyZero() && !Info.bCritical && Severity < 0.06f && Foe != EFoe::Boss);
	const float HitPitch = Attack && Attack->IsFused() ? 0.88f : 1.f;
	bool bOwnVoice = false;
	if (bAilment && Info.Element == ERPGElement::Physical)
	{
		Play(Cue("BloodDrip"), Location);
	}
	else
	{
		bOwnVoice = Part && !bAilment && PlayVoice(EVoice::Hit, *Part, Location, bTick ? 0.6f : 0.9f, HitPitch);
		if (!bOwnVoice)
		{
			Play(JoinCue("Hit", RPGAudioTuning::ElementName(Info.Element)), Location, bTick ? 0.35f : 0.8f, HitPitch);
		}
	}
	if (bTick)
	{
		return;
	}

	// Steel in the hand of the hero is heard going in.
	if (Attack && Attack->Family != ERPGWeaponFamily::Wand)
	{
		const bool bPlate = Foe == EFoe::Knight || (Foe == EFoe::Boss && BossVariant(Cue("ArmorHit"), FoeId) == Cue("ArmorHit"));
		Play(bPlate ? Cue("BladeArmor") : Cue("BladeFlesh"), Location);
	}

	// The voices of the wands bring some flesh of their own.
	const float Weight = FMath::Clamp(0.55f + Severity * 1.6f, 0.55f, 1.f) * (bOwnVoice ? 0.7f : 1.f);
	switch (Foe)
	{
	case EFoe::Knight:
		Play(Cue("ArmorHit"), Location, Weight);
		Play(Cue("FleshHit"), Location, Weight * 0.6f);
		break;
	case EFoe::Boss:
	{
		// A boss that is no knight has its own sound for what the blow lands on. The common one is plate, pitched down.
		const FName Armor = BossVariant(Cue("ArmorHit"), FoeId);
		Play(Armor, Location, Weight, Armor == Cue("ArmorHit") ? 0.8f : 1.f);
		Play(Cue("FleshHit"), Location, Weight * 0.6f);
		break;
	}
	case EFoe::Archer:
		Play(Cue("BoneCrack"), Location, Weight * 0.6f);
		Play(Cue("FleshHit"), Location, Weight * 0.5f);
		break;
	default:
		Play(Cue("FleshHit"), Location, Weight);
		break;
	}
	if (Info.bCritical)
	{
		Play(Cue("BoneCrack"), Location, 1.f, 0.9f);
	}
	if (!Health->IsAlive())
	{
		return;
	}

	if (Foe == EFoe::Boss)
	{
		if (Severity > 0.025f)
		{
			Play(BossVariant(Cue("BossHurt"), FoeId), Victim->GetActorLocation());
		}
	}
	else if (FMath::FRand() < 0.35f + Severity)
	{
		const FName Own = Entry ? FindFoeCue("Hurt", Entry->Id, Entry->Look) : FName();
		if (!Own.IsNone())
		{
			Play(Own, Victim->GetActorLocation());
		}
		else if (Foe == EFoe::Knight)
		{
			Play(Cue("KnightHurt"), Victim->GetActorLocation());
		}
		else if (Foe == EFoe::Archer)
		{
			Play(Cue("ArcherHurt"), Victim->GetActorLocation());
		}
	}
}

void URPGAudioSubsystem::HandlePlayerDamage(const FRPGDamageInfo& Info)
{
	const URPGHealthComponent* Health = PlayerHealth.Get();
	if (!Health)
	{
		return;
	}
	const FVector Location = GetPlayerLocation();
	if (Info.SourceId == FName(TEXT("BloodWand")))
	{
		// The price of a wand that drinks from its owner is a cut, not a blow.
		LastShield = Health->GetShield();
		LastHealth = Health->GetHealth();
		LastHealthFraction = Health->GetHealthFraction();
		Play(JoinCue("WandHit_", TEXT("BloodStream")), Location, 0.6f, 1.15f);
		return;
	}

	// The event says what was applied before the shield took its part, so the difference is measured here.
	const float Shield = Health->GetShield();
	if (Shield < LastShield - 0.01f)
	{
		Play(Shield <= 0.f ? Cue("ShieldBreak") : Cue("ShieldHit"), Location);
	}
	LastShield = Shield;

	const float Lost = LastHealth - Health->GetHealth();
	const bool bWasAlive = LastHealth > 0.f;
	LastHealth = Health->GetHealth();
	LastHealthFraction = Health->GetHealthFraction();
	if (Lost > 0.01f)
	{
		Play(JoinCue("Hit", RPGAudioTuning::ElementName(Info.Element)), Location, 0.7f);
		Play(Cue("PlayerHurt"), Location, FMath::Clamp(0.6f + 3.f * Lost / FMath::Max(1.f, Health->GetMaxHealth()), 0.6f, 1.f));
	}

	if (bWasAlive && !Health->IsAlive() && Mixer)
	{
		Play(Cue("GoreBurst"), Location, 0.8f);
		Play(Cue("StingDeath"), Location);
		Mixer->Duck(0.f, 5.5f);
		// The interface closes the bag on death.
		if (bBossActive)
		{
			After(1.4f, [this]() { Play(BossVariant(Cue("BossTaunt"), BossId), GetPlayerLocation()); });
		}
	}
}

void URPGAudioSubsystem::HandleKill(const FRPGEnemyKilledEvent& Event)
{
	const FVector Location = Event.Location + FVector(0.0, 0.0, 60.0);
	const EFoe Foe = Event.bBoss ? EFoe::Boss : ClassifyFoe(Event.EnemyId);

	Play(Cue("GoreBurst"), Location, 1.f, Event.bBoss ? 0.8f : 1.f);
	Play(Cue("BoneCrack"), Location);
	const FName Own = Foe == EFoe::Boss ? FName() : FindFoeCue("Death", Event.EnemyId, GetLookOf(Event.EnemyId));
	if (!Own.IsNone())
	{
		Play(Own, Location);
	}
	switch (Foe)
	{
	case EFoe::Knight:
		if (Own.IsNone())
		{
			Play(Cue("KnightDeath"), Location);
		}
		break;
	case EFoe::Archer:
		if (Own.IsNone())
		{
			Play(Cue("ArcherDeath"), Location);
		}
		break;
	case EFoe::Boss:
		Play(BossVariant(Cue("BossDeath"), Event.EnemyId), Location);
		// The music leaves first, and the sting takes over when he hits the ground.
		if (Mixer)
		{
			Mixer->Duck(0.f, 11.f);
		}
		After(1.9f, [this]() { Play(Cue("StingVictory"), GetPlayerLocation()); });
		PortalLocation = Event.Location;
		break;
	default:
		break;
	}

	// It keeps raining for a moment.
	const int32 Drips = Event.bBoss ? 14 : 5;
	for (int32 Index = 0; Index < Drips; ++Index)
	{
		const FVector Offset(FMath::FRandRange(-140.f, 140.f), FMath::FRandRange(-140.f, 140.f), 0.f);
		After(FMath::FRandRange(0.5f, Event.bBoss ? 5.f : 2.6f), [this, At = Location + Offset]() { Play(Cue("BloodDrip"), At); });
	}
}

void URPGAudioSubsystem::HandleBossState(AActor* InBoss, FName EnemyId, bool bActive)
{
	bBossActive = bActive;
	if (!bActive)
	{
		return;
	}
	Boss = InBoss;
	BossId = EnemyId;
	BossPhase = 1;
	if (InBoss && Mixer)
	{
		const FName Roar = JoinCue("BossRoar_", EnemyId.ToString());
		Play(Mixer->HasCue(Roar) ? Roar : Cue("BossRoar_RedRevenant"), InBoss->GetActorLocation());
		Mixer->Duck(0.45f, 1.6f);
	}
}

void URPGAudioSubsystem::HandleZoneEntered(FName NewZoneId)
{
	ZoneId = NewZoneId;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Data ? Data->FindZone(NewZoneId) : nullptr;
	Theme = Row ? Row->Theme : ERPGZoneTheme::Medieval;

	// Including the end of a rift, so its loop has to be let go here.
	Later.Reset();
	SilenceWands();
	Arrows.Reset();
	bPortalOpen = false;
	bBossActive = false;
	bOpenWorld = false;
	Barriers.Reset();
	bEmittersPending = true;
	const UWorld* World = GetWorld();
	EmittersTime = World ? World->GetRealTimeSeconds() + 0.4 : 0.0;
	NextSpot = EmittersTime + 6.0;
}

void URPGAudioSubsystem::HandlePlaceEntered(FName PlaceId)
{
	// The music, the wind and the steps of the new place fade in over those of the old one, and nothing else is cut off.
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGPlaceRow* Place = Data ? Data->FindPlace(PlaceId) : nullptr;
	ZoneId = Place && !Place->Sound.IsNone() ? Place->Sound : PlaceId;
	const FRPGZoneRow* Row = Data ? Data->FindZone(ZoneId) : nullptr;
	Theme = Row ? Row->Theme : ERPGZoneTheme::Forest;
	bOpenWorld = true;
}

void URPGAudioSubsystem::HandlePickup(FName ItemId, int32 Count)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(ItemId) : nullptr;
	if (!Row)
	{
		return;
	}
	if (Row->Type == ERPGItemType::Gold)
	{
		Play(Cue("Gold"), GetPlayerLocation(), FMath::GetMappedRangeValueClamped(FVector2f(1.f, 60.f), FVector2f(0.65f, 1.f), static_cast<float>(Count)));
		return;
	}
	const bool bWand = Row->Type == ERPGItemType::Staff;
	Play(JoinCue("Pickup", StaticEnum<ERPGRarity>()->GetNameStringByValue(static_cast<int64>(Row->Rarity))), GetPlayerLocation(), bWand ? 0.75f : 1.f);
	if (bWand)
	{
		// It may go straight onto a free key.
		const UWorld* World = GetWorld();
		BeltQuietUntil = (World ? World->GetRealTimeSeconds() : 0.0) + 0.3;
		Play(Cue("WandPickup"), GetPlayerLocation());
		if (Mixer)
		{
			Mixer->Duck(0.5f, 1.2f);
		}
	}
	if (Row->Rarity >= ERPGRarity::Epic && Mixer)
	{
		Mixer->Duck(0.35f, Row->Rarity == ERPGRarity::Legendary ? 3.f : 1.8f);
	}
}

void URPGAudioSubsystem::HandleLevelUp(int32 NewLevel)
{
	const UWorld* World = GetWorld();
	// Levelling refills health and mana and changes stats, which is neither a potion nor a new hat.
	QuietUntil = (World ? World->GetRealTimeSeconds() : 0.0) + 0.3;
	BeltQuietUntil = QuietUntil;
	Play(Cue("LevelUp"), GetPlayerLocation());
	if (Mixer)
	{
		Mixer->Duck(0.3f, 2.4f);
	}
}

void URPGAudioSubsystem::HandleNotification(const FText& Message)
{
	const FString Key = FTextInspector::GetKey(Message).Get(FString());
	if (Key == TEXT("NoMana"))
	{
		Play(Cue("Denied"), GetPlayerLocation());
	}
	else if (Key == TEXT("PortalOpen"))
	{
		// Without a new light, the place where the boss fell is close enough.
		if (const UPointLightComponent* Light = FindNewLight())
		{
			PortalLocation = Light->GetComponentLocation();
		}
		bPortalOpen = true;
		Play(Cue("PortalOpen"), PortalLocation);
	}
}

void URPGAudioSubsystem::HandleSoundCue(FName Name)
{
	const UWorld* World = GetWorld();
	const bool bMerged = Name == Cue("MergeSuccess");
	if (World && (bMerged || Name == Cue("WandApart")))
	{
		// The table puts the wands where they belong, not a hand.
		BeltQuietUntil = World->GetRealTimeSeconds() + 0.3;
	}
	if (Mixer && Name == Cue("MergeCharge"))
	{
		Mixer->Duck(0.25f, 0.9f);
	}
	else if (Mixer && bMerged)
	{
		Mixer->Duck(0.2f, 2.2f);
	}
	PlayCue(Name);
}

void URPGAudioSubsystem::HandleStatsChanged()
{
	bStatsChanged = true;
}

void URPGAudioSubsystem::HandleActorSpawned(AActor* Actor)
{
	// Its makers have not filled it in yet, so it is looked at on the next tick.
	if (Actor && Mixer)
	{
		NoteArrival(*Actor);
	}
}

void URPGAudioSubsystem::HandleActorDestroyed(AActor* Actor)
{
	const UWorld* World = GetWorld();
	if (!Actor || !Mixer || !World || World->bIsTearingDown)
	{
		return;
	}
	if (RPGAudioTuning::IsNamed(*Actor, TEXT("SpellProjectile")))
	{
		EndFlight(*Actor);
		return;
	}
	const FVector Location = Actor->GetActorLocation();
	// Also skips what is cleared away with the old zone, because the player has already left it.
	if (FVector::DistSquared2D(Location, GetPlayerLocation()) > FMath::Square(RPGAudioTuning::HearingRange))
	{
		return;
	}

	if (Arrows.RemoveSwap(Actor) > 0)
	{
		Play(Cue("ArrowHit"), Location);
	}
}

// --- The player ------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::ForgetPlayer()
{
	if (URPGStatsComponent* Stats = PlayerStats.Get())
	{
		Stats->OnStatsChanged.RemoveAll(this);
	}
	PlayerPawn = nullptr;
	PlayerHealth = nullptr;
	PlayerStats = nullptr;
	Slots.Reset();
}

void URPGAudioSubsystem::WatchPlayer(double Now)
{
	APawn* Pawn = GetPlayerPawn();
	if (Pawn != PlayerPawn.Get())
	{
		ForgetPlayer();
		PlayerPawn = Pawn;
		PlayerHealth = URPGHealthComponent::Find(Pawn);
		PlayerStats = URPGStatsComponent::Find(Pawn);
		if (URPGStatsComponent* Stats = PlayerStats.Get())
		{
			Stats->OnStatsChanged.AddUObject(this, &URPGAudioSubsystem::HandleStatsChanged);
		}
		LastPlayerLocation = Pawn ? Pawn->GetActorLocation() : FVector::ZeroVector;
		// The save is applied during the first moments.
		QuietUntil = Now + 1.0;
		BeltKnownFrom = QuietUntil;
	}
	const URPGHealthComponent* Health = PlayerHealth.Get();
	const URPGStatsComponent* Stats = PlayerStats.Get();
	if (!Pawn || !Health || !Stats)
	{
		return;
	}

	const float Fraction = Health->GetHealthFraction();
	const float Mana = Stats->GetMana();
	const float Shield = Health->GetShield();
	const bool bRisen = LastHealth <= 0.f && Health->IsAlive();
	if (bRisen)
	{
		QuietUntil = FMath::Max(QuietUntil, Now + 0.5);
	}
	if (Now >= QuietUntil && Health->IsAlive())
	{
		// Regeneration creeps, potions jump.
		const bool bHealed = Fraction > LastHealthFraction + 0.05f && Now >= StolenUntil;
		// A fight gives fury and resolve in steps of their own.
		const float Jump = Stats->AllowsPlainBlows() ? URPGStatsComponent::PotionJump : 28.f;
		if (bHealed || Mana > LastMana + FMath::Max(Jump, Stats->GetMaxMana() * 0.12f))
		{
			Play(Cue("Potion"), Pawn->GetActorLocation());
		}
		if (bStatsChanged)
		{
			Play(Cue("Equip"), Pawn->GetActorLocation());
		}
		if (Shield > LastShield + 0.5f)
		{
			Play(Cue("ShieldUp"), Pawn->GetActorLocation());
		}
	}
	bStatsChanged = false;
	LastHealth = Health->GetHealth();
	LastHealthFraction = Fraction;
	LastMana = Mana;
	LastShield = Shield;

	WatchBelt(*Pawn, Now);
	if (Health->IsAlive())
	{
		WatchPlayerMovement(*Pawn);
	}
	LastPlayerLocation = Pawn->GetActorLocation();
}

void URPGAudioSubsystem::WatchPlayerMovement(APawn& Pawn)
{
	const FVector Location = Pawn.GetActorLocation();
	const float Speed = static_cast<float>(Pawn.GetVelocity().Size2D());
	if (Speed > RPGAudioTuning::DashSpeed && LastPlayerSpeed <= RPGAudioTuning::DashSpeed)
	{
		Play(Cue("Dash"), Location);
	}
	LastPlayerSpeed = Speed;

	const float Moved = static_cast<float>(FVector::Dist2D(Location, LastPlayerLocation));
	// Neither a dash nor a teleport is a walk.
	if (Speed < 40.f || Speed > RPGAudioTuning::DashSpeed || Moved > 200.f)
	{
		PlayerStride = RPGAudioTuning::PlayerStrideLength * 0.6f;
		return;
	}
	PlayerStride += Moved;
	if (PlayerStride < RPGAudioTuning::PlayerStrideLength)
	{
		return;
	}
	PlayerStride = 0.f;

	FName Step = Cue("StepStone");
	switch (Theme)
	{
	case ERPGZoneTheme::Forest: Step = Cue("StepGrass"); break;
	case ERPGZoneTheme::Snow: Step = Cue("StepSnow"); break;
	case ERPGZoneTheme::Mud: Step = Cue("StepMud"); break;
	default: break;
	}
	const FRPGAudioArea* Area = GetArea();
	if (Area && !Area->Step.IsNone())
	{
		Step = Area->Step;
	}
	Play(Mixer->HasCue(Step) ? Step : Cue("StepStone"), Location - FVector(0.0, 0.0, 60.0));
}

// --- Enemies ---------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::WatchNewActors()
{
	const TArray<FArrival> Fresh = MoveTemp(NewActors);
	NewActors.Reset();
	for (const FArrival& Arrival : Fresh)
	{
		AActor* Actor = Arrival.Actor.Get();
		if (!Actor)
		{
			continue;
		}
		const FVector Location = Actor->GetActorLocation();

		if (RPGAudioTuning::IsNamed(*Actor, TEXT("SpellProjectile")))
		{
			BeginFlight(*Actor, Arrival);
			continue;
		}
		if (RPGAudioTuning::IsNamed(*Actor, TEXT("SpellGroundArea")))
		{
			OpenField(*Actor, Arrival);
			continue;
		}
		if (RPGAudioTuning::IsNamed(*Actor, TEXT("EnemyProjectile")))
		{
			// It does not say who fired it, but it starts right next to them.
			const FWatched* Shooter = nullptr;
			double Nearest = FMath::Square(420.0);
			for (const FWatched& Entry : Watched)
			{
				const AActor* Candidate = Entry.bHazard ? nullptr : Entry.Actor.Get();
				const double Distance = Candidate ? FVector::DistSquared2D(Candidate->GetActorLocation(), Location) : Nearest;
				if (Distance < Nearest)
				{
					Nearest = Distance;
					Shooter = &Entry;
				}
			}
			const EFoe Foe = Shooter ? Shooter->Foe : EFoe::Beast;
			const FName Own = Shooter && Foe != EFoe::Boss ? FindFoeCue("Shot", Shooter->Id, Shooter->Look) : FName();
			if (Foe == EFoe::Archer)
			{
				Play(Own.IsNone() ? Cue("ArrowShot") : Own, Location);
				Arrows.Add(Actor);
			}
			else if (Foe == EFoe::Boss)
			{
				Play(BossVariant(Cue("BossVolley"), Shooter->Id), Location);
			}
			else
			{
				Play(Own.IsNone() ? Cue("EnemyShot") : Own, Location);
			}
			continue;
		}

		UActorComponent* Telegraph = RPGAudioTuning::FindTelegraph(*Actor);
		if (!Telegraph)
		{
			continue;
		}
		if (RPGAudioTuning::IsNamed(*Actor, TEXT("EnemyHazard")) && !Telegraph->IsComponentTickEnabled())
		{
			// No warning shape: this is the ring that runs away from a blow on the ground.
			Play(BossVariant(Cue("BossSlam"), bBossActive ? BossId : FName()), Location);
			continue;
		}

		FWatched& Entry = Watched.AddDefaulted_GetRef();
		Entry.Actor = Actor;
		Entry.Telegraph = Telegraph;
		Entry.LastLocation = Location;
		Entry.ComponentCount = Actor->GetComponents().Num();
		if (const FRPGEnemyRow* Row = RPGAudioTuning::FindEnemyRow(*Actor))
		{
			Entry.Foe = ClassifyFoe(Row->Id);
			Entry.Windup = Row->AttackWindup;
			Entry.Id = Row->Id;
			Entry.Look = RPGAudioTuning::GetLook(*Row);
			Entry.NextVoice = GetWorld()->GetTimeSeconds() + FMath::FRandRange(0.5f, 5.f);
		}
		else
		{
			Entry.bHazard = true;
		}
	}
	Arrows.RemoveAllSwap([](const TWeakObjectPtr<AActor>& Arrow) { return !Arrow.IsValid(); });
}

void URPGAudioSubsystem::WatchFoes()
{
	Watched.RemoveAllSwap([](const FWatched& Entry) { return !Entry.Actor.IsValid() || !Entry.Telegraph.IsValid(); });
	for (FWatched& Entry : Watched)
	{
		if (Entry.bHazard)
		{
			WatchHazard(Entry);
		}
		else
		{
			WatchFoe(Entry);
		}
	}
}

void URPGAudioSubsystem::WatchHazard(FWatched& Hazard)
{
	const FVector Location = Hazard.Actor->GetActorLocation();
	const bool bWarning = Hazard.Telegraph->IsComponentTickEnabled();
	// While a boss is up, what bursts out of the ground is his.
	const FName Master = bBossActive ? BossId : FName();
	if (bWarning && !Hazard.bWarning)
	{
		Play(BossVariant(Cue("Telegraph"), Master), Location, 0.8f);
	}

	// Nothing announces the blow, but the hazard adds its shapes at that moment: several spikes when they burst out, a single
	// rock when it starts to fall. If that ever changes, the end of the warning is the next best sign.
	const int32 Count = Hazard.Actor->GetComponents().Num();
	const int32 Added = Count - Hazard.ComponentCount;
	Hazard.ComponentCount = Count;
	if (!Hazard.bStruck && Hazard.bWarning && (Added > 0 || !bWarning))
	{
		// The warning itself is made of three shapes that exist before the first look.
		Hazard.bStruck = true;
		if (Added == 1)
		{
			Play(Cue("MeteorWhistle"), Location, 0.7f, 1.15f);
			After(RPGAudioTuning::HazardFallTime, [this, Location, Master]() { Play(BossVariant(Cue("HazardStrike"), Master), Location); });
		}
		else
		{
			Play(BossVariant(Cue("HazardStrike"), Master), Location);
		}
	}
	Hazard.bWarning = bWarning;
}

void URPGAudioSubsystem::WatchFoe(FWatched& Foe)
{
	AActor* Actor = Foe.Actor.Get();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Actor);
	const FVector Location = Actor->GetActorLocation();
	const float Speed = static_cast<float>(Actor->GetVelocity().Size2D());
	const float Moved = static_cast<float>(FVector::Dist2D(Location, Foe.LastLocation));
	const float PreviousSpeed = Foe.LastSpeed;
	Foe.LastLocation = Location;
	Foe.LastSpeed = Speed;

	const bool bWarning = Foe.Telegraph->IsComponentTickEnabled();
	const bool bBegins = bWarning && !Foe.bWarning;
	Foe.bWarning = bWarning;
	if (!Health || !Health->IsAlive())
	{
		return;
	}

	// Now and then it is heard for no reason.
	const double Time = GetWorld()->GetTimeSeconds();
	if (!Foe.bNoticed && Speed > 40.f && FVector::DistSquared2D(Location, GetPlayerLocation()) < FMath::Square(RPGAudioTuning::NoticeRange))
	{
		// And at once when it first comes for them.
		Foe.bNoticed = true;
		Foe.NextVoice = Time;
		FightUntil = Time + RPGAudioTuning::FightSeconds;
	}
	if (Foe.Foe != EFoe::Boss && Time >= Foe.NextVoice)
	{
		Foe.NextVoice = Time + FMath::FRandRange(3.5f, 9.f);
		const FName Voice = FindFoeCue("Voice", Foe.Id, Foe.Look);
		if (!Voice.IsNone())
		{
			Play(Voice, Location);
		}
	}

	const FName OwnWindup = bBegins && Foe.Foe != EFoe::Boss ? FindFoeCue("Windup", Foe.Id, Foe.Look) : FName();
	if (!OwnWindup.IsNone())
	{
		Play(OwnWindup, Location);
		// The attack itself, when the warning runs out. A stagger hides the warning, and then nothing lunges.
		const FName Attack = FindFoeCue("Attack", Foe.Id, Foe.Look);
		After(FMath::Max(0.05f, Foe.Windup - 0.08f), [this, Attack, Weak = Foe.Actor, Telegraph = Foe.Telegraph]()
		{
			if (!Attack.IsNone() && Weak.IsValid() && Telegraph.IsValid() && Telegraph->IsComponentTickEnabled())
			{
				Play(Attack, Weak->GetActorLocation());
			}
		});
	}
	else if (bBegins)
	{
		switch (Foe.Foe)
		{
		case EFoe::Knight:
			Play(Cue("KnightWindup"), Location);
			// A little early, because the swing takes a moment to arrive. A stagger hides the warning, and then nothing swings.
			After(FMath::Max(0.05f, Foe.Windup - 0.12f), [this, Weak = Foe.Actor, Telegraph = Foe.Telegraph]()
			{
				if (Weak.IsValid() && Telegraph.IsValid() && Telegraph->IsComponentTickEnabled())
				{
					Play(Cue("KnightSwing"), Weak->GetActorLocation());
				}
			});
			break;
		case EFoe::Archer:
			Play(Cue("BowDraw"), Location);
			break;
		case EFoe::Boss:
			Play(BossVariant(Cue("BossWindup"), Foe.Id), Location);
			break;
		default:
			Play(Cue("Telegraph"), Location);
			break;
		}
	}

	if (Foe.Foe == EFoe::Boss && Speed > RPGAudioTuning::BossChargeSpeed && PreviousSpeed <= RPGAudioTuning::BossChargeSpeed)
	{
		Play(BossVariant(Cue("BossCharge"), Foe.Id), Location);
	}

	const bool bWalks = Speed > 40.f && Speed < RPGAudioTuning::BossChargeSpeed && Moved < 150.f;
	if (!bWalks)
	{
		return;
	}
	Foe.Stride += Moved;
	const float StrideLength = Foe.Foe == EFoe::Boss ? RPGAudioTuning::BossStrideLength
		: (Foe.Foe == EFoe::Beast ? RPGAudioTuning::BeastStrideLength : RPGAudioTuning::KnightStrideLength);
	if (Foe.Stride >= StrideLength)
	{
		Foe.Stride = 0.f;
		if (Foe.Foe == EFoe::Boss)
		{
			Play(BossVariant(Cue("BossStep"), Foe.Id), Location);
			return;
		}
		const FName OwnStep = FindFoeCue("Step", Foe.Id, Foe.Look);
		if (!OwnStep.IsNone())
		{
			Play(OwnStep, Location);
		}
		else if (Foe.Foe != EFoe::Beast)
		{
			const bool bKnight = Foe.Foe == EFoe::Knight;
			Play(Cue("KnightStep"), Location, bKnight ? 1.f : 0.4f, bKnight ? 1.f : 1.3f);
		}
	}
}

void URPGAudioSubsystem::WatchBoss()
{
	const AActor* Actor = Boss.Get();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Actor);
	const bool bUp = bBossActive && Health && Health->IsAlive();
	if (!Mixer)
	{
		return;
	}

	// What a boss carries with him, for as long as he stands.
	const FName Carried = BossId.IsNone() ? FName() : JoinCue("BossLoop_", BossId.ToString());
	if (!Carried.IsNone() && Mixer->HasCue(Carried))
	{
		Mixer->HoldAt(FName(TEXT("BossCarried")), Carried, bUp ? Actor->GetActorLocation() : GetPlayerLocation(), bUp && !Mixer->bMuteWorld ? 1.f : 0.f, true, 1.5f);
	}
	if (!bUp)
	{
		return;
	}
	const float Fraction = Health->GetHealthFraction();
	const int32 Phase = Fraction <= 0.33f ? 3 : (Fraction <= 0.66f ? 2 : 1);
	if (Phase > BossPhase)
	{
		BossPhase = Phase;
		const FName Roar = JoinCue("BossRoar_", BossId.ToString());
		Play(Mixer->HasCue(Roar) ? Roar : Cue("BossRoar_RedRevenant"), Actor->GetActorLocation(), 1.f, Phase == 3 ? 0.9f : 1.f);
		Mixer->Duck(0.4f, 1.8f);
	}
}

// --- Music and places ------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::WatchBarriers()
{
	for (FBarrier& Barrier : Barriers)
	{
		const UPrimitiveComponent* Component = Barrier.Component.Get();
		if (!Component)
		{
			continue;
		}
		// A barrier is solid exactly while it is closed, whatever its models do.
		const bool bClosed = Component->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
		if (bClosed != Barrier.bClosed)
		{
			Barrier.bClosed = bClosed;
			const FVector At = Component->GetComponentLocation();
			Play(bClosed ? Cue("BarrierClose") : Cue("BarrierOpen"), FVector(At.X, At.Y, 0.0));
		}
	}
}

void URPGAudioSubsystem::UpdateMusic(float RealDelta)
{
	TimeWithoutZone = ZoneId.IsNone() ? TimeWithoutZone + RealDelta : 0.f;
	const bool bTitle = bTitleKnown ? bTitleRequested : TimeWithoutZone > RPGAudioTuning::TitleAfterSeconds;
	const bool bInZone = !bTitle && !ZoneId.IsNone();
	Mixer->bMuteWorld = bTitle;

	Mixer->Hold(Cue("MusicTitle"), bTitle ? 1.f : 0.f, bTitle ? 1.2f : 2.2f, true);

	// Both pieces run from the same moment on, and the fight only decides which one is heard.
	const float BossMusic = bBossActive ? 1.f : 0.f;
	const float Fade = bBossActive ? 1.4f : 3.5f;
	const FRPGAudioArea* Area = GetArea();
	const FName Explore = Area && Mixer->HasCue(Area->Music) ? Area->Music : Cue("MusicExplore");
	const FName Fight = Area && Mixer->HasCue(Area->BossMusic) ? Area->BossMusic : Cue("MusicBoss");

	// The pieces of other areas are let go.
	TArray<FName, TInlineAllocator<8>> Pieces = { Cue("MusicExplore"), Cue("MusicBoss") };
	for (const TPair<FName, FRPGAudioArea>& Other : Mixer->GetAreas())
	{
		Pieces.AddUnique(Other.Value.Music);
		Pieces.AddUnique(Other.Value.BossMusic);
	}
	for (const FName Piece : Pieces)
	{
		if (Piece != Explore && Piece != Fight && !Piece.IsNone())
		{
			Mixer->Hold(Piece, 0.f, Fade, true);
		}
	}
	Mixer->Hold(Explore, bInZone ? 1.f - BossMusic : 0.f, Fade, true, bInZone);
	Mixer->Hold(Fight, bInZone ? BossMusic : 0.f, Fade, true, bInZone);
}

void URPGAudioSubsystem::UpdateAmbience(double Now)
{
	struct FBed
	{
		FName Name;
		float Level;
	};
	TArray<FBed, TInlineAllocator<2>> Beds;
	TArray<FName, TInlineAllocator<8>> Spots;
	const FRPGAudioArea* Area = GetArea();
	if (Area)
	{
		for (const TPair<FName, float>& Bed : Area->Beds)
		{
			Beds.Add({ Bed.Key, Bed.Value });
		}
		Spots.Append(Area->Spots);
	}
	else switch (Theme)
	{
	case ERPGZoneTheme::Forest:
		Beds.Add({ Cue("AmbNight"), 1.f });
		Beds.Add({ Cue("AmbWind"), 0.35f });
		Spots = { Cue("SpotOwl"), Cue("SpotWolf"), Cue("SpotCreak") };
		break;
	case ERPGZoneTheme::Snow:
		Beds.Add({ Cue("AmbWind"), 1.f });
		Spots = { Cue("SpotWolf"), Cue("SpotCreak") };
		break;
	case ERPGZoneTheme::Mud:
		Beds.Add({ Cue("AmbSwamp"), 1.f });
		Beds.Add({ Cue("AmbNight"), 0.4f });
		Spots = { Cue("SpotCreak"), Cue("SpotCrow") };
		break;
	case ERPGZoneTheme::Hell:
		Beds.Add({ Cue("AmbHell"), 1.f });
		Spots = { Cue("SpotRumble"), Cue("SpotWhisper") };
		break;
	case ERPGZoneTheme::NewAge:
		Beds.Add({ Cue("AmbMachine"), 1.f });
		Beds.Add({ Cue("AmbWind"), 0.4f });
		Spots = { Cue("SpotMachine"), Cue("SpotRumble") };
		break;
	default:
		Beds.Add({ Cue("AmbCourtyard"), 1.f });
		Spots = { Cue("SpotCrow"), Cue("SpotWolf"), Cue("SpotBell"), Cue("SpotChain"), Cue("SpotCreak"), Cue("SpotWhisper") };
		break;
	}
	if (Beds.IsEmpty() || !Mixer->HasCue(Beds[0].Name))
	{
		Beds.Reset();
		Beds.Add({ Cue("AmbCourtyard"), 1.f });
	}

	const bool bHere = !ZoneId.IsNone();
	const double WorldTime = GetWorld()->GetTimeSeconds();
	const bool bFight = WorldTime < FightUntil || bBossActive;
	// A fight drowns the place quickly, and the calm comes back slowly.
	const float BedFade = bFight ? 1.2f : (WorldTime < FightUntil + RPGAudioTuning::CalmFadeSeconds ? RPGAudioTuning::CalmFadeSeconds : 3.f);
	TArray<FName, TInlineAllocator<12>> AllBeds = { Cue("AmbCourtyard"), Cue("AmbWind"), Cue("AmbNight"), Cue("AmbSwamp"), Cue("AmbHell"), Cue("AmbMachine") };
	for (const TPair<FName, FRPGAudioArea>& Other : Mixer->GetAreas())
	{
		for (const TPair<FName, float>& Bed : Other.Value.Beds)
		{
			AllBeds.AddUnique(Bed.Key);
		}
	}
	for (const FName Bed : AllBeds)
	{
		const FBed* Wanted = Beds.FindByPredicate([Bed](const FBed& Entry) { return Entry.Name == Bed; });
		// The fight leaves little room for the wind.
		const float Level = Wanted && bHere ? Wanted->Level * (bFight ? 0.4f : 1.f) : 0.f;
		Mixer->Hold(Bed, Level, BedFade, false);
	}
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	const bool bRedMoon = bHere && Events && Events->NightEvent && Events->NightEvent->Id == FName(TEXT("RedMoon"));
	Mixer->Hold(Cue("RedMoonLoop"), bRedMoon ? (bBossActive ? 0.45f : 1.f) : 0.f, 4.f, false);

	if (!bHere)
	{
		return;
	}
	if (bEmittersPending && Now >= EmittersTime)
	{
		bEmittersPending = false;
		FindEmitters();
	}
	UpdateEmitters();
	UpdateQuiet(bFight);

	if (Now >= NextSpot && !GetWorld()->IsPaused())
	{
		NextSpot = Now + FMath::FRandRange(9.f, 24.f);
		if (!bFight && !Spots.IsEmpty())
		{
			const double Angle = FMath::FRandRange(0.f, UE_TWO_PI);
			const FVector Away(FMath::Cos(Angle) * 1700.0, FMath::Sin(Angle) * 1700.0, 300.0);
			Play(Spots[FMath::RandHelper(Spots.Num())], GetPlayerLocation() + Away, FMath::FRandRange(0.6f, 1.f));
		}
	}
}

void URPGAudioSubsystem::UpdateQuiet(bool bFight)
{
	const FVector Ears = GetPlayerLocation();
	const double Time = GetWorld()->GetTimeSeconds();
	if (Time >= NextQuietLook)
	{
		NextQuietLook = Time + 1.5;
		// Glades are only in the wild wood.
		const FRPGAudioArea* Area = GetArea();
		bGlade = bOpenWorld && Area && Area->Beds.ContainsByPredicate([](const TPair<FName, float>& Bed) { return Bed.Key == Cue("AmbBlackwood"); });
		TArray<FVector> Found[RPGAudioTuning::QuietKinds];
		for (TActorIterator<AActor> It(GetWorld()); bOpenWorld && It; ++It)
		{
			TInlineComponentArray<UInstancedStaticMeshComponent*> Models(*It);
			for (const UInstancedStaticMeshComponent* Model : Models)
			{
				const UStaticMesh* Mesh = Model->GetStaticMesh();
				const FString Name = Mesh ? Mesh->GetName() : FString();
				const bool bTree = Name.Contains(TEXT("Tree")) || Name.Contains(TEXT("Pine"));
				const int32 Kind = Name.Contains(TEXT("Menhir")) ? 0
					: (Name.Contains(TEXT("RuinWall")) || Name.Contains(TEXT("GreatArch")) || Name.Contains(TEXT("BrokenPillar"))) ? 1
					: Name.Contains(TEXT("GreatMushroom")) ? 2 : INDEX_NONE;
				if (Kind == INDEX_NONE && !(bTree && bGlade))
				{
					continue;
				}
				for (int32 Index = 0; Index < Model->GetInstanceCount(); ++Index)
				{
					FTransform Transform;
					if (!Model->GetInstanceTransform(Index, Transform, true))
					{
						continue;
					}
					const double Distance = FVector::DistSquared2D(Transform.GetLocation(), Ears);
					if (bTree)
					{
						bGlade = bGlade && Distance > FMath::Square(RPGAudioTuning::GladeRadius);
					}
					else if (Distance < FMath::Square(static_cast<double>(RPGAudioTuning::HearingRange)))
					{
						Found[Kind].Add(Transform.GetLocation());
					}
				}
			}
		}

		for (int32 Kind = 0; Kind < RPGAudioTuning::QuietKinds; ++Kind)
		{
			bQuietHere[Kind] = false;
			double Nearest = UE_BIG_NUMBER;
			for (const FVector& Middle : Found[Kind])
			{
				FVector Sum = FVector::ZeroVector;
				int32 Count = 0;
				for (const FVector& Other : Found[Kind])
				{
					if (FVector::DistSquared2D(Middle, Other) < FMath::Square(RPGAudioTuning::QuietSpread[Kind]))
					{
						Sum += Other;
						++Count;
					}
				}
				const double Distance = FVector::DistSquared2D(Middle, Ears);
				if (Count >= RPGAudioTuning::QuietNeeds[Kind] && Distance < Nearest)
				{
					Nearest = Distance;
					QuietPlaces[Kind] = Sum / static_cast<double>(Count);
					bQuietHere[Kind] = true;
				}
			}
		}
	}

	const float Level = Mixer->bMuteWorld || bFight ? 0.f : 1.f;
	const float Fade = bFight ? 1.2f : RPGAudioTuning::CalmFadeSeconds;
	const FName Places[RPGAudioTuning::QuietKinds] = { Cue("QuietStones"), Cue("QuietRuins"), Cue("QuietMushrooms") };
	for (int32 Kind = 0; Kind < RPGAudioTuning::QuietKinds; ++Kind)
	{
		Mixer->HoldAt(Places[Kind], Places[Kind], bQuietHere[Kind] ? QuietPlaces[Kind] : Ears, bQuietHere[Kind] ? Level : 0.f, false, Fade);
	}
	Mixer->Hold(Cue("QuietGlade"), bGlade ? Level : 0.f, Fade, false);
}

UPointLightComponent* URPGAudioSubsystem::FindNewLight() const
{
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!RPGAudioTuning::IsNamed(**It, TEXT("ZoneGenerator")))
		{
			continue;
		}
		TInlineComponentArray<UPointLightComponent*> Lights(*It);
		for (UPointLightComponent* Light : Lights)
		{
			if (!ZoneLights.Contains(Light))
			{
				return Light;
			}
		}
	}
	return nullptr;
}

void URPGAudioSubsystem::FindEmitters()
{
	ZoneLights.Reset();
	while (UPointLightComponent* Light = bOpenWorld ? nullptr : FindNewLight())
	{
		ZoneLights.Add(Light);
	}

	Fires.Reset();
	Waters.Reset();
	Barriers.Reset();
	FireSlots.Init(INDEX_NONE, RPGAudioTuning::FireLoops);

	const auto AddFire = [this](const FVector& Location)
	{
		const bool bKnown = Fires.ContainsByPredicate([&Location](const FVector& Other) { return FVector::DistSquared(Other, Location) < FMath::Square(150.0); });
		if (!bKnown)
		{
			Fires.Add(Location);
		}
	};

	if (bOpenWorld)
	{
		// Its fires and waters come and go, see UpdateEmitters. The barriers are there from the start.
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (RPGAudioTuning::IsNamed(**It, TEXT("ZoneGenerator")))
			{
				TInlineComponentArray<UBoxComponent*> Boxes(*It);
				for (UBoxComponent* Box : Boxes)
				{
					if (Box->GetClass()->GetName().Contains(TEXT("BarrierComponent")))
					{
						Barriers.Add({ Box, Box->GetCollisionEnabled() != ECollisionEnabled::NoCollision });
					}
				}
			}
		}
		return;
	}

	// Areas composed by hand list their flames in Content/Data/<ZoneId>.json.
	const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / ZoneId.ToString() + TEXT(".json");
	FString Text;
	if (FPaths::FileExists(Path) && FFileHelper::LoadFileToString(Text, *Path))
	{
		TSharedPtr<FJsonObject> Stage;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
		const TArray<TSharedPtr<FJsonValue>>* Effects = nullptr;
		if (FJsonSerializer::Deserialize(Reader, Stage) && Stage.IsValid() && Stage->TryGetArrayField(TEXT("effects"), Effects))
		{
			for (const TSharedPtr<FJsonValue>& Value : *Effects)
			{
				const TSharedPtr<FJsonObject>* Effect = nullptr;
				const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
				FString Kind;
				if (Value.IsValid() && Value->TryGetObject(Effect) && (*Effect)->TryGetStringField(TEXT("kind"), Kind) && Kind == TEXT("flame")
					&& (*Effect)->TryGetArrayField(TEXT("at"), At) && At->Num() == 3)
				{
					AddFire(FVector((*At)[0]->AsNumber(), (*At)[1]->AsNumber(), (*At)[2]->AsNumber()));
				}
			}
		}
	}

	// Everywhere else the names of the meshes tell.
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		// Only areas with sounds of their own hear their barriers.
		if (GetArea())
		{
			TInlineComponentArray<UPrimitiveComponent*> Bodies(*It);
			for (UPrimitiveComponent* Body : Bodies)
			{
				if (Body->GetClass()->GetName().Contains(TEXT("BarrierComponent")))
				{
					// The exit is closed from the start, which is not to be heard.
					Barriers.Add({ Body, Body->GetCollisionEnabled() != ECollisionEnabled::NoCollision });
				}
			}
		}

		TInlineComponentArray<UStaticMeshComponent*> Meshes(*It);
		for (const UStaticMeshComponent* Component : Meshes)
		{
			const UStaticMesh* Mesh = Component->GetStaticMesh();
			const FString Name = Mesh ? Mesh->GetName() : FString();
			const bool bFire = Name.Contains(TEXT("Campfire")) || Name.Contains(TEXT("Brazier")) || Name.Contains(TEXT("Torch"));
			const bool bWater = Name.Contains(TEXT("River")) || Name.Contains(TEXT("Reeds")) || Name.Contains(TEXT("Moat"));
			if (!bFire && !bWater)
			{
				continue;
			}

			const UInstancedStaticMeshComponent* Instanced = Cast<UInstancedStaticMeshComponent>(Component);
			if (!Instanced)
			{
				if (bWater)
				{
					Waters.Add(Component->Bounds.GetBox());
				}
				else
				{
					AddFire(Component->GetComponentLocation());
				}
				continue;
			}
			for (int32 Index = 0; Index < Instanced->GetInstanceCount(); ++Index)
			{
				FTransform Transform;
				if (!Instanced->GetInstanceTransform(Index, Transform, true))
				{
					continue;
				}
				if (bWater)
				{
					Waters.Add(FBox::BuildAABB(Transform.GetLocation(), FVector(60.0)));
				}
				else
				{
					AddFire(Transform.GetLocation());
				}
			}
		}
	}
	UE_LOG(LogRPG, Log, TEXT("Sound of %s: %d fires, %d waters"), *ZoneId.ToString(), Fires.Num(), Waters.Num());
}

void URPGAudioSubsystem::UpdateEmitters()
{
	const FVector Ears = GetPlayerLocation();
	const float Level = Mixer->bMuteWorld ? 0.f : 1.f;

	const URPGEventSubsystem* Events = bOpenWorld ? URPGEventSubsystem::Get(this) : nullptr;
	if (Events && (Events->Flames != Fires || Events->Waters.Num() != Waters.Num()))
	{
		Fires = Events->Flames;
		Waters = Events->Waters;
		FireSlots.Init(INDEX_NONE, RPGAudioTuning::FireLoops);
	}

	const FRPGAudioArea* Area = GetArea();
	const FName Burning = Area && Mixer->HasCue(Area->Fire) ? Area->Fire : Cue("FireLoop");

	// The few nearest fires burn audibly. A loop stays with its fire for as long as that is one of them.
	TArray<int32> Nearest;
	for (int32 Index = 0; Index < Fires.Num(); ++Index)
	{
		if (FVector::DistSquared(Fires[Index], Ears) < FMath::Square(RPGAudioTuning::HearingRange))
		{
			Nearest.Add(Index);
		}
	}
	Nearest.Sort([this, &Ears](int32 A, int32 B) { return FVector::DistSquared(Fires[A], Ears) < FVector::DistSquared(Fires[B], Ears); });
	if (Nearest.Num() > RPGAudioTuning::FireLoops)
	{
		Nearest.SetNum(RPGAudioTuning::FireLoops);
	}
	for (int32& Slot : FireSlots)
	{
		if (Nearest.Remove(Slot) == 0)
		{
			Slot = INDEX_NONE;
		}
	}
	for (int32 Index = 0; Index < FireSlots.Num(); ++Index)
	{
		int32& Slot = FireSlots[Index];
		if (Slot == INDEX_NONE && Nearest.Num() > 0)
		{
			Slot = Nearest[0];
			Nearest.RemoveAt(0);
		}
		const bool bBurns = Fires.IsValidIndex(Slot);
		Mixer->HoldAt(Cue(RPGAudioTuning::FireKeys[Index]), Burning, bBurns ? Fires[Slot] : Ears, bBurns ? Level : 0.f, false);
	}

	// Water is long, so its sound walks along the bank with the player.
	FVector Bank = Ears;
	double BankDistance = FMath::Square(static_cast<double>(RPGAudioTuning::HearingRange));
	bool bWater = false;
	for (const FBox& Water : Waters)
	{
		const FVector Point = Water.GetClosestPointTo(Ears);
		const double Distance = FVector::DistSquared(Point, Ears);
		if (Distance < BankDistance)
		{
			BankDistance = Distance;
			Bank = Point;
			bWater = true;
		}
	}
	Mixer->HoldAt(Cue("RiverLoop"), Cue("RiverLoop"), Bank, bWater ? Level : 0.f, true);
	Mixer->HoldAt(Cue("PortalLoop"), Cue("PortalLoop"), PortalLocation, bPortalOpen ? Level : 0.f, true);
	UpdateBurning(Ears, Level);
}

void URPGAudioSubsystem::UpdateBurning(const FVector& Ears, float Level)
{
	const double Time = GetWorld()->GetTimeSeconds();
	if (Time >= NextBurnLook)
	{
		NextBurnLook = Time + 0.4;
		Alight.Reset();
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (!RPGAudioTuning::IsNamed(**It, TEXT("ZoneGenerator")))
			{
				continue;
			}
			TInlineComponentArray<UStaticMeshComponent*> Bodies(*It);
			for (UStaticMeshComponent* Body : Bodies)
			{
				UMaterialInstanceDynamic* Skin = Cast<UMaterialInstanceDynamic>(Body->GetOverlayMaterial());
				if (Skin && Skin->K2_GetScalarParameterValue(TEXT("Ember")) > RPGAudioTuning::BurningEmber
					&& FVector::DistSquared(Body->GetComponentLocation(), Ears) < FMath::Square(RPGAudioTuning::HearingRange))
				{
					Alight.Add(Body);
				}
			}
		}
		Alight.Sort([&Ears](const TWeakObjectPtr<UStaticMeshComponent>& A, const TWeakObjectPtr<UStaticMeshComponent>& B)
		{
			return A.IsValid() && B.IsValid() && FVector::DistSquared(A->GetComponentLocation(), Ears) < FVector::DistSquared(B->GetComponentLocation(), Ears);
		});
		if (Alight.Num() > RPGAudioTuning::FireLoops)
		{
			Alight.SetNum(RPGAudioTuning::FireLoops);
		}
	}

	// A loop stays with its fire for as long as that is one of the nearest.
	BurnSlots.SetNum(RPGAudioTuning::FireLoops);
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Free = Alight;
	for (TWeakObjectPtr<UStaticMeshComponent>& Slot : BurnSlots)
	{
		if (!Slot.IsValid() || Free.Remove(Slot) == 0)
		{
			Slot = nullptr;
		}
	}
	for (int32 Index = 0; Index < BurnSlots.Num(); ++Index)
	{
		TWeakObjectPtr<UStaticMeshComponent>& Slot = BurnSlots[Index];
		if (!Slot.IsValid() && Free.Num() > 0)
		{
			Slot = Free[0];
			Free.RemoveAt(0);
		}
		const bool bBurns = Slot.IsValid();
		Mixer->HoldAt(Cue(RPGAudioTuning::BurnKeys[Index]), Cue("TreeBurnLoop"), bBurns ? Slot->GetComponentLocation() : Ears, bBurns ? Level : 0.f, false);
	}
}
