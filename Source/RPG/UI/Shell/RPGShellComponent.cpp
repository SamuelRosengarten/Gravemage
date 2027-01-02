#include "UI/Shell/RPGShellComponent.h"
#include "UI/Fire/SRPGArtScreen.h"
#include "UI/Fire/SRPGWatchfireScreen.h"
#include "UI/Map/SRPGMapScreen.h"
#include "UI/Map/SRPGWorldMapScreen.h"
#include "UI/Tree/SRPGClassScreen.h"
#include "UI/Tree/SRPGUpgradeScreen.h"
#include "Loot/RPGSaveGame.h"

#include "Core/RPGDataSubsystem.h"
#include "Core/RPGKeys.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/Console.h"
#include "Engine/GameViewportClient.h"
#include "Engine/World.h"
#include "Forge/SRPGForgePanel.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Graphics/RPGGraphicsComponent.h"
#include "Graphics/RPGSettings.h"
#include "HAL/IConsoleManager.h"
#include "InputCoreTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Loot/RPGInventoryComponent.h"
#include "RPG.h"
#include "Styling/CoreStyle.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/SRPGMenuScreens.h"
#include "UI/Art/SRPGSettingsScreen.h"
#include "UI/RPGHUD.h"
#include "UI/Shell/RPGShellSubsystem.h"
#include "Widgets/Images/SImage.h"

#define LOCTEXT_NAMESPACE "RPGShell"

namespace RPGShellTuning
{
	constexpr int32 MenuZOrder = 50;
	constexpr int32 FadeZOrder = 200;
	/** Time for the loot of the boss. */
	constexpr float EndDelay = 12.f;
	/** Before the last area starts over in endless play. */
	constexpr float RestartDelay = 14.f;
	constexpr float SaveInterval = 30.f;
	constexpr float StickThreshold = 0.35f;
}

/**
 * Sees every key before the game and the widgets, whatever has the focus. Handles only what must always work: Escape, the menu
 * button, and which device the player uses.
 */
class FRPGShellInput : public IInputProcessor
{
public:
	explicit FRPGShellInput(URPGShellComponent& InShell) : Shell(&InShell) {}

	virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}

	virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
	{
		URPGShellComponent* Target = Shell.Get();
		if (!Target || !Target->WantsInput())
		{
			return false;
		}
		const FKey Key = InKeyEvent.GetKey();
		Target->NoteDevice(Key.IsGamepadKey());
		// Before everything else, so that Escape and the back button can be heard while a key is chosen.
		if (Target->CaptureKey(Key, InKeyEvent.IsRepeat()))
		{
			return true;
		}
		if (InKeyEvent.IsRepeat())
		{
			return false;
		}
		if (Key == EKeys::Escape || Key == EKeys::Gamepad_Special_Right)
		{
			// In the editor Escape ends the session, as everywhere else.
			const UWorld* World = Target->GetWorld();
			return (Key != EKeys::Escape || World->WorldType == EWorldType::Game) && Target->HandleBack(true);
		}
		if (Target->HandleActionKey(Key))
		{
			return true;
		}
		return Key == EKeys::Gamepad_FaceButton_Right && Target->HandleBack(false);
	}

	virtual bool HandleAnalogInputEvent(FSlateApplication& SlateApp, const FAnalogInputEvent& InAnalogInputEvent) override
	{
		URPGShellComponent* Target = Shell.Get();
		if (Target && FMath::Abs(InAnalogInputEvent.GetAnalogValue()) > RPGShellTuning::StickThreshold && InAnalogInputEvent.GetKey().IsGamepadKey())
		{
			Target->NoteDevice(true);
		}
		return false;
	}

	virtual bool HandleMouseMoveEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
	{
		URPGShellComponent* Target = Shell.Get();
		// Slate also sends moves of zero length when widgets change.
		if (Target && MouseEvent.GetCursorDelta().SizeSquared() > 4.0)
		{
			Target->NoteDevice(false);
		}
		return false;
	}

	virtual bool HandleMouseButtonDownEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
	{
		return HandleMouseButton(MouseEvent);
	}

	/** A quick second click arrives as this. */
	virtual bool HandleMouseButtonDoubleClickEvent(FSlateApplication& SlateApp, const FPointerEvent& MouseEvent) override
	{
		return HandleMouseButton(MouseEvent);
	}

	virtual const TCHAR* GetDebugName() const override { return TEXT("RPGShell"); }

private:
	bool HandleMouseButton(const FPointerEvent& MouseEvent)
	{
		URPGShellComponent* Target = Shell.Get();
		if (!Target)
		{
			return false;
		}
		Target->NoteDevice(false);
		const FKey Button = MouseEvent.GetEffectingButton();
		return Target->WantsInput() && (Target->CaptureKey(Button, false) || Target->HandleActionKey(Button));
	}

	TWeakObjectPtr<URPGShellComponent> Shell;
};

namespace RPGShellCommands
{
	URPGShellComponent* Find(const UWorld* World)
	{
		const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
		const AHUD* HUD = Player ? Player->GetHUD() : nullptr;
		return HUD ? HUD->FindComponentByClass<URPGShellComponent>() : nullptr;
	}

