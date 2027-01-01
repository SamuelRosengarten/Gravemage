#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGWandArt.h"

/**
 * The forged parts of the HUD: the vessel of blood, the resource of each class, the seal of the sworn weapon and the bars of enemies.
 * Painted by Tools/UI/hud.py, which has the same numbers. Tools/UI/hud_mockup.py shows all of it without the engine.
 * Everything is in art pixels. Times are seconds and only matter for movement.
 */

/** The block in the top left corner. */
struct FRPGPlayerView
{
	ERPGResource Resource = ERPGResource::Mana;
	float Time = 0.f;

	/** Fractions of 1. Health is smoothed, HealthGoal is what it really is. Trail is what the last wounds took. */
	float Health = 1.f;
	float HealthGoal = 1.f;
	float HealthTrail = 1.f;
	float Shield = 0.f;
	float Pool = 1.f;
	/** What the attack in hand costs, when there is not enough for it. */
	float PoolNeeded = 0.f;
	float XP = 0.f;

	int32 HealthPoints = 0;
	int32 MaxHealthPoints = 0;
	int32 ShieldPoints = 0;
	int32 PoolPoints = 0;
	int32 Level = 1;
	int32 Gold = 0;

	/** 1 when it happens, then falling to 0. */
	float Hurt = 0.f;
	float Healed = 0.f;
	float LevelWon = 0.f;
	float Refused = 0.f;
	/** The resource was just paid from, or a fight just gave some. */
	float Spent = 0.f;
	float Gained = 0.f;
};

/** The first place of the toolbar. */
struct FRPGSwornView
{
	/** The weapon and its price, as in every other slot. */
	FRPGWandSlotView Slot;
	FRPGOathView Oath;
	/** Null without an oath, and while nothing implements IRPGOathSource. */
	const FRPGOathRow* Row = nullptr;
	float Time = 0.f;
	/** Smoothed, 0 to 3. */
	float Fervour = 0.f;
	/** Seconds since these things happened. */
	float SinceReady = 1000.f;
	float SinceStep = 1000.f;
	float SinceBroken = 1000.f;
	/** How visible the words are. */
	float Words = 0.f;
};

namespace RPGHudPaint
{
	/** Of health at which the vessel cracks and everything pulses. */
	constexpr float LowHealth = 0.35f;
	/** Of the sworn weapon, without the key plate. */
	constexpr int32 SealSize = 78;
	constexpr int32 PotionSize = 36;

	void DrawPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y);

	/** SealSize wide. The words of the oath stand to the left, as far as the edge of the screen allows. */
	void DrawSworn(FRPGArtPainter& Painter, const FRPGSwornView& View, int32 X, int32 Y);

	/** Middle is the middle of the bar, Y the top of its frame. Length is made a multiple of 16. */
	void DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Time);

	/** A sliver over the head of an enemy, centred. */
	void DrawFoe(FRPGArtPainter& Painter, int32 Middle, int32 Y, bool bElite, float Fraction, float Trail);
}
