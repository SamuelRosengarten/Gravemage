#include "UI/RPGHUD.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Forge/RPGForgeScene.h"
#include "Forge/SRPGForgePanel.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Loot/RPGInventoryComponent.h"
#include "Misc/Paths.h"
#include "Player/RPGWardrobeComponent.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Map/SRPGMinimap.h"
#include "UI/Shell/RPGShellComponent.h"
#include "UI/SRPGArtGauge.h"
#include "UI/SRPGHudOverlay.h"
#include "UI/SRPGInventoryPanel.h"

namespace RPGHudPrivate
{
	constexpr int32 OverlayZOrder = 5;
	constexpr int32 InventoryZOrder = 6;
	/** Pickups of the same item this close together share one line. */
	constexpr double FeedMergeTime = 2.0;
	/** A repeated message does not fade in again. */
	constexpr double NoticeFadeIn = 0.12;
	/** Seconds until the same message may come back. A full bag is reported every four seconds, for as long as it is full. */
	constexpr double NoticeRest = 15.0;
	/** Smaller gains in one frame are regeneration. */
	constexpr float MinRestored = 10.f;
	/** Lost health stays visible this long before it drains away. */
	constexpr double TrailDelay = 0.45;
	/** Lines of experience per second. */
	constexpr float XPSpeed = 1.6f;
	/** Quicker wands would flare all the time. */
	constexpr float MinFlareCooldown = 0.6f;
	/** The clock of an event comes down when its bell has tolled. */
	constexpr double NightClockDelay = 2.9;
	constexpr float NightClockSpeed = 2.5f;
	/** What enemies lost drains from their bars, as a share per second. */
	constexpr float FoeTrailSpeed = 0.6f;

	template <typename InterfaceType>
	const InterfaceType* FindOnPawn(const APawn* Pawn)
	{
		if (Pawn)
		{
			for (UActorComponent* Component : Pawn->GetComponents())
			{
				if (const InterfaceType* Found = Cast<InterfaceType>(Component))
				{
					return Found;
				}
			}
		}
		return nullptr;
	}
}

ARPGHUD::ARPGHUD()
{
	PrimaryActorTick.bCanEverTick = true;
	State.DamageNumbers.SetNum(FRPGHudState::MaxDamageNumbers);
	Shell = CreateDefaultSubobject<URPGShellComponent>(TEXT("Shell"));
}

bool ARPGHUD::IsHudVisible() const
{
	return bShowHUD && !(Shell && Shell->IsCoveringGame());
}

void ARPGHUD::PostInitializeComponents()
{
	Super::PostInitializeComponents();

	// Before BeginPlay: the world may announce the first zone from its own BeginPlay, which can run earlier than ours.
	const UWorld* World = GetWorld();
	URPGEventSubsystem* Events = World && World->IsGameWorld() ? URPGEventSubsystem::Get(this) : nullptr;
	if (Events)
	{
		Events->OnDamageDealt.AddUObject(this, &ARPGHUD::HandleDamageDealt);
		Events->OnBossStateChanged.AddUObject(this, &ARPGHUD::HandleBossState);
		Events->OnZoneEntered.AddUObject(this, &ARPGHUD::HandleZoneEntered);
		Events->OnPlaceEntered.AddUObject(this, &ARPGHUD::HandlePlaceEntered);
		Events->OnNightEvent.AddUObject(this, &ARPGHUD::HandleNightEvent);
		Events->OnItemPickedUp.AddUObject(this, &ARPGHUD::HandleItemPickedUp);
		Events->OnLevelUp.AddUObject(this, &ARPGHUD::HandleLevelUp);
		Events->OnNotification.AddUObject(this, &ARPGHUD::HandleNotification);
	}
}

