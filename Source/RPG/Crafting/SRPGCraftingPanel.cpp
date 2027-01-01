#include "Crafting/SRPGCraftingPanel.h"

#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGKeys.h"
#include "Core/RPGInterfaces.h"
#include "Crafting/RPGCraftingLayout.h"
#include "Crafting/RPGSpellFusion.h"
#include "Crafting/RPGWandCraft.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "Input/Reply.h"
#include "InputCoreTypes.h"
#include "Loot/RPGInventoryComponent.h"
#include "Loot/RPGLootStyle.h"
#include "UI/Art/RPGItemArt.h"
#include "UI/RPGHUD.h"

void SRPGCraftingPanel::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
	SetCanTick(true);
}

FVector2D SRPGCraftingPanel::ComputeDesiredSize(float LayoutScaleMultiplier) const
{
	return FVector2D::ZeroVector;
}

// ---------------------------------------------------------------------------------------------------------------------
// Model

const FRPGSpellRow* SRPGCraftingPanel::FindAttack(const URPGDataSubsystem& Data, const FRPGItemRow* Wand)
{
	return Wand ? Data.FindSpell(Wand->Wand.SpellId) : nullptr;
}

bool SRPGCraftingPanel::BuildModel(FModel& OutModel) const
{
	const ARPGHUD* Hud = HudPtr.Get();
	OutModel.Inventory = Hud ? Hud->GetPlayerInventory() : nullptr;
	OutModel.Data = URPGDataSubsystem::Get(Hud);
	if (!OutModel.Inventory || !OutModel.Data)
	{
		return false;
	}

	OutModel.Wands = OutModel.Inventory->GetWands();
	for (int32 Index = 0; Index < 2; ++Index)
	{
		const FName Id = OutModel.Inventory->GetCraftSocket(Index);
		OutModel.Sockets[Index] = OutModel.Wands.Contains(Id) ? Id : FName();
	}

	OutModel.bOaths = RPGWandCraft::HasOaths(*OutModel.Data, RPGClasses::GetFamily(OutModel.Inventory->GetOwner()));
	if (OutModel.bOaths)
	{
		BuildAnvil(OutModel);
		return true;
	}

	const FRPGItemRow* First = OutModel.Data->FindItem(OutModel.Sockets[0]);
	const FRPGItemRow* Second = OutModel.Data->FindItem(OutModel.Sockets[1]);
	if (First && Second)
	{
		if (First != Second && RPGWandCraft::Merge(*OutModel.Data, *First, *Second, OutModel.ResultWand, OutModel.ResultAttack, &OutModel.Problem))
		{
			OutModel.Action = EAction::Merge;
		}
	}
	else if (const FRPGItemRow* Single = First ? First : Second)
	{
		OutModel.Action = Single->Wand.IsMerged() ? EAction::TakeApart : EAction::None;
	}
	return true;
}

SRPGCraftingPanel::FHit SRPGCraftingPanel::HitTest(const FModel& Model, const FVector2f& Point, const FVector2f& ScreenSize) const
{
	using namespace RPGCraftingPanelPrivate;

	FHit Hit;
	const FVector2f Local = Point - RPGPanelSkin::GetWindowOrigin(ScreenSize, WindowWidth, WindowHeight);
	Hit.bInWindow = IsWithin(Local, 0.f, 0.f, WindowWidth, WindowHeight);
	if (!Hit.bInWindow)
	{
		return Hit;
	}

	const auto Set = [&Hit](EArea Area, int32 Index, FName Id)
	{
		Hit.Area = Area;
		Hit.Index = Index;
		Hit.Id = Id;
	};
	const int32 Scroll = FMath::Clamp(WandScroll, 0, GetMaxScroll(Model.Wands.Num()));
	for (int32 Index = 0; Index < Columns * Rows; ++Index)
	{
		const FVector2f Corner = GetGridCell(Index);
		if (IsWithin(Local, Corner.X, Corner.Y, Cell, Cell))
		{
			const int32 WandIndex = Index + Scroll * Columns;
			Set(EArea::Wand, Index, Model.Wands.IsValidIndex(WandIndex) ? Model.Wands[WandIndex] : FName());
			return Hit;
		}
	}
	for (int32 Index = 0; Index < RPGWandBelt::SlotCount; ++Index)
	{
		const FVector2f Corner = GetBeltCell(Index);
		if (IsWithin(Local, Corner.X, Corner.Y, Cell, Cell))
		{
			Set(EArea::Belt, Index, Model.Inventory->GetBeltWandId(Index));
			return Hit;
		}
	}
	if (Model.bOaths && HitTestAnvil(Model, Local, Hit))
	{
		return Hit;
	}
	const bool bSockets = !Model.bOaths || Model.Page == HeirPage;
	for (int32 Index = 0; bSockets && Index < 2; ++Index)
	{
		const FVector2f Corner = GetSocket(Index);
		if (IsWithin(Local, Corner.X, Corner.Y, SocketSize, SocketSize))
		{
			Set(EArea::Socket, Index, Model.Sockets[Index]);
			return Hit;
		}
	}
	const FVector2f Result = GetResultCorner();
	if (bSockets && Model.Action == EAction::Merge && IsWithin(Local, Result.X, Result.Y, RPGPanelSkin::LargeSize, RPGPanelSkin::LargeSize))
	{
		Set(EArea::Result, 0, FName());
	}
	else if (IsWithin(Local, ButtonX, ButtonY, ButtonWidth, ButtonHeight))
	{
		Set(EArea::Action, 0, FName());
	}
	return Hit;
}

FVector2f SRPGCraftingPanel::TrackMouse(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const float Scale = RPGPanelSkin::FCanvas::GetDesignScale(MyGeometry);
	MousePoint = FVector2f(MyGeometry.AbsoluteToLocal(MouseEvent.GetScreenSpacePosition())) / Scale;
	return FVector2f(MyGeometry.GetLocalSize()) / Scale;
}

// ---------------------------------------------------------------------------------------------------------------------
// Behaviour

bool SRPGCraftingPanel::IsDragging() const
{
	return !Pressed.Id.IsNone() && (MousePoint - PressPoint).Size() > RPGCraftingPanelPrivate::DragDistance;
}

