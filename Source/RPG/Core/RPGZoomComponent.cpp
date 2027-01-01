#include "Core/RPGZoomComponent.h"

#include "Camera/CameraComponent.h"
#include "GameFramework/Actor.h"
#include "GameFramework/SpringArmComponent.h"
#include "Misc/ConfigCacheIni.h"

namespace RPGZoomTuning
{
	constexpr float Closest = 0.75f;
	constexpr float Usual = 1.35f;
	constexpr float Furthest = 1.8f;
	/** One notch of the wheel changes the distance by this share. */
	constexpr float Notch = 1.09f;
	constexpr float Speed = 9.f;
	/** Degrees steeper for each whole step of zoom beyond 1. */
	constexpr float Steeper = 8.f;
	const TCHAR* const Section = TEXT("Gravemage.Camera");
	const TCHAR* const Key = TEXT("Zoom");
}

URPGZoomComponent::URPGZoomComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	Current = Target = RPGZoomTuning::Usual;
}

void URPGZoomComponent::BeginPlay()
{
	Super::BeginPlay();
	float Saved = RPGZoomTuning::Usual;
	GConfig->GetFloat(RPGZoomTuning::Section, RPGZoomTuning::Key, Saved, GGameUserSettingsIni);
	SetZoom(Saved, true);
}

void URPGZoomComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	GConfig->SetFloat(RPGZoomTuning::Section, RPGZoomTuning::Key, Target, GGameUserSettingsIni);
	GConfig->Flush(false, GGameUserSettingsIni);
	Super::EndPlay(Reason);
}

void URPGZoomComponent::SetBase(float InArm, float InPitch)
{
	BaseArm = InArm;
	BasePitch = InPitch;
	Apply();
}

void URPGZoomComponent::AddSteps(float Steps)
{
	SetZoom(Target * FMath::Pow(RPGZoomTuning::Notch, -Steps), false);
}

void URPGZoomComponent::SetZoom(float InZoom, bool bAtOnce)
{
	Target = FMath::Clamp(InZoom, RPGZoomTuning::Closest, RPGZoomTuning::Furthest);
	if (bAtOnce)
	{
		Current = Target;
		Apply();
	}
}

void URPGZoomComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (Current != Target)
	{
		Current = FMath::IsNearlyEqual(Current, Target, 0.001f) ? Target : FMath::FInterpTo(Current, Target, DeltaTime, RPGZoomTuning::Speed);
		Apply();
	}
}

void URPGZoomComponent::Apply()
{
	USpringArmComponent* Boom = GetOwner() ? GetOwner()->FindComponentByClass<USpringArmComponent>() : nullptr;
	UCameraComponent* Camera = GetOwner() ? GetOwner()->FindComponentByClass<UCameraComponent>() : nullptr;
	if (!Boom || !Camera)
	{
		return;
	}
	Boom->TargetArmLength = BaseArm * Current;
	Boom->SetRelativeRotation(FRotator(-BasePitch - FMath::Max(0.f, Current - 1.f) * RPGZoomTuning::Steeper, 0.f, 0.f));
	// The area sets how strong the blur is, here it only follows the player.
	Camera->PostProcessSettings.bOverride_DepthOfFieldFocalDistance = true;
	Camera->PostProcessSettings.DepthOfFieldFocalDistance = Boom->TargetArmLength;
}
