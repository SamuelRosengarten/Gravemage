#include "UI/Art/RPGHudPaint.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"
#include "UI/Art/RPGAltar.h"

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
	constexpr FRPGArtRect StaminaCell = { 92, 65, 118, 5 };
	constexpr int32 FlaskX[FRPGPlayerView::FlaskCount] = { 86, 130 };
	constexpr int32 FlaskY = 72;
	/** From the corner of a flask: the number of its sips, and its key. */
	constexpr int32 SipsX = 33;
	constexpr int32 SipsY = 8;
	constexpr int32 KeyX = 33;
	constexpr int32 KeyY = 19;
	/** The belly of the flask in its picture. */
	constexpr float FlaskTop = 14.f;
	constexpr float FlaskDepth = 19.f;
	constexpr int32 DropX = 176;
	constexpr int32 DropY = 76;
	constexpr int32 BloodX = 195;
	constexpr int32 BloodY = 82;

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

	/** Green and quick: what the last effort took stays pale for a moment. */
	void DrawStamina(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
	{
		const float Left = static_cast<float>(X + StaminaCell.X);
		const float Top = static_cast<float>(Y + StaminaCell.Y);
		const float End = StaminaCell.W * View.Stamina;
		Painter.Forged(TEXT("stamina_back"), Left, Top);
		Painter.Forged(TEXT("stamina_fill_0"), Left, Top, FLinearColor(1.f, 0.9f, 0.55f, 0.8f), FRPGForgedCut::Across(End, StaminaCell.W * View.StaminaTrail));
		// Out of breath: it turns to the colour of old leaves until it has come back.
		const FLinearColor Tint = View.bExhausted ? FLinearColor(1.f, 0.55f, 0.28f, 0.6f + 0.3f * FMath::Sin(View.Time * 10.f)) : FLinearColor::White;
		Painter.ForgedLoop(TEXT("stamina_fill"), Left, Top, View.Time, 6.f, Tint, FRPGForgedCut::Across(0.f, End));
		if (View.StaminaRefused > 0.f)
		{
			Painter.Forged(TEXT("stamina_fill_0"), Left, Top, Glow(RPGArtColor::Red, View.StaminaRefused));
		}
		Painter.Forged(TEXT("stamina_frame"), Left - 8.f, Top - 4.f);
	}

	void DrawFlask(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 Index, int32 X, int32 Y)
	{
		const FRPGPlayerView::FFlask& Flask = View.Flasks[Index];
		if (Flask.Most <= 0)
		{
			return;
		}
		const float Left = X + FlaskX[Index] + FMath::Sin(View.Time * 60.f) * 1.5f * Flask.Refused;
		const float Top = static_cast<float>(Y + FlaskY);
		if (Flask.Sips <= 0)
		{
			Painter.Forged(TEXT("flask_empty"), Left, Top);
		}
		else
		{
			// As full as there are sips left. The one that is being drunk still counts until it is swallowed.
			const float Full = FMath::Clamp((Flask.Sips - Flask.Drinking) / Flask.Most, 0.f, 1.f);
			Painter.Forged(TEXT("flask_back"), Left, Top);
			Painter.ForgedLoop(Index == 0 ? FName(TEXT("flask_Health")) : GetLook(View.Resource).Flask, Left, Top, View.Time + Index, 3.f, FLinearColor::White,
				FRPGForgedCut::Down(FlaskTop + FlaskDepth * (1.f - Full), 36.f), 4);
			Painter.Forged(TEXT("flask_front"), Left, Top);
		}
		Painter.Text(FString::FromInt(Flask.Sips), X + FlaskX[Index] + SipsX, Y + FlaskY + SipsY, ERPGPixelFont::Bold,
			Flask.Refused > 0.f ? RPGArtColor::Red : Flask.Sips > 0 ? RPGArtColor::Cream : RPGArtColor::Disabled, ERPGTextAlign::Center);
		Painter.KeyPlate(Flask.Key, X + FlaskX[Index] + KeyX, Y + FlaskY + KeyY);
	}

	/** A line of light that grows from its middle to both ends. Width is the whole of it, Sprite is as wide as SpriteWidth. */
	void DrawStrain(FRPGArtPainter& Painter, FName Back, FName Line, float SpriteWidth, float Middle, float Y, float Width, float Strain, float Time)
	{
		if (Strain <= 0.01f)
		{
			return;
		}
		// The ground is 2 wider on both sides and cut in the middle, so that it keeps its ends.
		const float Half = Width * 0.5f + 2.f;
		const float Whole = SpriteWidth + (SpriteWidth > 100.f ? 0.f : 4.f);
		Painter.Forged(Back, Middle - Half, Y - 1.f, FLinearColor::White, FRPGForgedCut::Across(0.f, Half));
		Painter.Forged(Back, Middle + Half - Whole, Y - 1.f, FLinearColor::White, FRPGForgedCut::Across(Whole - Half, Whole));
		const float Reach = Width * 0.5f * FMath::Clamp(Strain, 0.f, 1.f);
		// Close to breaking it burns.
		const float Heat = Rise(Strain, 0.6f, 1.f);
		const float Beat = 1.f - 0.3f * Heat * (0.5f + 0.5f * FMath::Sin(Time * 14.f));
		const FLinearColor Color = FMath::Lerp(FLinearColor(FColor(226, 190, 122)), FLinearColor(FColor(255, 118, 40)), Heat) * Beat;
		Painter.Forged(Line, Middle - SpriteWidth * 0.5f, Y, Color.CopyWithNewOpacity(1.f), FRPGForgedCut::Across(SpriteWidth * 0.5f - Reach, SpriteWidth * 0.5f + Reach));
	}
}

