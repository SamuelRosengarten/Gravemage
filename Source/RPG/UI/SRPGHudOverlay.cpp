#include "UI/SRPGHudOverlay.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/RPGSettings.h"
#include "Loot/RPGInventoryComponent.h"
#include "Math/RandomStream.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGWandArt.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

/** Everything here is in art pixels, see RPGArtPainter.h. */
namespace RPGOverlayPrivate
{
	constexpr int32 WandCount = RPGWandBelt::SlotCount;
	/** The slots on a gamepad, as in RPGWandBeltComponent.cpp. */
	const TCHAR* const WandPadKeys[WandCount] = { TEXT("PadRT"), TEXT("PadRB"), TEXT("PadX"), TEXT("PadB"), TEXT("PadLB"), TEXT("PadLT") };
	constexpr int32 WandStep = RPGWandArt::SlotSize + 3;
	/** Smaller than the wands, and apart from them. */
	constexpr int32 PotionSlot = FRPGArtPainter::CellSize;
	/** Between the wands and the potion on either side. */
	constexpr int32 PotionGap = 14;
	constexpr int32 WandsWidth = WandCount * WandStep - 3;
	/** From the bottom of the screen to the top of the wands. The key plates stick out below. */
	constexpr int32 ToolbarHeight = 62;
	/** Key plates start this much above the lower edge of their slot. */
	constexpr int32 KeyPlateOverlap = 8;

	/** The player's block in the top left corner. Painted in Tools/UI/player.py, which has the same numbers. */
	constexpr FRPGArtRect HealthCell = { 50, 8, 178, 16 };
	constexpr FRPGArtRect ManaCell = { 50, 30, 124, 10 };
	/** The hollow of the medallion. Experience rises in it. */
	constexpr FRPGArtRect XPCell = { 10, 10, 33, 33 };
	constexpr int32 PlayerMargin = 8;
	/** How far the light sticks out of the block on each side. */
	constexpr int32 PlayerGlow = 4;

	constexpr float LowHealth = 0.35f;

	/** Lines of text at the top of the screen, whatever happens. */
	constexpr int32 MaxNoticeLines = 3;
	constexpr int32 NoticeWidth = 340;

	const TCHAR* const DeathLines[] =
	{
		TEXT("Your organs have been redistributed fairly."),
		TEXT("The slimes would like to thank you for dinner."),
		TEXT("Please collect your limbs at the entrance."),
		TEXT("Technically, most of you is still here."),
		TEXT("That was load-bearing blood.")
	};

	/** 1 at the start, then falls to 0 over Life seconds. For times that are renewed every frame. */
	float FadeOut(double Age, double Life)
	{
		return static_cast<float>(FMath::Clamp(1.0 - Age / Life, 0.0, 1.0));
	}

	/** Rises over In seconds, holds, then falls over the last Out seconds of Life. */
	float FadeInOut(double Age, double Life, double In, double Out)
	{
		if (Age < 0.0 || Age >= Life)
		{
			return 0.f;
		}
		return static_cast<float>(FMath::Clamp(FMath::Min(Age / In, (Life - Age) / Out), 0.0, 1.0));
	}

	/** Of the wands, which are in the middle of the screen. */
	FIntPoint GetToolbarOrigin(const FIntPoint& Screen)
	{
		return FIntPoint(Screen.X / 2 - WandsWidth / 2, Screen.Y - ToolbarHeight);
	}

	FIntPoint GetPlayerOrigin(const FIntPoint& Screen)
	{
		return FIntPoint(PlayerMargin, PlayerMargin);
	}

	/** 0 to 1. The bar and the edges of the screen beat together when the player is nearly dead. */
	float GetPulse(double Now)
	{
		return 0.5f + 0.5f * static_cast<float>(FMath::Sin(Now * 6.0));
	}

	FLinearColor Alpha(float Value)
	{
		return FLinearColor(1.f, 1.f, 1.f, Value);
	}
}

void SRPGHudOverlay::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	// Redrawn every frame, even when global invalidation is on.
	ForceVolatile(true);
}

FVector2D SRPGHudOverlay::ComputeDesiredSize(float LayoutScaleMultiplier) const
{
	return FVector2D::ZeroVector;
}

int32 SRPGHudOverlay::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	const ARPGHUD* Hud = HudPtr.Get();
	if (!Hud)
	{
		return LayerId;
	}

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	DrawVignette(Painter, *Hud);
	DrawNumbers(Painter, *Hud);
	DrawPlayer(Painter, *Hud);
	DrawWands(Painter, *Hud);
	DrawPotions(Painter, *Hud);
	DrawBoss(Painter, *Hud);
	DrawFeed(Painter, *Hud);
	DrawHint(Painter, *Hud);
	DrawAnnouncements(Painter, *Hud);
	DrawDeathScreen(Painter, *Hud);
	return Painter.GetLayer();
}

