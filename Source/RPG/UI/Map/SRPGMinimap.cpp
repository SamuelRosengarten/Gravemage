#include "UI/Map/SRPGMinimap.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "HAL/IConsoleManager.h"
#include "UI/Art/RPGAltar.h"
#include "UI/Art/RPGArtPainter.h"
#include "UI/Map/RPGMapSheet.h"
#include "UI/RPGHUD.h"

/** Everything here is in units, see RPGArtPainter.h. Tools/UI/mock_altar.py shows the same without the engine. */
namespace RPGMinimap
{
	/** Of the glass. The window around it is carved for this, see scene_window in Tools/UI/altar.py. */
	constexpr float Radius = 47.5f;
	constexpr float WindowHalf = 65.f;
	constexpr float Right = 8.f;
	constexpr float Top = 6.f;
	/** The middle of the silver, where signs lie that are too far away. */
	constexpr float Rim = Radius + 2.5f;
	/** How far it shows, in cm. */
	constexpr double Reach = 5200.0;
	constexpr double LookSeconds = 0.25;

	const FLinearColor FireLight(FColor(255, 150, 60));
	const FLinearColor GraveLight(FColor(110, 170, 230));

	TAutoConsoleVariable<int32> CVarMinimap(TEXT("rpg.Minimap"), 1, TEXT("0: no small map at the top right"));
}

void SRPGMinimap::Construct(const FArguments& InArgs)
{
	HudPtr = InArgs._Hud;
	ForceVolatile(true);
	SetCanTick(true);
}

SRPGMinimap::~SRPGMinimap() = default;

void SRPGMinimap::Tick(const FGeometry& AllottedGeometry, const double InCurrentTime, const float InDeltaTime)
{
	const ARPGHUD* Hud = HudPtr.Get();
	const APawn* Player = Hud ? Hud->GetOwningPawn() : nullptr;
	if (InCurrentTime - LookedAt < RPGMinimap::LookSeconds)
	{
		return;
	}
	LookedAt = InCurrentTime;
	bThere = false;
	Goal = FRPGGoalView();
	if (!Player)
	{
		return;
	}
	for (const UActorComponent* Component : Player->GetComponents())
	{
		if (const IRPGWorldProgress* Progress = Cast<IRPGWorldProgress>(Component))
		{
			bThere = Progress->GetWorldMap(View) && View.Grid.IsValid();
		}
		else if (const IRPGGoalSource* Source = Cast<IRPGGoalSource>(Component))
		{
			Goal = Source->GetGoal();
		}
	}
	if (bThere && SheetOf != View.ZoneId)
	{
		SheetOf = View.ZoneId;
		Sheet = MakeUnique<FRPGMapSheet>(View.ZoneId);
		Faces.Reset();
	}
	if (bThere && Faces.Num() != View.Strongholds.Num())
	{
		Faces.Reset();
		for (const FRPGMapStronghold& Hold : View.Strongholds)
		{
			Faces.Add(FRPGMapSheet::FindFace(Hud, View.ZoneId, Hold.Name));
		}
	}
}

