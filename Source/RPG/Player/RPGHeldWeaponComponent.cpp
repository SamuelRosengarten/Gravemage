#include "Player/RPGHeldWeaponComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGWeaponModel.h"
#include "Forge/RPGForgeModel.h"
#include "GameFramework/Actor.h"

namespace RPGHeldWeaponTuning
{
	/** Of a greatsword in the hand, in cm. */
	constexpr float BladeLength = 112.f;
	constexpr float Glow = 1.1f;
	/** What it was quenched in: a still sheen of its own, and a tint of the glow when something burns in the weapon. Both at the best finish. */
	constexpr float Sheen = 0.45f;
	constexpr float SheenTint = 0.35f;
	/** Pieces in the hand are larger than on the anvil, or nobody would see them from above. */
	constexpr float PieceSize = 1.3f;
}

URPGHeldWeaponComponent::URPGHeldWeaponComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	// Only looks whether the toolbar has changed. Using a weapon shows it at once.
	PrimaryComponentTick.TickInterval = 0.2f;
}

void URPGHeldWeaponComponent::Use(FName WeaponId)
{
	Used = WeaponId;
	Show(WeaponId);
}

void URPGHeldWeaponComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	Show(FindWeapon());
	UpdateGlow();
}

FVector URPGHeldWeaponComponent::GetBladePoint(float Share) const
{
	const USceneComponent* Hand = Hands.Num() > 0 ? Hands[0].Get() : nullptr;
	return Hand ? Hand->GetComponentLocation() + Hand->GetForwardVector() * RPGHeldWeaponTuning::BladeLength * Share : GetOwner()->GetActorLocation();
}

void URPGHeldWeaponComponent::UpdateGlow()
{
	using namespace RPGHeldWeaponTuning;
	if (Hands.IsEmpty())
	{
		return;
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	// The blade glows with its heart, or with its last piece.
	const FRPGItemRow* Weapon = Data ? Data->FindItem(Shown) : nullptr;
	const FRPGTrophyRow* Part = Weapon ? Data->FindTrophy(!Weapon->Wand.Heart.IsNone() ? Weapon->Wand.Heart : Weapon->Wand.GetPiece(3)) : nullptr;
	// How well it was struck can be seen, but even a clumsy finish shows a little.
	const float Finish = Weapon && !Weapon->Wand.Finish.IsNone() ? 0.3f + 0.7f * FMath::Clamp(Weapon->Wand.Skill, 0.f, 1.f) : 0.f;
	const FLinearColor Quenched = Finish > 0.f ? RPGBond::GetFinishColor(Weapon->Wand.Finish) : FLinearColor::White;
	const float Strength = Part ? Glow * (0.85f + 0.15f * FMath::Sin(GetWorld()->GetTimeSeconds() * 2.6f)) : Sheen * Finish;
	const FLinearColor Color = Part ? FMath::Lerp(Part->Color, Quenched, SheenTint * Finish) : Quenched;
	for (USceneComponent* Hand : Hands)
	{
		if (Hand)
		{
			RPGWeaponModel::SetGlow(*Hand, Color, Strength);
		}
	}
}

FName URPGHeldWeaponComponent::FindWeapon() const
{
	FName First;
	for (UActorComponent* Component : GetOwner()->GetComponents())
	{
		const IRPGWandSource* Source = Cast<IRPGWandSource>(Component);
		for (int32 SlotIndex = 0; Source && SlotIndex < RPGWandBelt::SlotCount; ++SlotIndex)
		{
			const FRPGItemRow* Row = Source->GetBeltWand(SlotIndex);
			if (Row && Row->Id == Used)
			{
				return Used;
			}
			First = Row && First.IsNone() ? Row->Id : First;
		}
	}
	return First;
}

void URPGHeldWeaponComponent::PutAway()
{
	for (USceneComponent* Hand : Hands)
	{
		if (Hand)
		{
			TArray<USceneComponent*> Parts;
			Hand->GetChildrenComponents(true, Parts);
			for (USceneComponent* Part : Parts)
			{
				Part->DestroyComponent();
			}
			Hand->DestroyComponent();
		}
	}
	Hands.Reset();
}

void URPGHeldWeaponComponent::LetGo()
{
	PutAway();
	Shown = NAME_None;
}

void URPGHeldWeaponComponent::Show(FName WeaponId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(WeaponId) : nullptr;
	// The same weapon looks different after a visit to the forge.
	const FString Wanted = Row ? RPGForgeModel::GetLook(*Row) : FString();
	URPGVisualComponent* Visual = GetOwner()->FindComponentByClass<URPGVisualComponent>();
	if (!Visual || (WeaponId == Shown && Wanted == Look))
	{
		return;
	}

	Shown = WeaponId;
	Look = Wanted;
	PutAway();
	if (!Row)
	{
		Visual->ShowOwnWeapon();
		return;
	}
	for (const bool bLeft : { false, true })
	{
		USceneComponent* Hand = NewObject<USceneComponent>(GetOwner());
		Hand->SetMobility(EComponentMobility::Movable);
		Hand->RegisterComponent();
		Visual->AttachToHand(*Hand, bLeft);
		Hands.Add(Hand);
		if (bLeft)
		{
			RPGForgeModel::BuildOff(*GetOwner(), *Hand, *Data, *Row, RPGHeldWeaponTuning::PieceSize);
		}
		else
		{
			RPGForgeModel::BuildMain(*GetOwner(), *Hand, *Data, *Row, RPGHeldWeaponTuning::PieceSize);
		}
	}
}
