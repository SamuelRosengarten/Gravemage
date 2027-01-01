#include "UI/Art/RPGHudPaint.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"

namespace RPGHudPaintPrivate
{
	// Places in the player's block, as in Tools/UI/hud_layout.py.
	constexpr FRPGArtRect HealthCell = { 84, 14, 184, 18 };
	constexpr FRPGArtRect ResourceCell = { 88, 43, 126, 14 };
	/** The art of a resource is larger than its cell. */
	constexpr int32 PartX = 74;
	constexpr int32 PartY = 32;
	constexpr int32 CrestX = 44;
	constexpr int32 CrestY = 46;
	/** Outer edge of the channel of experience, in a picture of RingSize. */
	constexpr float ChannelRadius = 36.8f;
	constexpr int32 RingSize = 80;
	constexpr int32 LevelX = 44;
	constexpr int32 LevelY = 91;
	constexpr int32 StoneX = 229;
	constexpr int32 StoneY = 50;
	constexpr float StoneRadius = 6.6f;
	constexpr int32 StoneKeyX = 246;
	constexpr int32 StoneKeyY = 43;
	constexpr int32 FlaskX[FRPGPlayerView::FlaskCount] = { 90, 140 };
	constexpr int32 FlaskY = 61;
	/** The belly of a flask in its picture. */
	constexpr float FlaskTop = 14.f;
	constexpr float FlaskDepth = 19.f;
	constexpr int32 GoldX = 190;
	constexpr int32 GoldY = 74;

	/** The end of a liquid begins this much before it. */
	constexpr float LipInset = 5.f;
	constexpr int32 Plates = 6;
	constexpr float PlateWidth = 21.f;
	constexpr float FlareTime = 0.42f;
	constexpr float SpillTime = 0.7f;

	constexpr int32 BossCap = 44;
	constexpr int32 BossTop = 10;
	constexpr int32 BossLong = 288;
	constexpr int32 SmearWidth = 400;
	constexpr int32 StrapWidth = 220;

	/** What a resource looks like, in the order of ERPGResource. The frame is that of the class which brought the resource. */
	struct FLook
	{
		FName Frame;
		FName Eyes;
		FName Back;
		FName Glow;
		FName Stone;
		FName Flask;
	};

	const FLook& GetLook(ERPGResource Resource)
	{
		static const FLook Looks[] =
		{
			{ TEXT("frame_Mage"), TEXT("eyes_Mage"), TEXT("mana_back"), TEXT("mana_glow"), TEXT("stone_mana"), TEXT("flask_Mana") },
			{ TEXT("frame_Warrior"), TEXT("eyes_Warrior"), TEXT("fury_back"), TEXT("fury_glow"), TEXT("stone_fury"), TEXT("flask_Fury") },
			{ TEXT("frame_Guardian"), TEXT("eyes_Guardian"), TEXT("resolve_back"), TEXT("resolve_glow"), TEXT("stone_resolve"), TEXT("flask_Resolve") },
			{ TEXT("frame_Assassin"), TEXT("eyes_Assassin"), TEXT("energy_back"), TEXT("energy_glow"), TEXT("stone_energy"), TEXT("flask_Energy") }
		};
		return Looks[FMath::Clamp(static_cast<int32>(Resource), 0, static_cast<int32>(UE_ARRAY_COUNT(Looks)) - 1)];
	}

	FLinearColor Alpha(float Value)
	{
		return FLinearColor(1.f, 1.f, 1.f, FMath::Clamp(Value, 0.f, 1.f));
	}

	/** Rises from 0 to 1 between From and To. */
	float Rise(float Value, float From, float To)
	{
		return FMath::Clamp((Value - From) / (To - From), 0.f, 1.f);
	}

	FLinearColor Glow(const FLinearColor& Color, float Strength)
	{
		return Color.CopyWithNewOpacity(FMath::Clamp(Strength, 0.f, 1.f));
	}

	/** Not enough for the attack: whatever is in the bar turns to ash. */
	bool IsDull(const FRPGPlayerView& View)
	{
		return View.bWeak && View.Price > 0.f;
	}

	FLinearColor GetBodyTint(const FRPGPlayerView& View, float Opacity = 1.f)
	{
		const FLinearColor Tint = IsDull(View) ? FLinearColor(FColor(112, 100, 108)) : FLinearColor::White;
		return Tint.CopyWithNewOpacity(FMath::Clamp(Opacity, 0.f, 1.f));
	}

