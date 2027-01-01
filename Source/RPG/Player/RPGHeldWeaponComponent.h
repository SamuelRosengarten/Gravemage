#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RPGHeldWeaponComponent.generated.h"

/**
 * Shows the weapon that the player uses, in both hands if it has two parts. Mages keep the staff of their model.
 * The one that was used last stays in the hand until it leaves the toolbar.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGHeldWeaponComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URPGHeldWeaponComponent();

	/** Item id of a weapon on the toolbar. */
	void Use(FName WeaponId);

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	/** The weapon used last, or the first one that lies on the toolbar. */
	FName FindWeapon() const;
	void Show(FName WeaponId);
	void PutAway();

	/** One for each hand. The shapes of the weapon hang on them. */
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Hands;

	FName Used;
	FName Shown;
};
