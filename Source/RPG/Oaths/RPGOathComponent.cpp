#include "Oaths/RPGOathComponent.h"

#include "Components/SceneComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Crafting/RPGWandCraft.h"
#include "Crafting/RPGWandFX.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Loot/RPGInventoryComponent.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"
#include "Player/RPGHeldWeaponComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"
#include "TimerManager.h"

namespace RPGOathTuning
{
	// The fight
	constexpr double QuietSeconds = 4.0;
	constexpr double AwakeRange = 2000.0;
	/** An enemy this close could be hit, so the clocks of the oaths run. */
	constexpr double ReachRange = 900.0;
	constexpr double LookInterval = 0.15;

	// Fervour: one for a kill, and for each of these shares of a boss
	constexpr int32 StepCount = 3;
	constexpr float Steps[StepCount] = { 3.f, 8.f, 15.f };
	constexpr float BossShare = 0.05f;

	// Warnings
	/** Of the time that an oath allows. */
	constexpr float WarnShare = 0.6f;
	/** Both are measured as danger. An enemy is close, or the player walks away from one. */
	constexpr float FacingDanger = 0.3f;
	constexpr float TurningDanger = 0.9f;
	/** How long a second press counts, and how soon after the first one it does. */
	constexpr double AskSeconds = 4.0;
	constexpr double AskPause = 0.25;

	// Dashes: away from the nearest enemy, and not at another one. Cosines.
	constexpr double AwayDot = -0.25;
	constexpr double TowardsDot = 0.5;
	constexpr double DashSpeed = 1200.0;
	constexpr int32 DashFrames = 4;

	// Honours and shames of the body
	/** Nothing throws an unmoved player back for so long after a blow was begun. */
	constexpr double SwingSeconds = 0.9;
	constexpr float FlinchScale = 2.f;
	constexpr float GlassScale = 1.25f;
	constexpr float SourScale = 0.67f;
	constexpr float DistractedScale = 0.8f;
	constexpr double WallRange = 330.0;
	constexpr double WallInterval = 0.6;
	constexpr float WallDamage = 0.7f;
	constexpr float WallKnockback = 1500.f;
	constexpr double MirrorInterval = 8.0;
	constexpr float MirrorShare = 3.f;
	constexpr double KingRange = 1100.0;
	constexpr float KneelSeconds = 2.6f;
	/** Of the maximum, for each kill. */
	constexpr float HarvestShare = 0.06f;
	constexpr double SafeSeconds = 4.0;
	constexpr int32 MaxBlood = 8;
}

URPGOathComponent::URPGOathComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGOathComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.AddUObject(this, &URPGOathComponent::HandleDamageDealt);
		Events->OnEnemyKilled.AddUObject(this, &URPGOathComponent::HandleEnemyKilled);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnFilterDamage.AddUObject(this, &URPGOathComponent::HandleFilter);
		Health->OnDeath.AddUObject(this, &URPGOathComponent::HandleDeath);
	}
}

void URPGOathComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnEnemyKilled.RemoveAll(this);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnFilterDamage.RemoveAll(this);
		Health->OnDeath.RemoveAll(this);
	}
	SetStrongest(nullptr);
	ClearMark();
	Echoes.Reset();
	Super::EndPlay(EndPlayReason);
}

void URPGOathComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const ARPGMageCharacter* Player = GetPlayer();
	if (!Player || !Player->GetHealth()->IsAlive())
	{
		return;
	}
	WatchFight(DeltaTime);
	WatchDash();
	WatchRule(DeltaTime);
	TickEchoes(DeltaTime);
}

// ---------------------------------------------------------------------------------------------------------------------
// Who and what

ARPGMageCharacter* URPGOathComponent::GetPlayer() const
{
	return Cast<ARPGMageCharacter>(GetOwner());
}

URPGInventoryComponent* URPGOathComponent::GetInventory() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

double URPGOathComponent::Now() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

void URPGOathComponent::Notify(const FString& Message) const
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnNotification.Broadcast(FText::FromString(Message));
	}
}

const FRPGItemRow* URPGOathComponent::GetSworn() const
{
	const URPGInventoryComponent* Inventory = GetInventory();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = Inventory && Data ? Inventory->GetSwornWeapon() : nullptr;
	return Weapon && RPGWandCraft::HasOaths(*Data, Weapon->Wand.Family) ? Weapon : nullptr;
}

const FRPGOathRow* URPGOathComponent::GetSwornOath() const
{
	const FRPGItemRow* Sworn = GetSworn();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	return Sworn && Data ? Data->FindOath(Sworn->Wand.OathId) : nullptr;
}

