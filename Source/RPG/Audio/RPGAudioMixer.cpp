#include "Audio/RPGAudioMixer.h"

#include "Components/AudioComponent.h"
#include "Engine/World.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundClass.h"
#include "Sound/SoundWave.h"

namespace RPGAudioMix
{
	static TAutoConsoleVariable<float> CVarMaster(TEXT("rpg.Volume.Master"), 1.f, TEXT("Volume of everything, 0 to 1"));
	static TAutoConsoleVariable<float> CVarMusic(TEXT("rpg.Volume.Music"), 0.7f, TEXT("Volume of the music, 0 to 1"));
	static TAutoConsoleVariable<float> CVarEffects(TEXT("rpg.Volume.Effects"), 1.f, TEXT("Volume of effects and ambience, 0 to 1"));

	const TCHAR* const Folder = TEXT("/Game/Audio");
	constexpr int32 MaxVariations = 9;
	/**
	 * The engine mixes 32 sounds by default. Up to 15 of them are loops: nine for music, ambience, fires, river and portal, and six
	 * for what flies, streams or stays open (see RPGWandAudio in RPGAudioWands.cpp).
	 */
	constexpr int32 MaxVoices = 17;
	/** Sounds of this priority play even when all voices are taken. Set per wave by Tools/Audio/import_audio.py. */
	constexpr float ImportantPriority = 3.f;

	/**
	 * Sounds are mastered close to full scale, so a few at once would clip. Headroom lowers everything alike, and in a crowd each new
	 * sound is a little quieter than the last. check_sounds.py --crowd reads these numbers and measures the result.
	 */
	constexpr float Headroom = 0.6f;
	constexpr float CrowdDamping = 0.3f;
	constexpr double CrowdSeconds = 0.3;
	/** Sounds that carry the moment, such as a roar or a merge, are never lowered by the crowd. */
	constexpr float SoloPriority = 10.f;
	/** The music makes room for a busy fight: from this many voices on, down to BusyMusic when all are taken. */
	constexpr float BusyVoices = 6.f;
	constexpr float BusyMusic = 0.6f;

	/** A blow this fresh when time stops is the one that stopped it, and is left alone. */
	constexpr double FreshVoiceSeconds = 0.09;
	constexpr float SlowPitch = 0.55f;
	constexpr float OpenCutoff = 20000.f;
	constexpr float HitStopCutoff = 500.f;
	constexpr float LowHealthCutoff = 1800.f;
	/** Loops in the world that move further than this fade over instead of jumping. */
	constexpr double JumpDistance = 150.0;

	struct FTuning
	{
		const ANSICHAR* Name;
		/** Shortest real time between two of them. */
		float Interval;
		/** Largest random change, as a fraction. */
		float PitchSpread;
		float VolumeSpread;
	};

