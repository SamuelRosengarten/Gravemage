#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataRows.h"
#include "FX/RPGFXTypes.h"
#include "RPGSceneryComponent.generated.h"

class ARPGFXField;
class UBoxComponent;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UStaticMeshComponent;
struct FRPGWorldStrike;

/**
 * Everything that stands around answers to attacks: trees shake, fall and burn, crates tumble and break, ice makes things stiff.
 * Rules in docs/LIVING_WORLD.md, kinds of things in Content/Data/Scenery.json, numbers at the top of the .cpp.
 *
 * The props of a stage are instances of a few models. One that moves, burns or is frozen is taken out of them and becomes a component
 * of its own for as long as that lasts, and is then put back where it lies. Only so many can do that at the same time.
 */
UCLASS()
class RPG_API URPGSceneryComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGSceneryComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	void Answer(const FRPGWorldStrike& Strike);

private:
	/** One prop that could answer. */
	struct FThing
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Model;
		int32 Instance = INDEX_NONE;
		/** Of Scenery.json. */
		int32 Kind = INDEX_NONE;
		FTransform Place;
		float Height = 0.f;
		/** Half its width, for how near is near. */
		float Girth = 0.f;
		/** Force that it has taken. */
		float Worn = 0.f;
		/** 1 sets it on fire. Cools down. */
		float Heat = 0.f;
		double HeatSince = 0.0;
		/** Index in Loose, or none while it is an instance. */
		int32 Out = INDEX_NONE;
		bool bGone = false;
	};

	enum class EFate : uint8
	{
		/** Goes back where it stands. */
		Stands,
		/** Cracks for a moment, then tips over. */
		Falls,
		Lies,
		/** Real physics. */
		Tumbles,
		/** Sinks into the ground or into ash, and is gone. */
		Ends
	};

	/** A prop that was taken out of the instances. */
	struct FOut
	{
		int32 Thing = INDEX_NONE;
		TWeakObjectPtr<UStaticMeshComponent> Body;
		TWeakObjectPtr<UBoxComponent> Box;
		TWeakObjectPtr<UMaterialInstanceDynamic> Skin;
		EFate Fate = EFate::Stands;
		float Age = 0.f;

		float ShakeLeft = 0.f;
		float ShakeSize = 0.f;
		FVector ShakeWay = FVector::ForwardVector;

		FVector FallWay = FVector::ForwardVector;
		float FallAngle = 0.f;
		float FallSpeed = 0.f;
		int32 Bounces = 0;
		TWeakObjectPtr<AActor> Feller;

		/** Seconds that it has burnt, or -1. */
		float Burnt = -1.f;
		float NextFlame = 0.f;
		float NextJump = 0.f;
		float FrozenLeft = 0.f;
		bool bCharred = false;
		bool bInUse = false;
	};

	/** Small plants on the ground, which are far too many to answer one by one. */
	struct FGrass
	{
		TWeakObjectPtr<UInstancedStaticMeshComponent> Model;
		TArray<FVector3f> Places;
		bool bStone = false;
	};

	void FindThings();
	void Forget();
	int32 FindKind(const FString& ModelName) const;
	const FRPGSceneryRow& GetRow(const FThing& Thing) const { return Rows[Thing.Kind]; }
	static ERPGFXRamp GetRamp(const FRPGSceneryRow& Row);

	void AnswerOne(int32 Index, const FRPGWorldStrike& Strike, float Share);
	void AnswerGrass(const FRPGWorldStrike& Strike);
	/** Null when too much is moving already. */
	FOut* TakeOut(int32 Index);
	void PutBack(FOut& Out);
	void Remove(FOut& Out);

	void Shake(FOut& Out, const FVector& Way, float Force);
	/** Takes away the invisible wall of something that no longer stands there. */
	void OpenWay(const FThing& Thing) const;
	void Fell(FOut& Out, const FVector& Way, AActor* Feller);
	void Push(FOut& Out, const FVector& Way, float Force);
	void Break(FOut& Out, const FVector& Way, ERPGFXRamp Ramp);
	void Warm(int32 Index, float Heat);
	void Ignite(int32 Index);
	void Freeze(int32 Index);
	void Quench(FOut& Out);

	void TickOut(FOut& Out, float DeltaTime);
	void TickFall(FOut& Out, float DeltaTime);
	void TickFire(FOut& Out, float DeltaTime);
	void EndFire(FOut& Out);
	void Land(FOut& Out);
	void SetSkin(FOut& Out, const FLinearColor& Color, float Cover, float Climb, float Ember, float Roughness);
	void Smoke(const FVector& Where, float Size, float Opacity) const;

	FVector GetTop(const FThing& Thing, float Share = 1.f) const;
	ARPGFXField* GetField() const;
	double Now() const;
	int32 CountBurning() const;

	UPROPERTY(Transient) TArray<FRPGSceneryRow> Rows;
	/** Everything in Out, so that nothing of it is thrown away. */
	UPROPERTY(Transient) TArray<TObjectPtr<UObject>> Kept;

	TArray<FThing> Things;
	TArray<FOut> Loose;
	TArray<FGrass> Grass;
	TSet<TWeakObjectPtr<UInstancedStaticMeshComponent>> Known;
	float NextLook = 0.f;
	double NextGrass = 0.0;
	FDelegateHandle StruckHandle;
};