	void Run(UWorld* World, TFunctionRef<void(URPGShellComponent&)> Action)
	{
		if (URPGShellComponent* Shell = Find(World))
		{
			Action(*Shell);
		}
	}

	FAutoConsoleCommandWithWorldAndArgs TitleCommand(TEXT("rpg.Title"),
		TEXT("Goes to the title screen. During a test script it is laid over the running game, because a reload would start the script again"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.GoToTitle(URPGSettings::IsScripted()); });
		}));

	FAutoConsoleCommandWithWorldAndArgs NewGameCommand(TEXT("rpg.NewGame"), TEXT("The same as New game on the title screen, without the question. Wipes the character"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.BeginNewGame(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs PauseCommand(TEXT("rpg.Pause"), TEXT("The same as Escape"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.HandleBack(true); });
		}));

	FAutoConsoleCommandWithWorldAndArgs SettingsCommand(TEXT("rpg.Settings"), TEXT("rpg.Settings [Page]. Opens the settings, page 0 to 4"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			const int32 Page = Args.Num() > 0 ? FCString::Atoi(*Args[0]) : 0;
			Run(World, [Page](URPGShellComponent& Shell) { Shell.OpenPause(); Shell.OpenSettings(Page); });
		}));

	FAutoConsoleCommandWithWorldAndArgs MapCommand(TEXT("rpg.Map"), TEXT("The same as the map key"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenMap(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs FireCommand(TEXT("rpg.Watchfire"), TEXT("The same as Enter at a watchfire"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenFire(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs ArtPathsCommand(TEXT("rpg.ArtPaths"), TEXT("The paths of the class's art, wherever the player is. They can only be chosen at a watchfire"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenArt(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs TreeCommand(TEXT("rpg.Tree"), TEXT("The same as the upgrades key"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenTree(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs ClassesCommand(TEXT("rpg.Classes"), TEXT("The choice of a class, over the title"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenClasses(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs CreditsCommand(TEXT("rpg.Credits"), TEXT("Shows the credits, over the title or another menu"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenCredits(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs EndingCommand(TEXT("rpg.Ending"), TEXT("Shows the end of the demo"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.ShowEnding(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs HintsCommand(TEXT("rpg.ResetHints"), TEXT("Shows all hints again"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.ResetHints(); });
		}));
}

// --- Life ------------------------------------------------------------------------------------------------------------

URPGShellComponent::URPGShellComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bTickEvenWhenPaused = true;
}

void URPGShellComponent::BeginPlay()
{
	Super::BeginPlay();

	const APlayerController* Player = GetPlayer();
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (!Viewport || !Player || !Player->IsLocalController() || !FSlateApplication::IsInitialized())
	{
		SetComponentTickEnabled(false);
		return;
	}
	LastRealTime = GetWorld()->GetRealTimeSeconds();

	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.AddUObject(this, &URPGShellComponent::HandleEnemyKilled);
		Events->OnDamageDealt.AddUObject(this, &URPGShellComponent::HandleDamageDealt);
		Events->OnZoneEntered.AddUObject(this, &URPGShellComponent::HandleZoneEntered);
		Events->OnItemPickedUp.AddUObject(this, &URPGShellComponent::HandleItemPickedUp);
		Events->OnSoundCue.AddUObject(this, &URPGShellComponent::HandleSoundCue);
	}

	const TWeakObjectPtr<URPGShellComponent> WeakThis(this);
	Fade = SNew(SImage)
		.Visibility(TAttribute<EVisibility>::CreateLambda([WeakThis]()
		{
			return WeakThis.IsValid() && WeakThis->FadeAlpha > 0.f ? EVisibility::HitTestInvisible : EVisibility::Collapsed;
		}))
		.Image(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.ColorAndOpacity(TAttribute<FSlateColor>::CreateLambda([WeakThis]()
		{
			return FSlateColor(FLinearColor(0.f, 0.f, 0.f, WeakThis.IsValid() ? FMath::Clamp(WeakThis->FadeAlpha, 0.f, 1.f) : 0.f));
		}));
	Viewport->AddViewportWidgetContent(Fade.ToSharedRef(), RPGShellTuning::FadeZOrder);

	Input = MakeShared<FRPGShellInput>(*this);
	FSlateApplication::Get().RegisterInputPreProcessor(Input);

	const URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this);
	if (Shell && Shell->ShouldShowTitle())
	{
		OpenTitle();
		FadeIn(1.4f);
	}
	else if (URPGSettings::IsScripted())
	{
		// Test runs begin at once and look the same every time.
		FadeAlpha = 0.f;
	}
	else
	{
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
		{
			Events->OnTitleScreen.Broadcast(false);
		}
		FadeIn(1.6f);
	}
}

void URPGShellComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnEnemyKilled.RemoveAll(this);
		Events->OnDamageDealt.RemoveAll(this);
		Events->OnZoneEntered.RemoveAll(this);
		Events->OnItemPickedUp.RemoveAll(this);
		Events->OnSoundCue.RemoveAll(this);
	}
	if (Input.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(Input);
	}
	Input.Reset();
	AfterFade.Reset();

	// The viewport outlives the world, so nothing may stay behind in it.
	SetWorldVisible(true);
	if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		for (const TSharedRef<SRPGMenuScreen>& Screen : Screens)
		{
			Viewport->RemoveViewportWidgetContent(Screen);
		}
		if (Fade.IsValid())
		{
			Viewport->RemoveViewportWidgetContent(Fade.ToSharedRef());
		}
	}
	Screens.Reset();
	Fade.Reset();
	URPGRunRecord::Get().Save();

	Super::EndPlay(EndPlayReason);
}

APlayerController* URPGShellComponent::GetPlayer() const
{
	const AHUD* HUD = Cast<AHUD>(GetOwner());
	return HUD ? HUD->GetOwningPlayerController() : nullptr;
}

APawn* URPGShellComponent::GetPlayerPawn() const
{
	const APlayerController* Player = GetPlayer();
	return Player ? Player->GetPawn() : nullptr;
}

URPGInventoryComponent* URPGShellComponent::GetInventory() const
{
	const APawn* Pawn = GetPlayerPawn();
	return Pawn ? Pawn->FindComponentByClass<URPGInventoryComponent>() : nullptr;
}

URPGGraphicsComponent* URPGShellComponent::GetGraphics() const
{
	const APawn* Pawn = GetPlayerPawn();
	return Pawn ? Pawn->FindComponentByClass<URPGGraphicsComponent>() : nullptr;
}

bool URPGShellComponent::IsCoveringGame() const
{
	return Base == EScreen::Title || Base == EScreen::Ending;
}

bool URPGShellComponent::IsUsingGamepad() const
{
	const URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this);
	return Shell && Shell->bUsingGamepad;
}

void URPGShellComponent::NoteDevice(bool bGamepad)
{
	if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
	{
		Shell->bUsingGamepad = bGamepad;
	}
}

// --- Menus -----------------------------------------------------------------------------------------------------------

void URPGShellComponent::PushScreen(const TSharedRef<SRPGMenuScreen>& Screen)
{
	UGameViewportClient* Viewport = GetWorld()->GetGameViewport();
	if (!Viewport)
	{
		return;
	}
	if (Screens.Num() > 0)
	{
		Screens.Last()->SetCovered(true);
		Screens.Last()->SetVisibility(EVisibility::HitTestInvisible);
	}
	Screen->SetSoundContext(this);
	Viewport->AddViewportWidgetContent(Screen, RPGShellTuning::MenuZOrder + Screens.Num());
	Screens.Add(Screen);
	// Photo mode has a pause of its own, and ends with it.
	if (URPGGraphicsComponent* Graphics = GetGraphics())
	{
		Graphics->SetPhotoMode(false);
	}
	UGameplayStatics::SetGamePaused(this, true);
	ApplyInput();
}

void URPGShellComponent::PopScreen()
{
	if (Screens.IsEmpty())
	{
		return;
	}
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		Viewport->RemoveViewportWidgetContent(Screens.Last());
	}
	Screens.Pop();
	if (Screens.Num() > 0)
	{
		Screens.Last()->SetCovered(false);
		Screens.Last()->SetVisibility(EVisibility::Visible);
		ApplyInput();
	}
	else
	{
		CloseScreens();
	}
}

void URPGShellComponent::CloseScreens()
{
	if (UGameViewportClient* Viewport = GetWorld()->GetGameViewport())
	{
		for (const TSharedRef<SRPGMenuScreen>& Screen : Screens)
		{
			Viewport->RemoveViewportWidgetContent(Screen);
		}
	}
	Screens.Reset();
	Base = EScreen::None;
	SetWorldVisible(true);
	UGameplayStatics::SetGamePaused(this, false);
	ApplyInput();
}

void URPGShellComponent::ApplyInput()
{
	APlayerController* Player = GetPlayer();
	if (!Player)
	{
		return;
	}
	if (Screens.Num() > 0)
	{
		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(Screens.Last());
		Player->SetInputMode(Mode);
	}
	else
	{
		// The same mode as ARPGMageCharacter::BeginPlay.
		FInputModeGameAndUI Mode;
		Mode.SetHideCursorDuringCapture(false);
		Mode.SetLockMouseToViewportBehavior(EMouseLockMode::LockOnCapture);
		Player->SetInputMode(Mode);
	}
	Player->SetShowMouseCursor(true);
	// A key that goes down in one mode and up in the other would stay pressed.
	Player->FlushPressedKeys();
}

void URPGShellComponent::SetWorldVisible(bool bVisible) const
{
	if (UGameViewportClient* Viewport = GetWorld() ? GetWorld()->GetGameViewport() : nullptr)
	{
		Viewport->bDisableWorldRendering = !bVisible;
	}
}

bool URPGShellComponent::WantsInput() const
{
	const UWorld* World = GetWorld();
	const UGameViewportClient* Viewport = World ? World->GetGameViewport() : nullptr;
	const bool bConsole = Viewport && Viewport->ViewportConsole && Viewport->ViewportConsole->ConsoleActive();
	return Viewport && !bConsole && FSlateApplication::Get().IsActive();
}

bool URPGShellComponent::CaptureKey(const FKey& Key, bool bRepeat)
{
	const TSharedPtr<SRPGSettingsScreen> Screen = Settings.Pin();
	if (!Screen || Screens.IsEmpty() || &Screens.Last().Get() != Screen.Get() || !Screen->IsWaitingForKey())
	{
		return false;
	}
	// A held key, such as the Enter that started the wait, is swallowed.
	if (!bRepeat)
	{
		Screen->CaptureKey(Key);
	}
	return true;
}

bool URPGShellComponent::HandleActionKey(const FKey& Key)
{
	// While a menu or a window is open, the keys that steer it are never anything else.
	const URPGInventoryComponent* Inventory = GetInventory();
	const bool bWindow = Screens.Num() > 0 || (Inventory && (Inventory->IsInventoryOpen() || Inventory->IsCraftingOpen()));
	if (bWindow && RPGKeys::IsMenuKey(Key))
	{
		return false;
	}
	// Tab and the shoulders turn the altarpiece.
	const TOptional<ERPGWing> Wing = GetWing();
	if (Wing.IsSet() && (Key == EKeys::Tab || Key == EKeys::Gamepad_LeftShoulder || Key == EKeys::Gamepad_RightShoulder))
	{
		const bool bBack = Key == EKeys::Gamepad_LeftShoulder || (Key == EKeys::Tab && FSlateApplication::Get().GetModifierKeys().IsShiftDown());
		return TurnTo(RPGAltar::GetNext(Wing.GetValue(), bBack ? -1 : 1));
	}
	// Fixed, like Escape: both steer menus and do nothing while none is open.
	if (!bWindow && (Key == EKeys::Enter || Key == EKeys::Gamepad_DPad_Up))
	{
		return OpenFire();
	}
	const bool bMap = RPGKeys::Matches(ERPGAction::Map, Key);
	if (!bMap && !RPGKeys::Matches(ERPGAction::Upgrades, Key))
	{
		return false;
	}
	// The same key again closes the screen.
	const TSharedPtr<SRPGMenuScreen> Own = bMap ? Map.Pin() : Tree.Pin();
	if (Own && Screens.Num() > 0 && Screens.Last() == Own)
	{
		return HandleBack(true);
	}
	return bMap ? OpenMap() : OpenTree();
}

TOptional<ERPGWing> URPGShellComponent::GetWing() const
{
	if (Screens.Num() > 0)
	{
		const TSharedPtr<SRPGMenuScreen> Last = Screens.Last();
		return Last == Map.Pin() ? TOptional<ERPGWing>(ERPGWing::Map) : Last == Tree.Pin() ? TOptional<ERPGWing>(ERPGWing::Tree) : TOptional<ERPGWing>();
	}
	const URPGInventoryComponent* Inventory = GetInventory();
	return Inventory && Inventory->IsInventoryOpen() ? TOptional<ERPGWing>(ERPGWing::Character)
		: Inventory && Inventory->IsCraftingOpen() ? TOptional<ERPGWing>(SRPGForgePanel::IsBookShown() ? ERPGWing::Book : ERPGWing::Forge) : TOptional<ERPGWing>();
}

bool URPGShellComponent::TurnTo(ERPGWing Wing)
{
	const TOptional<ERPGWing> Now = GetWing();
	URPGInventoryComponent* Inventory = GetInventory();
	if (!Now.IsSet() || AfterFade || !Inventory)
	{
		return false;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("WingTurn"));
	// The book lies in the smithy: both wings are one window.
	const auto IsSmithy = [](ERPGWing Which) { return Which == ERPGWing::Forge || Which == ERPGWing::Book; };
	if (Now.GetValue() == Wing || (IsSmithy(Wing) && !Inventory->CanChangeWands(true)))
	{
		return true;
	}
	if (IsSmithy(Wing) && IsSmithy(Now.GetValue()))
	{
		SRPGForgePanel::ShowBook(Wing == ERPGWing::Book);
		return true;
	}
	const bool bScreen = Wing == ERPGWing::Map || Wing == ERPGWing::Tree;
	if (Screens.Num() > 1 && bScreen)
	{
		// What lies below, as the pause menu, stays.
		PopScreen();
	}
	else if (Screens.Num() > 0)
	{
		CloseScreens();
	}
	Inventory->CloseInventory();
	switch (Wing)
	{
	case ERPGWing::Map: return OpenMap();
	case ERPGWing::Tree: return OpenTree();
	case ERPGWing::Forge:
	case ERPGWing::Book:
		Inventory->ToggleCrafting();
		SRPGForgePanel::ShowBook(Wing == ERPGWing::Book && Inventory->IsCraftingOpen());
		return true;
	default: Inventory->ToggleInventory(); return true;
	}
}

URPGShellComponent* URPGShellComponent::Find(const UObject* Context)
{
	const UWorld* World = Context ? Context->GetWorld() : nullptr;
	const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
	const AHUD* Hud = Player ? Player->GetHUD() : nullptr;
	return Hud ? Hud->FindComponentByClass<URPGShellComponent>() : nullptr;
}

void URPGShellComponent::Turn(const UObject* Context, ERPGWing Wing)
{
	if (URPGShellComponent* Shell = Find(Context))
	{
		Shell->TurnTo(Wing);
	}
}

bool URPGShellComponent::UsesPad(const UObject* Context)
{
	const URPGShellComponent* Shell = Find(Context);
	return Shell && Shell->IsUsingGamepad();
}

bool URPGShellComponent::HandleBack(bool bFromMenuButton)
{
	if (AfterFade)
	{
		// Something is already on its way.
		return Screens.Num() > 0;
	}
	if (Screens.Num() > 1)
	{
		URPGEventSubsystem::PlayCue(this, TEXT("MenuClose"));
		PopScreen();
		return true;
	}
	if (Screens.Num() == 1)
	{
		if (Base == EScreen::Pause)
		{
			URPGEventSubsystem::PlayCue(this, TEXT("MenuClose"));
			CloseScreens();
		}
		return true;
	}

	URPGGraphicsComponent* Graphics = GetGraphics();
	URPGInventoryComponent* Inventory = GetInventory();
	const bool bWindowOpen = Inventory && (Inventory->IsInventoryOpen() || Inventory->IsCraftingOpen());
	if (bWindowOpen)
	{
		Inventory->CloseInventory();
		URPGEventSubsystem::PlayCue(this, TEXT("MenuClose"));
		return true;
	}
	if (!bFromMenuButton)
	{
		// The back button is an attack while nothing is open.
		return false;
	}
	if (Graphics && Graphics->IsPhotoMode())
	{
		Graphics->SetPhotoMode(false);
		return true;
	}
	OpenPause();
	return true;
}

void URPGShellComponent::OpenPause()
{
	URPGGraphicsComponent* Graphics = GetGraphics();
	if (Screens.Num() > 0 || AfterFade || (Graphics && Graphics->IsPhotoMode()))
	{
		return;
	}
	if (URPGInventoryComponent* Inventory = GetInventory())
	{
		Inventory->CloseInventory();
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	Base = EScreen::Pause;
	PushScreen(SNew(SRPGPauseMenu)
		.OnResume(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); }))
		.OnMap(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenMap(); }))
		.OnUpgrades(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenTree(); }))
		.OnSettings(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenSettings(); }))
		.OnTitleScreen(FSimpleDelegate::CreateWeakLambda(this, [this]() { GoToTitle(false); }))
		.OnQuit(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::Quit)));
	URPGRunRecord::Get().Save();
}

void URPGShellComponent::OpenSettings(int32 Page)
{
	if (Screens.IsEmpty() || Settings.IsValid())
	{
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	const TSharedRef<SRPGSettingsScreen> Screen = SNew(SRPGSettingsScreen)
		.World(GetWorld())
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); }))
		.OnHintsReset(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::ResetHints));
	Screen->ShowPage(Page);
	Settings = Screen;
	PushScreen(Screen);
}