	/** Everything that differs from the default. */
	const FTuning Tunings[] = {
		{ "ArcaneBolt", 0.05f, 0.05f, 0.1f },
		{ "FireExplosion", 0.09f, 0.07f, 0.1f },
		{ "LightningZap", 0.09f, 0.06f, 0.1f },
		{ "MeteorImpact", 0.08f, 0.09f, 0.15f },
		{ "ShieldUp", 0.5f, 0.02f, 0.f },
		{ "ShieldBreak", 0.5f, 0.02f, 0.f },
		{ "FleshHit", 0.05f, 0.1f, 0.2f },
		{ "BoneCrack", 0.07f, 0.12f, 0.2f },
		{ "ArmorHit", 0.05f, 0.1f, 0.15f },
		{ "GoreBurst", 0.07f, 0.08f, 0.1f },
		{ "BloodDrip", 0.09f, 0.18f, 0.35f },
		{ "KnightHurt", 0.7f, 0.06f, 0.1f },
		{ "ArcherHurt", 0.6f, 0.06f, 0.1f },
		{ "BossHurt", 3.5f, 0.03f, 0.f },
		{ "BossWindup", 0.9f, 0.04f, 0.f },
		{ "BossCharge", 0.6f, 0.03f, 0.f },
		{ "BossSlam", 0.12f, 0.04f, 0.f },
		{ "BossVolley", 0.1f, 0.06f, 0.1f },
		{ "BossDeath", 1.f, 0.f, 0.f },
		{ "BossTaunt", 1.f, 0.02f, 0.f },
		{ "ArrowShot", 0.05f, 0.07f, 0.1f },
		{ "HazardStrike", 0.06f, 0.1f, 0.15f },
		{ "Telegraph", 0.12f, 0.03f, 0.1f },
		{ "PlayerHurt", 0.25f, 0.05f, 0.05f },
		{ "Heartbeat", 0.2f, 0.02f, 0.f },
		{ "Gold", 0.06f, 0.07f, 0.15f },
		{ "Equip", 0.25f, 0.04f, 0.1f },
		{ "Potion", 0.4f, 0.03f, 0.f },
		{ "Denied", 0.35f, 0.02f, 0.f },
		{ "Hover", 0.03f, 0.05f, 0.2f },
		{ "WandCast_NailSpray", 0.1f, 0.06f, 0.1f },
		{ "WandCast_CorpseFlies", 0.15f, 0.05f, 0.1f },
		{ "WandCast_BloodStream", 0.3f, 0.05f, 0.f },
		{ "WandCast_ShrillNote", 0.15f, 0.02f, 0.f },
		{ "WandGather_ShrillNote", 0.15f, 0.f, 0.f },
		{ "WandErupt_CrimsonOath", 0.1f, 0.1f, 0.15f },
		{ "WandErupt_GraspingRoots", 0.12f, 0.12f, 0.25f },
		{ "WandErupt_TyrantStride", 0.1f, 0.08f, 0.1f },
		{ "WandEnd_NailSpray", 0.05f, 0.12f, 0.3f },
		{ "WandHit_NailSpray", 0.045f, 0.09f, 0.2f },
		{ "WandHit_CorpseFlies", 0.06f, 0.1f, 0.25f },
		{ "WandHit_BloodStream", 0.1f, 0.12f, 0.25f },
		{ "WandHit_GraspingRoots", 0.12f, 0.1f, 0.2f },
		{ "WandHit_HelpingHand", 0.12f, 0.06f, 0.1f },
		{ "WandWeight", 0.12f, 0.06f, 0.1f },
		{ "WandBlow", 0.09f, 0.07f, 0.1f },
		{ "WandPlace", 0.2f, 0.04f, 0.1f },
		{ "WandApart", 0.4f, 0.f, 0.f },
		{ "Click", 0.03f, 0.04f, 0.1f },
		{ "MenuOpen", 0.1f, 0.f, 0.f },
		{ "MenuClose", 0.1f, 0.f, 0.f },
		// In tune with the music, so their pitch stays.
		{ "LevelUp", 0.5f, 0.f, 0.f },
		{ "MergeCharge", 0.2f, 0.f, 0.f },
		{ "MergeSuccess", 0.2f, 0.f, 0.f },
		{ "TitleStart", 1.f, 0.f, 0.f },
		{ "PickupRare", 0.08f, 0.f, 0.05f },
		{ "PickupEpic", 0.2f, 0.f, 0.f },
		{ "PickupLegendary", 0.2f, 0.f, 0.f },
		{ "WandPickup", 0.15f, 0.f, 0.f },
		{ "WandSlotOpen", 0.5f, 0.f, 0.f },
		{ "StingVictory", 2.f, 0.f, 0.f },
		{ "StingDeath", 2.f, 0.f, 0.f },
	};

	FTuning FindTuning(FName Name)
	{
		static const TMap<FName, FTuning> ByName = []()
		{
			TMap<FName, FTuning> Map;
			for (const FTuning& Tuning : Tunings)
			{
				Map.Add(FName(Tuning.Name), Tuning);
			}
			return Map;
		}();
		const FTuning* Found = ByName.Find(Name);
		return Found ? *Found : FTuning{ "", 0.04f, 0.07f, 0.12f };
	}

	/** Content/Data/Sounds.txt. Written by Tools/Audio/build_sounds.py. */
	struct FSoundList
	{
		/** How many takes each cue has. */
		TMap<FName, int32> Takes;
		/** The shortest time between two of a cue, where the list names one. */
		TMap<FName, float> Intervals;
		TMap<FName, FRPGAudioArea> Areas;
	};

