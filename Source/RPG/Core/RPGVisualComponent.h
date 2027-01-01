#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RPGVisualComponent.generated.h"

class UAnimSequence;
class UMaterialInstanceDynamic;
class USkeletalMesh;
class USkeletalMeshComponent;
class UStaticMeshComponent;

/**
 * Body of any character. Uses imported art when it exists and engine shapes when it does not:
 *   /Game/Characters/<VisualId>/SK_<VisualId>            skeletal mesh facing +X with its feet at Z = 0
 *   /Game/Characters/<VisualId>/A_<VisualId>_<Action>    Idle, Walk, Attack, Cast, Hit, Death
 * Attach it so that its origin is at the character's feet.
 */
UCLASS(ClassGroup = (RPG))
class RPG_API URPGVisualComponent : public USceneComponent
{
	GENERATED_BODY()

public:
	URPGVisualComponent();

	/** Height is the full body height in cm and only shapes the placeholder. Color tints the placeholder. A second call changes the body. */
	void InitVisual(FName VisualId, float Height, const FLinearColor& Color, bool bWizardHat = false);

	/** Where in the Attack and Cast animations the blow lands. Divide a windup by it to get the duration to play. */
	static constexpr float BlowFraction = 0.6f;

	/** Plays a one-shot over Idle/Walk. Death holds its last pose. */
	void PlayAction(FName Action, float Duration);

	/** Clears any action, including a held death pose. Used on respawn. */
	void ResetActions();

	/** Flashes the body, for hits and attack telegraphs. */
	void Flash(const FLinearColor& Color, float Duration);

	/** Colours the whole body from now on, so that the classes can be told apart while they share a model. White changes nothing. */
	void SetTint(const FLinearColor& Color);

	/**
	 * Hangs Item into a hand, with its X axis pointing where the painted weapon points. The right hand lets go of the weapon that is
	 * part of the model. Without such a model Item floats beside the body.
	 */
	void AttachToHand(USceneComponent& Item, bool bLeft);
	/** Gives the right hand back the weapon of the model. */
	void ShowOwnWeapon();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UStaticMeshComponent* AddShape(const TCHAR* MeshPath, const FVector& Location, const FVector& Scale, const FLinearColor& Color);
	void PlayLoop(FName Action);
	void PlayOnBody(UAnimSequence* Animation, float Rate, bool bLoop);
	USkeletalMeshComponent* AddBody(USkeletalMesh* Mesh);

	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Skeletal;
	/**
	 * Moves like Skeletal but is never seen. A hidden bone is no longer animated, so what replaces the weapon of the model hangs on the
	 * bone of this one. Only exists once something was put into the right hand.
	 */
	UPROPERTY(Transient) TObjectPtr<USkeletalMeshComponent> Twin;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> ShapeRoot;
	/** Of the placeholder shapes, or of the skeletal mesh. */
	UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInstanceDynamic>> Materials;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UAnimSequence>> Animations;

	TArray<FLinearColor> RestColors;
	/** The vector parameter that Flash changes. */
	FName FlashParameter;
	FName CurrentLoop;
	FName CurrentAction;
	float ActionElapsed = 0.f;
	float ActionDuration = 0.f;
	float FlashRemaining = 0.f;
	float WalkPhase = 0.f;
};