void SRPGCraftingPanel::PlaceInSocket(const FModel& Model, FName Id, int32 SocketIndex)
{
	// A wand exists only once.
	if (Model.Sockets[1 - SocketIndex] == Id)
	{
		Model.Inventory->SetCraftSocket(1 - SocketIndex, FName());
	}
	Model.Inventory->SetCraftSocket(SocketIndex, Id);
}

void SRPGCraftingPanel::PlaceInNextSocket(const FModel& Model, FName Id)
{
	for (int32 Index = 0; Index < 2; ++Index)
	{
		if (Model.Sockets[Index] == Id)
		{
			// A second click takes the wand back.
			Model.Inventory->SetCraftSocket(Index, FName());
			return;
		}
	}
	PlaceInSocket(Model, Id, Model.Sockets[0].IsNone() ? 0 : 1);
}

void SRPGCraftingPanel::RunAction(const FModel& Model)
{
	if (Model.Action == EAction::Merge && !IsMerging())
	{
		Merging[0] = Model.Sockets[0];
		Merging[1] = Model.Sockets[1];
		MergeEnd = FSlateApplication::Get().GetCurrentTime() + RPGCraftingPanelPrivate::MergeSeconds;
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("MergeCharge"));
	}
	else if (Model.Action == EAction::TakeApart)
	{
		const FName Merged = Model.Sockets[0].IsNone() ? Model.Sockets[1] : Model.Sockets[0];
		const FRPGItemRow* Wand = Model.Data->FindItem(Merged);
		const TArray<FName> Parents = Wand ? Wand->Wand.Parents : TArray<FName>();
		if (Parents.Num() == 2 && Model.Inventory->TakeApart(Merged))
		{
			// Both lie where they were before the merge, so that one click brings it back.
			Model.Inventory->SetCraftSocket(0, Parents[0]);
			Model.Inventory->SetCraftSocket(1, Parents[1]);
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("WandApart"));
		}
	}
	else if (Model.Action == EAction::Swear)
	{
		const FRPGItemRow* Sworn = Model.Inventory->GetSwornWeapon();
		if (Sworn && Model.Inventory->SwearOath(Sworn->Id, PickedOath))
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("MergeSuccess"));
		}
	}
	else if (Model.Action == EAction::Rename)
	{
		BeginNaming(Model);
	}
	else
	{
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("Click"));
	}
}

void SRPGCraftingPanel::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	SLeafWidget::Tick(AllottedGeometry, InCurrentTime, InDeltaTime);
	if (!IsMerging() || InCurrentTime < MergeEnd)
	{
		return;
	}
	// Long overdue means that the window was closed in between.
	const bool bInterrupted = InCurrentTime > MergeEnd + 0.5;
	MergeEnd = 0.0;
	if (!bInterrupted)
	{
		FinishMerge();
	}
}

void SRPGCraftingPanel::FinishMerge()
{
	FModel Model;
	if (!BuildModel(Model) || Model.Action != EAction::Merge || Model.Sockets[0] != Merging[0] || Model.Sockets[1] != Merging[1])
	{
		return;
	}
	const RPGWandCraft::FHeirPlan Plan = GetPlan(Model);
	const FName Result = Model.Inventory->MergeWands(Merging[0], Merging[1], &Plan);
	if (!Result.IsNone())
	{
		URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("MergeSuccess"));
		// The result stays on the table, ready for the next merge or to be taken apart.
		Model.Inventory->SetCraftSocket(0, Result);
		Model.Inventory->SetCraftSocket(1, FName());
	}
}

void SRPGCraftingPanel::Click(const FModel& Model, const FHit& Hit)
{
	if (Hit.Area == EArea::Socket)
	{
		Model.Inventory->SetCraftSocket(Hit.Index, FName());
	}
	else if (Model.bOaths && Model.Page != RPGCraftingPanelPrivate::HeirPage && Model.Wands.Contains(Hit.Id))
	{
		// On the other pages a weapon is looked at, or takes the first key and with it the oath.
		if (Model.Page == RPGCraftingPanelPrivate::FamilyPage)
		{
			FamilyRoot = Hit.Id;
		}
		else
		{
			Model.Inventory->PlaceOnBelt(Hit.Id, 0);
		}
	}
	else if (Model.Wands.Contains(Hit.Id))
	{
		PlaceInNextSocket(Model, Hit.Id);
	}
}

void SRPGCraftingPanel::RightClick(const FModel& Model, const FHit& Hit)
{
	if (Hit.Id.IsNone())
	{
		return;
	}
	if (Hit.Area == EArea::Socket)
	{
		Model.Inventory->SetCraftSocket(Hit.Index, FName());
		return;
	}
	// Onto the toolbar or off it.
	for (int32 SlotIndex = 0; SlotIndex < RPGWandBelt::SlotCount; ++SlotIndex)
	{
		if (Model.Inventory->GetBeltWandId(SlotIndex) == Hit.Id)
		{
			Model.Inventory->TakeOffBelt(SlotIndex);
			return;
		}
	}
	for (int32 SlotIndex = 0; SlotIndex < RPGWandBelt::SlotCount; ++SlotIndex)
	{
		if (Model.Inventory->GetBeltWandId(SlotIndex).IsNone() && Model.Inventory->PlaceOnBelt(Hit.Id, SlotIndex))
		{
			return;
		}
	}
}

void SRPGCraftingPanel::Drop(const FModel& Model, const FHit& Target)
{
	// The dragged wand may have been sold or merged away in the meantime.
	if (!Model.Wands.Contains(Pressed.Id))
	{
		return;
	}
	if (Target.Area == EArea::Socket)
	{
		if (Pressed.Area == EArea::Socket && Pressed.Index != Target.Index)
		{
			// From one socket to the other: they swap.
			Model.Inventory->SetCraftSocket(Pressed.Index, Target.Id);
			Model.Inventory->SetCraftSocket(Target.Index, Pressed.Id);
			return;
		}
		PlaceInSocket(Model, Pressed.Id, Target.Index);
	}
	else if (Target.Area == EArea::Belt)
	{
		Model.Inventory->PlaceOnBelt(Pressed.Id, Target.Index);
	}
	else if (Pressed.Area == EArea::Belt)
	{
		// Pulled off the toolbar.
		Model.Inventory->TakeOffBelt(Pressed.Index);
	}
	else if (Pressed.Area == EArea::Socket)
	{
		Model.Inventory->SetCraftSocket(Pressed.Index, FName());
	}
}