	/** "area <ZoneId> bed=<Cue>:<Level> spot=<Cue> step=<Cue> fire=<Cue> music=<Cue> bossmusic=<Cue>", all but the id optional. */
	FRPGAudioArea ParseArea(const TArray<FString>& Words)
	{
		FRPGAudioArea Area;
		for (int32 Index = 2; Index < Words.Num(); ++Index)
		{
			FString Key;
			FString Value;
			if (!Words[Index].Split(TEXT("="), &Key, &Value))
			{
				continue;
			}
			FString Name;
			FString Level;
			if (Key == TEXT("bed") && Value.Split(TEXT(":"), &Name, &Level))
			{
				Area.Beds.Emplace(FName(*Name), FCString::Atof(*Level));
			}
			else if (Key == TEXT("spot"))
			{
				Area.Spots.Add(FName(*Value));
			}
			else if (Key == TEXT("step"))
			{
				Area.Step = FName(*Value);
			}
			else if (Key == TEXT("fire"))
			{
				Area.Fire = FName(*Value);
			}
			else if (Key == TEXT("music"))
			{
				Area.Music = FName(*Value);
			}
			else if (Key == TEXT("bossmusic"))
			{
				Area.BossMusic = FName(*Value);
			}
		}
		return Area;
	}

	FSoundList LoadSoundList()
	{
		FSoundList List;
		TArray<FString> Lines;
		const FString Path = FPaths::ProjectContentDir() / TEXT("Data") / TEXT("Sounds.txt");
		if (FPaths::FileExists(Path) && FFileHelper::LoadFileToStringArray(Lines, *Path))
		{
			for (const FString& Line : Lines)
			{
				TArray<FString> Words;
				Line.ParseIntoArrayWS(Words);
				if (Words.Num() < 2)
				{
					continue;
				}
				if (Words[0] == TEXT("area"))
				{
					List.Areas.Add(FName(*Words[1]), ParseArea(Words));
					continue;
				}
				List.Takes.Add(FName(*Words[0]), FCString::Atoi(*Words[1]));
				if (Words.Num() > 2)
				{
					List.Intervals.Add(FName(*Words[0]), FCString::Atof(*Words[2]));
				}
			}
		}
		return List;
	}

	float GetMasterVolume()
	{
		return Headroom * FMath::Clamp(CVarMaster.GetValueOnGameThread(), 0.f, 1.f);
	}

	float GetEffectsVolume()
	{
		return GetMasterVolume() * FMath::Clamp(CVarEffects.GetValueOnGameThread(), 0.f, 1.f);
	}

	float GetMusicVolume()
	{
		return GetMasterVolume() * FMath::Clamp(CVarMusic.GetValueOnGameThread(), 0.f, 1.f);
	}

	/** Two loops that cross at half their levels stay equally loud. */
	float EqualPower(float Level)
	{
		return FMath::Sin(FMath::Clamp(Level, 0.f, 1.f) * UE_HALF_PI);
	}
}

// --- Assets ----------------------------------------------------------------------------------------------------------

