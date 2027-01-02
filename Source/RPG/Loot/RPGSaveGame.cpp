#include "Loot/RPGSaveGame.h"

#include "Core/RPGClasses.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"
#include "RPG.h"

namespace RPGSavePrivate
{
	const TCHAR* const Main = TEXT("Main");
	const TCHAR* const Backup = TEXT("Backup");
	const TCHAR* const Rejected = TEXT("Rejected");
	const TCHAR* const ProfileSlot = TEXT("RPG_Profile");
	constexpr int32 UserIndex = 0;

	struct FFileHeader
	{
		uint32 Magic = 0;
		uint32 PayloadSize = 0;
		uint32 PayloadCrc = 0;
	};
	constexpr uint32 FileMagic = 0x53475052; // "RPGS"

	FString MakeSlot(FName ClassId, const TCHAR* Kind)
	{
		return FString::Printf(TEXT("RPG_%s_%s"), *ClassId.ToString(), Kind);
	}

	/** The only save there was before the classes. */
	FString MakeOldSlot(const TCHAR* Kind)
	{
		return FString::Printf(TEXT("RPG_%s"), Kind);
	}

	bool ReadSlot(const FString& Slot, TArray<uint8>& OutBytes)
	{
		return UGameplayStatics::DoesSaveGameExist(Slot, UserIndex)
			&& UGameplayStatics::LoadDataFromSlot(OutBytes, Slot, UserIndex);
	}

	bool WriteSlot(const FString& Slot, USaveGame& Object)
	{
		TArray<uint8> Payload;
		if (!UGameplayStatics::SaveGameToMemory(&Object, Payload) || Payload.IsEmpty())
		{
			return false;
		}

		FFileHeader Header;
		Header.Magic = FileMagic;
		Header.PayloadSize = static_cast<uint32>(Payload.Num());
		Header.PayloadCrc = FCrc::MemCrc32(Payload.GetData(), Payload.Num());

		TArray<uint8> Bytes;
		Bytes.Append(reinterpret_cast<const uint8*>(&Header), sizeof(Header));
		Bytes.Append(Payload);
		return UGameplayStatics::SaveDataToSlot(Bytes, Slot, UserIndex);
	}

	/** Null when the bytes are damaged. */
	USaveGame* Unpack(const TArray<uint8>& Bytes)
	{
		constexpr int32 HeaderSize = sizeof(FFileHeader);
		if (Bytes.Num() <= HeaderSize)
		{
			return nullptr;
		}

		FFileHeader Header;
		FMemory::Memcpy(&Header, Bytes.GetData(), HeaderSize);
		const int32 PayloadSize = Bytes.Num() - HeaderSize;
		if (Header.Magic != FileMagic
			|| Header.PayloadSize != static_cast<uint32>(PayloadSize)
			|| Header.PayloadCrc != FCrc::MemCrc32(Bytes.GetData() + HeaderSize, PayloadSize))
		{
			return nullptr;
		}

		TArray<uint8> Payload;
		Payload.Append(Bytes.GetData() + HeaderSize, PayloadSize);
		return UGameplayStatics::LoadGameFromMemory(Payload);
	}

	/** Null when the bytes are damaged or come from a version that this build cannot read. */
	URPGSaveGame* Decode(const TArray<uint8>& Bytes)
	{
		URPGSaveGame* Save = Cast<URPGSaveGame>(Unpack(Bytes));
		if (!Save || Save->SaveVersion < 1 || Save->SaveVersion > URPGSaveGame::CurrentVersion)
		{
			return nullptr;
		}
		// Migrations go here, one step per version.
		if (Save->SaveVersion == 1)
		{
			// Staves were plain item ids.
			Save->Wands.Reset();
			Save->SaveVersion = 2;
		}
		if (Save->SaveVersion == 2)
		{
			// Spells had a list and keys of their own, which are dropped. The inventory gives every old wand the attack of the wand it
			// looks like, and fills the toolbar because the belt is empty.
			Save->Belt.Reset();
			Save->SaveVersion = 3;
		}
		if (Save->SaveVersion == 3)
		{
			// The Red Courtyard was the whole game. Now three areas lead to it.
			Save->ClearedZones = { FName(TEXT("Blackwood")), FName(TEXT("RedFord")), FName(TEXT("GallowsGate")) };
			Save->LastZone = TEXT("Courtyard");
			Save->SaveVersion = 4;
		}
		if (Save->SaveVersion == 4)
		{
			// There were only mages. Progression finds out which bosses they must have killed.
			Save->ClassId = RPGClasses::GetDefaultClass();
			Save->SaveVersion = 5;
		}
		if (Save->SaveVersion == 5)
		{
			// The areas have become the places of one world. Everyone begins at its camp, and the dead bosses stay dead.
			Save->LastZone = NAME_None;
			Save->SaveVersion = 6;
		}
		if (Save->SaveVersion == 6)
		{
			// Every level stays, and what was on the way to the next one is blood. The nodes of the old tree mean something else now: their points
			// come back, because they are only counted. The bag turns potions into gold.
			Save->Blood = FMath::Max(0, Save->XP);
			Save->XP = 0;
			Save->Upgrades.Reset();
			UE_LOG(LogRPG, Log, TEXT("The save becomes version 7: level %d, %d blood, all upgrade points back"), Save->Level, Save->Blood);
			Save->SaveVersion = 7;
		}
		if (Save->WorldVersion != URPGSaveGame::CurrentWorld)
		{
			// The land has moved under the map and the grave. What lay in the grave comes back. Everybody wakes up at the last fire, wherever it
			// burns now, or at the first camp.
			const int64 Blood = static_cast<int64>(FMath::Max(0, Save->Blood)) + FMath::Max(0, Save->GraveBlood);
			const int64 Gold = static_cast<int64>(FMath::Max(0, Save->Gold)) + FMath::Max(0, Save->GraveGold);
			Save->Blood = static_cast<int32>(FMath::Min<int64>(Blood, MAX_int32));
			Save->Gold = static_cast<int32>(FMath::Min<int64>(Gold, MAX_int32));
			UE_LOG(LogRPG, Log, TEXT("The save comes into version %d of the land: the map is veiled again, and the grave gives back %d blood and %d gold"), URPGSaveGame::CurrentWorld, Save->GraveBlood, Save->GraveGold);
			Save->SeenMap.Reset();
			Save->bGrave = false;
			Save->GraveAt = FVector2D::ZeroVector;
			Save->GraveWeapon = NAME_None;
			Save->GraveGold = 0;
			Save->GraveBlood = 0;
			Save->WorldVersion = URPGSaveGame::CurrentWorld;
		}
		return Save;
	}

