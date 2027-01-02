#include "Forge/RPGForgeComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGFocus.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGBurnComponent.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Enemies/RPGEnemyRopeComponent.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Forge/RPGForge.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Loot/RPGInventoryComponent.h"
#include "Magic/RPGFrostSlowComponent.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGForgeTuning
{
	/** Instead of a weapon, so that nothing it does counts as a blow. */
	const FName Source(TEXT("Trophy"));
	const FName Wet(TEXT("Wet"));
	const FName Spore(TEXT("Spore"));

	/** Hits closer together than this belong to one blow. */
	constexpr double OneBlow = 0.12;
	/** Two blows answer each other when they are not further apart. */
	constexpr double ReactWithin = 1.7;
	constexpr int32 MostAnswers = 5;
	/** For each part of the same kind after the first. */
	constexpr float PowerPerRank = 0.2f;
	constexpr float ObsessionPower = 1.7f;
	/** Pieces and reactions change what a blow does, not how hard it is: what is left of the harm that they do by themselves, beside the blow. */
	constexpr float PieceHarm = 0.35f;
	/** The same for the wounds that they leave, as a share of the blow over the whole time. */
	constexpr float EmberBurn = 0.14f;
	constexpr float SapPoison = 0.16f;
	constexpr float MawBleed = 0.24f;
	constexpr float AgainChance = 0.045f;
	constexpr float GreatAgainChance = 0.25f;
	/** That there is a heart in a chest. In the first one there always is. */
	constexpr float ChestHeartChance = 0.3f;

	constexpr double WardSeconds = 7.0;
	constexpr float MostWard = 0.2f;
	constexpr double ThreadReach = 1300.0;
	constexpr float ThreadShare = 0.33f;
	constexpr int32 TrapCount = 3;
	constexpr float TrapReach = 105.f;
	constexpr float TrapArms = 0.25f;
	constexpr float TrapLives = 12.f;
	constexpr float TrapHold = 1.3f;

	/** docs/POWER.md: all that heals with a blow gives no more than this in a second, and a little can be saved up. */
	constexpr float HealPerSecond = 0.02f;
	constexpr float MostThirst = 0.045f;

	constexpr double LookInterval = 0.3;
	constexpr double QuietSeconds = 4.0;
	constexpr double AwakeRange = 1700.0;
}

// --- The trap --------------------------------------------------------------------------------------------------------

ARPGDashTrap::ARPGDashTrap()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	RootComponent = Root;
	Body = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
}

void ARPGDashTrap::LoadModel()
{
	Body->InitVisual(TEXT("JawTrap"), 18.f, FLinearColor(0.5f, 0.7f, 0.25f));
	PutAway();
}

void ARPGDashTrap::PutAway()
{
	Step = EStep::Away;
	SetActorHiddenInGame(true);
	SetActorTickEnabled(false);
}

void ARPGDashTrap::Open(const FVector& Ground, const FRPGSpellCast& InBlow)
{
	Blow = InBlow;
	Age = 0.f;
	Step = EStep::Open;
	SetActorLocationAndRotation(Ground, RPGTerrain::LayFlat(this, Ground, FMath::FRandRange(0.0, 360.0)));
	SetActorHiddenInGame(false);
	SetActorTickEnabled(true);
	Body->PlayAction(TEXT("Cast"), 0.25f);
	URPGEventSubsystem::PlayCue(this, TEXT("TrapLands"));
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Glitter(*Field, Ground + FVector(0.0, 0.0, 20.0), FVector(45.0, 45.0, 15.0), 8, Blow.Look, 0.5f);
	}
}

void ARPGDashTrap::Tick(float DeltaSeconds)
{
	using namespace RPGForgeTuning;

	Super::Tick(DeltaSeconds);
	Age += DeltaSeconds;
	if (Age >= (Step == EStep::Shut ? 1.4f : TrapLives))
	{
		PutAway();
		return;
	}
	if (Step != EStep::Open || Age < TrapArms)
	{
		return;
	}
	const FVector Ground = GetActorLocation();
	const RPGSpellCombat::FTargets Caught = RPGSpellCombat::FindTargets(GetWorld(), Ground, TrapReach);
	if (Caught.IsEmpty() || !Caught[0].IsValid())
	{
		return;
	}
	Step = EStep::Shut;
	Age = 0.f;
	Body->PlayAction(TEXT("Death"), 0.5f);
	URPGEventSubsystem::PlayCue(this, TEXT("TrapSnaps"));
	AActor* Victim = Caught[0].Get();
	RPGSpellCombat::Hit(Blow, Victim, Ground + FVector(0.0, 0.0, 30.0), FVector::ZeroVector);
	if (!RPGSpellCombat::IsHeavy(Victim))
	{
		URPGFrostSlowComponent::Freeze(Victim, TrapHold, Blow.Row.Color);
	}
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Debris(*Field, Ground + FVector(0.0, 0.0, 30.0), 9, 620.f, 12.f, ERPGFXRamp::Blood);
		RPGFX::Sparks(*Field, Ground + FVector(0.0, 0.0, 30.0), FVector::UpVector, 70.f, 8, 560.f, FRPGFXLook(ERPGElement::Physical));
		Field->Shake(0.25f);
	}
}

// --- The component ---------------------------------------------------------------------------------------------------

URPGForgeComponent::URPGForgeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGForgeComponent::BeginPlay()
{
	Super::BeginPlay();
	// Now, and not at the first merge.
	RPGBond::Load();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		DamageHandle = Events->OnDamageDealt.AddUObject(this, &URPGForgeComponent::HandleDamageDealt);
		KillHandle = Events->OnEnemyKilled.AddUObject(this, &URPGForgeComponent::HandleEnemyKilled);
		ChestHandle = Events->OnChestOpened.AddUObject(this, &URPGForgeComponent::HandleChestOpened);
		CueHandle = Events->OnSoundCue.AddUObject(this, &URPGForgeComponent::HandleCue);
	}
}

void URPGForgeComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.Remove(DamageHandle);
		Events->OnEnemyKilled.Remove(KillHandle);
		Events->OnChestOpened.Remove(ChestHandle);
		Events->OnSoundCue.Remove(CueHandle);
	}
	for (ARPGDashTrap* Trap : Traps)
	{
		if (IsValid(Trap))
		{
			Trap->Destroy();
		}
	}
	Traps.Reset();
	Super::EndPlay(EndPlayReason);
}

ARPGMageCharacter* URPGForgeComponent::GetPlayer() const
{
	return Cast<ARPGMageCharacter>(GetOwner());
}

URPGInventoryComponent* URPGForgeComponent::GetInventory() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

const FRPGItemRow* URPGForgeComponent::GetWeapon() const
{
	const URPGInventoryComponent* Inventory = GetInventory();
	return Inventory ? Inventory->GetSwornWeapon() : nullptr;
}

double URPGForgeComponent::Now() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetTimeSeconds() : 0.0;
}

float URPGForgeComponent::GetPower(FName Part) const
{
	const URPGInventoryComponent* Inventory = GetInventory();
	return 1.f + RPGForgeTuning::PowerPerRank * FMath::Max(0, (Inventory ? Inventory->GetPartRank(Part) : 1) - 1);
}

void URPGForgeComponent::After(float Seconds, TFunction<void()>&& Action)
{
	FLater& Entry = Later.AddDefaulted_GetRef();
	Entry.Left = Seconds;
	Entry.Action = MoveTemp(Action);
}

