#include "Magic/RPGWandBeltComponent.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Forge/RPGForge.h"
#include "Crafting/RPGWandFX.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputLibrary.h"
#include "InputAction.h"
#include "InputCoreTypes.h"
#include "InputMappingContext.h"
#include "Magic/RPGMeleeComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Magic/RPGSpellGroundArea.h"
#include "Magic/RPGSpellProjectile.h"
#include "Magic/RPGSpellShield.h"
#include "Player/RPGHeldWeaponComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGWandBeltTuning
{
	constexpr float MaxCooldownReduction = 0.6f;
	/** Used while no progression component exists, so that every slot can be tested. */
	constexpr int32 LevelWithoutProgression = 10;
	constexpr double NotifyInterval = 0.8;

	constexpr float MinBlinkDistance = 200.f;

	/** Of the damage, for a blow that could not be paid for. */
	constexpr float PlainPower = 2.f / 3.f;
	/** One weapon does the work of a whole toolbar. */
	constexpr float StrikePower = 1.2f;
	constexpr float SkillRecharge = 0.7f;
	constexpr float GreatStrikeCost = 12.f;
	constexpr float GreatStrikeCooldown = 2.4f;

	/** A key that is pressed this many seconds too early is not lost. */
	constexpr float BufferSeconds = 0.2f;
	/** The chain begins anew when no blow follows for this long after the last one could. */
	constexpr double ChainPause = 0.7;
	/** A strike this soon after the beginning of a dash is the dash strike. */
	constexpr double DashStrikeWindow = 0.75;
	/** A strike comes out of a roll no sooner than here, when the roll has stopped to protect. */
	constexpr double DashStrikeDelay = 0.28;
	/** Of a weapon without a chain. */
	constexpr float PlainStamina = 15.f;

	// A blow that has fallen is carried through. By weight, from Light to Finisher.
	/** Of the time until the next strike. */
	constexpr float StrikeRecovery[] = { 0.3f, 0.45f, 0.6f, 0.75f };
	/** Seconds after a weapon's own attack, which waits for its cooldown anyway. */
	constexpr float SkillRecovery[] = { 0.12f, 0.2f, 0.32f, 0.45f };
	constexpr float BlowWalk[] = { 0.7f, 0.45f, 0.25f, 0.12f };

	// The tree
	constexpr double PatienceSeconds = 1.0;
	constexpr float PatiencePower = 1.4f;
	constexpr float CorneredPower = 1.25f;
	constexpr float OpeningPower = 1.5f;
	constexpr float RollingPower = 1.3f;
	constexpr float RipostePosture = 3.f;
	constexpr float BreakerPosture = 2.f;
	constexpr float ThiefPosture = 1.35f;

	/** What a strike that is done in a big way loses. Merged weapons have a measure of their own, see RPGBond. */
	constexpr float MixLoss = 0.35f;
	/** A held key only strikes out of a dash that went towards the cursor: nobody should be pulled back into what they flee. Cosine. */
	constexpr double DashStrikeDot = 0.2;
	/** Of the first blow after a perfect dodge. */
	constexpr float DodgePower = 1.5f;

	constexpr float CopyInterval = 0.2f;
	/** The second of two that go off together, so that both are seen. */
	constexpr float TwinDelay = 0.1f;
	constexpr float CopyOffset = 260.f;
	constexpr float ArcaneCrit = 0.1f;

	constexpr double OverchargePause = 2.5;
	constexpr float OverchargePower = 1.6f;
	constexpr double FrenzyPause = 1.5;
	constexpr float FrenzyPerStack = 0.07f;
	constexpr int32 MaxFrenzyStacks = 5;
	constexpr float EchoChance = 0.2f;
	constexpr float LeechMana = 3.f;
	constexpr float HealthPerMana = 0.45f;
	constexpr double KillEchoInterval = 1.2;
	constexpr float KillEchoDelay = 0.15f;
	constexpr float KillEchoPower = 0.6f;
	/** A stream releases its payloads this often. */
	constexpr float StreamPayloadInterval = 0.5f;
	constexpr float StreamPayloadDamage = 0.5f;
	constexpr float LancePayloadDamage = 0.9f;
	/** A fan of projectiles carries its payloads on this many of them. */
	constexpr int32 MaxCarriers = 3;
	/** Taken off the cooldown per kill. */
	constexpr double RefundSeconds = 3.0;
	/** Momentum: taken off for each enemy hit, but never more than this share of the whole cooldown. */
	constexpr float MomentumSeconds = 0.35f;
	constexpr float MomentumShare = 0.5f;

	/** Attacks that are used without a pause live from their cooldown alone, so attack speed shortens it. */
	constexpr float QuickCooldown = 1.2f;
	constexpr float MinSwiftness = 0.4f;

	/** An arrow has no room to fly when somebody is this close, from skin to skin, and this is what is left of it. */
	constexpr float BowRoom = 190.f;
	constexpr float BowTooClose = 0.55f;
	/** A vial is never thrown shorter than this, or it would break in the hand. */
	constexpr float ShortestThrow = 160.f;
}

/** Sounds of the families that neither cast like a wand nor swing like a blade. None for all others. */
static FName FindFamilyCue(ERPGWeaponFamily Family, bool bFinisher, bool bSecond)
{
	switch (Family)
	{
	case ERPGWeaponFamily::Bell: return bFinisher ? TEXT("BellKnell") : bSecond ? TEXT("BellSecondToll") : TEXT("BellToll");
	case ERPGWeaponFamily::Bow: return TEXT("BowLoose");
	case ERPGWeaponFamily::Flask: return TEXT("FlaskThrow");
	default: return NAME_None;
	}
}

URPGWandBeltComponent::URPGWandBeltComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
}

void URPGWandBeltComponent::BeginPlay()
{
	Super::BeginPlay();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGWandBeltComponent::OnEnemyKilled);
		Events->OnDamageDealt.AddUObject(this, &URPGWandBeltComponent::OnDamageDealt);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDeath.AddUObject(this, &URPGWandBeltComponent::OnOwnerDeath);
		Health->OnPostureBroken.AddUObject(this, &URPGWandBeltComponent::StopCasting);
	}
	if (!GetMage())
	{
		UE_LOG(LogRPG, Error, TEXT("The wand belt only works on ARPGMageCharacter"));
		return;
	}
	RPGCombo::Load();
	GetMage()->OnDash.AddUObject(this, &URPGWandBeltComponent::OnDash);
	Melee = NewObject<URPGMeleeComponent>(GetOwner());
	Melee->RegisterComponent();
}

void URPGWandBeltComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnDamageDealt.RemoveAll(this);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDeath.RemoveAll(this);
		Health->OnPostureBroken.RemoveAll(this);
	}
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CastTimer);
		World->GetTimerManager().ClearTimer(QueueTimer);
	}
	Super::EndPlay(EndPlayReason);
}

// ---------------------------------------------------------------------------------------------------------------------
// Input and slots

