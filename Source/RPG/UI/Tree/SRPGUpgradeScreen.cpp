#include "UI/Tree/SRPGUpgradeScreen.h"

#include "Algo/Reverse.h"

#include "Components/ActorComponent.h"
#include "Core/RPGClasses.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGInterfaces.h"
#include "Core/RPGKeys.h"
#include "Core/RPGStatsComponent.h"
#include "Crafting/RPGStatText.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "Input/Events.h"
#include "InputCoreTypes.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "RPG.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Shell/RPGShellComponent.h"
#include "UI/Tree/RPGTreeArt.h"

#define LOCTEXT_NAMESPACE "RPGUpgradeScreen"

/** Everything here is in units of the field, see RPGAltar.h. Tools/UI/mock_altar.py has the same numbers. */
namespace RPGUpgradeScreenPrivate
{
	/** Where the carved field lies, and how large it is: FIELD in Tools/UI/altar_tree.py. */
	const FVector2f TreeCorner(24.f, 50.f);
	const FVector2f TreeSize(680.f, 464.f);
	/** The heart of the tree, in the carved field. */
	const FVector2f Heart(340.f, 262.f);
	/** Half the width of the strip that is cut out of the picture with the blood. */
	constexpr float SapHalf = 11.f;
	constexpr float GrowSeconds = 0.6f;
	constexpr int32 MaxGoals = 3;
	constexpr int32 GoalHeight = 17;

	constexpr FRPGArtRect Slip = { 712, 58, 218, 250 };
	constexpr FRPGArtRect GrowButton = { 762, 265, 118, 28 };
	constexpr FRPGArtRect Page = { 712, 316, 218, 188 };
	constexpr FRPGArtRect CutButton = { 762, 474, 118, 22 };

	/** Life, Damage, Class, Speed: the numbers of FNode::Branch. */
	const FName BranchIds[] = { TEXT("Life"), TEXT("Damage"), TEXT("Class"), TEXT("Speed") };
	/** Where the picture and the name of each bough stand. */
	const FVector2f BranchPlaces[] = { FVector2f(500.f, 440.f), FVector2f(622.f, 384.f), FVector2f(150.f, 112.f), FVector2f(106.f, 384.f) };

	int32 FindBranch(FName Branch)
	{
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(BranchIds); ++Index)
		{
			if (BranchIds[Index] == Branch)
			{
				return Index;
			}
		}
		return 0;
	}

	FName GetBoughSign(int32 Branch)
	{
		static const FName Names[] = { TEXT("bough_Life"), TEXT("bough_Damage"), TEXT("bough_Class"), TEXT("bough_Speed") };
		return Names[FMath::Clamp(Branch, 0, 3)];
	}

	/** The id of a node without that of its class. */
	FString GetLocalId(FName Id)
	{
		FString Class;
		FString Local;
		return Id.ToString().Split(TEXT("_"), &Class, &Local) ? Local : Id.ToString();
	}

	bool ReadPoint(const TArray<TSharedPtr<FJsonValue>>& Numbers, int32 First, FVector2f& Out)
	{
		if (!Numbers.IsValidIndex(First + 1))
		{
			return false;
		}
		Out = TreeCorner + FVector2f(static_cast<float>(Numbers[First]->AsNumber()), static_cast<float>(Numbers[First + 1]->AsNumber()));
		return true;
	}

	/** Spaces between the steps of a line of points. */
	float GetLength(TConstArrayView<FVector2f> Line)
	{
		float Length = 0.f;
		for (int32 Index = 1; Index < Line.Num(); ++Index)
		{
			Length += FVector2f::Distance(Line[Index - 1], Line[Index]);
		}
		return Length;
	}
}

void SRPGUpgradeScreen::Construct(const FArguments& InArgs)
{
	World = InArgs._World;
	OnBack = InArgs._OnBack;
	OnAskReset = InArgs._OnAskReset;
	SourceComponent = RPGTreeArt::FindClassSource(World.Get());
	ReadTree();
	SetupMenu(TArray<FRPGMenuEntry>(), 0, { TEXT("altar_tree.jpg"), TEXT("altar_sap.png"), TEXT("class_emblems.png") });
}

