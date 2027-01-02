#include "Core/RPGKeys.h"

#include "Core/RPGInterfaces.h"
#include "Graphics/RPGSettings.h"

#define LOCTEXT_NAMESPACE "RPGKeys"

namespace RPGKeysPrivate
{
	struct FDefinition
	{
		const TCHAR* Id;
		FText Name;
		FKey Key;
		FKey Pad;
		bool bNeeded = false;
	};

	/** In the order of ERPGAction. Made on first use, when the engine's keys surely exist. */
	const TArray<FDefinition>& GetDefinitions()
	{
		static const TArray<FDefinition> Definitions =
		{
			{ TEXT("MoveUp"), LOCTEXT("MoveUp", "Walk up"), EKeys::W, EKeys::Invalid, true },
			{ TEXT("MoveDown"), LOCTEXT("MoveDown", "Walk down"), EKeys::S, EKeys::Invalid, true },
			{ TEXT("MoveLeft"), LOCTEXT("MoveLeft", "Walk left"), EKeys::A, EKeys::Invalid, true },
			{ TEXT("MoveRight"), LOCTEXT("MoveRight", "Walk right"), EKeys::D, EKeys::Invalid, true },
			{ TEXT("Dash"), LOCTEXT("Dash", "Dash"), EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Bottom, true },
			{ TEXT("Weapon1"), LOCTEXT("Strike", "Strike"), EKeys::LeftMouseButton, EKeys::Gamepad_RightTrigger, true },
			{ TEXT("Weapon2"), LOCTEXT("Skill", "Weapon attack"), EKeys::RightMouseButton, EKeys::Gamepad_RightShoulder, true },
			{ TEXT("Art"), LOCTEXT("Art", "Art of your class"), EKeys::Q, EKeys::Gamepad_LeftTrigger, true },
			{ TEXT("HealthPotion"), LOCTEXT("HealthPotion", "Health potion"), EKeys::H, EKeys::Invalid },
			{ TEXT("ManaPotion"), LOCTEXT("ManaPotion", "Mana potion"), EKeys::G, EKeys::Invalid },
			{ TEXT("Bag"), LOCTEXT("Bag", "Bag"), EKeys::I, EKeys::Gamepad_Special_Left, true },
			{ TEXT("Anvil"), LOCTEXT("Anvil", "Forge"), EKeys::K, EKeys::Invalid, true },
			{ TEXT("Upgrades"), LOCTEXT("Upgrades", "Upgrades"), EKeys::U, EKeys::Invalid },
			{ TEXT("Map"), LOCTEXT("Map", "Map"), EKeys::M, EKeys::Invalid },
			{ TEXT("Pause"), LOCTEXT("Pause", "Pause"), EKeys::Escape, EKeys::Gamepad_Special_Right, true },
			{ TEXT("Zoom"), LOCTEXT("Zoom", "Zoom"), EKeys::MouseWheelAxis, EKeys::Invalid, true },
		};
		check(Definitions.Num() == RPGKeys::Count);
		return Definitions;
	}

	struct FBinding
	{
		FKey Key;
		FKey Pad;
		FString KeyLabel;
		FString CapLabel;
		FString PadLabel;
	};

	FBinding Bindings[RPGKeys::Count];
	bool bLoaded = false;

	void RefreshLabels()
	{
		for (FBinding& Binding : Bindings)
		{
			Binding.KeyLabel = RPGKeys::GetLabel(Binding.Key);
			Binding.CapLabel = RPGKeys::GetShortLabel(Binding.Key);
			Binding.PadLabel = RPGKeys::GetShortLabel(Binding.Pad);
		}
	}

	void UseDefaults()
	{
		for (int32 Index = 0; Index < RPGKeys::Count; ++Index)
		{
			Bindings[Index].Key = GetDefinitions()[Index].Key;
			Bindings[Index].Pad = GetDefinitions()[Index].Pad;
		}
	}