const FRPGOathRow* URPGOathComponent::FindOath(ERPGOathRule Rule) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName& Id : Data ? Data->GetOathIds() : TArray<FName>())
	{
		const FRPGOathRow* Oath = Data->FindOath(Id);
		if (Oath && Oath->Rule == Rule)
		{
			return Oath;
		}
	}
	return nullptr;
}

bool URPGOathComponent::HasRule(const TArray<FName>& Oaths, ERPGOathRule Rule) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	return Data && Oaths.ContainsByPredicate([Data, Rule](const FName& Id)
	{
		const FRPGOathRow* Oath = Data->FindOath(Id);
		return Oath && Oath->Rule == Rule;
	});
}

bool URPGOathComponent::HasHonour(const FRPGItemRow* Weapon, ERPGOathRule Rule) const
{
	return Weapon && HasRule(Weapon->Wand.Honours, Rule);
}

bool URPGOathComponent::HasShame(const FRPGItemRow* Weapon, ERPGOathRule Rule) const
{
	return Weapon && HasRule(Weapon->Wand.Shames, Rule);
}

bool URPGOathComponent::HasRedeemed(const FRPGItemRow* Weapon, ERPGOathRule Rule) const
{
	return Weapon && HasRule(Weapon->Wand.Redeemed, Rule);
}

FRPGFXLook URPGOathComponent::MakeLook(const FRPGOathRow& Oath)
{
	// Blood is a tint of steel in the effects, see RPGWandFX::MakeLook.
	const ERPGElement Element = Oath.Rule == ERPGOathRule::NoHealing ? ERPGElement::Physical : FRPGFXLook::FromColor(Oath.Color).Element;
	return FRPGFXLook(Element, Oath.Color);
}

// ---------------------------------------------------------------------------------------------------------------------
// The fight

bool URPGOathComponent::IsKeeping() const
{
	return bFight && !bBroken && GetSwornOath() != nullptr;
}

int32 URPGOathComponent::GetStep() const
{
	int32 Step = 0;
	while (Step < RPGOathTuning::StepCount && Fervour >= RPGOathTuning::Steps[Step] - 0.001f)
	{
		++Step;
	}
	return Step;
}

FRPGOathView URPGOathComponent::GetOath() const
{
	using namespace RPGOathTuning;
	FRPGOathView View;
	View.FightsNeeded = RPGWandCraft::FightsNeeded;
	const FRPGItemRow* Sworn = GetSworn();
	if (!Sworn)
	{
		return View;
	}
	View.WeaponId = Sworn->Id;
	const FRPGOathRow* Oath = GetSwornOath();
	if (!Oath)
	{
		return View;
	}
	View.OathId = Oath->Id;
	View.KeptFights = Sworn->Wand.KeptFights;
	View.BrokenFights = Sworn->Wand.BrokenFights;
	if (!bFight)
	{
		View.State = ERPGOathState::Waiting;
		return View;
	}
	if (bBroken)
	{
		View.State = ERPGOathState::Broken;
		return View;
	}
	View.Fervour = GetStep();
	const float From = View.Fervour > 0 ? Steps[View.Fervour - 1] : 0.f;
	View.FervourProgress = View.Fervour < StepCount ? FMath::Clamp((Fervour - From) / (Steps[View.Fervour] - From), 0.f, 1.f) : 1.f;
	View.Danger = GetDanger(*Oath);
	View.State = IsWarning(*Oath) ? ERPGOathState::Warning : ERPGOathState::Kept;
	return View;
}

float URPGOathComponent::GetDanger(const FRPGOathRow& Oath) const
{
	using namespace RPGOathTuning;
	switch (Oath.Rule)
	{
	case ERPGOathRule::NoRetreat: return bTurnsAway ? TurningDanger : bFaces ? FacingDanger : 0.f;
	case ERPGOathRule::StrongestFirst:
	case ERPGOathRule::TrueAim:
	case ERPGOathRule::NoRest: return FMath::Clamp(Clock / FMath::Max(0.1f, Oath.Limit), 0.f, 1.f);
	case ERPGOathRule::ThreeWounds: return FMath::Clamp(Wounds / FMath::Max(1.f, Oath.Limit), 0.f, 1.f);
	default: return Now() < AskedUntil ? 1.f : 0.f;
	}
}

bool URPGOathComponent::IsWarning(const FRPGOathRow& Oath) const
{
	return GetDanger(Oath) >= RPGOathTuning::WarnShare;
}