void SRPGUpgradeScreen::ReadTree()
{
	const IRPGClassSource* Source = GetSource();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	const FName ClassId = Source ? Source->GetClassId() : NAME_None;
	const FRPGClassRow* Class = Data ? Data->FindClass(ClassId) : nullptr;
	if (!Class)
	{
		return;
	}
	ClassName = Class->DisplayName;
	ClassColor = Class->Color;
	ClassIndex = Data->GetClassIds().Find(ClassId);
	if (const IRPGArtSource* Art = GetArt())
	{
		PathIds = Art->GetPaths();
	}

	TArray<const FRPGUpgradeRow*> Rows;
	TMap<FName, int32> Places;
	TMap<FString, int32> Locals;
	for (const FName Id : Data->GetUpgradeIds())
	{
		const FRPGUpgradeRow* Row = Data->FindUpgrade(Id);
		if (!Row || Row->ClassId != ClassId)
		{
			continue;
		}
		FNode Node;
		Node.Id = Id;
		Node.Name = Row->DisplayName;
		Node.Text = Row->Text;
		Node.Kind = Row->Kind;
		Node.Branch = RPGUpgradeScreenPrivate::FindBranch(Row->Branch);
		// Until its carved place is known: on a plain cross.
		Node.Place = RPGUpgradeScreenPrivate::TreeCorner + RPGUpgradeScreenPrivate::Heart + FVector2f(Row->X * 42.f, Row->Y * 28.f);
		for (const TPair<ERPGStat, float>& Stat : Row->Stats)
		{
			Node.Stats.Emplace(Stat.Key, Stat.Value);
		}
		// The small nodes of a branch carry its name.
		if (Node.Kind == ERPGUpgradeKind::Small && BranchNames[Node.Branch].IsEmpty())
		{
			// One that feeds the art of the class is called like the art, because each of its nodes has a name of its own.
			const FRPGArtRow* Art = Row->Art.IsEmpty() ? nullptr : Data->FindArt(ClassId, ERPGArtKind::Art);
			BranchNames[Node.Branch] = Art ? Art->DisplayName : Node.Name;
		}
		if (Node.Kind == ERPGUpgradeKind::Start)
		{
			Chosen = Nodes.Num();
		}
		Places.Add(Id, Nodes.Num());
		Locals.Add(RPGUpgradeScreenPrivate::GetLocalId(Id), Nodes.Num());
		Rows.Add(Row);
		Nodes.Add(MoveTemp(Node));
	}
	// The links of the row first, in their order, then the ones that only the other side names.
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		for (const FName Id : Rows[Index]->Links)
		{
			if (const int32* Other = Places.Find(Id))
			{
				Nodes[Index].Links.AddUnique(*Other);
			}
		}
	}
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		for (const FName Id : Rows[Index]->Links)
		{
			if (const int32* Other = Places.Find(Id))
			{
				Nodes[*Other].Links.AddUnique(Index);
			}
		}
	}
	if (Chosen == INDEX_NONE && Nodes.Num() > 0)
	{
		Chosen = 0;
	}
	ReadPlaces(Locals);
}

void SRPGUpgradeScreen::ReadPlaces(const TMap<FString, int32>& Ids)
{
	using namespace RPGUpgradeScreenPrivate;
	using FValues = TArray<TSharedPtr<FJsonValue>>;

	FString Text;
	TSharedPtr<FJsonObject> Root;
	const FString Path = FPaths::ProjectContentDir() / TEXT("UI/altar_tree.json");
	if (!FFileHelper::LoadFileToString(Text, *Path) || !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		UE_LOG(LogRPG, Warning, TEXT("%s is missing or damaged. Run Tools/UI/make_altar.py."), *Path);
		return;
	}
	const TSharedPtr<FJsonObject>* Carved = nullptr;
	if (Root->TryGetObjectField(TEXT("Places"), Carved))
	{
		for (const TPair<FString, int32>& Id : Ids)
		{
			const FValues* Numbers = nullptr;
			if ((*Carved)->TryGetArrayField(Id.Key, Numbers))
			{
				ReadPoint(*Numbers, 0, Nodes[Id.Value].Place);
			}
		}
	}
	const FValues* Links = nullptr;
	if (Root->TryGetArrayField(TEXT("Links"), Links))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Links)
		{
			const TSharedPtr<FJsonObject>* Link = nullptr;
			const FValues* Numbers = nullptr;
			if (!Value.IsValid() || !Value->TryGetObject(Link) || !(*Link)->TryGetArrayField(TEXT("Line"), Numbers))
			{
				continue;
			}
			const int32* From = Ids.Find((*Link)->GetStringField(TEXT("From")));
			const int32* To = Ids.Find((*Link)->GetStringField(TEXT("To")));
			// Some boughs belong to other classes.
			if (!From || !To || !Nodes[*From].Links.Contains(*To))
			{
				continue;
			}
			FBough& Bough = Boughs.AddDefaulted_GetRef();
			Bough.From = *From;
			Bough.To = *To;
			FVector2f Point;
			for (int32 Index = 0; ReadPoint(*Numbers, Index, Point); Index += 2)
			{
				Bough.Line.Add(Point);
			}
		}
	}
	const FValues* Tips = nullptr;
	if (Root->TryGetArrayField(TEXT("Paths"), Tips))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Tips)
		{
			const FValues* Numbers = nullptr;
			FVector2f Point;
			if (Value.IsValid() && Value->TryGetArray(Numbers) && ReadPoint(*Numbers, 0, Point))
			{
				PathPlaces.Add(Point);
			}
		}
	}
}

// --- State -----------------------------------------------------------------------------------------------------------

IRPGClassSource* SRPGUpgradeScreen::GetSource() const
{
	return Cast<IRPGClassSource>(SourceComponent.Get());
}

const IRPGArtSource* SRPGUpgradeScreen::GetArt() const
{
	const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
	for (const UActorComponent* Component : Player && Player->GetPawn() ? Player->GetPawn()->GetComponents() : TSet<UActorComponent*>())
	{
		if (const IRPGArtSource* Source = Cast<IRPGArtSource>(Component))
		{
			return Source;
		}
	}
	return nullptr;
}

SRPGUpgradeScreen::FReach SRPGUpgradeScreen::GetReach() const
{
	const IRPGClassSource* Source = GetSource();
	FReach Reach;
	Reach.Points = Source ? Source->GetUpgradePoints() : 0;
	Reach.Owned.Init(false, Nodes.Num());
	Reach.Cost.Init(MAX_int32, Nodes.Num());
	Reach.From.Init(INDEX_NONE, Nodes.Num());

	TArray<int32> Queue;
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		Reach.Owned[Index] = Nodes[Index].Kind == ERPGUpgradeKind::Start || (Source && Source->OwnsUpgrade(Nodes[Index].Id));
		if (Reach.Owned[Index])
		{
			Reach.Cost[Index] = 0;
			Queue.Add(Index);
		}
	}
	for (int32 Head = 0; Head < Queue.Num(); ++Head)
	{
		const int32 Here = Queue[Head];
		for (const int32 Other : Nodes[Here].Links)
		{
			if (Reach.Cost[Other] == MAX_int32)
			{
				Reach.Cost[Other] = Reach.Cost[Here] + 1;
				Reach.From[Other] = Here;
				Queue.Add(Other);
			}
		}
	}
	return Reach;
}