	/** Every needed action has a key, and nothing is on two actions. */
	bool IsSound()
	{
		for (int32 Index = 0; Index < RPGKeys::Count; ++Index)
		{
			if (GetDefinitions()[Index].bNeeded && !Bindings[Index].Key.IsValid())
			{
				return false;
			}
			for (int32 Other = Index + 1; Other < RPGKeys::Count; ++Other)
			{
				if ((Bindings[Index].Key.IsValid() && Bindings[Index].Key == Bindings[Other].Key)
					|| (Bindings[Index].Pad.IsValid() && Bindings[Index].Pad == Bindings[Other].Pad))
				{
					return false;
				}
			}
		}
		return true;
	}

	/** One stored key or button. Anything that could not have been chosen leaves the default. */
	void Read(const FString& Name, bool bPad, FKey& InOutKey)
	{
		if (Name == TEXT("None"))
		{
			InOutKey = EKeys::Invalid;
			return;
		}
		const FKey Key{ FName(*Name) };
		if (RPGKeys::CanBind(Key) && Key.IsGamepadKey() == bPad)
		{
			InOutKey = Key;
		}
	}

	FBinding* GetBindings()
	{
		if (!bLoaded)
		{
			bLoaded = true;
			UseDefaults();
			// One line for each changed action: "Id Key Pad".
			for (const FString& Line : URPGSettings::Get().KeyBindings)
			{
				TArray<FString> Parts;
				Line.ParseIntoArrayWS(Parts);
				for (int32 Index = 0; Parts.Num() == 3 && Index < RPGKeys::Count; ++Index)
				{
					const ERPGAction Action = static_cast<ERPGAction>(Index);
					if (Parts[0] == GetDefinitions()[Index].Id && !RPGKeys::IsFixed(Action))
					{
						Read(Parts[1], false, Bindings[Index].Key);
						if (RPGKeys::TakesPad(Action))
						{
							Read(Parts[2], true, Bindings[Index].Pad);
						}
					}
				}
			}
			if (!IsSound())
			{
				UseDefaults();
			}
			RefreshLabels();
		}
		return Bindings;
	}

	FBinding& Get(ERPGAction Action)
	{
		return GetBindings()[FMath::Clamp(static_cast<int32>(Action), 0, RPGKeys::Count - 1)];
	}

	const FDefinition& GetDefinition(ERPGAction Action)
	{
		return GetDefinitions()[FMath::Clamp(static_cast<int32>(Action), 0, RPGKeys::Count - 1)];
	}

	/** Labels, the settings file and everyone who listens. */
	void Changed()
	{
		RefreshLabels();
		URPGSettings& Settings = URPGSettings::Get();
		Settings.KeyBindings.Reset();
		for (int32 Index = 0; Index < RPGKeys::Count; ++Index)
		{
			const FBinding& Binding = Bindings[Index];
			const FDefinition& Definition = GetDefinitions()[Index];
			if (Binding.Key != Definition.Key || Binding.Pad != Definition.Pad)
			{
				Settings.KeyBindings.Add(FString::Printf(TEXT("%s %s %s"), Definition.Id,
					Binding.Key.IsValid() ? *Binding.Key.GetFName().ToString() : TEXT("None"),
					Binding.Pad.IsValid() ? *Binding.Pad.GetFName().ToString() : TEXT("None")));
			}
		}
		Settings.Save();
		RPGKeys::OnChanged().Broadcast();
	}
}

FName RPGKeys::GetId(ERPGAction Action)
{
	return FName(RPGKeysPrivate::GetDefinition(Action).Id);
}

FText RPGKeys::GetName(ERPGAction Action)
{
	return RPGKeysPrivate::GetDefinition(Action).Name;
}

FKey RPGKeys::GetKey(ERPGAction Action)
{
	return RPGKeysPrivate::Get(Action).Key;
}

FKey RPGKeys::GetPad(ERPGAction Action)
{
	return RPGKeysPrivate::Get(Action).Pad;
}

bool RPGKeys::IsFixed(ERPGAction Action)
{
	return Action == ERPGAction::Pause || Action == ERPGAction::Zoom;
}

bool RPGKeys::IsNeeded(ERPGAction Action)
{
	return RPGKeysPrivate::GetDefinition(Action).bNeeded;
}

