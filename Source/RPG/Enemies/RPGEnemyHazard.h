#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCombat.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGEnemyHazard.generated.h"

class ARPGFXField;
class URPGEnemyTelegraphComponent;

enum class ERPGEnemyHazardStyle : uint8
{
	/** Spikes burst out of a marked circle. */
	Eruption,
	/** Something heavy drops on a marked circle. */
	Falling,
	/** A ring that expands along the ground. Dash through it. */
	Shockwave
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

	/** For show only: the player was already hurt by the blow that caused it. */
	void MarkContactUsed() { bContactUsed = true; }

	virtual void Tick(float DeltaSeconds) override;

	bool IsShockwave() const { return Style == ERPGEnemyHazardStyle::Shockwave; }
	/** It can still hurt the player. */
	bool IsDangerous() const { return !bStruck && !bContactUsed; }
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
	void PlaceRing();

	/** The shared sprite field, or null while its art is missing. */
	ARPGFXField* GetArt() const;
	void TickFaller();
	void PlaceFront(ARPGFXField& Field);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGEnemyTelegraphComponent> Telegraph;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shapes;
	/** What comes down on a Falling circle. Sprites follow it. */
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Faller;
	FRPGFXHandle Front;
	float NextFlames = 0.f;

	FRPGEnemyAttack Attack;
	ERPGEnemyHazardStyle Style = ERPGEnemyHazardStyle::Eruption;
	float Elapsed = 0.f;
	float Delay = 1.f;
	float Radius = 100.f;
	float MaxRadius = 1000.f;
	float RingSpeed = 600.f;
	bool bStruck = false;
	bool bContactUsed = false;
};
