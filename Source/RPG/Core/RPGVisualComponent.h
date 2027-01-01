#pragma once

#include "CoreMinimal.h"
#include "Components/SceneComponent.h"
#include "RPGVisualComponent.generated.h"

class UAnimSequence;
class UMaterialInstanceDynamic;
class UMeshComponent;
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
	/** Whether the model has this clip. Only the heroes have Swing1, Swing2, Finisher, DashStrike, Dodge, Guard and Heavy, and not each of them all. */
	bool HasAction(FName Action) const { return Animations.Contains(Action); }
	/**
	 * A blow of the player: PlayAction with Action, or with Fallback while the model does not have it. Begins as far into the clip as it
	 * must, so that the blow lands BlowIn seconds from now.
	 */
	void PlayBlow(FName Action, FName Fallback, float Duration, float BlowIn);
	/** Back to standing and walking at once. Not for the dead. */
	void StopAction();

	/** Clears any action, including a held death pose. Used on respawn. */
	void ResetActions();

	/** Flashes the body, for hits and attack telegraphs. */
	void Flash(const FLinearColor& Color, float Duration);

	/**
	 * Struck: a light along the edges of the body and a short, weak tint, so that it can still be read. Strength is from 0 to 1. The edge
	 * is drawn by the painted material (RimStrength, RimColor) and, for the whole outline, by M_RPG_Pixelate.
	 */
	void HitFlash(float Strength);

	/** Colours the whole body from now on, so that the classes can be told apart while they share a model. White changes nothing. */
	void SetTint(const FLinearColor& Color);

	/**
	 * Hangs Item into a hand, with its X axis pointing where the painted weapon points. The right hand lets go of the weapon that is
	 * part of the model. Without such a model Item floats beside the body.
	 */
	void AttachToHand(USceneComponent& Item, bool bLeft);
	/**
	 * Where the weapon in a hand is now: its grip, and its tip Length cm further on, scaled with the body. Works for the weapons that are part
	 * of a model too. False without a model that has such a hand.
	 */
	bool GetWeaponLine(bool bLeft, float Length, FVector& OutHilt, FVector& OutTip) const;
	/** Gives the right hand back the weapon of the model. */
	void ShowOwnWeapon();

	// Clothes, see URPGWardrobeComponent

	/** The parts of a player's model that clothes take the place of, named by Tools/Blender/wardrobe.py. */
	static const FName PartHeadgear;
	static const FName PartDress;

	/** False for a model that is not cut into parts, and then nothing is hidden. */
	bool HasPart(FName Part) const;
	void ShowPart(FName Part, bool bShow);
	/** Lights up one part of the model. White takes the light away. */
	void TintPart(FName Part, const FLinearColor& Color);
	/**
	 * Hangs Item on a bone. At rest its axes are those of the model, and its origin is at Point, in cm from the feet with X forward.
	 * False without a model that has this bone.
	 */
	bool AttachToBone(USceneComponent& Item, FName Bone, const FVector& Point);
	/** Puts a mesh with bones of the same names over the body, where it makes every move of it. Null without a model. */
	USkeletalMeshComponent* AddWorn(USkeletalMesh& Mesh);
	/** Something that is worn flashes with the body, until it is destroyed. AddWorn does this itself. */
	void FlashTogether(UMeshComponent& Mesh);
	/** Where a bone is now. The feet of the body without it. */
	FVector GetBoneLocation(FName Bone) const;
	/** Changes with every new body. What hung on the old one is gone. */
	int32 GetBodyNumber() const { return BodyNumber; }

	// The figure: the same body seen up close, which moves softly from clip to clip and looks around

	void BeginFigure();
	/** Does nothing when it is not one. Any action of the game ends it as well. */
	void EndFigure();
	bool IsFigure() const { return bFigure; }
	/** Stands upright with the weapon lowered, so that the clothes are seen. Without it the figure stands as in the game. */
	void SetFigureShow(bool bShow) { bFigureShow = bShow; }
	/** Of the head. X is forward. */
	void SetFigureLook(const FRotator& Look) { FigureLook = Look; }
	/** Plays a clip once, in real time. Backwards it begins at its end. False when the model does not have it. */
	bool PlayFigureAct(FName Clip, float Duration, bool bBackwards);
	void StopFigureAct();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UStaticMeshComponent* AddShape(const TCHAR* MeshPath, const FVector& Location, const FVector& Scale, const FLinearColor& Color);
	void PlayLoop(FName Action);
	void PlayOnBody(UAnimSequence* Animation, float Rate, bool bLoop);
	/** Of the model standing at rest, in its own space. */
	static FTransform GetRestTransform(const USkeletalMesh& Mesh, int32 BoneIndex);
	int32 FindPart(FName Part) const;
	void TickFigure(float Speed);
	void RefreshBodies();
	USkeletalMeshComponent* AddBody(USkeletalMesh* Mesh);
	void EndRim();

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

	/** What a material had before the edges were lit. */
	struct FRim
	{
		TWeakObjectPtr<UMaterialInstanceDynamic> Material;
		FLinearColor Color = FLinearColor::White;
		float Strength = 0.f;
	};
	TArray<FRim> Rims;
	float RimRemaining = 0.f;
	int32 RestStencil = 0;
	int32 BodyNumber = 0;

	bool bFigure = false;
	bool bFigureShow = false;
	FName FigureLoop;
	FName FigureFrom;
	FName FigureAct;
	float FigureFromWeight = 0.f;
	double FigureLoopTime = 0.0;
	double FigureFromTime = 0.0;
	float FigureActElapsed = 0.f;
	float FigureActDuration = 1.f;
	bool bFigureActBackwards = false;
	FRotator FigureLook = FRotator::ZeroRotator;
	double FigureTicked = 0.0;
};
