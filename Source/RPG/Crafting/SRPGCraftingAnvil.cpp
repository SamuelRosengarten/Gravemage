// The three pages of SRPGCraftingPanel for weapons that swear oaths and have heirs. Rules in docs/OATHS.md.

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Crafting/RPGCraftingLayout.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Crafting/SRPGCraftingPanel.h"
#include "Framework/Application/IInputProcessor.h"
#include "Framework/Application/SlateApplication.h"
#include "GenericPlatform/ICursor.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "UI/RPGHUD.h"

namespace RPGCraftingAnvilPrivate
{
	using namespace RPGCraftingPanelPrivate;

	// The page of the oaths
	constexpr float CardY = 130.f;
	constexpr float CardWidth = 179.f;
	constexpr float CardHeight = 24.f;
	constexpr float CardStepX = 185.f;
	constexpr float CardStepY = 27.f;
	constexpr int32 CardColumns = 2;
	constexpr int32 MaxCards = 6;
	constexpr float ExplainY = 219.f;
	constexpr float ExplainLabel = 62.f;

	// The page of the heir: two lists below the sockets
	constexpr float ListY = 192.f;
	constexpr float ListStep = 14.f;
	constexpr float ListWidth = 176.f;
	constexpr float HonoursX = 484.f;
	constexpr int32 ListRows = 7;
	constexpr float BloodY = 294.f;

	// The page of the family
	constexpr float RootX = 478.f;
	constexpr float ParentY = 150.f;
	constexpr float GrandparentY = 212.f;
	constexpr float DetailY = 272.f;
	/** Beside the button. */
	constexpr float NarrowWidth = 240.f;

	constexpr int32 MaxNameLength = 26;

	const FLinearColor Iron(FColor(64, 62, 76));
	const FLinearColor Dark(FColor(20, 18, 26));
	const FLinearColor Gold(FColor(255, 205, 92));
	const FLinearColor Wound(FColor(214, 62, 52));

	enum class ESeal : uint8
	{
		/** An oath, or an honour that came of it. */
		Whole,
		/** Not sworn, asleep, or too far away. */
		Dull,
		Redeemed,
		Broken
	};

	/** What each rule looks like, so that it is recognised without reading. */
	TConstArrayView<const TCHAR*> GetPicture(ERPGOathRule Rule)
	{
		// A wall that stays where it is
		static const TCHAR* const Wall[] = { TEXT("#########"), TEXT("#...#...#"), TEXT("#########"), TEXT("..#...#.."), TEXT("#########"), TEXT("#...#...#"), TEXT("#########") };
		static const TCHAR* const Crown[] = { TEXT("#...#...#"), TEXT("##.###.##"), TEXT("#########"), TEXT("#########"), TEXT("........."), TEXT("#########") };
		// A bottle that stays closed
		static const TCHAR* const Bottle[] = { TEXT("#..###..#"), TEXT(".#.#.#.#."), TEXT("..#.#.#.."), TEXT("..##.##.."), TEXT(".##.#.##."), TEXT(".#.#.#.#."), TEXT("#######.#") };
		static const TCHAR* const Hourglass[] = { TEXT("#######"), TEXT(".#...#."), TEXT("..#.#.."), TEXT("...#..."), TEXT("..#.#.."), TEXT(".#.#.#."), TEXT("#######") };
		static const TCHAR* const Sword[] = { TEXT("...#..."), TEXT("...#..."), TEXT("...#..."), TEXT("...#..."), TEXT("...#..."), TEXT(".#####."), TEXT("...#..."), TEXT("...#...") };
		static const TCHAR* const Claws[] = { TEXT("..#..#..#"), TEXT("..#..#..#"), TEXT(".##.##.##"), TEXT(".#..#..#."), TEXT("##.##.##."), TEXT("#..#..#.."), TEXT("#..#..#..") };
		switch (Rule)
		{
		case ERPGOathRule::NoRetreat: return MakeArrayView(Wall);
		case ERPGOathRule::StrongestFirst: return MakeArrayView(Crown);
		case ERPGOathRule::NoHealing: return MakeArrayView(Bottle);
		case ERPGOathRule::NoRest: return MakeArrayView(Hourglass);
		case ERPGOathRule::TrueAim: return MakeArrayView(Sword);
		default: return MakeArrayView(Claws);
		}
	}

	/** SealSize square. */
	void DrawSeal(RPGPanelSkin::FCanvas& Painter, float X, float Y, const FRPGOathRow& Oath, ESeal State)
	{
		const int32 Left = FMath::RoundToInt32(X);
		const int32 Top = FMath::RoundToInt32(Y);
		constexpr int32 Size = 15;
		const bool bDull = State == ESeal::Dull || State == ESeal::Broken;
		const FLinearColor Edge = State == ESeal::Redeemed ? Gold : State == ESeal::Broken ? Wound : bDull ? Iron : Oath.Color;
		// Without its corners it is round enough.
		Painter.Rect(Left + 1, Top, Size - 2, Size, Edge);
		Painter.Rect(Left, Top + 1, Size, Size - 2, Edge);
		Painter.Rect(Left + 1, Top + 1, Size - 2, Size - 2, Dark);
		const FLinearColor Ink = State == ESeal::Broken ? Wound : bDull ? RPGPanelSkin::GetToneColor(ETone::Off) : FMath::Lerp(Oath.Color, FLinearColor::White, 0.35f);
		const TConstArrayView<const TCHAR*> Picture = GetPicture(Oath.Rule);
		for (int32 Row = 0; Row < Picture.Num(); ++Row)
		{
			const int32 Width = FCString::Strlen(Picture[Row]);
			for (int32 Column = 0; Column < Width;)
			{
				int32 End = Column;
				while (End < Width && Picture[Row][End] == TEXT('#'))
				{
					++End;
				}
				if (End > Column)
				{
					Painter.Rect(Left + (Size - Width) / 2 + Column, Top + (Size - Picture.Num()) / 2 + Row, End - Column, 1, Ink);
				}
				Column = FMath::Max(End, Column + 1);
			}
		}
	}