FRPGSpellCast URPGForgeComponent::MakeBlow(ERPGElement Element, const FLinearColor& Color, float Damage, float Knockback) const
{
	const URPGStatsComponent* Stats = GetPlayer()->GetStats();
	FRPGSpellCast Spell;
	Spell.Row.Shape = ERPGSpellShape::Slam;
	Spell.Row.Element = Element;
	Spell.Row.Damage = Damage * RPGForgeTuning::PieceHarm;
	Spell.Row.Knockback = Knockback;
	Spell.Row.Radius = 150.f;
	Spell.Row.Color = Color * 4.f;
	Spell.Look = FRPGFXLook(Element, Color * 4.f);
	Spell.WandId = RPGForgeTuning::Source;
	Spell.Caster = GetOwner();
	Spell.CritChance = FMath::Clamp(Stats->GetStat(ERPGStat::CritChance), 0.f, 1.f);
	Spell.CritDamage = FMath::Max(1.f, Stats->GetStat(ERPGStat::CritDamage));
	return Spell;
}

FRPGSpellCast URPGForgeComponent::MakeBlow(const FRPGTrophyRow& Part, float Damage, float Knockback) const
{
	return MakeBlow(Part.Element, Part.Color, Damage, Knockback);
}

void URPGForgeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (!GetPlayer())
	{
		return;
	}
	if (!bLookedBack)
	{
		// Not in BeginPlay: the save may not have been read yet.
		bLookedBack = true;
		if (const URPGClassComponent* Class = GetOwner()->FindComponentByClass<URPGClassComponent>())
		{
			for (const FName& Boss : Class->GetKilledBosses())
			{
				CollectParts(Boss, false);
			}
		}
	}
	if (Now() >= NextLook)
	{
		NextLook = Now() + RPGForgeTuning::LookInterval;
		LookForFight();
	}
	for (int32 Index = 0; Index < Later.Num();)
	{
		Later[Index].Left -= DeltaTime;
		if (Later[Index].Left <= 0.f)
		{
			// It may add another one.
			const TFunction<void()> Action = MoveTemp(Later[Index].Action);
			Later.RemoveAt(Index);
			TGuardValue<bool> Guard(bAnswering, true);
			Action();
		}
		else
		{
			++Index;
		}
	}
	TickTies(DeltaTime);
	TickZones(DeltaTime);
	if (WardUntil > 0.0 && Now() >= WardUntil)
	{
		WardUntil = -1.0;
		GetPlayer()->GetHealth()->ClearShield();
	}
}

void URPGForgeComponent::EndFight()
{
	LastBlood = -1000.0;
	NextLook = 0.0;
	bFight = false;
}

void URPGForgeComponent::LookForFight()
{
	using namespace RPGForgeTuning;
	bool bAwake = false;
	const FVector Me = GetOwner()->GetActorLocation();
	for (TActorIterator<ARPGEnemyCharacter> It(GetWorld()); It && !bAwake; ++It)
	{
		// What cannot walk, such as a straw man, makes no fight.
		bAwake = It->IsEnemyAlive() && It->IsAwake() && !It->IsRooted() && FVector::Dist2D(Me, It->GetActorLocation()) <= AwakeRange;
	}
	bFight = bAwake || Now() - LastBlood < QuietSeconds;
}

// --- Bonds -----------------------------------------------------------------------------------------------------------

FName URPGForgeComponent::GetOwnAttack(const FRPGItemRow& Weapon) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const TArray<FName> Attacks = Data ? RPGBond::GetAttacks(*Data, Weapon.Wand) : TArray<FName>();
	if (Attacks.Num() < 2)
	{
		return Weapon.Wand.SpellId;
	}
	if (Weapon.Wand.Bond == RPGBond::Grafted)
	{
		return Attacks[IsGraftAwake(Weapon) ? 1 : 0];
	}
	return Attacks[Bond.Weapon == Weapon.Id && Now() < Bond.TurnUntil ? Bond.Turn % Attacks.Num() : 0];
}

bool URPGForgeComponent::IsGraftAwake(const FRPGItemRow& Weapon) const
{
	return Bond.Weapon == Weapon.Id && Weapon.Wand.Bond == RPGBond::Grafted && Now() < Bond.AwakeUntil;
}

void URPGForgeComponent::NoteOwnAttack(const FRPGItemRow& Weapon)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Data)
	{
		return;
	}
	const TArray<FName> Attacks = RPGBond::GetAttacks(*Data, Weapon.Wand);
	if (Weapon.Wand.Bond == RPGBond::Chained && Attacks.Num() > 1)
	{
		const int32 Turn = Bond.Weapon == Weapon.Id && Now() < Bond.TurnUntil ? Bond.Turn : 0;
		const FRPGSpellRow* Attack = Data->FindSpell(Attacks[Turn % Attacks.Num()]);
		Bond = FBondState();
		Bond.Weapon = Weapon.Id;
		Bond.Turn = (Turn + 1) % Attacks.Num();
		// The pause counts from when it is ready again.
		Bond.TurnUntil = Now() + RPGBond::Rule(TEXT("ChainPause")) + (Attack ? Attack->Cooldown * Weapon.Wand.Recharge : 0.f);
		UE_LOG(LogRPG, Log, TEXT("Forge: link %d of %d"), Turn + 1, Attacks.Num());
	}
	else if (IsGraftAwake(Weapon) && Attacks.Num() > 1)
	{
		const FRPGSpellRow* Attack = Data->FindSpell(Attacks[1]);
		Bond.AwakeUntil = -1000.0;
		Bond.RestUntil = Now() + FMath::Max(RPGBond::Rule(TEXT("GraftRest")), Attack ? Attack->Cooldown * 0.7f : 0.f);
		UE_LOG(LogRPG, Log, TEXT("Forge: the graft strikes"));
	}
	if (const FRPGCurseRow* Curse = RPGBond::FindCurse(Weapon.Wand.Curse))
	{
		Bleed(Curse->Blood * Weapon.Wand.CurseDepth);
	}
}

void URPGForgeComponent::WakeGraft(FName How)
{
	const FRPGItemRow* Weapon = GetWeapon();
	if (!Weapon || Weapon->Wand.Bond != RPGBond::Grafted || Weapon->Wand.Graft != How)
	{
		return;
	}
	if (Bond.Weapon != Weapon->Id)
	{
		Bond = FBondState();
		Bond.Weapon = Weapon->Id;
	}
	if (Now() < Bond.RestUntil || IsGraftAwake(*Weapon))
	{
		return;
	}
	Bond.AwakeUntil = Now() + RPGBond::Rule(TEXT("GraftWake"));
	URPGEventSubsystem::PlayCue(this, TEXT("GraftWakes"));
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGSpellRow* Attack = Data ? Data->FindSpell(GetOwnAttack(*Weapon)) : nullptr;
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt() && Attack)
	{
		const FRPGFXLook Look(Attack->Element, Attack->Color);
		RPGFX::Shockwave(*Field, GetGround(*GetOwner()), 130.f, Look, 0.35f);
		RPGFX::Glitter(*Field, GetOwner()->GetActorLocation(), FVector(40.0, 40.0, 60.0), 10, Look, 0.6f);
	}
	UE_LOG(LogRPG, Log, TEXT("Forge: the graft wakes, %s"), *How.ToString());
}

void URPGForgeComponent::HandleCue(FName Cue)
{
	// The player says it with a sound, and nobody else has to know why this listens.
	static const FName PerfectDodge(TEXT("PerfectDodge"));
	if (Cue == PerfectDodge)
	{
		WakeGraft(RPGBond::Dodge);
	}
}