FReply SRPGCraftingPanel::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f ScreenSize = TrackMouse(MyGeometry, MouseEvent);
	FModel Model;
	if (!BuildModel(Model))
	{
		return FReply::Unhandled();
	}
	const FHit Hit = HitTest(Model, MousePoint, ScreenSize);
	if (!Hit.bInWindow)
	{
		return FReply::Unhandled();
	}
	// Nothing moves while two wands become one.
	if (IsMerging())
	{
		return FReply::Handled();
	}
	// A click anywhere ends the writing. On the button it is the same as the enter key.
	if (bNaming)
	{
		EndNaming(true);
		return FReply::Handled();
	}

	if (MouseEvent.GetEffectingButton() == EKeys::RightMouseButton)
	{
		RightClick(Model, Hit);
	}
	else if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		if (Hit.Area == EArea::Action)
		{
			RunAction(Model);
		}
		else if (IsOfAnvil(Hit.Area))
		{
			ClickAnvil(Model, Hit);
		}
		else if (!Hit.Id.IsNone())
		{
			// A click or the start of a drag. Which one is decided when the button comes up.
			Pressed = Hit;
			PressPoint = MousePoint;
			return FReply::Handled().CaptureMouse(SharedThis(this));
		}
	}
	return FReply::Handled();
}

FReply SRPGCraftingPanel::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f ScreenSize = TrackMouse(MyGeometry, MouseEvent);
	FModel Model;
	const bool bValid = BuildModel(Model);
	const FHit Hit = bValid ? HitTest(Model, MousePoint, ScreenSize) : FHit();
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton && !Pressed.Id.IsNone())
	{
		if (bValid && IsDragging())
		{
			Drop(Model, Hit);
		}
		else if (bValid)
		{
			Click(Model, Pressed);
		}
		if (bValid)
		{
			URPGEventSubsystem::PlayCue(Model.Inventory, TEXT("ItemPlace"));
		}
		Pressed = FHit();
		return FReply::Handled().ReleaseMouseCapture();
	}
	return Hit.bInWindow ? FReply::Handled() : FReply::Unhandled();
}

FReply SRPGCraftingPanel::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// Slate sends this instead of the second mouse-down. Unhandled, it would reach the game and fire a wand. Acting on it would undo
	// what the first click just did: take a new wand apart, or a placed one back.
	const FVector2f ScreenSize = TrackMouse(MyGeometry, MouseEvent);
	const FVector2f Local = MousePoint - RPGPanelSkin::GetWindowOrigin(ScreenSize, RPGCraftingPanelPrivate::WindowWidth, RPGCraftingPanelPrivate::WindowHeight);
	return RPGCraftingPanelPrivate::IsWithin(Local, 0.f, 0.f, RPGCraftingPanelPrivate::WindowWidth, RPGCraftingPanelPrivate::WindowHeight)
		? FReply::Handled() : FReply::Unhandled();
}

FReply SRPGCraftingPanel::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f ScreenSize = TrackMouse(MyGeometry, MouseEvent);
	const FVector2f Local = MousePoint - RPGPanelSkin::GetWindowOrigin(ScreenSize, RPGCraftingPanelPrivate::WindowWidth, RPGCraftingPanelPrivate::WindowHeight);
	const bool bInWindow = RPGCraftingPanelPrivate::IsWithin(Local, 0.f, 0.f, RPGCraftingPanelPrivate::WindowWidth, RPGCraftingPanelPrivate::WindowHeight);
	return bInWindow || !Pressed.Id.IsNone() ? FReply::Handled() : FReply::Unhandled();
}

FReply SRPGCraftingPanel::OnMouseWheel(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	const FVector2f ScreenSize = TrackMouse(MyGeometry, MouseEvent);
	FModel Model;
	if (!BuildModel(Model) || !HitTest(Model, MousePoint, ScreenSize).bInWindow)
	{
		return FReply::Unhandled();
	}
	const int32 MaxScroll = RPGCraftingPanelPrivate::GetMaxScroll(Model.Wands.Num());
	WandScroll = FMath::Clamp(FMath::Min(WandScroll, MaxScroll) + (MouseEvent.GetWheelDelta() > 0.f ? -1 : 1), 0, MaxScroll);
	return FReply::Handled();
}

void SRPGCraftingPanel::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SLeafWidget::OnMouseLeave(MouseEvent);
	if (Pressed.Id.IsNone())
	{
		MousePoint = FVector2f(-1000.f, -1000.f);
	}
}

void SRPGCraftingPanel::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	SLeafWidget::OnMouseCaptureLost(CaptureLostEvent);
	Pressed = FHit();
}

// ---------------------------------------------------------------------------------------------------------------------
// Text

void SRPGCraftingPanel::AddDescription(TArray<FLine>& Lines, ERPGResource Resource, const FRPGItemRow& Wand, const FRPGSpellRow& Attack, float Width)
{
	using namespace RPGCraftingPanelPrivate;

	const auto AddWrapped = [&Lines, Width](const FString& Text, ETone Tone)
	{
		for (const FString& Part : RPGPanelSkin::Wrap(Text, EText::Body, Width))
		{
			FLine& Line = Lines.AddDefaulted_GetRef();
			Line.Text = Part;
			Line.Tone = Tone;
		}
	};
	AddWrapped(Attack.Description, ETone::Normal);
	AddWrapped(Attack.TwistText, ETone::Accent);
	AddWrapped(FString::Join(RPGSpellFusion::GetEffectWords(Attack), TEXT(", ")), ETone::Good);
	for (const ERPGWandTrait Trait : Wand.Wand.Traits)
	{
		AddWrapped(FString::Printf(TEXT("%s: %s"), RPGWandCraft::GetTraitName(Trait), *RPGClasses::NameResource(RPGWandCraft::GetTraitText(Trait), Resource)), ETone::Accent);
	}
}