bool URPGShellComponent::OpenMap()
{
	URPGGraphicsComponent* Graphics = GetGraphics();
	const TSharedPtr<SRPGMenuScreen> Open = Map.Pin();
	// Over the running game or the pause menu, never over the title or another menu.
	const bool bRoom = Screens.IsEmpty() || (Screens.Num() == 1 && Base == EScreen::Pause && Screens[0] != Open && Screens[0] != Tree.Pin());
	if (AfterFade || !bRoom || (Graphics && Graphics->IsPhotoMode()))
	{
		return false;
	}
	if (Screens.IsEmpty())
	{
		if (URPGInventoryComponent* Inventory = GetInventory())
		{
			Inventory->CloseInventory();
		}
		Base = EScreen::Pause;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	const FSimpleDelegate Back = FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); });
	const FSimpleDelegate Travelled = FSimpleDelegate::CreateWeakLambda(this, [this]() { CloseScreens(); });
	TSharedPtr<SRPGMenuScreen> Screen;
	if (SRPGWorldMapScreen::HasMap(GetWorld()))
	{
		Screen = SNew(SRPGWorldMapScreen).World(GetWorld()).OnBack(Back).OnTravelled(Travelled);
	}
	else
	{
		Screen = SNew(SRPGMapScreen).World(GetWorld()).CurrentZone(ZoneId).OnBack(Back).OnTravelled(Travelled);
	}
	Map = Screen;
	PushScreen(Screen.ToSharedRef());
	return true;
}

