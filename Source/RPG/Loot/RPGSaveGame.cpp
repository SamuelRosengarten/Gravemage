#include "Loot/RPGSaveGame.h"

#include "Kismet/GameplayStatics.h"
#include "Misc/Crc.h"
#include "RPG.h"

namespace RPGSavePrivate
{
	const TCHAR* const MainSlot = TEXT("RPG_Main");
	const TCHAR* const BackupSlot = TEXT("RPG_Backup");
	const TCHAR* const RejectedSlot = TEXT("RPG_Rejected");
	constexpr int32 UserIndex = 0;

	struct FFileHeader
	{
		uint32 Magic = 0;
		uint32 PayloadSize = 0;
		uint32 PayloadCrc = 0;
	};
	constexpr uint32 FileMagic = 0x53475052; // "RPGS"

	bool ReadSlot(const TCHAR* Slot, TArray<uint8>& OutBytes)
	{
		return UGameplayStatics::DoesSaveGameExist(Slot, UserIndex)
			&& UGameplayStatics::LoadDataFromSlot(OutBytes, Slot, UserIndex);
	}

	/** Null when the bytes are damaged or come from a version that this build cannot read. */
	URPGSaveGame* Decode(const TArray<uint8>& Bytes)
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
		URPGSaveGame* Save = Cast<URPGSaveGame>(UGameplayStatics::LoadGameFromMemory(Payload));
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
		return Save;
	}
}

URPGSaveGame* URPGSaveGame::LoadFromDisk()
{
	using namespace RPGSavePrivate;

	TArray<uint8> Bytes;
	if (ReadSlot(MainSlot, Bytes))
	{
		if (URPGSaveGame* Save = Decode(Bytes))
		{
			UGameplayStatics::SaveDataToSlot(Bytes, BackupSlot, UserIndex);
			return Save;
		}
		UE_LOG(LogRPG, Warning, TEXT("The save is damaged or from a newer version. It was copied to slot %s."), RejectedSlot);
		UGameplayStatics::SaveDataToSlot(Bytes, RejectedSlot, UserIndex);
	}

	return ReadSlot(BackupSlot, Bytes) ? Decode(Bytes) : nullptr;
}

bool URPGSaveGame::SaveToDisk()
{
	using namespace RPGSavePrivate;

	SaveVersion = CurrentVersion;
	TArray<uint8> Payload;
	if (!UGameplayStatics::SaveGameToMemory(this, Payload) || Payload.IsEmpty())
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
	return UGameplayStatics::SaveDataToSlot(Bytes, MainSlot, UserIndex);
}
