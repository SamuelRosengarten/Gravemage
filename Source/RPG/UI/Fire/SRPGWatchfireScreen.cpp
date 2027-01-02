#include "UI/Fire/SRPGWatchfireScreen.h"

#include "Components/ActorComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGStatText.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Fire/SRPGArtScreen.h"

#define LOCTEXT_NAMESPACE "RPGWatchfire"

/** In units. Tools/UI/mock.py has the same numbers. */
namespace RPGWatchfirePrivate
{
	// In the field of RPGAltar.h. Tools/UI/mock_altar.py has the same numbers.
	constexpr int32 RowCount = 5;
	constexpr int32 DoorStep = 132;
	constexpr int32 DoorWidth = 104;
	constexpr int32 DoorHeight = 146;
	constexpr int32 DoorX = 480 - 2 * DoorStep - DoorWidth / 2;
	constexpr int32 DoorY = 128;
	constexpr FRPGArtRect Detail = { 168, 336, 624, 164 };
	constexpr FRPGArtRect LeaveButton = { 670, 462, 104, 26 };
	constexpr int32 MaxPips = 10;
	constexpr double FlashSeconds = 0.9;

	const FLinearColor BloodColor(FColor(240, 150, 136));

	/** What levels make stronger. */
	const ERPGStat Shown[] = { ERPGStat::MaxHealth, ERPGStat::MaxMana, ERPGStat::SpellPower, ERPGStat::CritChance, ERPGStat::Armor };

	FString ToNumber(int32 Value)
	{
		return FText::AsNumber(Value).ToString();
	}

	const APawn* FindPawn(const UWorld* World)
	{
		const APlayerController* Player = World ? World->GetFirstPlayerController() : nullptr;
		return Player ? Player->GetPawn() : nullptr;
	}

	/** The component of the player that has this interface. */
	template <typename InterfaceType>
	InterfaceType* FindOn(const APawn* Pawn)
	{
		if (Pawn)
		{
			for (UActorComponent* Component : Pawn->GetComponents())
			{
				if (InterfaceType* Found = Cast<InterfaceType>(Component))
				{
					return Found;
				}
			}
		}
		return nullptr;
	}
}

bool SRPGWatchfireScreen::IsAtFire(const UWorld* InWorld)
{
	using namespace RPGWatchfirePrivate;
	const IRPGFireSource* Source = FindOn<IRPGFireSource>(FindPawn(InWorld));
	return Source && Source->GetFireView().bAtFire;
}

const APawn* SRPGWatchfireScreen::GetPawn() const
{
	return RPGWatchfirePrivate::FindPawn(World.Get());
}

IRPGFireSource* SRPGWatchfireScreen::GetSource() const
{
	return RPGWatchfirePrivate::FindOn<IRPGFireSource>(GetPawn());
}

FRPGFireView SRPGWatchfireScreen::GetView() const
{
	const IRPGFireSource* Source = GetSource();
	return Source ? Source->GetFireView() : FRPGFireView();
}

int32 SRPGWatchfireScreen::GetPoints() const
{
	const IRPGClassSource* Class = RPGWatchfirePrivate::FindOn<IRPGClassSource>(GetPawn());
	return Class ? Class->GetUpgradePoints() : 0;
}

FRPGArtView SRPGWatchfireScreen::GetArt() const
{
	const IRPGArtSource* Source = SRPGArtScreen::FindSource(World.Get());
	return Source ? Source->GetArt() : FRPGArtView();
}

FString SRPGWatchfireScreen::FindFireName() const
{
	const IRPGWorldProgress* Progress = RPGWatchfirePrivate::FindOn<IRPGWorldProgress>(GetPawn());
	FRPGWorldMapView Map;
	if (Progress && Progress->GetWorldMap(Map))
	{
		const FName Here = GetView().Fire;
		if (const FRPGMapFire* Fire = Map.Fires.FindByPredicate([Here](const FRPGMapFire& Each) { return Each.Id == Here; }))
		{
			return Fire->Name;
		}
	}
	return LOCTEXT("Name", "Watchfire").ToString();
}

void SRPGWatchfireScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnTree = InArgs._OnTree;
	OnArt = InArgs._OnArt;
	OnTravel = InArgs._OnTravel;
	OnBack = InArgs._OnBack;
	FireName = FindFireName();
	for (const ERPGStat Stat : RPGWatchfirePrivate::Shown)
	{
		Numbers.Add({ Stat, 0.f });
	}
	const auto Act = [this](ERow Row) { return FSimpleDelegate::CreateSP(this, &SRPGWatchfireScreen::Do, Row); };
	TArray<FRPGMenuEntry> Menu;
	// Always enabled, so that the words for a greyed row can be read. CanDo decides.
	Menu.Add({ LOCTEXT("Level", "Grow stronger"), Act(ERow::Level), true });
	Menu.Add({ LOCTEXT("Tree", "Upgrades"), Act(ERow::Tree), true });
	Menu.Add({ LOCTEXT("Art", "Art of your class"), Act(ERow::Art), true });
	Menu.Add({ LOCTEXT("Rest", "Rest"), Act(ERow::Rest), true });
	Menu.Add({ LOCTEXT("Travel", "Travel"), Act(ERow::Travel), true });
	Menu.Add({ LOCTEXT("Leave", "Leave"), OnBack, true });
	SetupMenu(MoveTemp(Menu), !GetView().bCanAfford && GetPoints() > 0 ? static_cast<int32>(ERow::Tree) : static_cast<int32>(ERow::Level));
}

// --- State -----------------------------------------------------------------------------------------------------------

bool SRPGWatchfireScreen::CanDo(ERow Row) const
{
	using namespace RPGWatchfirePrivate;
	switch (Row)
	{
	case ERow::Level:
	{
		const FRPGFireView View = GetView();
		return View.bAtFire && View.bCanAfford;
	}
	case ERow::Art: return !GetArt().ArtId.IsNone();
	case ERow::Rest:
	{
		// Something is missing that the fire gives back.
		const URPGHealthComponent* Health = URPGHealthComponent::Find(GetPawn());
		const IRPGFlaskSource* Flasks = FindOn<IRPGFlaskSource>(GetPawn());
		const auto IsLow = [Flasks](bool bHealth)
		{
			const FRPGFlaskView Flask = Flasks->GetFlask(bHealth);
			return Flask.Sips < Flask.MostSips;
		};
		return (Health && Health->GetHealthFraction() < 0.999f) || (Flasks && (IsLow(true) || IsLow(false)));
	}
	case ERow::Travel:
	{
		const IRPGWorldProgress* Progress = FindOn<IRPGWorldProgress>(GetPawn());
		return Progress && Progress->CanTravel();
	}
	default: return true;
	}
}

void SRPGWatchfireScreen::Do(ERow Row)
{
	const double Now = FSlateApplication::Get().GetCurrentTime();
	if (!CanDo(Row))
	{
		RefusedTime = Now;
		return;
	}
	switch (Row)
	{
	case ERow::Level:
	{
		// What it gives is measured, so that the window never promises anything else than what the game does.
		const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetPawn());
		TArray<float> Before;
		for (const FNumber& Number : Numbers)
		{
			Before.Add(Stats ? Stats->GetStat(Number.Stat) : 0.f);
		}
		IRPGFireSource* Source = GetSource();
		if (!Source || !Source->BuyLevel())
		{
			RefusedTime = Now;
			return;
		}
		for (int32 Index = 0; Index < Numbers.Num(); ++Index)
		{
			Numbers[Index].Gained = Stats ? Stats->GetStat(Numbers[Index].Stat) - Before[Index] : 0.f;
		}
		BoughtTime = Now;
		return;
	}
	// Last, because each of these may destroy this widget.
	case ERow::Tree: OnTree.ExecuteIfBound(); return;
	case ERow::Art: OnArt.ExecuteIfBound(); return;
	case ERow::Travel: OnTravel.ExecuteIfBound(); return;
	case ERow::Rest:
		if (URPGEventSubsystem* Events = URPGEventSubsystem::Get(GetPawn()))
		{
			Events->OnRestWanted.Broadcast();
		}
		OnBack.ExecuteIfBound();
		return;
	default: OnBack.ExecuteIfBound(); return;
	}
}

