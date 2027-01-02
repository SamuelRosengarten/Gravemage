#include "Classes/RPGClassArtComponent.h"

#include "Classes/RPGClassArt.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Engine/World.h"
#include "EnhancedActionKeyMapping.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputLibrary.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "FX/RPGFXBlow.h"
#include "Magic/RPGMeleeComponent.h"
#include "Player/RPGClassComponent.h"
#include "Player/RPGMageCharacter.h"
#include "RPG.h"

namespace RPGClassArtTuning
{
	/** A key that is pressed this much too early is not lost. As for blows, see RPGWandBeltComponent.cpp. */
	constexpr double BufferSeconds = 0.7;
}

URPGClassArtComponent::URPGClassArtComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void URPGClassArtComponent::BeginPlay()
{
	Super::BeginPlay();
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		DamageHandle = Events->OnDamageDealt.AddUObject(this, &URPGClassArtComponent::HandleDamageDealt);
		KillHandle = Events->OnEnemyKilled.AddUObject(this, &URPGClassArtComponent::HandleKill);
	}
	if (URPGHealthComponent* Health = URPGHealthComponent::Find(GetOwner()))
	{
		Health->OnDamaged.AddWeakLambda(this, [this](const FRPGDamageInfo& Info, float Applied)
		{
			if (Art)
			{
				Art->OnHurt(Info, Applied);
			}
		});
		Health->OnFilterDamage.AddWeakLambda(this, [this](const FRPGDamageInfo& Info, float& Amount)
		{
			if (Art)
			{
				Art->OnFilterHurt(Info, Amount);
			}
		});
	}
	if (URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner()))
	{
		Stats->OnRested.AddWeakLambda(this, [this]()
		{
			if (Art)
			{
				Art->OnRest();
			}
		});
	}
	if (ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner()))
	{
		Player->OnDash.AddWeakLambda(this, [this]()
		{
			if (Art)
			{
				Art->OnRoll();
			}
		});
	}
	RPGKeys::OnChanged().AddUObject(this, &URPGClassArtComponent::RemapKeys);
}

void URPGClassArtComponent::EndPlay(const EEndPlayReason::Type Reason)
{
	if (Art)
	{
		Art->End();
		Art = nullptr;
	}
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnDamageDealt.Remove(DamageHandle);
		Events->OnEnemyKilled.Remove(KillHandle);
	}
	RPGKeys::OnChanged().RemoveAll(this);
	Super::EndPlay(Reason);
}

URPGClassComponent* URPGClassArtComponent::GetState() const
{
	return GetOwner() ? GetOwner()->FindComponentByClass<URPGClassComponent>() : nullptr;
}

void URPGClassArtComponent::Rebuild()
{
	if (Art)
	{
		Art->End();
		Art = nullptr;
	}
	bHeld = false;
	ReadyAt = 0.0;
	WantedUntil = -1000.0;
	Path = NAME_None;
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGArtRow* Row = Data ? Data->FindArt(ClassId, ERPGArtKind::Art) : nullptr;
	UClass* Type = Row ? FindObject<UClass>(nullptr, *FString::Printf(TEXT("/Script/RPG.RPGArt%s"), *ClassId.ToString())) : nullptr;
	if (Type && Type->IsChildOf(URPGClassArt::StaticClass()))
	{
		Art = NewObject<URPGClassArt>(this, Type);
		Art->Row = *Row;
		Art->Begin();
	}
}

void URPGClassArtComponent::ApplyPath(FName PathId)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGArtRow* Row = Data ? Data->FindArtRow(PathId) : nullptr;
	const bool bFits = Row && Row->Kind == ERPGArtKind::Path && Row->ClassId == ClassId;
	Path = bFits ? PathId : FName();
	if (Art)
	{
		Art->Path = Path;
		Art->PathRow = bFits ? *Row : FRPGArtRow();
		Art->BeginPath(Path);
	}
	ArtChanged.Broadcast();
}

TArray<FName> URPGClassArtComponent::GetPaths() const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	return Data ? Data->ListPaths(ClassId) : TArray<FName>();
}

bool URPGClassArtComponent::ChoosePath(FName PathId)
{
	// Only at a watchfire.
	for (UActorComponent* Component : GetOwner()->GetComponents())
	{
		if (const IRPGFireSource* Fire = Cast<IRPGFireSource>(Component))
		{
			return Fire->GetFireView().bAtFire && TakePath(PathId);
		}
	}
	return false;
}