bool RPGKeys::TakesPad(ERPGAction Action)
{
	return !IsFixed(Action) && Action != ERPGAction::MoveUp && Action != ERPGAction::MoveDown && Action != ERPGAction::MoveLeft
		&& Action != ERPGAction::MoveRight;
}

bool RPGKeys::Matches(ERPGAction Action, const FKey& Key)
{
	return Key.IsValid() && (Key == GetKey(Action) || Key == GetPad(Action));
}

bool RPGKeys::IsMenuKey(const FKey& Key)
{
	return Key == EKeys::Up || Key == EKeys::Down || Key == EKeys::Left || Key == EKeys::Right || Key == EKeys::Enter
		|| Key == EKeys::LeftMouseButton || Key == EKeys::RightMouseButton
		|| Key == EKeys::Gamepad_DPad_Up || Key == EKeys::Gamepad_DPad_Down || Key == EKeys::Gamepad_DPad_Left || Key == EKeys::Gamepad_DPad_Right
		|| Key == EKeys::Gamepad_FaceButton_Bottom || Key == EKeys::Gamepad_FaceButton_Right;
}

bool RPGKeys::CanBind(const FKey& Key)
{
	// Delete clears on the Controls page, the function keys change the picture, ` opens the console, and the sticks walk and aim.
	static const TArray<FKey> Reserved =
	{
		EKeys::Escape, EKeys::Delete, EKeys::Tilde, EKeys::MouseScrollUp, EKeys::MouseScrollDown, EKeys::LeftCommand, EKeys::RightCommand,
		EKeys::F5, EKeys::F6, EKeys::F7, EKeys::F8, EKeys::F9, EKeys::Gamepad_Special_Right,
		EKeys::Gamepad_LeftStick_Up, EKeys::Gamepad_LeftStick_Down, EKeys::Gamepad_LeftStick_Left, EKeys::Gamepad_LeftStick_Right,
		EKeys::Gamepad_RightStick_Up, EKeys::Gamepad_RightStick_Down, EKeys::Gamepad_RightStick_Left, EKeys::Gamepad_RightStick_Right,
	};
	return Key.IsValid() && Key.IsDigital() && !Key.IsTouch() && !Reserved.Contains(Key);
}

bool RPGKeys::Set(ERPGAction Action, const FKey& Key, FText& OutMessage)
{
	using namespace RPGKeysPrivate;
	const FText KeyName = FText::FromString(GetLabel(Key));
	if (IsFixed(Action))
	{
		OutMessage = FText::Format(LOCTEXT("Fixed", "{0} is fixed."), GetName(Action));
		return false;
	}
	if (!CanBind(Key))
	{
		OutMessage = FText::Format(LOCTEXT("Unusable", "{0} cannot be used."), KeyName);
		return false;
	}
	const bool bPad = Key.IsGamepadKey();
	if (bPad && !TakesPad(Action))
	{
		OutMessage = LOCTEXT("Stick", "Walking stays on the left stick.");
		return false;
	}

	FBinding* const All = GetBindings();
	FKey FBinding::* const Member = bPad ? &FBinding::Pad : &FBinding::Key;
	const int32 Mine = static_cast<int32>(Action);
	const FKey Old = All[Mine].*Member;
	if (Old == Key)
	{
		OutMessage = FText::GetEmpty();
		return true;
	}
	int32 Owner = INDEX_NONE;
	for (int32 Index = 0; Index < Count && Owner == INDEX_NONE; ++Index)
	{
		Owner = Index != Mine && All[Index].*Member == Key ? Index : INDEX_NONE;
	}
	if (Owner != INDEX_NONE)
	{
		const ERPGAction Other = static_cast<ERPGAction>(Owner);
		// Without anything to give in exchange, the other one would be left with nothing.
		if (IsFixed(Other) || (!bPad && !Old.IsValid() && IsNeeded(Other)))
		{
			OutMessage = FText::Format(LOCTEXT("Kept", "{0} stays with {1}, which needs it."), KeyName, GetName(Other));
			return false;
		}
		All[Owner].*Member = Old;
		OutMessage = Old.IsValid()
			? FText::Format(LOCTEXT("Swapped", "{0} was on {1}: the two swapped."), KeyName, GetName(Other))
			: FText::Format(LOCTEXT("Taken", "{0} was on {1}, which has nothing now."), KeyName, GetName(Other));
	}
	else
	{
		OutMessage = FText::Format(LOCTEXT("Done", "{0} is on {1} now."), GetName(Action), KeyName);
	}
	All[Mine].*Member = Key;
	Changed();
	return true;
}

