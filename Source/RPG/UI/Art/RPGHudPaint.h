#pragma once

#include "CoreMinimal.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGTypes.h"
#include "UI/Art/RPGArtPainter.h"


/**
 * The forged parts of the HUD: the block of the player at the top left, the bars of bosses and enemies, and what stands behind words.
 * The frames are carved by scene_hud and scene_boss of Tools/UI/altar.py, what moves in them is painted by Tools/UI/hud.py. Places are at
 * the top of both, with the same numbers in RPGHudPaint.cpp. Tools/UI/mock_altar.py shows all of it without the engine. Without the carved
 * sheets the older frames of Tools/UI/hud_forge.py are used, one for each class.
 * Everything is in units. Times are seconds and only matter for movement.
 */

/** Everything about the player, in one block. */
struct FRPGPlayerView
{
	static constexpr int32 FlaskCount = 2;

	struct FFlask
	{
		int32 Sips = 0;
		/** None means that there is no such flask. */
		int32 Most = 0;
		/** From 0 to 1 while the player drinks from it. */
		float Drinking = 0.f;
		/** 1 when it was asked for and empty, then falling to 0. */
		float Refused = 0.f;
		FString Key;
	};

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

	/** The weapon's own attack. Price is a share of the whole pool and 0 when it costs nothing of it. */
	bool bHasAttack = false;
	float Price = 0.f;
	/** Not enough for it: refused, or a plain blow. */
	bool bWeak = false;
	/** From 0 just after the attack to 1. */
	float Ready = 1.f;
	float SinceReady = 1000.f;
	FString AttackKey;

	/** What the seal shows: the class, and the charge of its art. */
	FName ClassId;
	FRPGArtView Art;
	FLinearColor ArtColor = FLinearColor::White;
	FString ArtKey;
	/** 1 when the art was asked for and not ready, then falling to 0. */
	float ArtRefused = 0.f;

	/** The green bar. Trail is what the last effort took. */
	float Stamina = 1.f;
	float StaminaTrail = 1.f;
	float StaminaRefused = 0.f;
	/** Used up: nothing goes until some of it has come back. */
	bool bExhausted = false;
	/** How far the player's own posture is worn down, from 0 to 1. */
	float Strain = 0.f;

	/** For health first, then for what the class pays with. */
	FFlask Flasks[FlaskCount];

	/** What the dead have left. */
	int32 Blood = 0;
	float BloodGained = 0.f;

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

	/** 264 by 92. */
	void DrawPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y);

	/** Middle is the middle of the bar, Y the top of its frame. Its face reaches 20 higher. Length goes up to 288. Face is the visual of the boss, see RPGAltar::Medal. */
	void DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Strain, float Time, FName Face = NAME_None);

	/** A sliver over the head of an enemy, centred. Strain is a thin line under it that grows from the middle until its balance breaks. */
	void DrawFoe(FRPGArtPainter& Painter, int32 Middle, int32 Y, bool bElite, float Fraction, float Trail, float Strain, float Time);

	/** A stroke of soot behind a line of letters, 26 high. Its ends fade over about 40. */
	void DrawSmear(FRPGArtPainter& Painter, int32 Middle, int32 Y, int32 Width);
}