void ARPGHUD::BeginPlay()
{
	Super::BeginPlay();

	LastTickTime = GetRealTime();
	if (!State.ZoneName.IsEmpty())
	{
		State.ZoneTime = LastTickTime;
	}

	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	const APlayerController* PC = GetOwningPlayerController();
	if (!Viewport || !PC || !PC->IsLocalController())
	{
		return;
	}

	const TWeakObjectPtr<ARPGHUD> WeakHud(this);
	// Slate does not know about bShowHUD, which is how the console and photo modes hide a HUD.
	Overlay = SNew(SRPGHudOverlay)
		.Hud(WeakHud)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
		{
			const ARPGHUD* Hud = WeakHud.Get();
			return Hud && Hud->IsHudVisible() && !URPGWardrobeComponent::IsShown(Hud->GetOwningPawn()) ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
		}));
	Minimap = SNew(SRPGMinimap)
		.Hud(WeakHud)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
		{
			const ARPGHUD* Hud = WeakHud.Get();
			const URPGInventoryComponent* Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
			return Hud && Hud->IsHudVisible() && !URPGWardrobeComponent::IsShown(Hud->GetOwningPawn()) && !(Inventory && Inventory->IsInventoryOpen())
				? EVisibility::HitTestInvisible : EVisibility::Collapsed;
		}));
	ArtGauge = SNew(SRPGArtGauge).Hud(WeakHud).Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
	{
		const ARPGHUD* Hud = WeakHud.Get();
		return Hud && Hud->IsHudVisible() && !Hud->GetState().bDead && !URPGWardrobeComponent::IsShown(Hud->GetOwningPawn()) ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
	}));
	InventoryPanel = SNew(SRPGInventoryPanel)
		.Hud(WeakHud)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
		{
			const ARPGHUD* Hud = WeakHud.Get();
			const URPGInventoryComponent* Inventory = Hud && Hud->IsHudVisible() ? Hud->GetPlayerInventory() : nullptr;
			return Inventory && Inventory->IsInventoryOpen() ? EVisibility::Visible : EVisibility::Collapsed;
		}));
	CraftingPanel = SNew(SRPGForgePanel)
		.Hud(WeakHud)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
		{
			const ARPGHUD* Hud = WeakHud.Get();
			const URPGInventoryComponent* Inventory = Hud && Hud->IsHudVisible() ? Hud->GetPlayerInventory() : nullptr;
			return Inventory && Inventory->IsCraftingOpen() ? EVisibility::Visible : EVisibility::Collapsed;
		}));
	TryPanel = SNew(SRPGTryPanel)
		.Hud(WeakHud)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakHud]()
		{
			const ARPGHUD* Hud = WeakHud.Get();
			const URPGForgeViewComponent* View = Hud && Hud->IsHudVisible() ? URPGForgeViewComponent::Find(Hud->GetOwningPawn()) : nullptr;
			float Age = 0.f;
			int32 Rank = 0;
			return View && (View->IsTrying() || !View->GetFound(Age, Rank).IsNone()) ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
		}));
	Viewport->AddViewportWidgetContent(TryPanel.ToSharedRef(), RPGHudPrivate::OverlayZOrder);
	Viewport->AddViewportWidgetContent(Overlay.ToSharedRef(), RPGHudPrivate::OverlayZOrder);
	Viewport->AddViewportWidgetContent(Minimap.ToSharedRef(), RPGHudPrivate::OverlayZOrder);
	Viewport->AddViewportWidgetContent(ArtGauge.ToSharedRef(), RPGHudPrivate::OverlayZOrder);
	Viewport->AddViewportWidgetContent(InventoryPanel.ToSharedRef(), RPGHudPrivate::InventoryZOrder);
	Viewport->AddViewportWidgetContent(CraftingPanel.ToSharedRef(), RPGHudPrivate::InventoryZOrder);
}

void ARPGHUD::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnBossStateChanged.RemoveAll(this);
		Events->OnZoneEntered.RemoveAll(this);
		Events->OnPlaceEntered.RemoveAll(this);
		Events->OnNightEvent.RemoveAll(this);
		Events->OnItemPickedUp.RemoveAll(this);
		Events->OnLevelUp.RemoveAll(this);
		Events->OnNotification.RemoveAll(this);
	}

	UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr;
	for (TSharedPtr<SWidget>* Widget : { &Overlay, &Minimap, &ArtGauge, &InventoryPanel, &CraftingPanel, &TryPanel })
	{
		if (Viewport && Widget->IsValid())
		{
			Viewport->RemoveViewportWidgetContent(Widget->ToSharedRef());
		}
		Widget->Reset();
	}

	Super::EndPlay(EndPlayReason);
}

