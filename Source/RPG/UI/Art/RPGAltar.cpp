#include "UI/Art/RPGAltar.h"

#include "Misc/CoreDelegates.h"

#define LOCTEXT_NAMESPACE "RPGAltar"

namespace RPGAltarPrivate
{
	// The same numbers as at the top of Tools/UI/altar.py and in the list of make_altar.py.
	constexpr int32 GableStep = 98;
	constexpr int32 GableHalf = 46;
	constexpr int32 GableHigh = 52;
	constexpr int32 Gables = static_cast<int32>(ERPGWing::Count);
	constexpr float SlotOwn = 60.f;
	constexpr float CellOwn = 46.f;
	/** Around a slot in its picture. */
	constexpr float SlotRoom = 5.f;
	constexpr float ButtonOwn = 30.f;
	constexpr float ButtonRoom = 6.f;
	/** The clasp at each end of a button. */
	constexpr float ButtonCap = 26.f;

	const FLinearColor Candle(FColor(255, 130, 40));

	/** Wick, height over the foot of the frame, and thickness of the candles in the left corner. The right one mirrors them. */
	struct FCandle
	{
		float X;
		float Y;
		float Thick;
	};
	constexpr FCandle Candles[] = { { 5.f, 484.4f, 4.1f }, { 14.f, 499.6f, 3.6f }, { 23.f, 509.8f, 3.f } };

	FName GetWingName(ERPGWing Wing)
	{
		static const FName Names[] = { TEXT("tab_Character"), TEXT("tab_Forge"), TEXT("tab_Tree"), TEXT("tab_Map"), TEXT("tab_Book") };
		return Names[FMath::Clamp(static_cast<int32>(Wing), 0, Gables - 1)];
	}

	FName GetRarityName(const TCHAR* Kind, const TOptional<ERPGRarity>& Rarity)
	{
		return FName(*(FString(Kind) + (Rarity.IsSet() ? StaticEnum<ERPGRarity>()->GetNameStringByValue(static_cast<int64>(Rarity.GetValue())) : FString(TEXT("Empty")))));
	}

	/** Null when the file is missing. Dropped before the object system shuts down. */
	const FRPGUIPicture* GetBoards()
	{
		static TUniquePtr<FRPGUIPicture>* const Kept = []()
		{
			TUniquePtr<FRPGUIPicture>* const Made = new TUniquePtr<FRPGUIPicture>(MakeUnique<FRPGUIPicture>(TEXT("altar_boards.jpg")));
			FCoreDelegates::OnEnginePreExit.AddLambda([Made]() { Made->Reset(); });
			return Made;
		}();
		return Kept->IsValid() && (*Kept)->IsReady() ? Kept->Get() : nullptr;
	}
}

FLinearColor RPGInk::Rarity(ERPGRarity Value)
{
	switch (Value)
	{
	case ERPGRarity::Uncommon: return FLinearColor(FColor(30, 82, 34));
	case ERPGRarity::Rare: return FLinearColor(FColor(28, 56, 120));
	case ERPGRarity::Epic: return FLinearColor(FColor(92, 30, 120));
	case ERPGRarity::Legendary: return FLinearColor(FColor(150, 70, 10));
	default: return FLinearColor(FColor(64, 52, 46));
	}
}

// ---------------------------------------------------------------------------------------------------------------------
// Places

float RPGAltar::GetFit(const FIntPoint& Screen)
{
	return FMath::Min3(1.f, static_cast<float>(Screen.X) / Width, static_cast<float>(Screen.Y) / Height);
}