	void DrawMana(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		Painter.ForgedLoop(TEXT("mana_fill"), X, Y - 2.f, View.Time, 7.f, GetBodyTint(View), FRPGForgedCut::Across(0.f, End));
		if (View.Pool > 0.01f && View.Pool < 0.97f)
		{
			Painter.ForgedLoop(TEXT("mana_front"), X + End - LipInset, Y, View.Time, 7.f, GetBodyTint(View));
		}
		Painter.Forged(TEXT("mana_glass"), X, Y);
	}

	/** A blade that heats up from the hilt: dull red, then nearly white, then on fire. */
	void DrawFury(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		const FRPGForgedCut Hot = FRPGForgedCut::Across(0.f, End);
		const float Heat = IsDull(View) ? 0.f : FMath::Max(Rise(View.Pool, 0.3f, 0.9f), 0.6f * View.Gained);
		Painter.ForgedLoop(TEXT("fury_ember"), X, Y - 2.f, View.Time, 7.f, GetBodyTint(View), Hot);
		Painter.ForgedLoop(TEXT("fury_hot"), X, Y - 2.f, View.Time, 7.f, Alpha(Heat), Hot);
		if (View.Pool > 0.01f && View.Pool < 0.88f)
		{
			Painter.ForgedLoop(TEXT("fury_front"), X + End, Y - 2.f, View.Time, 7.f, GetBodyTint(View, 0.55f + 0.45f * Heat),
				FRPGForgedCut::Across(0.f, FMath::Min(16.f, ResourceCell.W - 14.f - End)));
		}
		Painter.ForgedLoop(TEXT("fury_flame"), X, Y - 13.f, View.Time, 9.f, Alpha(Rise(View.Pool, 0.5f, 0.9f)), Hot);
	}

	/** Six pairs of plates that close one after the other. */
	void DrawResolve(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		for (int32 Index = 0; Index < Plates; ++Index)
		{
			const float Part = FMath::Clamp(View.Pool * Plates - Index, 0.f, 1.f);
			const int32 Step = Part >= 0.995f ? 5 : FMath::Min(4, FMath::FloorToInt32(Part * 5.f));
			Painter.Forged(FName(TEXT("plate"), Step + 1), X + Index * PlateWidth, Y, GetBodyTint(View));
		}
	}

	/** A string that is tight as far as there is energy, and quivers when it is used. */
	void DrawEnergy(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		const FRPGForgedCut Tight = FRPGForgedCut::Across(0.f, End);
		Painter.ForgedLoop(TEXT("energy_fill"), X, Y - 2.f, View.Time, 14.f, GetBodyTint(View, 1.f - 0.7f * View.Spent), Tight);
		Painter.ForgedLoop(TEXT("energy_snap"), X, Y - 2.f, View.Time, 22.f, Alpha(View.Spent), Tight);
		if (View.Pool > 0.01f && View.Pool < 0.995f)
		{
			Painter.ForgedLoop(TEXT("energy_front"), X + End - 8.f, Y - 2.f, View.Time, 14.f, GetBodyTint(View));
		}
	}