void SRPGHudOverlay::DrawVignette(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const URPGHealthComponent* Health = Hud.GetPlayerHealth();
	if (!Health)
	{
		return;
	}
	const double Now = Hud.GetRealTime();
	const float Danger = FMath::Clamp(1.f - Health->GetHealthFraction() / RPGOverlayPrivate::LowHealth, 0.f, 1.f);
	const float Pulse = 0.56f + 0.44f * RPGOverlayPrivate::GetPulse(Now);
	const float Hit = RPGOverlayPrivate::FadeInOut(Now - Hud.GetState().PlayerHitTime, 0.35, 0.02, 0.33);
	const float Strength = FMath::Clamp((Danger > 0.f ? 0.35f + 0.6f * Danger : 0.f) * Pulse + 0.4f * Hit, 0.f, 1.f);
	if (Strength <= 0.01f)
	{
		return;
	}

	const FIntPoint Size = Painter.GetSize();
	const FLinearColor Tint = RPGOverlayPrivate::Alpha(Strength);
	const FIntPoint Corner = Painter.GetSpriteSize(TEXT("vignette_tl"));
	const int32 Depth = Painter.GetSpriteSize(TEXT("vignette_t")).Y;
	Painter.Sprite(TEXT("vignette_tl"), 0, 0, Tint);
	Painter.Sprite(TEXT("vignette_tr"), Size.X - Corner.X, 0, Tint);
	Painter.Sprite(TEXT("vignette_bl"), 0, Size.Y - Corner.Y, Tint);
	Painter.Sprite(TEXT("vignette_br"), Size.X - Corner.X, Size.Y - Corner.Y, Tint);
	Painter.Tile(TEXT("vignette_t"), Corner.X, 0, Size.X - Corner.X * 2, Depth, Tint);
	Painter.Tile(TEXT("vignette_b"), Corner.X, Size.Y - Depth, Size.X - Corner.X * 2, Depth, Tint);
	Painter.Tile(TEXT("vignette_l"), 0, Corner.Y, Depth, Size.Y - Corner.Y * 2, Tint);
	Painter.Tile(TEXT("vignette_r"), Size.X - Depth, Corner.Y, Depth, Size.Y - Corner.Y * 2, Tint);
}

void SRPGHudOverlay::DrawNumbers(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const APlayerController* PC = Hud.GetOwningPlayerController();
	int32 ViewportX = 0;
	int32 ViewportY = 0;
	if (PC)
	{
		PC->GetViewportSize(ViewportX, ViewportY);
	}
	if (ViewportX <= 0 || ViewportY <= 0)
	{
		return;
	}

	const int32 Shown = URPGSettings::Get().DamageNumbers;
	const FIntPoint Size = Painter.GetSize();
	const double Now = Hud.GetRealTime();
	for (const FRPGHudState::FDamageNumber& Number : Hud.GetState().DamageNumbers)
	{
		if (Shown == 2 || (Shown == 1 && Number.Style != ERPGNumberStyle::Critical))
		{
			continue;
		}
		const double Age = Now - Number.StartTime;
		FVector2D Screen;
		if (Age < 0.0 || Age >= FRPGHudState::DamageNumberLife || !PC->ProjectWorldLocationToScreen(Number.Location, Screen))
		{
			continue;
		}

		const float Progress = static_cast<float>(Age / FRPGHudState::DamageNumberLife);
		const bool bGain = Number.Style == ERPGNumberStyle::Healing || Number.Style == ERPGNumberStyle::Mana;
		// Damage is thrown up and sideways, then pulled down like everything else that leaves an enemy. Gains float up.
		const float Sideways = Number.Drift * (bGain ? 6.f : 23.f) * Progress;
		const float Rise = bGain ? 26.f * Progress : 60.f * Progress - 40.f * Progress * Progress;
		const int32 X = FMath::RoundToInt32(static_cast<float>(Screen.X) / ViewportX * Size.X + Sideways);
		const int32 Y = FMath::RoundToInt32(static_cast<float>(Screen.Y) / ViewportY * Size.Y - Rise);

		FLinearColor Color = RPGArtColor::Cream;
		switch (Number.Style)
		{
		case ERPGNumberStyle::Critical: Color = RPGArtColor::Gold; break;
		case ERPGNumberStyle::OnPlayer: Color = RPGArtColor::Red; break;
		case ERPGNumberStyle::Healing: Color = RPGArtColor::Green; break;
		case ERPGNumberStyle::Mana: Color = RPGArtColor::Blue; break;
		default: break;
		}
		Color.A = FMath::Clamp((1.f - Progress) * 3.f, 0.f, 1.f);

		if (Number.Style == ERPGNumberStyle::Critical)
		{
			const int32 Width = FRPGArtPainter::MeasureText(Number.Text, ERPGPixelFont::Title);
			Painter.Text(Number.Text, X, Y - 16, ERPGPixelFont::Title, Color, ERPGTextAlign::Center);
			Painter.Text(TEXT("CRIT"), X + Width / 2 + 5, Y - 8, ERPGPixelFont::Text, RPGArtColor::Red.CopyWithNewOpacity(Color.A));
		}
		else
		{
			Painter.Text(Number.Text, X, Y - 8, ERPGPixelFont::Bold, Color, ERPGTextAlign::Center);
		}
	}
}