void URPGForgeComponent::Bleed(float Share)
{
	URPGHealthComponent* Health = GetPlayer() ? GetPlayer()->GetHealth() : nullptr;
	const float Most = Health ? Health->GetHealth() - 1.f : 0.f;
	if (Share <= 0.f || Most <= 0.f)
	{
		return;
	}
	FRPGDamageInfo Wound;
	// Armor does not help against one's own weapon.
	Wound.Amount = FMath::Min(Most, Health->GetMaxHealth() * Share) * (100.f + FMath::Max(0.f, Health->Armor)) / 100.f;
	Wound.Element = ERPGElement::Physical;
	Wound.SourceTeam = ERPGTeam::Neutral;
	Wound.SourceId = TEXT("Curse");
	Wound.HitLocation = GetOwner()->GetActorLocation();
	Wound.Instigator = GetOwner();
	Health->ApplyDamage(Wound);
}

void URPGForgeComponent::Drink(float Share)
{
	using namespace RPGForgeTuning;
	Thirst = FMath::Min(MostThirst, Thirst + HealPerSecond * static_cast<float>(FMath::Max(0.0, Now() - DrankAt)));
	DrankAt = Now();
	const float Given = FMath::Min(Share, Thirst);
	if (Given > 0.f)
	{
		Thirst -= Given;
		GetPlayer()->GetHealth()->Heal(GetPlayer()->GetHealth()->GetMaxHealth() * Given);
	}
}

FVector URPGForgeComponent::GetGround(const AActor& Body) const
{
	const FVector At = Body.GetActorLocation();
	return FVector(At.X, At.Y, RPGTerrain::GetZ(this, FVector2D(At), At.Z - Body.GetSimpleCollisionHalfHeight()));
}

// --- Parts of the player ---------------------------------------------------------------------------------------------

void URPGForgeComponent::CollectParts(FName EnemyId, bool bAgain)
{
	using namespace RPGForgeTuning;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	URPGInventoryComponent* Inventory = GetInventory();
	if (!Data || !Inventory)
	{
		return;
	}
	for (const FName& Id : Data->GetTrophyIds())
	{
		const FRPGTrophyRow* Part = Data->FindTrophy(Id);
		if (!Part || !Part->Enemies.Contains(EnemyId))
		{
			continue;
		}
		const bool bHas = Inventory->GetPartRank(Id) > 0;
		if (!bHas || (bAgain && Part->Slot == ERPGPartSlot::Blow && FMath::FRand() < (Part->bGreat ? GreatAgainChance : AgainChance)))
		{
			if (Inventory->AddTrophy(Id))
			{
				UE_LOG(LogRPG, Log, TEXT("Forge: the player has the %s now, rank %d"), *Id.ToString(), Inventory->GetPartRank(Id));
				URPGEventSubsystem::PlayCue(this, TEXT("WandPickup"));
			}
		}
	}
}

void URPGForgeComponent::HandleChestOpened(FName LootTableId, const FVector& Location)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	URPGInventoryComponent* Inventory = GetInventory();
	if (!Data || !Inventory)
	{
		return;
	}
	TArray<FName> Missing;
	bool bHasOne = false;
	for (const FName& Id : Data->GetTrophyIds())
	{
		if (const FRPGTrophyRow* Part = Data->FindTrophy(Id); Part->Slot == ERPGPartSlot::Heart && !Part->IsMixed())
		{
			const bool bHas = Inventory->GetPartRank(Id) > 0;
			bHasOne |= bHas;
			if (!bHas)
			{
				Missing.Add(Id);
			}
		}
	}
	if (Missing.Num() > 0 && (!bHasOne || FMath::FRand() < RPGForgeTuning::ChestHeartChance) && Inventory->AddTrophy(Missing[FMath::RandHelper(Missing.Num())]))
	{
		URPGEventSubsystem::PlayCue(this, TEXT("WandPickup"));
	}
}

// --- Blows -----------------------------------------------------------------------------------------------------------

void URPGForgeComponent::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	using namespace RPGForgeTuning;

	if (Victim == GetOwner() || Info.Instigator.Get() == GetOwner())
	{
		// Straw men do not bleed.
		const ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(Victim);
		LastBlood = Enemy && Enemy->IsRooted() ? LastBlood : Now();
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = GetWeapon();
	if (bAnswering || !Data || !Victim || Victim == GetOwner() || !Weapon || Info.SourceId != Weapon->Id || Info.Instigator.Get() != GetOwner() || Applied <= 0.f)
	{
		return;
	}
	if (Info.Blow != Blow.Index || Now() - Blow.Since > OneBlow)
	{
		Before = Blow;
		Blow = FBlow();
		Blow.Index = Info.Blow;
		Blow.bFirstAfterKill = bKilled;
		bKilled = false;
	}
	Blow.Since = Now();
	++Blow.Hits;
	Blow.Victims.AddUnique(Victim);

	const FRPGWandProps& Props = Weapon->Wand;
	const FVector Me = GetOwner()->GetActorLocation();
	const FVector There = Victim->GetActorLocation();
	FHit Hit{ *Victim, Info, Applied, 1.f, Me, There, GetGround(*Victim), (There - Me).GetSafeNormal2D(), Blow.Hits == 1 };

	TGuardValue<bool> Guard(bAnswering, true);
	if (const FRPGTrophyRow* Heart = RPGForge::FindHeart(*Data, Props); Heart && Blow.Hits <= MostAnswers)
	{
		AnswerHeart(*Heart, Hit);
	}
	if (Blow.Index == 0)
	{
		return;
	}
	if (Blow.Index == RPGForge::Blows && Hit.bFirst)
	{
		WakeGraft(RPGBond::ThirdBlow);
	}
	if (const FRPGTrophyRow* Grip = RPGForge::FindGrip(*Data, Props))
	{
		AnswerGrip(*Grip, Hit);
	}
	static const FName Obsession(TEXT("Obsession"));
	const bool bFollows = Before.Index == Blow.Index - 1 && Before.Index > 0 && Now() - Before.Since < ReactWithin;
	const FName Reaction = bFollows ? RPGForge::FindReaction(*Data, Props, Before.Index, Blow.Index) : FName();
	if (const FRPGTrophyRow* Piece = RPGForge::FindPiece(*Data, Props, Blow.Index); Piece && Blow.Hits <= MostAnswers)
	{
		Hit.Power = GetPower(Piece->Id) * (Reaction == Obsession ? ObsessionPower : 1.f);
		AnswerPiece(*Piece, Hit);
	}
	// Two on one thread share what hurts them, whichever blow it was.
	for (const FTie& Entry : TArray<FTie>(Ties))
	{
		AActor* Other = Ropes.IsEmpty() || Entry.Rope != Ropes[0] ? nullptr : Entry.First == Victim ? Entry.Second.Get() : Entry.Second == Victim ? Entry.First.Get() : nullptr;
		if (Other && RPGSpellCombat::IsTarget(Other))
		{
			RPGSpellCombat::Hit(MakeBlow(ERPGElement::Physical, FLinearColor(1.f, 0.3f, 0.4f), Applied * ThreadShare), Other, RPGSpellCombat::HitPoint(There, *Other), FVector::ZeroVector);
		}
	}
	Hit.Power = 1.f;
	if (!Reaction.IsNone() && Blow.Hits <= MostAnswers)
	{
		React(Reaction, Hit);
	}
}

