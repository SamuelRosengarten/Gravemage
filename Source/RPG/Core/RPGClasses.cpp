#include "Core/RPGClasses.h"

#include "Components/ActorComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "GameFramework/Actor.h"

FName RPGClasses::GetDefaultClass()
{
	static const FName Mage(TEXT("Mage"));
	return Mage;
}

IRPGClassSource* RPGClasses::FindSource(const AActor* Player)
{
	if (Player)
	{
		for (UActorComponent* Component : Player->GetComponents())
		{
			if (IRPGClassSource* Source = Cast<IRPGClassSource>(Component))
			{
				return Source;
			}
		}
	}
	return nullptr;
}

const FRPGClassRow* RPGClasses::FindRow(const AActor* Player)
{
	const IRPGClassSource* Source = FindSource(Player);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(Player);
	return Source && Data ? Data->FindClass(Source->GetClassId()) : nullptr;
}

ERPGWeaponFamily RPGClasses::GetFamily(const AActor* Player)
{
	const FRPGClassRow* Row = FindRow(Player);
	return Row ? Row->Family : ERPGWeaponFamily::Wand;
}

const TCHAR* RPGClasses::GetWeaponNoun(ERPGWeaponFamily Family, bool bPlural)
{
	switch (Family)
	{
	case ERPGWeaponFamily::Greatsword: return bPlural ? TEXT("greatswords") : TEXT("greatsword");
	case ERPGWeaponFamily::SwordShield: return bPlural ? TEXT("swords and shields") : TEXT("sword and shield");
	case ERPGWeaponFamily::Dagger: return bPlural ? TEXT("pairs of daggers") : TEXT("pair of daggers");
	case ERPGWeaponFamily::Bell: return bPlural ? TEXT("bells") : TEXT("bell");
	case ERPGWeaponFamily::Scythe: return bPlural ? TEXT("scythes") : TEXT("scythe");
	case ERPGWeaponFamily::Bow: return bPlural ? TEXT("bows") : TEXT("bow");
	case ERPGWeaponFamily::Flask: return bPlural ? TEXT("flasks") : TEXT("flask");
	default: return bPlural ? TEXT("wands") : TEXT("wand");
	}
}
