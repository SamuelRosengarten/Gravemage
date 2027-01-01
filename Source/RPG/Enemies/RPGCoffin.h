#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "GameFramework/Actor.h"
#include "RPGCoffin.generated.h"

class ARPGCoffin;
class URPGVisualComponent;

/** One of the six who carry the coffin. Takes no notice of anybody until somebody strikes one of them. */
UCLASS()
class RPG_API ARPGMourner : public ARPGEnemyCharacter
{
	GENERATED_BODY()

public:
	/** Side and row under the coffin, counted by the coffin. */
	void SetBurden(ARPGCoffin* InCoffin, int32 InPlace);
	virtual void SetCampOrders(const FRPGCampOrders& InOrders) override;
	virtual void BeginPlay() override;

protected:
	virtual bool TickRest(float DeltaSeconds) override;

private:
	/** Back to the others. */
	void WalkTo(const FVector& Way);

	TWeakObjectPtr<ARPGCoffin> Coffin;
	int32 Place = 0;
};

/**
 * A coffin on the shoulders of its mourners, on its way to an open grave. It goes as fast as they do, falls when they let go of it, and is
 * picked up again when three of them are left and nobody fights. What is done with it in the end is up to the night director.
 */
UCLASS(NotPlaceable)
class RPG_API ARPGCoffin : public AActor
{
	GENERATED_BODY()

public:
	ARPGCoffin();

	/** Call it right after spawning. The grave is at the end of the road, where Seconds of walking lead to. */
	void Begin(const TArray<FVector>& InRoad, float Seconds);
	void AddBearer(ARPGMourner& Bearer);

	/** Where the bearer of a place walks, and how fast. */
	FVector GetBearerPlace(int32 Place) const;
	const FVector& GetStride() const { return Stride; }
	bool IsCarried() const { return Step == EStep::Carried; }

	/** On the ground, and nobody is left who would pick it up. */
	bool IsFree() const;
	bool HasArrived() const { return Step == EStep::Arrived; }
	/** Somebody fights for it. */
	bool IsFoughtOver() const;
	/** The lid comes off. */
	void Open();
	/** Down into the grave. */
	void Bury();
	FVector GetGrave() const { return Road.Num() > 0 ? Road.Last() : GetActorLocation(); }

	virtual void Tick(float DeltaSeconds) override;

private:
	enum class EStep : uint8 { Carried, Falls, Lies, Arrived, Opened, Buried };

	int32 CountLiving() const;
	void SetStep(EStep NewStep);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Body;
	/** Waits at the end of the road. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Grave;

	TArray<TWeakObjectPtr<ARPGMourner>> Bearers;
	TArray<FVector> Road;
	int32 NextCorner = 1;
	EStep Step = EStep::Carried;
	float StepTime = 0.f;
	float Age = 0.f;
	float Speed = 80.f;
	float Height = 0.f;
	float FallSpeed = 0.f;
	FVector Stride = FVector::ZeroVector;
};