void SRPGHudOverlay::DrawPlayer(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const URPGHealthComponent* Health = Hud.GetPlayerHealth();
	const URPGStatsComponent* Stats = Hud.GetPlayerStats();
	if (!Health || !Stats)
	{
		return;
	}

	const FRPGHudState& State = Hud.GetState();
	const double Now = Hud.GetRealTime();
	const FIntPoint Origin = GetPlayerOrigin(Painter.GetSize());
	const auto Strip = [&Painter, &Origin](FName Fill, const FRPGArtRect& Cell, float From, float To, float Strength = 1.f)
	{
		const int32 Start = FMath::RoundToInt32(Cell.W * FMath::Clamp(From, 0.f, 1.f));
		const int32 End = FMath::RoundToInt32(Cell.W * FMath::Clamp(To, 0.f, 1.f));
		if (End > Start && Strength > 0.01f)
		{
			Painter.SpriteStretched(Fill, Origin.X + Cell.X + Start, Origin.Y + Cell.Y, End - Start, Cell.H, Alpha(Strength));
		}
		return End;
	};
	const auto Light = [&Painter, &Origin](const FRPGArtRect& Cell, int32 From, int32 Width, const FLinearColor& Color)
	{
		if (Width > 0 && Color.A > 0.01f)
		{
			Painter.Rect(Origin.X + Cell.X + From, Origin.Y + Cell.Y, Width, Cell.H, Color);
		}
	};
	// A bright line where the filled part ends.
	const auto Edge = [&Light](const FRPGArtRect& Cell, int32 End)
	{
		if (End > 1 && End < Cell.W)
		{
			Light(Cell, End - 1, 1, RPGArtColor::Cream.CopyWithNewOpacity(0.65f));
		}
	};

	const float HealthNow = Health->GetHealthFraction();
	const bool bLow = Health->IsAlive() && HealthNow < LowHealth;
	const float Pulse = GetPulse(Now);
	const float Hurt = FadeInOut(Now - State.PlayerHitTime, 0.25, 0.01, 0.22);
	const float Healed = FadeInOut(Now - State.HealTime, 0.7, 0.04, 0.55);
	const float Won = FadeInOut(Now - State.LevelFillTime, 1.8, 0.04, 1.2);

	// The light around the frame says what is going on, even in the corner of the eye.
	const FLinearColor Halo = Won > 0.f ? RPGArtColor::Gold.CopyWithNewOpacity(Won)
		: Healed > 0.f ? RPGArtColor::Green.CopyWithNewOpacity(Healed)
		: bLow ? RPGArtColor::Red.CopyWithNewOpacity(0.35f + 0.65f * Pulse) : FLinearColor::Transparent;
	if (Halo.A > 0.01f)
	{
		Painter.Sprite(TEXT("player_glow"), Origin.X - PlayerGlow, Origin.Y - PlayerGlow, Halo);
	}
	Painter.Sprite(TEXT("player_back"), Origin.X, Origin.Y);

	// Health: what was just lost, what is coming back, and what there is.
	Strip(TEXT("player_trail"), HealthCell, State.Health, State.HealthTrail);
	Strip(TEXT("player_gain"), HealthCell, State.Health, HealthNow);
	const int32 HealthEnd = Strip(TEXT("player_health"), HealthCell, 0.f, State.Health);
	if (bLow)
	{
		Strip(TEXT("player_health_low"), HealthCell, 0.f, State.Health, Pulse);
	}
	Light(HealthCell, 0, HealthEnd, FLinearColor(FColor(255, 226, 200)).CopyWithNewOpacity(FMath::Max(0.55f * Hurt, 0.15f * Healed)));
	Edge(HealthCell, HealthEnd);
	const bool bShield = Health->GetShield() >= 1.f;
	if (bShield)
	{
		// Encloses as much health as it protects.
		const int32 Width = FMath::Clamp(FMath::RoundToInt32(HealthCell.W * State.Shield), 4, HealthCell.W);
		const int32 Left = Origin.X + HealthCell.X;
		const int32 Top = Origin.Y + HealthCell.Y;
		Painter.SpriteStretched(TEXT("player_shield"), Left, Top, Width, 2);
		Painter.SpriteStretched(TEXT("player_shield"), Left, Top + HealthCell.H - 2, Width, 2);
		Painter.Rect(Left + Width - 2, Top, 2, HealthCell.H, RPGArtColor::Frost);
	}

	// Mana, and in red how much of it the wand in hand is short of.
	const float MaxMana = FMath::Max(1.f, Stats->GetMaxMana());
	const bool bShort = State.ManaNeeded > Stats->GetMana();
	if (bShort)
	{
		const float Refused = FadeOut(Now - State.ManaRefusedTime, 0.9);
		const int32 Needed = Strip(TEXT("player_missing"), ManaCell, State.Mana, State.ManaNeeded / MaxMana, FMath::Min(1.f, 0.6f + 0.4f * Refused));
		Light(ManaCell, FMath::Max(0, Needed - 2), 2, RPGArtColor::Cream.CopyWithNewOpacity(0.6f + 0.4f * Refused));
		Light(ManaCell, 0, Needed, RPGArtColor::Red.CopyWithNewOpacity(0.45f * Refused));
	}
	Edge(ManaCell, Strip(TEXT("player_mana"), ManaCell, 0.f, State.Mana));

	// Experience rises in the medallion. A won level fills it, flashes and sends a gleam over the health.
	const int32 XPHeight = FMath::RoundToInt32(XPCell.H * FMath::Clamp(State.XP, 0.f, 1.f));
	if (XPHeight > 0)
	{
		const int32 Top = Origin.Y + XPCell.Y + XPCell.H - XPHeight;
		Painter.SpriteStretched(TEXT("player_xp"), Origin.X + XPCell.X, Top, XPCell.W, XPHeight);
		Painter.Rect(Origin.X + XPCell.X, Top, XPCell.W, XPHeight, FLinearColor::White.CopyWithNewOpacity(0.5f * FadeOut(Now - State.XPGainTime, 0.6)));
	}
	Light(XPCell, 0, XPCell.W, RPGArtColor::Cream.CopyWithNewOpacity(0.7f * Won));
	const float Run = static_cast<float>((Now - State.LevelFillTime) / 0.7);
	if (Run >= 0.f && Run < 1.f)
	{
		const int32 X = HealthCell.X + FMath::RoundToInt32(Run * (HealthCell.W - Painter.GetSpriteSize(TEXT("player_sweep")).X));
		Painter.Sprite(TEXT("player_sweep"), Origin.X + X, Origin.Y + HealthCell.Y, RPGArtColor::Cream.CopyWithNewOpacity(0.8f * FMath::Min(1.f, 4.f * FMath::Min(Run, 1.f - Run))));
	}
	Painter.Sprite(TEXT("player_frame"), Origin.X, Origin.Y);

	// Letters lie over the frame.
	const int32 Middle = Origin.X + HealthCell.X + HealthCell.W / 2;
	const int32 HealthLine = Origin.Y + HealthCell.Y + 4;
	const FString HealthText = FString::Printf(TEXT("%d / %d"), FMath::CeilToInt(Health->GetHealth()), FMath::RoundToInt(Health->GetMaxHealth()));
	Painter.Text(HealthText, Middle, HealthLine, ERPGPixelFont::Bold, bLow ? FLinearColor(FColor(255, 176, 148)) : RPGArtColor::Cream, ERPGTextAlign::Center);
	if (bShield)
	{
		Painter.Text(FString::Printf(TEXT("+%d"), FMath::RoundToInt(Health->GetShield())),
			Middle + FRPGArtPainter::MeasureText(HealthText, ERPGPixelFont::Bold) / 2 + 7, HealthLine, ERPGPixelFont::Bold, RPGArtColor::Frost);
	}
	Painter.Text(FString::Printf(TEXT("%d / %d"), FMath::FloorToInt(Stats->GetMana()), FMath::RoundToInt(MaxMana)),
		Origin.X + ManaCell.X + ManaCell.W / 2, Origin.Y + ManaCell.Y + 1,
		ERPGPixelFont::Bold, FLinearColor(bShort ? FColor(255, 160, 140) : FColor(222, 236, 255)), ERPGTextAlign::Center);
	Painter.Text(FString::FromInt(State.LevelShown), Origin.X + XPCell.X + XPCell.W / 2 + 1, Origin.Y + XPCell.Y + 9, ERPGPixelFont::Title,
		FMath::Lerp(RPGArtColor::Cream, RPGArtColor::Gold, Won), ERPGTextAlign::Center);

	if (const URPGInventoryComponent* Inventory = Hud.GetPlayerInventory())
	{
		const FString Gold = FText::AsNumber(Inventory->GetGold()).ToString();
		// In the corner that the shorter mana bar leaves free.
		const int32 Left = Origin.X + ManaCell.X + ManaCell.W + 18;
		const int32 Top = Origin.Y + ManaCell.Y;
		Painter.Rect(Left, Top + 1, 22 + FRPGArtPainter::MeasureText(Gold, ERPGPixelFont::Bold), 14, FLinearColor(FColor(12, 9, 16)).CopyWithNewOpacity(0.6f));
		Painter.Sprite(TEXT("item_Gold_16"), Left, Top);
		Painter.Text(Gold, Left + 18, Top + 4, ERPGPixelFont::Bold, FLinearColor(FColor(224, 184, 104)));
	}
}