void URPGForgeComponent::AnswerGrip(const FRPGTrophyRow& Grip, const FHit& Hit)
{
	if (Grip.Pool > 0.f && Hit.bFirst && Blow.Index == RPGForge::Blows)
	{
		GetPlayer()->GetStats()->RestoreMana(GetPlayer()->GetStats()->GetMaxMana() * Grip.Pool);
	}
	if (Grip.bHolds && Blow.Hits <= RPGForgeTuning::MostAnswers)
	{
		URPGFrostSlowComponent::Apply(&Hit.Victim, 0.9f, Grip.Color);
	}
	if (Grip.Kill > 1.f && Blow.bFirstAfterKill)
	{
		RPGSpellCombat::Hit(MakeBlow(Grip, Hit.Applied * (Grip.Kill - 1.f) / RPGForgeTuning::PieceHarm), &Hit.Victim, RPGSpellCombat::HitPoint(Hit.Me, Hit.Victim), FVector::ZeroVector);
	}
}

void URPGForgeComponent::PullTogether(const FVector& Middle, float Reach, const AActor* Ignored)
{
	for (const TWeakObjectPtr<AActor>& Near : RPGSpellCombat::FindTargets(GetWorld(), Middle, Reach))
	{
		ACharacter* Body = Cast<ACharacter>(Near.Get());
		if (Body && Body != Ignored && !RPGSpellCombat::IsHeavy(Body))
		{
			const FVector Way = Middle - Body->GetActorLocation();
			Body->LaunchCharacter(Way.GetSafeNormal2D() * FMath::Min(1300.0, Way.Size2D() * 3.6) + FVector(0.0, 0.0, 130.0), true, true);
		}
	}
}

void URPGForgeComponent::AnswerMixed(const FRPGTrophyRow& Heart, const FHit& Hit)
{
	using namespace RPGForgeTuning;

	AActor* const Victim = &Hit.Victim;
	HeartBlows += Hit.bFirst ? 1 : 0;
	if (Heart.Every <= 0 || HeartBlows % Heart.Every != 0)
	{
		return;
	}
	ARPGFXField* Field = ARPGFXField::Get(this);
	Field = Field && Field->HasArt() ? Field : nullptr;
	// The shares in the file are what arrives.
	const FRPGSpellCast Harm = MakeBlow(Heart, Hit.Applied * Heart.Share / PieceHarm);
	const FString Effect = Heart.Effect.ToString();
	if (Effect == TEXT("Burst"))
	{
		if (Hit.bFirst)
		{
			RPGSpellCombat::HitArea(Harm, GetWorld(), Hit.There, Heart.Around, Hit.Way);
			RPGSpellCombat::ShowBlast(Harm, GetWorld(), Hit.There, Heart.Around, 1.1f);
		}
	}
	else if (Effect == TEXT("Wound"))
	{
		URPGBurnComponent::Apply(Victim, Hit.Info, Heart.Element, Hit.Applied * Heart.Share);
		if (Heart.MadeOf.Contains(FName(TEXT("HeartRime"))))
		{
			URPGFrostSlowComponent::Apply(Victim, 1.2f, Heart.Color);
		}
	}
	else if (Effect == TEXT("Hold"))
	{
		if (!RPGSpellCombat::IsHeavy(Victim))
		{
			URPGFrostSlowComponent::Freeze(Victim, Heart.Seconds, Heart.Color);
		}
		else
		{
			URPGFrostSlowComponent::Apply(Victim, 1.5f, Heart.Color);
		}
	}
	else if (Effect == TEXT("Jump"))
	{
		TArray<const AActor*> Known = { Victim, GetOwner() };
		FVector From = Hit.There;
		for (int32 Jump = 0; Hit.bFirst && Jump < 2; ++Jump)
		{
			AActor* Other = RPGSpellCombat::FindNearest(GetWorld(), From, Heart.Around, Known);
			if (!Other)
			{
				break;
			}
			Known.Add(Other);
			const FVector At = Other->GetActorLocation();
			if (Field)
			{
				RPGFX::Beam(*Field, From, At, Harm.Look, 24.f, 0.22f);
			}
			RPGSpellCombat::Hit(Harm, Other, RPGSpellCombat::HitPoint(From, *Other), FVector::ZeroVector);
			From = At;
		}
	}
	else if (Effect == TEXT("Pull"))
	{
		if (Hit.bFirst)
		{
			PullTogether(Hit.There, Heart.Around, Victim);
			RPGSpellCombat::HitArea(Harm, GetWorld(), Hit.There, Heart.Around * 0.5f, Hit.Way, nullptr, 1.f, 0.f);
			if (Field)
			{
				RPGFX::Shockwave(*Field, Hit.Ground, Heart.Around * 0.7f, Harm.Look, 0.35f);
			}
		}
		if (Heart.MadeOf.Contains(FName(TEXT("HeartRime"))))
		{
			URPGFrostSlowComponent::Apply(Victim, 1.6f, Heart.Color);
		}
	}
	else if (Effect == TEXT("Echo"))
	{
		const bool bCold = Heart.Element == ERPGElement::Frost;
		After(Heart.Seconds, [this, Target = TWeakObjectPtr<AActor>(Victim), Harm, bCold]()
		{
			if (RPGSpellCombat::IsTarget(Target.Get()))
			{
				if (bCold)
				{
					URPGFrostSlowComponent::Apply(Target.Get(), 1.2f, Harm.Row.Color / 4.f);
				}
				RPGSpellCombat::Hit(Harm, Target.Get(), Target->GetActorLocation(), FVector::ZeroVector);
			}
		});
	}
	else if (Effect == TEXT("Pool"))
	{
		if (Hit.bFirst)
		{
			AddZone(Heart, Hit.Ground, Heart.Around, Heart.Seconds, Hit.Applied * Heart.Share / PieceHarm);
		}
	}
	else if (Effect == TEXT("Ward"))
	{
		if (Hit.bFirst)
		{
			AddWard(Heart.Share);
		}
	}
	else if (Effect == TEXT("Cower"))
	{
		if (ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(Victim))
		{
			Enemy->Kneel(Heart.Seconds);
		}
	}
	UE_CLOG(Hit.bFirst, LogRPG, Log, TEXT("Forge: heart, %s"), *Heart.Id.ToString());
}

void URPGForgeComponent::AnswerMixedKill(const FRPGTrophyRow& Heart, const FRPGEnemyKilledEvent& Event)
{
	using namespace RPGForgeTuning;
	if (Heart.Every > 0)
	{
		return;
	}
	const FString Effect = Heart.Effect.ToString();
	if (Effect == TEXT("Drink"))
	{
		Drink(Heart.Share);
	}
	else if (Effect == TEXT("Ward"))
	{
		AddWard(Heart.Share);
	}
	else if (Effect == TEXT("Burst") && Event.KillingBlow.SourceId != Source && RPGSpellCombat::SpendBudget(GetWorld(), 1.f))
	{
		// One pyre does not light the next.
		const float Harm = FMath::Min(Event.KillingBlow.Amount, 400.f) * Heart.Share / PieceHarm;
		After(0.25f, [this, There = Event.Location, Around = Heart.Around, Burst = MakeBlow(Heart, Harm, 320.f)]()
		{
			RPGSpellCombat::HitArea(Burst, GetWorld(), There, Around, FVector::ForwardVector);
			RPGSpellCombat::ShowBlast(Burst, GetWorld(), There, Around, 1.f);
		});
	}
}