void URPGOathComponent::WatchFight(float DeltaTime)
{
	using namespace RPGOathTuning;
	const double Time = Now();
	if (Time >= NextLook)
	{
		NextLook = Time + LookInterval;
		LookAround();
	}
	if (!bFight)
	{
		return;
	}
	const FRPGItemRow* Sworn = GetSworn();
	if ((Sworn ? Sworn->Id : FName()) != FightWeapon)
	{
		// Only the console can take the sworn weapon away in a fight. What the other one did does not count for this one.
		EndFight(false);
	}
	else if (Time - LastBlood >= QuietSeconds && Awake.IsEmpty())
	{
		EndFight(true);
	}
}

void URPGOathComponent::LookAround()
{
	using namespace RPGOathTuning;
	const FVector Me = GetOwner()->GetActorLocation();
	Awake.Reset();
	bEnemyInReach = false;
	ARPGEnemyCharacter* Best = nullptr;
	double BestScore = 0.0;
	for (TActorIterator<ARPGEnemyCharacter> It(GetWorld()); It; ++It)
	{
		ARPGEnemyCharacter* Enemy = *It;
		if (!Enemy->IsEnemyAlive() || !Enemy->IsAwake() || Enemy->IsRooted())
		{
			continue;
		}
		const double Distance = FVector::Dist2D(Me, Enemy->GetActorLocation());
		if (Distance > AwakeRange)
		{
			continue;
		}
		Awake.Add(Enemy);
		bEnemyInReach |= Distance <= ReachRange;
		// Of equals the nearest, and the same one as long as nobody is clearly stronger.
		const double Score = Enemy->GetHealth()->GetMaxHealth() * (Enemy == Strongest.Get() ? 1.1 : 1.0) - Distance * 0.001;
		if (!Best || Score > BestScore)
		{
			Best = Enemy;
			BestScore = Score;
		}
	}
	SetStrongest(Best);
	UpdateMark();
}

void URPGOathComponent::SetStrongest(ARPGEnemyCharacter* Enemy)
{
	if (Strongest.Get() == Enemy && Enemy)
	{
		return;
	}
	if (URPGHealthComponent* Old = StrongestHealth.Get())
	{
		Old->OnFilterDamage.RemoveAll(this);
	}
	const FRPGOathRow* Oath = GetSwornOath();
	if (Oath && Oath->Rule == ERPGOathRule::StrongestFirst)
	{
		// A new one, a new chance.
		Clock = 0.f;
	}
	Strongest = Enemy;
	StrongestHealth = Enemy ? Enemy->GetHealth() : nullptr;
	if (URPGHealthComponent* New = StrongestHealth.Get())
	{
		New->OnFilterDamage.AddUObject(this, &URPGOathComponent::HandleStrongestFilter);
	}
}

void URPGOathComponent::UpdateMark()
{
	ARPGEnemyCharacter* Enemy = Strongest.Get();
	const FRPGItemRow* Sworn = GetSworn();
	const FRPGOathRow* Oath = GetSwornOath();
	const bool bHunted = Oath && Oath->Rule == ERPGOathRule::StrongestFirst && !bBroken;
	const bool bNeeded = Enemy && (bHunted || HasHonour(Sworn, ERPGOathRule::StrongestFirst) || HasRedeemed(Sworn, ERPGOathRule::StrongestFirst));
	if (bNeeded && MarkedActor.Get() == Enemy)
	{
		return;
	}
	ClearMark();
	const FRPGOathRow* Row = FindOath(ERPGOathRule::StrongestFirst);
	ARPGSpellFXManager* FX = bNeeded && Row ? ARPGSpellFXManager::Get(this) : nullptr;
	if (!FX)
	{
		return;
	}
	MarkedActor = Enemy;
	const float HalfHeight = Enemy->GetSimpleCollisionHalfHeight();
	const float Radius = Enemy->GetSimpleCollisionRadius();
	const FRPGFXLook Look = MakeLook(*Row);
	const auto AddPlace = [this, Enemy](float Height)
	{
		USceneComponent* Place = NewObject<USceneComponent>(Enemy);
		Place->SetMobility(EComponentMobility::Movable);
		Place->SetupAttachment(Enemy->GetRootComponent());
		Place->SetRelativeLocation(FVector(0.f, 0.f, Height));
		Place->RegisterComponent();
		Marks.Add(Place);
		return Place;
	};
	FX->AttachProjectile(AddPlace(4.f - HalfHeight), Look, FMath::Max(190.f, Radius * 4.2f), ERPGFXBody::GroundDisc);
	USceneComponent* Head = AddPlace(HalfHeight + 62.f);
	FX->AttachProjectile(Head, Look, 46.f, ERPGFXBody::Splinter);
	FX->AttachLight(Head, Row->Color * 3.f, 30.f, 380.f);
}

