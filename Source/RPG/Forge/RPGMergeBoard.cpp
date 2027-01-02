#include "Forge/RPGMergeBoard.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Crafting/RPGBond.h"
#include "Crafting/RPGWandCraft.h"
#include "Forge/RPGForgeParts.h"
#include "Loot/RPGInventoryComponent.h"
#include "UI/Art/RPGItemArt.h"

namespace RPGMergeBoardLayout
{
	using RPGAltar::EClaws;

	constexpr int32 Inset = 15;
	constexpr int32 Cell = 38;
	constexpr int32 Gap = 5;
	constexpr int32 LabelHeight = 14;
	constexpr float SmallLine = 11.f;

	/** Where each group begins, below the top of the page. */
	constexpr int32 BondsY = 34;
	constexpr int32 BondHeight = 22;
	constexpr int32 WordsY = BondsY + 2 * (BondHeight + 5) + 4;
	constexpr int32 GraftY = WordsY + 46;
	constexpr int32 HeadsY = GraftY + 30 + LabelHeight;
	constexpr int32 TraitsY = HeadsY + Cell + 10 + LabelHeight;
	constexpr int32 TraitHeight = 17;
	constexpr int32 HeartsY = TraitsY + 3 * (TraitHeight + 2) + 5 + LabelHeight;
	constexpr int32 BlowsY = HeartsY + Cell + 10 + LabelHeight;

	/** What is on, on wood. */
	const FLinearColor Lit(FColor(110, 62, 18));
	const FLinearColor Unlit(FColor(14, 11, 16));

	struct FGraftName
	{
		FName Id;
		const TCHAR* Label;
	};

	TConstArrayView<FGraftName> GetGrafts()
	{
		static const FGraftName All[] = { { RPGBond::ThirdBlow, TEXT("Third blow") }, { RPGBond::Dodge, TEXT("Dodge") }, { RPGBond::Kill, TEXT("Kill") } };
		return All;
	}

	FString GetTraitLabel(ERPGWandTrait Trait)
	{
		return RPGWandCraft::GetTraitName(Trait);
	}

	void Heading(FRPGArtPainter& Painter, const TCHAR* Words, float X, float Y, ERPGTextAlign Align = ERPGTextAlign::Left)
	{
		Painter.Text(Words, X, Y, ERPGPixelFont::Small, RPGArtColor::Muted, Align);
	}
}

void FRPGMergeBoard::Open(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, FName InFirst, FName InSecond)
{
	First = InFirst;
	Second = InSecond;
	const FRPGItemRow* A = Data.FindItem(First);
	const FRPGItemRow* B = Data.FindItem(Second);
	if (!A || !B)
	{
		Close();
		return;
	}
	Offer = RPGMerge::ListOffer(Data, *A, *B);
	// The first bond that these two can have
	for (const FRPGBondRow& Bond : RPGBond::GetBonds())
	{
		Plan = RPGMerge::Suggest(Data, *A, *B, Bond.Id);
		WorkOut(Data);
		if (bGood)
		{
			break;
		}
	}
}

bool FRPGMergeBoard::IsStillTrue(const URPGInventoryComponent& Inventory, FName OnAnvil) const
{
	return First == OnAnvil && Inventory.GetWands().Contains(First) && Inventory.GetWands().Contains(Second);
}

void FRPGMergeBoard::WorkOut(const URPGDataSubsystem& Data)
{
	const FRPGItemRow* A = Data.FindItem(First);
	const FRPGItemRow* B = Data.FindItem(Second);
	Problem.Reset();
	bGood = A && B && RPGMerge::Make(Data, *A, *B, Plan, Result, &Problem);
}