void URPGWandBeltComponent::SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context)
{
	if (SlotActions.IsEmpty())
	{
		for (int32 Index = 0; Index < RPGWandBelt::AttackCount; ++Index)
		{
			UInputAction* Action = NewObject<UInputAction>(this, FName(*FString::Printf(TEXT("IA_Wand_%d"), Index + 1)));
			Action->ValueType = EInputActionValueType::Boolean;
			SlotActions.Add(Action);
		}
	}

	// The context outlives possessions and keeps its keys. The input component is new every time.
	if (MappedContext.Get() != &Context)
	{
		MappedContext = &Context;
		RemapKeys();
		RPGKeys::OnChanged().RemoveAll(this);
		RPGKeys::OnChanged().AddUObject(this, &URPGWandBeltComponent::RemapKeys);
	}

	for (int32 Index = 0; Index < SlotActions.Num(); ++Index)
	{
		// Any wand can be on any key, so every key casts again for as long as it is held.
		Input.BindAction(SlotActions[Index].Get(), ETriggerEvent::Started, this, &URPGWandBeltComponent::OnSlotPressed, Index);
		Input.BindAction(SlotActions[Index].Get(), ETriggerEvent::Triggered, this, &URPGWandBeltComponent::OnSlotHeld, Index);
	}
}

void URPGWandBeltComponent::RemapKeys()
{
	UInputMappingContext* Context = MappedContext.Get();
	if (!Context)
	{
		return;
	}
	for (int32 Index = 0; Index < SlotActions.Num(); ++Index)
	{
		Context->UnmapAllKeysFromAction(SlotActions[Index]);
		const ERPGAction Action = RPGKeys::GetWeapon(Index);
		for (const FKey& Key : { RPGKeys::GetKey(Action), RPGKeys::GetPad(Action) })
		{
			if (Key.IsValid())
			{
				Context->MapKey(SlotActions[Index], Key);
			}
		}
	}
	UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(Context);
}

void URPGWandBeltComponent::OnSlotPressed(int32 SlotIndex)
{
	TryCast(SlotIndex, true, true);
}

void URPGWandBeltComponent::OnSlotHeld(int32 SlotIndex)
{
	if (Melee)
	{
		Melee->HoldGuard(SlotIndex);
	}
	TryCast(SlotIndex, false, false);
}

int32 URPGWandBeltComponent::GetSpellSlotCount() const
{
	return RPGWandBelt::AttackCount;
}

FRPGSpellSlotView URPGWandBeltComponent::GetSpellSlot(int32 Index) const
{
	FRPGSpellSlotView View;
	const UWorld* World = GetWorld();
	if (!World || Index < 0 || Index >= RPGWandBelt::AttackCount)
	{
		return View;
	}

	View.bUnlocked = true;
	const FRPGItemRow* Wand = GetBeltWand(0);
	const FRPGSpellRow* Attack = FindAttack(Wand, Index);
	if (!Attack)
	{
		return View;
	}

	View.bEmpty = false;
	View.WandId = Wand->Id;
	View.DisplayName = Wand->DisplayName;
	View.Rarity = Wand->Rarity;
	View.SpellId = Attack->Id;
	View.PrimaryElement = Attack->Element;
	View.SecondaryElement = RPGSpellFusion::GetSecondElement(*Attack);
	View.Color = Attack->Color;
	if (const FWandState* State = WandStates.Find(GetStateId(*Wand, Index)))
	{
		View.CooldownRemaining = FMath::Max(0.f, static_cast<float>(State->ReadyTime - World->GetTimeSeconds()));
		View.CooldownTotal = State->CooldownTotal;
	}
	View.bEnoughMana = Index == RPGWandBelt::Strike || CanPay(RPGWandCraft::GetNumbers(*Wand, *Attack).Mana, Wand->Wand.Has(ERPGWandTrait::Blood));
	return View;
}

const FRPGItemRow* URPGWandBeltComponent::GetBeltWand(int32 SlotIndex) const
{
	if (!WandSource.IsValid() && GetOwner())
	{
		for (UActorComponent* Component : GetOwner()->GetComponents())
		{
			if (Cast<IRPGWandSource>(Component))
			{
				WandSource = Component;
				break;
			}
		}
	}
	const IRPGWandSource* Source = Cast<IRPGWandSource>(WandSource.Get());
	return Source ? Source->GetBeltWand(SlotIndex) : nullptr;
}

FName URPGWandBeltComponent::GetStateId(const FRPGItemRow& Wand, int32 Attack) const
{
	static const FName StrikeId(TEXT("Strike"));
	static const FName GraftId(TEXT("Graft"));
	if (Attack == RPGWandBelt::Skill && RPGForge::IsGraftAwake(GetOwner(), Wand))
	{
		return GraftId;
	}
	return Attack == RPGWandBelt::Strike ? StrikeId : Wand.Id;
}

const FRPGSpellRow* URPGWandBeltComponent::FindAttack(const FRPGItemRow* Wand, int32 Attack) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data || !Wand)
	{
		return nullptr;
	}
	// The strike of a class is the attack of the first weapon it ever had.
	const FRPGClassRow* Class = RPGClasses::FindRow(GetOwner());
	const FRPGItemRow* First = Class && Class->StartWeapons.Num() > 0 ? Data->FindItem(Class->StartWeapons[0]) : nullptr;
	const FName StrikeId = First ? First->Wand.SpellId : Wand->Wand.SpellId;
	if (Attack == RPGWandBelt::Strike)
	{
		return Data->FindSpell(StrikeId);
	}
	if (const FName OwnId = RPGForge::GetOwnAttack(GetOwner(), *Wand); OwnId != StrikeId)
	{
		return Data->FindSpell(OwnId);
	}
	// A weapon that knows nothing but the strike does it in a big way.
	if (GreatStrike.IsNone())
	{
		FRPGSpellRow Great;
		URPGDataSubsystem* Mutable = URPGDataSubsystem::GetMutable(this);
		if (!Mutable || !RPGSpellFusion::Combine(*Data, StrikeId, StrikeId, Great))
		{
			return Data->FindSpell(StrikeId);
		}
		// Not the id of two such weapons that were fused, which wait less and have a measure of their own.
		Great.Id = FName(*(TEXT("Great-") + StrikeId.ToString()));
		Great.ManaCost = FMath::Max(Great.ManaCost, RPGWandBeltTuning::GreatStrikeCost);
		Great.Cooldown = FMath::Max(Great.Cooldown, RPGWandBeltTuning::GreatStrikeCooldown);
		GreatStrike = Mutable->RegisterSpell(Great)->Id;
	}
	return Data->FindSpell(GreatStrike);
}

int32 URPGWandBeltComponent::GetPlayerLevel() const
{
	if (!ProgressSource.IsValid() && GetOwner())
	{
		for (UActorComponent* Component : GetOwner()->GetComponents())
		{
			if (Cast<IRPGProgressSource>(Component))
			{
				ProgressSource = Component;
				break;
			}
		}
	}

	const IRPGProgressSource* Source = Cast<IRPGProgressSource>(ProgressSource.Get());
	return Source ? Source->GetProgress().Level : RPGWandBeltTuning::LevelWithoutProgression;
}

void URPGWandBeltComponent::OnOwnerDeath(const FRPGDamageInfo& Info)
{
	StopCasting();
}