double ARPGHUD::GetRealTime() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetRealTimeSeconds() : 0.0;
}

URPGHealthComponent* ARPGHUD::GetPlayerHealth() const
{
	return URPGHealthComponent::Find(GetOwningPawn());
}

URPGStatsComponent* ARPGHUD::GetPlayerStats() const
{
	return URPGStatsComponent::Find(GetOwningPawn());
}

URPGInventoryComponent* ARPGHUD::GetPlayerInventory() const
{
	const APawn* Pawn = GetOwningPawn();
	return Pawn ? Pawn->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

const IRPGSpellSource* ARPGHUD::GetSpellSource() const
{
	return RPGHudPrivate::FindOnPawn<IRPGSpellSource>(GetOwningPawn());
}

const IRPGProgressSource* ARPGHUD::GetProgressSource() const
{
	return RPGHudPrivate::FindOnPawn<IRPGProgressSource>(GetOwningPawn());
}

const IRPGBodySource* ARPGHUD::GetBodySource() const
{
	return RPGHudPrivate::FindOnPawn<IRPGBodySource>(GetOwningPawn());
}

const IRPGFlaskSource* ARPGHUD::GetFlaskSource() const
{
	return RPGHudPrivate::FindOnPawn<IRPGFlaskSource>(GetOwningPawn());
}

const IRPGFireSource* ARPGHUD::GetFireSource() const
{
	return RPGHudPrivate::FindOnPawn<IRPGFireSource>(GetOwningPawn());
}

float ARPGHUD::GetStrain(const AActor* Who)
{
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Who);
	return !Health || Health->GetMaxPosture() <= 0.f ? 0.f : Health->IsBroken() ? 1.f : FMath::Clamp(1.f - Health->GetPostureShare(), 0.f, 1.f);
}

void ARPGHUD::TrackBody(float RealDelta)
{
	const double Now = GetRealTime();
	if (const IRPGBodySource* Body = GetBodySource())
	{
		const float Goal = FMath::Clamp(Body->GetBodyView().Stamina, 0.f, 1.f);
		if (Goal < State.Stamina - 0.03f)
		{
			State.StaminaTime = Now;
		}
		State.Stamina = FMath::FInterpTo(State.Stamina, Goal, RealDelta, Goal < State.Stamina ? 26.f : 14.f);
		State.StaminaTrail = FMath::Max(State.Stamina, State.StaminaTrail - (Now - State.StaminaTime > 0.25 ? 1.2f * RealDelta : 0.f));
	}

	const IRPGFireSource* Fire = GetFireSource();
	const int32 Blood = Fire ? Fire->GetFireView().Blood : 0;
	if (State.BloodShown < 0.f || Blood < State.Blood)
	{
		State.BloodShown = static_cast<float>(Blood);
	}
	else if (Blood > State.Blood)
	{
		State.BloodTime = Now;
	}
	State.Blood = Blood;
	// Within half a second, however much it is.
	State.BloodShown = FMath::FInterpTo(State.BloodShown, static_cast<float>(Blood), RealDelta, 8.f);
}

