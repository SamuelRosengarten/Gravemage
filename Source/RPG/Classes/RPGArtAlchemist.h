#pragma once

#include "Classes/RPGClassArt.h"
#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "RPGArtAlchemist.generated.h"

struct FRPGWorldStrike;

/**
 * Mixture. Every vial that breaks leaves a puddle of what was in it, whether the chain, the weapon or this key threw it. Two different
 * puddles that touch react at once, mostly as the blows of the forge do (RPGForge::GetReactions), and are used up by it. A tap throws the
 * vial in the hand, holding the key takes the next one.
 */
UCLASS(Transient)
class RPG_API URPGArtAlchemist : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual void Release(float Held) override;
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float WantsKey(const AActor& Prey) const override;

private:
	struct FPuddle
	{
		ERPGElement Element = ERPGElement::Nature;
		FVector Ground = FVector::ZeroVector;
		float Radius = 0.f;
		float Left = 0.f;
		float NextBite = 0.f;
		float NextShow = 0.f;
		/** Multiplies its bites. A puddle that swallowed a hole bites harder. */
		float Strength = 1.f;
	};

	/** Live water goes on for a while. */
	struct FCurrent
	{
		FVector Ground = FVector::ZeroVector;
		float Radius = 0.f;
		int32 Pulses = 0;
		float Next = 0.f;
	};

	void HandleStrike(const FRPGWorldStrike& Strike);
	void Pour(ERPGElement Element, const FVector& Ground, float Radius);
	/** What comes of two. Both are still there. */
	void React(const FPuddle& First, const FPuddle& Then);
	void Burst(const FVector& Ground, float Radius, ERPGElement Element, ERPGElement Second, float Strikes, float Knockback);
	void Say(FName Reaction, const TCHAR* OwnName, const TCHAR* OwnText);
	void Throw();
	ERPGElement GetVial(int32 Ahead) const;
	void TickPuddles(float DeltaTime);
	void TickCurrents(float DeltaTime);
	void Taste(float DeltaTime);

	TArray<FPuddle> Puddles;
	TArray<FCurrent> Currents;
	TSet<FName> Known;
	FDelegateHandle StrikeHandle;
	int32 InHand = 0;
	double PressedAt = -1.0;
	double RefusedAt = -1000.0;
	double SteamUntil = -1.0;
	FVector SteamAt = FVector::ZeroVector;
	float NextTaste = 0.f;
	/** What it does itself strikes the world as well, and must not leave more puddles. */
	bool bWorking = false;
};