bool URPGShellComponent::OpenFire()
{
	URPGGraphicsComponent* Graphics = GetGraphics();
	if (AfterFade || Screens.Num() > 0 || (Graphics && Graphics->IsPhotoMode()) || !SRPGWatchfireScreen::IsAtFire(GetWorld()))
	{
		return false;
	}
	if (URPGInventoryComponent* Inventory = GetInventory())
	{
		Inventory->CloseInventory();
	}
	Base = EScreen::Pause;
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	PushScreen(SNew(SRPGWatchfireScreen)
		.World(GetWorld())
		.OnTree(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenTree(); }))
		.OnArt(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenArt(); }))
		.OnTravel(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenMap(); }))
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
	return true;
}

bool URPGShellComponent::OpenArt()
{
	if (AfterFade || Screens.Num() > 1 || (Screens.Num() == 1 && Base != EScreen::Pause) || !SRPGArtScreen::FindSource(GetWorld()))
	{
		return false;
	}
	Base = EScreen::Pause;
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	PushScreen(SNew(SRPGArtScreen)
		.World(GetWorld())
		.UsesPad(IsUsingGamepad())
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
	return true;
}

bool URPGShellComponent::OpenTree()
{
	URPGGraphicsComponent* Graphics = GetGraphics();
	// Over the running game or the pause menu. A second U goes to the screen itself, which closes.
	const bool bRoom = Screens.IsEmpty()
		|| (Screens.Num() == 1 && Base == EScreen::Pause && Screens[0] != Tree.Pin() && Screens[0] != Map.Pin());
	if (AfterFade || !bRoom || (Graphics && Graphics->IsPhotoMode()))
	{
		return false;
	}
	if (Screens.IsEmpty())
	{
		if (URPGInventoryComponent* Inventory = GetInventory())
		{
			Inventory->CloseInventory();
		}
		Base = EScreen::Pause;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	const TSharedRef<SRPGUpgradeScreen> Screen = SNew(SRPGUpgradeScreen)
		.World(GetWorld())
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); }))
		.OnAskReset(SRPGUpgradeScreen::FOnAskReset::CreateWeakLambda(this, [this](FSimpleDelegate Reset)
		{
			PushScreen(SNew(SRPGConfirmMenu)
				.Title(LOCTEXT("ResetTitle", "Reset the tree?"))
				.Message(LOCTEXT("ResetMessage", "All points come back to you. It costs nothing."))
				.ConfirmLabel(LOCTEXT("ResetYes", "Reset"))
				.CancelLabel(LOCTEXT("ResetNo", "Keep it"))
				.OnConfirm(FSimpleDelegate::CreateWeakLambda(this, [this, Reset]() { Reset.ExecuteIfBound(); HandleBack(true); }))
				.OnCancel(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
		}));
	Tree = Screen;
	PushScreen(Screen);
	return true;
}

void URPGShellComponent::OpenClasses()
{
	if (AfterFade || Screens.Num() != 1 || Base != EScreen::Title)
	{
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	TMap<FName, int32> Levels;
	for (const FName ClassId : Data ? Data->GetClassIds() : TArray<FName>())
	{
		if (const URPGSaveGame* Save = URPGSaveGame::Exists(ClassId) ? URPGSaveGame::LoadFromDisk(ClassId) : nullptr)
		{
			Levels.Add(ClassId, Save->Level);
		}
	}
	PushScreen(SNew(SRPGClassScreen)
		.World(GetWorld())
		.SavedLevels(Levels)
		.OnChosen(SRPGClassScreen::FOnClassChosen::CreateWeakLambda(this, [this](FName ClassId) { ChooseClass(ClassId); }))
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
}

void URPGShellComponent::ChooseClass(FName ClassId)
{
	if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
	{
		Shell->ChooseClass(ClassId);
	}
	if (!URPGSaveGame::Exists(ClassId))
	{
		BeginNewGame();
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	PushScreen(SNew(SRPGConfirmMenu)
		.Title(LOCTEXT("ClassTitle", "Go on or start over?"))
		.Message(LOCTEXT("ClassMessage", "Starting over buries this character, the weapons and the gold for good."))
		.ConfirmLabel(LOCTEXT("ClassStartOver", "Start over"))
		.CancelLabel(LOCTEXT("ClassGoOn", "Go on"))
		.OnConfirm(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::BeginNewGame))
		.OnCancel(FSimpleDelegate::CreateWeakLambda(this, [this, ClassId]()
		{
			FadeOut(0.6f, [this, ClassId]()
			{
				if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
				{
					Shell->ContinueAs(this, ClassId);
				}
			});
		})));
}

void URPGShellComponent::Quit()
{
	FadeOut(0.35f, [this]() { UKismetSystemLibrary::QuitGame(this, GetPlayer(), EQuitPreference::Quit, false); });
}

// --- Title -----------------------------------------------------------------------------------------------------------

void URPGShellComponent::OpenTitle()
{
	const URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this);
	if (!Shell)
	{
		return;
	}
	Base = EScreen::Title;
	SetWorldVisible(false);
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnTitleScreen.Broadcast(true);
	}
	PushScreen(SNew(SRPGTitleScreen)
		.GameName(Shell->GameName)
		.Tagline(Shell->Tagline)
		.Version(Shell->Version)
		.HasSave(Shell->HasSave())
		.OnNewGame(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::OpenClasses))
		.OnContinue(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::ContinueGame))
		.OnSettings(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenSettings(); }))
		.OnCredits(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::OpenCredits))
		.OnQuit(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::Quit)));
}