void URPGWandBeltComponent::StopCasting()
{
	bCasting = false;
	QueuedSlot = INDEX_NONE;
	BeamRemaining = 0.f;
	if (const UWorld* World = GetWorld())
	{
		World->GetTimerManager().ClearTimer(CastTimer);
		World->GetTimerManager().ClearTimer(QueueTimer);
	}
}

void URPGWandBeltComponent::ResetCooldowns()
{
	WandStates.Reset();
	NextCastTime = 0.0;
}

void URPGWandBeltComponent::Notify(const FText& Message)
{
	const double Now = GetWorld()->GetTimeSeconds();
	URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (Events && Now >= NextNotifyTime)
	{
		NextNotifyTime = Now + RPGWandBeltTuning::NotifyInterval;
		Events->OnNotification.Broadcast(Message);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Casting

ARPGMageCharacter* URPGWandBeltComponent::GetMage() const
{
	return Cast<ARPGMageCharacter>(GetOwner());
}

FVector URPGWandBeltComponent::GetMuzzle() const
{
	const ARPGMageCharacter* Mage = GetMage();
	return Mage->GetActorLocation() + Mage->GetAimDirection() * 55.f + FVector(0.f, 0.f, 15.f);
}

FRPGSpellCast URPGWandBeltComponent::MakeCast(const FCastOrder& Order, const FRPGSpellRow& Row) const
{
	const URPGStatsComponent* Stats = GetMage()->GetStats();
	const auto GetTotal = [Stats, &Order](ERPGStat Stat) { return Stats->GetStat(Stat) + Order.WandStats.FindRef(Stat); };

	FRPGSpellCast Spell;
	const float Area = FMath::Max(0.3f, 1.f + Stats->GetStat(ERPGStat::AreaSize));
	Spell.Row = RPGSpellFusion::ScaleArea(Row, Area);
	Spell.Look = RPGWandFX::MakeLook(Row);
	Spell.WandId = Order.WandId;
	Spell.Caster = GetOwner();
	Spell.SpellPower = FMath::Max(0.f, GetTotal(ERPGStat::SpellPower)) * Order.Power;
	const float ArcaneCrit = Row.Infusions.Contains(ERPGElement::Arcane) ? RPGWandBeltTuning::ArcaneCrit : 0.f;
	Spell.CritChance = FMath::Clamp(GetTotal(ERPGStat::CritChance) + ArcaneCrit, 0.f, 1.f);
	Spell.CritDamage = FMath::Max(1.f, GetTotal(ERPGStat::CritDamage));
	Spell.AfflictionPower = Stats->GetStat(ERPGStat::AfflictionPower);
	Spell.PostureScale = FMath::Max(0.1f, 1.f + Stats->GetStat(ERPGStat::PostureDamage)) * (Stats->HasPerk(ERPGPerk::StaminaThief) ? RPGWandBeltTuning::ThiefPosture : 1.f)
		* (Order.Slot == RPGWandBelt::Skill && Stats->HasPerk(ERPGPerk::Breaker) ? RPGWandBeltTuning::BreakerPosture : 1.f);
	Spell.OpeningScale = Stats->HasPerk(ERPGPerk::OpeningBlow) ? RPGWandBeltTuning::OpeningPower : 1.f;
	Spell.Pierces = Order.Wand.Has(ERPGWandTrait::Piercing) ? 1 : 0;
	Spell.bSplits = Order.Wand.Has(ERPGWandTrait::Splitting);
	Spell.CritMana = Order.Wand.Has(ERPGWandTrait::Leech) ? RPGWandBeltTuning::LeechMana : 0.f;

	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (Data && Row.Payloads.Num() > 0)
	{
		TArray<FRPGSpellRow> Payloads;
		for (const FRPGSpellPayload& Payload : Row.Payloads)
		{
			const FRPGSpellRow* Base = Data->FindSpell(Payload.SpellId);
			if (Base && !Base->IsFused())
			{
				FRPGSpellRow Grown = RPGSpellFusion::Grow(*Base, Payload.Copies);
				Grown.Damage *= Payload.Power;
				Payloads.Add(RPGSpellFusion::ScaleArea(Grown, Area));
			}
		}
		Spell.Payloads = MakeShared<TArray<FRPGSpellRow>>(MoveTemp(Payloads));
	}
	return Spell;
}

bool URPGWandBeltComponent::CanPay(float Mana, bool bBlood) const
{
	const ARPGMageCharacter* Mage = GetMage();
	if (!Mage)
	{
		return false;
	}
	if (!bBlood)
	{
		return Mage->GetStats()->GetMana() >= Mage->GetStats()->GetPrice(Mana);
	}
	// The wand never kills its owner.
	const URPGHealthComponent* Health = Mage->GetHealth();
	return Mana <= 0.f || Health->GetHealth() + Health->GetShield() > Mana * RPGWandBeltTuning::HealthPerMana + 1.f;
}

bool URPGWandBeltComponent::PayForCast(float Mana, bool bBlood, bool bExplain, bool& bOutPlain)
{
	const ARPGMageCharacter* Mage = GetMage();
	bOutPlain = false;
	if (!CanPay(Mana, bBlood))
	{
		bOutPlain = Mage && Mage->GetStats()->AllowsPlainBlows();
		if (!bOutPlain && bExplain)
		{
			Notify(bBlood ? NSLOCTEXT("RPGWandBelt", "NoBlood", "Not enough blood left")
				: FText::FromString(RPGClasses::NameResource(NSLOCTEXT("RPGWandBelt", "NoMana", "Not enough mana").ToString(), Mage ? Mage->GetStats()->GetResource() : ERPGResource::Mana)));
		}
		return bOutPlain;
	}
	if (!bBlood)
	{
		return Mage->GetStats()->TrySpendMana(Mage->GetStats()->GetPrice(Mana));
	}
	if (Mana <= 0.f)
	{
		return true;
	}

	URPGHealthComponent* Health = Mage->GetHealth();
	FRPGDamageInfo Wound;
	// Armor does not make the drink cheaper.
	Wound.Amount = Mana * RPGWandBeltTuning::HealthPerMana * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
	Wound.Element = ERPGElement::Physical;
	Wound.SourceTeam = ERPGTeam::Neutral;
	Wound.SourceId = TEXT("BloodWand");
	Wound.HitLocation = GetMuzzle();
	Wound.Instigator = GetOwner();
	// The price is due even while nothing else can hurt the mage.
	const bool bProtected = Health->IsInvulnerable();
	Health->SetInvulnerable(false);
	Health->ApplyDamage(Wound);
	Health->SetInvulnerable(bProtected);
	return true;
}

void URPGWandBeltComponent::QueueCast(int32 SlotIndex, float Delay)
{
	QueuedSlot = SlotIndex;
	GetWorld()->GetTimerManager().SetTimer(QueueTimer, this, &URPGWandBeltComponent::CastQueued, FMath::Max(0.01f, Delay), false);
}

void URPGWandBeltComponent::CastQueued()
{
	const int32 SlotIndex = QueuedSlot;
	QueuedSlot = INDEX_NONE;
	if (SlotIndex == INDEX_NONE || GetWorld()->GetTimeSeconds() > QueuedUntil)
	{
		return;
	}
	if (bCasting || (Melee && Melee->IsCarried()))
	{
		// Still in the air. The key waits with it.
		QueueCast(SlotIndex, 0.04f);
		return;
	}
	TryCast(SlotIndex, false, true);
}

const FRPGBlowRow* URPGWandBeltComponent::GetNextBlow(ERPGWeaponFamily Family, bool bPressed, bool& bOutDash) const
{
	bOutDash = false;
	const FRPGComboRow* Combo = RPGCombo::Find(Family);
	const ARPGMageCharacter* Mage = GetMage();
	if (!Combo || !Mage)
	{
		return nullptr;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	const double Dashed = Mage->GetLastDash();
	const bool bTowards = (Mage->GetDashDirection() | Mage->GetAimDirection()) > RPGWandBeltTuning::DashStrikeDot;
	if (Dashed > StruckDash && Now - Dashed <= RPGWandBeltTuning::DashStrikeWindow && (bPressed || bTowards))
	{
		bOutDash = true;
		return &Combo->DashStrike;
	}
	return &Combo->Blows[Now < ChainUntil ? ChainIndex % Combo->Blows.Num() : 0];
}

void URPGWandBeltComponent::OnDash()
{
	UWorld* World = GetWorld();
	if (!World || !Melee)
	{
		return;
	}
	const double Now = World->GetTimeSeconds();
	// What has been paid for still goes off. A strike that is only wound up is dropped, and its place in the chain kept.
	const bool bStrike = !bCasting || PendingCast.Slot == RPGWandBelt::Strike;
	if (!bStrike)
	{
		return;
	}
	if (bCasting)
	{
		bCasting = false;
		World->GetTimerManager().ClearTimer(CastTimer);
		ChainIndex = LastBlow;
	}
	static const FName StrikeId(TEXT("Strike"));
	if (FWandState* State = WandStates.Find(StrikeId))
	{
		State->ReadyTime = FMath::Min(State->ReadyTime, Now + RPGWandBeltTuning::DashStrikeDelay);
	}
	// Neither sooner nor later: nobody strikes while the roll protects them.
	NextCastTime = Now + RPGWandBeltTuning::DashStrikeDelay;
	ChainUntil = FMath::Max(ChainUntil, Now + RPGWandBeltTuning::ChainPause);
	Melee->BreakOff();
	if (QueuedSlot != INDEX_NONE)
	{
		QueuedUntil = Now + RPGWandBeltTuning::DashStrikeWindow;
		QueueCast(QueuedSlot, static_cast<float>(RPGWandBeltTuning::DashStrikeDelay) + 0.01f);
	}
}

void URPGWandBeltComponent::TryCast(int32 SlotIndex, bool bExplain, bool bPressed)
{
	ARPGMageCharacter* Mage = GetMage();
	UWorld* World = GetWorld();
	if (!Mage || !World || !Mage->GetHealth()->IsAlive())
	{
		return;
	}
	// A key that waits for the cast delay goes first. A held button retries every frame and would always win otherwise.
	if (!bExplain && QueuedSlot != INDEX_NONE)
	{
		return;
	}

	const bool bStrike = SlotIndex == RPGWandBelt::Strike;
	const FRPGItemRow* Wand = GetBeltWand(0);
	const FRPGSpellRow* Row = FindAttack(Wand, SlotIndex);
	if (!Row)
	{
		if (bExplain)
		{
			Notify(FText::Format(NSLOCTEXT("RPGWandBelt", "Empty", "Your hands are empty. Open your bag with [{0}]"), FText::FromString(RPGKeys::GetKeyLabel(ERPGAction::Bag))));
		}
		return;
	}

	const double Now = World->GetTimeSeconds();
	if (Mage->IsHindered())
	{
		return;
	}
	if (bExplain)
	{
		// A press of its own. It is remembered for a moment, whatever it has to wait for.
		QueuedUntil = Now + (Mage->IsRolling() ? RPGWandBeltTuning::DashStrikeWindow : RPGWandBeltTuning::BufferSeconds + 0.02);
	}
	const FName StateId = GetStateId(*Wand, SlotIndex);
	const FWandState* Known = WandStates.Find(StateId);
	if (Known && Now < Known->ReadyTime)
	{
		// Pressed a little too early: the blow follows as soon as it can.
		const float Wait = static_cast<float>(FMath::Max(Known->ReadyTime, NextCastTime) - Now);
		if (bExplain && (Wait <= RPGWandBeltTuning::BufferSeconds || Mage->IsRolling()))
		{
			UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: a blow is buffered for %.2f s"), Wait);
			QueueCast(SlotIndex, Wait + 0.01f);
		}
		return;
	}
	if (bCasting || Now < NextCastTime)
	{
		if (bExplain && (NextCastTime - Now <= RPGWandBeltTuning::BufferSeconds || Mage->IsRolling()))
		{
			QueueCast(SlotIndex, static_cast<float>(NextCastTime - Now) + 0.01f);
		}
		return;
	}
	if (Melee->IsCarried())
	{
		if (bExplain)
		{
			QueueCast(SlotIndex, 0.08f);
		}
		return;
	}

	FCastOrder Order;
	Order.WandId = Wand->Id;
	Order.SpellId = Row->Id;
	Order.Slot = SlotIndex;
	Order.Wand = Wand->Wand;
	Order.WandStats = Wand->Stats;
	if (bStrike)
	{
		// Quick, plain and free: what is special about a weapon is in its own attack.
		Order.Wand.Traits.Reset();
		Order.Wand.SpellsPerCast = 1;
	}
	const FRPGWandProps& Props = Order.Wand;
	// A strike is the part of the chain that it has come to, and everything from here on works with that row.
	bool bDashStrike = false;
	const FRPGBlowRow* Blow = bStrike ? GetNextBlow(Row->Family, bPressed, bDashStrike) : nullptr;
	FRPGBlowRow Forged;
	if (Blow)
	{
		// The grip and the piece of this blow give it its shape.
		Order.BlowIndex = (bDashStrike || Now >= ChainUntil ? 0 : ChainIndex) + 1;
		Forged = *Blow;
		RPGForge::ShapeBlow(*URPGDataSubsystem::Get(this), Props, Order.BlowIndex, bDashStrike, Forged);
		Blow = &Forged;
	}
	const FRPGSpellRow Shaped = Blow ? RPGCombo::MakeRow(*Row, *Blow) : *Row;
	Row = &Shaped;
	const RPGWandCraft::FAttackNumbers Numbers = RPGWandCraft::GetNumbers(*Wand, *Row);

	const float Breath = !bStrike ? RPGForge::GetBondStamina(Props) : (bDashStrike && Mage->GetStats()->HasPerk(ERPGPerk::RollingStrike)) ? 0.f : Blow ? Blow->Stamina : RPGWandBeltTuning::PlainStamina;
	if (!bStrike && Breath > 0.f && !Mage->GetStats()->CanSpendStamina(Breath) && !Mage->GetStats()->HasPerk(ERPGPerk::BloodPrice))
	{
		// Before anything is paid. It says so itself.
		Mage->GetStats()->TrySpendStamina(Breath, bPressed);
		return;
	}
	const bool bFree = (Props.Has(ERPGWandTrait::ThirdFree) && Known && Known->Casts % 3 == 2) || (!bStrike && RPGForge::IsGraftAwake(GetOwner(), *Wand));
	if (!PayForCast(bFree || bStrike ? 0.f : Numbers.Mana, Props.Has(ERPGWandTrait::Blood), bExplain, Order.bPlain))
	{
		return;
	}

	if (!Mage->GetStats()->TrySpendStamina(Breath, bPressed))
	{
		UE_CLOG(RPGCombatTrace::IsOn() && bPressed, LogRPG, Display, TEXT("Combat: no strike, %.0f stamina"), Mage->GetStats()->GetStamina());
		return;
	}

	// The shield gives back what it holds before anything else begins.
	Melee->LowerGuard();

	const double Pause = Now - LastCastTime;
	FrenzyStacks = Pause < RPGWandBeltTuning::FrenzyPause ? FMath::Min(FrenzyStacks + 1, RPGWandBeltTuning::MaxFrenzyStacks) : 0;
	const float Haste = Props.Has(ERPGWandTrait::Frenzy) ? 1.f - RPGWandBeltTuning::FrenzyPerStack * FrenzyStacks : 1.f;
	const bool bOvercharged = Props.Has(ERPGWandTrait::Overcharge) && Pause >= RPGWandBeltTuning::OverchargePause;
	Order.Power = (bOvercharged ? RPGWandBeltTuning::OverchargePower : 1.f) * (bStrike ? RPGWandBeltTuning::StrikePower : 1.f);
	if (!bStrike)
	{
		// What the rules leave of a merged weapon, docs/POWER.md. A strike that is done in a big way is a little weaker as well.
		Order.Power *= Props.Measure * (Row->Id == GreatStrike ? 1.f / (1.f + RPGWandBeltTuning::MixLoss) : 1.f);
	}
	Order.Power *= Mage->GetStats()->IsCornered() ? RPGWandBeltTuning::CorneredPower : 1.f;
	Order.Power *= bDashStrike && Mage->GetStats()->HasPerk(ERPGPerk::RollingStrike) ? RPGWandBeltTuning::RollingPower : 1.f;
	Order.Power *= Pause >= RPGWandBeltTuning::PatienceSeconds && Mage->GetStillSeconds() >= RPGWandBeltTuning::PatienceSeconds && Mage->GetStats()->HasPerk(ERPGPerk::Patience)
		? RPGWandBeltTuning::PatiencePower : 1.f;
	Order.bRepeats = Props.Has(ERPGWandTrait::Echoing) && FMath::FRand() < RPGWandBeltTuning::EchoChance;
	LastCastTime = Now;
	if (Order.bPlain)
	{
		Order.Power *= RPGWandBeltTuning::PlainPower;
		Order.bRepeats = false;
		Order.Wand.SpellsPerCast = 1;
	}

	const float Reduction = FMath::Clamp(Mage->GetStats()->GetStat(ERPGStat::CooldownReduction), 0.f, RPGWandBeltTuning::MaxCooldownReduction);
	const float Swiftness = 1.f / FMath::Max(RPGWandBeltTuning::MinSwiftness, 1.f + Mage->GetStats()->GetStat(ERPGStat::AttackSpeed));
	const float CastTime = FMath::Max(0.f, Row->CastTime) * Swiftness;
	FWandState& State = WandStates.FindOrAdd(StateId);
	State.CooldownTotal = Numbers.Cooldown * (bStrike ? 1.f : RPGWandBeltTuning::SkillRecharge) * Haste * (1.f - Reduction) * (Row->Cooldown <= RPGWandBeltTuning::QuickCooldown ? Swiftness : 1.f);
	State.MomentumLeft = Row->Twist == ERPGSpellTwist::Momentum ? State.CooldownTotal * RPGWandBeltTuning::MomentumShare : 0.f;
	State.ReadyTime = Now + State.CooldownTotal;
	State.Casts += Order.bPlain ? 0 : 1;
	NextCastTime = Now + CastTime + Props.CastDelay * Haste * Swiftness;
	if (Blow)
	{
		Order.Blow = *Blow;
		const int32 Done = bDashStrike ? 0 : Now < ChainUntil ? ChainIndex : 0;
		const int32 Length = RPGCombo::Find(Row->Family)->Blows.Num();
		LastBlow = Done;
		ChainIndex = (Done + 1) % FMath::Max(1, Length);
		ChainUntil = State.ReadyTime + RPGWandBeltTuning::ChainPause;
		StruckDash = bDashStrike ? Mage->GetLastDash() : StruckDash;
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: %s %s, %s %s, lands in %.2f s, next after %.2f s"),
			bDashStrike ? TEXT("dash strike") : *FString::Printf(TEXT("blow %d of %d"), Done + 1, Length), *Blow->Name.ToString(),
			*RPGCombatTrace::Name(Blow->Weight), *RPGCombatTrace::Name(Blow->Kind), CastTime, State.CooldownTotal);
	}

	if (!bStrike)
	{
		RPGForge::NoteOwnAttack(GetOwner(), *Wand);
	}

	// From here on it is finished. What only protects, carries away or goes on by itself leaves the feet free.
	const bool bFeetFree = Row->Shape == ERPGSpellShape::Shield || Row->Shape == ERPGSpellShape::Guard || Row->Shape == ERPGSpellShape::Shelter || Row->Shape == ERPGSpellShape::Blink;
	FRPGSpellCast Weighed;
	Weighed.Row = *Row;
	RPGCombo::Dress(Weighed);
	const int32 Weight = static_cast<int32>(Blow ? Blow->Weight : Weighed.Weight);
	if (!bFeetFree)
	{
		const float After = Blow ? FMath::Max(0.f, State.CooldownTotal - CastTime) * RPGWandBeltTuning::StrikeRecovery[Weight] : RPGWandBeltTuning::SkillRecovery[Weight];
		Mage->Commit(CastTime, CastTime + After, RPGWandBeltTuning::BlowWalk[Weight]);
	}
	else
	{
		Mage->EndRoll();
	}

	// Held wands keep facing the cursor until the next shot, or the body would swing back between two bolts.
	Mage->FaceAim(FMath::Max(CastTime + 0.25f, FMath::Min(State.CooldownTotal + 0.1f, 0.7f)));
	Mage->GetHeldWeapon()->Use(Order.WandId);
	const bool bWand = Row->Family == ERPGWeaponFamily::Wand;
	if (bWand)
	{
		Mage->GetVisual()->PlayBlow(Blow ? Blow->Action : FName(TEXT("Heavy")), TEXT("Cast"), Blow ? FMath::Max(0.24f, State.CooldownTotal * 0.95f) : CastTime + 0.22f,
			Blow ? CastTime + 0.03f : (CastTime + 0.22f) * URPGVisualComponent::BlowFraction);
	}
	else
	{
		Melee->WindUp(*Row, CastTime, Blow);
	}

	if (CastTime <= 0.01f)
	{
		Release(Order);
		return;
	}

	PendingCast = Order;
	bCasting = true;
	World->GetTimerManager().SetTimer(CastTimer, this, &URPGWandBeltComponent::ReleasePendingCast, CastTime, false);
	// Runes and streaming power are for mages. Steel only needs to be raised.
	if (ARPGSpellFXManager* FX = bWand ? ARPGSpellFXManager::Get(this) : nullptr)
	{
		FX->BeginCast(GetMuzzle(), RPGWandFX::MakeLook(*Row), CastTime, (Row->IsFused() ? 1.45f : 1.f) * Order.Power);
	}
}

void URPGWandBeltComponent::ReleasePendingCast()
{
	bCasting = false;
	const ARPGMageCharacter* Mage = GetMage();
	if (Mage && Mage->GetHealth()->IsAlive())
	{
		Release(PendingCast);
	}
}

void URPGWandBeltComponent::Release(const FCastOrder& Order)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGSpellRow* Row = Data ? Data->FindSpell(Order.SpellId) : nullptr;
	if (!Row)
	{
		return;
	}
	const FRPGSpellRow Shaped = Order.Blow.IsSet() ? RPGCombo::MakeRow(*Row, Order.Blow.GetValue()) : *Row;
	Row = &Shaped;

	const int32 Copies = RPGWandCraft::GetCopies(Order.Wand, *Row);
	FRPGSpellCast Spell = MakeCast(Order, *Row);
	RPGCombo::Dress(Spell);
	if (Order.Blow.IsSet())
	{
		RPGCombo::Dress(Spell, Order.Blow.GetValue());
		Spell.BlowIndex = Order.BlowIndex;
		if (const FRPGSpellRow* Filling = Row->Family == ERPGWeaponFamily::Flask ? Data->FindSpell(Order.Wand.SpellId) : nullptr)
		{
			// The chain throws what is in the flask.
			Spell.Row.Element = Filling->Element;
			Spell.Row.Color = Filling->Color;
			Spell.Look = RPGWandFX::MakeLook(*Filling);
		}
		RPGForge::Dress(*Data, Order.Wand, Spell);
		// Blades have their sounds from RPGMeleeComponent.
		if (Row->Family == ERPGWeaponFamily::Wand && Order.Blow->Weight == ERPGBlowWeight::Finisher)
		{
			URPGEventSubsystem::PlayCue(this, TEXT("FinisherWand"));
		}
		if (Row->Family == ERPGWeaponFamily::Wand && Order.Blow->Action == FName(TEXT("DashStrike")))
		{
			URPGEventSubsystem::PlayCue(this, TEXT("DashStrike"));
		}
	}
	if (Order.bPlain)
	{
		Spell.Payloads.Reset();
	}
	if (Row->Damage > 0.f && Row->Shape != ERPGSpellShape::Shield && Row->Shape != ERPGSpellShape::Shelter && GetMage()->TakeDodgeBonus())
	{
		Spell.SpellPower *= RPGWandBeltTuning::DodgePower;
		Spell.PostureScale *= GetMage()->GetStats()->HasPerk(ERPGPerk::Riposte) ? RPGWandBeltTuning::RipostePosture : 1.f;
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the blow after a perfect dodge is %.1f times as strong"), RPGWandBeltTuning::DodgePower);
	}
	Spell.SpellPower *= RPGWandCraft::GetCopyPower(Copies);
	RPGSpellCombat::RememberLook(Spell, GetWorld());
	if (Row->Shape != ERPGSpellShape::Guard && Row->Shape != ERPGSpellShape::Shelter && Melee->TakeAmbush())
	{
		Spell.CritChance = 1.f;
	}
	float TwinPower = 0.f;
	if (const FRPGSpellRow* Twin = Order.Slot == RPGWandBelt::Skill && !Order.bPlain ? RPGForge::FindTwin(*Data, Order.Wand, TwinPower) : nullptr)
	{
		FRPGSpellCast Second = MakeCast(Order, *Twin);
		RPGCombo::Dress(Second);
		const int32 Twins = RPGWandCraft::GetCopies(Order.Wand, *Twin);
		Second.SpellPower *= TwinPower * RPGWandCraft::GetCopyPower(Twins);
		for (int32 Index = 0; Index < Twins; ++Index)
		{
			ReleaseLater(Second, Order.Wand.Spread, Index, RPGWandBeltTuning::TwinDelay + RPGWandBeltTuning::CopyInterval * Index);
		}
	}
	if (Row->Shape == ERPGSpellShape::Guard)
	{
		Melee->RaiseGuard(Spell, Order.Slot);
		return;
	}
	if (const FName Cue = FindFamilyCue(Row->Family, Spell.Weight == ERPGBlowWeight::Finisher, Spell.BlowIndex == 2); !Cue.IsNone())
	{
		URPGEventSubsystem::PlayCue(this, Cue);
	}
	// The leap back is made for somebody who is close.
	if (Row->Family == ERPGWeaponFamily::Bow && Row->Shape == ERPGSpellShape::Projectile && Row->Recoil <= 0.f)
	{
		const AActor* Aimed = RPGMeleeCombat::FindAimed(*GetMage(), RPGWandBeltTuning::BowRoom + GetMage()->GetSimpleCollisionRadius());
		Spell.SpellPower *= Aimed ? RPGWandBeltTuning::BowTooClose : 1.f;
		UE_CLOG(RPGCombatTrace::IsOn() && Aimed, LogRPG, Display, TEXT("Combat: too close for an arrow"));
	}
	if (Row->Family == ERPGWeaponFamily::Flask && Row->Shape == ERPGSpellShape::Projectile && Row->Path == ERPGSpellPath::Straight)
	{
		// Vials break where they were aimed at, and not behind it.
		const float Wanted = static_cast<float>(FVector::Dist2D(GetMage()->GetAimPoint(), GetMage()->GetActorLocation()));
		Spell.Row.Range = FMath::Clamp(Wanted, RPGWandBeltTuning::ShortestThrow, FMath::Max(RPGWandBeltTuning::ShortestThrow, Spell.Row.Range));
	}
	if (ARPGSpellFXManager* FX = Row->Family == ERPGWeaponFamily::Wand ? ARPGSpellFXManager::Get(this) : nullptr)
	{
		const FVector Direction = GetMage()->GetAimDirection();
		const float Power = (Row->IsFused() ? 2.f : Row->CastTime > 0.01f ? 1.6f : 0.8f) * Order.Power;
		FX->CastFlash(GetMuzzle(), Direction, Spell.Look, Power);
		if (Row->IsFused())
		{
			FX->Shake(0.35f);
		}
		FX->SpawnNiagara(Row->CastFX, GetMuzzle(), Direction.Rotation());
	}

	ReleaseShape(Spell, Copies, Order.Wand.Spread, 0);
	if (!Order.bPlain && Spell.Row.Recoil > 0.f)
	{
		Melee->ThrowBack(Spell, nullptr);
	}
	// Projectiles leave as a fan, everything else follows one after the other.
	const bool bFan = Row->Shape == ERPGSpellShape::Projectile;
	int32 Later = 0;
	for (int32 Index = 1; Index < Copies && !bFan; ++Index)
	{
		ReleaseLater(Spell, Order.Wand.Spread, Index, RPGWandBeltTuning::CopyInterval * ++Later);
	}
	// The trait can only be on a wand whose attack may be repeated, but a merge may have put it into another one.
	if (Order.bRepeats && RPGWandCraft::Suits(ERPGWandTrait::Echoing, *Row))
	{
		ReleaseLater(Spell, Order.Wand.Spread, 0, RPGWandBeltTuning::CopyInterval * ++Later);
	}
}

void URPGWandBeltComponent::ReleaseLater(const FRPGSpellCast& Spell, float Spread, int32 CopyIndex, float Delay)
{
	FTimerHandle Handle;
	GetWorld()->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(this, [this, Spell, Spread, CopyIndex]()
	{
		const ARPGMageCharacter* Mage = GetMage();
		if (Mage && Mage->GetHealth()->IsAlive())
		{
			ReleaseShape(Spell, 1, Spread, CopyIndex);
		}
	}), Delay, false);
}