TArray<FRPGMergeBoard::FSpot> FRPGMergeBoard::MakeSpots(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left) const
{
	using namespace RPGMergeBoardLayout;
	TArray<FSpot> Spots;
	const int32 X = Left.X + Inset;
	const int32 Width = Left.W - 2 * Inset;
	const auto Add = [&Spots](int32 AtX, int32 AtY, int32 W, int32 H, ESpot Kind, FName Id, int32 Index)
	{
		FSpot& Spot = Spots.AddDefaulted_GetRef();
		Spot.Area = { AtX, AtY, W, H };
		Spot.Kind = Kind;
		Spot.Id = Id;
		Spot.Index = Index;
	};

	const TArray<FRPGBondRow>& Bonds = RPGBond::GetBonds();
	const int32 Half = (Width - 6) / 2;
	for (int32 Index = 0; Index < Bonds.Num(); ++Index)
	{
		Add(X + (Index % 2) * (Half + 6), Left.Y + BondsY + (Index / 2) * (BondHeight + 5), Half, BondHeight, ESpot::Bond, Bonds[Index].Id, Index);
	}
	if (Plan.Bond == RPGBond::Grafted)
	{
		const int32 Third = (Width - 8) / 3;
		for (int32 Index = 0; Index < GetGrafts().Num(); ++Index)
		{
			Add(X + Index * (Third + 4), Left.Y + GraftY, Third, TraitHeight, ESpot::Graft, GetGrafts()[Index].Id, Index);
		}
	}

	const int32 Most = (Width + Gap) / (Cell + Gap);
	int32 Column = 0;
	for (const TArray<FName>* Heads : { &Offer.FirstHeads, &Offer.SecondHeads })
	{
		for (const FName& Head : *Heads)
		{
			if (Column < Most)
			{
				Add(X + Column * (Cell + Gap), Left.Y + HeadsY, Cell, Cell, ESpot::Head, Head, Column);
			}
			++Column;
		}
	}
	for (int32 Index = 0; Index < FMath::Min(6, Offer.Traits.Num()); ++Index)
	{
		Add(X + (Index % 2) * (Half + 6), Left.Y + TraitsY + (Index / 2) * (TraitHeight + 2), Half, TraitHeight, ESpot::Trait, NAME_None, Index);
	}

	// Grips from the right, hearts from the left.
	const int32 Grips = FMath::Min(2, Offer.Grips.Num());
	for (int32 Index = 0; Index < Grips; ++Index)
	{
		Add(Left.X + Left.W - Inset - (Grips - Index) * (Cell + Gap) + Gap, Left.Y + HeartsY, Cell, Cell, ESpot::Grip, Offer.Grips[Index], Index);
	}
	for (int32 Index = 0; Index < FMath::Min(Most - Grips, Offer.Hearts.Num()); ++Index)
	{
		// The mixed ones are the last in the list and the most interesting: they come first when there is no room for all.
		const int32 From = FMath::Max(0, Offer.Hearts.Num() - (Most - Grips));
		Add(X + Index * (Cell + Gap), Left.Y + HeartsY, Cell, Cell, ESpot::Heart, Offer.Hearts[From + Index], From + Index);
	}

	for (int32 Blow = 0; Blow < 3; ++Blow)
	{
		Add(X + Blow * (Cell + Gap), Left.Y + BlowsY, Cell, Cell, ESpot::Blow, Plan.Pieces.IsValidIndex(Blow) ? Plan.Pieces[Blow] : FName(), Blow);
	}
	int32 Held = 0;
	for (const FRPGCatalystRow& Row : RPGBond::GetCatalysts())
	{
		if (Held < 2 && (Inventory.CountItem(Row.Id) > 0 && (Plan.Catalyst.IsNone() || Plan.Catalyst == Row.Id)))
		{
			Add(Left.X + Left.W - Inset - Cell - (1 - Held) * (Cell + Gap), Left.Y + BlowsY, Cell, Cell, ESpot::Catalyst, Row.Id, Held);
			++Held;
		}
	}
	if (const FRPGCatalystRow* Row = RPGBond::FindCatalyst(Plan.Catalyst))
	{
		// One at a time: a click takes the next.
		const int32 Given = Row->Traits.Find(Plan.CatalystTrait);
		if (Given != INDEX_NONE)
		{
			Add(Left.X + Left.W - Inset - Half, Left.Y + BlowsY + Cell + 3, Half, TraitHeight, ESpot::Gift, Row->Id, Given);
		}
	}
	return Spots;
}

bool FRPGMergeBoard::Click(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left, const FIntPoint& Point)
{
	for (const FSpot& Spot : MakeSpots(Data, Inventory, Left))
	{
		if (Spot.Area.Contains(Point))
		{
			Choose(Data, Inventory, Spot.Kind, Spot.Id, Spot.Index);
			return true;
		}
	}
	return false;
}

