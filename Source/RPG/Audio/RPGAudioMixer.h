#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "RPGAudioMixer.generated.h"

class UAudioComponent;
class USoundWave;

/** All variations of one sound: /Game/Audio/SW_<Cue>, or SW_<Cue>_01 and up. */
USTRUCT()
struct FRPGAudioCue
{
	GENERATED_BODY()

	UPROPERTY() TArray<TObjectPtr<USoundWave>> Waves;

	int32 LastWave = INDEX_NONE;
	/** Real time before which it may not play again, so that ten hits in one frame are one sound. */
	double ReadyTime = 0.0;
	/** Shortest time between two of them as Content/Data/Sounds.txt says it, or negative when the mixer's own table decides. */
	float Interval = -1.f;
};

/** What an area sounds like. It comes from the AREAS table of Tools/Audio/sound_table.py, through Content/Data/Sounds.txt. */
struct FRPGAudioArea
{
	/** Loops of the background and their levels. */
	TArray<TPair<FName, float>> Beds;
	/** Single sounds from far away, now and then. */
	TArray<FName> Spots;
	/** The player's steps. */
	FName Step;
	/** What the flames of the area sound like. */
	FName Fire;
	FName Music;
	FName BossMusic;
};

/** A sound that plays until it is no longer held. */
USTRUCT()
struct FRPGAudioLoop
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<UAudioComponent> Component;

	float Level = 0.f;
	float Target = 0.f;
	float Gain = 1.f;
	float FadeSeconds = 1.f;
	float Pitch = 1.f;
	float AppliedPitch = 1.f;
	/** Runs on while silent, so that two pieces of music stay in step. */
	bool bKeepRunning = false;
	bool bMusic = false;
	/** The cue it plays. A key that is asked to play another one starts over. */
	FName Cue;
};

/** Cue names are written like this everywhere, so that Tools/Audio/check_sounds.py finds and checks them. */
inline FName Cue(const ANSICHAR* Name)
{
	return FName(Name);
}

/** For families of cues, such as Pickup + Rare. */
inline FName JoinCue(const ANSICHAR* Family, const FString& Member)
{
	return FName(*(FString(Family) + Member));
}

/**
 * Plays sounds and holds loops. The only place that touches audio components, and the only one that sets their volume.
 * Everything here runs on real time, because the world nearly stops during hit-stop.
 */
UCLASS(Transient)
class RPG_API URPGAudioMixer : public UObject
{
	GENERATED_BODY()

public:
	/** Loads every cue now, so that nothing hitches during a fight. */
	void Startup();
	void Shutdown();

	bool HasCue(FName Name) const { return Cues.Contains(Name); }

	/** Null for a zone without sounds of its own. */
	const FRPGAudioArea* FindArea(FName ZoneId) const { return Areas.Find(ZoneId); }
	const TMap<FName, FRPGAudioArea>& GetAreas() const { return Areas; }

	/** Sounds that have an attenuation play at Location, the others play flat. Returns null if nothing was played. */
	UAudioComponent* Play(FName Name, const FVector& Location, float Volume = 1.f, float Pitch = 1.f);

	/** Keeps a flat loop at a level from 0 to 1. Call it again whenever the level should change. */
	void Hold(FName Name, float Target, float FadeSeconds, bool bMusic, bool bKeepRunning = false, float Gain = 1.f);

	/**
	 * The same for a loop in the world. Key tells apart loops of the same cue.
	 * When the place jumps it fades out, moves and fades in again. bGlide moves it at once.
	 */
	void HoldAt(FName Key, FName Name, const FVector& Location, float Target, bool bGlide, float FadeSeconds = 0.5f, float Pitch = 1.f);

	/** Lowers the music to Level for a while. */
	void Duck(float Level, float Seconds);

	/** TimeDilation is the world's. LowHealth goes from 0 to 1 and muffles music and ambience. */
	void Update(float RealDelta, float TimeDilation, float LowHealth);

	/** While set, sounds in the world stay silent. For the title screen. */
	bool bMuteWorld = false;

private:
	struct FVoice
	{
		TWeakObjectPtr<UAudioComponent> Component;
		double StartTime = 0.0;
		float Pitch = 1.f;
		bool bSlowed = false;
	};

	double GetNow() const;
	USoundWave* PickWave(FRPGAudioCue& Set) const;
	/** How many sounds began in the last moment. */
	int32 CountFreshVoices(double Now) const;
	FRPGAudioLoop* FindOrStartLoop(FName Key, FName Name, const FVector* Location);
	void StopLoop(FRPGAudioLoop& Loop);
	void UpdateVoices(double Now);
	void UpdateLoops(float RealDelta);

	UPROPERTY(Transient) TMap<FName, FRPGAudioCue> Cues;
	UPROPERTY(Transient) TMap<FName, FRPGAudioLoop> Loops;

	TMap<FName, FRPGAudioArea> Areas;
	TArray<FVoice> Voices;
	double DuckUntil = 0.0;
	float DuckTarget = 1.f;
	float DuckLevel = 1.f;
	/** 0 at normal speed, 1 deep inside a long hit-stop. */
	float Slowdown = 0.f;
	float HitStopTime = 0.f;
	float Cutoff = 20000.f;
	float AppliedCutoff = 20000.f;
};
