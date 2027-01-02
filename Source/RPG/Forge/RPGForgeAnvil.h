#pragma once

#include "CoreMinimal.h"

/**
 * The work at the anvil after everything has been decided: heat, three blows in time, and the quench. Only time and skill, no weapon: what comes of
 * it is GetSkill, from 0 to 1, which is worth 5% at most. Nothing can go wrong, only less well. Times are in seconds of real time.
 */
class FRPGForgeAnvil
{
public:
	enum class EStep : uint8
	{
		/** Not at work. */
		Idle,
		/** Held in the coals: the longer, the hotter. Let go when it glows. */
		Heat,
		/** A ring closes around the place that is struck. Strike when it is there. */
		Strike,
		/** Water, blood or oil. */
		Quench
	};

	static constexpr int32 Strikes = 3;
	/** The right heat is between these. */
	static constexpr float LeastHeat = 0.70f;
	static constexpr float MostHeat = 0.90f;

	void Begin();
	void Stop() { Step = EStep::Idle; }
	/** bHeld: the button is down. */
	void Tick(float DeltaTime, bool bHeld);
	/** Out of the coals. Nothing happens while it is hardly warm. */
	bool TakeOut();
	/** False while no blow can fall. */
	bool Hit();
	/** For scripts: as well as it can be done. */
	void TakeOutWell();
	void HitWell();

	EStep GetStep() const { return Step; }
	float GetHeat() const { return Heat; }
	/** The blow that comes next, from 0. */
	int32 GetBlow() const { return Scores.Num(); }
	/** How large the ring is: 1 when it begins, 0 when it has closed. It should be struck at GetRingGoal. */
	float GetRing() const;
	static constexpr float GetRingGoal() { return 0.25f; }
	/** Of the last blow or the heat, for the word on the screen: 0 to 1. */
	float GetLastScore() const { return LastScore; }
	/** Seconds since that. */
	float GetSinceScore() const { return SinceScore; }
	float GetSkill() const;

private:
	void Score(float Value);

	EStep Step = EStep::Idle;
	float Heat = 0.f;
	float HeatScore = 0.f;
	TArray<float> Scores;
	float Clock = 0.f;
	float LastScore = 0.f;
	float SinceScore = 100.f;
};