void URPGForgeComponent::AnswerHeart(const FRPGTrophyRow& Heart, const FHit& Hit)
{
	if (Heart.IsMixed())
	{
		AnswerMixed(Heart, Hit);
		return;
	}
	AActor* Victim = &Hit.Victim;
	switch (Heart.Element)
	{
	case ERPGElement::Fire:
		URPGBurnComponent::Apply(Victim, Hit.Info, ERPGElement::Fire, Hit.Applied * RPGForgeTuning::EmberBurn);
		break;
	case ERPGElement::Nature:
		URPGBurnComponent::Apply(Victim, Hit.Info, ERPGElement::Nature, Hit.Applied * RPGForgeTuning::SapPoison);
		break;
	case ERPGElement::Frost:
		URPGFrostSlowComponent::Apply(Victim, 1.8f, Heart.Color);
		break;
	case ERPGElement::Lightning:
		if (Hit.bFirst)
		{
			if (AActor* Other = RPGSpellCombat::FindNearest(GetWorld(), Hit.There, 460.f, { Victim, GetOwner() }))
			{
				const FRPGSpellCast Spark = MakeBlow(Heart, Hit.Applied * 0.4f);
				RPGSpellCombat::Hit(Spark, Other, RPGSpellCombat::HitPoint(Hit.There, *Other), FVector::ZeroVector);
				if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
				{
					RPGFX::Beam(*Field, Hit.There, Other->GetActorLocation(), Spark.Look, 26.f, 0.22f);
				}
			}
		}
		break;
	case ERPGElement::Void:
		if (ACharacter* Body = Cast<ACharacter>(Victim); Body && !RPGSpellCombat::IsHeavy(Victim) && FVector::Dist2D(Hit.Me, Hit.There) > 170.0)
		{
			Body->LaunchCharacter(-Hit.Way * 420.0 + FVector(0.0, 0.0, 90.0), true, true);
		}
		break;
	case ERPGElement::Arcane:
		After(0.24f, [this, Target = TWeakObjectPtr<AActor>(Victim), Light = MakeBlow(Heart, Hit.Applied * 0.2f)]()
		{
			if (RPGSpellCombat::IsTarget(Target.Get()))
			{
				RPGSpellCombat::Hit(Light, Target.Get(), Target->GetActorLocation(), FVector::ZeroVector);
			}
		});
		break;
	default:
		break;
	}
}

void URPGForgeComponent::AnswerPiece(const FRPGTrophyRow& Piece, const FHit& Hit)
{
	using namespace RPGForgeTuning;

	UWorld* World = GetWorld();
	ARPGFXField* Field = ARPGFXField::Get(this);
	Field = Field && Field->HasArt() ? Field : nullptr;
	AActor* const Victim = &Hit.Victim;
	ARPGEnemyCharacter* const Enemy = Cast<ARPGEnemyCharacter>(Victim);
	const bool bHeavy = RPGSpellCombat::IsHeavy(Victim);
	const FString Id = Piece.Id.ToString();
	const auto Shoot = [this, &Piece, &Hit, World](float Share, ERPGSpellPath Path, int32 Count, float Radius, float Speed)
	{
		FRPGSpellCast Shot = MakeBlow(Piece, Hit.Applied * Share, 160.f);
		Shot.Row.Shape = ERPGSpellShape::Projectile;
		Shot.Row.Path = Path;
		Shot.Row.Count = Count;
		Shot.Row.FanDegrees = Count > 1 ? 50.f : 0.f;
		Shot.Row.Range = 1300.f;
		Shot.Row.Radius = Radius;
		Shot.Row.Speed = Speed;
		Shot.Pierces = Path == ERPGSpellPath::Homing ? 0 : 6;
		RPGSpellCombat::CastAt(Shot, World, Hit.There + FVector(0.0, 0.0, 20.0), Hit.Way, &Hit.Victim, Count);
	};
	if (Hit.bFirst)
	{
		UE_LOG(LogRPG, Log, TEXT("Forge: blow %d, %s"), Blow.Index, *Id);
	}

	if (Id == TEXT("Fang"))
	{
		After(0.13f, [this, Target = TWeakObjectPtr<AActor>(Victim), Bite = MakeBlow(Piece, Hit.Applied * 0.5f * Hit.Power), Me = Hit.Me]()
		{
			if (RPGSpellCombat::IsTarget(Target.Get()))
			{
				RPGSpellCombat::Hit(Bite, Target.Get(), RPGSpellCombat::HitPoint(Me, *Target), FVector::ZeroVector);
			}
		});
	}
	else if (Id == TEXT("Jelly"))
	{
		if (Hit.bFirst)
		{
			AddZone(Piece, Hit.Ground, 190.f * FMath::Sqrt(Hit.Power), 3.4f, 0.f);
		}
	}
	else if (Id == TEXT("Cap"))
	{
		if (Hit.bFirst)
		{
			AddZone(Piece, Hit.Ground, 175.f * FMath::Sqrt(Hit.Power), 3.6f, Hit.Applied * 0.09f * Hit.Power);
		}
	}
	else if (Id == TEXT("NailedJaw"))
	{
		AddWard(0.02f * Hit.Power);
	}
	else if (Id == TEXT("Rib"))
	{
		if (Hit.bFirst)
		{
			Shoot(0.6f * Hit.Power, ERPGSpellPath::Straight, 1, 34.f, 2300.f);
		}
	}
	else if (Id == TEXT("Feather"))
	{
		if (Hit.bFirst)
		{
			Shoot(0.32f * Hit.Power, ERPGSpellPath::Homing, 2, 30.f, 1500.f);
		}
	}
	else if (Id == TEXT("Maw"))
	{
		URPGBurnComponent::Apply(Victim, Hit.Info, ERPGElement::Physical, Hit.Applied * MawBleed * Hit.Power);
	}
	else if (Id == TEXT("Eel"))
	{
		if (Hit.bFirst)
		{
			PullTogether(Hit.There, 430.f * FMath::Sqrt(Hit.Power), Victim);
			if (Field)
			{
				RPGFX::Shockwave(*Field, Hit.Ground, 300.f, MakeBlow(Piece, 0.f).Look, 0.35f);
			}
		}
	}
	else if (Id == TEXT("Tongue"))
	{
		if (Enemy)
		{
			Enemy->Kneel(0.9f * FMath::Sqrt(Hit.Power));
		}
	}
	else if (Id == TEXT("Knot"))
	{
		ACharacter* Body = Cast<ACharacter>(Victim);
		if (Body && !bHeavy)
		{
			Body->LaunchCharacter(FVector(0.0, 0.0, 760.0), true, true);
			const float Hang = 0.75f * FMath::Sqrt(Hit.Power);
			After(0.24f, [this, Target = TWeakObjectPtr<ACharacter>(Body), Hang]()
			{
				if (Target.IsValid() && Target->GetCharacterMovement()->GravityScale > 0.f)
				{
					const float Gravity = Target->GetCharacterMovement()->GravityScale;
					Target->GetCharacterMovement()->GravityScale = 0.f;
					Target->GetCharacterMovement()->Velocity = FVector::ZeroVector;
					After(Hang, [Target, Gravity]()
					{
						if (Target.IsValid())
						{
							Target->GetCharacterMovement()->GravityScale = Gravity;
						}
					});
				}
			});
		}
	}
	else if (Id == TEXT("Finger") || Id == TEXT("Heartwood"))
	{
		if (!bHeavy)
		{
			URPGFrostSlowComponent::Freeze(Victim, (Piece.bGreat ? 1.4f : 1.f) * FMath::Sqrt(Hit.Power), Piece.Color);
		}
		if (Field && Piece.bGreat)
		{
			RPGFX::Eruption(*Field, Hit.Ground, 95.f, ERPGElement::Nature, 1.2f);
		}
		else if (Field)
		{
			RPGFX::Smoke(*Field, Hit.Ground + FVector(0.0, 0.0, 25.0), 60.f, 3, ERPGFXRamp::White, 0.6f);
		}
	}
	else if (Id == TEXT("Thread") || Id == TEXT("Spinneret"))
	{
		if (!Struck.Contains(Victim))
		{
			Struck.RemoveAll([](const TWeakObjectPtr<AActor>& Actor) { return !RPGSpellCombat::IsTarget(Actor.Get()); });
			Struck.Add(Victim);
			if (Struck.Num() > 2)
			{
				Struck.RemoveAt(0);
			}
			if (Struck.Num() == 2 && FVector::Dist2D(Struck[0]->GetActorLocation(), Hit.There) < ThreadReach)
			{
				Tie(*Struck[0], *Struck[1], Piece.Color, true, 6.f);
			}
		}
	}
	else if (Id == TEXT("Clapper"))
	{
		if (Hit.bFirst)
		{
			const float Radius = 430.f * FMath::Sqrt(Hit.Power);
			const FRPGSpellCast Toll = MakeBlow(Piece, Hit.Applied * 0.2f * Hit.Power, 260.f);
			for (const TWeakObjectPtr<AActor>& Near : RPGSpellCombat::FindTargets(World, Hit.Me, Radius))
			{
				if (ARPGEnemyCharacter* Other = Cast<ARPGEnemyCharacter>(Near.Get()))
				{
					RPGSpellCombat::Hit(Toll, Other, RPGSpellCombat::HitPoint(Hit.Me, *Other), FVector::ZeroVector);
					Other->Kneel(0.9f);
				}
			}
			URPGEventSubsystem::PlayCue(this, TEXT("BellringerToll"));
			if (Field)
			{
				const FVector Foot = GetGround(*GetOwner());
				RPGFX::Shockwave(*Field, Foot, Radius, Toll.Look, 0.45f);
				RPGFX::Shockwave(*Field, Foot, Radius * 0.7f, Toll.Look, 0.45f, 0.1f);
				Field->Shake(0.5f);
			}
		}
	}
	else if (Id == TEXT("DeadMansPurse"))
	{
		if (Hit.bFirst && GetInventory()->GetGold() > 0)
		{
			GetInventory()->AddGold(-1);
			Shoot(0.6f * Hit.Power, ERPGSpellPath::Homing, 1, 32.f, 1900.f);
		}
	}
	else if (Id == TEXT("WeddingRope"))
	{
		AActor* Other = Hit.bFirst ? RPGSpellCombat::FindNearest(World, Hit.There, 900.f, { Victim, GetOwner() }) : nullptr;
		if (Other)
		{
			Tie(*Victim, *Other, Piece.Color, false, 2.6f);
			const FVector Way = (Other->GetActorLocation() - Hit.There).GetSafeNormal2D();
			for (AActor* One : { Victim, Other })
			{
				ACharacter* Body = Cast<ACharacter>(One);
				if (Body && !RPGSpellCombat::IsHeavy(One))
				{
					Body->LaunchCharacter((One == Victim ? Way : -Way) * 900.0 + FVector(0.0, 0.0, 160.0), true, true);
				}
			}
			After(0.28f, [this, First = TWeakObjectPtr<AActor>(Victim), Second = TWeakObjectPtr<AActor>(Other), Hurt = MakeBlow(Piece, Hit.Applied * 0.38f * Hit.Power)]()
			{
				for (const TWeakObjectPtr<AActor>& One : { First, Second })
				{
					if (RPGSpellCombat::IsTarget(One.Get()))
					{
						RPGSpellCombat::Hit(Hurt, One.Get(), One->GetActorLocation(), FVector::ZeroVector);
						if (ARPGEnemyCharacter* Dazed = Cast<ARPGEnemyCharacter>(One.Get()))
						{
							Dazed->Kneel(0.8f);
						}
					}
				}
			});
		}
	}
	else if (Id == TEXT("ColdWick"))
	{
		After(0.18f, [this, Target = TWeakObjectPtr<AActor>(Victim), Dark = MakeBlow(Piece, Hit.Applied * 0.32f * Hit.Power), bFirst = Hit.bFirst]() mutable
		{
			if (RPGSpellCombat::IsTarget(Target.Get()))
			{
				Dark.CritChance = 1.f;
				const FVector At = Target->GetActorLocation();
				RPGSpellCombat::Hit(Dark, Target.Get(), At, FVector::ZeroVector);
				if (ARPGFXField* Dust = ARPGFXField::Get(this); Dust && Dust->HasArt() && bFirst)
				{
					RPGFX::Explosion(*Dust, At, 90.f, Dark.Look, 0.8f);
					URPGEventSubsystem::PlayCue(this, TEXT("LampOut"));
				}
			}
		});
	}
	else if (Id == TEXT("ThirdVoice"))
	{
		if (Hit.bFirst)
		{
			const FVector End = Hit.There + Hit.Way * 950.0;
			const FRPGSpellCast Song = MakeBlow(Piece, Hit.Applied * 0.5f * Hit.Power, 500.f);
			for (const TWeakObjectPtr<AActor>& Behind : RPGSpellCombat::FindTargetsOnLine(World, Hit.There, End, 85.f))
			{
				if (Behind.IsValid() && Behind != Victim)
				{
					RPGSpellCombat::Hit(Song, Behind.Get(), RPGSpellCombat::HitPoint(Hit.There, *Behind), Hit.Way * 500.0);
				}
			}
			const TCHAR* const Notes[] = { TEXT("ChoirNote1"), TEXT("ChoirNote2"), TEXT("ChoirNote3") };
			URPGEventSubsystem::PlayCue(this, Notes[FMath::Clamp(Blow.Index, 1, 3) - 1]);
			if (Field)
			{
				RPGFX::Beam(*Field, Hit.There, End, Song.Look, 60.f, 0.35f);
			}
		}
	}
	else if (Id == TEXT("Jaw"))
	{
		if (Hit.bFirst)
		{
			LayTrap(Piece, Hit.Applied * 1.2f * Hit.Power);
		}
	}
}