namespace RPGHudPaintPrivate
{
	// The carved block, as at scene_hud in Tools/UI/altar.py.
	constexpr FRPGArtRect VesselCell = { 66, 12, 184, 18 };
	constexpr float PoolX = 66.f;
	constexpr float PoolY = 36.5f;
	constexpr float PoolWidth = 126.f;
	constexpr float PoolHeight = 9.f;
	constexpr float BreathX = 66.f;
	constexpr float BreathY = 50.5f;
	constexpr float BreathWidth = 118.f;
	constexpr float BreathHeight = 5.f;
	constexpr float SealX = 34.f;
	constexpr float SealY = 36.f;
	constexpr float SealRadius = 20.5f;
	constexpr float SocketX = 204.f;
	constexpr float SocketY = 41.f;
	constexpr float ShieldX = 34.f;
	constexpr float ShieldY = 70.f;
	/** Beds for the charge of the art along the seal, in degrees. */
	constexpr float PipAngles[] = { 150.f, 184.f, 218.f, 252.f, 286.f };
	constexpr float FlaskScale = 0.74f;
	constexpr float FlaskStep = 46.f;

	/** Colours of the game glow and may be far above 1. */
	FLinearColor Tame(const FLinearColor& Color)
	{
		const float Peak = FMath::Max3(Color.R, Color.G, FMath::Max(Color.B, 0.01f));
		return FMath::Lerp(Color * (1.f / Peak), FLinearColor::White, 0.12f).CopyWithNewOpacity(1.f);
	}

	/** The middle strip of the art of a resource, which is twice as high as the cell. */
	void DrawCarvedPool(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = PoolWidth * View.Pool;
		const auto Strip = [End](float From) { return FRPGForgedCut{ 0.f, End, From, From + PoolHeight }; };
		const FLinearColor Body = GetBodyTint(View);
		switch (View.Resource)
		{
		case ERPGResource::Fury:
			Painter.ForgedLoop(TEXT("fury_ember"), X, Y - 4.5f, View.Time, 7.f, Body, Strip(4.5f));
			Painter.ForgedLoop(TEXT("fury_hot"), X, Y - 4.5f, View.Time, 7.f, Alpha(IsDull(View) ? 0.f : FMath::Max(Rise(View.Pool, 0.3f, 0.9f), 0.6f * View.Gained)), Strip(4.5f));
			break;
		case ERPGResource::Resolve:
			for (int32 Index = 0; Index < Plates; ++Index)
			{
				const float Part = FMath::Clamp(View.Pool * Plates - Index, 0.f, 1.f);
				const int32 Step = Part >= 0.995f ? 5 : FMath::Min(4, FMath::FloorToInt32(Part * 5.f));
				Painter.Forged(FName(TEXT("plate"), Step + 1), X + Index * PlateWidth, Y - 2.5f, Body, FRPGForgedCut::Down(2.5f, 2.5f + PoolHeight));
			}
			break;
		case ERPGResource::Energy:
			Painter.ForgedLoop(TEXT("energy_fill"), X, Y - 4.5f, View.Time, 14.f, GetBodyTint(View, 1.f - 0.7f * View.Spent), Strip(4.5f));
			Painter.ForgedLoop(TEXT("energy_snap"), X, Y - 4.5f, View.Time, 22.f, Alpha(View.Spent), Strip(4.5f));
			break;
		default:
			Painter.ForgedLoop(TEXT("mana_fill"), X, Y - 4.5f, View.Time, 7.f, Body, Strip(4.5f));
			break;
		}
		// A fight that gives something lights it up, and a refusal turns it red.
		const FLinearColor Light = View.Refused > 0.f ? Glow(RPGArtColor::Red, 0.55f * View.Refused) : Glow(RPGClasses::GetResourceColor(View.Resource), 0.35f * View.Gained);
		Painter.Rect(X, Y, PoolWidth, PoolHeight, Light);
	}