bool URPGClassArtComponent::TakePath(FName PathId)
{
	URPGClassComponent* State = GetState();
	if (!State || !State->AreArtPathsOpen() || PathId == Path || (!PathId.IsNone() && !GetPaths().Contains(PathId)))
	{
		return false;
	}
	KnownPath = PathId;
	State->SetArtPath(PathId);
	ApplyPath(PathId);
	UE_LOG(LogRPG, Log, TEXT("Art: the player follows the path %s"), *PathId.ToString());
	return true;
}

void URPGClassArtComponent::OpenPaths()
{
	if (URPGClassComponent* State = GetState())
	{
		State->OpenArtPaths();
	}
}

FRPGArtView URPGClassArtComponent::GetArt() const
{
	FRPGArtView View;
	if (!Art)
	{
		return View;
	}
	View.ArtId = Art->Row.Id;
	View.Path = Path;
	const URPGClassComponent* State = GetState();
	View.bPathsOpen = State && State->AreArtPathsOpen();
	View.Cost = Art->Row.Cost;
	View.RefusedAt = RefusedAt;
	const double Now = GetWorld()->GetTimeSeconds();
	const float Cooldown = Art->GetCooldown();
	View.Cooldown = Cooldown > 0.f && !Art->GoesOn() ? FMath::Clamp(static_cast<float>(ReadyAt - Now) / Cooldown, 0.f, 1.f) : 0.f;
	View.bHeld = bHeld;
	Art->Describe(View);
	return View;
}

void URPGClassArtComponent::Press()
{
	bKeyDown = true;
	WantedUntil = GetWorld()->GetTimeSeconds() + RPGClassArtTuning::BufferSeconds;
	TryPress();
}

void URPGClassArtComponent::Refuse()
{
	WantedUntil = -1000.0;
	RefusedAt = GetWorld()->GetRealTimeSeconds();
	URPGEventSubsystem::PlayCue(this, TEXT("Denied"));
}

void URPGClassArtComponent::TryPress()
{
	const ARPGMageCharacter* Player = Cast<ARPGMageCharacter>(GetOwner());
	URPGStatsComponent* Stats = URPGStatsComponent::Find(GetOwner());
	const double Now = GetWorld()->GetTimeSeconds();
	if (!Art || bHeld || !Player || !Stats || !Player->GetHealth()->IsAlive())
	{
		WantedUntil = -1000.0;
		return;
	}
	const URPGMeleeComponent* Melee = Player->FindComponentByClass<URPGMeleeComponent>();
	const bool bHandsFull = Player->IsHindered() || (Melee && Melee->IsCarried()) || (Art->WaitsForHands() && (Player->IsStriking() || Player->IsRolling()));
	const bool bGoesOn = Art->GoesOn();
	const float Price = bGoesOn ? 0.f : Stats->GetPrice(Art->Row.Cost);
	if (bHandsFull || (!bGoesOn && Now < ReadyAt))
	{
		// Asked again in every frame, until the key is forgotten.
		if (Now >= WantedUntil || (!bGoesOn && WantedUntil < ReadyAt))
		{
			UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Art: refused, hindered %d, striking %d, rolling %d, ready in %.2f s"), Player->IsHindered(), Player->IsStriking(),
				Player->IsRolling(), ReadyAt - Now);
			Refuse();
		}
		return;
	}
	WantedUntil = -1000.0;
	if (Stats->GetMana() < Price || !Art->Press())
	{
		UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Art: refused by itself, or %.0f is too little to pay %.0f"), Stats->GetMana(), Price);
		Refuse();
		return;
	}
	UE_CLOG(RPGCombatTrace::IsOn(), LogRPG, Display, TEXT("Art: begins"));
	bHeld = true;
	HeldSince = Now;
	if (!bGoesOn)
	{
		ReadyAt = Now + Art->GetCooldown();
		if (Price > 0.f)
		{
			Stats->TrySpendMana(Price);
		}
	}
	UE_LOG(LogRPG, Verbose, TEXT("Art: %s"), *Art->Row.Id.ToString());
	ArtChanged.Broadcast();
	if (!bKeyDown)
	{
		// The finger was quicker than the hands.
		bHeld = false;
		Art->Release(0.f);
	}
}

