#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGEventSubsystem.h"
#include "Subsystems/WorldSubsystem.h"
#include "Templates/Function.h"
#include "RPGAudioSubsystem.generated.h"

class AActor;
class APawn;
class APlayerController;
class UActorComponent;
class UPointLightComponent;
class UPrimitiveComponent;
class UStaticMeshComponent;
struct FRPGAudioArea;
class URPGAudioMixer;
class URPGHealthComponent;
class URPGStatsComponent;

/**
 * Hears the game and gives it a voice. It never changes anything: it listens to the events of URPGEventSubsystem and
 * watches the rest (casts, telegraphs, footsteps, potions, projectiles) from outside.
 * It includes no other feature, so their actors are recognised by class name and their rows by reflection. If one of those
 * is renamed, its sound goes missing and nothing else happens.
 */
UCLASS()
class RPG_API URPGAudioSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	static URPGAudioSubsystem* Get(const UObject* WorldContext);

	virtual bool ShouldCreateSubsystem(UObject* Outer) const override;
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	/** Music fades and interface sounds go on behind a title screen or menu that pauses the game. */
	virtual bool IsTickableWhenPaused() const override { return true; }

	/** Plays any cue of Tools/Audio at the player. This is what the interface needs: Click, Hover, MergeSuccess and so on. */
	void PlayCue(FName Name);

	/** Title music instead of the zone's, and silence from the world behind it. */
	void SetTitleScreen(bool bShown);

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	enum class EFoe : uint8
	{
		Beast,
		Knight,
		Archer,
		Boss
	};

	/** An enemy, or a hazard on the ground, whose warning shape is being watched. */
	struct FWatched
	{
		TWeakObjectPtr<AActor> Actor;
		TWeakObjectPtr<UActorComponent> Telegraph;
		EFoe Foe = EFoe::Beast;
		float Windup = 0.5f;
		FVector LastLocation = FVector::ZeroVector;
		float Stride = 0.f;
		float LastSpeed = 0.f;
		int32 ComponentCount = 0;
		bool bHazard = false;
		bool bWarning = false;
		bool bStruck = false;
		/** The enemy's row id and the model it wears, which name its own sounds. */
		FName Id;
		FName Look;
		/** When it is heard next without doing anything. */
		double NextVoice = 0.0;
		/** It has seen the player and was heard saying so. */
		bool bNoticed = false;
	};

	/** Something that closes a way, watched for the moment it closes and opens. */
	struct FBarrier
	{
		TWeakObjectPtr<UPrimitiveComponent> Component;
		bool bClosed = false;
	};

	struct FSlotMemory
	{
		FName WandId;
		float Cooldown = 0.f;
		bool bUnlocked = false;
	};

	/** The parts of an attack's voice. Each is a family of cues that end in the id of the attack, such as WandCast_NailSpray. */
	enum class EVoice : uint8
	{
		/** While it is being gathered, for attacks with a cast time. */
		Gather,
		/** When it leaves the wand, or when it opens on the ground. */
		Cast,
		/** For as long as it flies, streams or stays open. */
		Fly,
		/** Every few steps, for what bursts out of the ground. */
		Erupt,
		/** Dropped, caught, dried up or closed. */
		End,
		Hit
	};

	/** An actor that appeared since the last tick. */
	struct FArrival
	{
		TWeakObjectPtr<AActor> Actor;
		/** The attack that hit someone in the frame in which it appeared, or null. */
		const FRPGSpellRow* Cause = nullptr;
		bool bAtPlayer = false;
	};

	/** A projectile in the air. Rows live as long as the game instance. */
	struct FThrown
	{
		const FRPGSpellRow* Spell = nullptr;
		/** Thrown by the mage, and not released by another attack. */
		bool bFromHand = false;
	};

	/** Everything that one cast threw. It shares one loop, however many nails there are. */
	struct FFlight
	{
		TArray<TWeakObjectPtr<AActor>> Actors;
		const FRPGSpellRow* Spell = nullptr;
		bool bFromHand = false;
		uint64 BirthFrame = 0;
		FName Key;
		/** None when too many loops run already. */
		FName Loop;
		FVector Location = FVector::ZeroVector;
		float Distance = 0.f;
		float Pitch = 1.f;
		float Doppler = 0.f;
		float Travelled = 0.f;
		float NextEruption = 0.f;
		bool bComingBack = false;
	};

	/** An attack that stays open on the ground. */
	struct FOpenField
	{
		TWeakObjectPtr<AActor> Actor;
		const FRPGSpellRow* Spell = nullptr;
		FName Key;
		FName Loop;
		FVector Location = FVector::ZeroVector;
		float Pitch = 1.f;
		double NextEruption = 0.0;
	};

	/** Runs on world time, so hit-stop delays it like everything else. */
	struct FLater
	{
		double Time = 0.0;
		TFunction<void()> Action;
	};

	void HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandlePlayerDamage(const FRPGDamageInfo& Info);
	void HandleKill(const FRPGEnemyKilledEvent& Event);
	void HandleBossState(AActor* Boss, FName EnemyId, bool bActive);
	void HandleZoneEntered(FName NewZoneId);
	void HandlePlaceEntered(FName PlaceId);
	void HandlePickup(FName ItemId, int32 Count);
	void HandleLevelUp(int32 NewLevel);
	void HandleNotification(const FText& Message);
	void HandleSoundCue(FName Name);
	void HandleStatsChanged();
	void HandleActorSpawned(AActor* Actor);
	void HandleActorDestroyed(AActor* Actor);

	void Play(FName Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f);
	void After(float Seconds, TFunction<void()>&& Action);
	void RunLater();

	void WatchPlayer(double Now);
	void WatchPlayerMovement(APawn& Pawn);
	void WatchNewActors();
	void WatchFoes();
	void WatchHazard(FWatched& Hazard);
	void WatchFoe(FWatched& Foe);
	void WatchBoss();
	void WatchBarriers();
	/** The sounds of the zone the player is in, or null for one without its own. */
	const FRPGAudioArea* GetArea() const;
	/** A sound that one enemy has for this moment, such as ThornWolfHurt, or None. */
	FName FindFoeCue(const ANSICHAR* Moment, FName EnemyId, FName Look) const;
	/** A boss's own version of a sound, such as BossSlam_HollowGrandfather, or the common one. */
	FName BossVariant(FName Common, FName EnemyId) const;
	FName GetLookOf(FName EnemyId) const;
	void UpdateMusic(float RealDelta);
	void UpdateAmbience(double Now);
	void UpdateEmitters();
	/** The loops of what the scenery has set alight, at the few nearest. */
	void UpdateBurning(const FVector& Ears, float Level);
	/** The loops of glades, ruins, mushrooms and stone circles. A fight drowns them. */
	void UpdateQuiet(bool bFight);
	void UpdateListener(APlayerController* Player) const;

	// Wands, in RPGAudioWands.cpp.
	void WatchBelt(const APawn& Pawn, double Now);
	void StartSpell(const FRPGSpellRow& Row);
	void ReleaseSpell(const FRPGSpellRow& Row);
	/** An attack as it is released, by its own voice or by that of its shape and element. */
	void PlayRelease(const FRPGSpellRow& Simple, const FVector& Location, float Volume, float Pitch);
	/** A taste of an attack that only comes out later, where its carrier hits. */
	void PlayFlavour(const FRPGSpellRow& Simple, const FVector& Location, float Volume, float Pitch);
	/** What a fused attack sets off at a place, once in a moment. */
	void PlayBlast(const FRPGSpellRow& Simple, const FVector& Location);
	void NoteArrival(AActor& Actor);
	/** Which attack an actor belongs to. Latest is the last one that was cast. */
	FThrown Identify(const AActor& Actor, const FArrival& Arrival, ERPGSpellShape Shape, const FRPGSpellRow* Latest) const;
	void BeginFlight(AActor& Actor, const FArrival& Arrival);
	void WatchFlights();
	void EndFlight(AActor& Actor);
	void OpenField(AActor& Actor, const FArrival& Arrival);
	void DropMeteors(const FVector& Center, const FRPGSpellRow& Row, bool bFromHand);
	void WatchFields();
	void WatchStream();
	/** Lets go of all loops of attacks. */
	void SilenceWands();
	void LetGo(FName Key, FName Loop, const FVector& Location);
	FName MakeLoopKey();

	/** None when the attack has no such voice. */
	FName FindVoice(EVoice Voice, const FRPGSpellRow& Simple) const;
	bool PlayVoice(EVoice Voice, const FRPGSpellRow& Simple, const FVector& Location, float Volume = 1.f, float Pitch = 1.f);
	/** The attack of the wand with this item id. */
	const FRPGSpellRow* FindAttack(FName WandId) const;
	/** The simple attack that is the outside of a fused one. */
	const FRPGSpellRow& GetCarrier(const FRPGSpellRow& Row) const;
	/** The simple attack inside a fused one that deals this element. */
	const FRPGSpellRow& GetPart(const FRPGSpellRow& Row, ERPGElement Element) const;
	const FRPGSpellRow* FindPayload(const FRPGSpellRow& Row, ERPGSpellShape Shape) const;

	/** Finds the fires, the water and the barriers of the zone. */
	void FindEmitters();
	/** Null once every light of the zone is known. */
	UPointLightComponent* FindNewLight() const;
	EFoe ClassifyFoe(FName EnemyId) const;
	const FWatched* FindWatched(const AActor* Actor) const;
	APawn* GetPlayerPawn() const;
	FVector GetPlayerLocation() const;
	void ForgetPlayer();

	UPROPERTY(Transient) TObjectPtr<URPGAudioMixer> Mixer;

	TArray<FArrival> NewActors;
	TArray<TWeakObjectPtr<AActor>> Arrows;
	TArray<FWatched> Watched;
	TArray<FBarrier> Barriers;
	TArray<FLater> Later;
	FDelegateHandle SpawnedHandle;
	FDelegateHandle DestroyedHandle;

	// The player.
	TWeakObjectPtr<APawn> PlayerPawn;
	TWeakObjectPtr<URPGHealthComponent> PlayerHealth;
	TWeakObjectPtr<URPGStatsComponent> PlayerStats;
	FVector LastPlayerLocation = FVector::ZeroVector;
	double QuietUntil = 0.0;
	/** Stolen life heals in jumps, like a potion. */
	double StolenUntil = 0.0;
	double NextHeartbeat = 0.0;
	float LastHealth = 0.f;
	float LastHealthFraction = 1.f;
	float LastShield = 0.f;
	float LastMana = 0.f;
	float PlayerStride = 0.f;
	float LastPlayerSpeed = 0.f;
	bool bStatsChanged = false;

	// The wands.
	TArray<FSlotMemory> Slots;
	/** Wands reach the toolbar without a hand after a pickup, a merge or a new level, and all at once from a save. */
	double BeltQuietUntil = 0.0;
	double BeltKnownFrom = 0.0;
	/** The last attack that was cast. */
	const FRPGSpellRow* ReleasedSpell = nullptr;
	/** Its field has not opened yet. */
	bool bFieldPending = false;
	/** The last attack that hit someone, and when. What it releases there appears in the same frame. */
	const FRPGSpellRow* LastHitSpell = nullptr;
	FVector LastHitLocation = FVector::ZeroVector;
	uint64 LastHitFrame = 0;
	TMap<TWeakObjectPtr<AActor>, FThrown> Flying;
	TArray<FFlight> Flights;
	TArray<FOpenField> Fields;
	/** The beam that is being held, or null. */
	const FRPGSpellRow* Stream = nullptr;
	double StreamUntil = 0.0;
	double NextBlast = 0.0;
	int32 LoopCount = 0;

	// The place.
	FName ZoneId;
	ERPGZoneTheme Theme = ERPGZoneTheme::Medieval;
	TArray<FVector> Fires;
	TArray<FBox> Waters;
	/** Which fire each of the few fire loops burns at. */
	TArray<int32> FireSlots;
	/** What burns now, and which of it each of the few loops is at. */
	TArray<TWeakObjectPtr<UStaticMeshComponent>> Alight;
	TArray<TWeakObjectPtr<UStaticMeshComponent>> BurnSlots;
	double NextBurnLook = 0.0;
	/** World time until which the hero counts as fighting, and the calm of the place stays away. */
	double FightUntil = 0.0;
	/** The nearest old place of each kind, if bQuietHere. */
	FVector QuietPlaces[3] = { FVector::ZeroVector, FVector::ZeroVector, FVector::ZeroVector };
	bool bQuietHere[3] = { false, false, false };
	bool bGlade = false;
	double NextQuietLook = 0.0;
	/** The lights the zone began with. The portal brings a new one, which tells where it is. */
	TSet<TWeakObjectPtr<UPointLightComponent>> ZoneLights;
	FVector PortalLocation = FVector::ZeroVector;
	double EmittersTime = 0.0;
	double NextSpot = 0.0;
	bool bEmittersPending = false;
	bool bPortalOpen = false;

	// The boss.
	TWeakObjectPtr<AActor> Boss;
	FName BossId;
	int32 BossPhase = 1;
	bool bBossActive = false;
	/** ZoneId is then the area whose sounds the place has. */
	bool bOpenWorld = false;

	double LastRealTime = 0.0;
	float TimeWithoutZone = 0.f;
	bool bTitleRequested = false;
	bool bTitleKnown = false;
};