// --- Reactions -------------------------------------------------------------------------------------------------------

void URPGForgeComponent::Learn(FName Reaction)
{
	const RPGForge::FReaction* Row = RPGForge::FindReactionRow(Reaction);
	if (Row && GetInventory()->LearnReaction(Reaction))
	{
		URPGEventSubsystem::PlayCue(this, TEXT("MergeSuccess"));
		UE_LOG(LogRPG, Log, TEXT("Forge: the book has a new page, %s"), Row->Name);
	}
}

void URPGForgeComponent::React(FName Reaction, const FHit& Hit)
{
	using namespace RPGForgeTuning;

	UWorld* World = GetWorld();
	ARPGFXField* Field = ARPGFXField::Get(this);
	Field = Field && Field->HasArt() ? Field : nullptr;
	AActor* const Victim = &Hit.Victim;
	const FString Id = Reaction.ToString();
	const FVector At = RPGSpellCombat::HitPoint(Hit.Me, *Victim);
	const bool bBefore = Before.Victims.Contains(Victim);
	bool bHappens = false;

	if (Id == TEXT("Shatter"))
	{
		if (bBefore || URPGFrostSlowComponent::IsSlowed(Victim))
		{
			bHappens = true;
			const FRPGSpellCast Splinters = MakeBlow(ERPGElement::Frost, FLinearColor(0.5f, 0.85f, 1.f), Hit.Applied * 0.24f, 340.f);
			RPGSpellCombat::HitArea(Splinters, World, Hit.There, 235.f, Hit.Way);
			if (Hit.bFirst || Blow.Hits == 2)
			{
				RPGSpellCombat::ShowBlast(Splinters, World, Hit.There, 235.f, 1.f);
			}
			URPGEventSubsystem::PlayCueAt(this, TEXT("IceShatter"), Hit.There);
		}
	}
	else if (Id == TEXT("Firedamp"))
	{
		if (FZone* Cloud = FindZone(Spore, Hit.There, 480.0))
		{
			bHappens = true;
			const FVector Middle = Cloud->Ground;
			const float Radius = Cloud->Radius * 1.7f;
			Cloud->Left = 0.f;
			const FRPGSpellCast Burst = MakeBlow(ERPGElement::Fire, FLinearColor(1.f, 0.42f, 0.1f), Hit.Applied * 0.75f, 720.f);
			RPGSpellCombat::HitArea(Burst, World, Middle, Radius, Hit.Way);
			RPGSpellCombat::ShowBlast(Burst, World, Middle, Radius, 1.4f);
		}
	}
	else if (Id == TEXT("LiveWater") || Id == TEXT("BlackIce"))
	{
		FZone* Puddle = Hit.bFirst ? FindZone(Wet, Hit.There, 520.0) : nullptr;
		if (Puddle)
		{
			bHappens = true;
			const bool bIce = Id == TEXT("BlackIce");
			const FRPGSpellCast Shock = bIce ? MakeBlow(ERPGElement::Frost, FLinearColor(0.5f, 0.85f, 1.f), Hit.Applied * 0.3f)
				: MakeBlow(ERPGElement::Lightning, FLinearColor(0.55f, 0.72f, 1.f), Hit.Applied * 0.8f);
			for (const TWeakObjectPtr<AActor>& In : RPGSpellCombat::FindTargets(World, Puddle->Ground, Puddle->Radius + 60.f))
			{
				ARPGEnemyCharacter* Other = Cast<ARPGEnemyCharacter>(In.Get());
				if (!Other)
				{
					continue;
				}
				RPGSpellCombat::Hit(Shock, Other, Other->GetActorLocation(), FVector::ZeroVector);
				if (Field && !bIce)
				{
					RPGFX::Beam(*Field, Puddle->Ground + FVector(0.0, 0.0, 30.0), Other->GetActorLocation(), Shock.Look, 30.f, 0.25f);
				}
				if (bIce)
				{
					Other->Kneel(1.3f);
				}
			}
			if (Field)
			{
				RPGFX::Shockwave(*Field, Puddle->Ground, Puddle->Radius * 1.3f, Shock.Look, 0.4f);
				RPGFX::Aftermath(*Field, Puddle->Ground, Puddle->Radius * 2.f, Shock.Look, 3.f);
			}
		}
	}
	else if (Id == TEXT("Feast"))
	{
		if (bBefore)
		{
			bHappens = true;
			Drink(0.022f);
			if (Field)
			{
				RPGFX::Beam(*Field, Hit.There, Hit.Me, MakeBlow(ERPGElement::Physical, FLinearColor(1.f, 0.05f, 0.1f), 0.f).Look, 16.f, 0.35f);
			}
		}
	}
	else if (Id == TEXT("Quartered"))
	{
		if (bBefore)
		{
			bHappens = true;
			RPGSpellCombat::Hit(MakeBlow(ERPGElement::Physical, FLinearColor(1.f, 0.06f, 0.08f), Hit.Applied), Victim, At, Hit.Way * 300.0);
			if (Field)
			{
				RPGFX::Debris(*Field, Hit.There, 12, 760.f, 15.f, ERPGFXRamp::Blood);
			}
		}
	}
	else if (Id == TEXT("Harvest"))
	{
		if (Hit.bFirst)
		{
			const int32 Together = RPGSpellCombat::FindTargets(World, Hit.There, 330.f).Num();
			Blow.Bonus = FMath::Clamp(0.22f * (Together - 1), 0.f, 0.9f);
		}
		if (Blow.Bonus > 0.f)
		{
			bHappens = true;
			RPGSpellCombat::Hit(MakeBlow(ERPGElement::Void, FLinearColor(0.62f, 0.25f, 1.f), Hit.Applied * Blow.Bonus), Victim, At, FVector::ZeroVector);
		}
	}
	else if (Id == TEXT("LastBell"))
	{
		URPGHealthComponent* Health = GetPlayer()->GetHealth();
		if (Hit.bFirst && Health->GetShield() > 1.f)
		{
			bHappens = true;
			const FRPGSpellCast Burst = MakeBlow(ERPGElement::Arcane, FLinearColor(1.f, 0.82f, 0.4f), Hit.Applied * 0.5f + Health->GetShield() * 2.f, 820.f);
			RPGSpellCombat::HitArea(Burst, World, Hit.Me, 400.f, Hit.Way);
			RPGSpellCombat::ShowBlast(Burst, World, Hit.Me, 400.f, 1.2f);
			Health->ClearShield();
			WardUntil = -1.0;
		}
	}
	else if (Id == TEXT("Pinned"))
	{
		// The heavy ones tear themselves loose sooner.
		bHappens = true;
		URPGFrostSlowComponent::Freeze(Victim, RPGSpellCombat::IsHeavy(Victim) ? 0.8f : 1.9f, FLinearColor(0.9f, 0.85f, 0.7f));
	}
	else if (Id == TEXT("Obsession"))
	{
		bHappens = true;
	}
	if (bHappens)
	{
		UE_CLOG(Hit.bFirst, LogRPG, Log, TEXT("Forge: %s"), *Id);
		Learn(Reaction);
	}
}