FRPGWandSlotView SRPGHudOverlay::GetWandSlot(const ARPGHUD& Hud, int32 Index)
{
	FRPGWandSlotView Slot;
	const IRPGSpellSource* Source = Hud.GetSpellSource();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	if (!Source || !Data || Index >= Source->GetSpellSlotCount())
	{
		return Slot;
	}

	const FRPGSpellSlotView View = Source->GetSpellSlot(Index);
	Slot.bLocked = !View.bUnlocked;
	Slot.UnlockLevel = View.UnlockLevel;
	const FRPGItemRow* Wand = View.bEmpty ? nullptr : Data->FindItem(View.WandId);
	if (!Wand)
	{
		return Slot;
	}

	Slot.bHasWand = true;
	Slot.ItemId = View.WandId;
	Slot.Spell = Data->FindSpell(View.SpellId);
	Slot.Look = FRPGWandLook::FromItem(*Wand, nullptr, Data);
	Slot.Look.SetElements(View.PrimaryElement, View.SecondaryElement);
	Slot.bEnoughMana = View.bEnoughMana;
	Slot.CooldownRemaining = View.CooldownRemaining;
	Slot.CooldownTotal = View.CooldownTotal;
	return Slot;
}

void SRPGHudOverlay::DrawWands(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const FIntPoint Origin = GetToolbarOrigin(Painter.GetSize());
	const double Now = Hud.GetRealTime();
	const float Time = static_cast<float>(FMath::Fmod(Now, 1000.0));
	const URPGShellComponent* Shell = Hud.GetShell();
	const bool bGamepad = Shell && Shell->IsUsingGamepad();
	for (int32 Index = 0; Index < WandCount; ++Index)
	{
		const int32 X = Origin.X + Index * WandStep;
		const float SinceReady = static_cast<float>(Now - Hud.GetState().WandReadyTimes[Index]);
		RPGWandArt::DrawSlot(Painter, GetWandSlot(Hud, Index), X, Origin.Y, Time, SinceReady);
		Painter.KeyPlate(bGamepad ? WandPadKeys[Index] : RPGWandBelt::GetKeyLabel(Index), X + RPGWandArt::SlotSize / 2,
			Origin.Y + RPGWandArt::SlotSize - KeyPlateOverlap);
	}
}