void ARPGHUD::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	// Real time, so that the interface keeps moving during hit-stop.
	const double Now = GetRealTime();
	const float RealDelta = FMath::Clamp(static_cast<float>(Now - LastTickTime), 0.f, 0.1f);
	LastTickTime = Now;
	UpdateCursor();
	TrackAttack();
	TrackRefusal();
	TrackBody(RealDelta);
	TrackExperience(RealDelta);
	TrackFoes(RealDelta);
	TrackNight(RealDelta);

	if (const URPGHealthComponent* Health = GetPlayerHealth())
	{
		const float Fraction = Health->GetHealthFraction();
		// Lost at once, but healing takes long enough to be seen.
		State.Health = FMath::FInterpTo(State.Health, Fraction, RealDelta, Fraction < State.Health ? 18.f : 5.f);
		const bool bDrain = Now - State.PlayerHitTime > RPGHudPrivate::TrailDelay;
		State.HealthTrail = FMath::Max(State.Health, State.HealthTrail - (bDrain ? 0.5f * RealDelta : 0.f));
		State.Shield = FMath::FInterpTo(State.Shield, FMath::Clamp(Health->GetShield() / FMath::Max(1.f, Health->GetMaxHealth()), 0.f, 1.f), RealDelta, 12.f);
		const bool bDeadNow = !Health->IsAlive();
		if (bDeadNow && !State.bDead)
		{
			State.DeathTime = Now;
			if (URPGInventoryComponent* Inventory = GetPlayerInventory())
			{
				Inventory->CloseInventory();
			}
		}
		State.bDead = bDeadNow;
		ShowRestored(Health->GetHealth(), Health->GetMaxHealth(), LastHealth, LastMaxHealth, ERPGNumberStyle::Healing);
	}
	if (const URPGStatsComponent* Stats = GetPlayerStats())
	{
		State.Mana = FMath::FInterpTo(State.Mana, Stats->GetMana() / FMath::Max(1.f, Stats->GetMaxMana()), RealDelta, 12.f);
		const float Change = Stats->GetMana() - LastMana;
		if (Change < -0.5f && !Stats->AllowsPlainBlows())
		{
			State.ManaSpentTime = Now;
		}
		else if (Change > 2.f && Stats->AllowsPlainBlows())
		{
			State.ManaGainedTime = Now;
		}
		ShowRestored(Stats->GetMana(), Stats->GetMaxMana(), LastMana, LastMaxMana, ERPGNumberStyle::Resource);
	}
	if (State.bDead)
	{
		// Coming back to life fills everything up, which is not a number worth showing.
		LastMaxHealth = 0.f;
		LastMaxMana = 0.f;
	}
	if (const URPGHealthComponent* BossHealth = URPGHealthComponent::Find(State.Boss.Get()))
	{
		State.BossTrail = FMath::Max(BossHealth->GetHealthFraction(), State.BossTrail - 0.25f * RealDelta);
	}

	State.Feed.RemoveAll([Now](const FRPGHudState::FFeedEntry& Entry) { return Now - Entry.Time > FRPGHudState::FeedLife; });
	State.Notices.RemoveAll([Now](const FRPGHudState::FNotice& Notice) { return Now - Notice.Time > FRPGHudState::NoticeLife; });
}

void ARPGHUD::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	const bool bOnPlayer = Victim && Victim == GetOwningPawn();
	if (bOnPlayer)
	{
		State.PlayerHitTime = GetRealTime();
	}

	const URPGHealthComponent* VictimHealth = bOnPlayer ? nullptr : URPGHealthComponent::Find(Victim);
	if (VictimHealth && VictimHealth->Team == ERPGTeam::Enemy && State.Boss != Victim)
	{
		FRPGHudState::FFoeBar* Bar = State.Foes.FindByPredicate([Victim](const FRPGHudState::FFoeBar& Each) { return Each.Actor == Victim; });
		if (!Bar && State.Foes.Num() < FRPGHudState::MaxFoeBars)
		{
			Bar = &State.Foes.AddDefaulted_GetRef();
			Bar->Actor = Victim;
			Bar->Trail = FMath::Min(1.f, VictimHealth->GetHealthFraction() + Applied / FMath::Max(1.f, VictimHealth->GetMaxHealth()));
		}
		if (Bar)
		{
			Bar->Time = GetRealTime();
		}
	}

	const bool bHasLocation = !Info.HitLocation.IsNearlyZero();
	const FVector Location = bHasLocation || !Victim ? Info.HitLocation : Victim->GetActorLocation();
	const FString Amount = FString::FromInt(FMath::Max(1, FMath::RoundToInt(Applied)));
	const ERPGNumberStyle Style = bOnPlayer ? ERPGNumberStyle::OnPlayer : Info.bCritical ? ERPGNumberStyle::Critical : ERPGNumberStyle::Normal;
	AddNumber(Location + FVector(0.0, 0.0, 60.0), bOnPlayer ? TEXT("-") + Amount : Amount, Style);
}

