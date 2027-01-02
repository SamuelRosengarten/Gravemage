#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"
#include "GameFramework/Character.h"
#include "RPGServant.generated.h"

class ARPGMageCharacter;
class URPGHealthComponent;
class URPGVisualComponent;
struct FRPGWorldStrike;

/** What a raised corpse is made of. The art works it out from the dead enemy, the stats of the player and the path. */
struct FRPGServantForm
{
	FName VisualId;
	FLinearColor Color = FLinearColor::White;
	ERPGElement Element = ERPGElement::Physical;
	float HalfHeight = 55.f;
	float Radius = 34.f;
	/** Of the picture alone, for enemies that borrow the model of a smaller one. */
	float VisualScale = 1.f;
	float Health = 60.f;
	float Speed = 430.f;
	/** Of one blow, in quick strikes of the player, and the time between two. */
	float Strikes = 0.34f;
	float Interval = 1.7f;
	/** What is left of a blow against a boss. */
	float BossShare = 0.5f;
	/** It falls apart after that. */
	float Seconds = 45.f;
	/** Enemies turn to it before anybody else. */
	bool bBulwark = false;
};

/**
 * A corpse that the Summoner has raised: walks with its master, strikes whoever fights them, and is struck in their place. It is a pawn of
 * the player's team with the model of the enemy that it was. Runs without a controller and looks around only a few times each second.
 * Its harm is its own (Instigator is the servant), so that nothing of the player's that answers to blows answers to it.
 */
UCLASS(NotPlaceable, Transient)
class RPG_API ARPGServant : public ACharacter
{
	GENERATED_BODY()

public:
	ARPGServant();

	static ARPGServant* Raise(ARPGMageCharacter& Master, const FRPGServantForm& Form, const FVector& Ground, float Yaw);

	bool IsStanding() const;
	float GetLifeShare() const;
	/** After this one and nobody else, until one of them falls. */
	void SendAt(AActor* Prey);
	/** To this place, and there it waits for a while. */
	void SendTo(const FVector& Place);
	/** The next blow comes at once. */
	void Hurry();
	/** It is gone: torn apart when bBurst, otherwise it lies down again. Harmless a second time. */
	void Fall(bool bBurst);
	/** Was struck down and nobody has looked at it yet. True once. */
	bool TakeFallen(FVector& OutPlace);

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

private:
	void Look();
	void Walk();
	void Strike();
	void ReturnToMaster();
	FVector FindWay(const FVector& Direction, float Distance) const;
	bool IsFree(const FVector& Direction, float Distance) const;
	double GetGap(const AActor& Other) const;
	void Leave();
	void HandleDamaged(const FRPGDamageInfo& Info, float Applied);
	void HandleDeath(const FRPGDamageInfo& Info);
	void HandleFilter(const FRPGDamageInfo& Info, float& Amount);
	/** Heavy blows, charges and hazards of bosses only look for the player. Whoever stands in them is hurt all the same. */
	void HandleWorldStruck(const FRPGWorldStrike& Blow);

	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGHealthComponent> Health;
	UPROPERTY(VisibleAnywhere, Category = "Components") TObjectPtr<URPGVisualComponent> Visual;

	FRPGServantForm Form;
	TWeakObjectPtr<ARPGMageCharacter> Master;
	TWeakObjectPtr<AActor> Prey;
	/** It was told to. */
	bool bSent = false;
	FVector Post = FVector::ZeroVector;
	float PostLeft = 0.f;

	FVector Heading = FVector::ZeroVector;
	float Age = 0.f;
	float NextLook = 0.f;
	float NextBlow = 0.f;
	/** Above 0 while the arm is raised. */
	float FallsIn = -1.f;
	float StunLeft = 0.f;
	float MercyUntil = -1.f;
	float Side = 1.f;
	FVector ProgressPoint = FVector::ZeroVector;
	float NextProgress = 0.f;
	FDelegateHandle StrikeHandle;
	bool bFallen = false;
	bool bUnseenFall = false;
};
