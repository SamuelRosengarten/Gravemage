#include "UI/Art/RPGHudPaint.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"

namespace RPGHudPaintPrivate
{
	// Cells of the player's block, as in Tools/UI/hud.py.
	constexpr FRPGArtRect HealthCell = { 59, 8, 176, 15 };
	constexpr FRPGArtRect ResourceCell = { 68, 35, 126, 14 };
	constexpr FRPGArtRect OrbCell = { 14, 14, 32, 32 };
	constexpr int32 PartX = 54;
	constexpr int32 PartY = 24;
	constexpr int32 MedallionX = 30;
	constexpr int32 MedallionY = 30;
	constexpr int32 GoldX = 211;
	constexpr int32 GoldY = 35;
	/** The end of a liquid begins this much before it. */
	constexpr float LipInset = 5.f;
	constexpr int32 Plates = 6;
	constexpr float PlateWidth = 21.f;

	constexpr float SealCentre = 39.f;
	constexpr float BeadRadius = 30.6f;
	constexpr int32 BeadsPerStep = 10;
	constexpr int32 Beads = 3 * BeadsPerStep;
	constexpr int32 SwornPicture = 56;
	constexpr int32 HollowSize = 52;
	constexpr int32 HollowInset = 13;
	constexpr float FlareTime = 0.42f;
	constexpr float ShardTime = 0.9f;
	constexpr int32 WordsWidth = 196;

	constexpr int32 BossCap = 40;
	constexpr int32 BossTile = 16;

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

	void DrawMana(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		Painter.ForgedLoop(TEXT("mana_fill"), X, Y - 2.f, View.Time, 7.f, FLinearColor::White, FRPGForgedCut::Across(0.f, End));
		// Not in the neck, which is narrower than the end of the liquid.
		if (View.Pool > 0.01f && View.Pool < 0.88f)
		{
			Painter.ForgedLoop(TEXT("mana_front"), X + End - LipInset, Y, View.Time, 7.f);
		}
	}

