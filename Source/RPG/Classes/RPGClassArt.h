#pragma once

#include "Core/RPGDataRows.h"
#include "Core/RPGInterfaces.h"
#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "RPGClassArt.generated.h"

class ARPGMageCharacter;
class URPGClassArtComponent;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/** What a bot sees when it asks an art whether this is a good moment. Distances from body to body in cm, times in seconds. */
struct FRPGArtMoment
{
	const AActor* Prey = nullptr;
	float Distance = 10000.f;
	bool bBoss = false;
	/** Prey is on its knees. */
	bool bBroken = false;
	/** Until a blow falls that would hit the player. Large when none is on its way, or when the bot has not seen it. */
	float BlowFalls = 1000.f;
	/** Enemies within 400 cm. */
	int32 Near = 0;
};

/**
 * What only one class can do: one key (ERPGAction::Art), something that it gathers in the fight, and three paths that change it. Each class
 * has a subclass of this in a file of its own, called URPGArt<ClassId>, and URPGClassArtComponent finds it by that name. Numbers and texts
 * are rows of Content/Data/ClassArts.json. An art never touches input, saves or the HUD itself.
 */
UCLASS(Abstract, Transient)
class RPG_API URPGClassArt : public UObject
{
	GENERATED_BODY()

public:
	/** Once, when the class is there. Path may be None, and BeginPath follows when it is chosen or read from the save. */
	virtual void Begin() {}
	virtual void End() {}
	/** Also with None, when the path is gone. */
	virtual void BeginPath(FName PathId) {}
	virtual void Tick(float DeltaTime) {}

	/** The key goes down. True when something happened, which costs Row.Cost and starts Row.Cooldown. */
	virtual bool Press() { return false; }
	/** And up again, after that many seconds. */
	virtual void Release(float Held) {}
	/** The next press goes on with what is running: it needs no cooldown, and it costs nothing and starts none. */
	virtual bool GoesOn() const { return false; }
	/** False: the key also works in the middle of a blow or a roll. Otherwise it is remembered for a moment, like that of a blow. */
	virtual bool WaitsForHands() const { return true; }

	// What the player does and suffers
	virtual void OnBlow(AActor& Victim, const FRPGDamageInfo& Info, float Applied) {}
	virtual void OnKill(const FRPGEnemyKilledEvent& Event) {}
	virtual void OnHurt(const FRPGDamageInfo& Info, float Applied) {}
	/** Before it hurts. Amount may be lowered, to 0 for a parry. */
	virtual void OnFilterHurt(const FRPGDamageInfo& Info, float& Amount) {}
	virtual void OnRoll() {}
	/** At a watchfire, and after death. */
	virtual void OnRest() {}

	/** For the HUD: what has been gathered. The component fills in names, cost and cooldown. */
	virtual void Describe(FRPGArtView& View) const {}
	/** For bots: how long the key should be held if it is pressed now, or less than 0 for not now. */
	virtual float GetBotHold(const FRPGArtMoment& Moment) const;
	/** The same for arts that need to know no more than who is in front of the bot. GetBotHold asks it unless it is overridden. */
	virtual float WantsKey(const AActor& Prey) const { return -1.f; }

	ARPGMageCharacter* GetPlayer() const;
	URPGClassArtComponent* GetHost() const;
	const FRPGArtRow& GetRow() const { return Row; }
	FName GetPath() const { return Path; }
	/** Of the path first, then of the art, then Otherwise. What the tree gives is added to any of them. */
	float Number(const TCHAR* Name, float Otherwise) const;
	/** For numbers that are 0 or 1. */
	bool Has(const TCHAR* Name) const { return Number(Name, 0.f) > 0.5f; }
	/** In seconds. That of the path when it has one, and the tree may change either with "Cooldown". */
	float GetCooldown() const;

	/** Set by the component. */
	FRPGArtRow Row;
	FRPGArtRow PathRow;
	FName Path;
};