TArray<int32> SRPGUpgradeScreen::GetGoals(const FReach& Reach) const
{
	TArray<int32> Goals;
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const ERPGUpgradeKind Kind = Nodes[Index].Kind;
		if (!Reach.Owned[Index] && (Kind == ERPGUpgradeKind::Notable || Kind == ERPGUpgradeKind::Keystone))
		{
			Goals.Add(Index);
		}
	}
	Goals.StableSort([&Reach](int32 A, int32 B) { return Reach.Cost[A] < Reach.Cost[B]; });
	if (Goals.Num() > RPGUpgradeScreenPrivate::MaxGoals)
	{
		Goals.SetNum(RPGUpgradeScreenPrivate::MaxGoals);
	}
	return Goals;
}

bool SRPGUpgradeScreen::CanReset(const FReach& Reach) const
{
	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		if (Reach.Owned[Index] && Nodes[Index].Kind != ERPGUpgradeKind::Start)
		{
			return OnAskReset.IsBound();
		}
	}
	return false;
}

void SRPGUpgradeScreen::SetChosen(int32 Index)
{
	if (Nodes.IsValidIndex(Index) && (Index != Chosen || ChosenPath != INDEX_NONE))
	{
		Chosen = Index;
		ChosenPath = INDEX_NONE;
		PlayCue(TEXT("Hover"));
	}
}

void SRPGUpgradeScreen::Buy(int32 Index)
{
	IRPGClassSource* Source = GetSource();
	if (Source && Nodes.IsValidIndex(Index) && Source->CanBuyUpgrade(Nodes[Index].Id) && Source->BuyUpgrade(Nodes[Index].Id))
	{
		Fresh = Index;
		FreshAge = GetAge();
		PlayCue(TEXT("BonePoint"));
	}
}

void SRPGUpgradeScreen::AskReset()
{
	if (CanReset(GetReach()))
	{
		PlayCue(TEXT("Click"));
		OnAskReset.ExecuteIfBound(FSimpleDelegate::CreateSP(this, &SRPGUpgradeScreen::ResetTree));
	}
}

void SRPGUpgradeScreen::ResetTree()
{
	if (IRPGClassSource* Source = GetSource())
	{
		Source->ResetUpgrades();
	}
}

void SRPGUpgradeScreen::Close()
{
	PlayCue(TEXT("Click"));
	// A copy, because the delegate may destroy this widget.
	const FSimpleDelegate Back = OnBack;
	Back.ExecuteIfBound();
}

// --- Layout ----------------------------------------------------------------------------------------------------------

float SRPGUpgradeScreen::GetHalf(ERPGUpgradeKind Kind)
{
	// SIZES in Tools/UI/altar_tree.py, and a little more for the hand.
	switch (Kind)
	{
	case ERPGUpgradeKind::Start: return 25.f;
	case ERPGUpgradeKind::Keystone: return 21.f;
	case ERPGUpgradeKind::Notable: return 17.f;
	default: return 13.f;
	}
}

int32 SRPGUpgradeScreen::FindNodeAt(const FVector2f& Point) const
{
	return Nodes.IndexOfByPredicate([&Point](const FNode& Node) { return FVector2f::Distance(Node.Place, Point) <= GetHalf(Node.Kind) + 1.f; });
}

int32 SRPGUpgradeScreen::FindPathAt(const FVector2f& Point) const
{
	const int32 Found = PathPlaces.IndexOfByPredicate([&Point](const FVector2f& Place) { return FVector2f::Distance(Place, Point) <= 18.f; });
	return PathIds.IsValidIndex(Found) ? Found : INDEX_NONE;
}

int32 SRPGUpgradeScreen::FindNeighbour(int32 From, const FVector2f& Direction) const
{
	if (!Nodes.IsValidIndex(From))
	{
		return INDEX_NONE;
	}
	int32 Best = INDEX_NONE;
	float BestScore = TNumericLimits<float>::Max();
	// The nearer and the straighter the better, and only within the cone.
	const auto Consider = [this, From, &Direction, &Best, &BestScore](int32 Index, float Cone)
	{
		if (Index == From)
		{
			return;
		}
		const FVector2f Way = Nodes[Index].Place - Nodes[From].Place;
		const float Length = Way.Size();
		const float Along = FVector2f::DotProduct(Way, Direction) / FMath::Max(Length, 0.01f);
		const float Score = Length * (2.5f - 1.5f * Along);
		if (Along > Cone && Score < BestScore - 0.001f)
		{
			Best = Index;
			BestScore = Score;
		}
	};
	// Along a bough if one leads that way, otherwise to the nearest node that way.
	for (const int32 Index : Nodes[From].Links)
	{
		Consider(Index, 0.35f);
	}
	if (Best == INDEX_NONE)
	{
		for (int32 Index = 0; Index < Nodes.Num(); ++Index)
		{
			Consider(Index, 0.6f);
		}
	}
	return Best;
}

FRPGArtRect SRPGUpgradeScreen::GetGoalRow(int32 Index)
{
	using namespace RPGUpgradeScreenPrivate;
	return { Page.X + 14, Page.Y + 102 + Index * GoalHeight, Page.W - 28, GoalHeight };
}