	void DrawResource(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
	{
		// In the order of ERPGResource.
		static void (*const Fills[])(FRPGArtPainter&, const FRPGPlayerView&, float, float) = { &DrawMana, &DrawFury, &DrawResolve, &DrawEnergy };
		const FLook& Look = GetLook(View.Resource);
		const int32 Kind = FMath::Clamp(static_cast<int32>(View.Resource), 0, static_cast<int32>(UE_ARRAY_COUNT(Fills)) - 1);
		const float Full = 0.55f * Rise(View.Pool, 0.97f, 1.f) * (0.8f + 0.2f * FMath::Sin(View.Time * 3.f));
		const FLinearColor Light = View.Refused > 0.f ? Glow(RPGArtColor::Red, 0.85f * View.Refused)
			: Glow(RPGClasses::GetResourceColor(View.Resource), FMath::Max(Full, 0.6f * View.Gained));
		Painter.Forged(Look.Glow, static_cast<float>(X + PartX), static_cast<float>(Y + PartY), Light);
		Painter.Forged(Look.Back, static_cast<float>(X + PartX), static_cast<float>(Y + PartY));
		if (View.Pool > 0.002f || View.Resource == ERPGResource::Resolve)
		{
			Fills[Kind](Painter, View, static_cast<float>(X + ResourceCell.X), static_cast<float>(Y + ResourceCell.Y));
		}
	}

	/** Blood that is wounded, dries behind the last hit and comes back. */
	void DrawHealth(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y, bool bLow, float Pulse)
	{
		const float Left = static_cast<float>(X + HealthCell.X);
		const float Top = static_cast<float>(Y + HealthCell.Y);
		const float End = HealthCell.W * View.Health;
		const FRPGForgedCut Filled = FRPGForgedCut::Across(0.f, End);
		// What was just lost runs out behind the blood, what is coming back goes ahead of it.
		Painter.ForgedLoop(TEXT("health_trail"), Left, Top, View.Time, 3.5f, FLinearColor::White, FRPGForgedCut::Across(End, HealthCell.W * View.HealthTrail), 4);
		Painter.ForgedLoop(TEXT("health_trail"), Left, Top, View.Time, 3.5f, FLinearColor(0.45f, 1.f, 0.4f), FRPGForgedCut::Across(End, HealthCell.W * View.HealthGoal), 4);
		if (View.Health > 0.f)
		{
			Painter.ForgedLoop(TEXT("health_fill"), Left, Top, View.Time, bLow ? 10.f : 6.f, FLinearColor::White, Filled);
			if (View.Health < 0.985f)
			{
				Painter.ForgedLoop(TEXT("health_front"), Left + End - LipInset, Top, View.Time, 7.f);
			}
			// A wound and a beating heart light it up.
			Painter.Forged(TEXT("health_trail_0"), Left, Top, FLinearColor(1.f, 0.86f, 0.74f, FMath::Max(0.75f * View.Hurt, bLow ? 0.22f * Pulse : 0.f)), Filled);
		}
		if (bLow)
		{
			Painter.Forged(TEXT("health_cracks"), Left, Top, Alpha(0.4f + 0.6f * (1.f - View.HealthGoal / RPGHudPaint::LowHealth)));
		}
		if (View.ShieldPoints > 0)
		{
			// Ice in the glass, over as much health as it protects.
			Painter.Forged(TEXT("ward"), Left, Top, FLinearColor::White, FRPGForgedCut::Across(0.f, FMath::Clamp(HealthCell.W * View.Shield, 6.f, static_cast<float>(HealthCell.W))));
		}
	}

	/** The stone fills while the attack rests and burns when it is ready. Without enough to pay for it, it is a pebble. */
	void DrawStone(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
	{
		const float Left = static_cast<float>(X + StoneX - 8);
		const float Top = static_cast<float>(Y + StoneY - 8);
		Painter.Forged(TEXT("stone_dead"), Left, Top);
		if (View.bHasAttack && !View.bWeak)
		{
			const bool bReady = View.Ready >= 1.f;
			Painter.Forged(GetLook(View.Resource).Stone, Left, Top, Alpha(bReady ? 1.f : 0.45f), FRPGForgedCut::Down(8.f + StoneRadius * (1.f - 2.f * View.Ready), 16.f));
		}
	}

	/** Over the frame: the light of the stone and of the eyes, and the price on the bar. */
	void DrawAttack(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
	{
		if (!View.bHasAttack)
		{
			return;
		}
		const FLinearColor Color = RPGClasses::GetResourceColor(View.Resource);
		if (!View.bWeak && View.Ready >= 1.f)
		{
			const float Breath = FMath::Sin(View.Time * 2.2f);
			const float Flare = 1.f - Rise(View.SinceReady, 0.f, FlareTime);
			Painter.Forged(TEXT("stone_glow"), static_cast<float>(X + StoneX - 20), static_cast<float>(Y + StoneY - 20), Glow(Color, 0.55f + 0.15f * Breath + 0.3f * Flare));
			Painter.Forged(GetLook(View.Resource).Eyes, static_cast<float>(X), static_cast<float>(Y), Alpha(0.84f + 0.12f * Breath));
			Painter.Forged(TEXT("stone_flare"), static_cast<float>(X + StoneX - 32), static_cast<float>(Y + StoneY - 20), Glow(FMath::Lerp(Color, FLinearColor::White, 0.5f * Flare), Flare));
		}
		if (View.Price > 0.f)
		{
			const float At = ResourceCell.X + ResourceCell.W * FMath::Min(View.Price, 1.f) - 4.5f;
			Painter.Forged(View.bWeak ? TEXT("price_short") : TEXT("price_mark"), X + At, static_cast<float>(Y + ResourceCell.Y - 3));
		}
	}

	void DrawFlask(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 Index, int32 X, int32 Y)
	{
		const float Left = static_cast<float>(X + FlaskX[Index]);
		const float Top = static_cast<float>(Y + FlaskY);
		if (View.Flasks[Index] <= 0)
		{
			Painter.Forged(TEXT("flask_empty"), Left, Top);
			return;
		}
		// It fills again while the next sip has to wait.
		const FRPGForgedCut Filled = FRPGForgedCut::Down(FlaskTop + FlaskDepth * FMath::Clamp(View.Drunk, 0.f, 1.f), 36.f);
		Painter.Forged(TEXT("flask_back"), Left, Top);
		Painter.ForgedLoop(Index == 0 ? FName(TEXT("flask_Health")) : GetLook(View.Resource).Flask, Left, Top, View.Time + Index, 3.f, FLinearColor::White, Filled, 4);
		Painter.Forged(TEXT("flask_front"), Left, Top);
	}

}

// ---------------------------------------------------------------------------------------------------------------------
// The player

void RPGHudPaint::DrawPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
{
	using namespace RPGHudPaintPrivate;

	// A hit shakes it.
	X += FMath::RoundToInt32(FMath::Sin(View.Time * 75.f) * 2.f * View.Hurt);
	Y += FMath::RoundToInt32(FMath::Sin(View.Time * 61.f + 1.f) * 1.2f * View.Hurt);
	const float Left = static_cast<float>(X);
	const float Top = static_cast<float>(Y);
	const bool bLow = View.HealthPoints > 0 && View.HealthGoal < LowHealth;
	const float Need = bLow ? 1.f - View.HealthGoal / LowHealth : 0.f;
	const float Pulse = 0.5f + 0.5f * FMath::Sin(View.Time * 6.f);

	if (!Painter.HasForged())
	{
		// Without the art it still has to be possible to play.
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, HealthCell.W, HealthCell.H, RPGArtColor::Shadow);
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, FMath::RoundToInt32(HealthCell.W * View.Health), HealthCell.H, FLinearColor(FColor(190, 24, 30)));
		Painter.Rect(X + ResourceCell.X, Y + ResourceCell.Y, ResourceCell.W, ResourceCell.H, RPGArtColor::Shadow);
		Painter.Rect(X + ResourceCell.X, Y + ResourceCell.Y, FMath::RoundToInt32(ResourceCell.W * View.Pool), ResourceCell.H, RPGClasses::GetResourceColor(View.Resource) * 0.6f);
	}


	// Behind the frame: lights, the hollows, and what fills them.
	Painter.Forged(TEXT("burst"), Left + CrestX - 60.f, Top + CrestY - 60.f, Glow(RPGArtColor::Gold, View.LevelWon));
	const FLinearColor Halo = View.LevelWon > 0.f ? Glow(RPGArtColor::Gold, View.LevelWon) : View.Healed > 0.f ? Glow(RPGArtColor::Green, 0.9f * View.Healed)
		: bLow ? Glow(RPGArtColor::Red, 0.35f + 0.5f * Pulse) : Glow(RPGArtColor::Red, 0.6f * View.Hurt);
	Painter.Forged(TEXT("block_glow"), Left - 8.f, Top - 8.f, Halo);
	Painter.Forged(TEXT("block_back"), Left, Top);
	Painter.ForgedLoop(TEXT("xp_fill"), Left + CrestX - RingSize / 2, Top + CrestY - RingSize / 2, View.Time, 5.f, FLinearColor::White,
		FRPGForgedCut::Down(RingSize / 2 + ChannelRadius * (1.f - 2.f * View.XP), static_cast<float>(RingSize)));
	DrawResource(Painter, View, X, Y);
	DrawHealth(Painter, View, X, Y, bLow, Pulse);
	DrawStone(Painter, View, X, Y);
	Painter.Forged(TEXT("block_glass"), Left, Top);
	Painter.Forged(GetLook(View.Resource).Frame, Left, Top);

	// Over the frame.
	Painter.Forged(TEXT("bleed"), Left, Top, Alpha(4.f * Need), FRPGForgedCut::Down(0.f, HealthCell.Bottom() + 6.f + 32.f * Need));
	DrawAttack(Painter, View, X, Y);
	if (View.SinceHurt < SpillTime)
	{
		// Blood spills where the vessel was hit.
		const float Age = View.SinceHurt;
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const float Angle = -1.9f + Index * 0.55f;
			Painter.Forged(FName(TEXT("drop"), Index + 1), Left + HealthCell.X + HealthCell.W * View.Health - 4.f + FMath::Cos(Angle) * 70.f * Age,
				Top + HealthCell.Y + 5.f + FMath::Sin(Angle) * 60.f * Age + 190.f * Age * Age, Alpha(1.5f * (1.f - Age / SpillTime)));
		}
	}
	for (int32 Index = 0; Index < FRPGPlayerView::FlaskCount; ++Index)
	{
		DrawFlask(Painter, View, Index, X, Y);
	}