void FRPGMergeBoard::Choose(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, ESpot Kind, FName Id, int32 Index)
{
	const FRPGItemRow* A = Data.FindItem(First);
	const FRPGItemRow* B = Data.FindItem(Second);
	const FRPGBondRow* Bond = RPGBond::FindBond(Plan.Bond);
	if (!A || !B || !Bond)
	{
		return;
	}
	switch (Kind)
	{
	case ESpot::Bond:
		if (const FRPGBondRow* Wanted = RPGBond::FindBond(Id))
		{
			// Everything else stays as it was chosen, as far as the new bond holds it.
			Plan.Bond = Id;
			Plan.Heads.SetNum(FMath::Min(Plan.Heads.Num(), Wanted->Heads));
			const bool bOfSecond = Plan.Heads.ContainsByPredicate([this](const FName& Head) { return Offer.SecondHeads.Contains(Head); });
			const bool bOfFirst = Plan.Heads.ContainsByPredicate([this](const FName& Head) { return Offer.FirstHeads.Contains(Head); });
			if (!bOfFirst || !bOfSecond || Plan.Heads.Num() < 2)
			{
				Plan.Heads = RPGMerge::Suggest(Data, *A, *B, Id).Heads;
			}
		}
		break;
	case ESpot::Graft:
		Plan.Graft = Id;
		break;
	case ESpot::Head:
	{
		// The leading one is the one that was clicked last. What does not fit any more falls out at the end.
		TArray<FName> All = Offer.FirstHeads;
		All.Append(Offer.SecondHeads);
		int32 There = 0;
		for (const FName& Head : All)
		{
			There += Head == Id ? 1 : 0;
		}
		int32 Taken = 0;
		for (const FName& Head : Plan.Heads)
		{
			Taken += Head == Id ? 1 : 0;
		}
		if (Plan.Heads.Num() > 2 && Plan.Heads[0] == Id)
		{
			// Once more lets it go.
			Plan.Heads.RemoveAt(0);
			break;
		}
		if (Taken >= There)
		{
			Plan.Heads.RemoveSingle(Id);
		}
		Plan.Heads.Insert(Id, 0);
		Plan.Heads.SetNum(FMath::Min(Plan.Heads.Num(), Bond->Heads));
		// Always some of each
		const auto Has = [this](const TArray<FName>& Of) { return Plan.Heads.ContainsByPredicate([&Of](const FName& Head) { return Of.Contains(Head); }); };
		if (!Has(Offer.FirstHeads))
		{
			Plan.Heads.Last() = Offer.FirstHeads[0];
		}
		else if (!Has(Offer.SecondHeads))
		{
			Plan.Heads.Last() = Offer.SecondHeads[0];
		}
		break;
	}
	case ESpot::Trait:
		if (Offer.Traits.IsValidIndex(Index))
		{
			const ERPGWandTrait Trait = Offer.Traits[Index];
			if (Plan.Traits.Remove(Trait) == 0)
			{
				Plan.Traits.Add(Trait);
			}
		}
		break;
	case ESpot::Heart: Plan.Heart = Plan.Heart == Id ? FName() : Id; break;
	case ESpot::Grip: Plan.Grip = Id; break;
	case ESpot::Blow:
		if (Plan.Pieces.IsValidIndex(Index))
		{
			// Through all of them, and then empty.
			const int32 Now = Offer.Pieces.Find(Plan.Pieces[Index]);
			Plan.Pieces[Index] = Offer.Pieces.IsValidIndex(Now + 1) ? Offer.Pieces[Now + 1] : FName();
		}
		break;
	case ESpot::Catalyst:
		if (const FRPGCatalystRow* Row = RPGBond::FindCatalyst(Id))
		{
			const bool bAway = Plan.Catalyst == Id;
			Plan.Catalyst = bAway ? FName() : Id;
			Plan.CatalystTrait = bAway || Row->Traits.IsEmpty() ? ERPGWandTrait::None : Row->Traits[0];
			for (int32 Gift = 0; !bAway && Gift < Row->Traits.Num(); ++Gift)
			{
				// The first one that does something here
				Plan.CatalystTrait = Row->Traits[Gift];
				WorkOut(Data);
				if (bGood)
				{
					break;
				}
			}
		}
		break;
	case ESpot::Gift:
		if (const FRPGCatalystRow* Row = RPGBond::FindCatalyst(Id); Row && Row->Traits.IsValidIndex(Index))
		{
			Plan.CatalystTrait = Row->Traits[(Index + 1) % Row->Traits.Num()];
		}
		break;
	default:
		break;
	}
	WorkOut(Data);
}