	void DrawCarvedFlask(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 Index, float X, float Y)
	{
		const FRPGPlayerView::FFlask& Flask = View.Flasks[Index];
		if (Flask.Most <= 0)
		{
			return;
		}
		const float Left = X + 70.f + Index * FlaskStep + FMath::Sin(View.Time * 60.f) * 1.5f * Flask.Refused;
		const float Top = Y + 60.f;
		const FRPGForgedCut All{};
		if (Flask.Sips <= 0)
		{
			Painter.Forged(TEXT("flask_empty"), Left, Top, FLinearColor::White, All, FlaskScale);
		}
		else
		{
			// As full as there are sips left. The one that is being drunk still counts until it is swallowed.
			const float Full = FMath::Clamp((Flask.Sips - Flask.Drinking) / Flask.Most, 0.f, 1.f);
			Painter.Forged(TEXT("flask_back"), Left, Top, FLinearColor::White, All, FlaskScale);
			Painter.ForgedLoop(Index == 0 ? FName(TEXT("flask_Health")) : GetLook(View.Resource).Flask, Left, Top, View.Time + Index, 3.f, FLinearColor::White,
				FRPGForgedCut::Down(FlaskTop + FlaskDepth * (1.f - Full), 36.f), 4, FlaskScale);
			Painter.Forged(TEXT("flask_front"), Left, Top, FLinearColor::White, All, FlaskScale);
		}
	}

	/** One silhouette for all classes: a vessel of blood on burnt wood, and the seal of the art at its left end. */
	void DrawCarvedPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const bool bLow = View.HealthPoints > 0 && View.HealthGoal < RPGHudPaint::LowHealth;
		const float Need = bLow ? 1.f - View.HealthGoal / RPGHudPaint::LowHealth : 0.f;
		const float Pulse = 0.5f + 0.5f * FMath::Sin(View.Time * 6.f);
		const FLinearColor Dark(FColor(10, 5, 9));

		// Light behind it, for what just happened.
		const FLinearColor Halo = View.LevelWon > 0.f ? RPGArtColor::Gold : View.Healed > 0.f ? RPGArtColor::Green : RPGArtColor::Red;
		const float Shine = View.LevelWon > 0.f ? View.LevelWon : View.Healed > 0.f ? 0.7f * View.Healed : bLow ? 0.25f + 0.35f * Pulse : 0.5f * View.Hurt;
		Painter.Light(X + SealX, Y + SealY, 62.f, Halo, 0.6f * Shine);
		Painter.Light(X + VesselCell.CenterX(), Y + 21.f, 120.f, Halo, 0.35f * Shine);