void SRPGHudOverlay::DrawPotions(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const URPGInventoryComponent* Inventory = Hud.GetPlayerInventory();
	if (!Inventory)
	{
		return;
	}
	const FIntPoint Origin = GetToolbarOrigin(Painter.GetSize());
	// The lower edges line up with the wands.
	const int32 Y = Origin.Y + RPGWandArt::SlotSize - PotionSlot;
	const float Cooldown = Inventory->GetPotionCooldownFraction();
	constexpr int32 PotionCount = 2;
	const int32 Lefts[PotionCount] = { Origin.X - PotionGap - PotionSlot, Origin.X + WandsWidth + PotionGap };
	const int32 Counts[PotionCount] = { Inventory->CountPotions(true), Inventory->CountPotions(false) };
	static const FName Pictures[PotionCount] = { TEXT("item_HealthPotion_32"), TEXT("item_ManaPotion_32") };
	const TCHAR* const Keys[PotionCount] = { TEXT("H"), TEXT("G") };

	for (int32 Index = 0; Index < PotionCount; ++Index)
	{
		const int32 X = Lefts[Index];
		const bool bAny = Counts[Index] > 0;
		Painter.Sprite(TEXT("slot_back"), X + 2, Y + 2);
		Painter.Sprite(Pictures[Index], X + 2, Y + 2, Alpha(bAny ? 1.f : 0.3f));
		if (bAny)
		{
			Painter.CooldownSweep(X + 2, Y + 2, Cooldown);
		}
		Painter.Sprite(bAny ? TEXT("cell_hover") : TEXT("cell"), X, Y);
		Painter.Text(FString::Printf(TEXT("x%d"), Counts[Index]), X + PotionSlot - 3, Y + 17, ERPGPixelFont::Bold,
			bAny ? RPGArtColor::Cream : RPGArtColor::Disabled, ERPGTextAlign::Right);
		Painter.KeyPlate(Keys[Index], X + PotionSlot / 2, Y + PotionSlot - KeyPlateOverlap);
	}
}

