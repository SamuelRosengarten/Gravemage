#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "GameFramework/Actor.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGForgeComponent.generated.h"

class ARPGMageCharacter;
class URPGEnemyRopeComponent;
class URPGInventoryComponent;
class URPGVisualComponent;
struct FRPGEnemyKilledEvent;
struct FRPGItemRow;
struct FRPGTrophyRow;

/** The trap that a dash leaves behind. Lies under the ground until it is needed, so that nothing is loaded in a fight. */
UCLASS(NotBlueprintable)
class RPG_API ARPGDashTrap : public AActor
{
	GENERATED_BODY()

public:
	ARPGDashTrap();

	void LoadModel();
	void Open(const FVector& Ground, const FRPGSpellCast& InBlow);
	bool IsWaiting() const { return Step != EStep::Away; }
	/** The oldest one is used first. */
	float GetAge() const { return Age; }

	virtual void Tick(float DeltaSeconds) override;

private:
	enum class EStep : uint8 { Away, Open, Shut };
	void PutAway();

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<USceneComponent> Root;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Body;

	FRPGSpellCast Blow;
	EStep Step = EStep::Away;
	float Age = 0.f;
};

/**
 * What the pieces, the heart and the grip of the weapon in the hand do when a blow lands, how two blows answer each other, and how the
 * player comes by parts. Rules in docs/FORGE.md, numbers at the top of the .cpp. It only listens: a blow is damage that the weapon has
 * done, so it works for every class. It also knows whether there is a fight. Named in Config/DefaultGame.ini and added to the player.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGForgeComponent : public UActorComponent, public IRPGFightSense
{
	GENERATED_BODY()

public:
	URPGForgeComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	virtual bool IsInFight() const override { return bFight; }
	/** For scripts, which do not wait until it is quiet. */
	void EndFight();

	// The bond of the weapon in the hand, through RPGForge

	FName GetOwnAttack(const FRPGItemRow& Weapon) const;
	bool IsGraftAwake(const FRPGItemRow& Weapon) const;
	void NoteOwnAttack(const FRPGItemRow& Weapon);
	/** How is ThirdBlow, Dodge or Kill. Nothing happens when the weapon has another graft or none, or when it still rests. */
	void WakeGraft(FName How);

