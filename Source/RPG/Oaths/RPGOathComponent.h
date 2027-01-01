#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGInterfaces.h"
#include "Magic/RPGSpellCombat.h"
#include "RPGOathComponent.generated.h"

class ARPGEnemyCharacter;
class ARPGMageCharacter;
class ARPGOathBlade;
class URPGHealthComponent;
class URPGInventoryComponent;
class USceneComponent;
struct FRPGEnemyKilledEvent;

/**
 * The oath of the sworn weapon, which is the one on the first key: watches the fight, counts fervour, notices when the oath is broken,
 * and changes the blows. Honours and shames that change a blow belong to the weapon that strikes, those that change the body to the
 * sworn one. Rules in docs/OATHS.md, numbers at the top of the .cpp.
 *
 * Every rule warns first. What is broken by pressing a key, a potion or another weapon, has to be pressed a second time.
 * Named in Config/DefaultGame.ini and added to the player at runtime. Classes without oaths only have their fights watched.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGOathComponent : public UActorComponent, public IRPGOathSource
{
	GENERATED_BODY()

public:
	URPGOathComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	// IRPGOathSource
	virtual FRPGOathView GetOath() const override;
	virtual bool IsInFight() const override { return bFight; }

	// Asked by the wand belt

	/** False when the oath wants to be asked twice. bPressed is a fresh press, not a held key. */
	bool AllowAttack(FName WeaponId, bool bPressed);
	/** Changes an attack before it is released. */
	void ShapeBlow(FRPGSpellCast& Spell);
	/** Releases what comes on top of it. Right after ShapeBlow and the release. */
	void FollowBlow(const FRPGSpellCast& Spell);

	// Asked by the inventory

	/** The same question for a health potion. */
	bool AllowPotion();
	/** Of potions and stolen life. */
	float GetHealingScale() const;

	/** The strongest enemy of the fight, or null. Marked for the player while the oath or an honour needs it. */
	const ARPGEnemyCharacter* GetStrongest() const { return Strongest.Get(); }
	/** Whether a dash in this direction leads away from an enemy within Range, and not towards another one. */
	bool IsRetreat(const FVector& Direction, double Range) const;
	/** Colours of everything that an oath adds. */
	static FRPGFXLook MakeLook(const FRPGOathRow& Oath);

	// For test scripts
	/** Begins a fight if there is none, and goes to a step of fervour. */
	void ForceFervour(int32 Step);
	/** Ends the fight now, with or without counting it. */
	void EndFight(bool bCount);
	void BreakOath();