	/** A blade that heats up from the hilt: dull red, then nearly white, then on fire. */
	void DrawFury(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		const FRPGForgedCut Hot = FRPGForgedCut::Across(0.f, End);
		const float Heat = FMath::Max(Rise(View.Pool, 0.3f, 0.9f), 0.6f * View.Gained);
		Painter.ForgedLoop(TEXT("fury_ember"), X, Y - 2.f, View.Time, 7.f, FLinearColor::White, Hot);
		Painter.ForgedLoop(TEXT("fury_hot"), X, Y - 2.f, View.Time, 7.f, Alpha(Heat), Hot);
		if (View.Pool > 0.01f && View.Pool < 0.88f)
		{
			Painter.ForgedLoop(TEXT("fury_front"), X + End, Y - 2.f, View.Time, 7.f, Alpha(0.55f + 0.45f * Heat),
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
			Painter.Forged(FName(TEXT("plate"), Step + 1), X + Index * PlateWidth, Y);
		}
	}

	/** A string that is tight as far as there is energy, and quivers when it is used. */
	void DrawEnergy(FRPGArtPainter& Painter, const FRPGPlayerView& View, float X, float Y)
	{
		const float End = ResourceCell.W * View.Pool;
		const FRPGForgedCut Tight = FRPGForgedCut::Across(0.f, End);
		Painter.ForgedLoop(TEXT("energy_fill"), X, Y - 2.f, View.Time, 14.f, Alpha(1.f - 0.7f * View.Spent), Tight);
		Painter.ForgedLoop(TEXT("energy_snap"), X, Y - 2.f, View.Time, 22.f, Alpha(View.Spent), Tight);
		if (View.Pool > 0.01f && View.Pool < 0.995f)
		{
			Painter.ForgedLoop(TEXT("energy_front"), X + End - 8.f, Y - 2.f, View.Time, 14.f);
		}
	}

	void DrawResource(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
	{
		struct FLook
		{
			FName Back;
			FName Frame;
			FName Glow;
			void (*Fill)(FRPGArtPainter&, const FRPGPlayerView&, float, float);
		};
		// In the order of ERPGResource.
		static const FLook Looks[] =
		{
			{ TEXT("mana_back"), TEXT("mana_frame"), TEXT("mana_glow"), &DrawMana },
			{ TEXT("fury_back"), TEXT("fury_frame"), TEXT("fury_glow"), &DrawFury },
			{ TEXT("resolve_back"), TEXT("resolve_frame"), TEXT("resolve_glow"), &DrawResolve },
			{ TEXT("energy_back"), TEXT("energy_frame"), TEXT("energy_glow"), &DrawEnergy }
		};
		const FLook& Look = Looks[FMath::Clamp(static_cast<int32>(View.Resource), 0, static_cast<int32>(UE_ARRAY_COUNT(Looks)) - 1)];
		const float CellX = static_cast<float>(X + ResourceCell.X);
		const float CellY = static_cast<float>(Y + ResourceCell.Y);
		const bool bShort = View.PoolNeeded > 0.f;
		const float Full = 0.55f * Rise(View.Pool, 0.97f, 1.f) * (0.8f + 0.2f * FMath::Sin(View.Time * 3.f));
		const FLinearColor Light = bShort ? Glow(RPGArtColor::Red, 0.35f + 0.5f * View.Refused)
			: Glow(RPGClasses::GetResourceColor(View.Resource), FMath::Max(Full, 0.6f * View.Gained));
		Painter.Forged(Look.Glow, static_cast<float>(X + PartX), static_cast<float>(Y + PartY), Light);
		Painter.Forged(Look.Back, static_cast<float>(X + PartX), static_cast<float>(Y + PartY));
		if (View.Pool > 0.002f || View.Resource == ERPGResource::Resolve)
		{
			Look.Fill(Painter, View, CellX, CellY);
		}
		if (bShort)
		{
			// As far as it has to grow for the attack that was asked for.
			Painter.Rect(X + ResourceCell.X + FMath::RoundToInt32(ResourceCell.W * FMath::Min(View.PoolNeeded, 1.f)) - 1, Y + ResourceCell.Y + 1, 1, ResourceCell.H - 2,
				Glow(RPGArtColor::Cream, 0.6f + 0.4f * View.Refused));
		}
		Painter.Forged(Look.Frame, static_cast<float>(X + PartX), static_cast<float>(Y + PartY));
	}

	float GetBeadAngle(int32 Index)
	{
		// Clockwise from the lower claw, with room for the claws between the steps. bead_angle() in hud.py
		constexpr float Third = 2.f * UE_PI / 3.f;
		constexpr float Room = 0.19f / Third;
		const int32 Step = Index / BeadsPerStep;
		const float Place = (Index % BeadsPerStep + 0.5f) / BeadsPerStep;
		return 0.5f * UE_PI + (Step + Room + Place * (1.f - 2.f * Room)) * Third;
	}

	/** Two lines beside the seal: the promise, and what is going on with it. */
	void DrawWords(FRPGArtPainter& Painter, const FRPGSwornView& View, int32 X, int32 Y, const FLinearColor& Color)
	{
		const bool bBroken = View.Oath.State == ERPGOathState::Broken;
		const bool bWarning = View.Oath.State == ERPGOathState::Warning;
		const int32 Width = FMath::Min(WordsWidth, X - 16);
		if (View.Words <= 0.01f || Width < 60)
		{
			return;
		}
		FString Below = View.Row->RuleText;
		if (bBroken)
		{
			Below = TEXT("Broken until the next fight");
		}
		else if (!bWarning && View.Oath.State == ERPGOathState::Kept && View.Oath.Fervour >= 3)
		{
			Below = View.Row->PowerText;
		}
		else if (!bWarning && View.Oath.State == ERPGOathState::Kept && View.Oath.Fervour >= 1)
		{
			Below = FString::Printf(TEXT("Kept in %d of %d fights"), View.Oath.KeptFights, View.Oath.FightsNeeded);
		}
		const int32 LineHeight = FRPGArtPainter::GetLineHeight(ERPGPixelFont::Text);
		const TArray<FString> Promise = FRPGArtPainter::WrapText(View.Row->Words, Width, ERPGPixelFont::Bold);
		const TArray<FString> Lines = FRPGArtPainter::WrapText(Below, Width);
		const int32 Right = X - 8;
		int32 LineY = Y + RPGHudPaint::SealSize / 2 + 2 - (Promise.Num() + Lines.Num()) * LineHeight / 2;

		Painter.SetOpacity(View.Words);
		Painter.Forged(TEXT("words_back"), static_cast<float>(X - 204), static_cast<float>(Y + RPGHudPaint::SealSize / 2 - 20));
		const FLinearColor Tone = bBroken ? FLinearColor(FColor(176, 160, 156)) : bWarning ? RPGArtColor::Red : FMath::Lerp(Color, RPGArtColor::White, 0.45f);
		for (const FString& Line : Promise)
		{
			Painter.Text(Line, Right, LineY, ERPGPixelFont::Bold, Tone, ERPGTextAlign::Right);
			LineY += LineHeight;
		}
		for (const FString& Line : Lines)
		{
			Painter.Text(Line, Right, LineY, ERPGPixelFont::Text, bWarning ? FLinearColor(FColor(255, 190, 170)) : RPGArtColor::Muted, ERPGTextAlign::Right);
			LineY += LineHeight;
		}
		Painter.SetOpacity(1.f);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// The player

void RPGHudPaint::DrawPlayer(FRPGArtPainter& Painter, const FRPGPlayerView& View, int32 X, int32 Y)
{
	using namespace RPGHudPaintPrivate;

	// A hit shakes it.
	X += FMath::RoundToInt32(FMath::Sin(View.Time * 75.f) * 1.6f * View.Hurt);
	const float HealthX = static_cast<float>(X + HealthCell.X);
	const float HealthY = static_cast<float>(Y + HealthCell.Y);
	const bool bLow = View.HealthPoints > 0 && View.HealthGoal < LowHealth;
	const float Pulse = 0.5f + 0.5f * FMath::Sin(View.Time * 6.f);
	const float FullX = static_cast<float>(X);
	const float FullY = static_cast<float>(Y);

	if (!Painter.HasForged())
	{
		// Without the art it still has to be possible to play.
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, HealthCell.W, HealthCell.H, RPGArtColor::Shadow);
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, FMath::RoundToInt32(HealthCell.W * View.Health), HealthCell.H, FLinearColor(FColor(190, 24, 30)));
		Painter.Rect(X + ResourceCell.X, Y + ResourceCell.Y, ResourceCell.W, ResourceCell.H, RPGArtColor::Shadow);
		Painter.Rect(X + ResourceCell.X, Y + ResourceCell.Y, FMath::RoundToInt32(ResourceCell.W * View.Pool), ResourceCell.H, RPGClasses::GetResourceColor(View.Resource) * 0.6f);
	}

	// The resource lies behind the medallion and the vessel of blood.
	DrawResource(Painter, View, X, Y);

	const FLinearColor Halo = View.LevelWon > 0.f ? Glow(RPGArtColor::Gold, View.LevelWon) : View.Healed > 0.f ? Glow(RPGArtColor::Green, 0.9f * View.Healed)
		: bLow ? Glow(RPGArtColor::Red, 0.35f + 0.65f * Pulse) : FLinearColor::Transparent;
	Painter.Forged(TEXT("player_glow"), FullX - 8.f, FullY - 8.f, Halo);
	Painter.Forged(TEXT("player_back"), FullX, FullY);

	// What was just lost runs out behind the blood, what is coming back goes ahead of it.
	const float End = HealthCell.W * View.Health;
	Painter.ForgedLoop(TEXT("health_trail"), HealthX, HealthY, View.Time, 3.5f, FLinearColor::White, FRPGForgedCut::Across(End, HealthCell.W * View.HealthTrail), 4);
	Painter.ForgedLoop(TEXT("health_trail"), HealthX, HealthY, View.Time, 3.5f, FLinearColor(0.45f, 1.f, 0.4f), FRPGForgedCut::Across(End, HealthCell.W * View.HealthGoal), 4);
	if (View.Health > 0.f)
	{
		Painter.ForgedLoop(TEXT("health_fill"), HealthX, HealthY, View.Time, bLow ? 10.f : 6.f, FLinearColor::White, FRPGForgedCut::Across(0.f, End));
		if (View.Health < 0.985f)
		{
			Painter.ForgedLoop(TEXT("health_front"), HealthX + End - LipInset, HealthY, View.Time, 7.f);
		}
	}
	const int32 Filled = FMath::RoundToInt32(End);
	Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, Filled, HealthCell.H, FLinearColor(1.f, 0.76f, 0.6f, FMath::Max(0.5f * View.Hurt, bLow ? 0.16f * Pulse : 0.f)));
	if (bLow)
	{
		Painter.Forged(TEXT("health_cracks"), HealthX, HealthY, Alpha(0.4f + 0.6f * (1.f - View.HealthGoal / LowHealth)));
	}
	if (View.ShieldPoints > 0)
	{
		// Ice on the glass, over as much health as it protects.
		const int32 Width = FMath::Clamp(FMath::RoundToInt32(HealthCell.W * View.Shield), 4, HealthCell.W);
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, Width, HealthCell.H, RPGArtColor::Frost.CopyWithNewOpacity(0.22f));
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Y, Width, 2, RPGArtColor::Frost.CopyWithNewOpacity(0.9f));
		Painter.Rect(X + HealthCell.X, Y + HealthCell.Bottom() - 2, Width, 2, RPGArtColor::Frost.CopyWithNewOpacity(0.9f));
		Painter.Rect(X + HealthCell.X + Width - 1, Y + HealthCell.Y, 1, HealthCell.H, RPGArtColor::Frost);
	}

	// Experience rises in the medallion.
	const FRPGForgedCut Risen = FRPGForgedCut::Down(OrbCell.H * (1.f - View.XP), static_cast<float>(OrbCell.H));
	Painter.ForgedLoop(TEXT("xp_fill"), static_cast<float>(X + OrbCell.X), static_cast<float>(Y + OrbCell.Y), View.Time, 5.f, FLinearColor::White, Risen);
	Painter.Forged(TEXT("player_frame"), FullX, FullY);

	// Letters.
	const FString Now = FString::FromInt(View.HealthPoints);
	const FString Most = FString::Printf(TEXT("/ %d"), View.MaxHealthPoints);
	const FString Ward = View.ShieldPoints > 0 ? FString::Printf(TEXT("+%d"), View.ShieldPoints) : FString();
	const int32 NowWidth = FRPGArtPainter::MeasureText(Now, ERPGPixelFont::Bold);
	const int32 MostWidth = FRPGArtPainter::MeasureText(Most);
	const int32 TextY = Y + HealthCell.Y + 4;
	const int32 TextX = X + HealthCell.CenterX() - (NowWidth + 5 + MostWidth) / 2;
	Painter.Text(Now, TextX, TextY, ERPGPixelFont::Bold, FLinearColor(bLow ? FColor(255, 186, 160) : FColor(255, 250, 236)));
	Painter.Text(Most, TextX + NowWidth + 5, TextY, ERPGPixelFont::Text, FLinearColor(FColor(236, 196, 180)));
	Painter.Text(Ward, TextX + NowWidth + MostWidth + 12, TextY, ERPGPixelFont::Bold, RPGArtColor::Frost);
	Painter.Text(FString::FromInt(View.PoolPoints), X + ResourceCell.CenterX(), Y + ResourceCell.Y + 3, ERPGPixelFont::Bold,
		FLinearColor(View.PoolNeeded > 0.f ? FColor(255, 150, 130) : FColor(255, 250, 236)), ERPGTextAlign::Center);
	Painter.Text(FString::FromInt(View.Level), X + MedallionX + 1, Y + MedallionY - 8, ERPGPixelFont::Title,
		FMath::Lerp(RPGArtColor::Cream, RPGArtColor::Gold, View.LevelWon), ERPGTextAlign::Center);
	Painter.Forged(TEXT("gold_back"), static_cast<float>(X + GoldX - 2), static_cast<float>(Y + GoldY - 1));
	Painter.Sprite(TEXT("item_Gold_16"), X + GoldX, Y + GoldY);
	Painter.Text(FText::AsNumber(View.Gold).ToString(), X + GoldX + 18, Y + GoldY + 4, ERPGPixelFont::Bold, FLinearColor(FColor(240, 200, 116)));
}