void URPGOathComponent::ClearMark()
{
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);
	for (const TWeakObjectPtr<USceneComponent>& Mark : Marks)
	{
		if (USceneComponent* Place = Mark.Get())
		{
			if (FX)
			{
				FX->Detach(Place);
				FX->ReleaseLight(Place);
			}
			Place->DestroyComponent();
		}
	}
	Marks.Reset();
	MarkedActor.Reset();
}

void URPGOathComponent::Touch()
{
	LastBlood = Now();
	if (!bFight)
	{
		BeginFight();
	}
}

void URPGOathComponent::BeginFight()
{
	const FRPGItemRow* Sworn = GetSworn();
	bFight = true;
	bBroken = false;
	FightWeapon = Sworn ? Sworn->Id : FName();
	LastBlood = Now();
	Fervour = 0.f;
	Deeds = 0.f;
	Wounds = 0;
	Clock = 0.f;
	Blood = 0;
	bWarned = false;
	AskedUntil = -1000.0;
}

void URPGOathComponent::EndFight(bool bCount)
{
	if (!bFight)
	{
		return;
	}
	const FRPGItemRow* Sworn = GetSworn();
	const FRPGOathRow* Oath = GetSwornOath();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	URPGInventoryComponent* Inventory = GetInventory();
	const bool bKept = !bBroken;
	const bool bCounts = bCount && Deeds >= RPGOathTuning::Steps[0] && Sworn && Oath && Data && Inventory;
	bFight = false;
	bBroken = false;
	Fervour = 0.f;
	Deeds = 0.f;
	Clock = 0.f;
	Wounds = 0;
	Blood = 0;
	AskedUntil = -1000.0;
	if (!bCounts)
	{
		return;
	}

	// The row is changed in place, so what it was before is remembered here.
	const int32 Before = bKept ? Sworn->Wand.KeptFights : Sworn->Wand.BrokenFights;
	RPGWandCraft::EDeed Deed = RPGWandCraft::EDeed::None;
	int32 After = Before;
	Inventory->EditWand(Sworn->Id, [Data, bKept, &Deed, &After](FRPGItemRow& Weapon)
	{
		Deed = RPGWandCraft::CountFight(*Data, Weapon, bKept);
		After = bKept ? Weapon.Wand.KeptFights : Weapon.Wand.BrokenFights;
	});
	switch (Deed)
	{
	case RPGWandCraft::EDeed::Honour: Notify(FString::Printf(TEXT("An honour: %s"), *Oath->HonourName)); break;
	case RPGWandCraft::EDeed::SleepingHonour: Notify(FString::Printf(TEXT("An honour: %s. It sleeps, for three are at work."), *Oath->HonourName)); break;
	case RPGWandCraft::EDeed::Shame: Notify(FString::Printf(TEXT("A shame: %s. An heir can redeem it."), *Oath->ShameName)); break;
	case RPGWandCraft::EDeed::Redeemed: Notify(FString::Printf(TEXT("Redeemed: %s"), *Oath->RedeemedName)); break;
	default:
		if (After != Before)
		{
			Notify(FString::Printf(TEXT("Oath %s, %d of %d"), bKept ? TEXT("kept") : TEXT("broken"), After, RPGWandCraft::FightsNeeded));
		}
		return;
	}
	URPGEventSubsystem::PlayCue(this, Deed == RPGWandCraft::EDeed::Shame ? TEXT("ShieldBreak") : TEXT("MergeSuccess"));
	UE_LOG(LogRPG, Display, TEXT("Oath: %s, deed %d by %s"), *Sworn->DisplayName, static_cast<int32>(Deed), *Oath->Id.ToString());
}

void URPGOathComponent::BreakOath()
{
	const FRPGOathRow* Oath = GetSwornOath();
	if (!IsKeeping() || !Oath)
	{
		return;
	}
	bBroken = true;
	Fervour = 0.f;
	Blood = 0;
	AskedUntil = -1000.0;
	Notify(FString::Printf(TEXT("Broken: \"%s\""), *Oath->Words));
	URPGEventSubsystem::PlayCue(this, TEXT("ShieldBreak"));
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		const FVector Blade = GetPlayer()->GetHeldWeapon()->GetBladePoint(0.6f);
		FX->Sparks(Blade, FVector::UpVector, 80.f, 16, 600.f, Oath->Color * 4.f);
		FX->Debris(Blade, 7, 500.f, 12.f, FLinearColor(0.2f, 0.2f, 0.22f));
		FX->Shake(0.35f);
	}
	UpdateMark();
}