void URPGWandBeltComponent::ReleaseShape(const FRPGSpellCast& Spell, int32 Copies, float Spread, int32 CopyIndex)
{
	switch (Spell.Row.Shape)
	{
	case ERPGSpellShape::Projectile:
		ReleaseProjectiles(Spell, Copies, Spread);
		break;
	case ERPGSpellShape::Nova:
		ReleaseNova(Spell);
		break;
	case ERPGSpellShape::GroundArea:
		ReleaseGroundArea(Spell, CopyIndex);
		break;
	case ERPGSpellShape::Chain:
		ReleaseChain(Spell);
		break;
	case ERPGSpellShape::Beam:
		ReleaseBeam(Spell);
		break;
	case ERPGSpellShape::Blink:
		ReleaseBlink(Spell);
		break;
	case ERPGSpellShape::Shield:
		// Shields have no damage to deal, so Damage is how much they absorb.
		ARPGSpellShield::Raise(GetOwner(), Spell, Spell.Row.Damage * Spell.SpellPower);
		break;
	default:
		Melee->Release(Spell);
		break;
	}
}

void URPGWandBeltComponent::OnDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	// Wounds that burn or bleed name the weapon as well, but they do not push.
	const ARPGMageCharacter* Mage = GetMage();
	const FRPGItemRow* Held = Info.bExecution && Info.Instigator == GetOwner() && Mage && Mage->GetStats()->HasPerk(ERPGPerk::Encore) ? GetBeltWand(0) : nullptr;
	if (FWandState* Ready = Held ? WandStates.Find(Held->Id) : nullptr)
	{
		Ready->ReadyTime = FMath::Min(Ready->ReadyTime, GetWorld()->GetTimeSeconds());
	}
	FWandState* State = Info.SourceTeam == ERPGTeam::Player && !Info.Knockback.IsNearlyZero() ? WandStates.Find(Info.SourceId) : nullptr;
	if (State && State->MomentumLeft > 0.f)
	{
		const float Taken = FMath::Min(State->MomentumLeft, RPGWandBeltTuning::MomentumSeconds);
		State->MomentumLeft -= Taken;
		State->ReadyTime -= Taken;
	}
}