void URPGAudioMixer::Startup()
{
	const auto LoadWave = [](const FString& Name) -> USoundWave*
	{
		const FString Package = FString(RPGAudioMix::Folder) / Name;
		return FPackageName::DoesPackageExist(Package) ? LoadObject<USoundWave>(nullptr, *FString::Printf(TEXT("%s.%s"), *Package, *Name)) : nullptr;
	};

	// What is asked for when Content/Data/Sounds.txt is missing. With it, the list there is loaded, so new sounds need no code.
	static const ANSICHAR* const Names[] = {
		"MusicTitle", "MusicExplore", "MusicBoss", "StingVictory", "StingDeath",
		"ArcaneBolt", "FireCast", "FireExplosion", "FrostNova", "LightningZap", "VoidOpen", "VoidLoop", "VoidCollapse",
		"ShieldUp", "ShieldHit", "ShieldBreak", "MeteorWhistle", "MeteorImpact", "Blink",
		"HitArcane", "HitFire", "HitFrost", "HitLightning", "HitNature", "HitVoid", "HitPhysical",
		"FleshHit", "BoneCrack", "GoreBurst", "BloodDrip",
		"StepStone", "StepGrass", "StepSnow", "StepMud", "Dash", "PlayerHurt", "Heartbeat",
		"Gold", "PickupCommon", "PickupUncommon", "PickupRare", "PickupEpic", "PickupLegendary", "Potion", "Equip",
		"MenuOpen", "MenuClose", "Hover", "Click", "Denied", "ItemPlace", "MergeCharge", "MergeSuccess", "TitleStart", "LevelUp",
		"KnightStep", "KnightWindup", "KnightSwing", "KnightHurt", "KnightDeath", "ArmorHit",
		"BowDraw", "ArrowShot", "ArrowHit", "ArcherHurt", "ArcherDeath",
		"BossRoar_RedRevenant", "BossRoar_RotTreant", "BossRoar_FrostWarden", "BossRoar_BogMother", "BossRoar_IronRevenant", "BossRoar_AshTyrant", "BossRoar_PrismCore",
		"BossWindup", "BossCharge", "BossVolley", "BossStep", "BossHurt", "BossTaunt", "BossDeath", "BossSlam",
		"HazardStrike", "Telegraph", "EnemyShot", "PortalOpen", "PortalLoop", "FireLoop", "RiverLoop",
		"AmbCourtyard", "AmbWind", "AmbNight", "AmbSwamp", "AmbHell", "AmbMachine",
		"SpotCrow", "SpotWolf", "SpotBell", "SpotChain", "SpotCreak", "SpotWhisper", "SpotOwl", "SpotRumble", "SpotMachine",
		// The voices of the attacks: WandCast_, WandFly_ and so on, with the id of the attack in Content/Data/Spells.json.
		"WandGather_ShrillNote", "WandGather_CrimsonOath", "WandGather_GraspingRoots", "WandGather_TyrantStride",
		"WandCast_NailSpray", "WandCast_BoneReturn", "WandCast_HelpingHand", "WandCast_CorpseFlies", "WandCast_BloodStream",
		"WandCast_ShrillNote", "WandCast_GraspingRoots",
		"WandFly_ArcaneBolt", "WandFly_Fireball", "WandFly_NailSpray", "WandFly_BoneReturn", "WandFly_HelpingHand", "WandFly_CorpseFlies",
		"WandFly_BloodStream", "WandFly_CrimsonOath", "WandFly_GraspingRoots", "WandFly_TyrantStride",
		"WandErupt_CrimsonOath", "WandErupt_GraspingRoots", "WandErupt_TyrantStride",
		"WandEnd_NailSpray", "WandEnd_BoneReturn", "WandEnd_HelpingHand", "WandEnd_BloodStream", "WandEnd_GraspingRoots",
		"WandHit_NailSpray", "WandHit_BoneReturn", "WandHit_HelpingHand", "WandHit_CorpseFlies", "WandHit_BloodStream",
		"WandHit_ShrillNote", "WandHit_CrimsonOath", "WandHit_GraspingRoots",
		"WandWeight", "WandBlow", "WandPickup", "WandPlace", "WandApart", "WandSlotOpen",
	};
	// Without this list a cue that has fewer takes than before would still play the old ones, for as long as their assets exist.
	RPGAudioMix::FSoundList List = RPGAudioMix::LoadSoundList();
	Areas = MoveTemp(List.Areas);
	TArray<FName> Wanted;
	List.Takes.GenerateKeyArray(Wanted);
	if (Wanted.IsEmpty())
	{
		for (const ANSICHAR* Name : Names)
		{
			Wanted.Add(FName(Name));
		}
	}
	for (const FName Name : Wanted)
	{
		const int32* Known = List.Takes.Find(Name);
		const int32 Takes = Known ? FMath::Min(*Known, RPGAudioMix::MaxVariations) : RPGAudioMix::MaxVariations;
		FRPGAudioCue Set;
		if (const float* Interval = List.Intervals.Find(Name))
		{
			Set.Interval = *Interval;
		}
		const FString Base = FString(TEXT("SW_")) + Name.ToString();
		USoundWave* Single = Known && Takes > 1 ? nullptr : LoadWave(Base);
		if (Single)
		{
			Set.Waves.Add(Single);
		}
		else
		{
			for (int32 Index = 1; Index <= Takes; ++Index)
			{
				USoundWave* Wave = LoadWave(FString::Printf(TEXT("%s_%02d"), *Base, Index));
				if (!Wave)
				{
					break;
				}
				Set.Waves.Add(Wave);
			}
		}
		if (Set.Waves.Num() > 0)
		{
			Cues.Add(Name, MoveTemp(Set));
		}
	}

	if (Cues.IsEmpty())
	{
		UE_LOG(LogRPG, Display, TEXT("No sounds in %s, the game stays silent. See Tools/Audio."), RPGAudioMix::Folder);
	}
	else
	{
		UE_LOG(LogRPG, Log, TEXT("Loaded %d sound cues"), Cues.Num());
	}
}