void URPGShellComponent::OpenCredits()
{
	if (Screens.Num() != 1)
	{
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	PushScreen(SNew(SRPGCreditsScreen)
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
}

void URPGShellComponent::GoToTitle(bool bInPlace)
{
	if (AfterFade || Base == EScreen::Title)
	{
		return;
	}
	if (bInPlace)
	{
		CloseScreens();
		OpenTitle();
		return;
	}
	FadeOut(0.5f, [this]()
	{
		if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
		{
			Shell->ReturnToTitle(this);
		}
	});
}

void URPGShellComponent::AskForNewGame()
{
	const URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this);
	if (!Shell || !Shell->HasSave())
	{
		BeginNewGame();
		return;
	}
	URPGEventSubsystem::PlayCue(this, TEXT("MenuOpen"));
	PushScreen(SNew(SRPGConfirmMenu)
		.Title(LOCTEXT("NewGameTitle", "Start over?"))
		.Message(LOCTEXT("NewGameMessage", "Your mage, the wands and the gold will be buried for good."))
		.ConfirmLabel(LOCTEXT("NewGameYes", "Bury them"))
		.CancelLabel(LOCTEXT("NewGameNo", "Keep them"))
		.OnConfirm(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::BeginNewGame))
		.OnCancel(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
}

void URPGShellComponent::BeginNewGame()
{
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnTitleScreen.Broadcast(false);
	}
	FadeOut(0.9f, [this]()
	{
		if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
		{
			Shell->StartNewGame(this);
		}
	});
}

void URPGShellComponent::ContinueGame()
{
	// The world behind the title has loaded the character and stands still at its first moment.
	if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(this))
	{
		Events->OnTitleScreen.Broadcast(false);
	}
	FadeOut(0.7f, [this]()
	{
		CloseScreens();
		FadeIn(1.6f);
	});
}

