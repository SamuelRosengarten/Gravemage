#pragma once

#include "CoreMinimal.h"
#include "Core/RPGEventSubsystem.h"
#include "Subsystems/WorldSubsystem.h"
#include "RPGGoreSubsystem.generated.h"

class ARPGGoreField;

/** Turns damage and kills into blood, dismemberment and hit-stop. Amount is set by the console variable rpg.Gore. */
UCLASS()
class RPG_API URPGGoreSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;
	virtual void Deinitialize() override;
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;

protected:
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

private:
	void HandleDamage(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleKill(const FRPGEnemyKilledEvent& Event);
	void HandleZoneEntered(FName ZoneId);
	/** The visible end that the blow asks for. False when this one has to burst like everyone else. */
	bool Finish(const FRPGEnemyKilledEvent& Event, AActor& Enemy, const FVector& Direction);

	UPROPERTY(Transient) TObjectPtr<ARPGGoreField> Field;
};