bool SRPGCraftingPanel::IsWorthALine(const RPGWandCraft::FWandLine& Number)
{
	// Zeroes and a single cast at once are not.
	return Number.Value != (FCString::Strcmp(Number.Label, TEXT("Casts at once")) == 0 ? 1.f : 0.f);
}

float SRPGCraftingPanel::GetHeight(const TArray<FLine>& Lines)
{
	float Height = 0.f;
	for (const FLine& Line : Lines)
	{
		Height += Line.Gap + RPGPanelSkin::GetLineHeight(Line.Style);
	}
	return Height;
}

void SRPGCraftingPanel::DrawLines(RPGPanelSkin::FCanvas& Painter, const TArray<FLine>& Lines, float X, float Y, float Width, float Bottom)
{
	for (const FLine& Line : Lines)
	{
		const float Height = RPGPanelSkin::GetLineHeight(Line.Style);
		Y += Line.Gap;
		if (Y + Height > Bottom)
		{
			return;
		}
		RPGPanelSkin::Text(Painter, Line.Text, X, Y, Line.Style, Line.Color.IsSet() ? Line.Color.GetValue() : RPGPanelSkin::GetToneColor(Line.Tone));
		RPGPanelSkin::Text(Painter, Line.RightText, X + Width, Y, RPGPanelSkin::EText::Value, RPGPanelSkin::ETone::Normal, ERPGTextAlign::Right);
		Y += Height;
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Painting

int32 SRPGCraftingPanel::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGCraftingPanelPrivate;

	FModel Model;
	if (!BuildModel(Model))
	{
		return LayerId;
	}

	RPGPanelSkin::FCanvas Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FVector2f Origin = RPGPanelSkin::GetWindowOrigin(Painter.GetSize(), WindowWidth, WindowHeight);
	const FHit Hover = HitTest(Model, MousePoint, Painter.GetSize());

	RPGPanelSkin::Window(Painter, Origin.X, Origin.Y, WindowWidth, WindowHeight, Model.bOaths ? TEXT("The Anvil") : TEXT("The Joining Table"));
	RPGPanelSkin::Rule(Painter, Origin.X + SplitX, Origin.Y + HeadY, 1.f, 290.f);
	DrawBelt(Painter, Model, Origin, Hover);
	DrawWands(Painter, Model, Origin, Hover);
	DrawRecipes(Painter, Model, Origin);
	if (Model.bOaths)
	{
		DrawAnvil(Painter, Model, Origin, Hover);
	}
	else
	{
		DrawMerge(Painter, Model, Origin, Hover);
	}

	const RPGPanelSkin::FHint Hints[] =
	{
		{ TEXT("LMB"), TEXT("Put on the table") }, { TEXT("Drag"), TEXT("Onto the table or your hand") }, { TEXT("RMB"), TEXT("Into your hand") },
		{ RPGKeys::GetKeyLabel(ERPGAction::Anvil), TEXT("Close") }
	};
	static const RPGPanelSkin::FHint OathHints[] =
	{
		{ TEXT("LMB"), TEXT("Make it the sworn one") }, { TEXT("Drag"), TEXT("Onto your hand") }, { TEXT("RMB"), TEXT("Into your hand") }, { TEXT("K"), TEXT("Close") }
	};
	static const RPGPanelSkin::FHint FamilyHints[] =
	{
		{ TEXT("LMB"), TEXT("Show its family") }, { TEXT("Drag"), TEXT("Onto your hand") }, { TEXT("RMB"), TEXT("Into your hand") }, { TEXT("K"), TEXT("Close") }
	};
	const TConstArrayView<RPGPanelSkin::FHint> Shown = !Model.bOaths || Model.Page == HeirPage ? MakeArrayView(Hints) : Model.Page == OathPage ? MakeArrayView(OathHints) : MakeArrayView(FamilyHints);
	RPGPanelSkin::Hints(Painter, Shown, Origin.X + LeftX, Origin.Y + WindowHeight - 20.f);

	if (IsDragging())
	{
		Painter.Raise();
		DrawWand(Painter, *Model.Data, Model.Data->FindItem(Pressed.Id), MousePoint.X - Cell * 0.5f, MousePoint.Y - Cell * 0.5f, Cell);
	}
	else if (!DrawChoiceTooltip(Painter, Model, Hover))
	{
		DrawTooltip(Painter, Model, Hover);
	}
	return Painter.GetLayer();
}

void SRPGCraftingPanel::DrawWand(RPGPanelSkin::FCanvas& Painter, const URPGDataSubsystem& Data, const FRPGItemRow* Wand, float X, float Y, float Size, float Opacity)
{
	if (Wand)
	{
		const FRPGSpellRow* Attack = FindAttack(Data, Wand);
		RPGPanelSkin::WandIcon(Painter, X, Y, Size, RPGItemArt::GetWandLook(Data, *Wand, Attack), Attack, Opacity);
	}
}

void SRPGCraftingPanel::DrawBelt(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingPanelPrivate;

	RPGPanelSkin::Text(Painter, TEXT("In your hand"), Origin.X + LeftX, Origin.Y + HeadY, EText::Heading, ETone::Dim);
	for (int32 Index = 0; Index < RPGWandBelt::SlotCount; ++Index)
	{
		const FVector2f Corner = Origin + GetBeltCell(Index);
		const FRPGItemRow* Wand = Model.Inventory->GetBeltWand(Index);
		const bool bOpen = Model.Inventory->IsBeltSlotOpen(Index);
		RPGPanelSkin::FSlotLook Look;
		if (Wand)
		{
			Look.Rarity = Wand->Rarity;
		}
		Look.bLocked = !bOpen;
		Look.bTarget = bOpen && IsDragging();
		Look.bHovered = bOpen && Hover.Area == EArea::Belt && Hover.Index == Index;
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, Cell, Look);
		if (bOpen)
		{
			DrawWand(Painter, *Model.Data, Wand, Corner.X, Corner.Y, Cell, IsDragging() && Wand && Pressed.Id == Wand->Id ? LiftedOpacity : 1.f);
		}
		RPGPanelSkin::KeyPlate(Painter, RPGKeys::GetCapLabel(RPGKeys::GetWeapon(Index)), Corner.X + Cell * 0.5f, Corner.Y + 29.f);
	}
}

