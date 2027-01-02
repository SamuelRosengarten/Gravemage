#include "Classes/RPGClassArt.h"

#include "Classes/RPGClassArtComponent.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"

namespace RPGClassArtPrivate
{
	static float GetFromTree(const URPGClassArt& Art, FName Name)
	{
		const AActor* Player = Art.GetPlayer();
		const URPGClassComponent* Class = Player ? Player->FindComponentByClass<URPGClassComponent>() : nullptr;
		return Class ? Class->GetArtNumbers().FindRef(Name) : 0.f;
	}
}

URPGClassArtComponent* URPGClassArt::GetHost() const
{
	return GetTypedOuter<URPGClassArtComponent>();
}

ARPGMageCharacter* URPGClassArt::GetPlayer() const
{
	const URPGClassArtComponent* Host = GetHost();
	return Host ? Cast<ARPGMageCharacter>(Host->GetOwner()) : nullptr;
}

float URPGClassArt::Number(const TCHAR* Name, float Otherwise) const
{
	const FName Key(Name);
	const float* Found = Path.IsNone() ? nullptr : PathRow.Numbers.Find(Key);
	Found = Found ? Found : Row.Numbers.Find(Key);
	return (Found ? *Found : Otherwise) + RPGClassArtPrivate::GetFromTree(*this, Key);
}

float URPGClassArt::GetCooldown() const
{
	const float Seconds = !Path.IsNone() && PathRow.Cooldown > 0.f ? PathRow.Cooldown : Row.Cooldown;
	return FMath::Max(0.f, Seconds + RPGClassArtPrivate::GetFromTree(*this, TEXT("Cooldown")));
}

float URPGClassArt::GetBotHold(const FRPGArtMoment& Moment) const
{
	return Moment.Prey ? WantsKey(*Moment.Prey) : -1.f;
}
