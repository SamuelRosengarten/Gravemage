#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGSpellGroundArea.generated.h"

class UStaticMeshComponent;

/**
 * GroundArea spells. The row decides the behaviour:
 *   Count > 1   bombardment: Count meteors land over Duration, each hitting Radius once, scattered around the target.
 *   otherwise   field: hits Radius every TickInterval for Duration, then bursts. Negative Knockback drags enemies in.
 * The payloads of a fused spell are released by the landing meteors, or again and again by the field.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGSpellGroundArea : public AActor
{
	GENERATED_BODY()

public:
	ARPGSpellGroundArea();

	/** Areas are made of many parts, so only a few may be open at once. */
	static constexpr int32 MaxLive = 7;
	static constexpr int32 MaxLiveSecondary = 4;

	/** bSecondary marks areas that were not cast by the mage directly. Null when there are too many. */
	static ARPGSpellGroundArea* Open(UWorld* World, const FRPGSpellCast& InSpell, const FVector& GroundLocation, bool bSecondary = false);

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	struct FMeteor
	{
		FVector Impact = FVector::ZeroVector;
		FVector Start = FVector::ZeroVector;
		float Age = 0.f;
		float NextTrail = 0.f;
		/** Index in Rocks, or INDEX_NONE when too many are falling at once. */
		int32 Rock = INDEX_NONE;
	};

	void Begin(const FRPGSpellCast& InSpell);
	/** Areas inside a fusion open together with it. */
	void OpenPayloadAreas();
	void TickPayloads();
	void BeginField();
	void TickField(float DeltaSeconds);
	void PullTargets(float DeltaSeconds);
	void EndField();
	void BeginBombardment();
	/** A piece of old timber to let fall. Without a size it is only something that can be moved like one. */
	UStaticMeshComponent* AddBeam(const FVector& Size);
	void TickBombardment(float DeltaSeconds);
	void DropMeteor();
	void LandMeteor(const FMeteor& Meteor);
	void ReleaseMeteorPayloads(const FVector& Location);
	void TickAftershocks();
	FVector PickImpact() const;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Shards;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> VoidCore;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> VoidShell;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> GroundDisc;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Rocks;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> RockFlames;

	struct FAftershock
	{
		FVector Location = FVector::ZeroVector;
		float Time = 0.f;
	};

	static int32 LiveCount;

	TArray<FMeteor> Meteors;
	TArray<FAftershock> Aftershocks;
	/** By payload. */
	TArray<float> NextPayload;
	TArray<bool> RockInUse;
	FRPGSpellCast Spell;
	float Age = 0.f;
	float NextTick = 0.f;
	float NextPulse = 0.f;
	int32 MeteorsDropped = 0;
	int32 MeteorsLanded = 0;
	int32 Pulses = 0;
	bool bBombardment = false;
};