void ARPGHUD::AddNumber(const FVector& Location, const FString& Text, ERPGNumberStyle Style)
{
	FRPGHudState::FDamageNumber& Number = State.DamageNumbers[NextDamageNumber];
	NextDamageNumber = (NextDamageNumber + 1) % State.DamageNumbers.Num();
	Number.Location = Location;
	Number.Text = Text;
	Number.StartTime = GetRealTime();
	Number.Drift = FMath::FRandRange(-1.f, 1.f);
	Number.Style = Style;
}

void ARPGHUD::ShowRestored(float Value, float MaxValue, float& LastValue, float& LastMax, ERPGNumberStyle Style)
{
	const float Gained = Value - LastValue;
	const bool bComparable = LastMax > 0.f && FMath::IsNearlyEqual(MaxValue, LastMax, 0.5f);
	LastValue = Value;
	LastMax = MaxValue;
	const APawn* Pawn = GetOwningPawn();
	const URPGStatsComponent* Stats = GetPlayerStats();
	const ERPGResource Resource = Stats ? Stats->GetResource() : ERPGResource::Mana;
	// Every blow of a fight gives fury or resolve. Only potions give this much.
	const bool bFromFights = Style == ERPGNumberStyle::Resource && Stats && Stats->AllowsPlainBlows();
	if (bComparable && Pawn && Gained >= (bFromFights ? URPGStatsComponent::PotionJump : RPGHudPrivate::MinRestored))
	{
		if (Style == ERPGNumberStyle::Healing)
		{
			State.HealTime = GetRealTime();
		}
		const FString Amount = FString::Printf(TEXT("+%d"), FMath::RoundToInt(Gained));
		AddNumber(Pawn->GetActorLocation() + FVector(0.0, 0.0, 100.0), Style == ERPGNumberStyle::Resource ? Amount + TEXT(" ") + RPGClasses::GetResourceName(Resource) : Amount, Style);
	}
}

void ARPGHUD::TrackAttack()
{
	const IRPGSpellSource* Source = GetSpellSource();
	if (!Source || RPGWandBelt::Skill >= Source->GetSpellSlotCount())
	{
		return;
	}
	const FRPGSpellSlotView View = Source->GetSpellSlot(RPGWandBelt::Skill);
	const bool bCooling = View.CooldownRemaining > 0.f && View.CooldownTotal > RPGHudPrivate::MinFlareCooldown;
	if (State.bAttackCooling && !bCooling)
	{
		State.AttackReadyTime = GetRealTime();
	}
	State.bAttackCooling = bCooling;
}

void ARPGHUD::TrackRefusal()
{
	const IRPGSpellSource* Source = GetSpellSource();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const APlayerController* PC = GetOwningPlayerController();
	const URPGStatsComponent* Stats = GetPlayerStats();
	// Fury and resolve refuse nothing: the blow is plain, which the bar and its stone show.
	if (!Source || !Data || !PC || !Stats || Stats->AllowsPlainBlows())
	{
		return;
	}
	const int32 Count = FMath::Min(Source->GetSpellSlotCount(), RPGWandBelt::AttackCount);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const ERPGAction Action = RPGKeys::GetWeapon(Index);
		if (!PC->IsInputKeyDown(RPGKeys::GetKey(Action)) && !PC->IsInputKeyDown(RPGKeys::GetPad(Action)))
		{
			continue;
		}
		const FRPGSpellSlotView View = Source->GetSpellSlot(Index);
		const FRPGItemRow* Wand = View.bEmpty || !View.bUnlocked || View.bEnoughMana ? nullptr : Data->FindItem(View.WandId);
		// Some wands drink blood instead.
		if (Wand && !Wand->Wand.Has(ERPGWandTrait::Blood))
		{
			State.ManaRefusedTime = GetRealTime();
		}
	}
}