void URPGWandBeltComponent::OnEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	// Damage names the wand that dealt it.
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Wand = Data ? Data->FindItem(Event.KillingBlow.SourceId) : nullptr;
	const FRPGSpellRow* Row = FindAttack(Wand, RPGWandBelt::Skill);
	const UWorld* World = GetWorld();
	if (!Row || !World || !GetMage())
	{
		return;
	}

	const double Now = World->GetTimeSeconds();
	if (Row->Twist == ERPGSpellTwist::RefundOnKill)
	{
		if (FWandState* State = WandStates.Find(Wand->Id))
		{
			State->ReadyTime -= RPGWandBeltTuning::RefundSeconds;
		}
	}

	if (!Wand->Wand.Has(ERPGWandTrait::KillEcho) || Now < NextKillEchoTime || !RPGWandCraft::Suits(ERPGWandTrait::KillEcho, *Row))
	{
		return;
	}
	NextKillEchoTime = Now + RPGWandBeltTuning::KillEchoInterval;

	FCastOrder Order;
	Order.SpellId = Row->Id;
	Order.WandStats = Wand->Stats;
	Order.Power = RPGWandBeltTuning::KillEchoPower * Wand->Wand.Measure;
	// Without a wand id, so that a kill by the echo cannot set off another one.
	FRPGSpellCast Echo = MakeCast(Order, *Row);
	Echo.Payloads.Reset();
	// The killer is still in the middle of its own hits, so the echo waits a moment.
	const TWeakObjectPtr<UWorld> WeakWorld(GetWorld());
	const FVector Location = Event.Location + FVector(0.f, 0.f, 60.f);
	const FVector Direction = Event.KillingBlow.Knockback.GetSafeNormal2D();
	FTimerHandle Handle;
	World->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateLambda([WeakWorld, Echo, Location, Direction]()
	{
		RPGSpellCombat::CastAt(Echo, WeakWorld.Get(), Location, Direction, nullptr, 6);
	}), RPGWandBeltTuning::KillEchoDelay, false);
}