TArray<FRPGArtRect> SRPGWatchfireScreen::GetButtonAreas(const FIntPoint& Screen) const
{
	using namespace RPGWatchfirePrivate;
	TArray<FRPGArtRect> Areas;
	for (int32 Row = 0; Row < RowCount; ++Row)
	{
		Areas.Add(RPGAltar::ToScreen({ DoorX + Row * DoorStep, DoorY, DoorWidth, DoorHeight + 40 }, Screen));
	}
	Areas.Add(RPGAltar::ToScreen(LeaveButton, Screen));
	return Areas;
}

// --- Painting --------------------------------------------------------------------------------------------------------

void SRPGWatchfireScreen::DrawDoor(FRPGArtPainter& Painter, ERow Row, const FRPGFireView& View) const
{
	using namespace RPGWatchfirePrivate;
	const int32 Index = static_cast<int32>(Row);
	const bool bCan = CanDo(Row);
	const bool bChosen = GetSelected() == Index;
	const float X = static_cast<float>(DoorX + Index * DoorStep);
	const float Middle = X + DoorWidth * 0.5f;
	const float SignY = DoorY + 88.f;
	if (bChosen)
	{
		Painter.Light(Middle, DoorY + 90.f, 96.f, FLinearColor(FColor(255, 110, 30)), 0.22f + 0.05f * FMath::Sin(GetAge() * 5.f));
	}
	RPGAltar::Door(Painter, X, DoorY, !bCan ? RPGAltar::EDoor::Shut : bChosen ? RPGAltar::EDoor::Lit : RPGAltar::EDoor::Cold);

	// What is behind it.
	static const FName Signs[] = { NAME_None, TEXT("sign_Tree"), TEXT("bough_Class"), TEXT("mark_fire"), TEXT("sign_Map") };
	constexpr float Scales[] = { 1.f, 1.35f, 0.84f, 1.5f, 1.35f };
	const float Lift = bChosen && bCan ? 1.06f : 1.f;
	const FLinearColor Tint = bCan ? FLinearColor::White : FLinearColor(0.3f, 0.28f, 0.31f);
	if (Row == ERow::Level)
	{
		// Blood, which the fire drinks.
		Painter.Light(Middle, SignY, 34.f, RPGArtColor::Red, bCan ? 0.3f : 0.1f);
		Painter.Forged(TEXT("blood_drop"), Middle - 8.f * 2.f * Lift, SignY - 10.f * 2.f * Lift, Tint, FRPGForgedCut(), 2.f * Lift);
	}
	else
	{
		if (Row == ERow::Rest && bCan)
		{
			Painter.Light(Middle, SignY - 4.f, 36.f, FLinearColor(FColor(255, 130, 40)), 0.35f);
		}
		Painter.CarvedCentered(Signs[Index], Middle, SignY, Scales[Index] * Lift, Tint);
	}

	static const FText Names[] = { LOCTEXT("LevelRow", "Grow stronger"), LOCTEXT("TreeRow", "Tree"), LOCTEXT("ArtRow", "Art"), LOCTEXT("RestRow", "Rest"), LOCTEXT("TravelRow", "Travel") };
	const float Below = DoorY + DoorHeight + 9.f;
	RPGAltar::Soot(Painter, Middle, Below + 6.f, 150.f, 0.9f);
	Painter.Text(Names[Index].ToString(), Middle, Below, ERPGPixelFont::Name, !bCan ? bChosen ? RPGArtColor::Muted : RPGArtColor::Disabled : RPGArtColor::Cream, ERPGTextAlign::Center);
	// What it costs or holds.
	FText Note;
	FLinearColor NoteColor = RPGArtColor::Gold;
	if (Row == ERow::Level && View.Price > 0)
	{
		Note = FText::Format(LOCTEXT("PriceNote", "{0} blood"), FText::AsNumber(View.Price));
		NoteColor = bCan ? BloodColor : RPGArtColor::Disabled;
	}
	else if (const FRPGArtView Art = Row == ERow::Art ? GetArt() : FRPGArtView(); Art.bPathsOpen && Art.Path.IsNone())
	{
		Note = LOCTEXT("Waits", "a choice waits");
	}
	else if (const int32 Points = Row == ERow::Tree ? GetPoints() : 0; Points > 0)
	{
		Note = FText::Format(LOCTEXT("Points", "{0} {0}|plural(one=point,other=points)"), Points);
	}
	Painter.Text(Note.ToString(), Middle, Below + 16.f, ERPGPixelFont::Bold, NoteColor, ERPGTextAlign::Center);
}

