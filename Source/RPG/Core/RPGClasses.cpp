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

const TCHAR* RPGClasses::GetResourceName(ERPGResource Resource)
{
	switch (Resource)
	{
	case ERPGResource::Fury: return TEXT("Fury");
	case ERPGResource::Resolve: return TEXT("Resolve");
	case ERPGResource::Energy: return TEXT("Energy");
	default: return TEXT("Mana");
	}
}

ERPGResource RPGClasses::GetResource(const AActor* Player)
{
	const FRPGClassRow* Row = FindRow(Player);
	return Row ? Row->Resource : ERPGResource::Mana;
}

FString RPGClasses::NameResource(const FString& Text, ERPGResource Resource)
{
	if (Resource == ERPGResource::Mana)
	{
		return Text;
	}
	const FString Name = GetResourceName(Resource);
	const TCHAR* const Potion = Resource == ERPGResource::Fury ? TEXT("of Embers") : Resource == ERPGResource::Resolve ? TEXT("of Iron") : TEXT("of Sparks");
	const TCHAR* const Taste = Resource == ERPGResource::Fury ? TEXT("Chili") : Resource == ERPGResource::Resolve ? TEXT("Gravel") : TEXT("Coffee");
	// Only mana grows by that number alone.
	return Text.Replace(TEXT("Mana per second"), *(Name + TEXT(" gain")), ESearchCase::CaseSensitive)
		.Replace(TEXT("Mana"), *Name, ESearchCase::CaseSensitive)
		.Replace(TEXT("mana"), *Name.ToLower(), ESearchCase::CaseSensitive)
		.Replace(TEXT("of Blue"), Potion, ESearchCase::CaseSensitive)
		.Replace(TEXT("Blueberry"), Taste, ESearchCase::CaseSensitive);
}

FLinearColor RPGClasses::GetResourceColor(ERPGResource Resource)
{
	switch (Resource)
	{
	case ERPGResource::Fury: return FLinearColor(FColor(255, 150, 54));
	case ERPGResource::Resolve: return FLinearColor(FColor(238, 206, 128));
	case ERPGResource::Energy: return FLinearColor(FColor(190, 240, 96));
	default: return FLinearColor(FColor(120, 186, 255));
	}
}
