#include "UI/Shell/RPGHints.h"

#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGPickup.h"
#include "UI/Shell/RPGShellSubsystem.h"

#define LOCTEXT_NAMESPACE "RPGHints"

namespace RPGHintsPrivate
{
	/** The moment has to last this long, so that nothing flashes up. */
	constexpr float Patience = 0.5f;
	constexpr float FadeTime = 0.25f;
	constexpr float DoneTime = 0.9f;
	/** An ignored hint goes away, and returns after a rest. */
	constexpr float LongestShow = 16.f;
	constexpr float RestTime = 35.f;
	constexpr float WalkToLearn = 350.f;
	/** Between walking and the 2200 of a dash. */
	constexpr float DashSpeed = 1500.f;
	/** Seconds without a hit until the player has time for the bag. */
	constexpr float Calm = 4.f;
	constexpr float WandReach = 1500.f;
	constexpr float LowHealth = 0.55f;

	TArray<FName> GetBelt(const URPGInventoryComponent* Bag)
	{
		TArray<FName> Belt;
		for (int32 Slot = 0; Bag && Slot < RPGWandBelt::SlotCount; ++Slot)
		{
			Belt.Add(Bag->GetBeltWandId(Slot));
		}
		return Belt;
	}

	/** In the order of FRPGHints::EHint. These names are stored. */
	const TCHAR* const Ids[] = { TEXT("Move"), TEXT("Attack"), TEXT("Dash"), TEXT("PickUp"), TEXT("Table"), TEXT("Merge"), TEXT("Equip"), TEXT("Drink") };
}

bool FRPGHints::IsLearned(EHint Hint) const
{
	return URPGRunRecord::Get().LearnedHints.Contains(FName(RPGHintsPrivate::Ids[static_cast<int32>(Hint)]));
}

void FRPGHints::Learn(EHint Hint)
{
	URPGRunRecord::Get().LearnedHints.AddUnique(FName(RPGHintsPrivate::Ids[static_cast<int32>(Hint)]));
}

void FRPGHints::Reset()
{
	URPGRunRecord::Get().LearnedHints.Reset();
	*this = FRPGHints();
}

void FRPGHints::Observe(const APawn& Player, float DeltaSeconds)
{
	if (Watched.Get() != &Player)
	{
		Watched = &Player;
		Inventory = Player.FindComponentByClass<URPGInventoryComponent>();
		LastLocation = Player.GetActorLocation();
		LastBelt = RPGHintsPrivate::GetBelt(Inventory.Get());
	}

	const FVector Location = Player.GetActorLocation();
	const float Moved = static_cast<float>(FVector::Dist2D(Location, LastLocation));
	LastLocation = Location;
	// Teleports are neither walking nor dashing.
	Speed = Moved < 400.f ? static_cast<float>(Player.GetVelocity().Size2D()) : 0.f;
	Walked += Moved < 400.f ? Moved : 0.f;
	TimeSinceFight += DeltaSeconds;
	if (const URPGHealthComponent* Health = URPGHealthComponent::Find(&Player))
	{
		HealthFraction = Health->GetHealthFraction();
	}

	bDrank = false;
	bChangedBelt = false;
	if (const URPGInventoryComponent* Bag = Inventory.Get())
	{
		bDrank = Bag->GetPotionCooldownFraction() > 0.f;
		TArray<FName> Belt = RPGHintsPrivate::GetBelt(Bag);
		bChangedBelt = Belt != LastBelt && Bag->IsInventoryOpen();
		LastBelt = MoveTemp(Belt);
	}
}

bool FRPGHints::IsDone(EHint Hint) const
{
	const URPGInventoryComponent* Bag = Inventory.Get();
	switch (Hint)
	{
	case EHint::Move: return Walked > RPGHintsPrivate::WalkToLearn;
	case EHint::Attack: return bDealtDamage;
	// A knockback is fast as well, but it only follows a hit.
	case EHint::Dash: return Speed > RPGHintsPrivate::DashSpeed && TimeSinceFight > 0.15f;
	case EHint::PickUp: return bPickedUpWand;
	case EHint::Table: return Bag && Bag->IsCraftingOpen();
	case EHint::Merge: return bMerged;
	case EHint::Equip: return bChangedBelt;
	case EHint::Drink: return bDrank;
	default: return false;
	}
}

bool FRPGHints::IsUseful(EHint Hint) const
{
	using namespace RPGHintsPrivate;
	const URPGInventoryComponent* Bag = Inventory.Get();
	const bool bCalm = TimeSinceFight > Calm;
	const bool bWindowOpen = Bag && (Bag->IsInventoryOpen() || Bag->IsCraftingOpen());
	const int32 Wands = Bag ? Bag->GetWands().Num() : 0;
	const int32 OnKeys = LastBelt.FilterByPredicate([](const FName& Wand) { return !Wand.IsNone(); }).Num();
	switch (Hint)
	{
	case EHint::Move: return true;
	case EHint::Attack: return IsLearned(EHint::Move);
	case EHint::Dash: return HitsTaken > 0 && !bCalm;
	case EHint::PickUp: return bWandNearby && !bWindowOpen;
	// With only two, merging would leave a single attack.
	case EHint::Table: return Wands > 2 && bCalm && !bWindowOpen;
	case EHint::Merge: return Wands >= 2 && Bag && Bag->IsCraftingOpen();
	// One thing after the other: first the table, then the bag.
	case EHint::Equip: return Wands > OnKeys && bCalm && IsLearned(EHint::Table) && !(Bag && Bag->IsCraftingOpen());
	case EHint::Drink: return Bag && HealthFraction < LowHealth && HealthFraction > 0.f && Bag->CountPotions(true) > 0;
	default: return false;
	}
}

