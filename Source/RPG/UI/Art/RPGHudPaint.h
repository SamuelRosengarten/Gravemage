#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "UI/Art/RPGArtPainter.h"


/**
 * The forged parts of the HUD: the block of the player at the top left, the bars of bosses and enemies, and what stands behind words.
 * The frames are sculpted by Tools/UI/hud_forge.py, what moves in them is painted by Tools/UI/hud.py. Places are in Tools/UI/hud_layout.py
 * and, with the same numbers, at the top of RPGHudPaint.cpp. Tools/UI/hud_mockup.py shows all of it without the engine.
 * Everything is in art pixels. Times are seconds and only matter for movement.
 */

/** Everything about the player, in one block. */
struct FRPGPlayerView
{
	static constexpr int32 FlaskCount = 2;

	/** Also decides whose head and metal the frame has. */
	ERPGResource Resource = ERPGResource::Mana;
	float Time = 0.f;

	/** Fractions of 1. Health is smoothed, HealthGoal is what it really is. Trail is what the last wounds took. */
	float Health = 1.f;
	float HealthGoal = 1.f;
	float HealthTrail = 1.f;
	float Shield = 0.f;
	float Pool = 1.f;
	float XP = 0.f;

	int32 HealthPoints = 0;
	int32 MaxHealthPoints = 0;
	int32 ShieldPoints = 0;
	int32 PoolPoints = 0;
	int32 Level = 1;
	int32 Gold = 0;

	/** The weapon's own attack. Price is a share of the whole pool and 0 when it costs nothing of it. */
	bool bHasAttack = false;
	float Price = 0.f;
	/** Not enough for it: refused, or a plain blow. */
	bool bWeak = false;
	/** From 0 just after the attack to 1. */
	float Ready = 1.f;
	float SinceReady = 1000.f;
	FString AttackKey;

	/** For health first, then for the resource. */
	int32 Flasks[FlaskCount] = { 0, 0 };
	FString FlaskKeys[FlaskCount];
	/** 1 just after drinking, 0 when the next one may be drunk. */
	float Drunk = 0.f;

	/** 1 when it happens, then falling to 0. */
	float Hurt = 0.f;
	float Healed = 0.f;
	float LevelWon = 0.f;
	float Refused = 0.f;
	/** The resource was just paid from, or a fight just gave some. */
	float Spent = 0.f;
	float Gained = 0.f;
	float SinceHurt = 1000.f;

};

namespace RPGHudPaint
{
	/** Of health at which the vessel cracks and everything pulses. */
	constexpr float LowHealth = 0.35f;

	/** 300 by 110. */
	void DrawPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y);

	/** Middle is the middle of the bar, Y the top of its frame. The skull reaches 23 higher. Length goes up to 288. */
	void DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Time);

	/** A sliver over the head of an enemy, centred. */
	void DrawFoe(FRPGArtPainter& Painter, int32 Middle, int32 Y, bool bElite, float Fraction, float Trail);

	/** A stroke of soot behind a line of letters, 26 high. Its ends fade over about 40. */
	void DrawSmear(FRPGArtPainter& Painter, int32 Middle, int32 Y, int32 Width);

	/** A strap with an iron tongue at its right end, 20 high, for something that was picked up. */
	void DrawStrap(FRPGArtPainter& Painter, int32 Right, int32 Y, int32 Width, const FLinearColor& Color);
}
