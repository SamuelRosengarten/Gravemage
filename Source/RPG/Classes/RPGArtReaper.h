#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "RPGArtReaper.generated.h"

/**
 * Harvest. The blows of the chain mark whom they hit, up to three times. While the key is held, life is paid for harder blows, and whoever
 * owes is hurt more. A tap reaps every mark at once and gives back a part of what was paid, never more than that. Whatever an enemy takes
 * in the meantime cannot be won back.
 */
UCLASS(Transient)
class RPG_API URPGArtReaper : public URPGClassArt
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
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float WantsKey(const AActor& Prey) const override;

private:
	struct FMark
	{
		TWeakObjectPtr<AActor> On;
		int32 Count = 0;
		double Until = 0.0;
		FRPGFXHandle Sign;
	};

	void AddMark(AActor& Victim, int32 Count);
	void Unmark(int32 Index);
	void ShowMark(FMark& Each) const;
	bool PayLife();
	bool Reap();
	void SetPaid(int32 Count);
	void Forget();
	bool IsRipe(const FMark& Each) const;

	TArray<FMark> Marks;
	/** Life that was paid and can still be won back. */
	float Debt = 0.f;
	int32 Paid = 0;
	double PaidUntil = 0.0;
	double HeldSince = -1.0;
	double NextPay = 0.0;
	double RefusedAt = -1000.0;
	bool bPaying = false;
};