void FRPGHints::Tick(UWorld& World, const APawn* Player, float DeltaSeconds)
{
	using namespace RPGHintsPrivate;
	constexpr int32 Count = static_cast<int32>(EHint::Count);

	if (!Player)
	{
		Alpha = 0.f;
		return;
	}
	Observe(*Player, DeltaSeconds);

	NextScan -= DeltaSeconds;
	if (NextScan <= 0.f && !IsLearned(EHint::PickUp))
	{
		NextScan = 0.5f;
		bWandNearby = false;
		for (TActorIterator<ARPGPickup> It(&World); It; ++It)
		{
			if (It->GetItemType() == ERPGItemType::Staff && FVector::Dist2D(It->GetActorLocation(), Player->GetActorLocation()) < WandReach)
			{
				bWandNearby = true;
				break;
			}
		}
	}

	for (int32 Index = 0; Index < Count; ++Index)
	{
		const EHint Hint = static_cast<EHint>(Index);
		Rest[Index] = FMath::Max(0.f, Rest[Index] - DeltaSeconds);
		if (!IsLearned(Hint) && IsDone(Hint))
		{
			Learn(Hint);
			if (Hint == Shown)
			{
				DoneTime = RPGHintsPrivate::DoneTime;
			}
		}
	}

	if (Shown != EHint::Count)
	{
		const int32 Index = static_cast<int32>(Shown);
		const bool bLearned = IsLearned(Shown);
		ShownTime += DeltaSeconds;
		DoneTime = FMath::Max(0.f, DoneTime - DeltaSeconds);
		if (!bLearned && ShownTime > LongestShow)
		{
			Rest[Index] = RestTime;
		}
		const bool bStay = bLearned ? DoneTime > 0.f : Rest[Index] <= 0.f && IsUseful(Shown);
		Alpha = FMath::Clamp(Alpha + (bStay ? DeltaSeconds : -DeltaSeconds) / FadeTime, 0.f, 1.f);
		if (!bStay && Alpha <= 0.f)
		{
			Shown = EHint::Count;
		}
		return;
	}

	// Saving a life comes first, walking last.
	constexpr EHint Order[] = { EHint::Drink, EHint::Merge, EHint::Dash, EHint::PickUp, EHint::Table, EHint::Equip, EHint::Move, EHint::Attack };
	EHint Best = EHint::Count;
	for (const EHint Hint : Order)
	{
		if (!IsLearned(Hint) && Rest[static_cast<int32>(Hint)] <= 0.f && IsUseful(Hint))
		{
			Best = Hint;
			break;
		}
	}
	CandidateTime = Best == Candidate ? CandidateTime + DeltaSeconds : 0.f;
	Candidate = Best;
	if (Best != EHint::Count && CandidateTime >= Patience)
	{
		Shown = Best;
		ShownTime = 0.f;
		DoneTime = 0.f;
		Alpha = 0.f;
	}
}

FRPGHintView FRPGHints::GetView(bool bGamepad) const
{
	FRPGHintView View;
	View.Alpha = Shown == EHint::Count ? 0.f : Alpha;
	View.bDone = Shown != EHint::Count && IsLearned(Shown);

	// The key of an action, or its button when the player holds a gamepad and it has one. None when it has neither.
	const auto KeysOf = [bGamepad](ERPGAction Action)
	{
		TArray<FString> Keys;
		if (bGamepad && RPGKeys::GetPad(Action).IsValid())
		{
			Keys.Add(RPGKeys::GetPadLabel(Action));
		}
		else if (RPGKeys::GetKey(Action).IsValid())
		{
			Keys.Add(RPGKeys::GetKeyLabel(Action));
		}
		return Keys;
	};
	switch (Shown)
	{
	case EHint::Move:
		View.Keys = bGamepad ? TArray<FString>{ TEXT("PadLS") } : TArray<FString>{ RPGKeys::GetKeyLabel(ERPGAction::MoveUp),
			RPGKeys::GetKeyLabel(ERPGAction::MoveLeft), RPGKeys::GetKeyLabel(ERPGAction::MoveDown), RPGKeys::GetKeyLabel(ERPGAction::MoveRight) };
		View.Text = LOCTEXT("Move", "Walk");
		break;
	case EHint::Attack:
		View.Keys = { bGamepad ? TEXT("PadRS") : TEXT("Mouse") };
		View.Keys.Append(KeysOf(ERPGAction::Weapon1));
		View.Text = LOCTEXT("Attack", "Aim and attack");
		break;
	case EHint::Dash:
		View.Keys = KeysOf(ERPGAction::Dash);
		View.Text = LOCTEXT("Dash", "Dash through the blow");
		break;
	case EHint::PickUp:
		View.Text = LOCTEXT("PickUp", "A wand! Walk to it");
		break;
	case EHint::Table:
		View.Keys = KeysOf(ERPGAction::Anvil);
		View.Text = LOCTEXT("Table", "Open the anvil");
		break;
	case EHint::Merge:
		View.Text = LOCTEXT("Merge", "Put in two weapons and forge one");
		break;
	case EHint::Equip:
		View.Keys = KeysOf(ERPGAction::Bag);
		View.Text = LOCTEXT("Equip", "Open the bag and drag a wand onto a key");
		break;
	case EHint::Drink:
		View.Keys = KeysOf(ERPGAction::HealthPotion);
		View.Text = LOCTEXT("Drink", "Drink");
		break;
	default:
		break;
	}
	return View;
}

#undef LOCTEXT_NAMESPACE