void SRPGHudOverlay::DrawBoss(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const FRPGHudState& State = Hud.GetState();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(State.Boss.Get());
	if (!Health)
	{
		return;
	}

	constexpr int32 Cap = 24;
	const FIntPoint Size = Painter.GetSize();
	const double Age = Hud.GetRealTime() - State.BossTime;
	const float Slide = static_cast<float>(FMath::Clamp(Age / 0.5, 0.0, 1.0));
	const int32 Top = FMath::RoundToInt32(-70.f * (1.f - Slide) * (1.f - Slide));
	const int32 Length = FMath::Clamp((Size.X - 240) / 16, 6, 17) * 16;
	const int32 Middle = Size.X / 2;

	// The bar fills up during the entrance.
	const float Shown = Health->GetHealthFraction() * static_cast<float>(FMath::Clamp((Age - 0.3) / 0.8, 0.0, 1.0));
	Painter.BossBar(Middle - Length / 2 - Cap, Top + 31, Length, Shown, Age > 1.2 ? State.BossTrail : 0.f);
	Painter.Sprite(TEXT("crest"), Middle - Painter.GetSpriteSize(TEXT("crest")).X / 2, Top + 3);
	Painter.Text(State.BossName, Middle, Top + 52, ERPGPixelFont::Bold, RPGArtColor::Cream, ERPGTextAlign::Center);
}

void SRPGHudOverlay::DrawFeed(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	if (!Data)
	{
		return;
	}
	constexpr int32 RowHeight = 20;
	const FIntPoint Size = Painter.GetSize();
	const double Now = Hud.GetRealTime();
	const TArray<FRPGHudState::FFeedEntry>& Feed = Hud.GetState().Feed;
	// Above the gold and the potion where they would meet.
	int32 Y = Size.Y - (Size.X < 900 ? 108 : 30);
	for (int32 Index = Feed.Num() - 1; Index >= 0; --Index)
	{
		const FRPGHudState::FFeedEntry& Entry = Feed[Index];
		const FRPGItemRow* Row = Data->FindItem(Entry.ItemId);
		if (!Row)
		{
			continue;
		}
		const FString Label = Entry.Count > 1 ? FString::Printf(TEXT("%s x%d"), *Row->DisplayName, Entry.Count) : Row->DisplayName;
		const FLinearColor Color = Row->Type == ERPGItemType::Gold ? RPGArtColor::Gold : RPGArtColor::Rarity(Row->Rarity);
		const int32 TextWidth = FRPGArtPainter::MeasureText(Label);
		const int32 Width = FMath::Max(150, TextWidth + 34);
		const int32 Right = Size.X - 6;
		Painter.SetOpacity(RPGOverlayPrivate::FadeInOut(Now - Entry.Time, FRPGHudState::FeedLife, 0.001, 0.8));
		Painter.SpriteStretched(TEXT("shade_right"), Right - Width, Y, Width, RowHeight);
		Painter.Rect(Right - 2, Y, 2, RowHeight, Color);
		Painter.Text(Label, Right - 7, Y + 6, ERPGPixelFont::Text, Color, ERPGTextAlign::Right);
		Painter.ItemIcon(*Row, Right - 28 - TextWidth, Y + 2, 16);
		Y -= RowHeight + 2;
	}
	Painter.SetOpacity(1.f);
}

