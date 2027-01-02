#include "Player/RPGMageCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataRows.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGStatsComponent.h"
#include "Core/RPGTerrain.h"
#include "Core/RPGVisualComponent.h"
#include "Core/RPGZoomComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "Core/RPGKeys.h"
#include "EnhancedInputLibrary.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGHeldWeaponComponent.h"
#include "RPG.h"
#include "TimerManager.h"

namespace
{
	constexpr float CapsuleHalfHeight = 70.f;
	constexpr float StickAimDistance = 800.f;
	/** After a hit by an enemy, so that a volley or a crowd costs one wound and not five. */
	constexpr float HitMercy = 0.35f;
	/** Pushes closer together than this are ignored. Otherwise a crowd could keep the mage in the air. */
	constexpr float PushInterval = 0.7f;
	constexpr float RespawnMercy = 2.5f;
	/** How much of the class's colour lies over the shared model. The Mage keeps the colours it was painted in. */
	constexpr float ClassTint = 0.55f;

	// The roll. Each one that follows another without a rest protects less, leaves the player open for longer and does not go as far.
	constexpr float RollStamina = 25.f;
	constexpr float RollImmune[] = { 0.28f, 0.2f, 0.13f };
	constexpr float RollOpen[] = { 0.2f, 0.28f, 0.36f };
	constexpr float RollDistance[] = { 400.f, 340.f, 280.f };
	constexpr double RollRest = 0.9;
	/** A key that is pressed this many seconds too early is not lost. */
	constexpr double DashBuffer = 0.2;

	// Posture: what the harm of an enemy wears down, for each part of all life, and how long the player is on the knees.
	constexpr float PlayerPosture = 100.f;
	constexpr float PostureRecovers = 5.f;
	constexpr float PosturePerLife = 110.f;
	constexpr float KneelSeconds = 1.5f;
	constexpr float KneelMove = 0.02f;
	/** The blow of an enemy against somebody on the knees. */
	constexpr float KneelHarm = 1.5f;

	// The tree
	constexpr float CoolHeadPool = 0.33f;
	constexpr float UnshakenHarm = 0.5f;
	/** A perfect dodge: real seconds of slow motion and its speed, share of the whole pool, and how long the next blow may wait. */
	constexpr float DodgeSlowSeconds = 0.38f;
	constexpr float DodgeSlowSpeed = 0.35f;
	constexpr float DodgePool = 0.12f;
	constexpr double DodgeBonusSeconds = 2.5;
}

ARPGMageCharacter::ARPGMageCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(38.f, CapsuleHalfHeight);

	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.f, 900.f, 0.f);
	Movement->MaxAcceleration = 4000.f;
	Movement->BrakingDecelerationWalking = 3500.f;

	// Long lens from above: the flattened view of a classic 2D RPG, low enough to see faces under hats and helmets.
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->SetUsingAbsoluteRotation(true);
	CameraBoom->SetRelativeRotation(FRotator(-42.f, 0.f, 0.f));
	CameraBoom->TargetArmLength = 3000.f;
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 8.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(35.f);
	CameraZoom = CreateDefaultSubobject<URPGZoomComponent>(TEXT("CameraZoom"));

	Health = CreateDefaultSubobject<URPGHealthComponent>(TEXT("Health"));
	Health->Team = ERPGTeam::Player;
	Stats = CreateDefaultSubobject<URPGStatsComponent>(TEXT("Stats"));

	Visual = CreateDefaultSubobject<URPGVisualComponent>(TEXT("Visual"));
	Visual->SetupAttachment(RootComponent);
	Visual->SetRelativeLocation(FVector(0.f, 0.f, -CapsuleHalfHeight));

	ClassState = CreateDefaultSubobject<URPGClassComponent>(TEXT("ClassState"));
	HeldWeapon = CreateDefaultSubobject<URPGHeldWeaponComponent>(TEXT("HeldWeapon"));
	HeldWeapon->SetupAttachment(Visual);

	StaffLight = CreateDefaultSubobject<UPointLightComponent>(TEXT("StaffLight"));
	StaffLight->SetupAttachment(RootComponent);
	// Always on the side of the camera, whichever way the mage turns
	StaffLight->SetUsingAbsoluteRotation(true);
	StaffLight->SetRelativeLocation(FVector(20.f, 30.f, 230.f));
	StaffLight->SetIntensityUnits(ELightUnits::Candelas);
	StaffLight->SetIntensity(13.f);
	StaffLight->SetLightColor(FLinearColor(0.62f, 0.6f, 1.f));
	StaffLight->SetAttenuationRadius(780.f);
	StaffLight->SetCastShadows(false);
}