private:
	/** Two enemies on one rope or thread. */
	struct FTie
	{
		TWeakObjectPtr<AActor> First;
		TWeakObjectPtr<AActor> Second;
		TWeakObjectPtr<URPGEnemyRopeComponent> Rope;
		float Left = 0.f;
	};

	/** Something that happens a moment later. */
	struct FLater
	{
		float Left = 0.f;
		TFunction<void()> Action;
	};

	/** A puddle or a cloud that a blow has left. */
	struct FZone
	{
		FName Nature;
		FVector Ground = FVector::ZeroVector;
		float Radius = 0.f;
		float Left = 0.f;
		float NextTick = 0.f;
		FRPGSpellCast Harm;
	};

	/** One swing hits many, and all of it is one blow. */
	struct FBlow
	{
		double Since = -1000.0;
		/** In the chain, from 1. 0 is the weapon's own attack. */
		int32 Index = 0;
		int32 Hits = 0;
		/** Extra harm for everyone, as a share. Set by the first hit. */
		float Bonus = 0.f;
		TArray<TWeakObjectPtr<AActor>> Victims;
		bool bFirstAfterKill = false;
	};

	/** What an answer needs to know. */
	struct FHit
	{
		AActor& Victim;
		const FRPGDamageInfo& Info;
		float Applied;
		/** How good the piece is: its rank, and almost twice that at the end of an obsession. */
		float Power;
		FVector Me;
		FVector There;
		/** Under the victim. */
		FVector Ground;
		FVector Way;
		/** The first one that this blow has hit. */
		bool bFirst;
	};

	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void CollectParts(FName EnemyId, bool bAgain);
	void HandleChestOpened(FName LootTableId, const FVector& Location);

	void AnswerGrip(const FRPGTrophyRow& Grip, const FHit& Hit);
	void AnswerHeart(const FRPGTrophyRow& Heart, const FHit& Hit);
	/** Two hearts in one: Burst, Wound, Hold, Jump, Pull, Echo, Pool, Ward, Cower or Drink, at every so many blows. */
	void AnswerMixed(const FRPGTrophyRow& Heart, const FHit& Hit);
	/** The same for those that wait until somebody dies. */
	void AnswerMixedKill(const FRPGTrophyRow& Heart, const FRPGEnemyKilledEvent& Event);
	void PullTogether(const FVector& Middle, float Reach, const AActor* Ignored);
	/** Heals by a share of all life, as far as the rules allow: no more than 2% of it in a second. */
	void Drink(float Share);
	/** What a curse takes. It never kills. */
	void Bleed(float Share);
	void HandleCue(FName Cue);
	void AnswerPiece(const FRPGTrophyRow& Piece, const FHit& Hit);
	void AnswerKill(const FRPGTrophyRow& Piece, const FRPGEnemyKilledEvent& Event, float Power);
	void React(FName Reaction, const FHit& Hit);
	/** The first time it is written into the book. */
	void Learn(FName Reaction);

	void AddZone(const FRPGTrophyRow& Piece, const FVector& Ground, float Radius, float Seconds, float Damage);
	void TickZones(float DeltaTime);
	FZone* FindZone(FName Nature, const FVector& Near, double Reach);
	void AddWard(float Share);
	void LayTrap(const FRPGTrophyRow& Piece, float Damage);
	void TickTies(float DeltaTime);
	/** Ends an older one of the same kind. */
	void Tie(AActor& First, AActor& Second, const FLinearColor& Color, bool bThread, float Seconds);
	void DropTies();
	void LookForFight();

	/** A blow of Damage in the look of the part. Damage has the strength of the player in it already. */
	FRPGSpellCast MakeBlow(ERPGElement Element, const FLinearColor& Color, float Damage, float Knockback = 0.f) const;
	FRPGSpellCast MakeBlow(const FRPGTrophyRow& Part, float Damage, float Knockback = 0.f) const;
	void After(float Seconds, TFunction<void()>&& Action);

	/** The ground under somebody. */
	FVector GetGround(const AActor& Body) const;

	ARPGMageCharacter* GetPlayer() const;
	URPGInventoryComponent* GetInventory() const;
	const FRPGItemRow* GetWeapon() const;
	float GetPower(FName Part) const;
	double Now() const;

	UPROPERTY(Transient) TArray<TObjectPtr<ARPGDashTrap>> Traps;
	UPROPERTY(Transient) TArray<TObjectPtr<URPGEnemyRopeComponent>> Ropes;

	/** Where the bond is. Begins anew with another weapon. */
	struct FBondState
	{
		FName Weapon;
		/** Which attack of a chain is next. */
		int32 Turn = 0;
		double TurnUntil = -1000.0;
		double AwakeUntil = -1000.0;
		double RestUntil = -1000.0;
	};
	FBondState Bond;
	/** Blows that landed, for what a mixed heart does now and then. */
	int32 HeartBlows = 0;
	/** What may still be healed now, as a share of all life, and when that was counted. */
	float Thirst = 0.f;
	double DrankAt = 0.0;

	TArray<FTie> Ties;
	TArray<FLater> Later;
	TArray<FZone> Zones;
	FBlow Blow;
	FBlow Before;
	/** Of the last enemies that were hit by a blow that ties. */
	TArray<TWeakObjectPtr<AActor>> Struck;
	double WardUntil = -1.0;
	double LastBlood = -1000.0;
	double NextLook = 0.0;
	bool bFight = false;
	bool bKilled = false;
	/** Bosses that fell before there were parts have left theirs as well. */
	bool bLookedBack = false;
	/** Its own blows do not set it off again. */
	bool bAnswering = false;
	FDelegateHandle DamageHandle;
	FDelegateHandle KillHandle;
	FDelegateHandle ChestHandle;
	FDelegateHandle CueHandle;
};