// --- Puddles, clouds, wards and traps --------------------------------------------------------------------------------

void URPGForgeComponent::AddZone(const FRPGTrophyRow& Piece, const FVector& Ground, float Radius, float Seconds, float Damage)
{
	constexpr int32 MostZones = 5;
	if (Zones.Num() >= MostZones)
	{
		Zones.RemoveAt(0);
	}
	FZone& Zone = Zones.AddDefaulted_GetRef();
	Zone.Nature = Piece.Nature;
	Zone.Ground = Ground;
	Zone.Radius = Radius;
	Zone.Left = Seconds;
	Zone.Harm = MakeBlow(Piece, Damage);
	Zone.Harm.CritChance = 0.f;
	if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
	{
		RPGFX::Aftermath(*Field, Ground, Radius * 2.2f, Zone.Harm.Look, Seconds);
	}
}

void URPGForgeComponent::TickZones(float DeltaTime)
{
	using namespace RPGForgeTuning;
	constexpr float Interval = 0.5f;
	for (int32 Index = Zones.Num() - 1; Index >= 0; --Index)
	{
		FZone& Zone = Zones[Index];
		Zone.Left -= DeltaTime;
		Zone.NextTick -= DeltaTime;
		if (Zone.Left <= 0.f)
		{
			Zones.RemoveAt(Index);
			continue;
		}
		if (Zone.NextTick > 0.f)
		{
			continue;
		}
		Zone.NextTick = Interval;
		const bool bCloud = Zone.Nature == Spore;
		TGuardValue<bool> Guard(bAnswering, true);
		for (const TWeakObjectPtr<AActor>& In : RPGSpellCombat::FindTargets(GetWorld(), Zone.Ground, Zone.Radius))
		{
			if (bCloud && In.IsValid())
			{
				RPGSpellCombat::Hit(Zone.Harm, In.Get(), In->GetActorLocation(), FVector::ZeroVector);
			}
			else if (In.IsValid())
			{
				URPGFrostSlowComponent::Apply(In.Get(), 0.8f, Zone.Harm.Row.Color / 4.f);
			}
		}
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt() && bCloud)
		{
			RPGFX::Smoke(*Field, Zone.Ground + FVector(0.0, 0.0, 45.0), Zone.Radius * 0.75f, 4, ERPGFXRamp::Nature, 0.42f);
		}
	}
}