// --- End of the demo -------------------------------------------------------------------------------------------------

void URPGShellComponent::ShowEnding()
{
	if (Screens.Num() > 0 || AfterFade)
	{
		return;
	}
	URPGRunRecord& Record = URPGRunRecord::Get();
	Record.bEndSeen = true;
	Record.Save();

	int32 Level = 1;
	if (const ARPGHUD* HUD = Cast<ARPGHUD>(GetOwner()))
	{
		if (const IRPGProgressSource* Progress = HUD->GetProgressSource())
		{
			Level = Progress->GetProgress().Level;
		}
	}
	const int32 Seconds = FMath::FloorToInt32(Record.Seconds);
	const FString Time = Seconds >= 3600 ? FString::Printf(TEXT("%d:%02d:%02d"), Seconds / 3600, Seconds / 60 % 60, Seconds % 60)
		: FString::Printf(TEXT("%d:%02d"), Seconds / 60, Seconds % 60);

	TArray<SRPGDemoEndScreen::FStatLine> Lines;
	Lines.Emplace(LOCTEXT("StatTime", "Time in the castle"), FText::FromString(Time));
	Lines.Emplace(LOCTEXT("StatLevel", "Level"), FText::AsNumber(Level));
	Lines.Emplace(LOCTEXT("StatKills", "Enemies taken apart"), FText::AsNumber(Record.Kills));
	Lines.Emplace(LOCTEXT("StatMerges", "Weapons forged"), FText::AsNumber(Record.Merges));
	Lines.Emplace(LOCTEXT("StatDeaths", "Times you died"), FText::AsNumber(Record.Deaths));
	Lines.Emplace(LOCTEXT("StatBlood", "Blood spilled"), FText::Format(LOCTEXT("Litres", "{0} litres"), FText::AsNumber(Record.GetLitres())));

	FadeOut(0.8f, [this, Lines]()
	{
		if (URPGInventoryComponent* Inventory = GetInventory())
		{
			Inventory->CloseInventory();
		}
		Base = EScreen::Ending;
		SetWorldVisible(false);
		PushScreen(SNew(SRPGDemoEndScreen)
			.Stats(Lines)
			.OnKeepPlaying(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::KeepPlaying))
			.OnTitleScreen(FSimpleDelegate::CreateWeakLambda(this, [this]() { GoToTitle(false); }))
			.OnQuit(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::Quit)));
		FadeIn(1.2f);
	});
}