void SRPGCraftingPanel::DrawWands(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingPanelPrivate;

	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("All %s"), GetNoun(Model.Inventory, true)), Origin.X + LeftX, Origin.Y + GridY - 14.f, EText::Heading, ETone::Dim);
	RPGPanelSkin::Text(Painter, FString::FromInt(Model.Wands.Num()), Origin.X + LeftX + LeftWidth, Origin.Y + GridY - 14.f, EText::Body, ETone::Dim, ERPGTextAlign::Right);

	const int32 MaxScroll = GetMaxScroll(Model.Wands.Num());
	const int32 Scroll = FMath::Clamp(WandScroll, 0, MaxScroll);
	TArray<FVector2f, TInlineAllocator<2>> InUse;
	for (int32 Index = 0; Index < Columns * Rows; ++Index)
	{
		const int32 WandIndex = Index + Scroll * Columns;
		const FName Id = Model.Wands.IsValidIndex(WandIndex) ? Model.Wands[WandIndex] : FName();
		const FRPGItemRow* Wand = Model.Data->FindItem(Id);
		const FVector2f Corner = Origin + GetGridCell(Index);
		RPGPanelSkin::FSlotLook Look;
		if (Wand)
		{
			Look.Rarity = Wand->Rarity;
		}
		Look.bHovered = Hover.Area == EArea::Wand && Hover.Index == Index;
		Look.bMarked = Wand && (Id == Model.Sockets[0] || Id == Model.Sockets[1]);
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, Cell, Look);
		const bool bLifted = IsDragging() && Pressed.Id == Id;
		DrawWand(Painter, *Model.Data, Wand, Corner.X, Corner.Y, Cell, bLifted ? LiftedOpacity : Look.bMarked ? 0.6f : 1.f);
		if (Look.bMarked)
		{
			InUse.Add(Corner);
		}
	}
	if (MaxScroll > 0)
	{
		RPGPanelSkin::ScrollBar(Painter, Origin.X + LeftX + LeftWidth + 7.f, Origin.Y + GridY, Rows * CellStep - 4.f,
			static_cast<float>(Rows) / (Rows + MaxScroll), static_cast<float>(Scroll) / MaxScroll);
	}
	if (InUse.Num() > 0)
	{
		// The wands reach into this corner, so the marks need to be on top.
		Painter.Raise();
		for (const FVector2f& Corner : InUse)
		{
			RPGPanelSkin::Sign(Painter, RPGPanelSkin::ESign::Check, Corner.X + 26.f, Corner.Y - 3.f);
		}
	}
}

void SRPGCraftingPanel::DrawRecipes(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin) const
{
	using namespace RPGCraftingPanelPrivate;

	constexpr float RowHeight = 12.f;
	constexpr float IconStep = 14.f;
	constexpr int32 MaxShown = 3;

	// Only what could be made right now: every attack of the recipe is on a wand of its own.
	TArray<FName> Attacks;
	for (const FName& Id : Model.Wands)
	{
		if (const FRPGItemRow* Wand = Model.Data->FindItem(Id))
		{
			Attacks.Add(Wand->Wand.SpellId);
		}
	}
	TArray<const FRPGFusionRow*> Reachable;
	for (const FName& Id : Model.Data->GetFusionIds())
	{
		const FRPGFusionRow* Recipe = Model.Data->FindFusion(Id);
		TArray<FName> Left = Attacks;
		bool bReachable = Recipe && Recipe->Ingredients.Num() > 1;
		for (int32 Index = 0; bReachable && Index < Recipe->Ingredients.Num(); ++Index)
		{
			bReachable = Left.RemoveSingle(Recipe->Ingredients[Index]) > 0;
		}
		if (bReachable)
		{
			Reachable.Add(Recipe);
		}
	}

	const float X = Origin.X + LeftX;
	const float Top = Origin.Y + RecipesY + 13.f;
	RPGPanelSkin::Text(Painter, FString::Printf(TEXT("Whispers from your %s"), GetNoun(Model.Inventory, true)), X, Origin.Y + RecipesY, EText::Heading, ETone::Dim);
	for (int32 Row = 0; Row < FMath::Min(Reachable.Num(), MaxShown); ++Row)
	{
		// The elements are a hint, not the answer.
		const TArray<FName>& Ingredients = Reachable[Row]->Ingredients;
		RPGPanelSkin::Text(Painter, Reachable[Row]->DisplayName, X, Top + Row * RowHeight, EText::Body);
		for (int32 Part = 0; Part < Ingredients.Num(); ++Part)
		{
			if (const FRPGSpellRow* Spell = Model.Data->FindSpell(Ingredients[Part]))
			{
				RPGPanelSkin::ElementIcon(Painter, X + LeftWidth + 2.f - (Ingredients.Num() - Part) * IconStep, Top + Row * RowHeight - 2.f, Spell->Element);
			}
		}
	}
	if (Reachable.IsEmpty())
	{
		RPGPanelSkin::Text(Painter, TEXT("They have nothing to say to each other."), X, Top, EText::Body, ETone::Off);
	}
}

