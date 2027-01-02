#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "Enemies/RPGEnemyCombat.h"
#include "FX/RPGFXTypes.h"
#include "RPGEnemyTelegraphComponent.generated.h"

class ARPGFXField;

/**
 * Flat warning shape on the ground. A bright border shows the danger area and a fill grows until the attack lands.
 * Stays where it was placed when its owner moves. Reusable: every Show call replaces the previous shape.
 *
 * With the sprite art it is a thin glowing outline, and when an enemy's own blow lands it also plays the blow: the cut of a
 * blade, the cracks of a slam or the fire of a charge.
 */
UCLASS()
class RPG_API URPGEnemyTelegraphComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URPGEnemyTelegraphComponent();

	/** Center.Z is the ground height. */
	void ShowCircle(const FVector& Center, float Radius, float Duration, const FLinearColor& Color);

	/** A strip starting at Start and running along Direction. */
	void ShowLane(const FVector& Start, const FVector& Direction, float Length, float HalfWidth, float Duration, const FLinearColor& Color);

	/**
	 * No shape at all: the body tells what comes. It still counts as a warning for whoever listens to this component, which is how the sound
	 * knows that something begins and when it strikes.
	 */
	void ShowNothing(float Duration);

	/**
	 * For what breaks out of the ground: from now on the shape has the colour of earth instead of the red of things that fall from above.
	 * Call it after Show.
	 */
	void SetEarthen();

	/** Moves the current shape while the attacker is still aiming. */
	void Place(const FVector& Location, const FVector& Direction);

	void HideTelegraph();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void Show(ERPGEnemyShape Shape, float Duration, const FLinearColor& Color);
	void UpdateFill();

	void ShowMark(ARPGFXField& Field, float Duration);
	/** Follows Place and shows how far the wind-up is. */
	void UpdateMark(ARPGFXField& Field);
	void PlayStrike(ARPGFXField& Field) const;
	/** Shortly before the blow lands, the weapon begins to leave a trail. */
	void WatchSwing();
	bool IsBossOwner() const;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Border;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Background;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Fill;

	/** Full size along X and Y. */
	FVector2D Extent = FVector2D::ZeroVector;
	FRPGFXHandle Mark;
	/** Crown of thorns around a boss that is up to something. */
	FRPGFXHandle Rune;
	float Elapsed = 0.f;
	float FillDuration = 1.f;
	bool bLane = false;
	/** Draws nothing. */
	bool bQuiet = false;
	/** Looked for a weapon to follow in this wind-up, and found one. */
	bool bSwingSeen = false;
	bool bTrailed = false;
};