void ARPGMageCharacter::PostInitializeComponents()
{
	Super::PostInitializeComponents();

	const UWorld* World = GetWorld();
	if (!World || !World->IsGameWorld())
	{
		return;
	}

	for (const FSoftClassPath& Path : ExtensionComponentClasses)
	{
		if (UClass* ExtensionClass = Path.TryLoadClass<UActorComponent>())
		{
			UActorComponent* Extension = NewObject<UActorComponent>(this, ExtensionClass);
			Extension->RegisterComponent();
			Extensions.Add(Extension);
		}
		else
		{
			UE_LOG(LogRPG, Warning, TEXT("Player extension not found: %s"), *Path.ToString());
		}
	}
}

void ARPGMageCharacter::BeginPlay()
{
	Super::BeginPlay();

	SpawnLocation = GetActorLocation();
	AimPoint = SpawnLocation + GetActorForwardVector() * StickAimDistance;
	const FRPGClassRow* Class = RPGClasses::FindRow(this);
	BodyId = Class ? Class->VisualId : RPGClasses::GetDefaultClass();
	Visual->InitVisual(BodyId, CapsuleHalfHeight * 2.f, FLinearColor(0.16f, 0.1f, 0.5f), true);
	ClassState->OnClassChanged.AddUObject(this, &ARPGMageCharacter::ApplyClassLook);
	ApplyClassLook();

	Health->OnDamaged.AddUObject(this, &ARPGMageCharacter::HandleDamaged);
	Health->OnDeath.AddUObject(this, &ARPGMageCharacter::HandleDeath);
	Health->OnFilterDamage.AddUObject(this, &ARPGMageCharacter::HandleDashFilter);
	Health->OnPostureBroken.AddUObject(this, &ARPGMageCharacter::HandlePostureBroken);
	Health->InitPosture(PlayerPosture, PostureRecovers);
	Health->bAnyBlowExecutes = true;
	Health->ExecutionScale = KneelHarm;
	Stats->OnStatsChanged.AddUObject(this, &ARPGMageCharacter::ApplyStats);
	Health->InitHealth(Stats->GetStat(ERPGStat::MaxHealth));
	ApplyStats();

	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		PC->SetShowMouseCursor(true);
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		// Or aiming while firing slips onto a second monitor, where the next click takes the focus away in the middle of a fight.
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockOnCapture);
		PC->SetInputMode(Mode);
	}
}

void ARPGMageCharacter::ApplyStats()
{
	Health->SetMaxHealth(Stats->GetStat(ERPGStat::MaxHealth));
	Health->Armor = Stats->GetStat(ERPGStat::Armor);
	const float Slowest = FMath::Min3(MoveScale, DrinkScale, IsStriking() ? CommitScale : 1.f);
	GetCharacterMovement()->MaxWalkSpeed = FMath::Max(100.f, Stats->GetStat(ERPGStat::MoveSpeed)) * (bKneels ? KneelMove : Slowest);
}