void URPGShellComponent::KeepPlaying()
{
	FadeOut(0.5f, [this]() { RestartArea(); });
}

void URPGShellComponent::RestartArea()
{
	// The screen stays black until the new world fades in.
	if (URPGShellSubsystem* Shell = URPGShellSubsystem::Get(this))
	{
		Shell->RestartArea(this);
	}
}

// --- Fade ------------------------------------------------------------------------------------------------------------

void URPGShellComponent::FadeOut(float Seconds, TFunction<void()>&& Action)
{
	if (AfterFade)
	{
		return;
	}
	AfterFade = MoveTemp(Action);
	FadeSpeed = 1.f / FMath::Max(0.01f, Seconds);
}

void URPGShellComponent::FadeIn(float Seconds)
{
	FadeAlpha = 1.f;
	FadeSpeed = -1.f / FMath::Max(0.01f, Seconds);
}

void URPGShellComponent::TickFade(float RealDelta)
{
	// The first frames of a world are long and must not swallow the fade.
	FadeAlpha = FMath::Clamp(FadeAlpha + FadeSpeed * FMath::Min(RealDelta, 0.05f), 0.f, 1.f);
	if (AfterFade && FadeAlpha >= 1.f)
	{
		FadeSpeed = 0.f;
		const TFunction<void()> Action = MoveTemp(AfterFade);
		AfterFade.Reset();
		Action();
	}
}

