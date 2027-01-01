#include "Core/RPGFocus.h"

#include "Components/PrimitiveComponent.h"
#include "Core/RPGHealthComponent.h"
#include "GameFramework/Actor.h"

const FName RPGFocus::LootTag(TEXT("Loot"));

namespace RPGFocusKinds
{
	// The numbers are known to the material.
	constexpr int32 Player = 1;
	constexpr int32 Enemy = 2;
	constexpr int32 Loot = 3;
}

void RPGFocus::MarkThing(UPrimitiveComponent& Component)
{
	Component.SetCustomDepthStencilValue(RPGFocusKinds::Loot);
	Component.SetRenderCustomDepth(true);
}

void RPGFocus::Mark(UPrimitiveComponent& Component)
{
	using namespace RPGFocusKinds;

	const AActor* Owner = Component.GetOwner();
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Owner);
	const int32 Kind = Health ? (Health->Team == ERPGTeam::Player ? Player : Enemy) : Owner && Owner->ActorHasTag(LootTag) ? Loot : Player;
	Component.SetCustomDepthStencilValue(Kind);
	Component.SetRenderCustomDepth(true);
}

void RPGFocus::Clear(UPrimitiveComponent& Component)
{
	Component.SetRenderCustomDepth(false);
}
