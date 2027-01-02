#pragma once

#include "CoreMinimal.h"
#include "Core/RPGDataRows.h"
#include "FX/RPGFXBlow.h"
#include "RPGCombo.generated.h"

struct FRPGSpellCast;

/** One blow of a chain. Lengths are in cm and seconds are before attack speed. 0 in Reach, Radius and Speed keeps what the strike's own row says. */
USTRUCT(BlueprintType)
struct RPG_API FRPGBlowRow
{
	GENERATED_BODY()

	/** For the log. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") FName Name;
	/** The clip of the hero. Attack, or Cast for wands, plays while the model does not have it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") FName Action = TEXT("Swing1");
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") ERPGSpellShape Shape = ERPGSpellShape::Swing;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") ERPGBlowKind Kind = ERPGBlowKind::Cut;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") ERPGBlowWeight Weight = ERPGBlowWeight::Medium;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") ERPGBlowDeath Death = ERPGBlowDeath::None;
	/** Until the next blow may begin, WindUp included. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Time = 0.5f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float WindUp = 0.1f;
	/** What it costs. Everybody has 100, see RPGStaminaTuning. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Stamina = 15.f;
	/** Of one hit, in parts of the strike's own damage in Spells.json. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Damage = 1.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") int32 Hits = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float HitInterval = 0.08f;
	/** How far it strikes: the blade, the way of a lunge, or the distance to where a slam lands. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Reach = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Arc = 120.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Radius = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Speed = 0.f;
	/** Above 400 it throws the small ones off their feet. Enemies divide it by the square of their size, and bosses do not care. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Knockback = 300.f;
	/** Longest step into the blow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Step = 110.f;
	/** Always a critical hit, which is what breaks an attack that is being wound up. Damage has to be lower for it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") bool bCritical = false;
	/** Lunges only: ends behind the back of whoever is meant. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") bool bThrough = false;
	/** Slams only: the ground splits this far ahead, and hurts whoever stands there by this part of the blow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Split = 0.f;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float SplitDamage = 0.f;
	/** Throws whoever strikes it back by so many cm, as Recoil does in Spells.json: a roll from 180 on. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Blow") float Recoil = 0.f;
};

/** Content/Data/Combos.json: what the left button does with one family of weapons. Checked by Tools/Data/check_combos.py. */
USTRUCT(BlueprintType)
struct RPG_API FRPGComboRow
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo") ERPGWeaponFamily Family = ERPGWeaponFamily::Wand;
	/** In order. The last one is the finisher, and then it begins again. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo") TArray<FRPGBlowRow> Blows;
	/** Right after a dash. The chain goes on with its second blow. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Combo") FRPGBlowRow DashStrike;
};

namespace RPGCombo
{
	/** Reads the file. Called when a player appears, never in a fight. */
	void Load();
	/** Null for families without a chain. Their strike is always the same. */
	const FRPGComboRow* Find(ERPGWeaponFamily Family);

	/** The strike as this blow does it: the row that everything after it works with, oaths too. */
	FRPGSpellRow MakeRow(const FRPGSpellRow& Strike, const FRPGBlowRow& Blow);
	/** How often the same attack has been merged into this one. 1 for ordinary ones. */
	int32 CountCopies(const FRPGSpellRow& Row);
	/** Row.Recoil with what the copies add, in cm. */
	float GetRecoil(const FRPGSpellRow& Row);

	/** Kind, weight and the rest that a row cannot say. */
	void Dress(FRPGSpellCast& Spell, const FRPGBlowRow& Blow);
	/** The same for every attack that is not part of a chain, guessed from its row. */
	void Dress(FRPGSpellCast& Spell);
}