void ARPGMageCharacter::ApplyClassLook()
{
	const FRPGClassRow* Class = RPGClasses::FindRow(this);
	if (!Class)
	{
		return;
	}
	if (BodyId != Class->VisualId)
	{
		BodyId = Class->VisualId;
		URPGHeldWeaponComponent* Held = FindComponentByClass<URPGHeldWeaponComponent>();
		if (Held)
		{
			Held->LetGo();
		}
		Visual->InitVisual(BodyId, CapsuleHalfHeight * 2.f, FLinearColor(0.16f, 0.1f, 0.5f), true);
	}
	// A class with a model of its own needs no help to be recognised.
	const bool bBorrowed = Class->Id != Class->VisualId;
	Visual->SetTint(bBorrowed ? FMath::Lerp(FLinearColor::White, Class->Color, ClassTint) : FLinearColor::White);
	StaffLight->SetLightColor(Class->Id != RPGClasses::GetDefaultClass() ? FMath::Lerp(FLinearColor(1.f, 0.9f, 0.8f), Class->Color, 0.4f) : FLinearColor(0.62f, 0.6f, 1.f));
}

void ARPGMageCharacter::SetMoveScale(float Scale)
{
	if (MoveScale != Scale)
	{
		MoveScale = Scale;
		ApplyStats();
	}
}

void ARPGMageCharacter::SetCarried(bool bInCarried)
{
	if (bCarried == bInCarried)
	{
		return;
	}
	EndRoll();
	bCarried = bInCarried;
	// Who dies on the way stays down. The respawn brings the legs back.
	if (Health->IsAlive())
	{
		GetCharacterMovement()->SetMovementMode(bCarried ? MOVE_None : MOVE_Walking);
	}
}

void ARPGMageCharacter::BuildInput()
{
	if (InputContext)
	{
		return;
	}

	const auto MakeAction = [this](const TCHAR* Name, EInputActionValueType Type)
	{
		UInputAction* Action = NewObject<UInputAction>(this, Name);
		Action->ValueType = Type;
		return Action;
	};
	MoveAction = MakeAction(TEXT("IA_Move"), EInputActionValueType::Axis2D);
	StickAimAction = MakeAction(TEXT("IA_StickAim"), EInputActionValueType::Axis2D);
	DashAction = MakeAction(TEXT("IA_Dash"), EInputActionValueType::Boolean);
	ZoomAction = MakeAction(TEXT("IA_Zoom"), EInputActionValueType::Axis1D);

	InputContext = NewObject<UInputMappingContext>(this, TEXT("IMC_Player"));

	InputContext->MapKey(StickAimAction, EKeys::Gamepad_Right2D);
	InputContext->MapKey(ZoomAction, EKeys::MouseWheelAxis);
	RemapKeys();
	RPGKeys::OnChanged().AddUObject(this, &ARPGMageCharacter::RemapKeys);
}

void ARPGMageCharacter::RemapKeys()
{
	InputContext->UnmapAllKeysFromAction(MoveAction);
	InputContext->UnmapAllKeysFromAction(DashAction);

	// X is right, Y is up the screen.
	const auto MapDirection = [this](ERPGAction Action, bool bVertical, bool bNegative)
	{
		const FKey Key = RPGKeys::GetKey(Action);
		if (!Key.IsValid())
		{
			return;
		}
		FEnhancedActionKeyMapping& Mapping = InputContext->MapKey(MoveAction, Key);
		if (bVertical)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(InputContext));
		}
		if (bNegative)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(InputContext));
		}
	};
	MapDirection(ERPGAction::MoveRight, false, false);
	MapDirection(ERPGAction::MoveLeft, false, true);
	MapDirection(ERPGAction::MoveUp, true, false);
	MapDirection(ERPGAction::MoveDown, true, true);
	InputContext->MapKey(MoveAction, EKeys::Gamepad_Left2D);
	for (const FKey& Key : { RPGKeys::GetKey(ERPGAction::Dash), RPGKeys::GetPad(ERPGAction::Dash) })
	{
		if (Key.IsValid())
		{
			InputContext->MapKey(DashAction, Key);
		}
	}
	UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(InputContext);
}

void ARPGMageCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!Input || !PC)
	{
		return;
	}

	BuildInput();
	Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ARPGMageCharacter::Move);
	Input->BindAction(StickAimAction, ETriggerEvent::Triggered, this, &ARPGMageCharacter::StickAim);
	Input->BindAction(DashAction, ETriggerEvent::Started, this, &ARPGMageCharacter::Dash);
	Input->BindAction(ZoomAction, ETriggerEvent::Triggered, this, &ARPGMageCharacter::Zoom);

	for (UActorComponent* Component : Extensions)
	{
		if (IRPGPlayerExtension* Extension = Cast<IRPGPlayerExtension>(Component))
		{
			Extension->SetupPlayerInput(*Input, *InputContext);
		}
	}

	if (UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
	{
		Subsystem->ClearAllMappings();
		Subsystem->AddMappingContext(InputContext, 0);
	}
}

void ARPGMageCharacter::Move(const FInputActionValue& Value)
{
	// The camera never yaws, so world +X is always up the screen.
	const FVector2D Axis = Value.Get<FVector2D>();
	AddMovementInput(FVector::ForwardVector, Axis.Y);
	AddMovementInput(FVector::RightVector, Axis.X);
}

void ARPGMageCharacter::StickAim(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	if (Axis.SizeSquared() > 0.1f)
	{
		LastStickAim = Axis.GetSafeNormal();
		bUsingStick = true;
	}
}

void ARPGMageCharacter::Zoom(const FInputActionValue& Value)
{
	CameraZoom->AddSteps(Value.Get<float>());
}

void ARPGMageCharacter::Dash()
{
	if (IsDashReady())
	{
		BeginRoll();
		return;
	}
	DashWantedUntil = GetWorld()->GetTimeSeconds() + DashBuffer;
	if (Health->IsAlive() && !bCarried && !Roll.bActive && !Stats->CanSpendStamina(RollStamina))
	{
		Stats->RefuseStamina();
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: no roll, %.0f stamina"), Stats->GetStamina());
	}
}

void ARPGMageCharacter::BeginRoll()
{
	DashWantedUntil = -1000.0;
	if (!Stats->TrySpendStamina(RollStamina, true))
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	RollsInRow = Now - RollEnded < RollRest ? RollsInRow + 1 : 0;
	const int32 Tired = FMath::Clamp(RollsInRow - (Stats->HasPerk(ERPGPerk::SecondRoll) ? 1 : 0), 0, 2);

	const FVector Input = GetLastMovementInputVector();
	const FVector Direction = Input.IsNearlyZero() ? GetActorForwardVector() : Input.GetSafeNormal2D();
	BlowFalls = -1000.0;
	CommittedUntil = -1000.0;
	Roll = FRoll();
	Roll.Immune = RollImmune[Tired];
	Roll.Seconds = RollImmune[Tired] + RollOpen[Tired];
	Roll.Distance = RollDistance[Tired];
	Roll.bActive = true;
	ApplyStats();
	// The roll moves the body itself, so that it goes as far at any frame rate. The velocity is for whoever wants to know how fast it is.
	GetCharacterMovement()->SetMovementMode(MOVE_None);
	GetCharacterMovement()->Velocity = Direction * (2.f * Roll.Distance / Roll.Seconds);
	// The clip rolls the way the body looks.
	FaceTowards(Direction, Roll.Seconds);
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: roll %d, untouchable for %.2f s, open for %.2f s, %.0f cm, %.0f stamina left"), RollsInRow + 1,
		Roll.Immune, Roll.Seconds - Roll.Immune, Roll.Distance, Stats->GetStamina());

	LastDash = Now;
	DashDirection = Direction;
	bDodgeRewarded = false;
	// Bound anew each time: the last one that was bound is asked first, and shields and oaths must not hear of a blow that never landed.
	Health->OnFilterDamage.RemoveAll(this);
	Health->OnFilterDamage.AddUObject(this, &ARPGMageCharacter::HandleDashFilter);

	// The recovery of a blow ends here, in the body and on the weapon.
	static const FName Dodge(TEXT("Dodge"));
	if (Visual->HasAction(Dodge))
	{
		Visual->PlayAction(Dodge, Roll.Seconds);
	}
	else
	{
		Visual->StopAction();
	}
	OnDash.Broadcast();
}

