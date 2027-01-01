#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RPGHeldWeaponComponent.generated.h"

/**
 * Shows the weapon that the player uses, in both hands if it has two parts. Mages keep the staff of their model.
 * The one that was used last stays in the hand until it leaves the toolbar. The sworn weapon glows in the colour of its oath, and
 * brighter with every step of fervour.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGHeldWeaponComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URPGHeldWeaponComponent();

	/** Item id of a weapon on the toolbar. */
	void Use(FName WeaponId);
	/** Before the body changes. The weapon comes back into the new hands by itself. */
	void LetGo();
	/** A point on the blade in the right hand, 0 at the grip and 1 at the tip. The middle of the body without a blade. */
	FVector GetBladePoint(float Share) const;
	/** Item id of the weapon in the hand. */
	FName GetShown() const { return Shown; }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** The weapon used last, or the first one that lies on the toolbar. */
	FName FindWeapon() const;
	void Show(FName WeaponId);
	void PutAway();
	void UpdateGlow();

	/** One for each hand. The shapes of the weapon hang on them. */
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Hands;

	FName Used;
	FName Shown;
	/** Of the weapon with all its parts. */
	FString Look;
};