void URPGAudioMixer::Shutdown()
{
	for (TPair<FName, FRPGAudioLoop>& Pair : Loops)
	{
		StopLoop(Pair.Value);
	}
	Loops.Reset();
	for (const FVoice& Voice : Voices)
	{
		if (UAudioComponent* Component = Voice.Component.Get())
		{
			Component->Stop();
		}
	}
	Voices.Reset();
	Cues.Reset();
}

double URPGAudioMixer::GetNow() const
{
	const UWorld* World = GetWorld();
	return World ? World->GetRealTimeSeconds() : 0.0;
}

USoundWave* URPGAudioMixer::PickWave(FRPGAudioCue& Set) const
{
	const int32 Count = Set.Waves.Num();
	if (Count == 0)
	{
		return nullptr;
	}
	// Never the same variation twice in a row.
	int32 Index = FMath::RandHelper(Count);
	if (Count > 1 && Index == Set.LastWave)
	{
		Index = (Index + 1 + FMath::RandHelper(Count - 1)) % Count;
	}
	Set.LastWave = Index;
	return Set.Waves[Index];
}

int32 URPGAudioMixer::CountFreshVoices(double Now) const
{
	int32 Count = 0;
	for (const FVoice& Voice : Voices)
	{
		Count += Now - Voice.StartTime < RPGAudioMix::CrowdSeconds ? 1 : 0;
	}
	return Count;
}

// --- Single sounds ---------------------------------------------------------------------------------------------------

UAudioComponent* URPGAudioMixer::Play(FName Name, const FVector& Location, float Volume, float Pitch)
{
	FRPGAudioCue* Set = Cues.Find(Name);
	UWorld* World = GetWorld();
	const double Now = GetNow();
	USoundWave* Wave = Set && World && Now >= Set->ReadyTime ? PickWave(*Set) : nullptr;
	if (!Wave || (bMuteWorld && Wave->AttenuationSettings))
	{
		return nullptr;
	}
	// The stings of victory and death follow the volume of the music.
	const bool bSting = Wave->SoundClassObject && Wave->SoundClassObject->GetFName() == FName(TEXT("SC_Music"));
	const float Bus = bSting ? RPGAudioMix::GetMusicVolume() * 1.3f : RPGAudioMix::GetEffectsVolume();
	if (Bus * Volume <= 0.001f)
	{
		return nullptr;
	}
	if (Voices.Num() >= RPGAudioMix::MaxVoices && Wave->Priority < RPGAudioMix::ImportantPriority)
	{
		return nullptr;
	}

	const RPGAudioMix::FTuning Tuning = RPGAudioMix::FindTuning(Name);
	Set->ReadyTime = Now + (Set->Interval >= 0.f ? Set->Interval : Tuning.Interval);
	const float FinalPitch = Pitch * (1.f + FMath::FRandRange(-Tuning.PitchSpread, Tuning.PitchSpread));
	const float Crowd = Wave->Priority < RPGAudioMix::SoloPriority ? static_cast<float>(CountFreshVoices(Now)) : 0.f;
	const float Room = FMath::InvSqrt(1.f + RPGAudioMix::CrowdDamping * Crowd);
	const float FinalVolume = Bus * Room * Volume * (1.f - FMath::FRandRange(0.f, Tuning.VolumeSpread));

	UAudioComponent* Component = Wave->AttenuationSettings
		? UGameplayStatics::SpawnSoundAtLocation(World, Wave, Location, FRotator::ZeroRotator, FinalVolume, FinalPitch)
		: UGameplayStatics::SpawnSound2D(World, Wave, FinalVolume, FinalPitch);
	if (Component)
	{
		FVoice& Voice = Voices.AddDefaulted_GetRef();
		Voice.Component = Component;
		Voice.StartTime = Now;
		Voice.Pitch = FinalPitch;
	}
	return Component;
}