void SRPGCraftingPanel::DrawMerge(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin, const FHit& Hover) const
{
	using namespace RPGCraftingPanelPrivate;

	const float Charge = IsMerging()
		? FMath::Clamp(1.f - static_cast<float>((MergeEnd - FSlateApplication::Get().GetCurrentTime()) / MergeSeconds), 0.f, 1.f) : 0.f;
	const bool bPreview = Model.Action == EAction::Merge;
	const bool bApart = Model.Action == EAction::TakeApart;
	const FRPGItemRow* Wands[2] = { Model.Data->FindItem(Model.Sockets[0]), Model.Data->FindItem(Model.Sockets[1]) };

	// What to do, or why it does not work.
	const bool bProblem = !Model.Problem.IsEmpty();
	const FString Note = bProblem ? Model.Problem : bApart ? FString(TEXT("Gives both back as they were. Or add another one."))
		: bPreview ? FString(Model.bOaths ? TEXT("You can undo it for free until the heir has earned an honour or a shame.") : TEXT("You can take it apart again for free.")) : Model.bOaths
			? FString::Printf(TEXT("Put in two %s. Their heir fights with the attacks of both."), GetNoun(Model.Inventory, true))
			: FString::Printf(TEXT("Put in two %s. Their attacks become one."), GetNoun(Model.Inventory, true));
	if (!Model.bOaths)
	{
		RPGPanelSkin::Text(Painter, TEXT("Two become one"), Origin.X + RightX, Origin.Y + HeadY, EText::Heading);
	}
	const float NoteY = Origin.Y + (Model.bOaths ? PageY : HeadY + 16.f);
	const TArray<FString> NoteLines = RPGPanelSkin::Wrap(Note, EText::Body, 104.f);
	for (int32 Index = 0; Index < FMath::Min(NoteLines.Num(), Model.bOaths ? 7 : 8); ++Index)
	{
		RPGPanelSkin::Text(Painter, NoteLines[Index], Origin.X + RightX, NoteY + Index * RPGPanelSkin::GetLineHeight(EText::Body),
			EText::Body, bProblem ? ETone::Bad : ETone::Dim);
	}

	// The two wands. The places first, so that a wand on its way to the middle stays on top.
	const FVector2f ResultCorner = Origin + GetResultCorner();
	RPGPanelSkin::FSlotLook ResultLook;
	if (bPreview)
	{
		ResultLook.Rarity = Model.ResultWand.Rarity;
	}
	RPGPanelSkin::Slot(Painter, ResultCorner.X, ResultCorner.Y, RPGPanelSkin::LargeSize, ResultLook);
	for (int32 Index = 0; Index < 2; ++Index)
	{
		const FVector2f Corner = Origin + GetSocket(Index);
		RPGPanelSkin::FSlotLook Look;
		if (Wands[Index])
		{
			Look.Rarity = Wands[Index]->Rarity;
		}
		Look.bTarget = IsDragging();
		Look.bHovered = Hover.Area == EArea::Socket && Hover.Index == Index;
		RPGPanelSkin::Slot(Painter, Corner.X, Corner.Y, SocketSize, Look);
		if (!Wands[Index])
		{
			RPGPanelSkin::EmptyIcon(Painter, Corner.X, Corner.Y, SocketSize, RPGPanelSkin::EEmpty::Wand);
		}
	}
	const ETone SignTone = bPreview ? ETone::Dim : ETone::Off;
	const float SignY = Origin.Y + SocketY + SocketSize * 0.5f - 6.f;
	RPGPanelSkin::Sign(Painter, RPGPanelSkin::ESign::Plus, Origin.X + (ColumnX[0] + ColumnX[1]) * 0.5f - 6.f, SignY, SignTone);
	RPGPanelSkin::Sign(Painter, RPGPanelSkin::ESign::Becomes, Origin.X + 550.f, SignY, SignTone);

	for (int32 Index = 0; Index < 2; ++Index)
	{
		// While they merge, both are pulled into the result.
		const FVector2f From = Origin + GetSocket(Index);
		const FVector2f To = ResultCorner + FVector2f(RPGPanelSkin::LargeSize - SocketSize) * 0.5f;
		const FVector2f Corner = FMath::Lerp(From, To, Charge * Charge);
		const bool bLifted = IsDragging() && Wands[Index] && Pressed.Id == Wands[Index]->Id;
		DrawWand(Painter, *Model.Data, Wands[Index], Corner.X, Corner.Y, SocketSize, bLifted ? LiftedOpacity : 1.f);

		const FRPGSpellRow* Attack = FindAttack(*Model.Data, Wands[Index]);
		const TArray<FString> Lines = RPGPanelSkin::Wrap(Attack ? Attack->DisplayName : FString(TEXT("Empty")), EText::Body, 78.f);
		for (int32 Line = 0; Line < FMath::Min(Lines.Num(), 2); ++Line)
		{
			RPGPanelSkin::Text(Painter, Lines[Line], Origin.X + ColumnX[Index], Origin.Y + NamesY + Line * 13.f, EText::Body,
				Attack ? ETone::Normal : ETone::Off, ERPGTextAlign::Center);
		}
	}
	if (bPreview)
	{
		// The parents of a wand that does not exist yet are already known, so it has its picture.
		RPGPanelSkin::WandIcon(Painter, ResultCorner.X, ResultCorner.Y, RPGPanelSkin::LargeSize,
			RPGItemArt::GetWandLook(*Model.Data, Model.ResultWand, &Model.ResultAttack), nullptr, IsMerging() ? Charge * Charge : 1.f);
		const TArray<FString> Lines = RPGPanelSkin::Wrap(Model.ResultAttack.DisplayName, EText::Heading, 104.f);
		for (int32 Line = 0; Line < FMath::Min(Lines.Num(), 2); ++Line)
		{
			RPGPanelSkin::Text(Painter, Lines[Line], Origin.X + ColumnX[2], Origin.Y + NamesY + Line * 13.f, EText::Heading,
				RPGPanelSkin::GetRarityColor(Model.ResultWand.Rarity), ERPGTextAlign::Center);
		}
	}

	if (Model.bOaths)
	{
		DrawHeir(Painter, Model, Origin, Hover);
	}
	else
	{
		DrawNumbers(Painter, Model, Origin);
	}

	const bool bEnabled = Model.Action != EAction::None;
	RPGPanelSkin::Button(Painter, Origin.X + ButtonX, Origin.Y + ButtonY, ButtonWidth, ButtonHeight, Model.bOaths ? (Model.bFight ? TEXT("Not in a fight") : bApart ? TEXT("Undo") : TEXT("Forge")) : bApart ? TEXT("Take apart") : TEXT("Merge"),
		!bEnabled ? RPGPanelSkin::EButton::Disabled : IsMerging() ? RPGPanelSkin::EButton::Pressed
			: Hover.Area == EArea::Action ? RPGPanelSkin::EButton::Hovered : RPGPanelSkin::EButton::Ready);
}

