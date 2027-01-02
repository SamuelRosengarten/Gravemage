#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCombat.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGEnemyHazard.generated.h"

class ARPGFXField;
class UInstancedStaticMeshComponent;
class URPGEnemyRopeComponent;
class URPGEnemyTelegraphComponent;
class URPGVisualComponent;

enum class ERPGEnemyHazardStyle : uint8
{
	/** Spikes burst out of a marked circle. */
	Eruption,
	/** Something heavy drops on a marked circle. */
	Falling,
	/** A ring that expands along the ground. Dash through it. */
	Shockwave,
	/** One of several circles that a heavy arm passes over, one after the other. */
	Blow,
	/** A body flies in from afar and bursts on a marked circle. */
	Thrown,
	/** A ring of thorns that closes and stays. Hurts whoever is outside of it. */
	Thorns,
	/** Spat silk. Spreads over a marked circle, stays for a while and slows whoever walks through it. A dash tears free. */
	Web,
	/** A lane that a heavy blade comes down on. The ground splits along it. */
	Cleave,
	/** A lane along which a chain flies out and back. */
	Hook,
	/** A lane that a gallows falls over. It rises at the start of the lane first. */
	Gallows,
	/** Blood covers the whole arena but for a few lanes, which stay dry and wander. Hurts whoever stands in it. */
	Flood,
	/** A patch of thorns that grows out of the ground and stays. Hurts whoever stands in it, and never anybody else. */
	Bed
};

/** Boss attack that lives on its own: draws its warning, hurts the player once at most, then removes itself. */
UCLASS(NotPlaceable)
class RPG_API ARPGEnemyHazard : public AActor
{
	GENERATED_BODY()

public:
	ARPGEnemyHazard();

	/** Eruption or Falling: strikes the circle after Delay seconds. Location.Z is the ground height. */
	static ARPGEnemyHazard* SpawnCircle(UWorld* World, ERPGEnemyHazardStyle InStyle, const FRPGEnemyAttack& InAttack,
		const FVector& Location, float InRadius, float InDelay);

	static ARPGEnemyHazard* SpawnShockwave(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location,
		float StartRadius, float InMaxRadius, float InSpeed);

	/** One circle of a blow that comes from Origin. All circles of a blow share Contact, so that it lands once at most. */
	static ARPGEnemyHazard* SpawnBlow(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
		float InRadius, float InDelay, const TSharedRef<bool>& Contact);

	/** Strikes the circle after Delay seconds with something thrown from InOrigin. VisualId is its body in Content/Characters. */
	static ARPGEnemyHazard* SpawnThrown(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
		float InRadius, float InDelay, FName InVisualId);

	/** Lands after Delay seconds and stays for Seconds. */
	static ARPGEnemyHazard* SpawnWeb(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& InOrigin, const FVector& Location,
		float InRadius, float InDelay, float Seconds);

	/**
	 * Cleave, Hook or Gallows: strikes the strip from Location along Direction after Delay seconds. Strips that share Contact hurt once at
	 * most. Caught becomes true when the player was really hurt and not only in the way.
	 */
	static ARPGEnemyHazard* SpawnLane(UWorld* World, ERPGEnemyHazardStyle InStyle, const FRPGEnemyAttack& InAttack, const FVector& Location,
		const FVector& InDirection, float InLength, float InHalfWidth, float InDelay, const TSharedRef<bool>& Contact, const TSharedPtr<bool>& InCaught = nullptr);

	/** Closes from StartRadius to EndRadius within Seconds, then stays until it is destroyed. */
	static ARPGEnemyHazard* SpawnThorns(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location,
		float InStartRadius, float EndRadius, float Seconds);

	/**
	 * After Delay seconds blood covers the circle for Seconds. Lanes along InDirection stay dry, DryHalfWidth to either side of their middle.
	 * One of them begins at FirstDry, and all of them sway together.
	 */
	static ARPGEnemyHazard* SpawnFlood(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Center, float InRadius, const FVector& InDirection,
		const FVector& FirstDry, float DryHalfWidth, float InDelay, float Seconds);

	/** The body of the attacker tells of it, not the ground: no mark. Call it right after spawning. */
	void Hush();
	/** Breaks out of the ground, which cracks and throws up earth, instead of falling from above. Call it right after spawning. */
	void BreakGround();

	/** Grows within Delay seconds and stays for Seconds. */
	static ARPGEnemyHazard* SpawnBed(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& Location, float InRadius, float InDelay, float Seconds);

	/** What was thrown sticks in the ground for so long, point first, instead of bursting. */
	void Stand(float Seconds);

	/** A Hook without a chain: a thread hangs between both ends of the lane, this high, until it is pulled tight and strikes. */
	void MakeThread(float Height);