// ---------------------------------------------------------------------------------------------------------------------
// Shapes

void URPGWandBeltComponent::ReleaseProjectiles(const FRPGSpellCast& Spell, int32 Copies, float Spread)
{
	const ARPGMageCharacter* Mage = GetMage();
	const int32 Number = FMath::Clamp(Spell.Row.Count * Copies, 1, 16);
	const bool bCarries = Spell.GetPayloadCount() > 0;
	// The payloads are divided among a few of a fan, evenly from the middle outwards, or every nail would set off a nova.
	const int32 Carriers = FMath::Min(Number, RPGWandBeltTuning::MaxCarriers);
	const int32 Every = FMath::DivideAndRoundUp(Number, Carriers);
	FRPGSpellCast Plain = Spell;
	Plain.Payloads.Reset();
	for (int32 Index = 0; Index < Number; ++Index)
	{
		const float Yaw = (Index - (Number - 1) * 0.5f) * Spell.Row.FanDegrees + FMath::FRandRange(-Spread, Spread);
		const FVector Direction = Mage->GetAimDirection().RotateAngleAxis(Yaw, FVector::UpVector);
		const bool bCarrier = bCarries && FMath::Abs(Index - Number / 2) % Every == 0;
		// From the centre of the body, so that enemies touching the mage are hit too.
		ARPGSpellProjectile::Launch(GetWorld(), bCarrier ? Spell : Plain, Mage->GetActorLocation() + FVector(0.f, 0.f, 10.f), Direction);
	}
}