		// What one sees through the holes of the frame.
		Painter.Rect(X + VesselCell.X - 1.f, Y + VesselCell.Y - 1.f, VesselCell.W + 2.f, VesselCell.H + 2.f, Dark);
		Painter.Rect(X + PoolX - 1.f, Y + PoolY - 1.f, PoolWidth + 2.f, PoolHeight + 2.f, Dark);
		Painter.Rect(X + BreathX - 1.f, Y + BreathY - 1.f, BreathWidth + 2.f, BreathHeight + 2.f, Dark);
		Painter.Rect(X + SealX - SealRadius, Y + SealY - SealRadius, 2.f * SealRadius, 2.f * SealRadius, FLinearColor(FColor(16, 9, 14)));
		DrawHealth(Painter, View, FMath::RoundToInt32(X) + VesselCell.X - HealthCell.X, FMath::RoundToInt32(Y) + VesselCell.Y - HealthCell.Y, bLow, Pulse);
		DrawCarvedPool(Painter, View, X + PoolX, Y + PoolY);
		const float Breath = BreathWidth * View.Stamina;
		Painter.Forged(TEXT("stamina_fill_0"), X + BreathX, Y + BreathY, FLinearColor(1.f, 0.9f, 0.55f, 0.8f), FRPGForgedCut::Across(Breath, BreathWidth * View.StaminaTrail));
		// Out of breath: it turns to the colour of old leaves until it has come back.
		Painter.ForgedLoop(TEXT("stamina_fill"), X + BreathX, Y + BreathY, View.Time, 6.f,
			View.bExhausted ? FLinearColor(1.f, 0.55f, 0.28f, 0.6f + 0.3f * FMath::Sin(View.Time * 10.f)) : FLinearColor::White, FRPGForgedCut::Across(0.f, Breath));
		Painter.Forged(TEXT("stamina_fill_0"), X + BreathX, Y + BreathY, Glow(RPGArtColor::Red, View.StaminaRefused));
		// The stone fills while the attack rests and burns when it is ready.
		Painter.Forged(TEXT("stone_dead"), X + SocketX - 8.f, Y + SocketY - 8.f);
		const bool bReady = View.bHasAttack && !View.bWeak && View.Ready >= 1.f;
		if (View.bHasAttack && !View.bWeak)
		{
			Painter.Forged(GetLook(View.Resource).Stone, X + SocketX - 8.f, Y + SocketY - 8.f, Alpha(bReady ? 1.f : 0.45f), FRPGForgedCut::Down(8.f + StoneRadius * (1.f - 2.f * View.Ready), 16.f));
		}

		// The seal: who one is, dark while the art rests, and rising colour for arts that fill up.
		const FLinearColor Own = Tame(View.ArtColor);
		const bool bArt = !View.Art.ArtId.IsNone();
		const float Rest = bArt ? FMath::Clamp(View.Art.Cooldown, 0.f, 1.f) : 0.f;
		const float Lit = Rest > 0.f ? 0.45f : 1.f;
		Painter.CarvedCentered(FName(*(TEXT("emblem_") + View.ClassId.ToString())), X + SealX, Y + SealY, 1.f, FLinearColor(Lit, Lit, Lit, 1.f));
		if (View.Art.Charge >= 0.f)
		{
			const float High = 2.f * SealRadius * FMath::Clamp(View.Art.Charge, 0.f, 1.f);
			Painter.Rect(X + SealX - SealRadius, Y + SealY + SealRadius - High, 2.f * SealRadius, High, Own.CopyWithNewOpacity(0.42f));
		}
		if (Rest > 0.f)
		{
			// The shade runs out upwards.
			Painter.Rect(X + SealX - SealRadius, Y + SealY - SealRadius, 2.f * SealRadius, 2.f * SealRadius * Rest, RPGArtColor::Shadow.CopyWithNewOpacity(0.55f));
		}
		if (View.Art.bPrimed || View.ArtRefused > 0.f)
		{
			Painter.Light(X + SealX, Y + SealY, 24.f, View.ArtRefused > 0.f ? RPGArtColor::Red : Own, View.ArtRefused > 0.f ? 0.6f * View.ArtRefused : 0.3f + 0.2f * Pulse);
		}

		const float Shake = FMath::Sin(View.Time * 70.f) * 1.5f * View.ArtRefused;
		Painter.Carved(TEXT("hud"), X + Shake * 0.3f, Y);