// --- Loops -----------------------------------------------------------------------------------------------------------

FRPGAudioLoop* URPGAudioMixer::FindOrStartLoop(FName Key, FName Name, const FVector* Location)
{
	if (FRPGAudioLoop* Existing = Loops.Find(Key))
	{
		return Existing;
	}
	FRPGAudioCue* Set = Cues.Find(Name);
	USoundWave* Wave = Set ? PickWave(*Set) : nullptr;
	UWorld* World = GetWorld();
	if (!Wave || !World)
	{
		return nullptr;
	}

	// Never quite zero, because the engine may drop sounds that start in silence.
	constexpr float Whisper = 0.0005f;
	UAudioComponent* Component = nullptr;
	if (Location)
	{
		Component = UGameplayStatics::SpawnSoundAtLocation(World, Wave, *Location, FRotator::ZeroRotator, Whisper, 1.f, 0.f, nullptr, nullptr, false);
	}
	else if ((Component = UGameplayStatics::CreateSound2D(World, Wave, Whisper, 1.f, 0.f, nullptr, false, false)) != nullptr)
	{
		// The filter has to be there from the start. Later only its frequency changes.
		Component->bEnableLowPassFilter = true;
		Component->LowPassFilterFrequency = AppliedCutoff;
		Component->Play();
	}
	if (!Component)
	{
		return nullptr;
	}

	FRPGAudioLoop& Loop = Loops.Add(Key);
	Loop.Component = Component;
	Loop.Cue = Name;
	return &Loop;
}

void URPGAudioMixer::Hold(FName Name, float Target, float FadeSeconds, bool bMusic, bool bKeepRunning, float Gain)
{
	if (Target <= 0.f && !bKeepRunning && !Loops.Contains(Name))
	{
		return;
	}
	if (FRPGAudioLoop* Loop = FindOrStartLoop(Name, Name, nullptr))
	{
		Loop->Target = Target;
		Loop->FadeSeconds = FadeSeconds;
		Loop->bMusic = bMusic;
		Loop->bKeepRunning = bKeepRunning;
		Loop->Gain = Gain;
	}
}

void URPGAudioMixer::HoldAt(FName Key, FName Name, const FVector& Location, float Target, bool bGlide, float FadeSeconds, float Pitch)
{
	if (Target <= 0.f && !Loops.Contains(Key))
	{
		return;
	}
	// The fires of one area may sound unlike those of the last, and so may one boss after another.
	FRPGAudioLoop* Old = Loops.Find(Key);
	if (Old && Target > 0.f && Old->Cue != Name)
	{
		StopLoop(*Old);
		Loops.Remove(Key);
	}
	FRPGAudioLoop* Loop = FindOrStartLoop(Key, Name, &Location);
	if (!Loop || !Loop->Component)
	{
		return;
	}

	Loop->FadeSeconds = FadeSeconds;
	Loop->Target = Target;
	if (Target <= 0.f)
	{
		return;
	}
	Loop->Pitch = Pitch;
	if (bGlide || Loop->Level < 0.02f || FVector::DistSquared(Loop->Component->GetComponentLocation(), Location) < FMath::Square(RPGAudioMix::JumpDistance))
	{
		Loop->Component->SetWorldLocation(Location);
	}
	else
	{
		Loop->Target = 0.f;
	}
}

void URPGAudioMixer::StopLoop(FRPGAudioLoop& Loop)
{
	if (IsValid(Loop.Component))
	{
		Loop.Component->Stop();
		Loop.Component->DestroyComponent();
	}
	Loop.Component = nullptr;
}

// --- Every frame -----------------------------------------------------------------------------------------------------

void URPGAudioMixer::Duck(float Level, float Seconds)
{
	const double Now = GetNow();
	// A deeper duck wins over a shallow one that is still running.
	DuckTarget = Now < DuckUntil ? FMath::Min(DuckTarget, Level) : Level;
	DuckUntil = FMath::Max(DuckUntil, Now + Seconds);
}

