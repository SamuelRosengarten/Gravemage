#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "RPGWandererCharacter.generated.h"

/** What the body of a Wanderer tells the player about its trick. Gold always means the same: strike now. */
enum class ERPGWandererSign : uint8
{
	None,
	/** Something begins that can be turned around. Not yet. */
	Wait,
	Strike
};

/**
 * A mini boss of the open land. Each has a class of its own, because each is a small game of its own: one trick that can be turned
 * against it, and a few plain attacks around that. This is what they share: moves with a wind-up, the golden sign, being dazed,
 * quarrels among themselves, and a bow for whoever helped.
 *
 * All attacks are hazards, so that they warn, strike and are dodged like those of the bosses.
 */
UCLASS(Abstract)
class RPG_API ARPGWandererCharacter : public ARPGEnemyCharacter
{
	GENERATED_BODY()

public:
	/** The class for a row of Enemies.json: a Wanderer, or somebody who belongs to one. Null for everybody else. */
	static UClass* FindClass(FName EnemyId);

	virtual FString GetTitle() const override { return Row.DisplayName; }

	virtual ERPGWandererSign GetSign() const { return ERPGWandererSign::None; }
	/** While the sign says wait: how long still. */
	virtual float GetSecondsToStrike() const { return 0.f; }
	/** Lies on the ground and cannot be hurt, but it is not over yet. */
	virtual bool IsDown() const { return false; }
	virtual bool IsRunningAway() const { return false; }

	// Quarrels

	/** Not for couples, who have each other, and not for somebody with a pack. */
	static bool CanQuarrel(FName EnemyId);
	/** From now on it fights this one, and the player only when they stand in between. */
	void StartQuarrel(ARPGWandererCharacter& InRival);
	bool IsQuarrelling() const { return bQuarrels; }
	/** Share of its health that the player has taken since the quarrel began. */
	float GetPlayerShare() const { return PlayerWounds / FMath::Max(1.f, Row.MaxHealth); }
	/** The quarrel is over. It bows to the player and goes, or turns on them. */
	void EndQuarrel(bool bBows);

	/** How far the ground reaches from a point in a straight line, up to Most, for a body of this radius. Walls do not count. */
	static float MeasureGround(const UObject* WorldContext, const FVector& From, const FVector& Direction, float Most, float Radius);

	/** For test scripts: the next golden sign is answered with a light blow of the player. */
	void AnswerNextSign() { bAnswers = true; }

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	/** Free to move: walk, or begin something. */
	virtual void TickStalk(float DeltaSeconds) {}
	/** While a move is announced. Call Super to turn towards the aim. */
	virtual void TickWarning(float DeltaSeconds);
	/** The announcement is over. Ends with EndMove, or goes on in TickMove. */
	virtual void PerformMove() { EndMove(0.5f, 1.f); }
	virtual void TickMove(float DeltaSeconds) { EndMove(0.5f, 1.f); }
	/** A real blow of the player, not the burning that follows it. Never in a quarrel. Nothing may die in here. */
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) {}
	/** Asked before every wound. */
	virtual void FilterDamage(const FRPGDamageInfo& Info, float& Amount);

	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual void RecoverHealth() override;
	virtual float GetDeathSeconds() const override { return 1.5f; }
	/** They die where they stand, and are not torn apart: everyone has an end of its own. */
	virtual void TickCorpse(float DeltaSeconds) override;
	virtual bool ShouldKeepFighting() const override;
	virtual void TickFight(float DeltaSeconds) override;
	/** Nobody pushes them around. Only their own trick does. */
	virtual void ReactToHit(const FRPGDamageInfo& Info, float Applied) override;

	/** Seconds of warning. Clip is played so that its blow lands at the end of them. */
	void BeginMove(int32 InMove, const TCHAR* Clip, float Seconds);
	/** Stands for a moment, and begins nothing for a while after that. */
	void EndMove(float RecoverSeconds, float PauseSeconds);
	/** Share of the wind-up that is over. */
	float GetWindupShare() const { return FMath::Clamp(StateTime / FMath::Max(0.05f, WindupSeconds), 0.f, 1.f); }
	bool IsWindingUp(int32 InMove) const { return State == ERPGEnemyState::Windup && Move == InMove; }
	/** Helpless, open to blows and seeing stars. */
	void Daze(float Seconds);

	void WalkTo(const FVector& Goal, float SpeedFraction);
	/** Free ground on a floor, in a straight line from here. Turns from Angle until it finds some. */
	bool FindRoom(float Angle, float Distance, FVector& OutPoint) const;
	/** Light of the sign. Strength goes from 0 to 1, and only 1 is the moment to strike. Call it every frame. */
	void Shine(const FVector& Where, float Strength);
	/** Something golden happened: the answer was right. */
	void Celebrate(const FVector& Where, float Radius) const;
	void TrackEffect(AActor* Effect);
	void ClearEffects();
	FVector GetHeadPlace() const;
	float GetGroundAhead(const FVector& Direction, float Most) const { return MeasureGround(this, GetGroundLocation(), Direction, Most, GetBodyRadius()); }
	/** A test script has asked for an answer to the next golden sign. */
	bool WantsAnswer() const { return bAnswers; }

	static constexpr int32 NoMove = -1;
	int32 Move = NoMove;
	float WindupSeconds = 1.f;
	/** Off for those whose blows are drawn on the ground: there the sound follows the drawing. */
	bool bCallsOut = true;
	/** Until this share of the wind-up it still aims. */
	float AimShare = 0.5f;

private:
	void TickQuarrel(float DeltaSeconds);
	/** Its own sound for this moment, such as Windup. */
	void CallOut(const TCHAR* Moment) const;
	/** Bows and other quiet moves have no clip of a blow. */
	bool bBlow = false;
	void StrikeRival();
	void TickFarewell();

	TArray<TWeakObjectPtr<AActor>> Effects;
	float RecoverSeconds = 0.5f;
	float NextRing = 0.f;
	float NextStars = 0.f;

	TWeakObjectPtr<ARPGWandererCharacter> Rival;
	bool bQuarrels = false;
	bool bBowing = false;
	float PlayerWounds = 0.f;
	bool bAnswers = false;
};
