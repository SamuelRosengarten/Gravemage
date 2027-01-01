#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGWandererCharacter.h"
#include "RPGChoir.generated.h"

/**
 * Three heads on one robe, each looking in a direction of its own, and each with a note and a colour: red, blue and green. They sing a tune
 * of three notes, and then the robe begins to turn. Who strikes the heads in the order of the tune breaks the song. A blow lands on the head
 * that looks at the player, so it is a matter of waiting for the right one or of running around to it, and it shines when it is there. The
 * wrong head spoils the tune, and it has to be begun again. If time runs out, all three sing the last verse.
 */
UCLASS()
class RPG_API ARPGChoir : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	virtual ERPGWandererSign GetSign() const override;
	virtual float GetSecondsToStrike() const override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnKilled() override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void TickWarning(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void TickMove(float DeltaSeconds) override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;
	virtual void FilterDamage(const FRPGDamageInfo& Info, float& Amount) override;

private:
	enum EMove : int32 { Verse, Breath, Song, Finale };

	bool IsAnswering() const { return Move == Song && State == ERPGEnemyState::Attack; }
	FVector GetMouth(int32 Head) const;
	/** Of a head, as seen from the middle of the robe. */
	float GetHeadYaw(int32 Head) const;
	/** How far the robe has to turn until this head looks at the player, in the direction in which it turns. */
	float GetTurnLeft(int32 Head) const;
	int32 FindFacing() const;
	void SingNote(int32 Index);
	void SpawnStar(float Yaw, float Seconds);
	/** The notes that are left, over the pipes. */
	void DrawTune(int32 First) const;
	void TakeBlow();
	void BreakSong();

	TArray<int32, TInlineAllocator<3>> Tune;
	float NextSong = 0.f;
	float TurnWay = 1.f;
	/** Notes sung, or rings sent out. */
	int32 Sung = 0;
	/** Heads that were struck in the right order. */
	int32 Right = 0;
	/** The head that was struck since the last step. */
	int32 Struck = INDEX_NONE;
	bool bSecondStar = false;
	bool bTornAway = false;
};
