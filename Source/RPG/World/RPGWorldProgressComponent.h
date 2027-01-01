#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "RPGWorldProgressComponent.generated.h"

class ARPGZoneGenerator;
class URPGProgressionComponent;
struct FRPGWorldRecord;

/**
 * Which areas the player has cleared, which are open, and travel between them. The save belongs to URPGProgressionComponent, and
 * the areas themselves to ARPGZoneGenerator. An area without a stage is skipped: what comes after it opens without it.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGWorldProgressComponent : public UActorComponent, public IRPGWorldProgress
{
	GENERATED_BODY()

public:
	URPGWorldProgressComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	// IRPGWorldProgress
	virtual FName GetCurrentZone() const override;
	virtual bool IsZoneCleared(FName ZoneId) const override;
	/** Never for an area without a stage. */
	virtual bool IsZoneOpen(FName ZoneId) const override;
	virtual bool CanTravel() const override;
	virtual bool TravelTo(FName ZoneId) override;
	virtual FSimpleMulticastDelegate& OnWorldProgressChanged() override { return ProgressChanged; }

	/** Where the saved character goes on, or the first area for a new one. Works before BeginPlay. */
	FName GetStartZone() const;
	void MarkCleared(FName ZoneId);

private:
	void HandleZoneEntered(FName ZoneId);
	/** Cleared, or skipped because it has no stage yet. */
	bool IsBehind(FName ZoneId, int32 Depth) const;
	/** Only areas of a biome are remembered. The older lands are for tests. */
	bool IsOnMap(FName ZoneId) const;
	const FRPGWorldRecord& GetRecord() const;
	URPGProgressionComponent* FindProgression() const;
	ARPGZoneGenerator* FindGenerator() const;

	mutable TWeakObjectPtr<ARPGZoneGenerator> Generator;
	FSimpleMulticastDelegate ProgressChanged;
};