	/** Every way to the saves leads through here, so that the old one has found its new place before anyone looks. */
	URPGSaveProfile* LoadProfile()
	{
		TArray<uint8> Bytes;
		URPGSaveProfile* Profile = ReadSlot(ProfileSlot, Bytes) ? Cast<URPGSaveProfile>(Unpack(Bytes)) : nullptr;
		if (!Profile)
		{
			Profile = NewObject<URPGSaveProfile>();
		}
		if (Profile->bOldSaveCopied)
		{
			return Profile;
		}

		bool bCopied = true;
		for (const TCHAR* Kind : { Main, Backup })
		{
			const FString NewSlot = MakeSlot(RPGClasses::GetDefaultClass(), Kind);
			if (ReadSlot(MakeOldSlot(Kind), Bytes) && !UGameplayStatics::DoesSaveGameExist(NewSlot, UserIndex))
			{
				bCopied &= UGameplayStatics::SaveDataToSlot(Bytes, NewSlot, UserIndex);
				UE_LOG(LogRPG, Log, TEXT("The save from before the classes now belongs to %s"), *NewSlot);
			}
		}
		// Tried again the next time when the disk was full.
		if (bCopied)
		{
			Profile->bOldSaveCopied = true;
			WriteSlot(ProfileSlot, *Profile);
		}
		return Profile;
	}
}

FName URPGSaveGame::GetLastClass()
{
	return RPGSavePrivate::LoadProfile()->LastClass;
}

void URPGSaveGame::SetLastClass(FName ClassId)
{
	URPGSaveProfile* Profile = RPGSavePrivate::LoadProfile();
	if (Profile->LastClass != ClassId)
	{
		Profile->LastClass = ClassId;
		RPGSavePrivate::WriteSlot(RPGSavePrivate::ProfileSlot, *Profile);
	}
}

bool URPGSaveGame::Exists(FName ClassId)
{
	using namespace RPGSavePrivate;

	LoadProfile();
	return UGameplayStatics::DoesSaveGameExist(MakeSlot(ClassId, Main), UserIndex) || UGameplayStatics::DoesSaveGameExist(MakeSlot(ClassId, Backup), UserIndex);
}

void URPGSaveGame::DeleteFromDisk(FName ClassId)
{
	using namespace RPGSavePrivate;

	LoadProfile();
	for (const TCHAR* Kind : { Main, Backup })
	{
		const FString Slot = MakeSlot(ClassId, Kind);
		if (UGameplayStatics::DoesSaveGameExist(Slot, UserIndex))
		{
			UGameplayStatics::DeleteGameInSlot(Slot, UserIndex);
		}
	}
}

void URPGSaveGame::BeginNewGame(FName ClassId)
{
	DeleteFromDisk(ClassId);
	SetLastClass(ClassId);
	UE_LOG(LogRPG, Log, TEXT("New game: %s"), *ClassId.ToString());
}

URPGSaveGame* URPGSaveGame::LoadFromDisk(FName ClassId)
{
	using namespace RPGSavePrivate;

	LoadProfile();
	const FString MainSlot = MakeSlot(ClassId, Main);
	const FString BackupSlot = MakeSlot(ClassId, Backup);

	TArray<uint8> Bytes;
	if (ReadSlot(MainSlot, Bytes))
	{
		if (URPGSaveGame* Save = Decode(Bytes))
		{
			UGameplayStatics::SaveDataToSlot(Bytes, BackupSlot, UserIndex);
			return Save;
		}
		const FString RejectedSlot = MakeSlot(ClassId, Rejected);
		UE_LOG(LogRPG, Warning, TEXT("The save is damaged or from a newer version. It was copied to slot %s."), *RejectedSlot);
		UGameplayStatics::SaveDataToSlot(Bytes, RejectedSlot, UserIndex);
	}

	return ReadSlot(BackupSlot, Bytes) ? Decode(Bytes) : nullptr;
}

bool URPGSaveGame::SaveToDisk()
{
	SaveVersion = CurrentVersion;
	WorldVersion = CurrentWorld;
	return !ClassId.IsNone() && RPGSavePrivate::WriteSlot(RPGSavePrivate::MakeSlot(ClassId, RPGSavePrivate::Main), *this);
}