	/** Outline of a rectangle. */
	void Frame(RPGPanelSkin::FCanvas& Painter, float X, float Y, float Width, float Height, const FLinearColor& Color)
	{
		const int32 Left = FMath::RoundToInt32(X);
		const int32 Top = FMath::RoundToInt32(Y);
		const int32 W = FMath::RoundToInt32(Width);
		const int32 H = FMath::RoundToInt32(Height);
		Painter.Rect(Left, Top, W, 1, Color);
		Painter.Rect(Left, Top + H - 1, W, 1, Color);
		Painter.Rect(Left, Top, 1, H, Color);
		Painter.Rect(Left + W - 1, Top, 1, H, Color);
	}

	/** An empty or a filled box in front of something that can be chosen. 9 square. */
	void Box(RPGPanelSkin::FCanvas& Painter, float X, float Y, bool bFull, const FLinearColor& Color)
	{
		Frame(Painter, X, Y, 9.f, 9.f, bFull ? Color : Iron);
		if (bFull)
		{
			Painter.Rect(FMath::RoundToInt32(X) + 2, FMath::RoundToInt32(Y) + 2, 5, 5, Color);
		}
	}

	/** Cut off with dots when it is too long. */
	FString Fit(const FString& Text, EText Style, float Width)
	{
		FString Short = Text;
		while (Short.Len() > 3 && RPGPanelSkin::MeasureText(Short + (Short.Len() < Text.Len() ? TEXT("..") : TEXT("")), Style) > Width)
		{
			Short.LeftChopInline(1);
		}
		return Short.Len() < Text.Len() ? Short.TrimEnd() + TEXT("..") : Text;
	}

	/** Oaths that the weapons of a family can swear, in the order of the file. */
	TArray<const FRPGOathRow*> ListOaths(const URPGDataSubsystem& Data, ERPGWeaponFamily Family)
	{
		TArray<const FRPGOathRow*> Oaths;
		for (const FName& Id : Data.GetOathIds())
		{
			const FRPGOathRow* Oath = Data.FindOath(Id);
			if (Oath && Oath->Families.Contains(Family) && Oaths.Num() < MaxCards)
			{
				Oaths.Add(Oath);
			}
		}
		return Oaths;
	}

	FVector2f GetCard(int32 Index)
	{
		return FVector2f(RightX + (Index % CardColumns) * CardStepX, CardY + (Index / CardColumns) * CardStepY);
	}

	struct FAttackRow
	{
		FName Id;
		bool bAtWork = false;
		/** Leading attacks are always there. */
		bool bChosen = false;
	};
	TArray<FAttackRow> ListAttacks(const RPGWandCraft::FHeir& Heir)
	{
		TArray<FAttackRow> Attacks;
		for (const FName& Id : Heir.Leading)
		{
			Attacks.Add({ Id, true, false });
		}
		for (const FName& Id : Heir.Spare)
		{
			Attacks.Add({ Id, Id == Heir.Third, true });
		}
		Attacks.SetNum(FMath::Min(Attacks.Num(), ListRows));
		return Attacks;
	}

	/** "Unmoved", with its sign in front, one after the other. Returns where the next line begins. */
	float DrawDeeds(RPGPanelSkin::FCanvas& Painter, const URPGDataSubsystem& Data, const FRPGWandProps& Weapon, float X, float Y, float Width)
	{
		float Left = X;
		const auto Add = [&](const TArray<FName>& Ids, ESeal State)
		{
			for (const FName& Id : Ids)
			{
				const FRPGOathRow* Oath = Data.FindOath(Id);
				if (!Oath)
				{
					continue;
				}
				const FString& Name = State == ESeal::Broken ? Oath->ShameName : State == ESeal::Redeemed ? Oath->RedeemedName : Oath->HonourName;
				const float Needed = SealSize + 4.f + RPGPanelSkin::MeasureText(Name, EText::Small);
				if (Left > X && Left + Needed > X + Width)
				{
					Left = X;
					Y += SealSize + 2.f;
				}
				DrawSeal(Painter, Left, Y, *Oath, State);
				RPGPanelSkin::Text(Painter, Name, Left + SealSize + 4.f, Y + 4.f, EText::Small,
					State == ESeal::Broken ? ETone::Bad : State == ESeal::Redeemed ? ETone::Accent : State == ESeal::Dull ? ETone::Off : ETone::Good);
				Left += Needed + 9.f;
			}
		};
		Add(Weapon.Redeemed, ESeal::Redeemed);
		Add(Weapon.Honours, ESeal::Whole);
		Add(Weapon.Shames, ESeal::Broken);
		return Y + (Left > X ? SealSize + 3.f : 0.f);
	}

	/** Takes every key as long as a name is being written. */
	class FNameInput : public IInputProcessor
	{
	public:
		explicit FNameInput(const TSharedRef<SRPGCraftingPanel>& InPanel) : Panel(InPanel) {}

		virtual void Tick(const float DeltaTime, FSlateApplication& SlateApp, TSharedRef<ICursor> Cursor) override {}

		virtual bool HandleKeyDownEvent(FSlateApplication& SlateApp, const FKeyEvent& InKeyEvent) override
		{
			const TSharedPtr<SRPGCraftingPanel> Target = Panel.Pin();
			return Target.IsValid() && Target->HandleNameKey(InKeyEvent.GetKey());
		}

	private:
		TWeakPtr<SRPGCraftingPanel> Panel;
	};
}

