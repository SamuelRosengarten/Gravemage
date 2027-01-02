#include "UI/SRPGHudOverlay.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Crafting/RPGWandCraft.h"
#include "Graphics/RPGSettings.h"
#include "Loot/RPGInventoryComponent.h"
#include "Math/RandomStream.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Art/RPGHudPaint.h"
#include "UI/Art/RPGNightPaint.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellComponent.h"

/** Everything here is in units, see RPGArtPainter.h. */
namespace RPGOverlayPrivate
{
	/** The block of the player is smaller than what it was sculpted for, so that it leaves room for the game. */
	constexpr float PlayerZoom = 0.8f;
	constexpr int32 PlayerMargin = 6;

	/** Lines of text at the top of the screen, whatever happens. */
	constexpr int32 MaxNoticeLines = 3;
	constexpr int32 NoticeWidth = 420;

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

	/** The clock of an event is in the middle, or beside the player's block where the screen is narrow. */
	int32 GetClockMiddle(const FIntPoint& Screen)
	{
		return FMath::Max(Screen.X / 2, 372);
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

	{
		FRPGArtPainter Below(OutDrawElements, AllottedGeometry, LayerId);
		DrawVignette(Below, *Hud);
		DrawFoes(Below, *Hud);
		DrawNumbers(Below, *Hud);
		LayerId = Below.GetLayer();
	}
	{
		const RPGLetters::FKeepScale Keep;
		FRPGArtPainter Block(OutDrawElements, AllottedGeometry, LayerId, RPGOverlayPrivate::PlayerZoom);
		DrawPlayer(Block, *Hud);
		LayerId = Block.GetLayer();
	}
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	Painter.SetResource(RPGClasses::GetResource(Hud->GetOwningPawn()));
	DrawBoss(Painter, *Hud);
	DrawFeed(Painter, *Hud);
	DrawHint(Painter, *Hud);
	DrawFire(Painter, *Hud);
	DrawNight(Painter, *Hud);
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
	Painter.SpriteStretched(TEXT("vignette"), 0.f, 0.f, Size.X + 1.f, Size.Y + 1.f, Tint);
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
		const int32 Middle = FMath::RoundToInt32(static_cast<float>(Screen.X) / ViewportX * Size.X);
		const int32 Top = FMath::RoundToInt32(static_cast<float>(Screen.Y) / ViewportY * Size.Y);
		RPGHudPaint::DrawFoe(Painter, Middle, Top, Health->GetMaxHealth() >= EliteHealth, Health->GetHealthFraction(), Bar.Trail,
			Hud.GetStrain(Foe), static_cast<float>(FMath::Fmod(Now, 1000.0)));
		// Wanderers have a name.
		const IRPGCampMember* Member = Cast<IRPGCampMember>(Foe);
		const FString Title = Member ? Member->GetTitle() : FString();
		if (!Title.IsEmpty())
		{
			Painter.Text(Title, Middle, Top - 11, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
		}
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
			Painter.Forged(TEXT("splat"), X - 30.f, Y - 23.f, FLinearColor::White.CopyWithNewOpacity(Color.A));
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

	FRPGPlayerView View;
	View.Resource = Stats->GetResource();
	View.Time = static_cast<float>(FMath::Fmod(Now, 1000.0));
	View.Health = FMath::Clamp(State.Health, 0.f, 1.f);
	View.HealthGoal = Health->GetHealthFraction();
	View.HealthTrail = State.HealthTrail;
	View.Shield = State.Shield;
	View.Pool = FMath::Clamp(State.Mana, 0.f, 1.f);
	View.XP = FMath::Clamp(State.XP, 0.f, 1.f);
	View.HealthPoints = FMath::CeilToInt(Health->GetHealth());
	View.MaxHealthPoints = FMath::RoundToInt(Health->GetMaxHealth());
	View.ShieldPoints = Health->GetShield() >= 1.f ? FMath::RoundToInt(Health->GetShield()) : 0;
	View.PoolPoints = FMath::FloorToInt(Stats->GetMana());
	View.Level = State.LevelShown;
	View.Hurt = FadeInOut(Now - State.PlayerHitTime, 0.25, 0.01, 0.22);
	View.SinceHurt = static_cast<float>(Now - State.PlayerHitTime);
	View.Healed = FadeInOut(Now - State.HealTime, 0.7, 0.04, 0.55);
	View.LevelWon = FadeInOut(Now - State.LevelFillTime, 1.8, 0.04, 1.2);
	View.Refused = FadeOut(Now - State.ManaRefusedTime, 0.9);
	View.Spent = FadeOut(Now - State.ManaSpentTime, 0.45);
	View.Gained = FadeOut(Now - State.ManaGainedTime, 0.4);
	FillAttack(View, Hud);
	FillBody(View, Hud);
	FillArt(View, Hud);
	RPGHudPaint::DrawPlayer(Painter, View, PlayerMargin, PlayerMargin);
}

void SRPGHudOverlay::FillAttack(FRPGPlayerView& View, const ARPGHUD& Hud)
{
	const IRPGSpellSource* Source = Hud.GetSpellSource();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	const URPGStatsComponent* Stats = Hud.GetPlayerStats();
	if (!Source || !Data || !Stats || RPGWandBelt::Skill >= Source->GetSpellSlotCount())
	{
		return;
	}
	const FRPGSpellSlotView Slot = Source->GetSpellSlot(RPGWandBelt::Skill);
	const FRPGItemRow* Weapon = Slot.bEmpty || !Slot.bUnlocked ? nullptr : Data->FindItem(Slot.WandId);
	const FRPGSpellRow* Spell = Weapon ? Data->FindSpell(Slot.SpellId) : nullptr;
	if (!Spell)
	{
		return;
	}

	View.bHasAttack = true;
	View.bWeak = !Slot.bEnoughMana;
	// Thirsty weapons are paid in blood, whose price is no part of the pool.
	const bool bBlood = Weapon->Wand.Has(ERPGWandTrait::Blood);
	View.Price = bBlood ? 0.f : Stats->GetPrice(RPGWandCraft::GetNumbers(*Weapon, *Spell).Mana) / Stats->GetMaxMana();
	View.Ready = Slot.CooldownRemaining > 0.f ? FMath::Clamp(1.f - Slot.CooldownRemaining / FMath::Max(0.01f, Slot.CooldownTotal), 0.f, 0.999f) : 1.f;
	View.SinceReady = static_cast<float>(Hud.GetRealTime() - Hud.GetState().AttackReadyTime);
	const URPGShellComponent* Shell = Hud.GetShell();
	const ERPGAction Action = RPGKeys::GetWeapon(RPGWandBelt::Skill);
	View.AttackKey = Shell && Shell->IsUsingGamepad() ? RPGKeys::GetPadLabel(Action) : RPGKeys::GetCapLabel(Action);
}

void SRPGHudOverlay::FillArt(FRPGPlayerView& View, const ARPGHUD& Hud)
{
	constexpr double RefusedSeconds = 0.5;
	const APawn* Pawn = Hud.GetOwningPawn();
	const IRPGArtSource* Source = nullptr;
	for (const UActorComponent* Component : Pawn ? Pawn->GetComponents() : TSet<UActorComponent*>())
	{
		Source = Source ? Source : Cast<IRPGArtSource>(Component);
		if (const IRPGClassSource* Class = Cast<IRPGClassSource>(Component))
		{
			View.ClassId = Class->GetClassId();
		}
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	if (!Source || !Data)
	{
		return;
	}
	View.Art = Source->GetArt();
	const FRPGArtRow* Way = Data->FindArtRow(View.Art.Path);
	const FRPGArtRow* Art = Way ? Way : Data->FindArtRow(View.Art.ArtId);
	View.ArtColor = Art ? Art->Color : FLinearColor::White;
	View.ArtRefused = RPGOverlayPrivate::FadeOut(Hud.GetRealTime() - View.Art.RefusedAt, RefusedSeconds);
	const URPGShellComponent* Shell = Hud.GetShell();
	View.ArtKey = Shell && Shell->IsUsingGamepad() ? RPGKeys::GetPadLabel(ERPGAction::Art) : RPGKeys::GetCapLabel(ERPGAction::Art);
}

void SRPGHudOverlay::FillBody(FRPGPlayerView& View, const ARPGHUD& Hud)
{
	const FRPGHudState& State = Hud.GetState();
	const double Now = Hud.GetWorld()->GetTimeSeconds();
	View.Stamina = FMath::Clamp(State.Stamina, 0.f, 1.f);
	View.StaminaTrail = State.StaminaTrail;
	if (const IRPGBodySource* Source = Hud.GetBodySource())
	{
		const FRPGBodyView Body = Source->GetBodyView();
		View.StaminaRefused = RPGOverlayPrivate::FadeOut(Now - Body.RefusedAt, 0.5);
		View.bExhausted = Body.bExhausted;
		View.Strain = Body.bBroken ? 1.f : FMath::Clamp(1.f - Body.Posture, 0.f, 1.f);
	}

	const IRPGFlaskSource* Source = Hud.GetFlaskSource();
	const URPGShellComponent* Shell = Hud.GetShell();
	static const ERPGAction Actions[FRPGPlayerView::FlaskCount] = { ERPGAction::HealthPotion, ERPGAction::ManaPotion };
	for (int32 Index = 0; Source && Index < FRPGPlayerView::FlaskCount; ++Index)
	{
		const FRPGFlaskView From = Source->GetFlask(Index == 0);
		FRPGPlayerView::FFlask& Flask = View.Flasks[Index];
		Flask.Sips = From.Sips;
		Flask.Most = From.MostSips;
		Flask.Drinking = From.Drinking;
		Flask.Refused = RPGOverlayPrivate::FadeOut(Now - From.RefusedAt, 0.5);
		// A flask has no button unless the player gave it one.
		const bool bButton = Shell && Shell->IsUsingGamepad() && RPGKeys::GetPad(Actions[Index]).IsValid();
		Flask.Key = bButton ? RPGKeys::GetPadLabel(Actions[Index]) : RPGKeys::GetCapLabel(Actions[Index]);
	}
	View.Blood = FMath::RoundToInt32(FMath::Max(0.f, State.BloodShown));
	View.BloodGained = RPGOverlayPrivate::FadeOut(Hud.GetRealTime() - State.BloodTime, 0.6);
}

void SRPGHudOverlay::DrawFire(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const IRPGFireSource* Source = Hud.GetFireSource();
	const FRPGFireView Fire = Source ? Source->GetFireView() : FRPGFireView();
	if (!Fire.bAtFire)
	{
		return;
	}
	// Fixed keys, see URPGShellComponent::HandleActionKey.
	const bool bPad = Hud.GetShell() && Hud.GetShell()->IsUsingGamepad();
	const FString Key = bPad ? FString(TEXT("Up")) : RPGKeys::GetShortLabel(EKeys::Enter);
	const FString Words = Fire.bCanAfford ? TEXT("Watchfire: you can grow stronger") : TEXT("Watchfire");
	const float KeyWidth = static_cast<float>(FRPGArtPainter::MeasureKey(Key));
	const float Width = KeyWidth + 8.f + FRPGArtPainter::MeasureText(Words, ERPGPixelFont::Name);
	const FIntPoint Size = Painter.GetSize();
	// Above the line of the hints.
	const float Y = Size.Y - 66.f;
	const float Left = (Size.X - Width) * 0.5f;
	RPGAltar::Soot(Painter, Size.X * 0.5f, Y + 2.f, Width * 1.5f);
	Painter.KeyPlate(Key, Left + KeyWidth * 0.5f, Y);
	Painter.Text(Words, Left + KeyWidth + 8.f, Y + 2.f, ERPGPixelFont::Name, Fire.bCanAfford ? RPGArtColor::Gold : RPGArtColor::Cream);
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
	const int32 Length = FMath::Min(288, Size.X - 2 * 296);
	const int32 Middle = FMath::Max(Size.X / 2, 302 + FMath::Max(Length, 96) / 2);
	RPGHudPaint::DrawBoss(Painter, State.BossName, Middle, Top + 26, Length, Shown, Age > 1.2 ? State.BossTrail : 0.f, Hud.GetStrain(State.Boss.Get()),
		static_cast<float>(FMath::Fmod(Hud.GetRealTime(), 1000.0)), State.BossFace);
}

void SRPGHudOverlay::DrawFeed(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(&Hud);
	if (!Data)
	{
		return;
	}
	constexpr float RowStep = 38.f;
	constexpr float Side = 32.f;
	const ERPGResource Resource = RPGClasses::GetResource(Hud.GetOwningPawn());
	const FIntPoint Size = Painter.GetSize();
	const double Now = Hud.GetRealTime();
	const TArray<FRPGHudState::FFeedEntry>& Feed = Hud.GetState().Feed;
	float Y = Size.Y - 44.f;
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
		const float Width = FMath::Max(150.f, FRPGArtPainter::MeasureText(Label, ERPGPixelFont::Name) + 62.f);
		const double Age = Now - Entry.Time;
		// It slides in from the edge of the screen.
		const float X = Size.X - 10.f - Width + 46.f * FMath::Square(1.f - FMath::Clamp(static_cast<float>(Age / 0.18), 0.f, 1.f));
		const float Inset = RPGAltar::GetSlotInset(Side);
		Painter.SetOpacity(RPGOverlayPrivate::FadeInOut(Age, FRPGHudState::FeedLife, 0.1, 0.8));
		RPGAltar::Soot(Painter, X + Width * 0.62f, Y + 13.f, Width * 1.5f, 0.9f);
		// A flash while it is new
		Painter.Light(X + 18.f, Y + 17.f, 34.f, Color, 0.35f + 0.5f * FMath::Exp(static_cast<float>(-4.0 * Age)));
		RPGAltar::Slot(Painter, X + 2.f, Y + 1.f, Side, Row->Rarity);
		Painter.ItemIcon(*Row, X + 2.f + Inset, Y + 1.f + Inset, Side - 2.f * Inset);
		Painter.Text(Label, X + 44.f, Y + 12.f, ERPGPixelFont::Name, Color);
		Painter.Rect(X + 44.f, Y + 27.f, Width - 54.f, 0.6f, Color.CopyWithNewOpacity(0.55f));
		Y -= RowStep;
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
	const int32 TextWidth = FRPGArtPainter::MeasureText(Text, ERPGPixelFont::Name);
	int32 KeysWidth = 0;
	for (const FString& Key : Hint.Keys)
	{
		KeysWidth += FRPGArtPainter::MeasureKey(Key) + Gap;
	}
	KeysWidth += Hint.Keys.IsEmpty() ? 0 : 5;

	const FIntPoint Size = Painter.GetSize();
	const int32 Width = KeysWidth + TextWidth;
	const int32 Y = Size.Y - 40;
	int32 X = Size.X / 2 - Width / 2;
	Painter.SetOpacity(Hint.Alpha);
	// Twice, because the fight goes on behind it.
	RPGAltar::Soot(Painter, Size.X * 0.5f, Y + 2.f, Width * 1.5f + 40.f);
	RPGAltar::Soot(Painter, Size.X * 0.5f, Y + 2.f, Width * 1.5f + 40.f, 0.6f);
	for (const FString& Key : Hint.Keys)
	{
		const int32 KeyWidth = FRPGArtPainter::MeasureKey(Key);
		Painter.KeyPlate(Key, X + KeyWidth / 2, Y);
		X += KeyWidth + Gap;
	}
	// Turns green for a moment when it is done.
	Painter.Text(Text, Size.X / 2 + Width / 2, Y + 2, ERPGPixelFont::Name, Hint.bDone ? RPGArtColor::Green : RPGArtColor::Cream, ERPGTextAlign::Right);
	Painter.SetOpacity(1.f);
}

void SRPGHudOverlay::DrawNight(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	const FRPGHudState& State = Hud.GetState();
	if (State.NightShown <= 0.f)
	{
		return;
	}
	const double Now = Hud.GetRealTime();
	const FIntPoint Size = Painter.GetSize();
	FRPGNightClockView View;
	View.Event = State.Night;
	View.Time = static_cast<float>(FMath::Fmod(Now, 1000.0));
	View.Shown = State.NightShown;
	View.SinceCount = static_cast<float>(Now - State.NightCountTime);
	RPGNightPaint::DrawClock(Painter, View, RPGOverlayPrivate::GetClockMiddle(Size));

	// Where it is, while that is out of sight.
	const APlayerController* PC = Hud.GetOwningPlayerController();
	const APawn* Pawn = Hud.GetOwningPawn();
	int32 ViewportX = 0;
	int32 ViewportY = 0;
	if (PC)
	{
		PC->GetViewportSize(ViewportX, ViewportY);
	}
	if (State.Night.bEverywhere || !Pawn || ViewportX <= 0 || ViewportY <= 0)
	{
		return;
	}
	constexpr float Inset = 20.f;
	FVector2D Screen;
	if (PC->ProjectWorldLocationToScreen(FVector(State.Night.At, 0.0), Screen))
	{
		const FVector2f Seen(static_cast<float>(Screen.X) / ViewportX * Size.X, static_cast<float>(Screen.Y) / ViewportY * Size.Y);
		if (Seen.X > Inset && Seen.Y > Inset && Seen.X < Size.X - Inset && Seen.Y < Size.Y - Inset)
		{
			return;
		}
	}
	const FVector2D Away = State.Night.At - FVector2D(Pawn->GetActorLocation());
	// The camera never turns: +X of the world is up the screen and +Y is right.
	const FVector2f Way = FVector2f(static_cast<float>(Away.Y), static_cast<float>(-Away.X)).GetSafeNormal();
	if (Way.IsZero())
	{
		return;
	}
	constexpr float Edge = 34.f;
	const FVector2f Half(0.5f * Size.X - Edge, 0.5f * Size.Y - Edge);
	const float Reach = FMath::Min(Half.X / FMath::Max(0.001f, FMath::Abs(Way.X)), Half.Y / FMath::Max(0.001f, FMath::Abs(Way.Y)));
	FVector2f At = FVector2f(0.5f * Size.X, 0.5f * Size.Y) + Way * Reach;
	// Not over the player's block, and not over the clock.
	if (At.X < 276.f && At.Y < 118.f)
	{
		if (At.X < At.Y)
		{
			At.Y = 118.f;
		}
		else
		{
			At.X = 276.f;
		}
	}
	if (FMath::Abs(At.X - RPGOverlayPrivate::GetClockMiddle(Size)) < 190.f && At.Y < 116.f)
	{
		At.Y = 116.f;
	}
	Painter.SetOpacity(State.NightShown);
	RPGNightPaint::DrawPointer(Painter, State.Night.Color, At, Way, FMath::RoundToInt32(Away.Size() / 100.0), View.Time);
	Painter.SetOpacity(1.f);
}

void SRPGHudOverlay::DrawAnnouncements(FRPGArtPainter& Painter, const ARPGHUD& Hud) const
{
	using namespace RPGOverlayPrivate;

	const FRPGHudState& State = Hud.GetState();
	const double Now = Hud.GetRealTime();
	const FIntPoint Size = Painter.GetSize();
	const int32 Middle = Size.X / 2;
	const float Time = static_cast<float>(FMath::Fmod(Now, 1000.0));

	// One below the other, in the upper part of the screen, so that the player and what surrounds them stay visible.
	const float MomentAge = static_cast<float>(Now - State.NightBeginTime);
	const float EndAge = static_cast<float>(Now - State.NightEndTime);
	const float SignAge = static_cast<float>(Now - State.SignTime);
	const bool bMoment = State.bNightRuns && MomentAge < RPGNightPaint::MomentLife;
	const bool bEnd = EndAge < RPGNightPaint::EndLife;
	const bool bSign = SignAge < RPGNightPaint::GetLife(State.Sign.Kind);
	const int32 CardsTop = Size.Y / 4 - (bMoment || bEnd || bSign ? 40 : 0);
	int32 CardY = CardsTop;
	if (bMoment)
	{
		RPGNightPaint::DrawMoment(Painter, State.Night, Middle, CardY, MomentAge);
		CardY += RPGNightPaint::MomentHeight;
	}
	else if (bEnd)
	{
		RPGNightPaint::DrawEnd(Painter, State.Night, State.bNightWon, State.NightWords, Middle, CardY, EndAge);
		CardY += RPGNightPaint::MomentHeight;
	}
	if (bSign)
	{
		RPGNightPaint::DrawSign(Painter, State.Sign, Middle, CardY, SignAge, Time);
		CardY += RPGNightPaint::GetHeight(State.Sign.Kind);
	}
	// The name of a place gives way to anything that happens there.
	const float ZoneAlpha = CardY > CardsTop ? 0.f : FadeInOut(Now - State.ZoneTime, State.ZoneLife, 0.4, 0.9);
	if (ZoneAlpha > 0.f)
	{
		Painter.SetOpacity(ZoneAlpha);
		Painter.Forged(TEXT("moment_glow"), Middle - 160.f, CardY - 42.f, FLinearColor(0.f, 0.f, 0.f, 0.8f));
		RPGNightPaint::DrawName(Painter, State.ZoneName, Middle, CardY, RPGArtColor::Cream);
		Painter.SetOpacity(1.f);
		CardY += 58;
	}
	const float LevelAlpha = FadeInOut(Now - State.LevelUpTime, FRPGHudState::LevelUpLife, 0.15, 0.8);
	if (LevelAlpha > 0.f)
	{
		Painter.SetOpacity(LevelAlpha);
		Painter.Forged(TEXT("moment_glow"), Middle - 160.f, CardY - 36.f, FLinearColor(0.f, 0.f, 0.f, 0.8f));
		RPGNightPaint::DrawName(Painter, FString::Printf(TEXT("LEVEL %d"), State.LevelReached), Middle, CardY, RPGArtColor::Gold);
		Painter.Text(TEXT("Your wounds close. Your robe stays ruined."), Middle, CardY + 48, ERPGPixelFont::Text, RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.SetOpacity(1.f);
		CardY += 66;
	}

	// The newest message always shows. Older ones only while there is room.
	const int32 LineHeight = FRPGArtPainter::GetLineHeight(ERPGPixelFont::Name);
	TArray<TPair<FString, float>, TInlineAllocator<MaxNoticeLines>> Lines;
	for (int32 Index = State.Notices.Num() - 1; Index >= 0; --Index)
	{
		const FRPGHudState::FNotice& Notice = State.Notices[Index];
		const TArray<FString> Wrapped = FRPGArtPainter::WrapText(Notice.Text, FMath::Min(NoticeWidth, Size.X - 40), ERPGPixelFont::Name);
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
	// At the upper edge, or below a boss or the clock of an event, or on a narrow screen below the player's block.
	int32 Y = State.Boss.IsValid() ? 102 : State.NightShown > 0.f ? 102 : Size.X < 860 ? 104 : 28;
	if (CardY > CardsTop && Y + Lines.Num() * LineHeight > CardsTop)
	{
		Y = CardY;
	}
	int32 SootY = Y;
	for (const TPair<FString, float>& Line : Lines)
	{
		Painter.SetOpacity(Line.Value);
		RPGAltar::Soot(Painter, static_cast<float>(Middle), SootY + 1.f, FRPGArtPainter::MeasureText(Line.Key, ERPGPixelFont::Name) * 1.5f + 40.f);
		Painter.SetOpacity(1.f);
		SootY += LineHeight;
	}
	for (const TPair<FString, float>& Line : Lines)
	{
		Painter.Text(Line.Key, Middle, Y, ERPGPixelFont::Name, RPGArtColor::Cream.CopyWithNewOpacity(Line.Value), ERPGTextAlign::Center);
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
	if (Painter.HasCarved())
	{
		// Two bones, and the black letter.
		const float Centre = static_cast<float>(Middle);
		Painter.SetOpacity(TitleAlpha);
		RPGAltar::Shade(Painter, Centre - 250.f, TitleY - 60.f, 500.f, 210.f, 0.9f);
		Painter.Light(Centre, TitleY + 10.f, 190.f, FLinearColor(FColor(190, 10, 16)), 0.22f);
		Painter.CarvedCentered(TEXT("over_freed"), Centre, TitleY - 14.f, 1.7f);
		Painter.Text(TEXT("You died"), Centre, TitleY + 22.f, ERPGPixelFont::Gothic, FLinearColor(FColor(214, 34, 32)), ERPGTextAlign::Center);
		RPGAltar::Divide(Painter, Centre, TitleY + 88.f, 260.f);
		Painter.SetOpacity(FMath::Clamp((Age - 0.9f) * 2.f, 0.f, 1.f));
		Painter.Text(DeathLines[Seed % UE_ARRAY_COUNT(DeathLines)], Centre, TitleY + 106.f, ERPGPixelFont::Name, RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.SetOpacity(1.f);
		return;
	}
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