bool FRPGMergeBoard::Script(const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const TArray<FString>& Words)
{
	if (!IsOpen() || Words.Num() < 2)
	{
		return false;
	}
	const FName Id(*Words[1]);
	const FString& What = Words[0];
	const UEnum* Traits = StaticEnum<ERPGWandTrait>();
	if (What == TEXT("bond"))
	{
		Choose(Data, Inventory, ESpot::Bond, Id, 0);
	}
	else if (What == TEXT("lead"))
	{
		if (Plan.Heads.IsEmpty() || Plan.Heads[0] != Id)
		{
			Choose(Data, Inventory, ESpot::Head, Id, 0);
		}
	}
	else if (What == TEXT("graft"))
	{
		Choose(Data, Inventory, ESpot::Graft, Id, 0);
	}
	else if (What == TEXT("trait"))
	{
		const int64 Value = Traits->GetValueByNameString(Words[1]);
		Choose(Data, Inventory, ESpot::Trait, Id, Offer.Traits.Find(static_cast<ERPGWandTrait>(Value)));
	}
	else if (What == TEXT("heart"))
	{
		Choose(Data, Inventory, ESpot::Heart, Id, 0);
	}
	else if (What == TEXT("catalyst"))
	{
		Choose(Data, Inventory, ESpot::Catalyst, Id, 0);
		const FRPGCatalystRow* Row = RPGBond::FindCatalyst(Plan.Catalyst);
		const int64 Value = Words.Num() > 2 ? Traits->GetValueByNameString(Words[2]) : INDEX_NONE;
		if (Row && Value != INDEX_NONE)
		{
			Plan.CatalystTrait = static_cast<ERPGWandTrait>(Value);
			WorkOut(Data);
		}
	}
	else
	{
		return false;
	}
	return true;
}

// --- What it looks like ----------------------------------------------------------------------------------------------