		// Over the frame.
		for (int32 Index = 0; Index < FMath::Min(View.Art.Most, static_cast<int32>(UE_ARRAY_COUNT(PipAngles))); ++Index)
		{
			const float Angle = FMath::DegreesToRadians(PipAngles[Index]);
			const FVector2f At(X + SealX + FMath::Cos(Angle) * (SealRadius + 5.5f), Y + SealY + FMath::Sin(Angle) * (SealRadius + 5.5f));
			const bool bFull = Index < View.Art.Gathered;
			const FLinearColor Color = View.Art.Colors.IsValidIndex(Index) ? Tame(View.Art.Colors[Index]) : Own;
			if (bFull)
			{
				Painter.Forged(TEXT("stone_glow"), At.X - 20.f, At.Y - 20.f, Color.CopyWithNewOpacity(View.Art.bPrimed ? 0.45f + 0.4f * Pulse : 0.3f));
			}
			Painter.Forged(bFull ? TEXT("pip_on") : TEXT("pip_off"), At.X - 4.75f, At.Y - 5.5f, bFull ? Color : FLinearColor::White);
		}
		if (bReady)
		{
			const float Flare = 1.f - Rise(View.SinceReady, 0.f, FlareTime);
			const FLinearColor Color = RPGClasses::GetResourceColor(View.Resource);
			Painter.Forged(TEXT("stone_glow"), X + SocketX - 20.f, Y + SocketY - 20.f, Glow(Color, 0.5f + 0.12f * FMath::Sin(View.Time * 2.2f) + 0.35f * Flare));
			Painter.Forged(TEXT("stone_flare"), X + SocketX - 32.f, Y + SocketY - 20.f, Glow(FMath::Lerp(Color, FLinearColor::White, 0.5f * Flare), Flare));
		}
		if (View.bHasAttack && View.Price > 0.f)
		{
			Painter.Forged(View.bWeak ? TEXT("price_short") : TEXT("price_mark"), X + PoolX + PoolWidth * FMath::Min(View.Price, 1.f) - 4.5f, Y + PoolY - 4.5f);
		}
		if (View.SinceHurt < SpillTime)
		{
			// Blood spills where the vessel was hit.
			for (int32 Index = 0; Index < 5; ++Index)
			{
				const float Angle = -1.9f + Index * 0.55f;
				const float Age = View.SinceHurt;
				Painter.Forged(FName(TEXT("drop"), Index + 1), X + VesselCell.X + VesselCell.W * View.Health - 4.f + FMath::Cos(Angle) * 70.f * Age,
					Y + VesselCell.Y + 5.f + FMath::Sin(Angle) * 60.f * Age + 190.f * Age * Age, Alpha(1.5f * (1.f - Age / SpillTime)));
			}
		}
		// The player's own posture, while blows wear it down.
		DrawStrain(Painter, TEXT("boss_posture_back"), TEXT("boss_posture"), BossLong, X + VesselCell.CenterX(), Y + 2.f, 150.f, View.Strain, View.Time);
		// Experience: a hair of light in the wood.
		Painter.Rect(X + BreathX, Y + 58.2f, 84.f, 1.25f, Dark);
		Painter.Rect(X + BreathX, Y + 58.2f, 84.f * View.XP, 1.25f, FMath::Lerp(FLinearColor(FColor(206, 196, 232)), RPGArtColor::Gold, View.LevelWon));
		for (int32 Index = 0; Index < FRPGPlayerView::FlaskCount; ++Index)
		{
			DrawCarvedFlask(Painter, View, Index, X, Y);
		}
		const float GainedX = X + 166.f;
		if (View.BloodGained > 0.f)
		{
			Painter.Forged(TEXT("stone_glow"), GainedX + 8.f - 20.f, Y + 73.f - 20.f, Glow(RPGArtColor::Red, 0.9f * View.BloodGained));
		}
		RPGAltar::Soot(Painter, GainedX + 24.f, Y + 69.f, 84.f, 0.8f);
		Painter.Forged(TEXT("blood_drop"), GainedX, Y + 62.f);

