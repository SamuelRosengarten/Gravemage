#include "Player/RPGHeldWeaponComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "Forge/RPGForgeModel.h"
#include "GameFramework/Actor.h"

namespace RPGHeldWeaponTuning
{
	/** Of a greatsword in the hand, in cm. */
	constexpr float BladeLength = 112.f;
	constexpr float Glow = 1.1f;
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
	const float Strength = Part ? Glow * (0.85f + 0.15f * FMath::Sin(GetWorld()->GetTimeSeconds() * 2.6f)) : 0.f;
	const FLinearColor Color = Part ? Part->Color : FLinearColor::White;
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