void URPGOathComponent::AddFervour(float Amount)
{
	if (!bFight)
	{
		return;
	}
	Deeds += Amount;
	const FRPGOathRow* Oath = GetSwornOath();
	if (!Oath || bBroken)
	{
		return;
	}
	const int32 Before = GetStep();
	Fervour += Amount;
	const int32 Step = GetStep();
	if (Step > Before)
	{
		ShowStep(*Oath, Step);
	}
}

void URPGOathComponent::ShowStep(const FRPGOathRow& Oath, int32 Step) const
{
	URPGEventSubsystem::PlayCue(this, TEXT("ShieldUp"));
	const FVector Center = GetOwner()->GetActorLocation();
	const FLinearColor Light = Oath.Color * 4.f;
	if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
	{
		const FRPGFXLook Look = MakeLook(Oath);
		FX->RememberLook(Light, Look.Element, Look.Second);
		FX->Implosion(Center, 190.f, Light, 8 + 6 * Step, 0.3f);
		FX->FlashLight(Center + FVector(0.f, 0.f, 90.f), Light, 120.f * Step, 600.f, 0.4f);
		if (Step == RPGOathTuning::StepCount)
		{
			FX->Shockwave(FVector(Center.X, Center.Y, 12.0), 460.f, Light, 36.f, 0.4f);
			FX->Shake(0.5f);
		}
	}
	if (Step == RPGOathTuning::StepCount)
	{
		Notify(Oath.PowerText);
	}
}

void URPGOathComponent::ForceFervour(int32 Step)
{
	Touch();
	bBroken = false;
	Fervour = 0.f;
	AddFervour(Step > 0 ? RPGOathTuning::Steps[FMath::Min(Step, RPGOathTuning::StepCount) - 1] : 0.f);
}

// ---------------------------------------------------------------------------------------------------------------------
// The six rules

void URPGOathComponent::WatchRule(float DeltaTime)
{
	using namespace RPGOathTuning;
	const FRPGOathRow* Oath = GetSwornOath();
	const ARPGMageCharacter* Player = GetPlayer();
	const double Time = Now();
	ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this);

	// A glint when the next blow is a special one.
	const FRPGItemRow* Sworn = GetSworn();
	const bool bWaits = HasHonour(Sworn, ERPGOathRule::ThreeWounds) || (IsKeeping() && Oath->Rule == ERPGOathRule::ThreeWounds && GetStep() == StepCount);
	if (bFight && bWaits && !bSafeShown && Time - SafeSince >= SafeSeconds)
	{
		bSafeShown = true;
		if (FX)
		{
			const FVector Tip = Player->GetHeldWeapon()->GetBladePoint(0.9f);
			FX->Sparks(Tip, FVector::UpVector, 70.f, 10, 380.f, FLinearColor(3.f, 3.2f, 3.6f));
			FX->FlashLight(Tip, FLinearColor(3.f, 3.2f, 3.6f), 90.f, 420.f, 0.3f);
		}
	}

	if (!IsKeeping())
	{
		bTurnsAway = false;
		bFaces = false;
		return;
	}
	switch (Oath->Rule)
	{
	case ERPGOathRule::NoRetreat:
	{
		const double Range = Oath->Limit * 100.0;
		const FVector Me = Player->GetActorLocation();
		bFaces = Awake.ContainsByPredicate([&Me, Range](const TWeakObjectPtr<ARPGEnemyCharacter>& Enemy)
		{
			return Enemy.IsValid() && FVector::Dist2D(Me, Enemy->GetActorLocation()) < Range;
		});
		const FVector Walk = Player->GetLastMovementInputVector();
		bTurnsAway = bFaces && !Walk.IsNearlyZero() && IsRetreat(Walk.GetSafeNormal2D(), Range);
		break;
	}
	case ERPGOathRule::StrongestFirst:
	{
		const ARPGEnemyCharacter* Prey = Strongest.Get();
		const bool bInReach = Prey && Prey->IsEnemyAlive() && FVector::Dist2D(Prey->GetActorLocation(), Player->GetActorLocation()) <= ReachRange;
		Clock += bInReach ? DeltaTime : 0.f;
		break;
	}
	case ERPGOathRule::NoRest:
		Clock += bEnemyInReach ? DeltaTime : 0.f;
		break;
	default:
		break;
	}

	const bool bWarning = IsWarning(*Oath);
	// Walking away is no reason to make a noise every time.
	if (bWarning && !bWarned && Oath->Rule != ERPGOathRule::NoRetreat)
	{
		URPGEventSubsystem::PlayCue(this, TEXT("ShieldHit"));
	}
	bWarned = bWarning;
	if ((Oath->Rule == ERPGOathRule::StrongestFirst || Oath->Rule == ERPGOathRule::NoRest) && Clock >= Oath->Limit)
	{
		BreakOath();
		return;
	}

	// The blade spits, more with every step.
	const int32 Step = GetStep();
	const URPGHeldWeaponComponent* Held = Player->GetHeldWeapon();
	if (FX && Step > 0 && Time >= NextEmber && Held->GetShown() == FightWeapon)
	{
		NextEmber = Time + 0.36 / Step;
		const FVector Point = Held->GetBladePoint(FMath::FRandRange(0.35f, 1.f));
		const FLinearColor Light = Oath->Color * 4.f;
		FX->Sparks(Point, FVector::UpVector, 55.f, Step, 170.f, Light);
		FX->FlashLight(Point, Light, 9.f * Step, 260.f, 0.35f);
	}
}