// ---------------------------------------------------------------------------------------------------------------------
// The sworn weapon

void RPGHudPaint::DrawSworn(FRPGArtPainter& Painter, const FRPGSwornView& View, int32 X, int32 Y)
{
	using namespace RPGHudPaintPrivate;

	const FRPGWandSlotView& Slot = View.Slot;
	const bool bOath = View.Row && View.Oath.State != ERPGOathState::None;
	const bool bBroken = bOath && View.Oath.State == ERPGOathState::Broken;
	const bool bWarning = bOath && View.Oath.State == ERPGOathState::Warning;
	const FLinearColor Color = bOath ? View.Row->Color : FLinearColor::White;
	const float Fervour = bOath && !bBroken ? FMath::Clamp(View.Fervour, 0.f, 3.f) : 0.f;
	const float Danger = bWarning ? FMath::Clamp(View.Oath.Danger, 0.f, 1.f) : 0.f;
	const bool bCooling = Slot.CooldownRemaining > 0.f;
	const float Flare = !bCooling && Slot.bHasWand ? 1.f - Rise(View.SinceReady, 0.f, FlareTime) : 0.f;
	const float Step = bOath ? 1.f - Rise(View.SinceStep, 0.f, 0.8f) : 0.f;

	// It trembles before it breaks.
	const float Tremble = bWarning ? Danger : bBroken ? 1.f - Rise(View.SinceBroken, 0.f, 0.35f) : 0.f;
	X += FMath::RoundToInt32(FMath::Sin(View.Time * 67.f) * 1.5f * Tremble);
	const float Left = static_cast<float>(X);
	const float Top = static_cast<float>(Y);

	const float Beat = 0.5f + 0.5f * FMath::Sin(View.Time * (bWarning ? 11.f : 3.f));
	const FLinearColor Light = bWarning ? Glow(FLinearColor(FColor(255, 70, 40)), 0.3f + 0.35f * Danger + 0.35f * Beat)
		: Step > 0.f ? Glow(Color, Step) : Fervour >= 1.f ? Glow(Color, (0.10f + 0.24f * Fervour) * (0.8f + 0.2f * Beat))
		: Flare > 0.f ? Glow(RPGWandArt::GetElementColor(Slot.Look.Element), 0.7f * Flare) : FLinearColor::Transparent;
	Painter.Forged(TEXT("seal_glow"), Left - 10.f, Top - 10.f, Light);
	Painter.Forged(TEXT("seal_back"), Left + HollowInset, Top + HollowInset);
	Painter.Forged(TEXT("seal_light"), Left + HollowInset, Top + HollowInset, Glow(Color, Fervour / 3.f));
	Painter.Forged(bBroken ? TEXT("seal_broken") : TEXT("seal"), Left, Top);

	// The embers of the fervour, ten for each step.
	const int32 Lit = FMath::Clamp(FMath::RoundToInt32(Fervour * BeadsPerStep), 0, Beads);
	for (int32 Index = 0; Index < Lit; ++Index)
	{
		const float Angle = GetBeadAngle(Index);
		const float BeadX = Left + FMath::RoundToInt32(SealCentre + BeadRadius * FMath::Cos(Angle)) - 5;
		const float BeadY = Top + FMath::RoundToInt32(SealCentre + BeadRadius * FMath::Sin(Angle)) - 5;
		Painter.Forged(FName(TEXT("bead"), Index + 1), BeadX, BeadY, Color);
		Painter.Forged(FName(TEXT("ember"), Index + 1), BeadX, BeadY, Alpha(0.55f + 0.4f * FMath::Sin(Index * 1.3f + View.Time * 5.f)));
	}
	if (bWarning)
	{
		Painter.Forged(TEXT("seal_cracks"), Left, Top, Alpha(0.3f + 0.7f * Danger));
	}

	if (Slot.bHasWand)
	{
		const float Remaining = bCooling ? FMath::Clamp(Slot.CooldownRemaining / FMath::Max(0.01f, Slot.CooldownTotal), 0.f, 1.f) : 0.f;
		const float Ready = !Slot.bEnoughMana ? 0.f : bCooling ? 0.5f * (1.f - Remaining) : FMath::Max(Flare, 0.78f + 0.16f * FMath::Sin(View.Time * 2.2f));
		RPGWandArt::DrawWand(Painter, Slot.Look, X + (SealSize - SwornPicture) / 2, Y + (SealSize - SwornPicture) / 2, SwornPicture, Ready,
			Slot.bEnoughMana ? FLinearColor::White : FLinearColor(FColor(150, 140, 146)));
		// The shadow of the cooldown drains out of the hollow.
		Painter.Forged(TEXT("seal_back"), Left + HollowInset, Top + HollowInset, FLinearColor(0.f, 0.f, 0.f, 0.6f), FRPGForgedCut::Down(HollowSize * (1.f - Remaining), static_cast<float>(HollowSize)));
		if (Slot.CooldownRemaining > 0.95f)
		{
			Painter.Text(FString::FromInt(FMath::CeilToInt32(Slot.CooldownRemaining)), X + SealSize / 2 + 1, Y + SealSize / 2 - 8, ERPGPixelFont::Title, RPGArtColor::Cream, ERPGTextAlign::Center);
		}
	}
	else
	{
		Painter.Sprite(TEXT("wand_ghost"), X + (SealSize - 40) / 2, Y + (SealSize - 40) / 2);
	}

	if (bBroken && View.SinceBroken < ShardTime)
	{
		// Splinters fly off and fall.
		for (int32 Index = 0; Index < 5; ++Index)
		{
			const float Angle = Index * 1.26f + 0.4f;
			const float Age = View.SinceBroken;
			Painter.Forged(FName(TEXT("shard"), Index + 1), Left + SealCentre - 6.f + FMath::Cos(Angle) * (30.f + 62.f * Age),
				Top + SealCentre - 6.f + FMath::Sin(Angle) * (30.f + 40.f * Age) + 150.f * Age * Age, Alpha(1.5f * (1.f - Age / ShardTime)));
		}
	}
	if (bOath)
	{
		const FString Name = TEXT("oath_") + View.Row->Id.ToString();
		Painter.Forged(FName(*(bBroken ? Name + TEXT("_broken") : Name)), Left - 1.f, Top - 1.f);
		DrawWords(Painter, View, X, Y, Color);
	}
	else if (Slot.Spell)
	{
		// Without a seal there is room for the emblem of the attack, as in the other places.
		Painter.SpellIcon(*Slot.Spell, X + 3, Y + 3, 16);
	}
	if (Slot.bHasWand)
	{
		RPGWandArt::DrawPrice(Painter, Slot, X + 66, Y + 57);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Enemies

void RPGHudPaint::DrawBoss(FRPGArtPainter& Painter, const FString& Name, int32 Middle, int32 Y, int32 Length, float Fraction, float Trail, float Time)
{
	using namespace RPGHudPaintPrivate;

	// The liquid is painted 288 long.
	Length = FMath::Clamp(Length / BossTile, 6, 18) * BossTile;
	const int32 Left = Middle - Length / 2;
	const float FillX = static_cast<float>(Left);
	const float FillY = static_cast<float>(Y + 8);
	const float End = Length * FMath::Clamp(Fraction, 0.f, 1.f);

	Painter.Rect(Left, Y + 8, Length, 10, FLinearColor(FColor(16, 5, 9)));
	Painter.Forged(TEXT("boss_trail"), FillX, FillY, FLinearColor::White, FRPGForgedCut::Across(End, Length * FMath::Clamp(Trail, 0.f, 1.f)));
	if (Painter.HasForged())
	{
		Painter.ForgedLoop(TEXT("boss_fill"), FillX, FillY, Time, 3.f, FLinearColor::White, FRPGForgedCut::Across(0.f, End), 4);
	}
	else
	{
		Painter.Rect(Left, Y + 8, FMath::RoundToInt32(End), 10, FLinearColor(FColor(190, 24, 30)));
	}
	if (Fraction > 0.01f && Fraction < 0.985f)
	{
		Painter.ForgedLoop(TEXT("boss_front"), FillX + End - LipInset, FillY, Time, 3.5f, FLinearColor::White, FRPGForgedCut(), 4);
	}
	Painter.Forged(TEXT("boss_glass"), FillX, FillY, FLinearColor::White, FRPGForgedCut::Across(0.f, static_cast<float>(Length)));
	for (int32 Tile = 0; Tile < Length; Tile += BossTile)
	{
		Painter.Forged(TEXT("boss_mid"), FillX + Tile, static_cast<float>(Y));
	}
	Painter.Forged(TEXT("boss_left"), FillX - BossCap, static_cast<float>(Y));
	Painter.Forged(TEXT("boss_right"), FillX + Length, static_cast<float>(Y));
	Painter.Forged(TEXT("boss_crest"), static_cast<float>(Middle - 46), static_cast<float>(Y - 27));
	Painter.Text(Name, Middle, Y + 30, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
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
