#pragma once

#include "CoreMinimal.h"
#include "Core/RPGEventSubsystem.h"
#include "UI/Art/RPGArtPainter.h"

/**
 * What the HUD says about the open world: the events of the night, the signs of watchfires and seals, and the names of places. In the same
 * hand as RPGHudPaint.h: sculpted by Tools/UI/hud_forge.py, painted by Tools/UI/hud.py, shown without the engine by Tools/UI/hud_mockup.py.
 * Everything is in art pixels. Middle is the middle of a card, Y its upper edge, Age the seconds since it appeared. Every card fades by itself.
 */

/** Something the player did that the whole land notices. */
enum class ERPGSign : uint8
{
	None,
	/** A watchfire burns for the first time. */
	Fire,
	Rest,
	/** One of the seals on the door of the castle breaks. */
	Seal
};

struct FRPGSignView
{
	ERPGSign Kind = ERPGSign::None;
	FString Title;
	FString Line;
	/** Of the castle. The last of the broken ones breaks now. */
	int32 Seals = 0;
	int32 BrokenSeals = 0;
};

/** The small clock at the upper edge. */
struct FRPGNightClockView
{
	FRPGNightEventView Event;
	float Time = 0.f;
	/** How far it has come down, 0 to 1. */
	float Shown = 0.f;
	/** Seconds since the count went up. */
	float SinceCount = 1000.f;
};

namespace RPGNightPaint
{
	constexpr float MomentLife = 3.4f;
	constexpr float EndLife = 4.6f;
	constexpr float SmallSignLife = 3.4f;
	constexpr float SealLife = 5.5f;
	constexpr int32 MomentHeight = 132;

	/** An event begins: the bell tolls over its name. */
	void DrawMoment(FRPGArtPainter& Painter, const FRPGNightEventView& Event, int32 Middle, int32 Y, float Age);
	/** It ends, won or lost. Words may be empty. */
	void DrawEnd(FRPGArtPainter& Painter, const FRPGNightEventView& Event, bool bWon, const FString& Words, int32 Middle, int32 Y, float Age);
	/** Hangs from the upper edge of the screen. Returns where it ends. */
	int32 DrawClock(FRPGArtPainter& Painter, const FRPGNightClockView& View, int32 Middle);
	/** At the edge of the screen. Way is where the thorn points, in the directions of the screen. */
	void DrawPointer(FRPGArtPainter& Painter, const FLinearColor& Color, const FVector2f& At, const FVector2f& Way, int32 Meters, float Time);

	float GetLife(ERPGSign Kind);
	int32 GetHeight(ERPGSign Kind);
	void DrawSign(FRPGArtPainter& Painter, const FRPGSignView& Sign, int32 Middle, int32 Y, float Age, float Time);

	/** A name in large letters over two branches of thorns, 48 high. Uses the opacity of the painter. */
	void DrawName(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, const FLinearColor& Color);
}
