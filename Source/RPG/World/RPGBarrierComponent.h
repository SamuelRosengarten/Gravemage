#pragma once

#include "CoreMinimal.h"
#include "Components/BoxComponent.h"
#include "RPGBarrierComponent.generated.h"

class UInstancedStaticMeshComponent;

/** Thorns and stakes that grow out of the ground and close a way. Open when it is created. */
UCLASS()
class RPG_API URPGBarrierComponent : public UBoxComponent
{
	GENERATED_BODY()

public:
	URPGBarrierComponent();

	/**
	 * Call it once, after registration. InFight is the fight that closes it, or INDEX_NONE for the exit of the area.
	 * Adds the models to OutComponents, which owns them.
	 */
	void Setup(const FBox2D& InArea, int32 InFight, TArray<TObjectPtr<USceneComponent>>& OutComponents);

	void SetClosed(bool bInClosed);
	bool IsClosed() const { return bClosed; }
	int32 GetFight() const { return Fight; }
	/** Whether a body of this radius would be caught in it. */
	bool Touches(const FVector2D& Point, float Radius) const { return Area.ExpandBy(Radius).IsInsideOrOn(Point); }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	void PlaceModels();

	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> Models;
	FBox2D Area = FBox2D(ForceInit);
	int32 Fight = INDEX_NONE;
	bool bClosed = false;
	/** 0 below the ground, 1 fully grown. */
	float Growth = 0.f;
};
