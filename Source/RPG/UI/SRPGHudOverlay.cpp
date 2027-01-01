#include "UI/SRPGHudOverlay.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "GameFramework/PlayerController.h"
#include "Crafting/RPGWandCraft.h"
#include "Graphics/RPGSettings.h"
#include "Loot/RPGInventoryComponent.h"
#include "Math/RandomStream.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGHudPaint.h"
#include "UI/Art/RPGWandArt.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

/** Everything here is in art pixels, see RPGArtPainter.h. */
namespace RPGOverlayPrivate
{
	/** One weapon in its seal, and the potions beside it. */
	constexpr int32 PotionGap = 12;
	constexpr int32 PotionStep = RPGHudPaint::PotionSize + 4;
	constexpr int32 PotionsLeft = RPGHudPaint::SealSize + PotionGap;
	constexpr int32 ToolbarWidth = PotionsLeft + PotionStep + RPGHudPaint::PotionSize;
	/** From the bottom of the screen to the top of the seal. The key plates stick out below. */
	constexpr int32 ToolbarHeight = 90;
	/** The lower edges of all places are on one line, and the key plates on another. */
	constexpr int32 PotionsTop = 40;
	constexpr int32 KeysTop = 68;

	constexpr int32 PlayerMargin = 8;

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

	/** The corner of the seal. The toolbar is in the middle of the screen. */
	FIntPoint GetToolbarOrigin(const FIntPoint& Screen)
	{
		return FIntPoint(Screen.X / 2 - ToolbarWidth / 2, Screen.Y - ToolbarHeight);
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
	Painter.SetResource(RPGClasses::GetResource(Hud->GetOwningPawn()));
	DrawVignette(Painter, *Hud);
	DrawFoes(Painter, *Hud);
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
	const float Danger = FMath::Clamp(1.f - Health->GetHealthFraction() / RPGHudPaint::LowHealth, 0.f, 1.f);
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

void SRPGHudOverlay::DrawFoes(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	/** Enemies with at least this much health have a longer bar. */
	constexpr float EliteHealth = 400.f;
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
	const FIntPoint Size = Painter.GetSize();
	const double Now = Hud.GetRealTime();
	for (const FRPGHudState::FFoeBar& Bar : Hud.GetState().Foes)
	{
		const AActor* Foe = Bar.Actor.Get();
		const URPGHealthComponent* Health = URPGHealthComponent::Find(Foe);
		FVector2D Screen;
		if (!Health || !PC->ProjectWorldLocationToScreen(Foe->GetActorLocation() + FVector(0.0, 0.0, Foe->GetSimpleCollisionHalfHeight() * 1.45), Screen))
		{
			continue;
		}
		Painter.SetOpacity(RPGOverlayPrivate::FadeInOut(Now - Bar.Time, FRPGHudState::FoeBarLife, 0.001, 0.4));
		RPGHudPaint::DrawFoe(Painter, FMath::RoundToInt32(static_cast<float>(Screen.X) / ViewportX * Size.X), FMath::RoundToInt32(static_cast<float>(Screen.Y) / ViewportY * Size.Y),
			Health->GetMaxHealth() >= EliteHealth, Health->GetHealthFraction(), Bar.Trail);
	}
	Painter.SetOpacity(1.f);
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
		const bool bGain = Number.Style == ERPGNumberStyle::Healing || Number.Style == ERPGNumberStyle::Resource;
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
		case ERPGNumberStyle::Resource: Color = RPGClasses::GetResourceColor(RPGClasses::GetResource(Hud.GetOwningPawn())); break;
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
	const float MaxMana = Stats->GetMaxMana();
	const URPGInventoryComponent* Inventory = Hud.GetPlayerInventory();

	FRPGPlayerView View;
	View.Resource = Stats->GetResource();
	View.Time = static_cast<float>(FMath::Fmod(Now, 1000.0));
	View.Health = FMath::Clamp(State.Health, 0.f, 1.f);
	View.HealthGoal = Health->GetHealthFraction();
	View.HealthTrail = State.HealthTrail;
	View.Shield = State.Shield;
	View.Pool = FMath::Clamp(State.Mana, 0.f, 1.f);
	View.PoolNeeded = State.ManaNeeded > Stats->GetMana() ? State.ManaNeeded / MaxMana : 0.f;
	View.XP = FMath::Clamp(State.XP, 0.f, 1.f);
	View.HealthPoints = FMath::CeilToInt(Health->GetHealth());
	View.MaxHealthPoints = FMath::RoundToInt(Health->GetMaxHealth());
	View.ShieldPoints = Health->GetShield() >= 1.f ? FMath::RoundToInt(Health->GetShield()) : 0;
	View.PoolPoints = FMath::FloorToInt(Stats->GetMana());
	View.Level = State.LevelShown;
	View.Gold = Inventory ? Inventory->GetGold() : 0;
	View.Hurt = FadeInOut(Now - State.PlayerHitTime, 0.25, 0.01, 0.22);
	View.Healed = FadeInOut(Now - State.HealTime, 0.7, 0.04, 0.55);
	View.LevelWon = FadeInOut(Now - State.LevelFillTime, 1.8, 0.04, 1.2);
	View.Refused = FadeOut(Now - State.ManaRefusedTime, 0.9);
	View.Spent = FadeOut(Now - State.ManaSpentTime, 0.45);
	View.Gained = FadeOut(Now - State.ManaGainedTime, 0.4);
	RPGHudPaint::DrawPlayer(Painter, View, PlayerMargin, PlayerMargin);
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
	if (const URPGStatsComponent* Stats = Hud.GetPlayerStats())
	{
		Slot.bPlainBlows = Stats->AllowsPlainBlows();
		// Thirsty weapons are paid in blood, whose price is no part of the pool.
		const bool bBlood = Wand->Wand.Has(ERPGWandTrait::Blood);
		Slot.Cost = Slot.Spell && !bBlood ? FMath::RoundToInt32(Stats->GetPrice(RPGWandCraft::GetNumbers(*Wand, *Slot.Spell).Mana)) : 0;
		Slot.CostColor = RPGClasses::GetResourceColor(Stats->GetResource());
	}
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
	const FRPGHudState& State = Hud.GetState();
	const auto GetKey = [bGamepad](int32 Index) { const ERPGAction Action = RPGKeys::GetWeapon(Index); return FString(bGamepad ? RPGKeys::GetPadLabel(Action) : RPGKeys::GetCapLabel(Action)); };

	FRPGSwornView Sworn;
	Sworn.Slot = GetWandSlot(Hud, RPGWandBelt::Skill);
	Sworn.Oath = State.Oath;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	Sworn.Row = Data && !State.Oath.OathId.IsNone() ? Data->FindOath(State.Oath.OathId) : nullptr;
	Sworn.Time = Time;
	Sworn.Fervour = State.Fervour;
	Sworn.SinceReady = static_cast<float>(Now - State.WandReadyTimes[RPGWandBelt::Skill]);
	Sworn.SinceStep = static_cast<float>(Now - State.OathStepTime);
	Sworn.SinceBroken = static_cast<float>(Now - State.OathBrokenTime);
	// A warning stays for as long as it lasts.
	Sworn.Words = State.Oath.State == ERPGOathState::Warning ? 1.f : FadeInOut(Now - State.OathWordsTime, FRPGHudState::WordsLife, 0.15, 0.8);
	RPGHudPaint::DrawSworn(Painter, Sworn, Origin.X, Origin.Y);
	Painter.KeyPlate(GetKey(RPGWandBelt::Skill), Origin.X + RPGHudPaint::SealSize / 2, Origin.Y + KeysTop + 2);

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
	const int32 Y = Origin.Y + PotionsTop;
	const float Cooldown = Inventory->GetPotionCooldownFraction();
	constexpr int32 PotionCount = 2;
	const int32 Counts[PotionCount] = { Inventory->CountPotions(true), Inventory->CountPotions(false) };
	const URPGShellComponent* Shell = Hud.GetShell();
	const bool bGamepad = Shell && Shell->IsUsingGamepad();
	static const ERPGAction Actions[PotionCount] = { ERPGAction::HealthPotion, ERPGAction::ManaPotion };
	// In the order of ERPGResource.
	static const FName Pictures[] = { TEXT("item_ManaPotion_32"), TEXT("item_FuryPotion_32"), TEXT("item_ResolvePotion_32"), TEXT("item_EnergyPotion_32") };
	const int32 Resource = FMath::Clamp(static_cast<int32>(RPGClasses::GetResource(Hud.GetOwningPawn())), 0, static_cast<int32>(UE_ARRAY_COUNT(Pictures)) - 1);

	for (int32 Index = 0; Index < PotionCount; ++Index)
	{
		const int32 X = Origin.X + PotionsLeft + Index * PotionStep;
		const bool bAny = Counts[Index] > 0;
		Painter.Sprite(TEXT("slot_back"), X + 2, Y + 2);
		Painter.Sprite(Index == 0 ? FName(TEXT("item_HealthPotion_32")) : Pictures[Resource], X + 2, Y + 2, Alpha(bAny ? 1.f : 0.3f));
		if (bAny)
		{
			Painter.CooldownSweep(X + 2, Y + 2, Cooldown);
		}
		Painter.Forged(bAny ? TEXT("potion_on") : TEXT("potion_off"), static_cast<float>(X), static_cast<float>(Y));
		Painter.Text(FString::Printf(TEXT("x%d"), Counts[Index]), X + RPGHudPaint::PotionSize - 3, Y + 17, ERPGPixelFont::Bold,
			bAny ? RPGArtColor::Cream : RPGArtColor::Disabled, ERPGTextAlign::Right);
		// Potions have no button unless the player gave them one.
		const bool bButton = bGamepad && RPGKeys::GetPad(Actions[Index]).IsValid();
		Painter.KeyPlate(bButton ? RPGKeys::GetPadLabel(Actions[Index]) : RPGKeys::GetCapLabel(Actions[Index]), X + RPGHudPaint::PotionSize / 2, Origin.Y + KeysTop);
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

	const FIntPoint Size = Painter.GetSize();
	const double Age = Hud.GetRealTime() - State.BossTime;
	const float Slide = static_cast<float>(FMath::Clamp(Age / 0.5, 0.0, 1.0));
	const int32 Top = FMath::RoundToInt32(-80.f * (1.f - Slide) * (1.f - Slide));
	// The bar fills up during the entrance.
	const float Shown = Health->GetHealthFraction() * static_cast<float>(FMath::Clamp((Age - 0.3) / 0.8, 0.0, 1.0));
	// Between the player's block on the left and the same room on the right.
	const int32 Length = FMath::Min(272, Size.X - 2 * 320);
	RPGHudPaint::DrawBoss(Painter, State.BossName, Size.X / 2, Top + 30, Length, Shown, Age > 1.2 ? State.BossTrail : 0.f,
		static_cast<float>(FMath::Fmod(Hud.GetRealTime(), 1000.0)));
}

void SRPGHudOverlay::DrawFeed(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	if (!Data)
	{
		return;
	}
	constexpr int32 RowHeight = 20;
	const ERPGResource Resource = RPGClasses::GetResource(Hud.GetOwningPawn());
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
		const FString Name = RPGClasses::NameResource(Row->DisplayName, Resource);
		const FString Label = Entry.Count > 1 ? FString::Printf(TEXT("%s x%d"), *Name, Entry.Count) : Name;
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
	const int32 Y = RPGOverlayPrivate::GetToolbarOrigin(Size).Y - 28;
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
	int32 Y = State.Boss.IsValid() ? 78 : 28;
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