void URPGAudioMixer::Update(float RealDelta, float TimeDilation, float LowHealth)
{
	const double Now = GetNow();

	const float Busy = FMath::GetMappedRangeValueClamped(FVector2f(RPGAudioMix::BusyVoices, static_cast<float>(RPGAudioMix::MaxVoices)),
		FVector2f(1.f, RPGAudioMix::BusyMusic), static_cast<float>(Voices.Num()));
	const float WantedDuck = Now < DuckUntil ? FMath::Min(DuckTarget, Busy) : Busy;
	DuckLevel = FMath::FInterpTo(DuckLevel, WantedDuck, RealDelta, WantedDuck < DuckLevel ? 9.f : 1.3f);

	// Short stops only dip, long ones pull everything under water.
	if (TimeDilation < 0.5f)
	{
		HitStopTime += RealDelta;
		Slowdown = FMath::Max(Slowdown, FMath::Clamp(0.3f + HitStopTime / 0.2f, 0.f, 1.f));
	}
	else
	{
		HitStopTime = 0.f;
		Slowdown = FMath::Max(0.f, Slowdown - RealDelta / 0.14f);
	}

	Cutoff = RPGAudioMix::OpenCutoff
		* FMath::Pow(RPGAudioMix::HitStopCutoff / RPGAudioMix::OpenCutoff, Slowdown)
		* FMath::Pow(RPGAudioMix::LowHealthCutoff / RPGAudioMix::OpenCutoff, FMath::Clamp(LowHealth, 0.f, 1.f));
	Cutoff = FMath::Max(Cutoff, 300.f);

	UpdateVoices(Now);
	UpdateLoops(RealDelta);
}

void URPGAudioMixer::UpdateVoices(double Now)
{
	Voices.RemoveAllSwap([](const FVoice& Voice)
	{
		const UAudioComponent* Component = Voice.Component.Get();
		return !Component || !Component->IsPlaying();
	});

	for (FVoice& Voice : Voices)
	{
		const bool bSlow = Slowdown > 0.f && (Voice.bSlowed || (HitStopTime > 0.f && Now - Voice.StartTime > RPGAudioMix::FreshVoiceSeconds));
		if (bSlow || Voice.bSlowed)
		{
			Voice.bSlowed = bSlow;
			Voice.Component->SetPitchMultiplier(Voice.Pitch * FMath::Lerp(1.f, RPGAudioMix::SlowPitch, bSlow ? Slowdown : 0.f));
		}
	}
}

void URPGAudioMixer::UpdateLoops(float RealDelta)
{
	const bool bNewCutoff = FMath::Abs(Cutoff - AppliedCutoff) > AppliedCutoff * 0.02f;
	if (bNewCutoff)
	{
		AppliedCutoff = Cutoff;
	}
	const float MusicBus = RPGAudioMix::GetMusicVolume() * DuckLevel;
	const float EffectsBus = RPGAudioMix::GetEffectsVolume();

	for (auto It = Loops.CreateIterator(); It; ++It)
	{
		FRPGAudioLoop& Loop = It.Value();
		Loop.Level = FMath::FInterpConstantTo(Loop.Level, Loop.Target, RealDelta, 1.f / FMath::Max(0.05f, Loop.FadeSeconds));
		const bool bFinished = Loop.Level <= 0.f && Loop.Target <= 0.f && !Loop.bKeepRunning;
		if (bFinished || !IsValid(Loop.Component))
		{
			StopLoop(Loop);
			It.RemoveCurrent();
			continue;
		}

		const float Volume = RPGAudioMix::EqualPower(Loop.Level) * Loop.Gain * (Loop.bMusic ? MusicBus : EffectsBus) * FMath::Lerp(1.f, 0.6f, Slowdown);
		Loop.Component->SetVolumeMultiplier(FMath::Max(Volume, 0.0005f));
		if (bNewCutoff)
		{
			// Loops in the world have no filter and ignore this.
			Loop.Component->SetLowPassFilterFrequency(AppliedCutoff);
		}
		if (FMath::Abs(Loop.Pitch - Loop.AppliedPitch) > 0.004f)
		{
			Loop.AppliedPitch = Loop.Pitch;
			Loop.Component->SetPitchMultiplier(Loop.Pitch);
		}
	}
}