ERPGButtonState SRPGUpgradeScreen::GetState(const FRPGArtRect& Area, bool bEnabled) const
{
	return FRPGArtPainter::GetButtonState(Area, FIntPoint(FMath::FloorToInt32(Mouse.X), FMath::FloorToInt32(Mouse.Y)), bHeld, bEnabled);
}

// --- Input -----------------------------------------------------------------------------------------------------------

FReply SRPGUpgradeScreen::OnMouseMove(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	if (!bHeld && !IsCovered())
	{
		const int32 Path = FindPathAt(Mouse);
		if (Path != INDEX_NONE && Path != ChosenPath)
		{
			ChosenPath = Path;
			PlayCue(TEXT("Hover"));
		}
		else if (Path == INDEX_NONE)
		{
			SetChosen(FindNodeAt(Mouse));
		}
	}
	return FReply::Handled();
}

FReply SRPGUpgradeScreen::OnMouseButtonDown(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	// The screen covers the game, so nothing goes through. A click gives it the keyboard back.
	FReply Reply = FReply::Handled().SetUserFocus(AsShared(), EFocusCause::Mouse);
	if (MouseEvent.GetEffectingButton() == EKeys::LeftMouseButton)
	{
		Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
		DownAt = Mouse;
		bHeld = true;
		Reply.CaptureMouse(AsShared());
	}
	return Reply;
}

FReply SRPGUpgradeScreen::OnMouseButtonUp(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	using namespace RPGUpgradeScreenPrivate;
	if (MouseEvent.GetEffectingButton() != EKeys::LeftMouseButton || !bHeld)
	{
		return FReply::Handled();
	}
	bHeld = false;
	const FReply Reply = FReply::Handled().ReleaseMouseCapture();
	Mouse = RPGAltar::ToField(MyGeometry, FVector2f(MouseEvent.GetScreenSpacePosition()));
	const auto IsIn = [](const FRPGArtRect& Area, const FVector2f& Point) { return Area.Contains(FIntPoint(FMath::FloorToInt32(Point.X), FMath::FloorToInt32(Point.Y))); };
	const auto Clicked = [this, &IsIn](const FRPGArtRect& Area) { return IsIn(Area, DownAt) && IsIn(Area, Mouse); };
	const TOptional<ERPGWing> Wing = RPGAltar::FindGable(Mouse);
	if (Wing.IsSet() && Clicked(RPGAltar::GetGable(Wing.GetValue())))
	{
		// Last, because it removes this widget.
		URPGShellComponent::Turn(World.Get(), Wing.GetValue());
		return Reply;
	}
	if (Nodes.IsEmpty())
	{
		return Reply;
	}
	if (Clicked(GrowButton))
	{
		if (ChosenPath == INDEX_NONE)
		{
			Buy(Chosen);
		}
		return Reply;
	}
	if (Clicked(CutButton))
	{
		AskReset();
		return Reply;
	}
	const TArray<int32> Goals = GetGoals(GetReach());
	for (int32 Index = 0; Index < Goals.Num(); ++Index)
	{
		if (Clicked(GetGoalRow(Index)))
		{
			SetChosen(Goals[Index]);
			return Reply;
		}
	}
	const int32 Index = FindNodeAt(Mouse);
	if (Index != INDEX_NONE && Index == FindNodeAt(DownAt))
	{
		SetChosen(Index);
		Buy(Index);
	}
	return Reply;
}

FReply SRPGUpgradeScreen::OnMouseButtonDoubleClick(const FGeometry& MyGeometry, const FPointerEvent& MouseEvent)
{
	return OnMouseButtonDown(MyGeometry, MouseEvent);
}

void SRPGUpgradeScreen::OnMouseCaptureLost(const FCaptureLostEvent& CaptureLostEvent)
{
	bHeld = false;
}

void SRPGUpgradeScreen::OnMouseLeave(const FPointerEvent& MouseEvent)
{
	SRPGMenuScreen::OnMouseLeave(MouseEvent);
	Mouse = FVector2f(-1000.f, -1000.f);
}

FReply SRPGUpgradeScreen::OnKeyDown(const FGeometry& MyGeometry, const FKeyEvent& InKeyEvent)
{
	const FKey Key = InKeyEvent.GetKey();
	if (RPGKeys::Matches(ERPGAction::Upgrades, Key) && !RPGKeys::IsMenuKey(Key))
	{
		if (!InKeyEvent.IsRepeat())
		{
			Close();
		}
		return FReply::Handled();
	}
	if (Key == EKeys::R || Key == EKeys::Gamepad_FaceButton_Top)
	{
		if (!InKeyEvent.IsRepeat())
		{
			AskReset();
		}
		return FReply::Handled();
	}

	FVector2f Direction(0.f, 0.f);
	switch (GetNavigation(Key))
	{
	case ENavigation::Up: Direction.Y = -1.f; break;
	case ENavigation::Down: Direction.Y = 1.f; break;
	case ENavigation::Left: Direction.X = -1.f; break;
	case ENavigation::Right: Direction.X = 1.f; break;
	case ENavigation::Accept:
		if (!InKeyEvent.IsRepeat())
		{
			if (Nodes.IsEmpty())
			{
				Close();
			}
			else if (ChosenPath == INDEX_NONE)
			{
				Buy(Chosen);
			}
		}
		return FReply::Handled();
	default:
		return FReply::Unhandled();
	}
	SetChosen(FindNeighbour(Chosen, Direction));
	return FReply::Handled();
}

// --- Picture ---------------------------------------------------------------------------------------------------------