void FRPGMergeBoard::PaintChoices(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left,
	const FVector2f& Mouse) const
{
	using namespace RPGMergeBoardLayout;
	RPGAltar::Page(Painter, Left.X, Left.Y, Left.W, Left.H);
	const float X = Left.X + Inset;
	const int32 Width = Left.W - 2 * Inset;
	const FIntPoint At(FMath::FloorToInt32(Mouse.X), FMath::FloorToInt32(Mouse.Y));
	const TArray<FSpot> Spots = MakeSpots(Data, Inventory, Left);
	const FSpot* Under = Spots.FindByPredicate([&At](const FSpot& Spot) { return Spot.Area.Contains(At); });

	Painter.Text(TEXT("How are they bound?"), static_cast<float>(Left.CenterX()), Left.Y + 13.f, ERPGPixelFont::Name, RPGArtColor::Gold, ERPGTextAlign::Center);
	const FRPGBondRow* Bond = RPGBond::FindBond(Under && Under->Kind == ESpot::Bond ? Under->Id : Plan.Bond);
	if (Bond)
	{
		float Y = Left.Y + WordsY;
		int32 Lines = 0;
		for (const TPair<FString, FLinearColor>& Words : { TPair<FString, FLinearColor>(Bond->Text, RPGArtColor::Cream), TPair<FString, FLinearColor>(Bond->Price, RPGArtColor::Red) })
		{
			for (const FString& Row : FRPGArtPainter::WrapText(Words.Key, Width, ERPGPixelFont::Small))
			{
				if (Lines++ < 4)
				{
					Painter.Text(Row, X, Y, ERPGPixelFont::Small, Words.Value);
					Y += SmallLine;
				}
			}
		}
	}
	Heading(Painter, TEXT("Heads. Click the one that leads"), X, Left.Y + HeadsY - LabelHeight);
	Heading(Painter, Offer.Traits.IsEmpty() ? TEXT("Neither has a trait") : TEXT("Traits that come along, three at most"), X, Left.Y + TraitsY - LabelHeight);
	Heading(Painter, Offer.Hearts.Num() > 2 ? TEXT("Heart. Two can become one") : TEXT("Heart"), X, Left.Y + HeartsY - LabelHeight);
	if (!Offer.Grips.IsEmpty())
	{
		Heading(Painter, TEXT("Grip"), X + Width, Left.Y + HeartsY - LabelHeight, ERPGTextAlign::Right);
	}
	Heading(Painter, TEXT("Blows. Click for another"), X, Left.Y + BlowsY - LabelHeight);
	if (Spots.ContainsByPredicate([](const FSpot& Spot) { return Spot.Kind == ESpot::Catalyst; }))
	{
		Heading(Painter, TEXT("Catalyst"), X + Width, Left.Y + BlowsY - LabelHeight, ERPGTextAlign::Right);
	}

	const auto PaintChip = [&](const FSpot& Spot, const FString& Label, int32 Dots, bool bOn)
	{
		const bool bHovered = Under == &Spot;
		Painter.Rect(Spot.Area.X, Spot.Area.Y, Spot.Area.W, Spot.Area.H, (bOn ? Lit : Unlit).CopyWithNewOpacity(bHovered ? 1.f : 0.75f));
		Painter.Rect(Spot.Area.X, Spot.Area.Bottom() - 0.75f, Spot.Area.W, 0.75f, (bOn ? RPGArtColor::Gold : RPGArtColor::Muted).CopyWithNewOpacity(bHovered ? 0.9f : 0.35f));
		const FLinearColor Color = bOn ? RPGArtColor::Gold : bHovered ? RPGArtColor::Cream : RPGArtColor::Muted;
		if (Dots < 0)
		{
			Painter.Text(Label, static_cast<float>(Spot.Area.CenterX()), Spot.Area.Y + 4.5f, ERPGPixelFont::Text, Color, ERPGTextAlign::Center);
			return;
		}
		Painter.Text(Label, Spot.Area.X + 7.f, Spot.Area.Y + 4.5f, ERPGPixelFont::Text, Color);
		// A mark for each that it weighs
		for (int32 Dot = 0; Dot < Dots; ++Dot)
		{
			Painter.Rect(Spot.Area.Right() - 8.f - Dot * 6.f, Spot.Area.Y + 5.f, 4.f, 7.f, bOn ? RPGArtColor::Red : RPGArtColor::Disabled);
		}
	};
	for (const FSpot& Spot : Spots)
	{
		const bool bHovered = Under == &Spot;
		const EClaws Hand = bHovered ? EClaws::Hover : EClaws::None;
		const float SlotX = static_cast<float>(Spot.Area.X);
		const float SlotY = static_cast<float>(Spot.Area.Y);
		switch (Spot.Kind)
		{
		case ESpot::Bond:
		{
			const FRPGBondRow* Row = RPGBond::FindBond(Spot.Id);
			if (Plan.Bond == Spot.Id)
			{
				Painter.Light(Spot.Area.CenterX(), Spot.Area.Y + Spot.Area.H * 0.5f, 62.f, FLinearColor(FColor(255, 120, 30)), 0.30f);
			}
			RPGAltar::Button(Painter, Spot.Area, Row ? Row->Name : FString(), Plan.Bond == Spot.Id || bHovered ? ERPGButtonState::Hover : ERPGButtonState::Normal);
			break;
		}
		case ESpot::Graft: PaintChip(Spot, GetGrafts()[Spot.Index].Label, INDEX_NONE, Plan.Graft == Spot.Id); break;
		case ESpot::Head:
		{
			const FRPGItemRow* Base = Data.FindItem(Spot.Id);
			const int32 Place = Plan.Heads.Find(Spot.Id);
			RPGAltar::Slot(Painter, SlotX, SlotY, Cell, Base ? TOptional<ERPGRarity>(Base->Rarity) : TOptional<ERPGRarity>(), Place == 0 ? EClaws::Chosen : Hand);
			if (Base)
			{
				RPGForgeParts::PaintWeapon(Painter, Data, *Base, Data.FindSpell(Base->Wand.SpellId), SlotX, SlotY, Cell, Place == INDEX_NONE ? 0.3f : 1.f);
			}
			if (Place != INDEX_NONE)
			{
				Painter.Text(FString::FromInt(Place + 1), Spot.Area.Right() - 5.f, SlotY + Cell - 13.f, ERPGPixelFont::Bold, RPGArtColor::Gold, ERPGTextAlign::Right);
			}
			break;
		}
		case ESpot::Trait:
			PaintChip(Spot, GetTraitLabel(Offer.Traits[Spot.Index]), RPGBond::GetTraitStrain(Offer.Traits[Spot.Index]), Plan.Traits.Contains(Offer.Traits[Spot.Index]));
			break;
		case ESpot::Gift:
			if (const FRPGCatalystRow* Row = RPGBond::FindCatalyst(Spot.Id))
			{
				PaintChip(Spot, GetTraitLabel(Row->Traits[Spot.Index]), RPGBond::GetTraitStrain(Row->Traits[Spot.Index]), Plan.CatalystTrait == Row->Traits[Spot.Index]);
			}
			break;
		case ESpot::Heart:
		case ESpot::Grip:
		case ESpot::Blow:
		{
			const FRPGTrophyRow* Part = Spot.Id.IsNone() ? nullptr : Data.FindTrophy(Spot.Id);
			const bool bOn = Spot.Kind == ESpot::Blow || Spot.Id == (Spot.Kind == ESpot::Heart ? Plan.Heart : Plan.Grip);
			RPGAltar::Slot(Painter, SlotX, SlotY, Cell, Part ? TOptional<ERPGRarity>(RPGForgeParts::GetRarity(*Part)) : TOptional<ERPGRarity>(),
				bOn && Spot.Kind != ESpot::Blow ? EClaws::Chosen : Hand);
			if (Part)
			{
				RPGForgeParts::Paint(Painter, *Part, SlotX, SlotY, Cell, bOn ? 1.f : 0.4f);
			}
			break;
		}
		case ESpot::Catalyst:
		{
			const FRPGItemRow* Item = Data.FindItem(Spot.Id);
			const bool bOn = Plan.Catalyst == Spot.Id;
			RPGAltar::Slot(Painter, SlotX, SlotY, Cell, Item ? TOptional<ERPGRarity>(Item->Rarity) : TOptional<ERPGRarity>(), bOn ? EClaws::Chosen : Hand);
			if (Item)
			{
				const float Room = RPGAltar::GetSlotInset(Cell);
				Painter.ItemIcon(*Item, SlotX + Room, SlotY + Room, Cell - 2.f * Room, FLinearColor(1.f, 1.f, 1.f, bOn ? 1.f : 0.6f));
			}
			break;
		}
		default:
			break;
		}
	}
}

