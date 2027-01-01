# Lines that open the two screens

These belong to files that `UI/Tree` does not own. `rpg.Tree` shows "No class yet" until a component of the player implements `IRPGClassSource`.

## `UI/Shell/RPGShellComponent.h`

Public, after `bool OpenMap();`:

```cpp
	/** U, the pause menu and rpg.Tree. False when it has no use for the key. */
	bool OpenTree();
	/** The choice of a class, over the title. */
	void OpenClasses();
```

Private, after `TWeakPtr<SRPGMenuScreen> Map;`:

```cpp
	TWeakPtr<SRPGMenuScreen> Tree;
```

## `UI/Shell/RPGShellComponent.cpp`

Includes:

```cpp
#include "UI/Tree/SRPGClassScreen.h"
#include "UI/Tree/SRPGUpgradeScreen.h"
```

In the input preprocessor, after the `EKeys::M` block:

```cpp
		if (Key == EKeys::U)
		{
			return Target->OpenTree();
		}
```

In `OpenMap`, so that M does not lay the map over the tree:

```cpp
	const bool bRoom = Screens.IsEmpty() || (Screens.Num() == 1 && Base == EScreen::Pause && Screens[0] != Open && Screens[0] != Tree.Pin());
```

After `MapCommand`:

```cpp
	FAutoConsoleCommandWithWorldAndArgs TreeCommand(TEXT("rpg.Tree"), TEXT("The same as U"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenTree(); });
		}));

	FAutoConsoleCommandWithWorldAndArgs ClassesCommand(TEXT("rpg.Classes"), TEXT("The choice of a class, over the title"),
		FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
		{
			Run(World, [](URPGShellComponent& Shell) { Shell.OpenClasses(); });
		}));
```

In `OpenPause`, after `.OnMap(...)`:

```cpp
		.OnUpgrades(FSimpleDelegate::CreateWeakLambda(this, [this]() { OpenTree(); }))
```

After `OpenMap`:

```cpp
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
	// SavedLevels stays empty until there is a save for each class.
	PushScreen(SNew(SRPGClassScreen)
		.World(GetWorld())
		.OnChosen(SRPGClassScreen::FOnClassChosen::CreateWeakLambda(this, [this](FName ClassId)
		{
			// Hand ClassId to whoever keeps the class and its save, then:
			BeginNewGame();
		}))
		.OnBack(FSimpleDelegate::CreateWeakLambda(this, [this]() { HandleBack(true); })));
}
```

For New game, the title's button calls `OpenClasses` instead of `AskForNewGame`:

```cpp
		.OnNewGame(FSimpleDelegate::CreateUObject(this, &URPGShellComponent::OpenClasses))
```

`BeginNewGame` wipes the one save there is. With a save for each class it has to wipe only the chosen one, after asking.

## `UI/Art/SRPGMenuScreens.h` and `.cpp`

`SRPGPauseMenu`, in `SLATE_BEGIN_ARGS` after `OnMap`:

```cpp
		SLATE_EVENT(FSimpleDelegate, OnUpgrades)
```

In `SRPGPauseMenu::Construct` after the Map entry:

```cpp
	Menu.Add({ LOCTEXT("PauseUpgrades", "Upgrades"), InArgs._OnUpgrades, true });
```

And `PauseEntries` becomes 6.

## For the component that implements `IRPGClassSource`

- The screen counts the `Start` node as owned. `CanBuyUpgrade` has to do the same for its neighbours.
- Apply the sum of the `Stats` of owned nodes with `URPGStatsComponent::SetModifiers(TEXT("Upgrades"), ...)`.
- No gameplay code reads `AttackSpeed`, `LifeSteal`, `AreaSize`, `SummonPower`, `AfflictionPower`, `PotionPower` or `HealthRegen` yet, so those nodes do nothing until it does.