int32 SRPGMinimap::OnPaint(const FPaintArgs& Args, const FGeometry& AllottedGeometry, const FSlateRect& MyCullingRect,
	FSlateWindowElementList& OutDrawElements, int32 LayerId, const FWidgetStyle& InWidgetStyle, bool bParentEnabled) const
{
	using namespace RPGMinimap;
	const ARPGHUD* Hud = HudPtr.Get();
	const APawn* Player = Hud ? Hud->GetOwningPawn() : nullptr;
	const URPGHealthComponent* Health = URPGHealthComponent::Find(Player);
	if (!bThere || !Health || !Health->IsAlive() || !Sheet.IsValid() || !Sheet->IsReady() || CVarMinimap.GetValueOnGameThread() <= 0)
	{
		return LayerId;
	}

	FRPGArtPainter Painter(OutDrawElements, AllottedGeometry, LayerId);
	const FVector2f Middle(Painter.GetSize().X - Right - WindowHalf, Top + WindowHalf);
	const FVector2D Me(Player->GetActorLocation());
	const FVector2D Area = View.Grid.Area.GetSize();
	const float Time = static_cast<float>(FMath::Fmod(Hud->GetRealTime(), 1000.0));

	// The ground. World Y goes right and world X up.
	const FVector2f Shown(static_cast<float>(Reach / FMath::Max(Area.Y, 1.0)), static_cast<float>(Reach / FMath::Max(Area.X, 1.0)));
	Sheet->DrawRound(Painter, Middle, Radius + 0.5f, FVector2f(View.Grid.ToMap(Me)), Shown, [this](const FVector2f& Share) { return FRPGMapSheet::GetSeen(View, Share); });

	/** From the middle of the map. What is too far lies on the silver. True when it is inside. */
	const auto Find = [&](const FVector2D& World, FVector2f& Out)
	{
		const FVector2D Away = (World - Me) / Reach;
		Out = FVector2f(static_cast<float>(Away.Y), static_cast<float>(-Away.X)) * Radius;
		const float Far = Out.Size();
		const bool bInside = Far <= Radius - 6.f;
		Out = bInside || Far < 1.f ? Out : Out * (Rim / Far);
		return bInside;
	};
	const auto Mark = [&](const TCHAR* Name, const FVector2f& At, const FLinearColor& Light, float Strength, float Scale)
	{
		Painter.Light(Middle.X + At.X, Middle.Y + At.Y, 9.f, Light, Strength);
		Painter.CarvedCentered(Name, Middle.X + At.X, Middle.Y + At.Y - 0.5f, Scale);
	};
	FVector2f At;
	for (const FRPGMapFire& Fire : View.Fires)
	{
		if (Fire.bLit && Find(Fire.At, At))
		{
			Mark(TEXT("mark_fire"), At, FireLight, 0.45f + 0.1f * FMath::Sin(Time * 7.f + static_cast<float>(Fire.At.X)), 0.5f);
		}
	}
	// What lies on the rim has to lie over the silver, what is inside belongs under its edge.
	const bool bGraveInside = View.Grave.bDug && Find(View.Grave.At, At);
	if (bGraveInside)
	{
		Mark(TEXT("mark_grave"), At, GraveLight, 0.5f, 0.5f);
	}
	const URPGEventSubsystem* Events = URPGEventSubsystem::Get(Hud);
	const bool bNight = Events && Events->NightEvent.IsSet() && !Events->NightEvent.GetValue().bEverywhere;
	const float Beat = 0.5f + 0.06f * FMath::Sin(Time * 6.f);
	const bool bNightInside = bNight && Find(Events->NightEvent.GetValue().At, At);
	if (bNightInside)
	{
		Mark(TEXT("mark_event"), At, Events->NightEvent.GetValue().Color, 0.5f, Beat);
	}
	Painter.Carved(TEXT("window"), Middle.X - WindowHalf, Middle.Y - WindowHalf);
	if (View.Grave.bDug && !bGraveInside)
	{
		// The blood that was lost there has to be found again, however far.
		Find(View.Grave.At, At);
		Mark(TEXT("mark_grave"), At, GraveLight, 0.5f, 0.42f);
	}
	if (bNight && !bNightInside)
	{
		Find(Events->NightEvent.GetValue().At, At);
		Mark(TEXT("mark_event"), At, Events->NightEvent.GetValue().Color, 0.5f, Beat * 0.84f);
	}

	// The bosses, the next one or the chosen one larger
	struct FSign
	{
		int32 Hold;
		FVector2f At;
		bool bInside;
	};
	TArray<FSign> Signs;
	for (int32 Index = 0; Index < View.Strongholds.Num(); ++Index)
	{
		const bool bInside = Find(View.Strongholds[Index].At, At);
		if (bInside || !View.Strongholds[Index].bFreed)
		{
			Signs.Add({ Index, At, bInside });
		}
	}
	// On the rim they make room for each other.
	const auto Angle = [](const FSign& Sign) { return FMath::Atan2(Sign.At.Y, Sign.At.X); };
	constexpr float Apart = 0.42f;
	for (int32 Round = 0; Round < 12; ++Round)
	{
		for (int32 One = 0; One < Signs.Num(); ++One)
		{
			for (int32 Two = One + 1; Two < Signs.Num(); ++Two)
			{
				const float Between = FMath::FindDeltaAngleRadians(Angle(Signs[One]), Angle(Signs[Two]));
				if (Signs[One].bInside || Signs[Two].bInside || FMath::Abs(Between) >= Apart)
				{
					continue;
				}
				const float Push = 0.5f * (Apart - FMath::Abs(Between)) * (Between < 0.f ? -1.f : 1.f);
				const float First = Angle(Signs[One]) - Push;
				const float Second = Angle(Signs[Two]) + Push;
				Signs[One].At = FVector2f(FMath::Cos(First), FMath::Sin(First)) * Rim;
				Signs[Two].At = FVector2f(FMath::Cos(Second), FMath::Sin(Second)) * Rim;
			}
		}
	}
	for (const FSign& Sign : Signs)
	{
		const FRPGMapStronghold& Hold = View.Strongholds[Sign.Hold];
		const bool bNext = Goal.bThere && Hold.At.Equals(Goal.At, 1.0);
		const RPGAltar::EMedal Kind = Hold.bFreed ? RPGAltar::EMedal::Freed : Hold.bBig && View.BrokenSeals < View.Seals ? RPGAltar::EMedal::Locked : RPGAltar::EMedal::Open;
		if (bNext)
		{
			Painter.Light(Middle.X + Sign.At.X, Middle.Y + Sign.At.Y, 18.f, RPGArtColor::Gold, 0.3f + 0.1f * FMath::Sin(Time * 3.f));
		}
		RPGAltar::Medal(Painter, Middle.X + Sign.At.X, Middle.Y + Sign.At.Y, Faces.IsValidIndex(Sign.Hold) ? Faces[Sign.Hold] : NAME_None, Kind,
			(Sign.bInside ? 0.5f : 0.42f) * (bNext ? 1.3f : 1.f), Hold.bFreed ? 0.7f : 1.f);
	}
	if (Goal.bThere && Goal.bChosen && !View.Strongholds.ContainsByPredicate([this](const FRPGMapStronghold& Hold) { return Hold.At.Equals(Goal.At, 1.0); }))
	{
		Find(Goal.At, At);
		// Its point is at its foot.
		Painter.CarvedCentered(TEXT("mark_goal"), Middle.X + At.X, Middle.Y + At.Y - 6.f, 0.6f);
	}

	// The player looks where the arrow points.
	{
		const FVector Ahead = Player->GetActorForwardVector();
		Painter.Light(Middle.X, Middle.Y, 11.f, RPGArtColor::Cream, 0.3f);
		Painter.CarvedTurned(TEXT("mark_here"), Middle.X, Middle.Y, FMath::Atan2(static_cast<float>(Ahead.Y), static_cast<float>(Ahead.X)), 0.62f);
	}

	if (Goal.bThere)
	{
		// One quiet line: where to, how far, and how dangerous for somebody of this level.
		const IRPGProgressSource* Progress = Hud->GetProgressSource();
		const int32 Level = Progress ? Progress->GetProgress().Level : Goal.Level;
		const FLinearColor Danger = Goal.Level > Level + 2 ? RPGArtColor::Red : Goal.Level > Level ? RPGArtColor::Gold : RPGArtColor::Muted;
		const float Below = Middle.Y + 71.f;
		RPGAltar::Soot(Painter, Middle.X, Below + 2.f, FMath::Max(150.f, FRPGArtPainter::MeasureText(Goal.Name, ERPGPixelFont::Name) + 50.f), 0.9f);
		Painter.Text(Goal.Name, Middle.X, Below, ERPGPixelFont::Name, RPGArtColor::Cream, ERPGTextAlign::Center);
		Painter.Text(FString::Printf(TEXT("%d m, level %d"), FMath::RoundToInt32(Goal.Metres / 5.0) * 5, Goal.Level), Middle.X, Below + 15.f,
			ERPGPixelFont::Text, Danger, ERPGTextAlign::Center);
	}
	return Painter.GetLayer();
}