bool URPGOathComponent::IsRetreat(const FVector& Direction, double Range) const
{
	const FVector Me = GetOwner()->GetActorLocation();
	double Nearest = Range;
	double NearestDot = 1.0;
	bool bTowards = false;
	for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Awake)
	{
		const ARPGEnemyCharacter* Enemy = Weak.Get();
		const double Distance = Enemy && Enemy->IsEnemyAlive() ? FVector::Dist2D(Me, Enemy->GetActorLocation()) : Range;
		if (Distance >= Range)
		{
			continue;
		}
		const double Dot = FVector::DotProduct((Enemy->GetActorLocation() - Me).GetSafeNormal2D(), Direction);
		bTowards |= Dot > RPGOathTuning::TowardsDot;
		if (Distance < Nearest)
		{
			Nearest = Distance;
			NearestDot = Dot;
		}
	}
	return NearestDot < RPGOathTuning::AwayDot && !bTowards;
}

void URPGOathComponent::WatchDash()
{
	// Nobody tells about a dash, but it is the only thing that takes the readiness away from someone who stands on the ground.
	const ARPGMageCharacter* Player = GetPlayer();
	const bool bReady = Player->IsDashReady();
	if (bDashWasReady && !bReady && Player->GetCharacterMovement()->MovementMode != MOVE_None)
	{
		DashFrames = RPGOathTuning::DashFrames;
	}
	bDashWasReady = bReady;
	if (DashFrames > 0)
	{
		--DashFrames;
		// The speed comes with the next step of the movement.
		const FVector Velocity = Player->GetVelocity();
		if (Velocity.Size2D() > RPGOathTuning::DashSpeed)
		{
			DashFrames = 0;
			HandleDash(Velocity.GetSafeNormal2D());
		}
	}
}

void URPGOathComponent::HandleDash(const FVector& Direction)
{
	const FRPGOathRow* Oath = GetSwornOath();
	if (IsKeeping() && Oath->Rule == ERPGOathRule::NoRetreat && IsRetreat(Direction, Oath->Limit * 100.0))
	{
		BreakOath();
	}
}

bool URPGOathComponent::Confirm(const FRPGOathRow& Oath, bool bPressed)
{
	using namespace RPGOathTuning;
	const double Time = Now();
	if (Time < AskedUntil)
	{
		return bPressed && Time > AskedUntil - AskSeconds + AskPause;
	}
	AskedUntil = Time + AskSeconds;
	Notify(FString::Printf(TEXT("\"%s\" Press again to break it."), *Oath.Words));
	return false;
}

bool URPGOathComponent::AllowAttack(FName WeaponId, bool bPressed)
{
	const FRPGOathRow* Oath = GetSwornOath();
	if (IsKeeping() && Oath->Rule == ERPGOathRule::TrueAim)
	{
		// Every hit sets it back. A blow is only known to have missed when the next one begins.
		if (Clock >= Oath->Limit)
		{
			BreakOath();
		}
		else
		{
			Clock += 1.f;
		}
	}
	SwingUntil = Now() + RPGOathTuning::SwingSeconds;
	return true;
}

bool URPGOathComponent::AllowPotion()
{
	const FRPGOathRow* Oath = GetSwornOath();
	if (Oath && Oath->Rule == ERPGOathRule::NoHealing && !bBroken && (bFight || Awake.Num() > 0))
	{
		if (!Confirm(*Oath, true))
		{
			return false;
		}
		Touch();
		BreakOath();
	}
	return true;
}