bool RPGKeys::Clear(ERPGAction Action, FText& OutMessage)
{
	if (IsFixed(Action) || IsNeeded(Action))
	{
		OutMessage = FText::Format(LOCTEXT("Needed", "{0} is needed to play and keeps its key."), GetName(Action));
		return false;
	}
	RPGKeysPrivate::FBinding& Binding = RPGKeysPrivate::Get(Action);
	(Binding.Key.IsValid() ? Binding.Key : Binding.Pad) = EKeys::Invalid;
	OutMessage = FText::Format(LOCTEXT("Cleared", "Cleared for {0}."), GetName(Action));
	RPGKeysPrivate::Changed();
	return true;
}

void RPGKeys::Reset(ERPGAction Action)
{
	if (IsFixed(Action))
	{
		return;
	}
	const RPGKeysPrivate::FDefinition& Definition = RPGKeysPrivate::GetDefinition(Action);
	FText Unused;
	Set(Action, Definition.Key, Unused);
	if (Definition.Pad.IsValid())
	{
		Set(Action, Definition.Pad, Unused);
	}
	else if (GetPad(Action).IsValid())
	{
		RPGKeysPrivate::Get(Action).Pad = EKeys::Invalid;
		RPGKeysPrivate::Changed();
	}
}

void RPGKeys::ResetAll()
{
	RPGKeysPrivate::GetBindings();
	RPGKeysPrivate::UseDefaults();
	RPGKeysPrivate::Changed();
}

FString RPGKeys::GetLabel(const FKey& Key)
{
	static const TMap<FKey, const TCHAR*> Names =
	{
		{ EKeys::LeftMouseButton, TEXT("LMB") }, { EKeys::RightMouseButton, TEXT("RMB") }, { EKeys::MiddleMouseButton, TEXT("MMB") },
		{ EKeys::ThumbMouseButton, TEXT("Mouse 4") }, { EKeys::ThumbMouseButton2, TEXT("Mouse 5") }, { EKeys::MouseWheelAxis, TEXT("Wheel") },
		{ EKeys::SpaceBar, TEXT("Space") }, { EKeys::Escape, TEXT("Esc") }, { EKeys::Enter, TEXT("Enter") }, { EKeys::BackSpace, TEXT("Bksp") },
		{ EKeys::Tab, TEXT("Tab") }, { EKeys::CapsLock, TEXT("Caps") }, { EKeys::Insert, TEXT("Ins") },
		{ EKeys::PageUp, TEXT("PgUp") }, { EKeys::PageDown, TEXT("PgDn") },
		{ EKeys::Up, TEXT("Up") }, { EKeys::Down, TEXT("Down") }, { EKeys::Left, TEXT("Left") }, { EKeys::Right, TEXT("Right") },
		{ EKeys::LeftShift, TEXT("L Shift") }, { EKeys::RightShift, TEXT("R Shift") },
		{ EKeys::LeftControl, TEXT("L Ctrl") }, { EKeys::RightControl, TEXT("R Ctrl") },
		{ EKeys::LeftAlt, TEXT("L Alt") }, { EKeys::RightAlt, TEXT("R Alt") },
		{ EKeys::NumLock, TEXT("NumLk") }, { EKeys::ScrollLock, TEXT("ScrLk") },
		{ EKeys::Multiply, TEXT("Num *") }, { EKeys::Add, TEXT("Num +") }, { EKeys::Subtract, TEXT("Num -") },
		{ EKeys::Decimal, TEXT("Num .") }, { EKeys::Divide, TEXT("Num /") },
		{ EKeys::Gamepad_FaceButton_Bottom, TEXT("A") }, { EKeys::Gamepad_FaceButton_Right, TEXT("B") },
		{ EKeys::Gamepad_FaceButton_Left, TEXT("X") }, { EKeys::Gamepad_FaceButton_Top, TEXT("Y") },
		{ EKeys::Gamepad_LeftShoulder, TEXT("LB") }, { EKeys::Gamepad_RightShoulder, TEXT("RB") },
		{ EKeys::Gamepad_LeftTrigger, TEXT("LT") }, { EKeys::Gamepad_RightTrigger, TEXT("RT") },
		{ EKeys::Gamepad_LeftThumbstick, TEXT("L3") }, { EKeys::Gamepad_RightThumbstick, TEXT("R3") },
		{ EKeys::Gamepad_DPad_Up, TEXT("D Up") }, { EKeys::Gamepad_DPad_Down, TEXT("D Down") },
		{ EKeys::Gamepad_DPad_Left, TEXT("D Left") }, { EKeys::Gamepad_DPad_Right, TEXT("D Right") },
		{ EKeys::Gamepad_Special_Left, TEXT("View") }, { EKeys::Gamepad_Special_Right, TEXT("Menu") },
	};
	if (!Key.IsValid())
	{
		return TEXT("--");
	}
	if (const TCHAR* const* Found = Names.Find(Key))
	{
		return *Found;
	}
	// Letters, digits, punctuation and the number pad ("Num 5") as the engine writes them on this keyboard.
	return Key.GetDisplayName(false).ToString();
}