void ARPGMageCharacter::TickRoll(float DeltaSeconds)
{
	if (!Roll.bActive)
	{
		return;
	}
	Roll.Elapsed += DeltaSeconds;
	const float Share = FMath::Clamp(Roll.Elapsed / Roll.Seconds, 0.f, 1.f);
	const float Gone = Roll.Distance * (1.f - FMath::Square(1.f - Share));
	const FVector Move = DashDirection * FMath::Max(0.f, Gone - Roll.Done);
	Roll.Done = Gone;
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(this);
	if (!Move.IsNearlyZero() && (!Events || Events->HasFloor(GetActorLocation() + Move)))
	{
		FHitResult Blocker;
		AddActorWorldOffset(Move, true, &Blocker);
		if (Blocker.bBlockingHit && !Blocker.bStartPenetrating)
		{
			// Along the wall or past the body, not into it.
			FVector Along = FVector::VectorPlaneProject(Move * (1.f - Blocker.Time), Blocker.Normal);
			Along.Z = 0.0;
			if (!Events || Events->HasFloor(GetActorLocation() + Along))
			{
				AddActorWorldOffset(Along, true);
			}
		}
	}
	GetCharacterMovement()->Velocity = DashDirection * (2.f * Roll.Distance / Roll.Seconds * (1.f - Share));
	if (Share >= 1.f)
	{
		EndRoll();
	}
}

void ARPGMageCharacter::EndRoll()
{
	if (!Roll.bActive)
	{
		return;
	}
	Roll.bActive = false;
	RollEnded = GetWorld()->GetTimeSeconds();
	// Who dies on the way stays down. The respawn brings the legs back.
	if (Health->IsAlive() && !bCarried)
	{
		GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	}
}

void ARPGMageCharacter::Commit(float FallsIn, float Seconds, float WalkScale)
{
	EndRoll();
	const double Now = GetWorld()->GetTimeSeconds();
	BlowFalls = Now + FallsIn;
	CommittedUntil = Now + FMath::Max(FallsIn, Seconds);
	CommitScale = WalkScale;
	ApplyStats();
}

bool ARPGMageCharacter::IsStriking() const
{
	return GetWorld() && GetWorld()->GetTimeSeconds() < CommittedUntil;
}

bool ARPGMageCharacter::IsHindered() const
{
	return DrinkScale < 1.f || bKneels;
}

void ARPGMageCharacter::SetDrinkScale(float Scale)
{
	if (DrinkScale != Scale)
	{
		DrinkScale = Scale;
		ApplyStats();
	}
}

double ARPGMageCharacter::GetStillSeconds() const
{
	return GetWorld()->GetTimeSeconds() - StillSince;
}

void ARPGMageCharacter::HandlePostureBroken()
{
	EndRoll();
	CommittedUntil = -1000.0;
	DashWantedUntil = -1000.0;
	Health->Break(KneelSeconds);
	bKneels = true;
	ApplyStats();
	Visual->PlayAction(TEXT("Hit"), KneelSeconds);
	// The same as in ARPGEnemyCharacter::Kneel: the legs disappear in the ground, which is what kneeling looks like from above.
	Visual->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -CapsuleHalfHeight * 1.5f), FRotator(-16.f, 0.f, 0.f));
	URPGEventSubsystem::PlayCue(this, TEXT("ArmorHit"));
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: the player's posture is broken"));
}

void ARPGMageCharacter::StandUp()
{
	if (bKneels)
	{
		bKneels = false;
		Visual->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -CapsuleHalfHeight), FRotator::ZeroRotator);
		ApplyStats();
	}
}

void ARPGMageCharacter::HandleDashFilter(const FRPGDamageInfo& Info, float& Amount)
{
	const double Since = GetWorld()->GetTimeSeconds() - LastDash;
	if (Info.SourceTeam == ERPGTeam::Enemy && IsStriking() && Stats->HasPerk(ERPGPerk::Unshaken))
	{
		Amount *= UnshakenHarm;
	}
	if (Info.SourceTeam == ERPGTeam::Neutral || Amount <= 0.f || Since > Roll.Immune)
	{
		return;
	}
	Amount = 0.f;
	if (Info.SourceTeam == ERPGTeam::Enemy && Since <= PerfectDodge && !bDodgeRewarded)
	{
		bDodgeRewarded = true;
		RewardDodge(Info);
	}
}