void FRPGMergeBoard::PaintTip(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Left, const FVector2f& Mouse) const
{
	using namespace RPGMergeBoardLayout;
	const FIntPoint At(FMath::FloorToInt32(Mouse.X), FMath::FloorToInt32(Mouse.Y));
	const TArray<FSpot> Spots = MakeSpots(Data, Inventory, Left);
	const FSpot* Under = Spots.FindByPredicate([&At](const FSpot& Spot) { return Spot.Area.Contains(At); });
	if (!Under)
	{
		return;
	}
	FString Name;
	FString Words;
	const FRPGTrophyRow* Part = Under->Kind == ESpot::Heart || Under->Kind == ESpot::Grip || Under->Kind == ESpot::Blow ? Data.FindTrophy(Under->Id) : nullptr;
	const FRPGItemRow* Item = Under->Kind == ESpot::Head || Under->Kind == ESpot::Catalyst ? Data.FindItem(Under->Id) : nullptr;
	if (Part)
	{
		Name = Part->Name;
		Words = Part->Text;
	}
	else if (Item && Under->Kind == ESpot::Head)
	{
		const FRPGSpellRow* Attack = Data.FindSpell(Item->Wand.SpellId);
		Name = Attack ? Attack->DisplayName : Item->DisplayName;
		Words = Attack ? Attack->Description : FString();
	}
	else if (Item)
	{
		Name = Item->DisplayName;
		Words = TEXT("Adds one trait that neither of them has. It comes back when the weapon is taken apart.");
	}
	else if (Under->Kind == ESpot::Trait || Under->Kind == ESpot::Gift)
	{
		const FRPGCatalystRow* Row = Under->Kind == ESpot::Gift ? RPGBond::FindCatalyst(Under->Id) : nullptr;
		const ERPGWandTrait Trait = Row ? Row->Traits[Under->Index] : Offer.Traits[Under->Index];
		Name = RPGWandCraft::GetTraitName(Trait);
		Words = RPGClasses::NameResource(RPGWandCraft::GetTraitText(Trait), RPGClasses::GetResource(Inventory.GetOwner()));
	}
	else if (Under->Kind == ESpot::Graft)
	{
		Name = TEXT("The graft");
		Words = RPGBond::GetGraftText(Under->Id) + FString(TEXT(", and stays awake for some seconds."));
	}
	if (Name.IsEmpty())
	{
		return;
	}
	const TArray<FString> Lines = FRPGArtPainter::WrapText(Words, 196, ERPGPixelFont::Text);
	const float Height = 44.f + 14.f * Lines.Num();
	const float TipX = Left.Right() + 6.f;
	const float TipY = FMath::Clamp(Mouse.Y - 14.f, static_cast<float>(Left.Y), static_cast<float>(Left.Bottom()) - Height);
	RPGAltar::Card(Painter, TipX, TipY, 224.f, Height);
	Painter.Text(Name, TipX + 14.f, TipY + 14.f, ERPGPixelFont::Name, RPGArtColor::Gold);
	for (int32 Index = 0; Index < Lines.Num(); ++Index)
	{
		Painter.Text(Lines[Index], TipX + 14.f, TipY + 32.f + 14.f * Index);
	}
}

