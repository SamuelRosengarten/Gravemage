#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtGuardian.generated.h"

/**
 * Riposte. The shield is thrust forward at the moment of the blow. Whatever lands in that short window from the front is caught: it does
 * nothing, and it comes back at once. Each catch is a debt, and every answer grows with the debts. The last one is paid to everybody around.
 * It costs breath, and whoever thrusts too early stands open. Debts lapse after a while, and each wound takes one.
 *
 * Paths: GuardianLedger does not answer. It writes the debts down until the key is held, and then collects all of them in one slam.
 * GuardianMirror sees less far into the blow, but sends it on through everybody behind the attacker, and is ready again at once.
 * GuardianHallow catches from all sides and for longer, and answers with holy ground instead of harm.
 */
UCLASS()
class RPG_API URPGArtGuardian : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual void Release(float Held) override;
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) override;
	virtual void OnRoll() override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float GetBotHold(const FRPGArtMoment& Moment) const override;

private:
	int32 GetMost() const;
	float GetWindow() const;
	void EndStance();
	void Catch(const FRPGDamageInfo& Info, const FVector& Way);
	/** In the next frame, because the attacker is still in the middle of its blow. */
	void Answer(AActor* Attacker, const FVector& Way, int32 Worth);
	void PayAll();
	void Hallow(int32 Worth);
	void BeginCollecting();
	void Collect();
	void Forget();

	int32 Debts = 0;
	double DebtsEnd = -1000.0;
	double LastCatch = -1000.0;
	/** Negative while the shield is down. */
	double ThrustAt = -1.0;
	/** Blows that come together are caught together, for as long as the window is open. */
	double WindowEnds = -1.0;
	double StanceEnds = -1.0;
	bool bCaught = false;
	bool bKey = false;
	double CollectsAt = -1.0;
	FRPGFXHandle Arc;
};
