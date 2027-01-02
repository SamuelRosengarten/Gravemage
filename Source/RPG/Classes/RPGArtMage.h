#pragma once

#include "Classes/RPGClassArt.h"
#include "Classes/RPGSigils.h"
#include "CoreMinimal.h"
#include "FX/RPGFXTypes.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGArtMage.generated.h"

/**
 * Sigils. Each attack that hits leaves a sigil of its element in the hand, three at most, the oldest goes first. They fade, and a wound takes
 * the oldest. The art looses all of them as one spell that depends on which they are, never on their order: RPGSigils. It has to be raised
 * first, and a roll drops it.
 *
 * Paths: MagePlanted lays the spell into the ground, where it waits for somebody or for the next press. MageWeaver keeps the last sigil and
 * looses weak spells all the time. MageInk writes what is missing with the caster's own blood.
 */
UCLASS()
class RPG_API URPGArtMage : public URPGClassArt
{
	GENERATED_BODY()

public:
	virtual void Begin() override;
	virtual void End() override;
	virtual void BeginPath(FName PathId) override;
	virtual void Tick(float DeltaTime) override;
	virtual bool Press() override;
	virtual bool GoesOn() const override;
	virtual void OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) override;
	virtual void OnRoll() override;
	virtual void OnRest() override;
	virtual void Describe(FRPGArtView& View) const override;
	virtual float GetBotHold(const FRPGArtMoment& Moment) const override;

private:
	struct FSigil
	{
		ERPGElement Element = ERPGElement::Arcane;
		double Born = 0.0;
		FRPGFXHandle Light;
	};

	/** A spell in the ground. */
	struct FPlanted
	{
		FName Spell;
		FVector Ground = FVector::ZeroVector;
		float Scale = 1.f;
		double ArmedAt = 0.0;
		double EndsAt = 0.0;
		double NextSign = 0.0;
	};

	void AddSigil(ERPGElement Element);
	void DropSigil(int32 Index);
	void Clear();
	/** Hangs the lights around the body anew. */
	void ShowSigils();
	TArray<ERPGElement> ListElements() const;
	/** What would be loosed now, with the sigils that ink would add. */
	const FRPGSigilRow* FindSpell() const;
	bool PayInk();
	void Loose();
	void EndRaise();
	void Plant(const FRPGSigilRow& Spell, float Scale);
	void TickPlanted();
	void SetOff(int32 Index);
	/** The spell itself. Origin is where it leaves from, Target where it is meant to happen, on the ground. */
	void SendOut(const FRPGSigilRow& Spell, const FVector& Origin, const FVector& Direction, const FVector& Target, AActor* First, bool bFromHand, float Scale);
	void Follow(const FRPGSigilRow& Spell, const FVector& Target, const FVector& Direction, float Scale);
	static FRPGSpellCast MakeSpell(const URPGClassArt& Art, const FRPGSigilRow& Spell, float Scale);

	TArray<FSigil> Sigils;
	TArray<FPlanted> Planted;
	/** When the last attack of each element left its sigil, so that one attack leaves one. */
	TMap<ERPGElement, double> Left;
	double NextStrike = 0.0;
	/** Negative while nothing is raised. */
	double LoosesAt = -1.0;
};