		// Letters and keys.
		const float Middle = static_cast<float>(X + VesselCell.CenterX());
		Painter.Text(FString::FromInt(View.HealthPoints), Middle - 3.f, Y + VesselCell.Y + 4.5f, ERPGPixelFont::Name, FLinearColor(bLow ? FColor(255, 186, 160) : FColor(255, 250, 236)), ERPGTextAlign::Right);
		const FString Most = FString::Printf(TEXT("/ %d"), View.MaxHealthPoints);
		Painter.Text(Most, Middle + 2.f, Y + VesselCell.Y + 5.5f, ERPGPixelFont::Text, FLinearColor(FColor(236, 196, 180)));
		if (View.ShieldPoints > 0)
		{
			Painter.Text(FString::Printf(TEXT("+%d"), View.ShieldPoints), Middle + 9.f + FRPGArtPainter::MeasureText(Most), Y + VesselCell.Y + 5.5f, ERPGPixelFont::Bold, RPGArtColor::Frost);
		}
		Painter.Text(FString::FromInt(View.Level), X + ShieldX, Y + ShieldY - 5.f, ERPGPixelFont::Name, FMath::Lerp(RPGArtColor::Cream, RPGArtColor::Gold, View.LevelWon), ERPGTextAlign::Center);
		Painter.Text(FText::AsNumber(View.Blood).ToString(), GainedX + 20.f, Y + 67.f, ERPGPixelFont::Name, FMath::Lerp(FLinearColor(FColor(240, 190, 176)), RPGArtColor::White, View.BloodGained));
		for (int32 Index = 0; Index < FRPGPlayerView::FlaskCount; ++Index)
		{
			const FRPGPlayerView::FFlask& Flask = View.Flasks[Index];
			if (Flask.Most > 0)
			{
				const float At = X + 94.f + Index * FlaskStep;
				Painter.Text(FString::FromInt(Flask.Sips), At, Y + 65.f, ERPGPixelFont::Name, Flask.Refused > 0.f ? RPGArtColor::Red : Flask.Sips > 0 ? RPGArtColor::Cream : RPGArtColor::Disabled, ERPGTextAlign::Center);
				Painter.KeyPlate(Flask.Key, At, Y + 77.f);
			}
		}
		if (View.bHasAttack)
		{
			Painter.KeyPlate(View.AttackKey, X + SocketX + 17.f, Y + SocketY - 7.f);
		}
		if (bArt)
		{
			Painter.KeyPlate(View.ArtKey, X + 56.f, Y + 62.f);
		}
	}

	/** A vessel between two hands of bone, with the face of the boss in a golden wreath. Scale is below 1 on narrow screens. */
	void DrawCarvedBoss(FRPGArtPainter& Painter, const FString& Name, FName Face, float Middle, float Y, float Scale, float Fraction, float Trail, float Strain, float Time)
	{
		// BOSS and BOSS_BAR in Tools/UI/altar.py.
		constexpr float WholeHalf = 192.f;
		constexpr float BarX = 48.f;
		constexpr float BarY = 27.f;
		constexpr float BarHeight = 12.f;
		const float Left = Middle - WholeHalf * Scale;
		const float FillX = Left + BarX * Scale;
		const float FillY = Y + (BarY + 1.f) * Scale;
		const float End = BossLong * FMath::Clamp(Fraction, 0.f, 1.f);
		const auto Inside = [](float From, float To) { return FRPGForgedCut::Across(From, To); };
		Painter.Rect(FillX - Scale, Y + (BarY - 1.f) * Scale, (BossLong + 2.f) * Scale, (BarHeight + 2.f) * Scale, FLinearColor(FColor(10, 5, 9)));
		Painter.Forged(TEXT("boss_trail"), FillX, FillY, FLinearColor::White, Inside(End, BossLong * FMath::Clamp(Trail, 0.f, 1.f)), Scale);
		Painter.ForgedLoop(TEXT("boss_fill"), FillX, FillY, Time, 3.f, FLinearColor::White, Inside(0.f, End), 4, Scale);
		if (Fraction > 0.01f && Fraction < 0.985f)
		{
			Painter.ForgedLoop(TEXT("boss_front"), FillX + (End - LipInset) * Scale, FillY, Time, 3.5f, FLinearColor::White, FRPGForgedCut(), 4, Scale);
		}
		Painter.Carved(TEXT("boss"), Left, Y, Scale);
		Painter.Light(Middle, Y + 10.f * Scale, 40.f, FLinearColor(FColor(255, 40, 30)), 0.14f + 0.05f * FMath::Sin(Time * 2.4f));
		RPGAltar::Medal(Painter, Middle, Y + 10.f * Scale, Face, RPGAltar::EMedal::Big, Scale);
		DrawStrain(Painter, TEXT("boss_posture_back"), TEXT("boss_posture"), BossLong, Middle, Y + (BarY + BarHeight + 3.f) * Scale, BossLong * 0.84f * Scale, Strain, Time);
		RPGAltar::Soot(Painter, Middle, Y + 56.f * Scale, FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Name) + 110.f);
		Painter.Text(Name, Middle, Y + 54.f * Scale, ERPGPixelFont::Name, RPGArtColor::Cream, ERPGTextAlign::Center);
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
	if (Painter.HasCarved() && Painter.HasForged())
	{
		DrawCarvedPlayer(Painter, View, Left, Top);
		return;
	}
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
		Painter.Rect(X + StaminaCell.X, Y + StaminaCell.Y, StaminaCell.W * View.Stamina, StaminaCell.H, FLinearColor(FColor(64, 168, 70)));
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
	DrawStamina(Painter, View, X, Y);
	// The player's own posture, while blows wear it down.
	DrawStrain(Painter, TEXT("boss_posture_back"), TEXT("boss_posture"), BossLong, static_cast<float>(X + HealthCell.CenterX()), Top + 1.f, 150.f, View.Strain, View.Time);
	if (View.BloodGained > 0.f)
	{
		Painter.Forged(TEXT("stone_glow"), Left + DropX + 8.f - 20.f, Top + DropY + 11.f - 20.f, Glow(RPGArtColor::Red, 0.9f * View.BloodGained));
	}
	Painter.Forged(TEXT("blood_drop"), Left + DropX, Top + DropY);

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
	Painter.Text(FText::AsNumber(View.Blood).ToString(), X + BloodX, Y + BloodY, ERPGPixelFont::Bold,
		FMath::Lerp(FLinearColor(FColor(240, 190, 176)), RPGArtColor::White, View.BloodGained));
	for (int32 Index = 0; Index < FRPGPlayerView::FlaskCount; ++Index)
	{
		DrawFlask(Painter, View, Index, X, Y);
	}
	if (View.bHasAttack)
	{
		Painter.KeyPlate(View.AttackKey, X + StoneKeyX, Y + StoneKeyY);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Enemies

void RPGHudPaint::DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Strain, float Time, FName Face)
{
	using namespace RPGHudPaintPrivate;

	Length = FMath::Clamp(Length, 96, BossLong);
	if (Painter.HasCarved() && Painter.HasForged())
	{
		DrawCarvedBoss(Painter, Name, Face, static_cast<float>(Middle), static_cast<float>(Y) - 2.f, static_cast<float>(Length) / BossLong, Fraction, Trail, Strain, Time);
		return;
	}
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
	DrawStrain(Painter, TEXT("boss_posture_back"), TEXT("boss_posture"), BossLong, Middle, Y + 28.f, Length * 0.8f, Strain, Time);
	DrawSmear(Painter, Middle, Y + 27, FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Bold) + 90);
	Painter.Text(Name, Middle, Y + 36, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void RPGHudPaint::DrawFoe(FRPGArtPainter& Painter, int32 Middle, int32 Y, bool bElite, float Fraction, float Trail, float Strain, float Time)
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
	RPGHudPaintPrivate::DrawStrain(Painter, TEXT("posture_back"), TEXT("posture"), 64.f, static_cast<float>(Middle), Top + (bElite ? 12.f : 11.f), static_cast<float>(Width), Strain, Time);
}

// ---------------------------------------------------------------------------------------------------------------------
// Behind words

void RPGHudPaint::DrawSmear(FRPGArtPainter& Painter, int32 Middle, int32 Y, int32 Width)
{
	using namespace RPGHudPaintPrivate;

	if (Painter.HasCarved())
	{
		RPGAltar::Soot(Painter, static_cast<float>(Middle), Y + 9.f, Width * 1.1f);
		return;
	}
	// Both ends of one long stroke, which meet in the middle.
	const float Half = 0.5f * FMath::Min(Width, SmearWidth);
	Painter.Forged(TEXT("smear"), Middle - Half, static_cast<float>(Y), FLinearColor::White, FRPGForgedCut::Across(0.f, Half));
	Painter.Forged(TEXT("smear"), Middle + Half - SmearWidth, static_cast<float>(Y), FLinearColor::White, FRPGForgedCut::Across(SmearWidth - Half, static_cast<float>(SmearWidth)));
}