void SRPGWatchfireScreen::DrawLevel(FRPGArtPainter& Painter, const FRPGFireView& View) const
{
	using namespace RPGWatchfirePrivate;
	const float Middle = static_cast<float>(Detail.CenterX());
	const float Flash = FMath::Clamp(1.f - static_cast<float>((FSlateApplication::Get().GetCurrentTime() - BoughtTime) / FlashSeconds), 0.f, 1.f);
	if (View.bHighest)
	{
		Painter.Text(FText::Format(LOCTEXT("Highest", "Level {0}"), View.Level).ToString(), Middle, Detail.Y + 16.f, ERPGPixelFont::Title, RPGArtColor::Gold, ERPGTextAlign::Center);
	}
	else
	{
		Painter.Text(FText::Format(LOCTEXT("From", "Level {0}"), View.Level).ToString(), Middle - 20.f, Detail.Y + 16.f, ERPGPixelFont::Title, FMath::Lerp(RPGArtColor::Cream, RPGArtColor::Gold, Flash), ERPGTextAlign::Right);
		Painter.SpriteCentered(TEXT("arrow"), Middle, Detail.Y + 25.f);
		Painter.Text(FText::Format(LOCTEXT("From", "Level {0}"), View.Level + 1).ToString(), Middle + 20.f, Detail.Y + 16.f, ERPGPixelFont::Title, RPGArtColor::Gold);
	}

	// Side by side, so that the eye goes along one line.
	const URPGStatsComponent* Stats = URPGStatsComponent::Find(GetPawn());
	const float Step = (Detail.W - 40.f) / FMath::Max(1, Numbers.Num());
	for (int32 Index = 0; Stats && Index < Numbers.Num(); ++Index)
	{
		const FNumber& Number = Numbers[Index];
		const RPGStatText::FLabel* Label = RPGStatText::Find(Number.Stat);
		if (!Label)
		{
			continue;
		}
		const float At = Detail.X + 20.f + (Index + 0.5f) * Step;
		const float Y = Detail.Y + 50.f;
		Painter.Text(RPGClasses::NameResource(Label->Name, Stats->GetResource()), At, Y, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
		const FString Value = RPGStatText::FormatValue(Stats->GetStat(Number.Stat), Label->bPercent, false);
		const bool bGained = Number.Gained > KINDA_SMALL_NUMBER;
		Painter.Text(Value, At + (bGained ? -3.f : 0.f), Y + 17.f, ERPGPixelFont::Name, RPGArtColor::Cream, bGained ? ERPGTextAlign::Right : ERPGTextAlign::Center);
		if (bGained)
		{
			Painter.Text(RPGStatText::FormatValue(Number.Gained, Label->bPercent, true), At + 3.f, Y + 18.f, ERPGPixelFont::Bold, FMath::Lerp(RPGArtColor::Green, RPGArtColor::White, Flash));
		}
	}
	const FText Promise = View.bHighest ? LOCTEXT("NoMore", "The fire has nothing left to teach you.")
		: BoughtTime > 0.0 ? LOCTEXT("Point", "And one point for your tree.")
		: View.bCanAfford ? LOCTEXT("Gives", "Each of these grows, and you get a point for your tree.")
		: FText::Format(LOCTEXT("Short", "You still lack {0} blood."), FText::AsNumber(View.Price - View.Blood));
	Painter.Text(Promise.ToString(), Middle, Detail.Y + 98.f, ERPGPixelFont::Text, View.bCanAfford || View.bHighest ? RPGArtColor::Cream : RPGArtColor::Red, ERPGTextAlign::Center);
}

void SRPGWatchfireScreen::DrawDetail(FRPGArtPainter& Painter, const FRPGFireView& View) const
{
	using namespace RPGWatchfirePrivate;
	const float Middle = static_cast<float>(Detail.CenterX());
	const auto Say = [&](const FText& Words, float Y, const FLinearColor& Color)
	{
		return Y + Painter.Paragraph(Words.ToString(), Middle, Y, Detail.W - 90, Color, ERPGPixelFont::Text, ERPGTextAlign::Center);
	};
	switch (static_cast<ERow>(GetSelected()))
	{
	case ERow::Level:
		DrawLevel(Painter, View);
		return;
	case ERow::Tree:
		Say(GetPoints() > 0 ? LOCTEXT("TreeText", "Something in you wants to grow. Choose what.") : LOCTEXT("NoPoints", "No points to spend. Each level gives one."),
			Detail.Y + 50.f, GetPoints() > 0 ? RPGArtColor::Cream : RPGArtColor::Muted);
		return;
	case ERow::Art:
	{
		const FRPGArtView Art = GetArt();
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
		const FRPGArtRow* Whole = Data ? Data->FindArtRow(Art.ArtId) : nullptr;
		const FRPGArtRow* Way = Data ? Data->FindArtRow(Art.Path) : nullptr;
		if (!Whole)
		{
			Say(LOCTEXT("NoArt", "Your class has no art yet."), Detail.Y + 50.f, RPGArtColor::Muted);
			return;
		}
		Painter.Text(Way ? Way->DisplayName : Whole->DisplayName, Middle, Detail.Y + 16.f, ERPGPixelFont::Title, RPGArtColor::Title, ERPGTextAlign::Center);
		const float Next = Say(FText::FromString(Way ? Way->Text : Whole->Text), Detail.Y + 44.f, RPGArtColor::Cream);
		Say(!Art.bPathsOpen ? LOCTEXT("PathsShut", "Its three paths open with your first boss.") : Way ? LOCTEXT("PathsAgain", "You may take another path here.")
			: LOCTEXT("PathsWait", "Three paths lie open. Choose one."), Next + 7.f, Art.bPathsOpen ? RPGArtColor::Gold : RPGArtColor::Muted);
		return;
	}
	case ERow::Rest:
	{
		// Every sip is a drop, and those that were drunk are only a shadow.
		const IRPGFlaskSource* Flasks = FindOn<IRPGFlaskSource>(GetPawn());
		const FRPGFlaskView Flask = Flasks ? Flasks->GetFlask(true) : FRPGFlaskView();
		constexpr float Step = 19.f;
		const int32 Most = FMath::Min(Flask.MostSips, MaxPips);
		for (int32 Index = 0; Index < Most; ++Index)
		{
			Painter.Forged(TEXT("blood_drop"), Middle - Most * Step * 0.5f + Index * Step + 1.5f, Detail.Y + 18.f,
				Index < Flask.Sips ? FLinearColor::White : FLinearColor(0.10f, 0.08f, 0.11f, 0.9f));
		}
		if (CanDo(ERow::Rest))
		{
			const float Next = Say(LOCTEXT("RestText", "Your wounds close and both flasks are filled."), Detail.Y + 50.f, RPGArtColor::Cream);
			Say(LOCTEXT("RestPrice", "Everything you killed gets up again."), Next + 5.f, RPGArtColor::Red);
		}
		else
		{
			Say(LOCTEXT("Rested", "You are rested, and both flasks are full."), Detail.Y + 50.f, RPGArtColor::Muted);
		}
		return;
	}
	case ERow::Travel:
		Say(CanDo(ERow::Travel) ? LOCTEXT("TravelText", "Walk through the flames to another fire that you have lit.") : LOCTEXT("NoTravel", "You cannot travel now."),
			Detail.Y + 50.f, CanDo(ERow::Travel) ? RPGArtColor::Cream : RPGArtColor::Muted);
		return;
	default:
		if (View.BloodAtGrave > 0)
		{
			Painter.CarvedCentered(TEXT("mark_grave"), Middle, Detail.Y + 30.f, 1.2f);
			Say(FText::Format(LOCTEXT("Grave", "{0} blood still lies at your grave. Die again, and it is gone."), View.BloodAtGrave), Detail.Y + 56.f, BloodColor);
		}
		return;
	}
}

int32 SRPGWatchfireScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGWatchfirePrivate;
	RPGLetters::FKeepScale KeepScale;
	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const float Time = GetAge();
	RPGAltar::Back(Painter, 0.62f * FMath::Min(1.f, Time * 4.f));
	DrawEmbers(Painter, 26);
	if (IsCovered())
	{
		return Painter.GetLayer();
	}

	const FRPGFireView View = GetView();
	const double Now = FSlateApplication::Get().GetCurrentTime();
	const float Flash = FMath::Clamp(1.f - static_cast<float>((Now - BoughtTime) / FlashSeconds), 0.f, 1.f);
	RPGAltar::FView Frame;
	Frame.Age = Time;
	Frame.Title = FireName;
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	Painter.SetOpacity(RPGAltar::GetOpening(Time));

	// The fire in the middle, and its light on everything.
	const float Breath = 0.85f + 0.15f * FMath::Sin(Time * 9.f);
	constexpr float FireX = 480.f;
	constexpr float FireY = 82.f;
	Painter.Light(FireX, FireY, 300.f, FLinearColor(FColor(255, 100, 24)), (0.12f + 0.2f * Flash) * Breath);
	Painter.Light(FireX, FireY, 90.f, FLinearColor(FColor(255, 140, 50)), (0.3f + 0.4f * Flash) * Breath);
	Painter.ForgedLoop(TEXT("flame"), FireX - 22.f * 1.25f, FireY - 30.f, Time, 9.f, FLinearColor::White, FRPGForgedCut(), 8, 1.25f);
	Painter.Forged(TEXT("brazier"), FireX - 22.f * 1.25f, FireY - 30.f, FLinearColor::White, FRPGForgedCut(), 1.25f);

	for (int32 Row = 0; Row < RowCount; ++Row)
	{
		DrawDoor(Painter, static_cast<ERow>(Row), View);
	}
	RPGAltar::Shade(Painter, Detail.X - 14.f, Detail.Y - 10.f, Detail.W + 28.f, Detail.H + 26.f);
	RPGAltar::Page(Painter, static_cast<float>(Detail.X), static_cast<float>(Detail.Y), static_cast<float>(Detail.W), static_cast<float>(Detail.H));
	DrawDetail(Painter, View);

	// What is carried, and the way out.
	const int32 Leave = static_cast<int32>(ERow::Leave);
	Painter.Forged(TEXT("blood_drop"), Detail.X + 22.f, LeaveButton.Y + 2.f);
	Painter.Text(ToNumber(View.Blood), Detail.X + 44.f, LeaveButton.Y + 8.f, ERPGPixelFont::Name, BloodColor);
	const float Refused = FMath::Clamp(1.f - static_cast<float>(Now - RefusedTime) / 1.6f, 0.f, 1.f);
	if (Refused > 0.f)
	{
		Painter.Text(LOCTEXT("Refused", "Not now").ToString(), static_cast<float>(Detail.CenterX()), LeaveButton.Y + 8.f, ERPGPixelFont::Name, RPGArtColor::Red.CopyWithNewOpacity(FMath::Min(1.f, Refused * 2.f)), ERPGTextAlign::Center);
	}
	RPGAltar::Button(Painter, LeaveButton, LOCTEXT("LeaveRow", "Leave").ToString(), IsHeld(Leave) ? ERPGButtonState::Pressed : GetSelected() == Leave ? ERPGButtonState::Hover : ERPGButtonState::Normal);
	Painter.SetOpacity(1.f);
	RPGAltar::Frame(Painter, Frame);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
