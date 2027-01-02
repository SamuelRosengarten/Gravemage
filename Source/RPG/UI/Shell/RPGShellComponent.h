#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Misc/Optional.h"
#include "UI/Shell/RPGHints.h"
#include "RPGShellComponent.generated.h"

class APlayerController;
class FRPGShellInput;
class SRPGMenuScreen;
class SRPGSettingsScreen;
class SWidget;
enum class ERPGWing : uint8;
class URPGGraphicsComponent;
class URPGInventoryComponent;
struct FKey;
struct FRPGDamageInfo;
struct FRPGEnemyKilledEvent;

/**
 * Everything around the fight: title screen, pause menu, settings, the end of the demo, hints and the record of the run.
 * Lives on the HUD, once per world. Menus form a stack: the lowest one decides why the game is paused, the highest one has the
 * input. While there is any menu, the game is paused and only the interface hears the player.
 *
 * Title: the world is built and paused behind it, but not drawn. Continue lets it go on. New game and Title screen reload the map.
 */
UCLASS()
class RPG_API URPGShellComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URPGShellComponent();

	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The title or the end of the demo hides the whole game, and with it the HUD. */
	bool IsCoveringGame() const;
	/** The prompt to draw, empty while a menu is open. */
	FRPGHintView GetHint() const;
	bool IsUsingGamepad() const;

	/** Escape, or the menu or back button of the gamepad. Closes the topmost thing, or opens the pause menu. False when it has no use for the key. */
	bool HandleBack(bool bFromMenuButton);
	void NoteDevice(bool bGamepad);
	/** True when the Controls page was waiting for a key and took this one. */
	bool CaptureKey(const FKey& Key, bool bRepeat);
	/** The keys that work over menus as well: map and upgrades, which they also close. True when used. */
	bool HandleActionKey(const FKey& Key);
	/** False while the console is open or another window is in front. */
	bool WantsInput() const;

	// Also for the console commands.
	/** Reloads the map, or lays the title over the running game when bInPlace is set. */
	void GoToTitle(bool bInPlace);
	/** Turns the altarpiece to another wing while one of them is open. False otherwise. A wing that is shut, as the forge in a fight, stays so. */
	bool TurnTo(ERPGWing Wing);
	/** The same for a widget that only knows something of the world. May remove that widget. */
	static void Turn(const UObject* Context, ERPGWing Wing);
	/** IsUsingGamepad for a widget that only knows something of the world. */
	static bool UsesPad(const UObject* Context);
	void OpenPause();
	void OpenSettings(int32 Page = 0);
	void OpenCredits();
	/** Over the game or the pause menu. False when it has no use for the key. */
	bool OpenMap();
	/** U, the pause menu and rpg.Tree. False when it has no use for the key. */
	bool OpenTree();
	/** Enter at a burning watchfire. False anywhere else. */
	bool OpenFire();
	/** The art of the class and its paths, over the window of the watchfire. False when the class has none. */
	bool OpenArt();
	/** The choice of a class, over the title. */
	void OpenClasses();
	void ShowEnding();
	void ResetHints();
	/** Without asking, even when it wipes a character. */
	void BeginNewGame();

private:
	enum class EScreen : uint8
	{
		None,
		Title,
		Pause,
		Ending
	};

	void OpenTitle();
	void AskForNewGame();
	/** Goes on with the character of this class, or makes one. */
	void ChooseClass(FName ClassId);
	void ContinueGame();
	void KeepPlaying();
	void RestartArea();
	void Quit();

	/** The wing that is open, if any. */
	TOptional<ERPGWing> GetWing() const;
	static URPGShellComponent* Find(const UObject* Context);
	void PushScreen(const TSharedRef<SRPGMenuScreen>& Screen);
	/** Removes the topmost menu. */
	void PopScreen();
	/** Removes all menus and lets the game go on. */
	void CloseScreens();
	void ApplyInput();
	void SetWorldVisible(bool bVisible) const;

	/** Runs Action once the screen is black. */
	void FadeOut(float Seconds, TFunction<void()>&& Action);
	void FadeIn(float Seconds);
	void TickFade(float RealDelta);

	void HandleEnemyKilled(const FRPGEnemyKilledEvent& Event);
	void HandleDamageDealt(AActor* Victim, const FRPGDamageInfo& Info, float Applied);
	void HandleZoneEntered(FName NewZoneId);
	void HandleItemPickedUp(FName ItemId, int32 Count);
	void HandleSoundCue(FName Cue);
	void TickGame(float DeltaTime);
	void TickEnding(float DeltaTime);

	APlayerController* GetPlayer() const;
	APawn* GetPlayerPawn() const;
	URPGInventoryComponent* GetInventory() const;
	URPGGraphicsComponent* GetGraphics() const;

	EScreen Base = EScreen::None;
	TArray<TSharedRef<SRPGMenuScreen>> Screens;
	TWeakPtr<SRPGSettingsScreen> Settings;
	TWeakPtr<SRPGMenuScreen> Map;
	TWeakPtr<SRPGMenuScreen> Tree;
	TSharedPtr<SWidget> Fade;
	TSharedPtr<FRPGShellInput> Input;

	TFunction<void()> AfterFade;
	double LastRealTime = 0.0;
	/** The window had the focus in the last frame. */
	bool bWasInFront = false;
	/** 1 is black. */
	float FadeAlpha = 1.f;
	/** Change per second. */
	float FadeSpeed = 0.f;
	/** Frames until the input mode is set again: the pawn sets its own when it begins play, which may be after this component. */
	int32 InputFrames = 3;

	FRPGHints Hints;
	FName ZoneId;
	/** Until the end of the demo after the boss has fallen. Negative when it lives. */
	float EndTimer = -1.f;
	float SaveTimer = 0.f;
	bool bPlayerAlive = true;
};