float URPGOathComponent::GetHealingScale() const
{
	return HasShame(GetSworn(), ERPGOathRule::NoHealing) ? RPGOathTuning::SourScale : 1.f;
}

// ---------------------------------------------------------------------------------------------------------------------
// Blood

void URPGOathComponent::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGOathTuning;
	const FRPGItemRow* Sworn = GetSworn();
	const FRPGOathRow* Oath = GetSwornOath();
	if (Victim == GetOwner())
	{
		// The price of a thirsty weapon is no wound.
		if (Info.SourceTeam != ERPGTeam::Enemy)
		{
			return;
		}
		Touch();
		++Wounds;
		SafeSince = Now();
		bSafeShown = false;

		// The body has already been pushed, but it does not move before the next step of the movement.
		UCharacterMovementComponent* Movement = GetPlayer()->GetCharacterMovement();
		if (Now() < SwingUntil && HasHonour(Sworn, ERPGOathRule::NoRetreat))
		{
			Movement->PendingLaunchVelocity = FVector::ZeroVector;
		}
		else if (HasShame(Sworn, ERPGOathRule::NoRetreat))
		{
			Movement->PendingLaunchVelocity.X *= FlinchScale;
			Movement->PendingLaunchVelocity.Y *= FlinchScale;
		}
		if (IsKeeping() && Oath->Rule == ERPGOathRule::ThreeWounds && Wounds >= FMath::RoundToInt32(Oath->Limit))
		{
			BreakOath();
		}
		return;
	}

	const ARPGEnemyCharacter* Enemy = Info.SourceTeam == ERPGTeam::Player ? Cast<ARPGEnemyCharacter>(Victim) : nullptr;
	if (!Enemy)
	{
		return;
	}
	LastHit = Now();
	Touch();
	if (Enemy->IsBoss())
	{
		AddFervour(Applied / FMath::Max(1.f, Enemy->GetHealth()->GetMaxHealth() * BossShare));
	}
	// Wounds that burn or bleed do not push, and are no blows.
	if (Info.Knockback.IsNearlyZero() || !IsKeeping())
	{
		return;
	}
	switch (Oath->Rule)
	{
	case ERPGOathRule::TrueAim:
	case ERPGOathRule::NoRest:
		Clock = 0.f;
		break;
	case ERPGOathRule::StrongestFirst:
		Clock = Enemy == Strongest.Get() ? 0.f : Clock;
		break;
	case ERPGOathRule::NoHealing:
		if (GetStep() == StepCount && Sworn && Info.SourceId == Sworn->Id)
		{
			Blood = FMath::Min(Blood + 1, MaxBlood);
			if (RPGSpellCombat::SpendBudget(GetWorld(), 0.5f))
			{
				RPGWandFX::LifeDrain(GetWorld(), Enemy->GetActorLocation(), GetPlayer()->GetHeldWeapon()->GetBladePoint(0.7f));
			}
		}
		break;
	default:
		break;
	}
}

void URPGOathComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	using namespace RPGOathTuning;
	const ARPGMageCharacter* Player = GetPlayer();
	if (!Player || !Player->GetHealth()->IsAlive())
	{
		return;
	}
	AddFervour(1.f);
	const FRPGItemRow* Sworn = GetSworn();
	if (HasRedeemed(Sworn, ERPGOathRule::NoHealing))
	{
		Player->GetHealth()->Heal(Player->GetHealth()->GetMaxHealth() * HarvestShare);
		RPGWandFX::LifeDrain(GetWorld(), Event.Location + FVector(0.f, 0.f, 50.f), Player->GetActorLocation());
	}
	if (!Event.Enemy.IsValid() || Event.Enemy.Get() != Strongest.Get())
	{
		return;
	}
	const FRPGOathRow* King = HasRedeemed(Sworn, ERPGOathRule::StrongestFirst) ? FindOath(ERPGOathRule::StrongestFirst) : nullptr;
	if (King)
	{
		for (const TWeakObjectPtr<ARPGEnemyCharacter>& Weak : Awake)
		{
			ARPGEnemyCharacter* Subject = Weak.Get();
			if (Subject && Subject != Event.Enemy.Get() && FVector::Dist2D(Subject->GetActorLocation(), Event.Location) < KingRange)
			{
				Subject->Kneel(KneelSeconds);
			}
		}
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Shockwave(FVector(Event.Location.X, Event.Location.Y, 12.0), static_cast<float>(KingRange), King->Color * 4.f, 46.f, 0.6f);
			FX->Shake(0.8f);
		}
		URPGEventSubsystem::PlayCue(this, TEXT("BossSlam"));
	}
	// The next one is chosen at once.
	SetStrongest(nullptr);
	ClearMark();
	NextLook = 0.0;
}