void ARPGHUD::TrackFoes(float RealDelta)
{
	const double Now = GetRealTime();
	for (auto It = State.Foes.CreateIterator(); It; ++It)
	{
		const URPGHealthComponent* Health = URPGHealthComponent::Find(It->Actor.Get());
		if (!Health || !Health->IsAlive() || Now - It->Time > FRPGHudState::FoeBarLife || State.Boss == It->Actor)
		{
			It.RemoveCurrent();
			continue;
		}
		It->Trail = FMath::Max(Health->GetHealthFraction(), It->Trail - RPGHudPrivate::FoeTrailSpeed * RealDelta);
	}
}

void ARPGHUD::TrackExperience(float RealDelta)
{
	const IRPGProgressSource* Source = GetProgressSource();
	if (!Source)
	{
		return;
	}
	const FRPGProgressView Progress = Source->GetProgress();
	const float Fraction = FMath::Clamp(static_cast<float>(Progress.XP) / FMath::Max(1, Progress.XPToNext), 0.f, 1.f);
	if (State.LevelShown == 0 || Progress.Level < State.LevelShown)
	{
		State.LevelShown = Progress.Level;
		State.XP = Fraction;
		return;
	}

	const bool bWon = Progress.Level > State.LevelShown;
	const float Target = bWon ? 1.f : Fraction;
	if (Target > State.XP + 0.002f)
	{
		State.XPGainTime = GetRealTime();
	}
	State.XP = FMath::FInterpConstantTo(State.XP, Target, RealDelta, RPGHudPrivate::XPSpeed);
	if (bWon && State.XP >= 0.999f)
	{
		State.LevelShown = Progress.Level;
		State.XP = 0.f;
		State.LevelFillTime = GetRealTime();
	}
}

void ARPGHUD::UpdateCursor()
{
	// Only the local player's HUD has widgets.
	UGameViewportClient* Viewport = Overlay.IsValid() && GetWorld() ? GetWorld()->GetGameViewport() : nullptr;
	if (!Viewport)
	{
		return;
	}
	FVector2D ViewportSize = FVector2D::ZeroVector;
	Viewport->GetViewportSize(ViewportSize);
	const int32 PixelScale = FMath::Clamp(FMath::RoundToInt32(FRPGArtPainter::GetPixelScale(FVector2f(ViewportSize))), 1, 4);
	if (ViewportSize.X < 1.0 || ViewportSize.Y < 1.0 || PixelScale == CursorScale)
	{
		return;
	}
	CursorScale = PixelScale;
	const FString Name = FString::Printf(TEXT("UI/cursor_x%d"), PixelScale);
	if (FPaths::FileExists(FPaths::ProjectContentDir() / Name + TEXT(".png")))
	{
		Viewport->SetHardwareCursor(EMouseCursor::Default, FName(*Name), FVector2D(0.5, 0.5));
	}
}

void ARPGHUD::HandleBossState(AActor* Boss, FName EnemyId, bool bActive)
{
	if (!bActive)
	{
		// A late message about another boss must not hide the current one.
		if (!State.Boss.IsValid() || State.Boss == Boss)
		{
			State.Boss = nullptr;
		}
		return;
	}

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGEnemyRow* Row = Data ? Data->FindEnemy(EnemyId) : nullptr;
	State.Boss = Boss;
	State.BossName = Row && !Row->DisplayName.IsEmpty() ? Row->DisplayName : EnemyId.ToString();
	State.BossFace = Row ? Row->GetVisualId() : EnemyId;
	State.BossTime = GetRealTime();
	State.BossTrail = 1.f;
}

void ARPGHUD::HandleZoneEntered(FName ZoneId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGZoneRow* Row = Data ? Data->FindZone(ZoneId) : nullptr;
	State.ZoneName = Row && !Row->DisplayName.IsEmpty() ? Row->DisplayName : ZoneId.ToString();
	State.ZoneTime = GetRealTime();
	State.ZoneLife = FRPGHudState::ZoneCardLife;
}