void FRPGMergeBoard::PaintName(FRPGArtPainter& Painter, const URPGInventoryComponent& Inventory, float CenterX, float Y, int32 Width) const
{
	if (!bGood)
	{
		return;
	}
	const ERPGResource Resource = RPGClasses::GetResource(Inventory.GetOwner());
	const FRPGItemRow& New = Result.Weapon;
	RPGForgeParts::Say(Painter, FString::Printf(TEXT("%s %s"), *New.DisplayName, *RPGWandCraft::ToRoman(New.Wand.Rank)), CenterX, Y, ERPGPixelFont::Title, RPGArtColor::Rarity(New.Rarity));
	RPGForgeParts::Say(Painter, Result.Attack.DisplayName, CenterX, Y + 22.f, ERPGPixelFont::Name, RPGArtColor::Gold);
	float LineY = Y + 39.f;
	const auto Write = [&](const FString& String, const FLinearColor& Color, int32 Most)
	{
		for (const FString& Row : FRPGArtPainter::WrapText(String, Width, ERPGPixelFont::Text))
		{
			if (Most-- > 0)
			{
				RPGForgeParts::Say(Painter, Row, CenterX, LineY, ERPGPixelFont::Text, Color);
				LineY += 14.f;
			}
		}
	};
	Write(RPGClasses::NameResource(Result.Attack.Description, Resource), RPGArtColor::Cream, 3);
	Write(Result.Attack.TwistText, RPGArtColor::Gold, 2);
}