private:
	/** What is known about each weapon that has struck. */
	struct FBlade
	{
		int32 Blows = 0;
		/** Blows without a pause. */
		int32 Streak = 0;
		double LastBlow = -1000.0;
		/** When the next blow would come after a pause. */
		double PauseAt = -1000.0;
	};

	/** Decided by ShapeBlow, done by FollowBlow. */
	struct FBlow
	{
		bool bSworn = false;
		bool bSecond = false;
		bool bTwice = false;
		bool bHunts = false;
		bool bGhost = false;
		bool bRing = false;
		bool bGround = false;
		bool bFallingBlade = false;
		bool bAcross = false;
		bool bGhostBlades = false;
		bool bAncestor = false;
	};

	enum class EEcho : uint8
	{
		/** The same attack again. */
		Same,
		/** A shock wave around the player. */
		Ring,
		/** The ground breaks in front of the player. */
		Ground,
		/** One cut through everyone. */
		Across,
		/** Any attack, at an enemy. */
		Loose
	};

	/** A blow that is still to come. */
	struct FEcho
	{
		FRPGSpellCast Spell;
		EEcho Kind = EEcho::Same;
		float Delay = 0.f;
		float Power = 1.f;
		TWeakObjectPtr<AActor> Target;
		/** Drawn with the ghost of a weapon that looks like this. */
		FName GhostLook;
		FLinearColor GhostColor = FLinearColor::White;
	};

	// The fight
	void WatchFight(float DeltaTime);
	void LookAround();
	void BeginFight();
	/** Damage was dealt or taken. */
	void Touch();
	void WatchRule(float DeltaTime);
	void WatchDash();
	void HandleDash(const FVector& Direction);
	/** Asks before a key breaks the oath. True when it was asked already and the key was pressed again. */
	bool Confirm(const FRPGOathRow& Oath, bool bPressed);
	/** 0 to 1. */
	float GetDanger(const FRPGOathRow& Oath) const;
	bool IsWarning(const FRPGOathRow& Oath) const;
	void AddFervour(float Amount);
	void ShowStep(const FRPGOathRow& Oath, int32 Step) const;
	int32 GetStep() const;
	/** In a fight, with an oath that still holds. */
	bool IsKeeping() const;
	void SetStrongest(ARPGEnemyCharacter* Enemy);
	void UpdateMark();
	void ClearMark();

	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	/** Before the player is hurt. */
	void HandleFilter(const FRPGDamageInfo& Info, float& Amount);
	/** Before the strongest enemy is hurt. */
	void HandleStrongestFilter(const FRPGDamageInfo& Info, float& Amount);
	void HandleDeath(const FRPGDamageInfo& Info);

	// Blows
	FEcho& AddEcho(const FRPGSpellCast& Spell, EEcho Kind, float Delay, float Power);
	void TickEchoes(float DeltaTime);
	void Strike(const FEcho& Echo);
	/** An attack of the weapon without what it carries, for everything that comes on top. */
	FRPGSpellCast Strip(const FRPGSpellCast& Spell) const;
	/** One blow of Damage in the look of an oath, in the name of the weapon. */
	FRPGSpellCast MakeBlow(const FRPGOathRow& Oath, FName WeaponId, float Damage, float Knockback) const;
	/** What one blow of this attack is worth, whatever its shape, before the player's own power. */
	static float GetWeight(const FRPGSpellRow& Row);
	float GetSwornWeight() const;
	void KeepGhostBlades(const FRPGSpellCast& Spell, float Seconds);

	ARPGMageCharacter* GetPlayer() const;
	URPGInventoryComponent* GetInventory() const;
	/** The sworn weapon, if its family has oaths. */
	const FRPGItemRow* GetSworn() const;
	const FRPGOathRow* GetSwornOath() const;
	/** The first oath with this rule. Honours are named by oath and work by rule. */
	const FRPGOathRow* FindOath(ERPGOathRule Rule) const;
	bool HasRule(const TArray<FName>& Oaths, ERPGOathRule Rule) const;
	bool HasHonour(const FRPGItemRow* Weapon, ERPGOathRule Rule) const;
	bool HasShame(const FRPGItemRow* Weapon, ERPGOathRule Rule) const;
	bool HasRedeemed(const FRPGItemRow* Weapon, ERPGOathRule Rule) const;
	double Now() const;
	void Notify(const FString& Message) const;

	// The fight that is going on
	bool bFight = false;
	bool bBroken = false;
	FName FightWeapon;
	/** The last damage dealt or taken. */
	double LastBlood = 0.0;
	float Fervour = 0.f;
	/** The same, but the breaking of the oath does not take it away. Decides whether the fight counts. */
	float Deeds = 0.f;
	int32 Wounds = 0;
	/** Seconds that a rule with a clock has been running. */
	float Clock = 0.f;
	/** The player walks away from an enemy, and a dash would break the oath. */
	bool bTurnsAway = false;
	/** Someone is close enough for that. */
	bool bFaces = false;
	double AskedUntil = -1000.0;
	bool bWarned = false;
	int32 ShownStep = 0;

	// Around the player, looked up a few times per second
	double NextLook = 0.0;
	TArray<TWeakObjectPtr<ARPGEnemyCharacter>> Awake;
	bool bEnemyInReach = false;
	TWeakObjectPtr<ARPGEnemyCharacter> Strongest;
	TWeakObjectPtr<URPGHealthComponent> StrongestHealth;
	/** The circle below the marked enemy and the splinter over its head. They belong to the enemy. */
	TArray<TWeakObjectPtr<USceneComponent>> Marks;
	TWeakObjectPtr<AActor> MarkedActor;

	// The player's body
	bool bDashWasReady = true;
	int32 DashFrames = 0;
	double SwingUntil = -1000.0;
	double SafeSince = -1000.0;
	/** Anything the player has hit. */
	double LastHit = -1000.0;
	bool bSafeShown = false;
	double MirrorReady = -1000.0;
	double WallReady = -1000.0;
	double AncestorReady = -1000.0;
	double FallReady = -1000.0;
	double NextEmber = 0.0;
	/** Hits whose blood has come back to the blade since the last blow. */
	int32 Blood = 0;
	int32 NextAncestor = 0;

	TMap<FName, FBlade> Blades;
	FBlow Blow;
	TArray<FEcho> Echoes;
	TArray<TWeakObjectPtr<ARPGOathBlade>> GhostBlades;
	bool bBackhand = false;
};