void SRPGHudOverlay::DrawHint(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const URPGShellComponent* Shell = Hud.GetShell();
	const FRPGHintView Hint = Shell ? Shell->GetHint() : FRPGHintView();
	if (Hint.Alpha <= 0.f)
	{
		return;
	}

	constexpr int32 Gap = 3;
	const FString Text = Hint.Text.ToString();
	const int32 TextWidth = FRPGArtPainter::MeasureText(Text, ERPGPixelFont::Bold);
	int32 KeysWidth = 0;
	for (const FString& Key : Hint.Keys)
	{
		KeysWidth += FRPGArtPainter::MeasureKey(Key) + Gap;
	}
	KeysWidth += Hint.Keys.IsEmpty() ? 0 : 5;

	const FIntPoint Size = Painter.GetSize();
	const int32 Width = KeysWidth + TextWidth;
	const int32 Y = RPGOverlayPrivate::GetToolbarOrigin(Size).Y - 30;
	int32 X = Size.X / 2 - Width / 2;
	Painter.SetOpacity(Hint.Alpha);
	Painter.SpriteStretched(TEXT("shade"), Size.X / 2 - 160, Y - 6, 320, 26);
	for (const FString& Key : Hint.Keys)
	{
		const int32 KeyWidth = FRPGArtPainter::MeasureKey(Key);
		Painter.KeyPlate(Key, X + KeyWidth / 2, Y);
		X += KeyWidth + Gap;
	}
	// Turns green for a moment when it is done.
	Painter.Text(Text, Size.X / 2 + Width / 2, Y + 3, ERPGPixelFont::Bold, Hint.bDone ? RPGArtColor::Green : RPGArtColor::Cream, ERPGTextAlign::Right);
	Painter.SetOpacity(1.f);
}