void ARPGHUD::HandlePlaceEntered(FName PlaceId)
{
	const double Now = GetRealTime();
	double& LastTime = PlaceTimes.FindOrAdd(PlaceId, -1000.0);
	const bool bJustSaid = Now - LastTime < FRPGHudState::PlaceRest;
	LastTime = Now;
	if (bJustSaid)
	{
		return;
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGPlaceRow* Row = Data ? Data->FindPlace(PlaceId) : nullptr;
	State.ZoneName = Row && !Row->Name.IsEmpty() ? Row->Name : PlaceId.ToString();
	State.ZoneTime = Now;
	State.ZoneLife = FRPGHudState::PlaceCardLife;
}

void ARPGHUD::HandleNightEvent(const FRPGNightEventView& Event, ERPGNightEventStep Step)
{
	// World says in a message what happens, right before it says it here. The moment, the clock and the end have room for these words.
	const double Now = GetRealTime();
	switch (Step)
	{
	case ERPGNightEventStep::Begins:
		TakeNotice();
		State.bNightRuns = true;
		State.NightBeginTime = Now;
		State.NightEndTime = -1000.0;
		State.NightShown = 0.f;
		break;
	case ERPGNightEventStep::Changes:
		if (Event.Count > State.Night.Count)
		{
			State.NightCountTime = Now;
		}
		if (LastNoticeTime == Now && LastNotice.Contains(Event.Task.ToString()))
		{
			TakeNotice();
		}
		break;
	case ERPGNightEventStep::Won:
	case ERPGNightEventStep::Lost:
		State.bNightRuns = false;
		State.NightEndTime = Now;
		State.bNightWon = Step == ERPGNightEventStep::Won;
		State.NightWords = TakeNotice();
		break;
	case ERPGNightEventStep::Ignored:
		State.bNightRuns = false;
		break;
	}
	State.Night = Event;
}

void ARPGHUD::TrackNight(float RealDelta)
{
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && Events->NightEvent.IsSet())
	{
		if (Events->NightEvent->Count > State.Night.Count)
		{
			State.NightCountTime = GetRealTime();
		}
		State.Night = Events->NightEvent.GetValue();
	}
	else
	{
		State.bNightRuns = false;
	}
	// A boss needs the place at the upper edge.
	const bool bWanted = State.bNightRuns && !State.Boss.IsValid() && GetRealTime() - State.NightBeginTime > RPGHudPrivate::NightClockDelay;
	State.NightShown = FMath::FInterpConstantTo(State.NightShown, bWanted ? 1.f : 0.f, RealDelta, RPGHudPrivate::NightClockSpeed);
}

void ARPGHUD::HandleItemPickedUp(FName ItemId, int32 Count)
{
	const double Now = GetRealTime();
	for (FRPGHudState::FFeedEntry& Entry : State.Feed)
	{
		if (Entry.ItemId == ItemId && Now - Entry.Time < RPGHudPrivate::FeedMergeTime)
		{
			Entry.Count += Count;
			Entry.Time = Now;
			return;
		}
	}
	if (State.Feed.Num() >= FRPGHudState::MaxFeedEntries)
	{
		State.Feed.RemoveAt(0);
	}
	FRPGHudState::FFeedEntry& Entry = State.Feed.AddDefaulted_GetRef();
	Entry.ItemId = ItemId;
	Entry.Count = Count;
	Entry.Time = Now;
}

void ARPGHUD::HandleLevelUp(int32 NewLevel)
{
	State.LevelReached = NewLevel;
	State.LevelUpTime = GetRealTime();
}

void ARPGHUD::ReplayLevelUp()
{
	if (State.LevelShown > 1)
	{
		HandleLevelUp(State.LevelShown);
		--State.LevelShown;
		State.XP = 0.5f;
	}
}