void SRPGCraftingPanel::DrawNumbers(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FVector2f& Origin) const
{
	using namespace RPGCraftingPanelPrivate;

	const float X = Origin.X + RightX;
	float Y = Origin.Y + NumbersY;
	RPGPanelSkin::Rule(Painter, X - 6.f, Y, RightWidth + 10.f, 1.f);
	Y += 4.f;

	// One column for each wand and one for the result, below their pictures.
	TArray<RPGWandCraft::FWandLine> Numbers[3];
	const FRPGItemRow* Shown = nullptr;
	const FRPGSpellRow* ShownAttack = nullptr;
	int32 ShownCount = 0;
	for (int32 Column = 0; Column < 3; ++Column)
	{
		const bool bResult = Column == 2;
		const FRPGItemRow* Wand = !bResult ? Model.Data->FindItem(Model.Sockets[Column]) : Model.Action == EAction::Merge ? &Model.ResultWand : nullptr;
		const FRPGSpellRow* Attack = !bResult ? FindAttack(*Model.Data, Wand) : Wand ? &Model.ResultAttack : nullptr;
		if (Wand && Attack)
		{
			Numbers[Column] = RPGWandCraft::ListNumbers(*Wand, *Attack);
			Shown = Wand;
			ShownAttack = Attack;
			++ShownCount;
		}
	}

	if (!Shown)
	{
		Y += 10.f;
		const bool bWands = RPGClasses::GetFamily(Model.Inventory->GetOwner()) == ERPGWeaponFamily::Wand;
		const FString Paragraphs[] = {
			FString::Printf(TEXT("Every %s has one attack. Merge two and you get one attack that does both: %s."), GetNoun(Model.Inventory, false),
				bWands ? TEXT("a bolt that bursts into ice, a shield that explodes, a rift that spits bones")
					: TEXT("a leap that lands in a whirl, a cut that ends in a shock wave, a mark that bursts into knives")),
			TEXT("It waits a little longer between two uses and hits much harder. The traits of both stay."),
			TEXT("Two with the same attack make a giant one. Three attacks fit into one weapon, no more.") };
		for (const FString& Paragraph : Paragraphs)
		{
			for (const FString& Line : RPGPanelSkin::Wrap(Paragraph, EText::Body, RightWidth))
			{
				RPGPanelSkin::Text(Painter, Line, X, Y, EText::Body, ETone::Dim);
				Y += RPGPanelSkin::GetLineHeight(EText::Body);
			}
			Y += 6.f;
		}
		return;
	}

	// The last column that is there names the lines, because the word for the damage depends on the attack.
	const TArray<RPGWandCraft::FWandLine>& Names = !Numbers[2].IsEmpty() ? Numbers[2] : !Numbers[1].IsEmpty() ? Numbers[1] : Numbers[0];
	const bool bCompare = !Numbers[0].IsEmpty() && !Numbers[1].IsEmpty() && !Numbers[2].IsEmpty();
	TArray<int32, TInlineAllocator<8>> Used;
	for (int32 Index = 0; Index < Names.Num(); ++Index)
	{
		for (const TArray<RPGWandCraft::FWandLine>& Column : Numbers)
		{
			if (Column.IsValidIndex(Index) && IsWorthALine(Column[Index]))
			{
				Used.AddUnique(Index);
			}
		}
	}
	const float RowHeight = Used.Num() > 5 ? 14.f : 15.f;
	for (int32 Row = 0; Row < Used.Num(); ++Row)
	{
		const int32 Index = Used[Row];
		if (Row % 2 == 0)
		{
			RPGPanelSkin::Band(Painter, X - 6.f, Y, RightWidth + 10.f, RowHeight);
		}
		RPGPanelSkin::Text(Painter, RPGClasses::NameResource(Names[Index].Label, RPGClasses::GetResource(Model.Inventory->GetOwner())), X, Y + 4.f, EText::Body, ETone::Dim);
		for (int32 Column = 0; Column < 2; ++Column)
		{
			if (Numbers[Column].IsValidIndex(Index))
			{
				RPGPanelSkin::Text(Painter, Numbers[Column][Index].Text, Origin.X + ColumnX[Column], Y + 4.f, EText::Body, ETone::Normal, ERPGTextAlign::Center);
			}
		}
		if (Numbers[2].IsValidIndex(Index))
		{
			// Better or worse only when it beats both wands or neither.
			const RPGWandCraft::FWandLine& Result = Numbers[2][Index];
			ETone Tone = ETone::Normal;
			if (bCompare)
			{
				const float Low = FMath::Min(Numbers[0][Index].Value, Numbers[1][Index].Value);
				const float High = FMath::Max(Numbers[0][Index].Value, Numbers[1][Index].Value);
				const bool bHigher = Result.Value > High;
				if (bHigher || Result.Value < Low)
				{
					Tone = bHigher == Result.bLessIsBetter ? ETone::Bad : ETone::Good;
					RPGPanelSkin::Sign(Painter, bHigher ? RPGPanelSkin::ESign::Up : RPGPanelSkin::ESign::Down,
						Origin.X + ColumnX[2] + FMath::FloorToFloat(RPGPanelSkin::MeasureText(Result.Text, EText::Value) * 0.5f) + 4.f, Y + 5.f, Tone);
				}
			}
			RPGPanelSkin::Text(Painter, Result.Text, Origin.X + ColumnX[2], Y + 4.f, EText::Value, Tone, ERPGTextAlign::Center);
		}
		Y += RowHeight;
	}

	// What it does. Two wands that do not go together have nothing in common to say here.
	if (ShownCount == 2)
	{
		return;
	}
	struct FPart
	{
		FString Text;
		ETone Tone = ETone::Normal;
	};
	TArray<FPart> Parts;
	// What is lost comes first, because the last lines are the ones that may not fit.
	TArray<FString> Lost;
	for (int32 Index = 0; bCompare && Index < 2; ++Index)
	{
		if (const FRPGItemRow* Parent = Model.Data->FindItem(Model.Sockets[Index]))
		{
			for (const ERPGWandTrait Trait : Parent->Wand.Traits)
			{
				if (!Shown->Wand.Has(Trait))
				{
					Lost.AddUnique(RPGWandCraft::GetTraitName(Trait));
				}
			}
		}
	}
	if (Lost.Num() > 0)
	{
		Parts.Add({ FString::Printf(TEXT("No room for %s."), *FString::Join(Lost, TEXT(", "))), ETone::Bad });
	}
	// Only the names. What they do is in the tooltips.
	TArray<FString> Traits;
	for (const ERPGWandTrait Trait : Shown->Wand.Traits)
	{
		Traits.Add(RPGWandCraft::GetTraitName(Trait));
	}
	Parts.Add({ FString::Join(Traits, TEXT(", ")), ETone::Accent });
	Parts.Add({ ShownAttack->Description, ETone::Normal });
	Parts.Add({ ShownAttack->TwistText, ETone::Accent });
	Parts.Add({ FString::Join(RPGSpellFusion::GetEffectWords(*ShownAttack), TEXT(", ")), ETone::Good });

	// Over the whole width, and further down beside the button.
	constexpr float NarrowWidth = 236.f;
	const float LineHeight = RPGPanelSkin::GetLineHeight(EText::Body);
	const float Bottom = Origin.Y + WindowHeight - 22.f;
	Y += 9.f;
	TArray<FLine> Lines;
	for (const FPart& Part : Parts)
	{
		FString Rest = Part.Text;
		while (!Rest.IsEmpty())
		{
			const float LineBottom = Y + (Lines.Num() + 1) * LineHeight;
			TArray<FString> Wrapped = RPGPanelSkin::Wrap(Rest, EText::Body, LineBottom <= Origin.Y + ButtonY - 4.f ? RightWidth : NarrowWidth);
			if (Wrapped.IsEmpty())
			{
				break;
			}
			FLine& Line = Lines.AddDefaulted_GetRef();
			Line.Text = Wrapped[0];
			Line.Tone = Part.Tone;
			Wrapped.RemoveAt(0);
			Rest = FString::Join(Wrapped, TEXT(" "));
		}
	}
	const int32 Room = FMath::Max(1, FMath::FloorToInt32((Bottom - Y) / LineHeight));
	if (Lines.Num() > Room)
	{
		Lines.SetNum(Room);
		if (Room > 1)
		{
			Lines[Room - 2].Text += TEXT("...");
		}
		Lines.Last().Text = TEXT("Point at it to read the rest.");
		Lines.Last().Tone = ETone::Dim;
	}
	DrawLines(Painter, Lines, X, Y, RightWidth, Bottom);
}