void URPGWandBeltComponent::ReleaseNova(const FRPGSpellCast& Spell)
{
	const FVector Center = GetMage()->GetActorLocation();
	const FVector Direction = GetMage()->GetAimDirection();
	RPGSpellCombat::Nova(Spell, GetWorld(), Center, Direction);
	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Center, Direction, 0.85f);
	}
}

void URPGWandBeltComponent::ReleaseGroundArea(const FRPGSpellCast& Spell, int32 CopyIndex)
{
	const ARPGMageCharacter* Mage = GetMage();
	const FVector Origin = Mage->GetActorLocation();
	const FVector Offset = (Mage->GetAimPoint() - Origin) * FVector(1.f, 1.f, 0.f);
	FVector Target = Origin + Offset.GetClampedToMaxSize(Spell.Row.Range);
	if (CopyIndex > 0)
	{
		// Copies open to the left and to the right of the first.
		const FVector Side = Mage->GetAimDirection().RotateAngleAxis(CopyIndex % 2 == 0 ? 90.f : -90.f, FVector::UpVector);
		Target += Side * RPGWandBeltTuning::CopyOffset;
	}
	ARPGSpellGroundArea::Open(GetWorld(), Spell, RPGTerrain::Drop(this, FVector(Target.X, Target.Y, 0.0)), CopyIndex > 0);
}

