#pragma once

#include "CoreMinimal.h"
#include "Enemies/RPGWandererCharacter.h"
#include "FX/RPGFXTypes.h"
#include "GameFramework/Actor.h"
#include "RPGLamplighter.generated.h"

class ARPGLamplighter;
class UPostProcessComponent;
class URPGVisualComponent;

enum class ERPGLampFlame : uint8
{
	/** Whoever stands next to it for a moment lights it. */
	Cold,
	/** Blue. His, and his dinner. */
	Gas,
	/** Warm. Lit by the player, and it burns him. */
	Fire
};

/** One of the three lamps that the Lamplighter puts up around himself. Blocks nobody. */
UCLASS(NotPlaceable)
class RPG_API ARPGLampPost : public AActor
{
	GENERATED_BODY()

public:
	ARPGLampPost();

	static ARPGLampPost* Plant(ARPGLamplighter& InKeeper, const FVector& Ground);

	void SetFlame(ERPGLampFlame NewFlame);
	ERPGLampFlame GetFlame() const { return Flame; }
	bool IsBurning() const { return Flame != ERPGLampFlame::Cold; }
	/** How much of the flame is left while he draws it out, from 0 to 1. Goes back to 1 by itself. */
	void Draw(float Left);
	FVector GetFlamePlace() const;
	/** Back into the ground after so many seconds. */
	void SinkIn(float Seconds);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void PlaceFlame();
	void DropFlame();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Body;
	/** Carries the light. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Wick;

	TWeakObjectPtr<ARPGLamplighter> Keeper;
	ERPGLampFlame Flame = ERPGLampFlame::Cold;
	FRPGFXHandle FlameSprite;
	FRPGFXHandle GlowSprite;
	/** What it lights up on the ground. Only of a warm one, because there it means something. */
	FRPGFXHandle PoolSprite;
	float Age = 0.f;
	float Warmth = 0.f;
	float FlameLeft = 1.f;
	float SinksAt = -1.f;
};

/**
 * A tall man whose head is in a street lamp, and who eats light. Three lamps of his stand around the fight. He draws the flame out of one
 * after the other, and for a while after every meal he is one with the dark: hardly to be hurt, gone, and then right beside the player.
 * When he swallows he shines: a blow in that moment, and it goes down the wrong way. And whoever lights a cold lamp again has a light that
 * burns him, and throws him out of the dark when he is near. After the third lamp he is too full, and it all comes out again.
 */
UCLASS()
class RPG_API ARPGLamplighter : public ARPGWandererCharacter
{
	GENERATED_BODY()

public:
	ARPGLamplighter();

	virtual ERPGWandererSign GetSign() const override;
	virtual float GetSecondsToStrike() const override;
	/** Nobody can aim at somebody who is not there. */
	virtual bool IsDown() const override { return bVanished; }

	/** By the player. */
	void OnLampLit(ARPGLampPost& Lamp);

	virtual void Tick(float DeltaSeconds) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

protected:
	virtual void OnFightStarted() override;
	virtual void OnFightEnded() override;
	virtual void OnKilled() override;
	virtual void TickStalk(float DeltaSeconds) override;
	virtual void TickWarning(float DeltaSeconds) override;
	virtual void PerformMove() override;
	virtual void TickMove(float DeltaSeconds) override;
	virtual void OnStruck(const FRPGDamageInfo& Info, float Applied) override;
	virtual void FilterDamage(const FRPGDamageInfo& Info, float& Amount) override;

private:
	enum EMove : int32 { Snuff, Pole, Eat, Fade, Belch };

	void PlantLamps();
	void RemoveLamps(float Seconds);
	int32 CountBurning() const;
	ARPGLampPost* FindMeal() const;
	void BeginSnuff(float Seconds);
	void BeginMeal(ARPGLampPost& Lamp);
	void Swallow();
	void Choke();
	void SetDark(bool bInDark);
	void Vanish();
	void Appear();
	/** Free ground next to the player. */
	bool FindPlaceBeside(FVector& OutPoint) const;
	/** His own fire, without a blow. */
	void Burn(float Share, FName SourceId);
	FVector GetBellyPlace() const;

	/** Takes the light out of the picture as he eats it. */
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<UPostProcessComponent> Gloom;

	TArray<TWeakObjectPtr<ARPGLampPost>> Lamps;
	TWeakObjectPtr<ARPGLampPost> Meal;
	FVector Beside = FVector::ZeroVector;
	float NextMeal = 0.f;
	float HungrySince = -1.f;
	float NextBurn = 0.f;
	float NextWisp = 0.f;
	int32 DarkStrikes = 0;
	bool bDark = false;
	bool bVanished = false;
	bool bSeen = false;
	bool bChokes = false;
};
