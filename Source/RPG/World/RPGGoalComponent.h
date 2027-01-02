#pragma once

#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "CoreMinimal.h"
#include "RPGGoalComponent.generated.h"

class ARPGZoneGenerator;

/**
 * Where the player is going: what was chosen on the map, and without a choice the first stronghold whose boss lives. The small map shows it.
 * Named in Config/DefaultGame.ini and added to the player.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGGoalComponent : public UActorComponent, public IRPGGoalSource
{
	GENERATED_BODY()

public:
	URPGGoalComponent();
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	virtual FRPGGoalView GetGoal() const override { return Goal; }
	virtual void FollowGoal(const FVector2D& At, const FString& Name) override;

private:
	void Choose();

	TWeakObjectPtr<ARPGZoneGenerator> Zone;
	FRPGGoalView Goal;
	TOptional<FVector2D> Chosen;
	FString ChosenName;
	float SinceLook = 100.f;
};