void URPGWandBeltComponent::ReleaseChain(const FRPGSpellCast& Spell)
{
	const ARPGMageCharacter* Mage = GetMage();
	const FVector Origin = Mage->GetActorLocation();
	const FVector AimPoint = Mage->GetAimPoint();
	const FVector AimDirection = Mage->GetAimDirection();
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);

	AActor* Next = RPGMeleeCombat::FindAimed(*Mage, Spell.Row.Range);
	const FVector From = GetMuzzle();
	if (!Next)
	{
		// Nothing to hit: the bolt still cracks into the ground under the cursor.
		if (FX)
		{
			const FVector Offset = ((AimPoint - Origin) * FVector(1.f, 1.f, 0.f)).GetClampedToMaxSize(Spell.Row.Range);
			const FVector End(Origin.X + Offset.X, Origin.Y + Offset.Y, 5.0);
			FX->Lightning(From, End, Spell.Look, 9.f);
			FX->Explosion(End, 70.f, Spell.Look, 1.f);
			FX->Shake(0.25f);
		}
		return;
	}

	RPGSpellCombat::Chain(Spell, GetWorld(), From, Next, AimDirection);
}

void URPGWandBeltComponent::ReleaseBeam(const FRPGSpellCast& Spell)
{
	ActiveBeam = Spell;
	BeamRemaining = Spell.Row.Duration;
	BeamNextTick = FMath::Max(0.05f, Spell.Row.TickInterval);
	BeamNextPayload = 0.f;
	FireBeam();
	if (BeamRemaining > 0.f)
	{
		SetComponentTickEnabled(true);
	}
}

void URPGWandBeltComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Only runs while a beam with a duration is being channelled.
	BeamRemaining -= DeltaTime;
	if (BeamRemaining <= 0.f || !GetMage())
	{
		SetComponentTickEnabled(false);
		return;
	}
	BeamNextPayload -= DeltaTime;
	BeamNextTick -= DeltaTime;
	if (BeamNextTick <= 0.f)
	{
		BeamNextTick += FMath::Max(0.05f, ActiveBeam.Row.TickInterval);
		GetMage()->FaceAim(ActiveBeam.Row.TickInterval + 0.1f);
		FireBeam();
	}
}

void URPGWandBeltComponent::FireBeam()
{
	const ARPGMageCharacter* Mage = GetMage();
	const bool bStream = ActiveBeam.Row.Duration > 0.f;
	const FVector Direction = Mage->GetAimDirection();
	const float Lifetime = bStream ? FMath::Max(0.05f, ActiveBeam.Row.TickInterval) * 1.1f : 0.3f;
	const RPGSpellCombat::FBeamHit Result = RPGSpellCombat::BeamLine(ActiveBeam, GetWorld(), Mage->GetActorLocation(), GetMuzzle(), Direction, Mage, Lifetime);

	// A lance releases its payloads once, at the first enemy or where it ends. A stream does it again and again, but only into someone.
	AActor* First = Result.First.Get();
	if (ActiveBeam.GetPayloadCount() == 0 || BeamNextPayload > 0.f || (bStream && !First))
	{
		return;
	}
	BeamNextPayload = RPGWandBeltTuning::StreamPayloadInterval;
	const FVector Location = First ? First->GetActorLocation() : Result.End;
	for (int32 Index = 0; Index < ActiveBeam.GetPayloadCount(); ++Index)
	{
		RPGSpellCombat::CastPayload(ActiveBeam, Index, GetWorld(), Location, Direction,
			bStream ? RPGWandBeltTuning::StreamPayloadDamage : RPGWandBeltTuning::LancePayloadDamage, Result.First.Get(), bStream ? 3 : 6);
	}
	RPGSpellCombat::RememberLook(ActiveBeam, GetWorld());
}

void URPGWandBeltComponent::ReleaseBlink(const FRPGSpellCast& Spell)
{
	ARPGMageCharacter* Mage = GetMage();
	const FVector Start = Mage->GetActorLocation();
	const FVector Direction = Mage->GetAimDirection();
	const float Wanted = static_cast<float>(FVector::Dist2D(Mage->GetAimPoint(), Start));
	const float Distance = RPGMeleeCombat::FindClearWay(*Mage, Direction,
		FMath::Clamp(Wanted, FMath::Min(RPGWandBeltTuning::MinBlinkDistance, Spell.Row.Range), Spell.Row.Range), false);
	if (Distance > 1.f)
	{
		RPGMeleeCombat::Land(*Mage, Start, Start + Direction * Distance);
	}
	const FVector Exit = Mage->GetActorLocation();

	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		if (Spell.Row.Element == ERPGElement::Physical)
		{
			// Through the floor and up again, with planks and dust instead of starlight.
			const FRPGFXLook Dust(ERPGElement::Physical);
			RPGMeleeFX::SmokePuff(GetWorld(), Start, 110.f, Dust, 5);
			RPGMeleeFX::Impact(GetWorld(), Exit, Spell.Row.Radius * 0.7f, Dust, 1.f, false);
			RPGMeleeFX::Cross(GetWorld(), FVector(Exit.X, Exit.Y, 60.0), Direction, Spell.Look);
		}
		else
		{
			FX->Blink(Start, Exit, Spell.Row.Radius, Spell.Look);
		}
		FX->FlashLight(Start, Spell.Look.LightColor(), 260.f, 800.f, 0.2f);
		if (Spell.GetPayloadCount() > 0)
		{
			RPGSpellCombat::ShowBlast(Spell, GetWorld(), Exit, Spell.Row.Radius, 1.2f);
		}
	}
	if (Spell.Row.Damage > 0.f)
	{
		RPGSpellCombat::HitArea(Spell, GetWorld(), Exit, Spell.Row.Radius, Direction);
	}

	for (int32 Index = 0; Index < Spell.GetPayloadCount(); ++Index)
	{
		switch ((*Spell.Payloads)[Index].Shape)
		{
		case ERPGSpellShape::GroundArea:
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Start, Direction, 0.9f);
			break;
		case ERPGSpellShape::Nova:
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Start, Direction, 0.7f);
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Exit, Direction, 0.7f);
			break;
		default:
			RPGSpellCombat::CastPayload(Spell, Index, GetWorld(), Exit, Direction, 0.85f, nullptr, 8);
			break;
		}
	}
}