bool ARPGHUD::ShowSign(const FText& Message)
{
	// The messages of World are known by their keys, which survive another wording. A message with something filled in has the key of its pattern.
	TArray<FHistoricTextFormatData> Patterns;
	FTextInspector::GetHistoricFormatData(Message, Patterns);
	const FString Key = FTextInspector::GetKey(Patterns.Num() > 0 ? Patterns.Last().SourceFmt.GetSourceText() : Message).Get(FString());

	FRPGSignView Sign;
	const FString Text = Message.ToString();
	if (Key == TEXT("Lit"))
	{
		// "The burnt camp: the watchfire burns."
		Sign.Kind = ERPGSign::Fire;
		if (!Text.Split(TEXT(": "), &Sign.Title, &Sign.Line))
		{
			Sign.Title = Text;
		}
		if (!Sign.Line.IsEmpty())
		{
			Sign.Line[0] = FChar::ToUpper(Sign.Line[0]);
		}
	}
	else if (Key == TEXT("Rested"))
	{
		// "You have rested. So have they."
		Sign.Kind = ERPGSign::Rest;
		if (!Text.Split(TEXT(". "), &Sign.Title, &Sign.Line))
		{
			Sign.Title = Text;
		}
	}
	else if (Key == TEXT("SealBreaks") || Key == TEXT("LastSeal"))
	{
		FRPGWorldMapView Map;
		const IRPGWorldProgress* Progress = RPGHudPrivate::FindOnPawn<IRPGWorldProgress>(GetOwningPawn());
		if (!Progress || !Progress->GetWorldMap(Map) || Map.BrokenSeals < 1)
		{
			return false;
		}
		// "Far away a seal breaks. 3 still hold."
		Sign.Kind = ERPGSign::Seal;
		Sign.Seals = Map.Seals;
		Sign.BrokenSeals = Map.BrokenSeals;
		if (!Text.Split(TEXT(". "), &Sign.Title, &Sign.Line))
		{
			Sign.Title = Text;
		}
	}
	else
	{
		return false;
	}
	// A small sign does not push a seal away.
	const double Now = GetRealTime();
	if (Sign.Kind != ERPGSign::Seal && State.Sign.Kind == ERPGSign::Seal && Now - State.SignTime < RPGNightPaint::GetLife(ERPGSign::Seal))
	{
		return false;
	}
	State.Sign = Sign;
	State.SignTime = Now;
	return true;
}

FString ARPGHUD::TakeNotice()
{
	if (LastNoticeTime != GetRealTime())
	{
		return FString();
	}
	const FString Taken = LastNotice;
	State.Notices.RemoveAll([&Taken](const FRPGHudState::FNotice& Notice) { return Notice.Text == Taken; });
	LastNoticeTime = -1000.0;
	return Taken;
}

void ARPGHUD::HandleNotification(const FText& Message)
{
	if (ShowSign(Message))
	{
		return;
	}
	const FString Text = Message.ToString();
	const double Now = GetRealTime();
	LastNotice = Text;
	LastNoticeTime = Now;
	// Said again while it is still there: it stays longer instead of taking another line.
	for (FRPGHudState::FNotice& Notice : State.Notices)
	{
		if (Notice.Text == Text)
		{
			Notice.Time = FMath::Max(Notice.Time, Now - RPGHudPrivate::NoticeFadeIn);
			return;
		}
	}
	for (auto It = State.NoticeTimes.CreateIterator(); It; ++It)
	{
		if (Now - It.Value() >= RPGHudPrivate::NoticeRest)
		{
			It.RemoveCurrent();
		}
	}
	// "Name: value" answers something the player just did, a pickup or a changed setting, and always shows.
	if (!Text.Contains(TEXT(": ")) && State.NoticeTimes.Contains(Text))
	{
		return;
	}
	State.NoticeTimes.Add(Text, Now);
	if (State.Notices.Num() >= FRPGHudState::MaxNotices)
	{
		State.Notices.RemoveAt(0);
	}
	FRPGHudState::FNotice& Notice = State.Notices.AddDefaulted_GetRef();
	Notice.Text = Text;
	Notice.Time = Now;
}
