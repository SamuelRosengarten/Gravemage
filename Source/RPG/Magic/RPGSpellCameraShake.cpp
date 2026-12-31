#include "Magic/RPGSpellCameraShake.h"

namespace RPGSpellShake
{
	constexpr float Duration = 0.45f;
	constexpr float Frequency = 22.f;
	constexpr float OffsetCm = 34.f;
	constexpr float RollDegrees = 1.1f;
	constexpr float ZoomPunchDegrees = 1.4f;

	float Noise(float Time, float Channel)
	{
		return FMath::PerlinNoise1D(Time * Frequency + Channel * 37.7f);
	}
}

URPGSpellShakePattern::URPGSpellShakePattern(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
}

void URPGSpellShakePattern::GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const
{
	OutInfo.Duration = FCameraShakeDuration(RPGSpellShake::Duration);
	OutInfo.BlendIn = 0.f;
	// The whole shake is a blend out, so the state hands back a weight falling from 1 to 0.
	OutInfo.BlendOut = RPGSpellShake::Duration;
}

void URPGSpellShakePattern::StartShakePatternImpl(const FCameraShakePatternStartParams& Params)
{
	ShakeState.Start(this, Params);
	NoiseTime = FMath::FRandRange(0.f, 100.f);
}

void URPGSpellShakePattern::UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult)
{
	const float Weight = ShakeState.Update(Params.DeltaTime);
	NoiseTime += Params.DeltaTime;

	const float Strength = Weight * Weight;
	OutResult.Location = FVector(
		0.f,
		RPGSpellShake::Noise(NoiseTime, 1.f) * RPGSpellShake::OffsetCm * Strength,
		RPGSpellShake::Noise(NoiseTime, 2.f) * RPGSpellShake::OffsetCm * Strength);
	OutResult.Rotation = FRotator(0.f, 0.f, RPGSpellShake::Noise(NoiseTime, 3.f) * RPGSpellShake::RollDegrees * Strength);
	OutResult.FOV = -RPGSpellShake::ZoomPunchDegrees * Strength * Strength;
}

bool URPGSpellShakePattern::IsFinishedImpl() const
{
	return !ShakeState.IsPlaying();
}

void URPGSpellShakePattern::StopShakePatternImpl(const FCameraShakePatternStopParams& Params)
{
	ShakeState.Stop(Params.bImmediately);
}

void URPGSpellShakePattern::TeardownShakePatternImpl()
{
	ShakeState = FCameraShakeState();
}

URPGSpellCameraShake::URPGSpellCameraShake(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<URPGSpellShakePattern>(TEXT("RootShakePattern")))
{
}