void SRPGCraftingPanel::DrawTooltip(RPGPanelSkin::FCanvas& Painter, const FModel& Model, const FHit& Hover) const
{
	using namespace RPGCraftingPanelPrivate;

	// The result has no id yet.
	const bool bResult = Hover.Area == EArea::Result;
	const FRPGItemRow* Wand = IsMerging() ? nullptr : bResult ? &Model.ResultWand : Model.Data->FindItem(Hover.Id);
	const FRPGSpellRow* Attack = bResult ? &Model.ResultAttack : FindAttack(*Model.Data, Wand);
	if (!Wand || !Attack)
	{
		return;
	}

	constexpr float Padding = 10.f;
	constexpr float Width = TooltipWidth - 2.f * Padding;
	TArray<FLine> Lines;
	const auto AddWrapped = [&Lines](const FString& Text, EText Style, const FLinearColor& Color)
	{
		for (const FString& Part : RPGPanelSkin::Wrap(Text, Style, Width))
		{
			FLine& Line = Lines.AddDefaulted_GetRef();
			Line.Text = Part;
			Line.Style = Style;
			Line.Color = Color;
		}
	};
	AddWrapped(Attack->DisplayName, EText::Heading, RPGPanelSkin::GetRarityColor(Wand->Rarity));
	AddWrapped(FString::Printf(TEXT("%s, %s"), *Wand->DisplayName, *FString(RPGLootStyle::RarityName(Wand->Rarity)).ToLower()), EText::Small, RPGPanelSkin::GetToneColor(ETone::Dim));
	// A little room where something new begins.
	constexpr float Gap = 5.f;
	const int32 DeedsStart = Lines.Num();
	if (Model.bOaths)
	{
		AddDeeds(Lines, *Model.Data, *Wand, Width);
	}
	const int32 DescriptionStart = Lines.Num();
	AddDescription(Lines, RPGClasses::GetResource(Model.Inventory->GetOwner()), *Wand, *Attack, Width);
	const int32 NumbersStart = Lines.Num();
	for (const RPGWandCraft::FWandLine& Number : RPGWandCraft::ListNumbers(*Wand, *Attack))
	{
		if (IsWorthALine(Number))
		{
			FLine& Line = Lines.AddDefaulted_GetRef();
			Line.Text = RPGClasses::NameResource(Number.Label, RPGClasses::GetResource(Model.Inventory->GetOwner()));
			Line.RightText = Number.Text;
			Line.Tone = ETone::Dim;
		}
	}

	for (const int32 Start : { DeedsStart, DescriptionStart, NumbersStart })
	{
		if (Lines.IsValidIndex(Start))
		{
			Lines[Start].Gap = Gap;
		}
	}

	const float Height = GetHeight(Lines) + 2.f * Padding - 1.f;
	const FVector2f Size = Painter.GetSize();
	const float X = FMath::FloorToFloat(FMath::Min(MousePoint.X + 12.f, Size.X - TooltipWidth - 4.f));
	const float Y = FMath::FloorToFloat(FMath::Clamp(MousePoint.Y + 7.f, 4.f, FMath::Max(4.f, Size.Y - Height - 4.f)));
	RPGPanelSkin::Tooltip(Painter, X, Y, TooltipWidth, Height, Wand->Rarity);
	DrawLines(Painter, Lines, X + Padding, Y + Padding + 1.f, Width, Y + Height);
}