	/** For show only: the player was already hurt by the blow that caused it. */
	void MarkContactUsed() { bContactUsed = true; }

	virtual void Tick(float DeltaSeconds) override;

	bool IsShockwave() const { return Style == ERPGEnemyHazardStyle::Shockwave; }
	/** Only the inside of its radius is safe. */
	bool IsThorns() const { return Style == ERPGEnemyHazardStyle::Thorns; }
	bool IsBed() const { return Style == ERPGEnemyHazardStyle::Bed; }
	/** A strip from its location along GetLaneDirection. GetRadius is half of its width. */
	bool IsLane() const { return Style == ERPGEnemyHazardStyle::Cleave || Style == ERPGEnemyHazardStyle::Hook || Style == ERPGEnemyHazardStyle::Gallows; }
	const FVector& GetLaneDirection() const { return LaneDirection; }
	float GetLaneLength() const { return LaneLength; }
	/** Everything is covered but some lanes. */
	bool IsFlood() const { return Style == ERPGEnemyHazardStyle::Flood; }
	/** The way from Point to the middle of the nearest dry lane, as it will lie in so many seconds. */
	FVector GetWayToDry(const FVector& Point, float SecondsAhead = 0.f) const;
	float GetDryHalfWidth() const { return DryHalf; }
	/** It can still hurt the player inside its circle or on its ring. Never true for thorns and floods. */
	bool IsDangerous() const { return !bStruck && !bContactUsed && !IsThorns() && !IsFlood() && !IsBed() && !(SharedContact && *SharedContact); }
	/** Of the marked circle, or of the ring at this moment. */
	float GetRadius() const { return Radius; }
	float GetRingSpeed() const { return RingSpeed; }
	/** Seconds until a circle strikes. */
	float GetTimeLeft() const { return Delay - Elapsed; }

private:
	static ARPGEnemyHazard* SpawnHazard(UWorld* World, const FVector& Location);
	void BeginStrike();
	void TickCircle();
	void TickShockwave(float DeltaSeconds);
	void TickThorns(float DeltaSeconds);
	void TickBed(float DeltaSeconds);
	void TickThrown();
	void TickWeb();
	void TickLane();
	void StrikeLane();
	/** Stands up at the start of the lane, leans, and comes down. */
	void TickGallows();
	void TickThread();
	void TickStanding();
	void TickFlood(float DeltaSeconds);
	/** The blood itself, as strips across the lanes. Level goes from 0 to 1. */
	void DrawFlood(float Level);
	/** Where the dry lanes are at some time, as the distance of one of them from the middle. */
	float GetFloodShift(float AtSeconds) const;
	void SpreadWeb();
	void PlaceRing();

	/** The shared sprite field, or null while its art is missing. */
	ARPGFXField* GetArt() const;
	void TickFaller();
	/** The glowing line on the ground of a shockwave or of thorns. */
	void AddFront(ARPGFXField& Field);
	void PlaceFront(ARPGFXField& Field);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGEnemyTelegraphComponent> Telegraph;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shapes;
	/** What comes down on a Falling circle. Sprites follow it. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Faller;
	/** Of something thrown. */
	UPROPERTY(Transient) TObjectPtr<URPGVisualComponent> Body;
	FRPGFXHandle Front;
	float NextFlames = 0.f;

	FRPGEnemyAttack Attack;
	ERPGEnemyHazardStyle Style = ERPGEnemyHazardStyle::Eruption;
	/** Where a blow or something thrown comes from. */
	FVector Origin = FVector::ZeroVector;
	FName VisualId;
	TSharedPtr<bool> SharedContact;
	TSharedPtr<bool> Caught;
	FVector LaneDirection = FVector::ForwardVector;
	float LaneLength = 0.f;
	UPROPERTY(Transient) TObjectPtr<URPGEnemyRopeComponent> Chain;
	float ThornsFrom = 0.f;
	bool bStands = false;
	bool bBreaksGround = false;
	float NextClod = 0.f;
	bool bThread = false;
	float ThreadHeight = 0.f;
	/** Of a flood. */
	float DryHalf = 0.f;
	float FirstShift = 0.f;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Blood;
	TArray<FTransform> Strips;
	/** One outline around each flooded band. */
	TArray<FRPGFXHandle> Bands;
	/** Seconds that a web stays. */
	float StayTime = 0.f;
	/** Seconds the player has been in the thorns. */
	float TimeOutside = 0.f;
	int32 Sprouts = 0;
	float Elapsed = 0.f;
	float Delay = 1.f;
	float Radius = 100.f;
	float MaxRadius = 1000.f;
	float RingSpeed = 600.f;
	bool bStruck = false;
	bool bContactUsed = false;
};