	// Letters and keys.
	const FString Now = FString::FromInt(View.HealthPoints);
	const FString Most = FString::Printf(TEXT("/ %d"), View.MaxHealthPoints);
	const FString Ward = View.ShieldPoints > 0 ? FString::Printf(TEXT("+%d"), View.ShieldPoints) : FString();
	const int32 NowWidth = FRPGArtPainter::MeasureText(Now, ERPGPixelFont::Bold);
	const int32 MostWidth = FRPGArtPainter::MeasureText(Most);
	const int32 TextY = Y + HealthCell.Y + 5;
	const int32 TextX = X + HealthCell.CenterX() - (NowWidth + 5 + MostWidth) / 2;
	Painter.Text(Now, TextX, TextY, ERPGPixelFont::Bold, FLinearColor(bLow ? FColor(255, 186, 160) : FColor(255, 250, 236)));
	Painter.Text(Most, TextX + NowWidth + 5, TextY, ERPGPixelFont::Text, FLinearColor(FColor(236, 196, 180)));
	Painter.Text(Ward, TextX + NowWidth + MostWidth + 12, TextY, ERPGPixelFont::Bold, RPGArtColor::Frost);
	Painter.Text(FString::FromInt(View.PoolPoints), X + ResourceCell.CenterX(), Y + ResourceCell.Y + 3, ERPGPixelFont::Bold,
		FLinearColor(View.Refused > 0.f ? FColor(255, 150, 130) : IsDull(View) ? FColor(196, 176, 170) : FColor(255, 250, 236)), ERPGTextAlign::Center);
	Painter.Text(FString::FromInt(View.Level), X + LevelX + 1, Y + LevelY - 8, ERPGPixelFont::Title,
		FMath::Lerp(RPGArtColor::Cream, RPGArtColor::Gold, View.LevelWon), ERPGTextAlign::Center);
	Painter.Sprite(TEXT("item_Gold_16"), X + GoldX, Y + GoldY);
	Painter.Text(FText::AsNumber(View.Gold).ToString(), X + GoldX + 18, Y + GoldY + 4, ERPGPixelFont::Bold, FLinearColor(FColor(240, 200, 116)));
	for (int32 Index = 0; Index < FRPGPlayerView::FlaskCount; ++Index)
	{
		Painter.Text(FString::Printf(TEXT("x%d"), View.Flasks[Index]), X + FlaskX[Index] + 27, Y + FlaskY + 11, ERPGPixelFont::Bold,
			View.Flasks[Index] > 0 ? RPGArtColor::Cream : RPGArtColor::Disabled);
		Painter.KeyPlate(View.FlaskKeys[Index], X + FlaskX[Index] + 34, Y + FlaskY + 21);
	}
	if (View.bHasAttack)
	{
		Painter.KeyPlate(View.AttackKey, X + StoneKeyX, Y + StoneKeyY);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Enemies

void RPGHudPaint::DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Time)
{
	using namespace RPGHudPaintPrivate;

	Length = FMath::Clamp(Length, 96, BossLong);
	const int32 Left = Middle - Length / 2;
	const float FillX = static_cast<float>(Left);
	const float FillY = static_cast<float>(Y + BossTop);
	const float Top = static_cast<float>(Y);
	const float End = Length * FMath::Clamp(Fraction, 0.f, 1.f);
	const FRPGForgedCut Whole = FRPGForgedCut::Across(0.f, static_cast<float>(Length));

	Painter.Forged(TEXT("boss_back"), FillX, FillY - 2.f, FLinearColor::White, Whole);
	Painter.Forged(TEXT("boss_trail"), FillX, FillY, FLinearColor::White, FRPGForgedCut::Across(End, Length * FMath::Clamp(Trail, 0.f, 1.f)));
	if (Painter.HasForged())
	{
		Painter.ForgedLoop(TEXT("boss_fill"), FillX, FillY, Time, 3.f, FLinearColor::White, FRPGForgedCut::Across(0.f, End), 4);
	}
	else
	{
		Painter.Rect(Left, Y + BossTop, FMath::RoundToInt32(End), 10, FLinearColor(FColor(190, 24, 30)));
	}
	if (Fraction > 0.01f && Fraction < 0.985f)
	{
		Painter.ForgedLoop(TEXT("boss_front"), FillX + End - LipInset, FillY, Time, 3.5f, FLinearColor::White, FRPGForgedCut(), 4);
	}
	Painter.Forged(TEXT("boss_glass"), FillX, FillY, FLinearColor::White, Whole);
	Painter.Forged(TEXT("boss_rail"), FillX - BossCap, Top, FLinearColor::White, FRPGForgedCut::Across(BossCap - 4.f, BossCap + Length + 4.f));
	Painter.Forged(TEXT("boss_left"), FillX - BossCap, Top);
	Painter.Forged(TEXT("boss_right"), FillX + Length - 8.f, Top);
	Painter.Forged(TEXT("boss_crest"), static_cast<float>(Middle - 52), static_cast<float>(Y - 23));
	DrawSmear(Painter, Middle, Y + 25, FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Bold) + 90);
	Painter.Text(Name, Middle, Y + 34, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void RPGHudPaint::DrawFoe(FRPGArtPainter& Painter, int32 Middle, int32 Y, bool bElite, float Fraction, float Trail)
{
	static const FName Parts[2][4] =
	{
		{ TEXT("foe_back"), TEXT("foe_trail"), TEXT("foe_fill"), TEXT("foe_frame") },
		{ TEXT("elite_back"), TEXT("elite_trail"), TEXT("elite_fill"), TEXT("elite_frame") }
	};
	const FName* const Names = Parts[bElite ? 1 : 0];
	const int32 Width = bElite ? 64 : 40;
	const float X = static_cast<float>(Middle - Width / 2 - 7);
	const float Top = static_cast<float>(Y);
	// Never quite empty while it lives.
	const float End = Width * FMath::Clamp(Fraction, 0.03f, 1.f);
	Painter.Forged(Names[0], X + 7.f, Top + 3.f);
	Painter.Forged(Names[1], X + 7.f, Top + 3.f, FLinearColor::White, FRPGForgedCut::Across(End, Width * FMath::Clamp(Trail, 0.f, 1.f)));
	Painter.Forged(Names[2], X + 7.f, Top + 3.f, FLinearColor::White, FRPGForgedCut::Across(0.f, End));
	Painter.Forged(Names[3], X, Top);
}

// ---------------------------------------------------------------------------------------------------------------------
// Behind words

void RPGHudPaint::DrawSmear(FRPGArtPainter& Painter, int32 Middle, int32 Y, int32 Width)
{
	using namespace RPGHudPaintPrivate;

	// Both ends of one long stroke, which meet in the middle.
	const float Half = 0.5f * FMath::Min(Width, SmearWidth);
	Painter.Forged(TEXT("smear"), Middle - Half, static_cast<float>(Y), FLinearColor::White, FRPGForgedCut::Across(0.f, Half));
	Painter.Forged(TEXT("smear"), Middle + Half - SmearWidth, static_cast<float>(Y), FLinearColor::White, FRPGForgedCut::Across(SmearWidth - Half, static_cast<float>(SmearWidth)));
}

void RPGHudPaint::DrawStrap(FRPGArtPainter& Painter, int32 Right, int32 Y, int32 Width, const FLinearColor& Color)
{
	using namespace RPGHudPaintPrivate;

	const float Left = static_cast<float>(Right - StrapWidth);
	Painter.Forged(TEXT("strap"), Left, static_cast<float>(Y), FLinearColor::White, FRPGForgedCut::Across(static_cast<float>(FMath::Max(0, StrapWidth - Width)), static_cast<float>(StrapWidth)));
	Painter.Forged(TEXT("strap_stone"), Right - 10.4f, Y + 6.f, Color);
}
