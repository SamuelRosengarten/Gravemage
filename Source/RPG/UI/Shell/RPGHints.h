#pragma once

#include "CoreMinimal.h"

class APawn;
class URPGInventoryComponent;
class URPGStatsComponent;
class UWorld;

/** A prompt as the overlay draws it. */
struct FRPGHintView
{
	/** Names for FRPGArtPainter::KeyPlate. */
	TArray<FString> Keys;
	FText Text;
	/** 0 when there is nothing to show. */
	float Alpha = 0.f;
	/** The player has just done it. */
	bool bDone = false;
};

/**
 * Teaches the game one small prompt at a time. Each prompt waits for the moment when it is useful, disappears as soon as the
 * player does what it says, and never comes back. What was learned is kept in URPGRunRecord.
 */
class FRPGHints
{
public:
	/** Once per frame while the game runs. Paused time does not count. */
	void Tick(UWorld& World, const APawn* Player, float DeltaSeconds);
	void NoteDamageDealt() { bDealtDamage = true; TimeSinceFight = 0.f; }
	void NoteDamageTaken() { ++HitsTaken; TimeSinceFight = 0.f; }
	void NoteWandPickedUp() { bPickedUpWand = true; }
	void NoteMerged() { bMerged = true; }
	/** Forgets everything the player has learned. */
	void Reset();

	FRPGHintView GetView(bool bGamepad) const;

private:
	enum class EHint : uint8
	{
		Move,
		Attack,
		Dash,
		PickUp,
		Table,
		Merge,
		Equip,
		Drink,
		Count
	};

	bool IsLearned(EHint Hint) const;
	void Learn(EHint Hint);
	/** The player just did what the hint asks for, whether it is shown or not. */
	bool IsDone(EHint Hint) const;
	/** The hint would help right now. */
	bool IsUseful(EHint Hint) const;
	void Observe(const APawn& Player, float DeltaSeconds);

	// What the player does.
	TWeakObjectPtr<const APawn> Watched;
	TWeakObjectPtr<const URPGInventoryComponent> Inventory;
	FVector LastLocation = FVector::ZeroVector;
	/** The wands on the keys, one after the other. */
	TArray<FName> LastBelt;
	float Walked = 0.f;
	float Speed = 0.f;
	float HealthFraction = 1.f;
	float TimeSinceFight = 100.f;
	int32 HitsTaken = 0;
	bool bDealtDamage = false;
	bool bPickedUpWand = false;
	bool bMerged = false;
	bool bChangedBelt = false;
	bool bDrank = false;

	// What is shown.
	EHint Shown = EHint::Count;
	EHint Candidate = EHint::Count;
	float CandidateTime = 0.f;
	float ShownTime = 0.f;
	float Alpha = 0.f;
	/** Counts down after the player has done it. */
	float DoneTime = 0.f;
	/** A hint that was ignored stays away until this has run out. */
	float Rest[static_cast<int32>(EHint::Count)] = {};
	float NextScan = 0.f;
	bool bWandNearby = false;
};
