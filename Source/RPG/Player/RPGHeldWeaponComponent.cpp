#include "Player/RPGHeldWeaponComponent.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGVisualComponent.h"
#include "Crafting/RPGWeaponModel.h"
#include "GameFramework/Actor.h"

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

void URPGHeldWeaponComponent::Show(FName WeaponId)
{
	if (WeaponId == Shown)
	{
		return;
	}
	URPGVisualComponent* Visual = GetOwner()->FindComponentByClass<URPGVisualComponent>();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(WeaponId) : nullptr;
	if (!Visual)
	{
		return;
	}

	Shown = WeaponId;
	PutAway();
	if (!Row || Row->Wand.Family == ERPGWeaponFamily::Wand)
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
			RPGWeaponModel::AddOff(*GetOwner(), *Hand, Row->GetLookId());
		}
		else
		{
			RPGWeaponModel::AddMain(*GetOwner(), *Hand, Row->GetLookId());
		}
	}
}