void ARPGMageCharacter::RewardDodge(const FRPGDamageInfo& Info)
{
	DodgeBonusUntil = GetWorld()->GetTimeSeconds() + DodgeBonusSeconds;
	Stats->RestoreMana(Stats->GetMaxMana() * (Stats->HasPerk(ERPGPerk::CoolHead) ? CoolHeadPool : DodgePool));
	Visual->HitFlash(1.f);
	URPGEventSubsystem::PlayCue(this, TEXT("PerfectDodge"));
	if (ARPGFXField* Field = ARPGFXField::Get(this))
	{
		Field->OnSlowMotion.Broadcast(DodgeSlowSeconds, DodgeSlowSpeed);
		if (Field->HasArt())
		{
			const FRPGFXLook Look(ERPGElement::Lightning);
			RPGFX::Shockwave(*Field, GetActorLocation() - FVector(0.f, 0.f, CapsuleHalfHeight), 150.f, Look, 0.3f);
			RPGFX::Glitter(*Field, GetActorLocation(), FVector(45.f, 45.f, 60.f), 7, Look, 0.25f);
		}
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Combat: perfect dodge of %s after %.2f s, %.0f of %.0f in the pool"), *Info.SourceId.ToString(),
		GetWorld()->GetTimeSeconds() - LastDash, Stats->GetMana(), Stats->GetMaxMana());
}

bool ARPGMageCharacter::TakeDodgeBonus()
{
	const bool bReady = GetWorld()->GetTimeSeconds() < DodgeBonusUntil;
	DodgeBonusUntil = -1000.0;
	return bReady;
}

bool ARPGMageCharacter::IsDashReady() const
{
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bFallen = Now >= BlowFalls && Now < CommittedUntil;
	return Health->IsAlive() && !bCarried && !Roll.bActive && !bFallen && !bKneels
		&& (Stats->CanSpendStamina(RollStamina) || Stats->HasPerk(ERPGPerk::BloodPrice));
}

void ARPGMageCharacter::Protect(float Seconds)
{
	// Less than nothing remains when no protection is running.
	if (GetWorldTimerManager().GetTimerRemaining(ProtectionTimer) < Seconds)
	{
		Health->SetInvulnerable(true);
		GetWorldTimerManager().SetTimer(ProtectionTimer, this, &ARPGMageCharacter::EndProtection, Seconds, false);
	}
}

void ARPGMageCharacter::EndProtection()
{
	Health->SetInvulnerable(false);
}

FVector ARPGMageCharacter::GetAimDirection() const
{
	const FVector Direction = (AimPoint - GetActorLocation()).GetSafeNormal2D();
	return Direction.IsNearlyZero() ? GetActorForwardVector() : Direction;
}

void ARPGMageCharacter::FaceAim(float Duration)
{
	FaceTowards(GetAimDirection(), Duration);
	FaceDirection = FVector::ZeroVector;
}

void ARPGMageCharacter::FaceTowards(const FVector& Direction, float Duration)
{
	FaceDirection = Direction.GetSafeNormal2D();
	FaceAimUntil = GetWorld()->GetTimeSeconds() + Duration;
	GetCharacterMovement()->bOrientRotationToMovement = false;
	SetActorRotation(FaceDirection.Rotation());
}