void URPGOathComponent::HandleDeath(const FRPGDamageInfo& Info)
{
	Echoes.Reset();
	// Who dies has not kept anything, but may have broken it before.
	EndFight(bBroken);
	SetStrongest(nullptr);
	ClearMark();
	Awake.Reset();
}

void URPGOathComponent::HandleStrongestFilter(const FRPGDamageInfo& Info, float& Amount)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (Data && Info.SourceTeam == ERPGTeam::Player && HasShame(Data->FindItem(Info.SourceId), ERPGOathRule::StrongestFirst))
	{
		Amount *= RPGOathTuning::DistractedScale;
	}
}

void URPGOathComponent::HandleFilter(const FRPGDamageInfo& Info, float& Amount)
{
	using namespace RPGOathTuning;
	const FRPGItemRow* Sworn = Amount > 0.f && Info.SourceTeam == ERPGTeam::Enemy ? GetSworn() : nullptr;
	if (!Sworn)
	{
		return;
	}
	const double Time = Now();
	const FVector Me = GetOwner()->GetActorLocation();
	AActor* Attacker = Info.Instigator.Get();
	const FVector Towards = Attacker ? (Attacker->GetActorLocation() - Me).GetSafeNormal2D() : -Info.Knockback.GetSafeNormal2D();
	if (HasShame(Sworn, ERPGOathRule::ThreeWounds) && (!bFight || Wounds == 0))
	{
		Amount *= GlassScale;
	}

	// Everything that hits back waits for the next frame, because the attacker is still in the middle of its blow.
	const auto Answer = [this, WeakAttacker = TWeakObjectPtr<AActor>(Attacker)](const FRPGSpellCast& Spell, bool bThrown)
	{
		GetWorld()->GetTimerManager().SetTimerForNextTick(FTimerDelegate::CreateWeakLambda(this, [this, WeakAttacker, Spell, bThrown]()
		{
			AActor* Victim = WeakAttacker.Get();
			if (!RPGSpellCombat::IsTarget(Victim))
			{
				return;
			}
			const FVector From = GetOwner()->GetActorLocation();
			RPGSpellCombat::RememberLook(Spell, GetWorld());
			if (bThrown)
			{
				RPGMeleeFX::Streak(GetWorld(), From, Victim->GetActorLocation(), 90.f, Spell.Look);
			}
			RPGSpellCombat::Hit(Spell, Victim, RPGSpellCombat::HitPoint(From, *Victim),
				RPGSpellCombat::MakeKnockback(From, *Victim, Spell.Row.Knockback, GetOwner()->GetActorForwardVector()));
		}));
	};

	const FRPGOathRow* Mirror = Time >= MirrorReady && HasRedeemed(Sworn, ERPGOathRule::ThreeWounds) ? FindOath(ERPGOathRule::ThreeWounds) : nullptr;
	const FRPGOathRow* Wall = Time >= WallReady && Attacker && HasRedeemed(Sworn, ERPGOathRule::NoRetreat)
		&& FVector::Dist2D(Attacker->GetActorLocation(), Me) - Attacker->GetSimpleCollisionRadius() < WallRange ? FindOath(ERPGOathRule::NoRetreat) : nullptr;
	if (Wall)
	{
		WallReady = Time + WallInterval;
		Answer(MakeBlow(*Wall, Sworn->Id, GetSwornWeight() * WallDamage, WallKnockback), false);
		if (ARPGSpellFXManager* FX = ARPGSpellFXManager::Get(this))
		{
			FX->Shockwave(FVector(Me.X, Me.Y, 12.0) + Towards * 60.0, 230.f, Wall->Color * 4.f, 30.f, 0.28f);
			FX->Debris(Me + Towards * 70.0, 8, 700.f, 20.f, FLinearColor(0.25f, 0.24f, 0.22f));
			FX->Shake(0.4f);
		}
	}
	if (Mirror)
	{
		MirrorReady = Time + MirrorInterval;
		FRPGSpellCast Back = MakeBlow(*Mirror, Sworn->Id, Amount * MirrorShare, 700.f);
		Back.SpellPower = 1.f;
		Amount = 0.f;
		Answer(Back, true);
		RPGMeleeFX::Block(GetWorld(), Me + Towards * 60.0 + FVector(0.f, 0.f, 20.f), Towards, MakeLook(*Mirror), true);
		URPGEventSubsystem::PlayCue(this, TEXT("ArmorHit"));
	}
}