void SRPGUpgradeScreen::DrawSap(FRPGArtPainter& Painter, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;

	const FRPGUIPicture* const Sap = GetPicture(1);
	const float Grown = FMath::Clamp((GetAge() - FreshAge) / GrowSeconds, 0.f, 1.f);
	TArray<FVector2f> Places;
	TArray<FVector2f> Shares;
	TArray<FLinearColor> Colors;
	TArray<uint32> Order;
	for (const FBough& Bough : Boughs)
	{
		if (!Sap || Bough.Line.Num() < 2 || !Reach.Owned[Bough.From] || !Reach.Owned[Bough.To])
		{
			continue;
		}
		// Blood runs from what was there to what is new.
		TArray<FVector2f> Line = Bough.Line;
		const bool bFresh = Grown < 1.f && (Bough.From == Fresh || Bough.To == Fresh);
		if (bFresh && Bough.From == Fresh)
		{
			Algo::Reverse(Line);
		}
		float Left = bFresh ? GetLength(Line) * Grown : TNumericLimits<float>::Max();
		const uint32 First = Places.Num();
		for (int32 Index = 0; Index < Line.Num() && Left > 0.f; ++Index)
		{
			const FVector2f Way = (Line[FMath::Min(Index + 1, Line.Num() - 1)] - Line[FMath::Max(Index - 1, 0)]).GetSafeNormal();
			const FVector2f Across = FVector2f(-Way.Y, Way.X) * SapHalf;
			for (const FVector2f& Point : { Line[Index] - Across, Line[Index] + Across })
			{
				Places.Add(Point);
				Shares.Add((Point - TreeCorner) / TreeSize);
				Colors.Add(FLinearColor::White);
			}
			if (Index > 0)
			{
				const uint32 Here = First + Index * 2;
				Order.Append({ Here - 2, Here - 1, Here + 1, Here - 2, Here + 1, Here });
				Left -= FVector2f::Distance(Line[Index - 1], Line[Index]);
			}
		}
	}
	if (Sap && Order.Num() > 0)
	{
		Painter.Mesh(*Sap, Places, Shares, Colors, MoveTemp(Order));
	}

	// The cheapest way to the chosen node glows.
	if (ChosenPath != INDEX_NONE)
	{
		return;
	}
	const float Beat = 0.5f + 0.5f * FMath::Sin(GetAge() * 3.f);
	for (int32 Index = Chosen; Nodes.IsValidIndex(Index) && !Reach.Owned[Index] && Nodes.IsValidIndex(Reach.From[Index]); Index = Reach.From[Index])
	{
		const int32 Before = Reach.From[Index];
		const FBough* Bough = Boughs.FindByPredicate([Index, Before](const FBough& One) { return (One.From == Index && One.To == Before) || (One.To == Index && One.From == Before); });
		for (int32 Step = 0; Bough && Step < Bough->Line.Num(); Step += 2)
		{
			Painter.Light(Bough->Line[Step].X, Bough->Line[Step].Y, 9.f, RPGArtColor::Gold, 0.28f + 0.12f * Beat);
		}
	}
}

void SRPGUpgradeScreen::DrawNodes(FRPGArtPainter& Painter, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;
	static const TCHAR* const Kinds[] = { TEXT("Start"), TEXT("Small"), TEXT("Notable"), TEXT("Keystone") };
	const float Pulse = 0.5f + 0.5f * FMath::Sin(GetAge() * 4.f);
	static const FName StatIcon(TEXT("stat"));

	for (int32 Index = 0; Index < Nodes.Num(); ++Index)
	{
		const FNode& Node = Nodes[Index];
		const bool bOwned = Reach.Owned[Index];
		const bool bNext = !bOwned && Reach.Cost[Index] == 1;
		const bool bStart = Node.Kind == ERPGUpgradeKind::Start;
		const TCHAR* const Kind = bStart ? Kinds[0] : Node.Kind == ERPGUpgradeKind::Keystone ? Kinds[3] : Node.Kind == ERPGUpgradeKind::Notable ? Kinds[2] : Kinds[1];
		if (bOwned)
		{
			Painter.Light(Node.Place.X, Node.Place.Y, 25.f, FLinearColor(FColor(255, 30, 24)), 0.2f);
		}
		else if (bNext && Reach.Points > 0)
		{
			// What can be grown right now breathes.
			Painter.Light(Node.Place.X, Node.Place.Y, 27.f, FLinearColor(FColor(255, 170, 60)), 0.16f + 0.24f * Pulse);
		}
		// What is new comes closer once.
		const float Since = (GetAge() - FreshAge) / GrowSeconds;
		const float Jump = Index == Fresh && Since < 1.f ? 0.25f * FMath::Sin(FMath::Clamp(Since, 0.f, 1.f) * UE_PI) : 0.f;
		const float Scale = 1.f + Jump + (Index == Chosen && ChosenPath == INDEX_NONE ? 0.08f : 0.f);
		Painter.CarvedCentered(FName(*FString::Printf(TEXT("node_%s_%s"), Kind, bOwned ? TEXT("own") : bNext ? TEXT("near") : TEXT("far"))), Node.Place.X, Node.Place.Y, Scale);

		const FLinearColor Tint = bOwned ? FLinearColor(FColor(255, 236, 214)) : bNext ? FLinearColor(FColor(255, 214, 130)) : FLinearColor(FColor(150, 138, 134));
		const TPair<ERPGStat, float>* Stat = Node.Stats.FindByPredicate([](const TPair<ERPGStat, float>& One) { return One.Value > 0.f; });
		const FRPGUIPicture* const Emblems = GetPicture(2);
		if (bStart && Emblems && Emblems->IsReady() && ClassIndex != INDEX_NONE)
		{
			const float Count = static_cast<float>(FMath::Max(1, Emblems->GetSize().X / FMath::Max(1, Emblems->GetSize().Y)));
			Painter.Sheet(*Emblems, Node.Place.X - 21.f, Node.Place.Y - 21.f, 42.f, 42.f, FLinearColor::White,
				FBox2f(FVector2f(ClassIndex / Count, 0.f), FVector2f((ClassIndex + 1) / Count, 1.f)));
		}
		else if (Node.Kind == ERPGUpgradeKind::Small && Stat)
		{
			Painter.CarvedCentered(FName(StatIcon, static_cast<int32>(Stat->Key) + 1), Node.Place.X, Node.Place.Y, 1.08f * Scale, Tint);
		}
		else if (!bStart)
		{
			const float Size = Node.Kind == ERPGUpgradeKind::Keystone ? 34.f : Node.Kind == ERPGUpgradeKind::Notable ? 25.f : 16.f;
			Painter.CarvedCentered(GetBoughSign(Node.Branch), Node.Place.X, Node.Place.Y, Size / 64.f * Scale, bOwned || bNext ? FLinearColor::White : FLinearColor(0.24f, 0.21f, 0.23f));
		}
	}
	if (Nodes.IsValidIndex(Chosen) && ChosenPath == INDEX_NONE)
	{
		RPGAltar::Claws(Painter, Nodes[Chosen].Place.X, Nodes[Chosen].Place.Y, GetHalf(Nodes[Chosen].Kind) + 3.f, RPGAltar::EClaws::Chosen);
	}
}

