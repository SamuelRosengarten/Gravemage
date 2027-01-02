#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtSummoner.generated.h"

class ARPGServant;

/**
 * Raise. Whoever dies leaves a corpse that can be used for a while. A tap raises the one at the cursor, or the nearest, and on a servant it
 * lets that one burst. Held, it sends all servants at whoever is aimed at, or to the cursor. They draw enemies, and never more than six
 * of them stand at once.
 */
UCLASS(Transient)
class RPG_API URPGArtSummoner : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual void Release(float Held) override;
	virtual void OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnKill(const FRPGEnemyKilledEvent& Event) override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float WantsKey(const AActor& Prey) const override;

private:
	struct FCorpse
	{
		FName EnemyId;
		/** On the ground. Follows the body as long as it is thrown around. */
		FVector Ground = FVector::ZeroVector;
		float Yaw = 0.f;
		double Until = 0.0;
		TWeakObjectPtr<AActor> Body;
		FRPGFXHandle Sign;
	};

	void Tap();
	void Send();
	bool RaiseCorpse(int32 Index);
	/** The one at the cursor, or the nearest to the player. INDEX_NONE for none. */
	int32 FindCorpse() const;
	void TakeCorpse(int32 Index, bool bHideBody);
	void Burst(const FVector& Place, float Share);
	void Dismiss();
	int32 GetMost() const;
	TArray<ARPGServant*> ListServants() const;

	TArray<FCorpse> Corpses;
	/** Those that stand, and those that have just fallen. */
	TArray<TWeakObjectPtr<ARPGServant>> Servants;
	double PressedAt = -1.0;
	double RefusedAt = -1000.0;
	bool bSent = false;
};
