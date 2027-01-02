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
	/** Lifts the veil of the map around the player. */
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// IRPGWorldProgress
	virtual FName GetCurrentZone() const override;
	virtual bool IsZoneCleared(FName ZoneId) const override;
	/** Never for an area without a stage. */
	virtual bool IsZoneOpen(FName ZoneId) const override;
	virtual bool CanTravel() const override;
	virtual bool TravelTo(FName ZoneId) override;
	virtual bool GetWorldMap(FRPGWorldMapView& OutView) const override;
	virtual bool TravelToFire(FName FireId) override;
	virtual FSimpleMulticastDelegate& OnWorldProgressChanged() override { return ProgressChanged; }

	/** Where the saved character goes on, or the first area for a new one. Works before BeginPlay. */
	FName GetStartZone() const;
	void MarkCleared(FName ZoneId);
	/** Every boss of an open world rises again, its door is shut, and the player begins at the first fire. Nothing else is lost. */
	void BeginNextNight(const TArray<FRPGPlaceRow>& Places, FName BigBoss);

	// An open world
	bool IsFireLit(FName FireId) const;
	void LightFire(FName FireId);
	/** The character goes on from here. Saves. */
	void RestAt(FName FireId);
	FName GetLastFire() const;
	/** Tells progression at which burning fire the player stands, or None. */
	void SetFire(FName FireId);
	/** The player has died there. All blood stays behind, and the grave before this one is forgotten with what lay in it. */
	void DigGrave(const FVector2D& At);
	/** Gives back the blood that lies in it. */
	void CloseGrave();
	const FRPGGrave& GetGrave() const;
	/** Chests, shrines and the first death of each Wanderer. */
	bool IsFound(FName Id) const;
	void MarkFound(FName Id);

private:
	void HandleZoneEntered(FName ZoneId);
	/** Shows where the blood lies, and gives it back to whoever gets there alive. */
	void TickGrave();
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