SRPGCraftingPanel::~SRPGCraftingPanel()
{
	if (NameInput.IsValid() && FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(NameInput);
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Model

RPGWandCraft::FHeirPlan SRPGCraftingPanel::GetPlan(const FModel& Model) const
{
	const bool bSame = PlannedFor[0] == Model.Sockets[0] && PlannedFor[1] == Model.Sockets[1];
	return bSame ? HeirPlan : RPGWandCraft::FHeirPlan();
}

void SRPGCraftingPanel::BuildAnvil(FModel& Model) const
{
	using namespace RPGCraftingAnvilPrivate;
	const URPGDataSubsystem& Data = *Model.Data;
	Model.Page = Model.Inventory->GetAnvilPage();
	Model.bFight = !Model.Inventory->CanChangeWands(false);
	const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();

	switch (Model.Page)
	{
	case OathPage:
	{
		const FRPGOathRow* Oath = Data.FindOath(PickedOath);
		const bool bNew = Sworn && Oath && Oath->Families.Contains(Sworn->Wand.Family) && Sworn->Wand.OathId != PickedOath;
		Model.Action = bNew && !Model.bFight ? EAction::Swear : EAction::None;
		break;
	}
	case FamilyPage:
	{
		// The family of a weapon that is gone is no longer on the wall.
		TArray<FName> Known = Model.Wands;
		for (int32 Index = 0; Index < Known.Num(); ++Index)
		{
			if (const FRPGItemRow* Weapon = Data.FindItem(Known[Index]))
			{
				Known.Append(Weapon->Wand.Parents);
			}
		}
		Model.Root = Known.Contains(FamilyRoot) ? FamilyRoot : Sworn ? Sworn->Id : Model.Wands.Num() > 0 ? Model.Wands[0] : FName();
		Model.Action = Model.Wands.Contains(Model.Root) && !Model.bFight ? EAction::Rename : EAction::None;
		break;
	}
	default:
	{
		const FRPGItemRow* First = Data.FindItem(Model.Sockets[0]);
		const FRPGItemRow* Second = Data.FindItem(Model.Sockets[1]);
		if (First && Second)
		{
			if (First != Second && RPGWandCraft::MakeHeir(Data, *First, *Second, GetPlan(Model), false, Model.ResultWand, Model.ResultAttack, Model.Heir, &Model.Problem)
				&& !Model.bFight)
			{
				Model.Action = EAction::Merge;
			}
		}
		else if (const FRPGItemRow* Single = First ? First : Second)
		{
			const bool bCanUndo = Single->Wand.IsMerged() && !Single->Wand.bProven;
			Model.Action = bCanUndo && !Model.bFight ? EAction::TakeApart : EAction::None;
			if (Single->Wand.IsMerged() && Single->Wand.bProven)
			{
				Model.Problem = TEXT("It has made a name for itself. Its parents rest for good.");
			}
		}
		if (Model.bFight)
		{
			Model.Problem = TEXT("Nothing is forged in a fight.");
		}
		break;
	}
	}
}

TArray<SRPGCraftingPanel::FAncestor> SRPGCraftingPanel::ListFamily(const FModel& Model)
{
	using namespace RPGCraftingAnvilPrivate;
	TArray<FAncestor> Family;
	if (!Model.Data->FindItem(Model.Root))
	{
		return Family;
	}
	Family.Add({ Model.Root, FVector2f(RootX - RPGPanelSkin::SlotSize * 0.5f, PageY + 2.f), RPGPanelSkin::SlotSize, INDEX_NONE });
	// The weapon, its parents and theirs. Whoever wants to see more clicks on one of them.
	constexpr float Spread[2] = { 91.f, 45.f };
	constexpr float Height[2] = { ParentY, GrandparentY };
	int32 Begin = 0;
	for (int32 Depth = 0; Depth < 2; ++Depth)
	{
		const int32 End = Family.Num();
		for (int32 Child = Begin; Child < End; ++Child)
		{
			const FRPGItemRow* Weapon = Model.Data->FindItem(Family[Child].Id);
			const float Middle = Family[Child].Corner.X + Family[Child].Size * 0.5f;
			for (int32 Side = 0; Weapon && Weapon->Wand.IsMerged() && Side < 2; ++Side)
			{
				const float Center = FMath::RoundToFloat(Middle + (Side == 0 ? -Spread[Depth] : Spread[Depth]));
				Family.Add({ Weapon->Wand.Parents[Side], FVector2f(Center - Cell * 0.5f, Height[Depth]), Cell, Child });
			}
		}
		Begin = End;
	}
	return Family;
}

const FRPGOathRow* SRPGCraftingPanel::FindShownOath(const FModel& Model, const FHit& Hover) const
{
	const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();
	if (!Sworn)
	{
		return nullptr;
	}
	const TArray<const FRPGOathRow*> Oaths = RPGCraftingAnvilPrivate::ListOaths(*Model.Data, Sworn->Wand.Family);
	if (Hover.Area == EArea::Oath && Oaths.IsValidIndex(Hover.Index))
	{
		return Oaths[Hover.Index];
	}
	for (const FName& Id : { PickedOath, Sworn->Wand.OathId })
	{
		const FRPGOathRow* Oath = Model.Data->FindOath(Id);
		if (Oath && Oaths.Contains(Oath))
		{
			return Oath;
		}
	}
	return Oaths.IsEmpty() ? nullptr : Oaths[0];
}

// ---------------------------------------------------------------------------------------------------------------------
// Behaviour

bool SRPGCraftingPanel::HitTestAnvil(const FModel& Model, const FVector2f& Local, FHit& OutHit) const
{
	using namespace RPGCraftingAnvilPrivate;
	const auto Set = [&OutHit](EArea Area, int32 Index, FName Id)
	{
		OutHit.Area = Area;
		OutHit.Index = Index;
		OutHit.Id = Id;
		return true;
	};
	for (int32 Index = 0; Index < PageCount; ++Index)
	{
		if (IsWithin(Local, RightX + Index * TabStep, TabY, TabWidth, TabHeight))
		{
			return Set(EArea::Tab, Index, FName());
		}
	}

	if (Model.Page == OathPage)
	{
		const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();
		const int32 Count = Sworn ? ListOaths(*Model.Data, Sworn->Wand.Family).Num() : 0;
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const FVector2f Corner = GetCard(Index);
			if (IsWithin(Local, Corner.X, Corner.Y, CardWidth, CardHeight))
			{
				return Set(EArea::Oath, Index, FName());
			}
		}
		if (Sworn && IsWithin(Local, RightX, PageY, SocketSize, SocketSize))
		{
			// Only for its tooltip.
			return Set(EArea::Ancestor, INDEX_NONE, Sworn->Id);
		}
		return false;
	}
	if (Model.Page == FamilyPage)
	{
		const TArray<FAncestor> Family = ListFamily(Model);
		for (int32 Index = 0; Index < Family.Num(); ++Index)
		{
			if (IsWithin(Local, Family[Index].Corner.X, Family[Index].Corner.Y, Family[Index].Size, Family[Index].Size))
			{
				return Set(EArea::Ancestor, Index, Family[Index].Id);
			}
		}
		return false;
	}
	const TArray<FAttackRow> Attacks = ListAttacks(Model.Heir);
	for (int32 Index = 0; Index < Attacks.Num(); ++Index)
	{
		if (Attacks[Index].bChosen && IsWithin(Local, RightX, ListY + Index * ListStep, ListWidth, ListStep))
		{
			return Set(EArea::Attack, Index, FName());
		}
	}
	for (int32 Index = 0; Index < FMath::Min(Model.Heir.Honours.Num(), ListRows); ++Index)
	{
		if (IsWithin(Local, HonoursX, ListY + Index * ListStep, ListWidth, ListStep))
		{
			return Set(EArea::Honour, Index, FName());
		}
	}
	return false;
}

void SRPGCraftingPanel::ClickAnvil(const FModel& Model, const FHit& Hit)
{
	using namespace RPGCraftingAnvilPrivate;
	URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click"));
	RPGWandCraft::FHeirPlan Plan = GetPlan(Model);
	switch (Hit.Area)
	{
	case EArea::Tab:
		Model.Inventory->SetAnvilPage(Hit.Index);
		return;
	case EArea::Oath:
	{
		const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();
		const TArray<const FRPGOathRow*> Oaths = Sworn ? ListOaths(*Model.Data, Sworn->Wand.Family) : TArray<const FRPGOathRow*>();
		PickedOath = Oaths.IsValidIndex(Hit.Index) ? Oaths[Hit.Index]->Id : FName();
		return;
	}
	case EArea::Ancestor:
		if (Model.Page == FamilyPage)
		{
			FamilyRoot = Hit.Id;
		}
		return;
	case EArea::Attack:
	{
		// A second click leaves the place empty, for something that sleeps.
		const TArray<FAttackRow> Attacks = ListAttacks(Model.Heir);
		const FName Id = Attacks.IsValidIndex(Hit.Index) ? Attacks[Hit.Index].Id : FName();
		Plan.Third = Id == Model.Heir.Third ? FName() : Id;
		Plan.bThirdChosen = true;
		break;
	}
	case EArea::Honour:
	{
		const FName Id = Model.Heir.Honours.IsValidIndex(Hit.Index) ? Model.Heir.Honours[Hit.Index] : FName();
		Plan.Awake = Model.Heir.Awake;
		Plan.bAwakeChosen = true;
		if (Plan.Awake.Remove(Id) == 0)
		{
			// The one that was there for the longest makes room.
			if (Plan.Awake.Num() >= RPGWandCraft::MaxHonours)
			{
				Plan.Awake.RemoveAt(0);
			}
			Plan.Awake.Add(Id);
		}
		break;
	}
	default:
		return;
	}
	HeirPlan = Plan;
	PlannedFor[0] = Model.Sockets[0];
	PlannedFor[1] = Model.Sockets[1];
}

void SRPGCraftingPanel::BeginNaming(const FModel& Model)
{
	const FRPGItemRow* Weapon = Model.Data->FindItem(Model.Root);
	if (!Weapon || !FSlateApplication::IsInitialized())
	{
		return;
	}
	bNaming = true;
	NamedWeapon = Weapon->Id;
	NewName = Weapon->DisplayName.Left(RPGCraftingAnvilPrivate::MaxNameLength);
	// Before the menus, which listen to some letters as well.
	NameInput = MakeShared<RPGCraftingAnvilPrivate::FNameInput>(SharedThis(this));
	FSlateApplication::Get().RegisterInputPreProcessor(NameInput, 0);
	FSlateApplication::Get().SetKeyboardFocus(SharedThis(this), EFocusCause::SetDirectly);
}

void SRPGCraftingPanel::EndNaming(bool bKeep)
{
	if (!bNaming)
	{
		return;
	}
	// First, because giving the focus away comes back here.
	bNaming = false;
	FModel Model;
	if (bKeep && BuildModel(Model))
	{
		Model.Inventory->RenameWand(NamedWeapon, NewName);
	}
	if (FSlateApplication::IsInitialized())
	{
		FSlateApplication::Get().UnregisterInputPreProcessor(NameInput);
		FSlateApplication::Get().SetAllUserFocusToGameViewport();
	}
	NameInput.Reset();
}

bool SRPGCraftingPanel::HandleNameKey(const FKey& Key)
{
	FModel Model;
	if (!bNaming || !BuildModel(Model) || !Model.Inventory->IsCraftingOpen())
	{
		EndNaming(false);
		return false;
	}
	if (Key == EKeys::Enter || Key == EKeys::Escape)
	{
		EndNaming(Key == EKeys::Enter);
	}
	else if (Key == EKeys::BackSpace)
	{
		NewName.LeftChopInline(1);
	}
	return true;
}

FReply SRPGCraftingPanel::OnKeyChar(const FGeometry& MyGeometry, const FCharacterEvent& InCharacterEvent)
{
	if (!bNaming)
	{
		return FReply::Unhandled();
	}
	const TCHAR Letter = InCharacterEvent.GetCharacter();
	// What the pixel font cannot draw would be a name that nobody can read.
	if (Letter >= 32 && Letter < 127 && NewName.Len() < RPGCraftingAnvilPrivate::MaxNameLength)
	{
		NewName.AppendChar(Letter);
	}
	return FReply::Handled();
}

void SRPGCraftingPanel::OnFocusLost(const FFocusEvent& InFocusEvent)
{
	SLeafWidget::OnFocusLost(InFocusEvent);
	EndNaming(false);
}

// ---------------------------------------------------------------------------------------------------------------------
// Painting

void SRPGCraftingPanel::AddDeeds(TArray<FLine>& Lines, const URPGDataSubsystem& Data, const FRPGItemRow& Weapon, float Width)
{
	using RPGPanelSkin::ETone;
	const FRPGWandProps& Wand = Weapon.Wand;
	const auto Add = [&Lines, Width](const FString& Text, ETone Tone)
	{
		for (const FString& Part : RPGPanelSkin::Wrap(Text, RPGPanelSkin::EText::Body, Width))
		{
			FLine& Line = Lines.AddDefaulted_GetRef();
			Line.Text = Part;
			Line.Tone = Tone;
		}
	};
	if (const FRPGOathRow* Oath = Data.FindOath(Wand.OathId))
	{
		Add(FString::Printf(TEXT("\"%s\""), *Oath->Words), ETone::Normal);
	}
	for (const FName& Id : Wand.Redeemed)
	{
		if (const FRPGOathRow* Oath = Data.FindOath(Id))
		{
			Add(FString::Printf(TEXT("%s: %s"), *Oath->RedeemedName, *Oath->RedeemedText), ETone::Accent);
		}
	}
	for (const FName& Id : Wand.Honours)
	{
		if (const FRPGOathRow* Oath = Data.FindOath(Id))
		{
			Add(FString::Printf(TEXT("%s: %s"), *Oath->HonourName, *Oath->HonourText), ETone::Good);
		}
	}
	for (const FName& Id : Wand.Shames)
	{
		if (const FRPGOathRow* Oath = Data.FindOath(Id))
		{
			Add(FString::Printf(TEXT("%s: %s"), *Oath->ShameName, *Oath->ShameText), ETone::Bad);
		}
	}
}

void SRPGCraftingPanel::DrawButton(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover, const FString& Label) const
{
	using namespace RPGCraftingAnvilPrivate;
	RPGPanelSkin::Button(Painter, Origin.X + ButtonX, Origin.Y + ButtonY, ButtonWidth, ButtonHeight, Model.bFight ? FString(TEXT("Not in a fight")) : Label,
		Model.Action == EAction::None ? RPGPanelSkin::EButton::Disabled : Hover.Area == EArea::Action ? RPGPanelSkin::EButton::Hovered : RPGPanelSkin::EButton::Ready);
}

void SRPGCraftingPanel::DrawAnvil(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingAnvilPrivate;
	static const TCHAR* const Names[PageCount] = { TEXT("Oath"), TEXT("Heir"), TEXT("Family") };
	for (int32 Index = 0; Index < PageCount; ++Index)
	{
		RPGPanelSkin::Tab(Painter, Origin.X + RightX + Index * TabStep, Origin.Y + TabY, TabWidth, TabHeight, Names[Index], Model.Page == Index,
			Hover.Area == EArea::Tab && Hover.Index == Index);
	}
	switch (Model.Page)
	{
	case OathPage: DrawOaths(Painter, Model, Origin, Hover); break;
	case FamilyPage: DrawFamily(Painter, Model, Origin, Hover); break;
	default: DrawMerge(Painter, Model, Origin, Hover); break;
	}
}

void SRPGCraftingPanel::DrawOaths(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingAnvilPrivate;
	const float X = Origin.X + RightX;
	const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();
	RPGPanelSkin::FSlotLook Look;
	if (Sworn)
	{
		Look.Rarity = Sworn->Rarity;
	}
	RPGPanelSkin::Slot(Painter, X, Origin.Y + PageY, SocketSize, Look);
	if (!Sworn)
	{
		RPGPanelSkin::EmptyIcon(Painter, X, Origin.Y + PageY, SocketSize, RPGPanelSkin::EEmpty::Wand);
		RPGPanelSkin::Text(Painter, TEXT("The first key is empty. Click on a weapon."), X + 60.f, Origin.Y + PageY + 20.f, EText::Body, ETone::Dim);
		return;
	}
	DrawWand(Painter, *Model.Data, Sworn, X, Origin.Y + PageY, SocketSize);

	// Who swears, and how it stands
	const FRPGWandProps& Wand = Sworn->Wand;
	const float TextX = X + SocketSize + 9.f;
	RPGPanelSkin::Text(Painter, Fit(Sworn->DisplayName, EText::Heading, 196.f), TextX, Origin.Y + PageY + 2.f, EText::Heading, RPGPanelSkin::GetRarityColor(Sworn->Rarity));
	const FRPGOathRow* Oath = Model.Data->FindOath(Wand.OathId);
	RPGPanelSkin::Text(Painter, Oath ? FString::Printf(TEXT("\"%s\""), *Oath->Words) : FString(TEXT("It has sworn nothing yet.")), TextX, Origin.Y + PageY + 17.f, EText::Body,
		Oath ? ETone::Normal : ETone::Dim);
	DrawDeeds(Painter, *Model.Data, Wand, TextX, Origin.Y + PageY + 33.f, RightWidth - SocketSize - 9.f);
	if (Oath)
	{
		const float CountX = X + RightWidth - 3.f * 12.f;
		const auto DrawCount = [&](const TCHAR* Label, int32 Number, float Y, const FLinearColor& Color)
		{
			RPGPanelSkin::Text(Painter, Label, CountX - 6.f, Y + 1.f, EText::Small, ETone::Dim, ERPGTextAlign::Right);
			for (int32 Index = 0; Index < RPGWandCraft::FightsNeeded; ++Index)
			{
				Box(Painter, CountX + Index * 12.f, Y, Index < Number, Color);
			}
		};
		DrawCount(TEXT("Kept"), Wand.KeptFights, Origin.Y + PageY + 2.f, Oath->Color);
		DrawCount(TEXT("Broken"), Wand.BrokenFights, Origin.Y + PageY + 15.f, Wound);
	}

	// The oaths
	const TArray<const FRPGOathRow*> Oaths = ListOaths(*Model.Data, Wand.Family);
	for (int32 Index = 0; Index < Oaths.Num(); ++Index)
	{
		const FRPGOathRow& Card = *Oaths[Index];
		const FVector2f Corner = Origin + GetCard(Index);
		const bool bSworn = Card.Id == Wand.OathId;
		const bool bPicked = Card.Id == PickedOath && !bSworn;
		const bool bHovered = Hover.Area == EArea::Oath && Hover.Index == Index;
		RPGPanelSkin::Band(Painter, Corner.X, Corner.Y, CardWidth, CardHeight);
		Frame(Painter, Corner.X, Corner.Y, CardWidth, CardHeight, bSworn ? Card.Color : bPicked ? Gold : bHovered ? RPGPanelSkin::GetToneColor(ETone::Normal) : Iron);
		const bool bShame = Wand.HasShame(Card.Id);
		const bool bRedeemed = Wand.HasRedeemed(Card.Id);
		DrawSeal(Painter, Corner.X + 5.f, Corner.Y + 4.f, Card, bShame ? ESeal::Broken : bRedeemed ? ESeal::Redeemed : ESeal::Whole);
		const float Room = CardWidth - 30.f;
		const EText Style = RPGPanelSkin::MeasureText(Card.Words, EText::Body) <= Room ? EText::Body : EText::Small;
		RPGPanelSkin::Text(Painter, Card.Words, Corner.X + 26.f, Corner.Y + 8.f, Style, bSworn || bPicked || bHovered ? ETone::Normal : ETone::Dim);
		if (bRedeemed || Wand.HasHonour(Card.Id))
		{
			RPGPanelSkin::Sign(Painter, RPGPanelSkin::ESign::Check, Corner.X + CardWidth - 9.f, Corner.Y - 4.f);
		}
	}

	// What the one that is meant asks for and gives
	const FRPGOathRow* Shown = FindShownOath(Model, Hover);
	if (!Shown)
	{
		return;
	}
	RPGPanelSkin::Rule(Painter, X - 6.f, Origin.Y + ExplainY - 6.f, RightWidth + 10.f, 1.f);
	struct FPart
	{
		const TCHAR* Label;
		FString Text;
		ETone Tone;
	};
	const FPart Parts[] = {
		{ TEXT("Rule"), Shown->RuleText, ETone::Normal },
		{ TEXT("Fervour"), TEXT("Wider blows, then a second blow. Then: ") + Shown->PowerText, ETone::Accent },
		{ TEXT("3 x kept"), Shown->HonourName + TEXT(": ") + Shown->HonourText, ETone::Good },
		{ TEXT("3 x broken"), Shown->ShameName + TEXT(": ") + Shown->ShameText, ETone::Bad },
		{ TEXT("Its heir"), TEXT("Redeems it as ") + Shown->RedeemedName + TEXT(": ") + Shown->RedeemedText, ETone::Accent } };
	const float LineHeight = RPGPanelSkin::GetLineHeight(EText::Small);
	float Y = Origin.Y + ExplainY;
	for (const FPart& Part : Parts)
	{
		RPGPanelSkin::Text(Painter, Part.Label, X, Y, EText::Small, ETone::Dim);
		FString Rest = Part.Text;
		while (!Rest.IsEmpty() && Y + LineHeight <= Origin.Y + WindowHeight - 21.f)
		{
			// Further down the button stands in the way.
			const float Room = (Y + LineHeight <= Origin.Y + ButtonY - 2.f ? RightWidth : NarrowWidth) - ExplainLabel;
			TArray<FString> Lines = RPGPanelSkin::Wrap(Rest, EText::Small, Room);
			if (Lines.IsEmpty())
			{
				break;
			}
			RPGPanelSkin::Text(Painter, Lines[0], X + ExplainLabel, Y, EText::Small, Part.Tone);
			Y += LineHeight;
			Lines.RemoveAt(0);
			Rest = FString::Join(Lines, TEXT(" "));
		}
		Y += 1.f;
	}
	const bool bIsSworn = Shown->Id == Wand.OathId && (PickedOath.IsNone() || PickedOath == Wand.OathId);
	DrawButton(Painter, Model, Origin, Hover, bIsSworn ? TEXT("Sworn") : TEXT("Swear"));
}

void SRPGCraftingPanel::DrawHeir(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingAnvilPrivate;
	const float X = Origin.X + RightX;
	const URPGDataSubsystem& Data = *Model.Data;
	RPGPanelSkin::Rule(Painter, X - 6.f, Origin.Y + NumbersY, RightWidth + 10.f, 1.f);

	// Without two weapons: what an heir is, or what this one is.
	if (Model.Heir.Leading.IsEmpty())
	{
		const FRPGItemRow* First = Data.FindItem(Model.Sockets[0]);
		const FRPGItemRow* Single = First ? First : Data.FindItem(Model.Sockets[1]);
		const FRPGSpellRow* Attack = FindAttack(Data, Single);
		TArray<FLine> Lines;
		if (Single && Attack)
		{
			AddDeeds(Lines, Data, *Single, RightWidth);
			AddDescription(Lines, RPGClasses::GetResource(Model.Inventory->GetOwner()), *Single, *Attack, RightWidth);
		}
		else
		{
			const TCHAR* const Paragraphs[] = {
				TEXT("Two weapons have an heir. It fights with the attacks of both, three at most, and carries on their honours and shames."),
				TEXT("Then it swears an oath of its own. By keeping the one that a parent broke, it turns the shame into the strongest kind of honour."),
				TEXT("What an heir has no room for sleeps in its blood, and may wake up in one of its own heirs.") };
			for (const TCHAR* Paragraph : Paragraphs)
			{
				const int32 Start = Lines.Num();
				for (const FString& Part : RPGPanelSkin::Wrap(Paragraph, EText::Body, RightWidth))
				{
					FLine& Line = Lines.AddDefaulted_GetRef();
					Line.Text = Part;
					Line.Tone = ETone::Dim;
				}
				if (Lines.IsValidIndex(Start))
				{
					Lines[Start].Gap = 6.f;
				}
			}
		}
		DrawLines(Painter, Lines, X, Origin.Y + NumbersY + 8.f, RightWidth, Origin.Y + ButtonY - 4.f);
		return;
	}

	// Its attacks. The numbers of all of them together are in the tooltip of the heir.
	const RPGWandCraft::FHeir& Heir = Model.Heir;
	const bool bPick = Heir.Spare.Num() > 0;
	RPGPanelSkin::Text(Painter, bPick ? TEXT("Fights with. Pick the third") : TEXT("Fights with"), X, Origin.Y + ListY - 14.f, EText::Heading, ETone::Dim);
	const TArray<FAttackRow> Attacks = ListAttacks(Heir);
	for (int32 Index = 0; Index < Attacks.Num(); ++Index)
	{
		const FAttackRow& Row = Attacks[Index];
		const float Y = Origin.Y + ListY + Index * ListStep;
		const bool bHovered = Hover.Area == EArea::Attack && Hover.Index == Index;
		const FRPGSpellRow* Attack = Data.FindSpell(Row.Id);
		if (!Attack)
		{
			continue;
		}
		if (Row.bChosen)
		{
			Box(Painter, X, Y + 1.f, Row.bAtWork, Gold);
		}
		RPGPanelSkin::ElementIcon(Painter, X + 13.f, Y, Attack->Element);
		RPGPanelSkin::Text(Painter, Fit(Attack->DisplayName, EText::Body, ListWidth - 30.f), X + 28.f, Y + 2.f, EText::Body,
			bHovered || Row.bAtWork ? ETone::Normal : ETone::Off);
	}

	// Its honours and shames
	const float SideX = Origin.X + HonoursX;
	const bool bTooMany = Heir.Honours.Num() > RPGWandCraft::MaxHonours;
	RPGPanelSkin::Text(Painter, bTooMany ? TEXT("Carries on. Pick three") : TEXT("Carries on"), SideX, Origin.Y + ListY - 14.f, EText::Heading, ETone::Dim);
	int32 Line = 0;
	for (; Line < FMath::Min(Heir.Honours.Num(), ListRows); ++Line)
	{
		const FRPGOathRow* Oath = Data.FindOath(Heir.Honours[Line]);
		if (!Oath)
		{
			continue;
		}
		const float Y = Origin.Y + ListY + Line * ListStep;
		const bool bAwake = Heir.Awake.Contains(Oath->Id);
		const bool bRedeemed = Model.ResultWand.Wand.HasRedeemed(Oath->Id);
		const bool bHovered = Hover.Area == EArea::Honour && Hover.Index == Line;
		Box(Painter, SideX, Y + 1.f, bAwake, Gold);
		RPGPanelSkin::Text(Painter, bRedeemed ? Oath->RedeemedName : Oath->HonourName, SideX + 14.f, Y + 2.f, EText::Body,
			bHovered ? ETone::Normal : !bAwake ? ETone::Off : bRedeemed ? ETone::Accent : ETone::Good);
		Painter.Rect(FMath::RoundToInt32(SideX + ListWidth) - 7, FMath::RoundToInt32(Y) + 2, 7, 7, bAwake ? Oath->Color : Iron);
	}
	for (int32 Index = 0; Index < Heir.Shames.Num() && Line < ListRows; ++Index, ++Line)
	{
		if (const FRPGOathRow* Oath = Data.FindOath(Heir.Shames[Index]))
		{
			const float Y = Origin.Y + ListY + Line * ListStep;
			RPGPanelSkin::Text(Painter, Oath->ShameName + TEXT(", to be redeemed"), SideX + 14.f, Y + 2.f, EText::Body, ETone::Bad);
			Painter.Rect(FMath::RoundToInt32(SideX + ListWidth) - 7, FMath::RoundToInt32(Y) + 2, 7, 7, Wound);
		}
	}
	if (Line == 0)
	{
		RPGPanelSkin::Text(Painter, TEXT("No honour and no shame"), SideX, Origin.Y + ListY + 2.f, EText::Body, ETone::Off);
	}

	// The blood
	FString Note;
	if (Heir.Blood.Num() > 0)
	{
		TArray<FString> Names;
		for (const FName& Id : Heir.Blood)
		{
			const FRPGOathRow* Oath = Data.FindOath(Id);
			const FRPGSpellRow* Attack = Data.FindSpell(Id);
			Names.Add(Oath ? Oath->HonourName : Attack ? Attack->DisplayName : Id.ToString());
		}
		Note = FString::Printf(TEXT("Blood may come back, %d%% for each, one at most: %s"), FMath::RoundToInt(RPGWandCraft::BloodChance * 100.f), *FString::Join(Names, TEXT(", ")));
	}
	else if (Model.ResultWand.Wand.SleepingAttacks.Num() + Model.ResultWand.Wand.SleepingHonours.Num() > 0)
	{
		Note = TEXT("The rest sleeps in its blood. It can only wake in an heir that has a place free.");
	}
	const TArray<FString> Lines = RPGPanelSkin::Wrap(Note, EText::Small, NarrowWidth);
	for (int32 Index = 0; Index < FMath::Min(Lines.Num(), 4); ++Index)
	{
		RPGPanelSkin::Text(Painter, Lines[Index], X, Origin.Y + BloodY + Index * RPGPanelSkin::GetLineHeight(EText::Small), EText::Small, ETone::Accent);
	}
}

bool SRPGCraftingPanel::DrawChoiceTooltip(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FHit& Hover) const
{
	using namespace RPGCraftingAnvilPrivate;
	FString Name;
	FString Text;
	if (Hover.Area == EArea::Attack)
	{
		const TArray<FAttackRow> Attacks = ListAttacks(Model.Heir);
		const FRPGSpellRow* Attack = Attacks.IsValidIndex(Hover.Index) ? Model.Data->FindSpell(Attacks[Hover.Index].Id) : nullptr;
		Name = Attack ? Attack->DisplayName : FString();
		Text = Attack ? Attack->Description : FString();
	}
	else if (Hover.Area == EArea::Honour && Model.Heir.Honours.IsValidIndex(Hover.Index))
	{
		const FRPGOathRow* Oath = Model.Data->FindOath(Model.Heir.Honours[Hover.Index]);
		const bool bRedeemed = Oath && Model.ResultWand.Wand.HasRedeemed(Oath->Id);
		Name = !Oath ? FString() : bRedeemed ? Oath->RedeemedName : Oath->HonourName;
		Text = !Oath ? FString() : bRedeemed ? Oath->RedeemedText : Oath->HonourText;
	}
	if (Name.IsEmpty())
	{
		return false;
	}
	constexpr float Padding = 10.f;
	TArray<FLine> Lines;
	Lines.AddDefaulted_GetRef().Text = Name;
	Lines[0].Style = EText::Heading;
	for (const FString& Part : RPGPanelSkin::Wrap(Text, EText::Body, TooltipWidth - 2.f * Padding))
	{
		Lines.AddDefaulted_GetRef().Text = Part;
	}
	const float Height = GetHeight(Lines) + 2.f * Padding - 1.f;
	const FVector2f Screen = Painter.GetSize();
	const float X = FMath::FloorToFloat(FMath::Min(MousePoint.X + 12.f, Screen.X - TooltipWidth - 4.f));
	const float Y = FMath::FloorToFloat(FMath::Clamp(MousePoint.Y + 7.f, 4.f, FMath::Max(4.f, Screen.Y - Height - 4.f)));
	RPGPanelSkin::Tooltip(Painter, X, Y, TooltipWidth, Height, Model.ResultWand.Rarity);
	DrawLines(Painter, Lines, X + Padding, Y + Padding + 1.f, TooltipWidth - 2.f * Padding, Y + Height);
	return true;
}

void SRPGCraftingPanel::DrawFamily(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingAnvilPrivate;
	const URPGDataSubsystem& Data = *Model.Data;
	const float X = Origin.X + RightX;
	const FRPGItemRow* Root = Data.FindItem(Model.Root);
	if (!Root)
	{
		RPGPanelSkin::Text(Painter, TEXT("No weapon, no family."), X, Origin.Y + PageY + 8.f, EText::Body, ETone::Dim);
		return;
	}
	const TArray<FAncestor> Family = ListFamily(Model);

	// The branches first, below the pictures
	for (const FAncestor& Member : Family)
	{
		if (!Family.IsValidIndex(Member.Child))
		{
			continue;
		}
		const FAncestor& Child = Family[Member.Child];
		const float ChildX = Origin.X + Child.Corner.X + Child.Size * 0.5f;
		const float ParentX = Origin.X + Member.Corner.X + Member.Size * 0.5f;
		const float Bend = Origin.Y + Member.Corner.Y - 7.f;
		const float ChildBottom = Origin.Y + Child.Corner.Y + Child.Size;
		RPGPanelSkin::Rule(Painter, ChildX, ChildBottom, 1.f, Bend - ChildBottom);
		RPGPanelSkin::Rule(Painter, FMath::Min(ChildX, ParentX), Bend, FMath::Abs(ParentX - ChildX) + 1.f, 1.f);
		RPGPanelSkin::Rule(Painter, ParentX, Bend, 1.f, 7.f);
	}
	for (int32 Index = 0; Index < Family.Num(); ++Index)
	{
		const FAncestor& Member = Family[Index];
		const FRPGItemRow* Weapon = Data.FindItem(Member.Id);
		const FVector2f Corner = Origin + Member.Corner;
		RPGPanelSkin::FSlotLook Look;
		if (Weapon)
		{
			Look.Rarity = Weapon->Rarity;
		}
		Look.bHovered = Hover.Area == EArea::Ancestor && Hover.Index == Index;
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, Member.Size, Look);
		DrawWand(Painter, Data, Weapon, Corner.X, Corner.Y, Member.Size);
		if (!Weapon || Index == 0)
		{
			continue;
		}
		// The oath it had at the end, beside its picture
		if (const FRPGOathRow* Oath = Data.FindOath(Weapon->Wand.OathId))
		{
			DrawSeal(Painter, Corner.X + Member.Size + 3.f, Corner.Y, *Oath, ESeal::Dull);
		}
		float DeedX = Corner.X + Member.Size + 3.f;
		const auto AddDots = [&](const TArray<FName>& Ids, const FLinearColor* Color)
		{
			for (const FName& Id : Ids)
			{
				if (const FRPGOathRow* Oath = Data.FindOath(Id))
				{
					Painter.Rect(FMath::RoundToInt32(DeedX), FMath::RoundToInt32(Corner.Y) + 20, 5, 5, Color ? *Color : Oath->Color);
					DeedX += 7.f;
				}
			}
		};
		AddDots(Weapon->Wand.Redeemed, &Gold);
		AddDots(Weapon->Wand.Honours, nullptr);
		AddDots(Weapon->Wand.Shames, &Wound);
		if (Member.Corner.Y >= GrandparentY && Weapon->Wand.IsMerged())
		{
			// There is more behind it.
			RPGPanelSkin::Text(Painter, TEXT("..."), Corner.X + Member.Size * 0.5f, Corner.Y + Member.Size + 2.f, EText::Small, ETone::Dim, ERPGTextAlign::Center);
		}
	}

	// The weapon that is meant: under the mouse, or the youngest
	const FRPGItemRow* Shown = Hover.Area == EArea::Ancestor && Data.FindItem(Hover.Id) ? Data.FindItem(Hover.Id) : Root;
	const bool bWrites = bNaming && NamedWeapon == Root->Id;
	const float NameX = Origin.X + RootX + RPGPanelSkin::SlotSize * 0.5f + 8.f;
	const float NameWidth = X + RightWidth - NameX;
	const bool bBlink = FMath::Fmod(FSlateApplication::Get().GetCurrentTime(), 1.0) < 0.55;
	const TArray<FString> NameLines = RPGPanelSkin::Wrap(bWrites ? NewName + (bBlink ? TEXT("_") : TEXT(" ")) : Root->DisplayName, EText::Heading, NameWidth);
	for (int32 Index = 0; Index < FMath::Min(NameLines.Num(), 3); ++Index)
	{
		RPGPanelSkin::Text(Painter, NameLines[Index], NameX, Origin.Y + PageY + 4.f + Index * 13.f, EText::Heading, bWrites ? Gold : RPGPanelSkin::GetRarityColor(Root->Rarity));
	}
	const FString Line = RPGWandCraft::GetLineName(Data, *Root);
	const FString Descent = Root->Wand.Generation > 1 ? FString::Printf(TEXT("%s of the line of the %s"), *RPGWandCraft::ToRoman(Root->Wand.Generation), *Line)
		: FString::Printf(TEXT("Founder of the line of the %s"), *Line);
	const TArray<FString> DescentLines = RPGPanelSkin::Wrap(Descent, EText::Body, RootX - RightX - 40.f);
	for (int32 Index = 0; Index < DescentLines.Num(); ++Index)
	{
		RPGPanelSkin::Text(Painter, DescentLines[Index], X, Origin.Y + PageY + 4.f + Index * 13.f, EText::Body, ETone::Dim);
	}
	if (!Root->Wand.IsMerged())
	{
		RPGPanelSkin::Text(Painter, TEXT("It has no parents. Forge it an heir, and a family begins."), Origin.X + RootX, Origin.Y + ParentY + 20.f, EText::Body, ETone::Off, ERPGTextAlign::Center);
	}

	RPGPanelSkin::Rule(Painter, X - 6.f, Origin.Y + DetailY - 7.f, RightWidth + 10.f, 1.f);
	const FRPGOathRow* Oath = Data.FindOath(Shown->Wand.OathId);
	float Y = Origin.Y + DetailY;
	RPGPanelSkin::Text(Painter, Fit(Shown->DisplayName, EText::Body, NarrowWidth), X, Y, EText::Body);
	Y += 14.f;
	RPGPanelSkin::Text(Painter, Oath ? FString::Printf(TEXT("Swore \"%s\""), *Oath->Words) : FString(TEXT("Swore nothing")), X, Y, EText::Small, ETone::Dim);
	Y += 13.f;
	const bool bDeeds = Shown->Wand.Honours.Num() + Shown->Wand.Redeemed.Num() + Shown->Wand.Shames.Num() > 0;
	if (bDeeds)
	{
		DrawDeeds(Painter, Data, Shown->Wand, X, Y, NarrowWidth);
	}
	else
	{
		RPGPanelSkin::Text(Painter, TEXT("No honour and no shame"), X, Y + 2.f, EText::Small, ETone::Off);
	}
	DrawButton(Painter, Model, Origin, Hover, bWrites ? TEXT("Done") : TEXT("Rename"));
}