void URPGClassArtComponent::Release()
{
	bKeyDown = false;
	if (bHeld)
	{
		bHeld = false;
		if (Art)
		{
			Art->Release(static_cast<float>(GetWorld()->GetTimeSeconds() - HeldSince));
		}
	}
}

void URPGClassArtComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const URPGClassComponent* State = GetState();
	const FName Wanted = State ? State->GetClassId() : FName();
	const bool bOtherClass = Wanted != ClassId;
	if (bOtherClass)
	{
		ClassId = Wanted;
		Rebuild();
	}
	if (State && (bOtherClass || State->GetArtPath() != KnownPath))
	{
		KnownPath = State->GetArtPath();
		ApplyPath(KnownPath);
	}
	if (State && State->AreArtPathsOpen() != bKnownOpen)
	{
		bKnownOpen = !bKnownOpen;
		ArtChanged.Broadcast();
	}
	if (WantedUntil > 0.0)
	{
		TryPress();
	}
	if (Art)
	{
		Art->Tick(DeltaTime);
	}
}

void URPGClassArtComponent::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	if (Art && Victim && Victim != GetOwner() && Info.Instigator.Get() == GetOwner())
	{
		Art->OnBlow(*Victim, Info, Applied);
	}
}

void URPGClassArtComponent::HandleKill(const FRPGEnemyKilledEvent& Event)
{
	if (Art)
	{
		Art->OnKill(Event);
	}
}

void URPGClassArtComponent::SetupPlayerInput(UEnhancedInputComponent& Input, UInputMappingContext& Context)
{
	if (!ArtAction)
	{
		ArtAction = NewObject<UInputAction>(this, TEXT("IA_Art"));
		ArtAction->ValueType = EInputActionValueType::Boolean;
	}
	MappedContext = &Context;
	RemapKeys();
	Input.BindAction(ArtAction, ETriggerEvent::Started, this, &URPGClassArtComponent::Press);
	Input.BindAction(ArtAction, ETriggerEvent::Completed, this, &URPGClassArtComponent::Release);
	Input.BindAction(ArtAction, ETriggerEvent::Canceled, this, &URPGClassArtComponent::Release);
}

void URPGClassArtComponent::RemapKeys()
{
	UInputMappingContext* Context = MappedContext.Get();
	if (!Context || !ArtAction)
	{
		return;
	}
	Context->UnmapAllKeysFromAction(ArtAction);
	for (const FKey& Key : { RPGKeys::GetKey(ERPGAction::Art), RPGKeys::GetPad(ERPGAction::Art) })
	{
		if (Key.IsValid())
		{
			Context->MapKey(ArtAction, Key);
		}
	}
	UEnhancedInputLibrary::RequestRebuildControlMappingsUsingContext(Context);
}

#if !UE_BUILD_SHIPPING
namespace
{
	FAutoConsoleCommandWithWorldAndArgs ArtCommand(TEXT("rpg.Art"), TEXT("rpg.Art <press|release|path Id|open>. The art of the class, as its key would. The path None is the plain art"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const APlayerController* PC = World ? World->GetFirstPlayerController() : nullptr;
			URPGClassArtComponent* Host = PC && PC->GetPawn() ? PC->GetPawn()->FindComponentByClass<URPGClassArtComponent>() : nullptr;
			if (!Host || Args.IsEmpty())
			{
				return;
			}
			if (Args[0] == TEXT("press"))
			{
				Host->Press();
			}
			else if (Args[0] == TEXT("release"))
			{
				Host->Release();
			}
			else if (Args[0] == TEXT("open"))
			{
				Host->OpenPaths();
			}
			else if (Args[0] == TEXT("path") && Args.Num() > 1)
			{
				Host->OpenPaths();
				Host->TakePath(FName(*Args[1]));
			}
			const FRPGArtView View = Host->GetArt();
			UE_LOG(LogRPG, Display, TEXT("Art: %s, path %s, gathered %d of %d, charge %.2f, cooldown %.2f, %s%s"), *View.ArtId.ToString(), *View.Path.ToString(), View.Gathered, View.Most,
				View.Charge, View.Cooldown, *View.Words, View.bPrimed ? TEXT(", primed") : TEXT(""));
		}));
}
#endif