FString RPGKeys::GetShortLabel(const FKey& Key)
{
	static const TMap<FKey, const TCHAR*> Short =
	{
		{ EKeys::ThumbMouseButton, TEXT("M4") }, { EKeys::ThumbMouseButton2, TEXT("M5") },
		{ EKeys::LeftShift, TEXT("LSh") }, { EKeys::RightShift, TEXT("RSh") },
		{ EKeys::LeftControl, TEXT("LCt") }, { EKeys::RightControl, TEXT("RCt") },
		{ EKeys::LeftAlt, TEXT("LAl") }, { EKeys::RightAlt, TEXT("RAl") },
		// Buttons with a picture.
		{ EKeys::Gamepad_FaceButton_Bottom, TEXT("PadA") }, { EKeys::Gamepad_FaceButton_Right, TEXT("PadB") },
		{ EKeys::Gamepad_FaceButton_Left, TEXT("PadX") }, { EKeys::Gamepad_FaceButton_Top, TEXT("PadY") },
		{ EKeys::Gamepad_LeftShoulder, TEXT("PadLB") }, { EKeys::Gamepad_RightShoulder, TEXT("PadRB") },
		{ EKeys::Gamepad_LeftTrigger, TEXT("PadLT") }, { EKeys::Gamepad_RightTrigger, TEXT("PadRT") },
		{ EKeys::Gamepad_Special_Right, TEXT("PadMenu") },
	};
	if (const TCHAR* const* Found = Short.Find(Key))
	{
		return *Found;
	}
	const FString Label = GetLabel(Key);
	if (Label.StartsWith(TEXT("Num "), ESearchCase::CaseSensitive))
	{
		return TEXT("N") + Label.RightChop(4);
	}
	return Label.Left(6);
}

const TCHAR* RPGKeys::GetKeyLabel(ERPGAction Action)
{
	return *RPGKeysPrivate::Get(Action).KeyLabel;
}

const TCHAR* RPGKeys::GetCapLabel(ERPGAction Action)
{
	return *RPGKeysPrivate::Get(Action).CapLabel;
}

const TCHAR* RPGKeys::GetPadLabel(ERPGAction Action)
{
	return *RPGKeysPrivate::Get(Action).PadLabel;
}

FSimpleMulticastDelegate& RPGKeys::OnChanged()
{
	static FSimpleMulticastDelegate Delegate;
	return Delegate;
}

const TCHAR* RPGWandBelt::GetKeyLabel(int32 SlotIndex)
{
	return SlotIndex >= 0 && SlotIndex < SlotCount ? RPGKeys::GetKeyLabel(RPGKeys::GetWeapon(Skill)) : TEXT("");
}

#undef LOCTEXT_NAMESPACE