void SRPGUpgradeScreen::DrawPaths(FRPGArtPainter& Painter) const
{
	const IRPGArtSource* Source = GetArt();
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
	if (!Source || !Data)
	{
		return;
	}
	const FRPGArtView Art = Source->GetArt();
	for (int32 Index = 0; Index < FMath::Min(PathPlaces.Num(), PathIds.Num()); ++Index)
	{
		const FVector2f& At = PathPlaces[Index];
		const bool bOwn = !Art.Path.IsNone() && Art.Path == PathIds[Index];
		const bool bOpen = Art.bPathsOpen && !bOwn;
		const FRPGArtRow* Row = Data->FindArtRow(PathIds[Index]);
		if (Row && (bOwn || bOpen))
		{
			Painter.Light(At.X, At.Y, 27.f, Row->Color.GetClamped(), bOwn ? 0.4f : 0.2f);
		}
		Painter.CarvedCentered(bOwn ? TEXT("node_Keystone_own") : bOpen ? TEXT("node_Keystone_near") : TEXT("node_Keystone_far"), At.X, At.Y, 0.86f);
		Painter.CarvedCentered(TEXT("bough_Class"), At.X, At.Y, 24.f / 64.f, bOwn || bOpen ? FLinearColor::White : FLinearColor(0.24f, 0.21f, 0.23f));
		if (Index == ChosenPath)
		{
			RPGAltar::Claws(Painter, At.X, At.Y, 20.f, RPGAltar::EClaws::Chosen);
		}
	}
}