// --- The run ---------------------------------------------------------------------------------------------------------

void URPGShellComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	const double Now = GetWorld()->GetRealTimeSeconds();
	const float RealDelta = FMath::Clamp(static_cast<float>(Now - LastRealTime), 0.f, 0.25f);
	LastRealTime = Now;

	if (InputFrames > 0 && --InputFrames == 0 && Screens.Num() > 0)
	{
		ApplyInput();
	}
	// Only when the player leaves, because a run off screen is never in front.
	const bool bInFront = FSlateApplication::Get().IsActive();
	if (bWasInFront && !bInFront)
	{
		OpenPause();
	}
	bWasInFront = bInFront;
	if (!GetWorld()->IsPaused())
	{
		// Real time, because hit-stop is part of the fight.
		TickGame(RealDelta);
	}
	// Last, because its action may end this world.
	TickFade(RealDelta);
}

void URPGShellComponent::TickGame(float DeltaTime)
{
	URPGRunRecord& Record = URPGRunRecord::Get();
	Record.Seconds += DeltaTime;
	SaveTimer += DeltaTime;
	if (SaveTimer > RPGShellTuning::SaveInterval)
	{
		SaveTimer = 0.f;
		Record.Save();
	}

	const APawn* Pawn = GetPlayerPawn();
	if (const URPGHealthComponent* Health = URPGHealthComponent::Find(Pawn))
	{
		const bool bAliveNow = Health->IsAlive();
		Record.Deaths += bPlayerAlive && !bAliveNow ? 1 : 0;
		bPlayerAlive = bAliveNow;
	}

	// Test pictures stay as they are.
	if (URPGSettings::Get().bHints && !URPGSettings::IsScripted())
	{
		Hints.Tick(*GetWorld(), Pawn, DeltaTime);
	}
	TickEnding(DeltaTime);
}

void URPGShellComponent::TickEnding(float DeltaTime)
{
	if (EndTimer < 0.f)
	{
		return;
	}
	EndTimer = FMath::Max(0.f, EndTimer - DeltaTime);
	const URPGInventoryComponent* Inventory = GetInventory();
	const bool bBusy = !bPlayerAlive || (Inventory && (Inventory->IsInventoryOpen() || Inventory->IsCraftingOpen()));
	if (EndTimer > 0.f || bBusy || Screens.Num() > 0 || AfterFade)
	{
		return;
	}
	EndTimer = -1.f;
	if (!URPGRunRecord::Get().bEndSeen)
	{
		ShowEnding();
		return;
	}
	FadeOut(0.8f, [this]() { RestartArea(); });
}

FRPGHintView URPGShellComponent::GetHint() const
{
	return Screens.IsEmpty() && URPGSettings::Get().bHints ? Hints.GetView(IsUsingGamepad()) : FRPGHintView();
}

void URPGShellComponent::ResetHints()
{
	Hints.Reset();
	URPGRunRecord::Get().Save();
}

void URPGShellComponent::HandleZoneEntered(FName NewZoneId)
{
	ZoneId = NewZoneId;
	EndTimer = -1.f;
}

void URPGShellComponent::HandleEnemyKilled(const FRPGEnemyKilledEvent& Event)
{
	URPGRunRecord& Record = URPGRunRecord::Get();
	++Record.Kills;
	if (!Event.bBoss)
	{
		return;
	}
	Record.Save();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	// Only when no exit opens, and not for the smaller bosses of an open world. Test scripts go on after the boss.
	const FRPGZoneRow* Zone = Data ? Data->FindZone(ZoneId) : nullptr;
	if (Zone && Zone->BossId == Event.EnemyId && Data->EndsBiome(ZoneId))
	{
		UE_LOG(LogRPG, Log, TEXT("The biome has come to its end"));
		EndTimer = URPGSettings::IsScripted() ? -1.f : Record.bEndSeen ? RPGShellTuning::RestartDelay : RPGShellTuning::EndDelay;
	}
}

void URPGShellComponent::HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied)
{
	if (Victim && Victim == GetPlayerPawn())
	{
		Hints.NoteDamageTaken();
	}
	else if (Info.SourceTeam == ERPGTeam::Player)
	{
		URPGRunRecord::Get().Damage += Applied;
		Hints.NoteDamageDealt();
	}
}

void URPGShellComponent::HandleItemPickedUp(FName ItemId, int32 Count)
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Row = Data ? Data->FindItem(ItemId) : nullptr;
	if (Row && Row->Type == ERPGItemType::Staff)
	{
		Hints.NoteWandPickedUp();
	}
}

void URPGShellComponent::HandleSoundCue(FName Cue)
{
	// The crafting table plays this when two wands have become one.
	static const FName MergeCue(TEXT("MergeSuccess"));
	if (Cue == MergeCue)
	{
		++URPGRunRecord::Get().Merges;
		Hints.NoteMerged();
	}
}

#undef LOCTEXT_NAMESPACE
