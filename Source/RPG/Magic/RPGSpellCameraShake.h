#pragma once

#include "CoreMinimal.h"
#include "Camera/CameraShakeBase.h"
#include "RPGSpellCameraShake.generated.h"

/** Sharp noise that dies out quadratically, with a short zoom punch. Tuned for the far camera with a long lens. */
UCLASS()
class RPG_API URPGSpellShakePattern : public UCameraShakePattern
{
	GENERATED_BODY()

public:
	URPGSpellShakePattern(const FObjectInitializer& ObjectInitializer);

private:
	virtual void GetShakePatternInfoImpl(FCameraShakeInfo& OutInfo) const override;
	virtual void StartShakePatternImpl(const FCameraShakePatternStartParams& Params) override;
	virtual void UpdateShakePatternImpl(const FCameraShakePatternUpdateParams& Params, FCameraShakePatternUpdateResult& OutResult) override;
	virtual bool IsFinishedImpl() const override;
	virtual void StopShakePatternImpl(const FCameraShakePatternStopParams& Params) override;
	virtual void TeardownShakePatternImpl() override;

	FCameraShakeState ShakeState;
	float NoiseTime = 0.f;
};

/** Scale 1 is a strong hit, 0.2 a light tap. */
UCLASS()
class RPG_API URPGSpellCameraShake : public UCameraShakeBase
{
	GENERATED_BODY()

public:
	URPGSpellCameraShake(const FObjectInitializer& ObjectInitializer);
};