URPGForgeComponent::FZone* URPGForgeComponent::FindZone(FName Nature, const FVector& Near, double Reach)
{
	return Zones.FindByPredicate([Nature, &Near, Reach](const FZone& Zone) { return Zone.Nature == Nature && Zone.Left > 0.f && FVector::Dist2D(Zone.Ground, Near) < Reach; });
}

void URPGForgeComponent::AddWard(float Share)
{
	URPGHealthComponent* Health = GetPlayer()->GetHealth();
	const float Most = Health->GetMaxHealth();
	Health->SetShield(FMath::Min(Health->GetShield() + Most * Share, FMath::Max(Health->GetShield(), Most * RPGForgeTuning::MostWard)));
	WardUntil = Now() + RPGForgeTuning::WardSeconds;
}

void URPGForgeComponent::LayTrap(const FRPGTrophyRow& Piece, float Damage)
{
	while (Traps.Num() < RPGForgeTuning::TrapCount)
	{
		FActorSpawnParameters Parameters;
		Parameters.Owner = GetOwner();
		Parameters.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		ARPGDashTrap* Trap = GetWorld()->SpawnActor<ARPGDashTrap>(ARPGDashTrap::StaticClass(), FTransform::Identity, Parameters);
		if (!Trap)
		{
			return;
		}
		Trap->LoadModel();
		Traps.Add(Trap);
	}
	ARPGDashTrap* Oldest = nullptr;
	for (ARPGDashTrap* Trap : Traps)
	{
		if (!Trap->IsWaiting())
		{
			Oldest = Trap;
			break;
		}
		Oldest = !Oldest || Trap->GetAge() > Oldest->GetAge() ? Trap : Oldest;
	}
	Oldest->Open(GetGround(*GetOwner()), MakeBlow(Piece, Damage));
}

// --- Kills -----------------------------------------------------------------------------------------------------------

void URPGForgeComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	using namespace RPGForgeTuning;
	CollectParts(Event.EnemyId, true);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Weapon = GetWeapon();
	if (!Data || !Weapon || Event.KillingBlow.Instigator.Get() != GetOwner())
	{
		return;
	}
	bKilled = true;
	if (const FRPGTrophyRow* Heart = RPGForge::FindHeart(*Data, Weapon->Wand))
	{
		if (Heart->IsMixed())
		{
			AnswerMixedKill(*Heart, Event);
		}
		else if (Heart->Element == ERPGElement::Physical)
		{
			Drink(0.018f);
		}
	}
	if (const FRPGCurseRow* Curse = RPGBond::FindCurse(Weapon->Wand.Curse))
	{
		Bleed(Curse->KillBlood * Weapon->Wand.CurseDepth);
	}
	WakeGraft(RPGBond::Kill);
	// What a piece has killed counts for the blow that it sits in.
	const int32 Index = Event.KillingBlow.Blow > 0 ? Event.KillingBlow.Blow : Event.KillingBlow.SourceId == Source ? Blow.Index : 0;
	if (const FRPGTrophyRow* Piece = RPGForge::FindPiece(*Data, Weapon->Wand, Index))
	{
		AnswerKill(*Piece, Event, GetPower(Piece->Id));
	}
}

void URPGForgeComponent::AnswerKill(const FRPGTrophyRow& Piece, const FRPGEnemyKilledEvent& Event, float Power)
{
	using namespace RPGForgeTuning;

	UWorld* World = GetWorld();
	const FVector There(Event.Location.X, Event.Location.Y, Event.Location.Z);
	const FString Id = Piece.Id.ToString();
	if (Id == TEXT("LastNoose"))
	{
		AActor* Next = RPGSpellCombat::FindNearest(World, There, 1000.f, { Event.Enemy.Get(), GetOwner() });
		ACharacter* Body = Cast<ACharacter>(Next);
		if (Body && !RPGSpellCombat::IsHeavy(Next))
		{
			const FVector Way = There - Next->GetActorLocation();
			Body->LaunchCharacter(Way.GetSafeNormal2D() * FMath::Min<double>(1500.0, Way.Size2D() * 3.4) + FVector(0.0, 0.0, 180.0), true, true);
			if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
			{
				RPGFX::Beam(*Field, There, Next->GetActorLocation(), MakeBlow(Piece, 0.f).Look, 12.f, 0.3f);
			}
			URPGEventSubsystem::PlayCue(this, TEXT("HangmanAttack"));
		}
	}
	else if (Id == TEXT("IronEmber"))
	{
		// One that burst lights the next one, but each time it is weaker.
		const float Harm = FMath::Min(Event.KillingBlow.Amount, 400.f) * (Event.KillingBlow.SourceId == Source ? 0.6f : 1.f) * 0.9f * Power;
		if (Harm < 4.f || !RPGSpellCombat::SpendBudget(World, 1.f))
		{
			return;
		}
		After(0.32f, [this, There, Burst = MakeBlow(Piece, Harm, 420.f)]()
		{
			RPGSpellCombat::HitArea(Burst, GetWorld(), There, 240.f, FVector::ForwardVector);
			RPGSpellCombat::ShowBlast(Burst, GetWorld(), There, 240.f, 1.f);
		});
	}
	else if (Id == TEXT("RedThread"))
	{
		URPGHealthComponent* Health = GetPlayer()->GetHealth();
		if (ARPGFXField* Field = ARPGFXField::Get(this); Field && Field->HasArt())
		{
			RPGFX::Beam(*Field, There, GetOwner()->GetActorLocation(), MakeBlow(Piece, 0.f).Look, 16.f, 0.35f);
		}
		if (Health->GetHealthFraction() < 0.995f)
		{
			Drink(0.045f * Power);
		}
		else
		{
			AddWard(0.05f * Power);
		}
	}
}

// --- Ropes -----------------------------------------------------------------------------------------------------------

void URPGForgeComponent::Tie(AActor& First, AActor& Second, const FLinearColor& Color, bool bThread, float Seconds)
{
	DropTies();
	if (Ropes.IsEmpty())
	{
		Ropes.SetNum(2);
	}
	TObjectPtr<URPGEnemyRopeComponent>& Rope = Ropes[bThread ? 0 : 1];
	if (!Rope)
	{
		Rope = NewObject<URPGEnemyRopeComponent>(GetOwner());
		if (bThread)
		{
			Rope->SetThread(Color * 2.5f);
		}
		Rope->SetupAttachment(GetOwner()->GetRootComponent());
		Rope->RegisterComponent();
	}
	FTie& Entry = Ties.AddDefaulted_GetRef();
	Entry.First = &First;
	Entry.Second = &Second;
	Entry.Rope = Rope;
	Entry.Left = Seconds;
}

void URPGForgeComponent::DropTies()
{
	for (const FTie& Entry : Ties)
	{
		if (Entry.Rope.IsValid())
		{
			Entry.Rope->HideRope();
		}
	}
	Ties.Reset();
}

void URPGForgeComponent::TickTies(float DeltaTime)
{
	for (int32 Index = Ties.Num() - 1; Index >= 0; --Index)
	{
		FTie& Entry = Ties[Index];
		Entry.Left -= DeltaTime;
		const bool bHolds = Entry.Left > 0.f && RPGSpellCombat::IsTarget(Entry.First.Get()) && RPGSpellCombat::IsTarget(Entry.Second.Get());
		if (!bHolds)
		{
			if (Entry.Rope.IsValid())
			{
				Entry.Rope->HideRope();
			}
			Ties.RemoveAt(Index);
		}
		else if (Entry.Rope.IsValid())
		{
			Entry.Rope->Draw(Entry.First->GetActorLocation(), Entry.Second->GetActorLocation(), 40.f);
		}
	}
}