void ARPGMageCharacter::UpdateAim()
{
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC)
	{
		return;
	}

	// Whichever device moved last wins.
	FVector2D Mouse;
	if (PC->GetMousePosition(Mouse.X, Mouse.Y) && !Mouse.Equals(LastMousePosition, 2.0))
	{
		LastMousePosition = Mouse;
		bUsingStick = false;
	}

	if (bUsingStick)
	{
		AimPoint = GetActorLocation() + FVector(LastStickAim.Y, LastStickAim.X, 0.f) * StickAimDistance;
		return;
	}

	FVector Origin, Direction;
	if (PC->DeprojectMousePositionToWorld(Origin, Direction) && Direction.Z < -UE_KINDA_SMALL_NUMBER)
	{
		// On the height of the body, over whatever ground the cursor points at
		const FVector Chest(0.0, 0.0, CapsuleHalfHeight);
		if (RPGTerrain::Hit(this, Origin - Chest, Direction, GetActorLocation().Z - CapsuleHalfHeight, AimPoint))
		{
			AimPoint += Chest;
		}
	}
}

void ARPGMageCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (!Health->IsAlive())
	{
		return;
	}
	RPGTerrain::Rescue(*this);
	UpdateAim();
	TickRoll(DeltaSeconds);
	const double Now = GetWorld()->GetTimeSeconds();
	StillSince = Roll.bActive || bCarried || GetVelocity().Size2D() > 30.0 ? Now : StillSince;
	if (bKneels && !Health->IsBroken())
	{
		StandUp();
	}
	if (CommittedUntil > 0.0 && Now >= CommittedUntil)
	{
		CommittedUntil = -1000.0;
		ApplyStats();
	}
	if (Now < DashWantedUntil && IsDashReady())
	{
		BeginRoll();
	}

	if (FaceAimUntil > 0.f)
	{
		if (GetWorld()->GetTimeSeconds() < FaceAimUntil)
		{
			SetActorRotation((FaceDirection.IsZero() ? GetAimDirection() : FaceDirection).Rotation());
		}
		else
		{
			FaceAimUntil = 0.f;
			GetCharacterMovement()->bOrientRotationToMovement = true;
		}
	}
}

void ARPGMageCharacter::HandleDamaged(const FRPGDamageInfo& Info, float Applied)
{
	Visual->HitFlash(1.f);
	const float Now = GetWorld()->GetTimeSeconds();
	if (Info.SourceTeam == ERPGTeam::Enemy && !(IsStriking() && Stats->HasPerk(ERPGPerk::Unshaken)))
	{
		Health->WearPosture(PosturePerLife * Applied / FMath::Max(1.f, Health->GetMaxHealth()) / FMath::Max(0.2f, 1.f + Stats->GetStat(ERPGStat::Poise)));
	}
	if (!Info.Knockback.IsNearlyZero() && Now >= NextPushTime)
	{
		NextPushTime = Now + PushInterval;
		// Caught in the open part of it.
		EndRoll();
		LaunchCharacter(Info.Knockback, true, false);
	}
	// Not for the price of a blood wand, which must not buy safety. The dead need none.
	if (Info.SourceTeam == ERPGTeam::Enemy && Health->IsAlive())
	{
		Protect(HitMercy);
	}
}

void ARPGMageCharacter::HandleDeath(const FRPGDamageInfo& Info)
{
	EndRoll();
	StandUp();
	DashWantedUntil = -1000.0;
	Visual->PlayAction(TEXT("Death"), 0.8f);
	GetCharacterMovement()->DisableMovement();
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		DisableInput(PC);
	}
	GetWorldTimerManager().SetTimer(RespawnTimer, this, &ARPGMageCharacter::Respawn, RespawnDelay, false);
}

void ARPGMageCharacter::Respawn()
{
	GetCharacterMovement()->StopMovementImmediately();
	if (!TeleportTo(SpawnLocation, FRotator::ZeroRotator))
	{
		// Someone stands there. Coming back to life among them would be worse than pushing them aside.
		SetActorLocation(SpawnLocation, false, nullptr, ETeleportType::TeleportPhysics);
	}
	Visual->ResetActions();
	bCarried = false;
	CommittedUntil = -1000.0;
	Health->InitHealth(Stats->GetStat(ERPGStat::MaxHealth));
	Stats->ResetResource();
	Stats->Rest();
	ApplyStats();
	GetCharacterMovement()->SetMovementMode(MOVE_Walking);
	Protect(RespawnMercy);
	if (APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		EnableInput(PC);
	}
}
