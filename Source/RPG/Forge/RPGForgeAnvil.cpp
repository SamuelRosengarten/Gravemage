#include "Forge/RPGForgeAnvil.h"

namespace RPGForgeAnvilTuning
{
	constexpr float HeatPerSecond = 0.42f;
	constexpr float CoolPerSecond = 0.16f;
	constexpr float HottestPossible = 1.1f;
	/** Cold iron does not take a blow. */
	constexpr float Warm = 0.3f;
	/** How far from the right heat it is worth nothing. */
	constexpr float HeatMercy = 0.35f;
	/** Of each round of the ring, for the three blows. */
	constexpr float Rounds[] = { 1.3f, 1.1f, 0.9f };
	/** How far the ring may be away from its goal. */
	constexpr float RingMercy = 0.32f;
	/** Nobody is blamed for a hair. */
	constexpr float Perfect = 0.05f;
	constexpr float HeatShare = 0.3f;
	constexpr float BlowPause = 0.28f;
}

void FRPGForgeAnvil::Begin()
{
	*this = FRPGForgeAnvil();
	Step = EStep::Heat;
}

void FRPGForgeAnvil::Score(float Value)
{
	LastScore = FMath::Clamp(Value, 0.f, 1.f);
	SinceScore = 0.f;
}

void FRPGForgeAnvil::Tick(float DeltaTime, bool bHeld)
{
	using namespace RPGForgeAnvilTuning;
	const float Seconds = FMath::Clamp(DeltaTime, 0.f, 0.1f);
	SinceScore += Seconds;
	if (Step == EStep::Heat)
	{
		Heat = FMath::Clamp(Heat + (bHeld ? HeatPerSecond : -CoolPerSecond) * Seconds, 0.f, HottestPossible);
	}
	else if (Step == EStep::Strike)
	{
		Clock += Seconds;
	}
}

bool FRPGForgeAnvil::TakeOut()
{
	using namespace RPGForgeAnvilTuning;
	if (Step != EStep::Heat || Heat < Warm)
	{
		return false;
	}
	const float Off = FMath::Max3(0.f, LeastHeat - Heat, Heat - MostHeat);
	HeatScore = FMath::Clamp(1.f - Off / HeatMercy, 0.f, 1.f);
	Score(HeatScore);
	Step = EStep::Strike;
	Clock = 0.f;
	return true;
}

float FRPGForgeAnvil::GetRing() const
{
	const float Round = RPGForgeAnvilTuning::Rounds[FMath::Clamp(Scores.Num(), 0, Strikes - 1)];
	return 1.f - FMath::Frac(Clock / Round);
}

bool FRPGForgeAnvil::Hit()
{
	using namespace RPGForgeAnvilTuning;
	if (Step != EStep::Strike || (Scores.Num() > 0 && SinceScore < BlowPause))
	{
		return false;
	}
	const float Off = FMath::Max(0.f, FMath::Abs(GetRing() - GetRingGoal()) - Perfect);
	Score(1.f - Off / RingMercy);
	Scores.Add(LastScore);
	Clock = 0.f;
	if (Scores.Num() >= Strikes)
	{
		Step = EStep::Quench;
	}
	return true;
}

void FRPGForgeAnvil::TakeOutWell()
{
	Heat = (LeastHeat + MostHeat) * 0.5f;
	TakeOut();
}

void FRPGForgeAnvil::HitWell()
{
	if (Step == EStep::Strike)
	{
		Clock = RPGForgeAnvilTuning::Rounds[FMath::Clamp(Scores.Num(), 0, Strikes - 1)] * (1.f - GetRingGoal());
		SinceScore = 100.f;
		Hit();
	}
}

float FRPGForgeAnvil::GetSkill() const
{
	using namespace RPGForgeAnvilTuning;
	float Sum = 0.f;
	for (const float Value : Scores)
	{
		Sum += Value;
	}
	return FMath::Clamp(HeatShare * HeatScore + (1.f - HeatShare) * Sum / Strikes, 0.f, 1.f);
}