void SRPGHudOverlay::DrawAnnouncements(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const FRPGHudState& State = Hud.GetState();
	const double Now = Hud.GetRealTime();
	const FIntPoint Size = Painter.GetSize();
	const int32 Middle = Size.X / 2;
	const int32 ZoneY = Size.Y / 4;

	const float ZoneAlpha = FadeInOut(Now - State.ZoneTime, FRPGHudState::ZoneCardLife, 0.5, 1.0);
	if (ZoneAlpha > 0.f)
	{
		const int32 NameWidth = FRPGArtPainter::MeasureText(State.ZoneName, ERPGPixelFont::Title);
		// Whole multiples of 160 keep the dither pattern even.
		const int32 ShadeWidth = NameWidth > 340 ? 640 : 480;
		Painter.SetOpacity(ZoneAlpha);
		Painter.SpriteStretched(TEXT("shade"), Middle - ShadeWidth / 2, ZoneY - 26, ShadeWidth, 88);
		Painter.Sprite(TEXT("splat_a"), Middle + NameWidth / 2 - 42, ZoneY - 14);
		Painter.Text(State.ZoneName, Middle, ZoneY, ERPGPixelFont::Title, RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.Flourish(Middle, ZoneY + 22);
		Painter.SetOpacity(1.f);
	}

	// One below the other, in the upper part of the screen, so that the mage and what surrounds them stay visible.
	int32 CardY = ZoneY + (ZoneAlpha > 0.f ? 58 : 0);
	const float LevelAlpha = FadeInOut(Now - State.LevelUpTime, FRPGHudState::LevelUpLife, 0.15, 0.8);
	if (LevelAlpha > 0.f)
	{
		Painter.SetOpacity(LevelAlpha);
		Painter.Text(FString::Printf(TEXT("LEVEL %d"), State.LevelReached), Middle, CardY, ERPGPixelFont::Title, RPGArtColor::Gold, ERPGTextAlign::Center);
		Painter.Text(TEXT("Your wounds close. Your robe stays ruined."), Middle, CardY + 24, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.SetOpacity(1.f);
		CardY += 44;
	}

	// The newest message always shows. Older ones only while there is room.
	const int32 LineHeight = FRPGArtPainter::GetLineHeight(ERPGPixelFont::Text) + 1;
	TArray<TPair<FString, float>, TInlineAllocator<MaxNoticeLines>> Lines;
	for (int32 Index = State.Notices.Num() - 1; Index >= 0; --Index)
	{
		const FRPGHudState::FNotice& Notice = State.Notices[Index];
		const TArray<FString> Wrapped = FRPGArtPainter::WrapText(Notice.Text, FMath::Min(NoticeWidth, Size.X - 40));
		if (Lines.Num() > 0 && Lines.Num() + Wrapped.Num() > MaxNoticeLines)
		{
			break;
		}
		const float NoticeAlpha = FadeInOut(Now - Notice.Time, FRPGHudState::NoticeLife, 0.12, 0.7);
		for (int32 Line = FMath::Min(Wrapped.Num(), MaxNoticeLines) - 1; Line >= 0; --Line)
		{
			Lines.Insert(TPair<FString, float>(Wrapped[Line], NoticeAlpha), 0);
		}
	}
	// At the upper edge, or below the name of a boss.
	int32 Y = State.Boss.IsValid() ? 74 : 28;
	if ((ZoneAlpha > 0.f || LevelAlpha > 0.f) && Y + MaxNoticeLines * LineHeight > ZoneY)
	{
		Y = CardY;
	}
	for (const TPair<FString, float>& Line : Lines)
	{
		Painter.Text(Line.Key, Middle, Y, ERPGPixelFont::Text, RPGArtColor::Cream.CopyWithNewOpacity(Line.Value), ERPGTextAlign::Center);
		Y += LineHeight;
	}
}

void SRPGHudOverlay::DrawDeathScreen(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const FRPGHudState& State = Hud.GetState();
	if (!State.bDead)
	{
		return;
	}
	const float Age = static_cast<float>(Hud.GetRealTime() - State.DeathTime);
	const FIntPoint Size = Painter.GetSize();
	const int32 Middle = Size.X / 2;
	Painter.Rect(0, 0, Size.X, Size.Y, FLinearColor(FColor(6, 0, 2)).CopyWithNewOpacity(FMath::Clamp(Age * 0.9f, 0.f, 0.72f)));

	// Blood runs down from the top of the screen, each stream at its own speed, below a curtain that hides where they start.
	static const FName Bodies[] = { TEXT("drip_body_0"), TEXT("drip_body_1"), TEXT("drip_body_2"), TEXT("drip_body_3") };
	static const FName Tips[] = { TEXT("drip_tip_0"), TEXT("drip_tip_1"), TEXT("drip_tip_2"), TEXT("drip_tip_3") };
	constexpr int32 StreamStep = 22;
	const int32 Seed = FMath::FloorToInt(static_cast<float>(FMath::Fmod(State.DeathTime, 10000.0)) * 10.f);
	const FRandomStream Random(Seed);
	const FIntPoint Curtain = Painter.GetSpriteSize(TEXT("curtain"));
	const int32 Level = FMath::RoundToInt32(Size.Y * 0.04f * FMath::Clamp(Age * 1.5f, 0.f, 1.f));
	const int32 CurtainY = Level - FMath::RoundToInt32(Curtain.Y * (1.f - FMath::Clamp(Age * 3.f, 0.f, 1.f)));
	for (int32 X = 0; X < Size.X + StreamStep; X += StreamStep)
	{
		const int32 Look = Random.RandRange(0, static_cast<int32>(UE_ARRAY_COUNT(Bodies)) - 1);
		const int32 StreamX = X + Random.RandRange(-6, 5);
		const float Target = Size.Y * (0.07f + 0.3f * FMath::Square(Random.FRand()));
		const float Speed = 0.6f + 1.2f * Random.FRand();
		const int32 Length = FMath::RoundToInt32(Target * (1.f - FMath::Exp(-Age * Speed)));
		if (Length > 0)
		{
			Painter.SpriteStretched(Bodies[Look], StreamX, 0, Painter.GetSpriteSize(Bodies[Look]).X, Length);
			Painter.Sprite(Tips[Look], StreamX, Length);
		}
	}
	Painter.Rect(0, 0, Size.X, CurtainY, FLinearColor(FColor(86, 10, 24)));
	Painter.Tile(TEXT("curtain"), 0, CurtainY, Size.X, Curtain.Y);

	// The words slam down into place.
	const float TitleAlpha = FMath::Clamp((Age - 0.25f) * 4.f, 0.f, 1.f);
	const FIntPoint Words = Painter.GetSpriteSize(TEXT("you_died"));
	const int32 TitleY = FMath::RoundToInt32(Size.Y * 0.36f - 80.f * FMath::Square(1.f - TitleAlpha));
	static const FName Splats[] = { TEXT("splat_a"), TEXT("splat_b"), TEXT("splat_c"), TEXT("splat_a") };
	Painter.SetOpacity(TitleAlpha);
	for (int32 Index = 0; Index < static_cast<int32>(UE_ARRAY_COUNT(Splats)); ++Index)
	{
		Painter.Sprite(Splats[Index], Middle - 170 + Index * 82, TitleY + 26 + (Index % 2) * 22);
	}
	if (Words.X > 0)
	{
		Painter.Sprite(TEXT("you_died"), Middle - Words.X / 2, TitleY);
	}
	else
	{
		Painter.Text(TEXT("YOU DIED"), Middle, TitleY + 20, ERPGPixelFont::Title, RPGArtColor::Red, ERPGTextAlign::Center, 2);
	}
	Painter.SetOpacity(FMath::Clamp((Age - 0.9f) * 2.f, 0.f, 1.f));
	Painter.Text(DeathLines[Seed % UE_ARRAY_COUNT(DeathLines)], Middle, TitleY + 98, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
	Painter.SetOpacity(1.f);
}