void FRPGMergeBoard::PaintResult(FRPGArtPainter& Painter, const URPGDataSubsystem& Data, const URPGInventoryComponent& Inventory, const FRPGArtRect& Slip) const
{
	using namespace RPGMergeBoardLayout;
	const FRPGItemRow* A = Data.FindItem(First);
	const FRPGItemRow* B = Data.FindItem(Second);
	if (!A || !B)
	{
		return;
	}
	RPGAltar::Slip(Painter, Slip.X, Slip.Y, Slip.W, Slip.H);
	if (!bGood)
	{
		Painter.InkParagraph(Problem.IsEmpty() ? FString(TEXT("These two do not fit.")) : Problem, static_cast<float>(Slip.CenterX()), Slip.Y + Slip.H * 0.5f - 12.f, Slip.W - 80,
			ERPGPixelFont::Name, RPGInk::Bad, ERPGTextAlign::Center);
		return;
	}
	const ERPGResource Resource = RPGClasses::GetResource(Inventory.GetOwner());
	const FRPGItemRow& New = Result.Weapon;

	// The new one between its parents. Green and red compare it with the better of the two.
	struct FColumn
	{
		const FRPGItemRow* Weapon;
		float One;
		float Many;
		float Cost;
		float Wait;
		float Strain;
	};
	const auto Count = [&Data](const FRPGItemRow& Weapon, const FRPGSpellRow* Attack)
	{
		const RPGBond::FHarm Harm = RPGBond::GetHarm(Data, Weapon.Wand);
		const float Rank = RPGBond::GetRankHarm(Weapon.Wand.Rank);
		FColumn Column{ &Weapon, Harm.Single * Rank, Harm.Group * Rank, 0.f, 0.f, static_cast<float>(RPGBond::GetStrain(Data, Weapon.Wand)) };
		if (Attack)
		{
			const RPGWandCraft::FAttackNumbers Numbers = RPGWandCraft::GetNumbers(Weapon, *Attack);
			Column.Cost = Numbers.Mana;
			Column.Wait = Numbers.Cooldown;
		}
		return Column;
	};
	const FColumn Columns[] = { Count(*A, Data.FindSpell(A->Wand.SpellId)), Count(New, &Result.Attack), Count(*B, Data.FindSpell(B->Wand.SpellId)) };
	constexpr float Step = 86.f;
	const float FirstX = Slip.X + 176.f;
	Painter.Rect(FirstX + Step - 36.f, Slip.Y + 9.f, 72.f, Slip.H - 18.f, FLinearColor(FColor(150, 92, 30)).CopyWithNewOpacity(0.22f));
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const float Side = Index == 1 ? 40.f : 34.f;
		const float SlotX = FirstX + Index * Step - Side * 0.5f;
		const float SlotY = Slip.Y + (Index == 1 ? 11.f : 16.f);
		const FRPGSpellRow* Attack = Index == 1 ? &Result.Attack : Data.FindSpell(Columns[Index].Weapon->Wand.SpellId);
		RPGAltar::Slot(Painter, SlotX, SlotY, Side, Columns[Index].Weapon->Rarity, Index == 1 ? EClaws::Chosen : EClaws::None);
		RPGForgeParts::PaintWeapon(Painter, Data, *Columns[Index].Weapon, Attack, SlotX, SlotY, Side);
	}
	struct FLine
	{
		const TCHAR* Label;
		float FColumn::* Value;
		bool bLessIsBetter;
		int32 Digits;
	};
	const FLine Lines[] = { { TEXT("Harm, one"), &FColumn::One, false, 0 }, { TEXT("Harm, many"), &FColumn::Many, false, 0 }, { TEXT("Mana"), &FColumn::Cost, true, 0 },
		{ TEXT("Wait"), &FColumn::Wait, true, 1 }, { TEXT("Strain"), &FColumn::Strain, true, 0 } };
	float Y = Slip.Y + 60.f;
	for (const FLine& Row : Lines)
	{
		if (Row.Value != &FColumn::One)
		{
			RPGAltar::InkLine(Painter, Slip.X + 20.f, Y - 3.5f, 374.f);
		}
		Painter.Ink(RPGClasses::NameResource(Row.Label, Resource), Slip.X + 22.f, Y, ERPGPixelFont::Text, RPGInk::Pale);
		const float Old[] = { Columns[0].*Row.Value, Columns[2].*Row.Value };
		const float Better = Row.bLessIsBetter ? FMath::Min(Old[0], Old[1]) : FMath::Max(Old[0], Old[1]);
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const float Value = Columns[Index].*Row.Value;
			const float Change = (Value - Better) * (Row.bLessIsBetter ? -1.f : 1.f);
			const bool bSame = Index != 1 || FMath::Abs(Change) < 0.02f * FMath::Max(1.f, Better);
			const FLinearColor Color = bSame ? RPGInk::Black : Change > 0.f ? RPGInk::Good : RPGInk::Bad;
			const float X = FirstX + Index * Step;
			Painter.Ink(Row.Digits == 0 ? FString::FromInt(FMath::RoundToInt(Value)) : FString::Printf(TEXT("%.1f s"), Value), X, Index == 1 ? Y - 1.5f : Y,
				Index == 1 ? ERPGPixelFont::Name : ERPGPixelFont::Text, Color, ERPGTextAlign::Center);
			if (!bSame)
			{
				Painter.Carved(Change > 0.f ? TEXT("up") : TEXT("down"), X + 22.f, Y + 0.5f, 1.f, Color);
			}
		}
		Y += 17.f;
	}

	// What else changes, on the right of it
	const float X = Slip.X + 410.f;
	const int32 Width = Slip.W - 410 - 24;
	const float Bottom = static_cast<float>(Slip.Bottom()) - 14.f;
	Painter.Rect(X - 10.f, Slip.Y + 16.f, 0.6f, Slip.H - 32.f, RPGInk::Pale.CopyWithNewOpacity(0.5f));
	Y = Slip.Y + 16.f;
	const auto Write = [&](const FString& String, const FLinearColor& Color, int32 Most)
	{
		for (const FString& Row : FRPGArtPainter::WrapText(String, Width, ERPGPixelFont::Small))
		{
			if (Most-- > 0 && Y + 7.f < Bottom)
			{
				Painter.Ink(Row, X, Y, ERPGPixelFont::Small, Color);
				Y += SmallLine;
			}
		}
	};
	// How much it bears: one stone for each, and what is too much in red.
	const int32 Marks = FMath::Max(Result.Strain, Result.Bears);
	const float MarkStep = FMath::Min(15.f, static_cast<float>(Width) / FMath::Max(1, Marks));
	for (int32 Index = 0; Index < Marks; ++Index)
	{
		const bool bUsed = Index < Result.Strain;
		const bool bOver = Index >= Result.Bears;
		const float MarkX = X + 6.f + Index * MarkStep;
		if (bOver)
		{
			Painter.Light(MarkX, Y + 3.f, 13.f, FLinearColor::Red, 0.75f);
		}
		Painter.CarvedCentered(bUsed ? TEXT("node_Small_own") : TEXT("node_Small_far"), MarkX, Y + 3.f, 0.26f);
	}
	Y += 15.f;
	if (const FRPGCurseRow* Curse = RPGBond::FindCurse(New.Wand.Curse))
	{
		Write(FString::Printf(TEXT("Cursed, %s. %s"), *Curse->Name.ToLower(), *(New.Wand.CurseDepth > 1 ? Curse->DeepText : Curse->Text)), RPGInk::Bad, 3);
	}
	else
	{
		Write(FString::Printf(TEXT("It bears %d, and carries %d."), Result.Bears, Result.Strain), RPGInk::Pale, 1);
	}
	Y += 3.f;
	if (Result.Gained.Num() > 0)
	{
		Write(FString::Printf(TEXT("Gained: %s"), *FString::Join(Result.Gained, TEXT(", "))), RPGInk::Good, 4);
	}
	Write(Result.Lost.Num() > 0 ? FString::Printf(TEXT("Lost: %s"), *FString::Join(Result.Lost, TEXT(", "))) : FString(TEXT("Nothing of the two is lost")),
		Result.Lost.Num() > 0 ? RPGInk::Bad : RPGInk::Pale, 5);
	if (Result.Melted > 0)
	{
		Write(FString::Printf(TEXT("%d marrow is left over"), Result.Melted), RPGInk::Gold, 1);
	}
}