FVector2f RPGAltar::FromField(const FGeometry& Geometry, const FVector2f& Point)
{
	const float LayoutScale = FMath::Max(Geometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f Device = FVector2f(Geometry.GetLocalSize()) * LayoutScale;
	const FIntPoint Screen = FRPGArtPainter::GetArtSize(Geometry);
	const float Fit = GetFit(Screen);
	const FVector2f Units = FVector2f((Screen.X - Width * Fit) * 0.5f, (Screen.Y - Height * Fit) * 0.5f) + Point * Fit;
	return FVector2f(Geometry.LocalToAbsolute(Units * (FRPGArtPainter::GetPixelScale(Device) / LayoutScale)));
}

FVector2f RPGAltar::ShareToField(const FVector2f& Share, const FIntPoint& Screen)
{
	const float Fit = GetFit(Screen);
	return (Share * FVector2f(Screen) - FVector2f((Screen.X - Width * Fit) * 0.5f, (Screen.Y - Height * Fit) * 0.5f)) / Fit;
}

FVector2f RPGAltar::ToField(const FGeometry& Geometry, const FVector2f& ScreenPosition)
{
	const float LayoutScale = FMath::Max(Geometry.GetAccumulatedLayoutTransform().GetScale(), 0.01f);
	const FVector2f Device = FVector2f(Geometry.GetLocalSize()) * LayoutScale;
	const FVector2f Point = FVector2f(Geometry.AbsoluteToLocal(ScreenPosition)) * (LayoutScale / FRPGArtPainter::GetPixelScale(Device));
	const FIntPoint Screen = FRPGArtPainter::GetArtSize(Geometry);
	const float Fit = GetFit(Screen);
	return (Point - FVector2f((Screen.X - Width * Fit) * 0.5f, (Screen.Y - Height * Fit) * 0.5f)) / Fit;
}

FRPGArtRect RPGAltar::ToScreen(const FRPGArtRect& Area, const FIntPoint& Screen)
{
	const float Fit = GetFit(Screen);
	const FVector2f Corner((Screen.X - Width * Fit) * 0.5f, (Screen.Y - Height * Fit) * 0.5f);
	return { FMath::RoundToInt32(Corner.X + Area.X * Fit), FMath::RoundToInt32(Corner.Y + Area.Y * Fit), FMath::RoundToInt32(Area.W * Fit), FMath::RoundToInt32(Area.H * Fit) };
}

FRPGArtRect RPGAltar::GetGable(ERPGWing Wing)
{
	using namespace RPGAltarPrivate;
	const int32 Middle = Width / 2 + (static_cast<int32>(Wing) - Gables / 2) * GableStep;
	return { Middle - GableHalf, 0, GableHalf * 2, GableHigh };
}

TOptional<ERPGWing> RPGAltar::FindGable(const FVector2f& Point)
{
	for (int32 Index = 0; Index < RPGAltarPrivate::Gables; ++Index)
	{
		const FRPGArtRect Area = GetGable(static_cast<ERPGWing>(Index));
		if (Point.X >= Area.X && Point.X < Area.Right() && Point.Y >= Area.Y && Point.Y < Area.Bottom())
		{
			return static_cast<ERPGWing>(Index);
		}
	}
	return TOptional<ERPGWing>();
}

ERPGWing RPGAltar::GetNext(ERPGWing Wing, int32 Step)
{
	constexpr int32 Count = RPGAltarPrivate::Gables;
	return static_cast<ERPGWing>(((static_cast<int32>(Wing) + Step) % Count + Count) % Count);
}

FText RPGAltar::GetName(ERPGWing Wing)
{
	switch (Wing)
	{
	case ERPGWing::Forge: return LOCTEXT("Forge", "Forge");
	case ERPGWing::Tree: return LOCTEXT("Tree", "Tree");
	case ERPGWing::Map: return LOCTEXT("Map", "Map");
	case ERPGWing::Book: return LOCTEXT("Book", "Book");
	default: return LOCTEXT("Character", "Character");
	}
}

float RPGAltar::Touch()
{
	/** Longer than any pause between two frames in which one wing takes the place of another. */
	constexpr double Gap = 0.35;
	static double Opened = -1.0e9;
	static double Seen = -1.0e9;
	const double Now = FPlatformTime::Seconds();
	if (Now - Seen > Gap)
	{
		Opened = Now;
	}
	Seen = Now;
	return static_cast<float>(Now - Opened);
}

float RPGAltar::GetOpening(float Age)
{
	const float Left = 1.f - FMath::Clamp(Age / OpenSeconds, 0.f, 1.f);
	return 1.f - Left * Left * Left;
}

// ---------------------------------------------------------------------------------------------------------------------
// The frame

void RPGAltar::Back(FRPGArtPainter& Painter, float Strength)
{
	const FIntPoint Screen = Painter.GetSize();
	Painter.Rect(0.f, 0.f, static_cast<float>(Screen.X), static_cast<float>(Screen.Y), RPGArtColor::Shadow.CopyWithNewOpacity(Strength));
}

void RPGAltar::Boards(FRPGArtPainter& Painter, float X, float Y, float W, float H, const FLinearColor& Tint)
{
	if (const FRPGUIPicture* Wood = RPGAltarPrivate::GetBoards())
	{
		const FVector2f Field(static_cast<float>(Width), static_cast<float>(Height));
		Painter.Sheet(*Wood, X, Y, W, H, Tint, FBox2f(FVector2f(X, Y) / Field, FVector2f(X + W, Y + H) / Field));
	}
	else
	{
		Painter.Rect(X, Y, W, H, FLinearColor(FColor(20, 15, 17)) * Tint);
	}
}

void RPGAltar::Flame(FRPGArtPainter& Painter, float X, float FootY, float Scale, float Time)
{
	// Eight pictures, each blending into the next one. Neighbours are not in step, because X is part of their time.
	constexpr int32 Count = 8;
	static const FName Picture(TEXT("flame"));
	const float At = FMath::Fmod(FMath::Max(0.f, Time) * 9.f + X * 1.7f, static_cast<float>(Count));
	const int32 Now = FMath::Min(FMath::FloorToInt32(At), Count - 1);
	const float Flicker = 0.9f + 0.1f * FMath::Sin(Time * 11.f + X);
	Painter.Light(X, FootY - 7.f * Scale, 30.f * Scale, RPGAltarPrivate::Candle, 0.24f * Flicker);
	Painter.Carved(FName(Picture, Now + 1), X - 6.f * Scale, FootY - 20.f * Scale, Scale);
	Painter.Carved(FName(Picture, (Now + 1) % Count + 1), X - 6.f * Scale, FootY - 20.f * Scale, Scale, FLinearColor(1.f, 1.f, 1.f, At - Now));
}

void RPGAltar::Frame(FRPGArtPainter& Painter, const FView& View)
{
	using namespace RPGAltarPrivate;

	const float Open = GetOpening(View.Age);
	const float Shut = 1.f - Open;
	// The wings come from the sides and the lintel from above, as if the hands pulled them there.
	const float Aside = 44.f * Shut;
	const float Above = -60.f * Shut;
	if (!Painter.HasCarved())
	{
		Painter.Rect(0.f, 0.f, Width, Top, RPGArtColor::Shadow);
		Painter.Rect(0.f, Foot, Width, Height - Foot, RPGArtColor::Shadow);
	}
	Shade(Painter, -20.f, 40.f + Above, Width + 40.f, 34.f, 0.8f);
	Painter.Carved(TEXT("wing_left"), -Aside, 60.f);
	Painter.Carved(TEXT("wing_right"), Width - 44.f + Aside, 60.f);
	Painter.Carved(TEXT("foot_left"), 44.f, 506.f + 34.f * Shut);
	Painter.Carved(TEXT("foot_right"), 480.f, 506.f + 34.f * Shut);
	const bool bWings = View.Title.IsEmpty();
	if (bWings)
	{
		Painter.Carved(TEXT("lintel_left"), 0.f, Above);
		Painter.Carved(TEXT("lintel_tabs"), 236.f, Above);
		Painter.Carved(TEXT("lintel_right"), 724.f, Above);
	}
	else
	{
		Painter.Carved(TEXT("lintel_plain_left"), 0.f, Above);
		Painter.Carved(TEXT("lintel_plain_right"), 480.f, Above);
		Painter.Text(View.Title, Width * 0.5f, 24.f + Above, ERPGPixelFont::Title, RPGArtColor::Cream, ERPGTextAlign::Center);
	}

	const float Breath = 0.88f + 0.12f * FMath::Sin(View.Age * 2.4f);
	for (int32 Index = 0; bWings && Index < Gables; ++Index)
	{
		const ERPGWing Wing = static_cast<ERPGWing>(Index);
		const FRPGArtRect Area = GetGable(Wing);
		const bool bHere = Wing == View.Wing;
		const bool bHovered = Index == View.Hovered && !bHere;
		if (bHere || bHovered)
		{
			Painter.Carved(GetWingName(Wing), Area.CenterX() - 51.f, Above, 1.f, FLinearColor(1.f, 1.f, 1.f, bHere ? Breath : 0.45f));
		}
		if (bHere)
		{
			Painter.Light(static_cast<float>(Area.CenterX()), 36.f + Above, 60.f, FLinearColor(FColor(255, 110, 30)), 0.16f * Breath);
		}
		Painter.Text(GetName(Wing).ToString(), static_cast<float>(Area.CenterX()), 27.5f + Above, ERPGPixelFont::Title,
			bHere || bHovered ? RPGArtColor::Cream : FLinearColor(FColor(168, 150, 134)), ERPGTextAlign::Center);
	}
	if (bWings && View.bPad)
	{
		Painter.KeyPlate(TEXT("PadLB"), 222.f, 15.f + Above);
		Painter.KeyPlate(TEXT("PadRB"), 738.f, 15.f + Above);
	}
	else if (bWings)
	{
		Painter.KeyPlate(TEXT("Tab"), 741.f, 15.f + Above);
	}

	if (Open > 0.98f)
	{
		for (const FCandle& Light : Candles)
		{
			Flame(Painter, Light.X, Light.Y, Light.Thick / 4.f, View.Age);
			Flame(Painter, Width - Light.X, Light.Y, Light.Thick / 4.f, View.Age + 3.f);
		}
	}

	// Keys, in the middle of the foot.
	constexpr float Gap = 5.f;
	constexpr float Apart = 22.f;
	float Whole = -Apart;
	for (const FHint& Hint : View.Hints)
	{
		Whole += FRPGArtPainter::MeasureKey(Hint.Key) + Gap + FRPGArtPainter::MeasureText(Hint.What) + Apart;
	}
	float X = Width * 0.5f - Whole * 0.5f;
	for (const FHint& Hint : View.Hints)
	{
		const float Key = static_cast<float>(FRPGArtPainter::MeasureKey(Hint.Key));
		Painter.KeyPlate(Hint.Key, X + Key * 0.5f, 522.f);
		X += Key + Gap;
		Painter.Text(Hint.What, X, 525.f, ERPGPixelFont::Text, RPGArtColor::Muted);
		X += FRPGArtPainter::MeasureText(Hint.What) + Apart;
	}
}

void RPGAltar::Arch(FRPGArtPainter& Painter, float X, float Y, float Time)
{
	Painter.Carved(TEXT("arch_left"), X, Y + 222.f);
	Painter.Carved(TEXT("arch_right"), X + 350.f, Y + 222.f);
	Painter.Carved(TEXT("arch_top"), X, Y);
	Flame(Painter, X + 14.f, Y + 425.f, 0.9f, Time);
	Flame(Painter, X + 370.f, Y + 425.f, 0.9f, Time + 2.f);
}

// ---------------------------------------------------------------------------------------------------------------------
// Grounds for words

void RPGAltar::Shade(FRPGArtPainter& Painter, float X, float Y, float W, float H, float Strength)
{
	Painter.CarvedNine(TEXT("shade"), X, Y, W, H, 24.f, 1.f, FLinearColor(1.f, 1.f, 1.f, Strength));
}

void RPGAltar::Page(FRPGArtPainter& Painter, float X, float Y, float W, float H)
{
	Painter.CarvedNine(TEXT("page"), X, Y, W, H, 32.f, 0.62f);
}

void RPGAltar::Slip(FRPGArtPainter& Painter, float X, float Y, float W, float H)
{
	Shade(Painter, X - 12.f, Y - 8.f, W + 24.f, H + 26.f);
	if (Painter.HasCarved())
	{
		Painter.CarvedNine(TEXT("slip"), X, Y, W, H, 34.f);
	}
	else
	{
		Painter.Rect(X, Y, W, H, FLinearColor(FColor(172, 140, 98)));
	}
}

void RPGAltar::Card(FRPGArtPainter& Painter, float X, float Y, float W, float H)
{
	Shade(Painter, X - 14.f, Y - 10.f, W + 28.f, H + 30.f);
	// Low ones have smaller corners.
	Painter.CarvedNine(TEXT("card"), X, Y, W, H, 22.f, FMath::Clamp(H / 60.f, 0.4f, 1.f));
}

void RPGAltar::Soot(FRPGArtPainter& Painter, float CenterX, float Y, float W, float Strength)
{
	static const FName Picture(TEXT("soot"));
	Painter.CarvedPart(Picture, FBox2f(FVector2f::ZeroVector, FRPGAltarArt::Get().GetSize(Picture)), CenterX - W * 0.5f, Y - 8.f, W, 24.f, FLinearColor(1.f, 1.f, 1.f, Strength));
}

void RPGAltar::Divide(FRPGArtPainter& Painter, float CenterX, float Y, float W)
{
	const float Scale = W / 200.f;
	Painter.Carved(TEXT("divider"), CenterX - W * 0.5f, Y - 10.f * Scale, Scale);
}

void RPGAltar::InkLine(FRPGArtPainter& Painter, float X, float Y, float W)
{
	Painter.Rect(X, Y, W, 0.5f, FLinearColor(FColor(92, 60, 42)).CopyWithNewOpacity(0.7f));
}

// ---------------------------------------------------------------------------------------------------------------------
// Things

void RPGAltar::Claws(FRPGArtPainter& Painter, float CenterX, float CenterY, float Half, EClaws Kind, float Opacity)
{
	if (Kind != EClaws::None)
	{
		// They were carved around 40 units.
		Painter.CarvedCentered(Kind == EClaws::Chosen ? TEXT("claws_gold") : TEXT("claws"), CenterX, CenterY, (Half + 5.f) / 20.f, FLinearColor(1.f, 1.f, 1.f, Opacity));
	}
}

void RPGAltar::Slot(FRPGArtPainter& Painter, float X, float Y, float Size, const TOptional<ERPGRarity>& Rarity, EClaws Kind, float Opacity)
{
	using namespace RPGAltarPrivate;
	const bool bLarge = Size > CellOwn;
	const float Scale = Size / (bLarge ? SlotOwn : CellOwn);
	if (Painter.HasCarved())
	{
		Painter.Carved(GetRarityName(bLarge ? TEXT("slot_") : TEXT("cell_"), Rarity), X - SlotRoom * Scale, Y - SlotRoom * Scale, Scale, FLinearColor(1.f, 1.f, 1.f, Opacity));
	}
	else
	{
		Painter.Rect(X, Y, Size, Size, RPGArtColor::Shadow);
	}
	Claws(Painter, X + Size * 0.5f, Y + Size * 0.5f, Size * 0.5f, Kind, Opacity);
}

void RPGAltar::Button(FRPGArtPainter& Painter, const FRPGArtRect& Area, const FString& Label, ERPGButtonState State)
{
	using namespace RPGAltarPrivate;
	static const FName Names[] = { TEXT("button"), TEXT("button_hover"), TEXT("button_press"), TEXT("button_off") };
	const FName Name = Names[static_cast<int32>(State)];
	const float Scale = Area.H / ButtonOwn;
	const FVector2f Own = FRPGAltarArt::Get().GetSize(Name);
	const float Left = Area.X - ButtonRoom * Scale;
	const float Upper = Area.Y - ButtonRoom * Scale;
	const float Whole = Area.W + 2.f * ButtonRoom * Scale;
	const float Cap = FMath::Min(ButtonCap * Scale, Whole * 0.5f);
	if (Painter.HasCarved())
	{
		Painter.CarvedPart(Name, FBox2f(FVector2f(ButtonCap, 0.f), FVector2f(Own.X - ButtonCap, Own.Y)), Left + Cap, Upper, Whole - 2.f * Cap, Own.Y * Scale);
		Painter.CarvedPart(Name, FBox2f(FVector2f(0.f, 0.f), FVector2f(ButtonCap, Own.Y)), Left, Upper, Cap, Own.Y * Scale);
		Painter.CarvedPart(Name, FBox2f(FVector2f(Own.X - ButtonCap, 0.f), Own), Left + Whole - Cap, Upper, Cap, Own.Y * Scale);
	}
	else
	{
		Painter.Rect(Area.X, Area.Y, Area.W, Area.H, FLinearColor(FColor(56, 30, 26)));
	}
	const bool bLarge = Area.H >= 24;
	Painter.Text(Label, static_cast<float>(Area.CenterX()), Area.Y + (Area.H - (bLarge ? 10.f : 8.f)) * 0.5f + (State == ERPGButtonState::Pressed ? 0.75f : 0.f),
		bLarge ? ERPGPixelFont::Name : ERPGPixelFont::Bold, State == ERPGButtonState::Disabled ? RPGArtColor::Disabled : RPGArtColor::Cream, ERPGTextAlign::Center);
}

void RPGAltar::Seal(FRPGArtPainter& Painter, float CenterX, float CenterY, ERPGRarity Rarity, float Scale, const FLinearColor& Tint)
{
	Painter.CarvedCentered(RPGAltarPrivate::GetRarityName(TEXT("seal_"), Rarity), CenterX, CenterY, Scale, Tint);
}

void RPGAltar::Door(FRPGArtPainter& Painter, float X, float Y, EDoor Kind, float Scale)
{
	static const FName Names[] = { TEXT("door_cold"), TEXT("door_lit"), TEXT("door_shut") };
	if (!Painter.HasCarved())
	{
		Painter.Rect(X, Y, 104.f * Scale, 146.f * Scale, Kind == EDoor::Lit ? FLinearColor(FColor(86, 46, 30)) : FLinearColor(FColor(24, 18, 20)));
		return;
	}
	// The picture has 6 free beside it and 10 above.
	Painter.Carved(Names[static_cast<int32>(Kind)], X - 6.f * Scale, Y - 10.f * Scale, Scale);
}

void RPGAltar::Tie(FRPGArtPainter& Painter, const FVector2f& From, const FVector2f& To, float Strength)
{
	const FLinearColor Silver(FColor(188, 184, 196));
	Painter.Line(From, To, RPGArtColor::Shadow.CopyWithNewOpacity(0.55f * Strength), 1.75f);
	Painter.Line(From, To, Silver.CopyWithNewOpacity(Strength), 0.75f);
	Painter.Light(To.X, To.Y, 9.f, Silver, 0.5f * Strength);
	Painter.Light(To.X, To.Y, 3.f, FLinearColor::White, Strength);
}

void RPGAltar::Medal(FRPGArtPainter& Painter, float CenterX, float CenterY, FName Who, EMedal Kind, float Scale, float Opacity)
{
	static const FName Frames[] = { TEXT("medal_open"), TEXT("medal_locked"), TEXT("medal_freed"), TEXT("medal_big") };
	// Carved as 56 units with thorns, of which the face has 30.
	constexpr float FaceShare = 30.4f / 40.f;
	const FLinearColor Full(1.f, 1.f, 1.f, Opacity);
	const FName Face(*(TEXT("face_") + Who.ToString()));
	const bool bFace = FRPGAltarArt::Get().Find(Face) != nullptr;
	Painter.CarvedCentered(Frames[static_cast<int32>(bFace && Kind != EMedal::Big ? EMedal::Open : Kind)], CenterX, CenterY, Scale, Full);
	if (!bFace)
	{
		return;
	}
	const float Lit = Kind == EMedal::Freed ? 0.16f : Kind == EMedal::Locked ? 0.3f : 1.f;
	Painter.CarvedCentered(Face, CenterX, CenterY, FaceShare * Scale, FLinearColor(Lit, Lit, Lit, Opacity));
	if (Kind == EMedal::Locked || Kind == EMedal::Freed)
	{
		// Chains or crossed bones over the face.
		Painter.CarvedCentered(Kind == EMedal::Locked ? TEXT("over_locked") : TEXT("over_freed"), CenterX, CenterY, Scale, Full);
	}
}

#undef LOCTEXT_NAMESPACE
