#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Enemies/RPGWandererCharacter.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGHuntsman.generated.h"

class ARPGHuntsman;
class URPGVisualComponent;

/** An iron trap. It is not particular: it holds the player, a hound, and the one who threw it when he rides over it. */
UCLASS(NotPlaceable)
class RPG_API ARPGJawTrap : public AActor
{
	GENERATED_BODY()

public:
	ARPGJawTrap();

	/** Flies from a hand to a place on the ground. */
	static ARPGJawTrap* Throw(UWorld* World, const FRPGEnemyAttack& InAttack, const FVector& From, const FVector& Ground);

	/** Lies there and waits. */
	bool IsOpen() const { return Step == EStep::Open && Age >= OpenSince; }
	bool IsUsed() const { return Step == EStep::Shut; }
	const FVector& GetLandingPlace() const { return Place; }
	void Snap();
	/** Falls to pieces after so many seconds. */
	void Rust(float Seconds);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	enum class EStep : uint8 { Flies, Open, Shut };

	void TickPlayer();
	void LetGo();
	void DropMark();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Body;

	FRPGEnemyAttack Attack;
	FRPGFXHandle Mark;
	FVector Hand = FVector::ZeroVector;
	FVector Place = FVector::ZeroVector;
	EStep Step = EStep::Flies;
	float Age = 0.f;
	float OpenSince = 0.f;
	float GoneAt = -1.f;
	/** Keeps the player until then. */
	float HoldsUntil = -1.f;
};

/** One of the three. Keeps to the side of the player on which there is no trap, and only runs at somebody when the horn is blown. */
UCLASS()
class RPG_API ARPGHuntHound : public ARPGEnemyCharacter
{
	GENERATED_BODY()

public:
	void Join(ARPGHuntsman& InMaster, int32 InPlace);
	/** The hunt begins, however many are awake already. */
	void Rouse();
	void Pounce(float Delay);
	/** The master is dead. They go to him once more, and then they are gone. */
	void Mourn(const FVector& InGrave);

protected:
	virtual void OnFightStarted() override;
	virtual bool ShouldKeepFighting() const override;
	virtual bool TickRest(float DeltaSeconds) override;
	virtual void TickFight(float DeltaSeconds) override;

private:
	void TickHerd(float DeltaSeconds);
	void TickPounce(float DeltaSeconds);
	void TickMourning(float DeltaSeconds);

	TWeakObjectPtr<ARPGHuntsman> Master;
	FVector Grave = FVector::ZeroVector;
	FVector LastGround = FVector::ZeroVector;
	float PounceAt = -1.f;
	float LaneLength = 0.f;
	float MournsSince = 0.f;
	int32 PlaceInPack = 0;
	bool bMourns = false;
};

/**
 * A rider whose horse has drowned. He wears its head and carries its saddle, and he still charges. He throws traps around the player, his
 * hounds stand where there are none, and when he blows the horn they run. But he never looks at the ground: whoever lets him ride over one
 * of his own traps has him by the leg, and he shines until the first blow lands.
 */
UCLASS()
class RPG_API ARPGHuntsman : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	virtual ERPGWandererSign GetSign() const override;

	virtual void SetCampOrders(const FRPGCampOrders& InOrders) override;
	virtual void Alert() override;
	virtual void Strengthen(float HealthScale, float DamageScale, float XPScale) override;

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

	/** Where a hound wants to stand, so that running away from it leads into a trap. */
	FVector GetHerdPlace(int32 Place) const;
	/** An open trap that touches the way from one point to the other. */
	ARPGJawTrap* FindTrapOn(const FVector& From, const FVector& To, float Reach) const;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void TickMove(float DeltaSeconds) override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;

private:
	enum EMove : int32 { Ride, Sweep, Horn, Traps };

	void CallPack();
	int32 CountPack() const;
	int32 CountTraps() const;
	void ThrowTraps();
	void DropTraps(float Seconds);
	void StepIntoTrap(ARPGJawTrap& Trap);
	void TearLoose();
	void Wound(float Share, FName SourceId);

	TArray<TWeakObjectPtr<ARPGHuntHound>> Pack;
	TArray<TWeakObjectPtr<ARPGJawTrap>> Thrown;
	TWeakObjectPtr<ARPGJawTrap> Holder;
	FRPGCampOrders PackOrders;
	/** What the place has made of him, for hounds that come later. */
	float PackHealth = 1.f;
	float PackDamage = 1.f;
	FVector LastGround = FVector::ZeroVector;
	float RideLength = 0.f;
	float NextTraps = 0.f;
	float NextHorn = 0.f;
	float NextRide = 0.f;
	bool bPackOrders = false;
	/** Once in a fight the horn brings those back who have fallen. */
	bool bRecalled = false;
	bool bCaught = false;
	bool bTears = false;
};