void SRPGUpgradeScreen::DrawNames(FRPGArtPainter& Painter, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;
	for (int32 Branch = 0; Branch < UE_ARRAY_COUNT(BranchNames); ++Branch)
	{
		int32 Spent = 0;
		for (int32 Index = 0; Index < Nodes.Num(); ++Index)
		{
			Spent += Reach.Owned[Index] && Nodes[Index].Branch == Branch && Nodes[Index].Kind != ERPGUpgradeKind::Start ? 1 : 0;
		}
		const FVector2f At = BranchPlaces[Branch];
		RPGAltar::Soot(Painter, At.X, At.Y + 34.f, 130.f, 0.7f);
		Painter.CarvedCentered(GetBoughSign(Branch), At.X, At.Y - 10.f, 52.f / 64.f, FLinearColor(0.68f, 0.64f, 0.72f));
		Painter.Text(BranchNames[Branch], At.X, At.Y + 20.f, ERPGPixelFont::Title, RPGArtColor::Title, ERPGTextAlign::Center);
		Painter.Text(FText::Format(LOCTEXT("Spent", "{0} grown"), Spent).ToString(), At.X, At.Y + 42.f, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
	}
}

void SRPGUpgradeScreen::DrawSlip(FRPGArtPainter& Painter, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;

	const float Middle = static_cast<float>(Slip.CenterX());
	const float Left = Slip.X + 24.f;
	const int32 Wide = Slip.W - 48;
	RPGAltar::Slip(Painter, Slip.X, Slip.Y, Slip.W, Slip.H);
	float Y = Slip.Y + 72.f;
	const auto WriteName = [&](const FString& Name)
	{
		// Two lines at most, in letters that fit.
		const ERPGPixelFont Font = FRPGArtPainter::MeasureText(Name, ERPGPixelFont::Title) > 2 * Wide - 30 ? ERPGPixelFont::Name : ERPGPixelFont::Title;
		for (const FString& Line : FRPGArtPainter::WrapText(Name, Wide, Font))
		{
			Painter.Ink(Line, Middle, Y, Font, RPGInk::Black, ERPGTextAlign::Center);
			Y += Font == ERPGPixelFont::Title ? 23.f : 17.f;
		}
	};

	if (ChosenPath != INDEX_NONE)
	{
		const URPGDataSubsystem* Data = URPGDataSubsystem::Get(World.Get());
		const FRPGArtRow* Row = Data && PathIds.IsValidIndex(ChosenPath) ? Data->FindArtRow(PathIds[ChosenPath]) : nullptr;
		const IRPGArtSource* Source = GetArt();
		if (Row && Source)
		{
			const FRPGArtView Art = Source->GetArt();
			const bool bOwn = Art.Path == Row->Id;
			Painter.CarvedCentered(bOwn ? TEXT("node_Keystone_own") : TEXT("node_Keystone_near"), Middle, Slip.Y + 42.f, 1.1f);
			Painter.CarvedCentered(TEXT("bough_Class"), Middle, Slip.Y + 42.f, 36.f / 64.f);
			WriteName(Row->DisplayName);
			Painter.Ink(LOCTEXT("PathKind", "A path of your art").ToString(), Middle, Y, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Center);
			RPGAltar::InkLine(Painter, Slip.X + 30.f, Y + 15.f, Slip.W - 60.f);
			Y = Painter.InkParagraph(Row->Text, Middle, Y + 22.f, Wide, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);
			const FText Status = bOwn ? LOCTEXT("PathOwn", "You walk it.") : Art.bPathsOpen ? LOCTEXT("PathFire", "Choose it at a watchfire.") : LOCTEXT("PathShut", "The first boss holds the key.");
			Painter.Ink(Status.ToString(), Middle, Slip.Bottom() - 32.f, ERPGPixelFont::Bold, bOwn ? RPGInk::Good : Art.bPathsOpen ? RPGInk::Gold : RPGInk::Pale, ERPGTextAlign::Center);
		}
		return;
	}
	if (!Nodes.IsValidIndex(Chosen))
	{
		Painter.InkParagraph(LOCTEXT("NoClass", "Start a new game and choose your class.").ToString(), Middle, Slip.Y + 100.f, Wide, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);
		return;
	}

	const FNode& Node = Nodes[Chosen];
	const bool bStart = Node.Kind == ERPGUpgradeKind::Start;
	const bool bOwned = Reach.Owned[Chosen];
	const TCHAR* const State = bOwned ? TEXT("own") : Reach.Cost[Chosen] == 1 ? TEXT("near") : TEXT("far");
	const TCHAR* const Kind = Node.Kind == ERPGUpgradeKind::Keystone || bStart ? TEXT("Keystone") : Node.Kind == ERPGUpgradeKind::Notable ? TEXT("Notable") : TEXT("Small");
	Painter.CarvedCentered(FName(*FString::Printf(TEXT("node_%s_%s"), Kind, State)), Middle, Slip.Y + 42.f, Node.Kind == ERPGUpgradeKind::Small ? 1.7f : 1.25f);
	Painter.CarvedCentered(GetBoughSign(bStart ? 2 : Node.Branch), Middle, Slip.Y + 42.f, (Node.Kind == ERPGUpgradeKind::Small ? 26.f : 34.f) / 64.f);
	WriteName(Node.Name);
	const FText Words = bStart ? LOCTEXT("KindStart", "Where the tree begins") : Node.Kind == ERPGUpgradeKind::Small ? LOCTEXT("KindSmall", "A small node of {0}")
		: Node.Kind == ERPGUpgradeKind::Notable ? LOCTEXT("KindNotable", "A great node of {0}") : LOCTEXT("KindKeystone", "The last node of {0}");
	Painter.Ink(FText::Format(Words, FText::FromString(BranchNames[Node.Branch])).ToString(), Middle, Y, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Center);
	RPGAltar::InkLine(Painter, Slip.X + 30.f, Y + 15.f, Slip.W - 60.f);
	Y += 23.f;

	const APlayerController* Player = World.IsValid() ? World->GetFirstPlayerController() : nullptr;
	const URPGStatsComponent* Stats = Player ? URPGStatsComponent::Find(Player->GetPawn()) : nullptr;
	for (const TPair<ERPGStat, float>& Stat : Node.Stats)
	{
		// What it is now, and what it would be, in one row.
		const bool bPercent = RPGTreeArt::IsPercent(Stat.Key);
		const FLinearColor Judged = Stat.Value > 0.f ? RPGInk::Good : RPGInk::Bad;
		Painter.Ink(RPGClasses::NameResource(RPGTreeArt::GetStatName(Stat.Key), Stats ? Stats->GetResource() : ERPGResource::Mana), Left, Y, ERPGPixelFont::Text, RPGInk::Black);
		Painter.Ink(RPGStatText::FormatValue(Stat.Value, bPercent, true), static_cast<float>(Slip.Right()) - 24.f, Y, ERPGPixelFont::Bold, Judged, ERPGTextAlign::Right);
		Y += 14.f;
		if (Stats)
		{
			const float Now = Stats->GetStat(Stat.Key);
			const FText Line = bOwned ? FText::Format(LOCTEXT("Now", "now {0}"), FText::FromString(RPGStatText::FormatValue(Now, bPercent, false)))
				: FText::Format(LOCTEXT("Becomes", "{0} becomes {1}"), FText::FromString(RPGStatText::FormatValue(Now, bPercent, false)), FText::FromString(RPGStatText::FormatValue(Now + Stat.Value, bPercent, false)));
			Painter.Ink(Line.ToString(), static_cast<float>(Slip.Right()) - 24.f, Y, ERPGPixelFont::Text, RPGInk::Pale, ERPGTextAlign::Right);
			Y += 15.f;
		}
	}
	const FString Told = bStart ? LOCTEXT("StartText", "Grow a node next to one that is yours. The tree makes you stronger, your weapons stay your skills.").ToString() : Node.Text;
	Painter.InkParagraph(Told, Middle, Y, Wide, ERPGPixelFont::Text, RPGInk::Black, ERPGTextAlign::Center);

	if (bStart)
	{
		return;
	}
	const bool bCan = !bOwned && Reach.Cost[Chosen] == 1 && Reach.Points > 0;
	if (bCan)
	{
		RPGAltar::Button(Painter, GrowButton, LOCTEXT("Grow", "Grow it").ToString(), GetState(GrowButton, true));
		return;
	}
	const FText Status = bOwned ? LOCTEXT("Owned", "It is yours.") : Reach.Cost[Chosen] > 1 ? FText::Format(LOCTEXT("Far", "{0} points to get here"), Reach.Cost[Chosen]) : LOCTEXT("NoPoints", "No points left");
	Painter.Ink(Status.ToString(), Middle, Slip.Bottom() - 34.f, ERPGPixelFont::Name, bOwned ? RPGInk::Good : RPGInk::Pale, ERPGTextAlign::Center);
}

void SRPGUpgradeScreen::DrawPage(FRPGArtPainter& Painter, const FReach& Reach) const
{
	using namespace RPGUpgradeScreenPrivate;
	RPGAltar::Page(Painter, Page.X, Page.Y, Page.W, Page.H);
	const FString Points = FString::FromInt(Reach.Points);
	const float Left = Page.X + 20.f;
	Painter.Text(Points, Left, Page.Y + 15.f, ERPGPixelFont::Title, Reach.Points > 0 ? RPGArtColor::Gold : RPGArtColor::Muted);
	Painter.Text(FText::Format(LOCTEXT("Points", "{0}|plural(one=point,other=points) to spend"), Reach.Points).ToString(),
		Left + FRPGArtPainter::MeasureText(Points, ERPGPixelFont::Title) + 8.f, Page.Y + 21.f, ERPGPixelFont::Bold, Reach.Points > 0 ? RPGArtColor::Cream : RPGArtColor::Muted);
	Painter.Paragraph(LOCTEXT("Earn", "One for each level, and one for each new boss.").ToString(), Left, Page.Y + 40.f, Page.W - 40, RPGArtColor::Muted);
	RPGAltar::Divide(Painter, static_cast<float>(Page.CenterX()), Page.Y + 78.f, 150.f);

	const TArray<int32> Goals = GetGoals(Reach);
	if (Goals.Num() > 0)
	{
		Painter.Text(LOCTEXT("Goals", "The nearest great nodes").ToString(), Left, Page.Y + 89.f, ERPGPixelFont::Text, RPGArtColor::Muted);
	}
	for (int32 Index = 0; Index < Goals.Num(); ++Index)
	{
		const FRPGArtRect Row = GetGoalRow(Index);
		const bool bHovered = GetState(Row, true) != ERPGButtonState::Normal;
		Painter.Text(Nodes[Goals[Index]].Name, Left, Row.Y + 4.f, ERPGPixelFont::Bold, bHovered ? RPGArtColor::Gold : RPGArtColor::Cream);
		Painter.Text(FText::Format(LOCTEXT("Cost", "{0} {0}|plural(one=point,other=points)"), Reach.Cost[Goals[Index]]).ToString(),
			static_cast<float>(Page.Right()) - 20.f, Row.Y + 4.f, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Right);
	}
	RPGAltar::Button(Painter, CutButton, LOCTEXT("Reset", "Cut it back").ToString(), GetState(CutButton, CanReset(Reach)));
}

int32 SRPGUpgradeScreen::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGUpgradeScreenPrivate;

	RPGLetters::FKeepScale KeepScale;
	RPGAltar::FView View;
	View.Wing = ERPGWing::Tree;
	View.Age = RPGAltar::Touch();
	View.bPad = URPGShellComponent::UsesPad(World.Get());
	const TOptional<ERPGWing> Gable = RPGAltar::FindGable(Mouse);
	View.Hovered = Gable.IsSet() ? static_cast<int32>(Gable.GetValue()) : INDEX_NONE;
	if (View.bPad)
	{
		View.Hints = { { TEXT("PadA"), TEXT("Grow") }, { TEXT("PadY"), TEXT("Cut it back") }, { TEXT("PadB"), TEXT("Close") } };
	}
	else
	{
		View.Hints = { { TEXT("LMB"), TEXT("Grow") }, { TEXT("R"), TEXT("Cut it back") }, { RPGKeys::GetCapLabel(ERPGAction::Upgrades), TEXT("Close") } };
	}

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const float Open = RPGAltar::GetOpening(View.Age);
	RPGAltar::Back(Painter, Open);
	Painter.Center(RPGAltar::Width, RPGAltar::Height);
	Painter.SetOpacity(Open);
	RPGAltar::Boards(Painter, 0.f, 0.f, RPGAltar::Width, RPGAltar::Height);

	const FReach Reach = GetReach();
	if (Nodes.Num() > 0)
	{
		if (const FRPGUIPicture* Carved = GetPicture(0))
		{
			Painter.Sheet(*Carved, TreeCorner.X, TreeCorner.Y, TreeSize.X, TreeSize.Y);
		}
		const FVector2f Middle = TreeCorner + Heart;
		Painter.Light(Middle.X, Middle.Y, 130.f, FLinearColor(FColor(255, 40, 30)), 0.10f + 0.04f * FMath::Sin(GetAge() * 2.2f));
		RPGAltar::Shade(Painter, 690.f, 40.f, 34.f, 490.f, 0.7f);
		DrawSap(Painter, Reach);
		DrawNames(Painter, Reach);
		DrawNodes(Painter, Reach);
		DrawPaths(Painter);
		DrawPage(Painter, Reach);
	}
	DrawSlip(Painter, Reach);
	Painter.SetOpacity(1.f);
	RPGAltar::Frame(Painter, View);
	return Painter.GetLayer();
}

#undef LOCTEXT_NAMESPACE
