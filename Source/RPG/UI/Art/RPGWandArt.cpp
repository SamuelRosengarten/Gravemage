#include "UI/Art/RPGWandArt.h"

#include "Core/RPGDataSubsystem.h"
#include "Misc/Crc.h"

namespace RPGWandArtPrivate
{
	/** The sizes that are painted, largest first. */
	constexpr int32 PaintedSizes[] = { 80, 56, 40, 32, 16 };

	/** How a wand lies: alone on the diagonal, or as the first or second part of a merged one. */
	struct FPose
	{
		const TCHAR* Body;
		const TCHAR* Core;
	};
	constexpr FPose Alone = { TEXT("wand"), TEXT("core") };
	constexpr FPose First = { TEXT("wandA"), TEXT("coreA") };
	constexpr FPose Second = { TEXT("wandB"), TEXT("coreB") };

	constexpr float LongCooldown = 0.95f;
	constexpr float CastFlash = 0.16f;
	constexpr float FlareTime = 0.42f;
	/** A weapon whose attack cannot be paid for. */
	const FLinearColor WeakTint(FColor(150, 140, 146));

	constexpr int32 CardPadding = 13;
	constexpr int32 CardTextWidth = RPGWandArt::CardWidth - CardPadding * 2;
	constexpr int32 CardNameLeft = 50;
	constexpr int32 CardAttackLeft = 40;
	constexpr int32 LineHeight = 14;

	template <typename EnumType>
	FString NameOf(EnumType Value)
	{
		return StaticEnum<EnumType>()->GetNameStringByValue(static_cast<int64>(Value));
	}

	FName GetBody(const FPose& Pose, FName Design, int32 PictureSize)
	{
		return FName(*FString::Printf(TEXT("%s_%s_%d"), Pose.Body, *Design.ToString(), PictureSize));
	}

	FName GetCore(const FPose& Pose, FName Design, ERPGElement Element, int32 PictureSize)
	{
		return FName(*FString::Printf(TEXT("%s_%s_%s_%d"), Pose.Core, *Design.ToString(), *NameOf(Element), PictureSize));
	}

	/** Middle of the glowing head inside the picture. */
	FIntPoint GetHead(FName Core)
	{
		const FRPGUIArt::FSprite* Sprite = FRPGUIArt::Get().Find(Core);
		return Sprite ? FIntPoint(Sprite->OffsetX + Sprite->W / 2, Sprite->OffsetY + Sprite->H / 2) : FIntPoint(0, 0);
	}

	const FRPGUIArt::FWandDesign* FindByName(const FString& Half, bool bFront)
	{
		return Half.IsEmpty() ? nullptr : FRPGUIArt::Get().GetWandDesigns().FindByPredicate([&Half, bFront](const FRPGUIArt::FWandDesign& Design)
		{
			return Half.Equals(bFront ? Design.NameFront : Design.NameBack, ESearchCase::IgnoreCase);
		});
	}

	const FRPGUIArt::FWandDesign* FindById(FName Id)
	{
		return FRPGUIArt::Get().GetWandDesigns().FindByPredicate([Id](const FRPGUIArt::FWandDesign& Design) { return Design.Name == Id; });
	}

	void DrawGlow(FRPGArtPainter& Painter, FName Core, ERPGElement Element, int32 X, int32 Y, int32 PictureSize, int32 Scale, float Strength)
	{
		const FName Glow(*FString::Printf(TEXT("glow_%s_%d"), *NameOf(Element), PictureSize));
		const FIntPoint GlowSize = Painter.GetSpriteSize(Glow);
		const FIntPoint Head = GetHead(Core);
		if (GlowSize.X > 0 && Strength > 0.01f)
		{
			Painter.SpriteStretched(Glow, X + (Head.X - GlowSize.X / 2) * Scale, Y + (Head.Y - GlowSize.Y / 2) * Scale,
				GlowSize.X * Scale, GlowSize.Y * Scale, FLinearColor(1.f, 1.f, 1.f, FMath::Min(Strength, 1.f)));
		}
	}

	FString FormatNumber(float Value)
	{
		return FMath::IsNearlyEqual(Value, FMath::RoundToFloat(Value), 0.05f) ? FString::FromInt(FMath::RoundToInt32(Value))
			: FString::Printf(TEXT("%.1f"), Value);
	}

	/** Heights of the parts of a card, the same for measuring and drawing. */
	struct FCardLayout
	{
		TArray<FString> NameLines;
		TArray<FString> AttackLines;
		TArray<TArray<FString>> TraitLines;
		int32 HeaderHeight = 0;
		int32 AttackHeight = 0;
		int32 StatsHeight = 32;
		int32 TraitsHeight = 0;
	};

	FCardLayout LayOut(const FRPGWandCard& Card)
	{
		FCardLayout Layout;
		Layout.NameLines = FRPGArtPainter::WrapText(Card.Name, CardTextWidth - CardNameLeft, ERPGPixelFont::Bold);
		Layout.AttackLines = FRPGArtPainter::WrapText(Card.AttackText, CardTextWidth - CardAttackLeft);
		Layout.HeaderHeight = FMath::Max(44, (Layout.NameLines.Num() + 1) * LineHeight + 4);
		Layout.AttackHeight = FMath::Max(36, (Layout.AttackLines.Num() + 1) * LineHeight + 2);
		for (const FString& Trait : Card.Traits)
		{
			const TArray<FString>& Lines = Layout.TraitLines.Add_GetRef(FRPGArtPainter::WrapText(Trait, CardTextWidth - 13));
			Layout.TraitsHeight += Lines.Num() * LineHeight;
		}
		return Layout;
	}
}

// --- Data ------------------------------------------------------------------------------------------------------------

void FRPGWandLook::SetElements(ERPGElement Primary, ERPGElement Secondary)
{
	Element = Primary;
	SecondElement = Secondary;
	const FRPGUIArt::FWandDesign* Main = RPGWandArtPrivate::FindById(Design);
	const FRPGUIArt::FWandDesign* Other = RPGWandArtPrivate::FindById(SecondDesign);
	if (Main && Other && Main->Element != Primary && (Main->Element == Secondary || Other->Element == Primary))
	{
		Swap(Element, SecondElement);
	}
}

FRPGWandLook FRPGWandLook::FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell, const URPGDataSubsystem* Data)
{
	using namespace RPGWandArtPrivate;

	FRPGWandLook Look;
	Look.Rarity = Row.Rarity;

	const FRPGUIArt::FWandDesign* Main = FindById(Row.GetLookId());
	if (!Main)
	{
		Main = FindByName(Row.Wand.NameBack, false);
	}
	const TArray<FRPGUIArt::FWandDesign>& Designs = FRPGUIArt::Get().GetWandDesigns();
	if (!Main && Designs.Num() > 0)
	{
		// The id picks a design, so an unknown wand always looks the same.
		Main = &Designs[FCrc::StrCrc32(*Row.GetLookId().ToString()) % static_cast<uint32>(Designs.Num())];
	}
	if (Main)
	{
		Look.Design = Main->Name;
		Look.Element = Main->Element;
		Look.SecondElement = Main->Element;
	}

	if (Main && Row.Wand.IsMerged())
	{
		const FRPGUIArt::FWandDesign* Other = Main;
		const auto Offer = [Main, &Other](const FRPGUIArt::FWandDesign* Found)
		{
			if (Found && Other == Main)
			{
				Other = Found;
			}
		};
		for (const FName& ParentId : Row.Wand.Parents)
		{
			const FRPGItemRow* Parent = Data ? Data->FindItem(ParentId) : nullptr;
			Offer(Parent ? FindById(Parent->GetLookId()) : nullptr);
		}
		Offer(FindByName(Row.Wand.NameFront, true));
		Offer(FindByName(Row.Wand.NameBack, false));
		Look.SecondDesign = Other->Name;
		Look.SecondElement = Other->Element;
	}

	if (Spell)
	{
		// The first element that is not the main one, as for FRPGSpellSlotView.
		const ERPGElement* OtherElement = Spell->Infusions.FindByPredicate([Spell](ERPGElement Infusion) { return Infusion != Spell->Element; });
		Look.SetElements(Spell->Element, OtherElement ? *OtherElement : Spell->Element);
	}
	return Look;
}

FRPGWandCard FRPGWandCard::FromItem(const FRPGItemRow& Row, const FRPGSpellRow* Spell, const URPGDataSubsystem* Data)
{
	FRPGWandCard Card;
	Card.Look = FRPGWandLook::FromItem(Row, Spell, Data);
	Card.Name = Row.DisplayName;
	Card.Spell = Spell;
	if (Spell)
	{
		Card.AttackName = Spell->DisplayName;
		Card.AttackText = Spell->Description;
		Card.Damage = Spell->Damage;
		Card.ManaCost = Spell->ManaCost;
		Card.Cooldown = Spell->Cooldown;
	}
	return Card;
}

FLinearColor RPGWandArt::GetElementColor(ERPGElement Element)
{
	switch (Element)
	{
	case ERPGElement::Fire: return FLinearColor(FColor(255, 150, 58));
	case ERPGElement::Frost: return FLinearColor(FColor(140, 226, 236));
	case ERPGElement::Lightning: return FLinearColor(FColor(128, 185, 255));
	case ERPGElement::Nature: return FLinearColor(FColor(176, 220, 84));
	case ERPGElement::Void: return FLinearColor(FColor(238, 104, 172));
	case ERPGElement::Physical: return FLinearColor(FColor(255, 98, 76));
	default: return FLinearColor(FColor(206, 126, 246));
	}
}

// --- Wand and slot ---------------------------------------------------------------------------------------------------

void RPGWandArt::DrawWand(FRPGArtPainter& Painter, const FRPGWandLook& Look, int32 X, int32 Y, int32 Size, float Glow, const FLinearColor& Tint)
{
	using namespace RPGWandArtPrivate;

	int32 Picture = 16;
	int32 Scale = 1;
	int32 Best = 0;
	for (const int32 Painted : PaintedSizes)
	{
		const int32 Times = Size / Painted;
		if (Times * Painted > Best)
		{
			Best = Times * Painted;
			Picture = Painted;
			Scale = Times;
		}
	}
	X += (Size - Picture * Scale) / 2;
	Y += (Size - Picture * Scale) / 2;

	// A burnt out head is dark, not invisible.
	const float Light = 0.4f + 0.6f * FMath::Clamp(Glow, 0.f, 1.f);
	const FLinearColor CoreTint(Tint.R * Light, Tint.G * Light, Tint.B * Light, Tint.A);
	const auto DrawPart = [&](const FPose& Pose, FName Design, FName Core)
	{
		Painter.SpriteScaled(GetBody(Pose, Design, Picture), X, Y, Scale, Tint);
		Painter.SpriteScaled(Core, X, Y, Scale, CoreTint);
	};

	if (!Look.IsMerged())
	{
		const FName Core = GetCore(Alone, Look.Design, Look.Element, Picture);
		DrawGlow(Painter, Core, Look.Element, X, Y, Picture, Scale, Glow * Tint.A);
		DrawPart(Alone, Look.Design, Core);
		return;
	}
	const FName FirstCore = GetCore(First, Look.Design, Look.Element, Picture);
	const FName SecondCore = GetCore(Second, Look.SecondDesign, Look.SecondElement, Picture);
	DrawGlow(Painter, SecondCore, Look.SecondElement, X, Y, Picture, Scale, Glow * Tint.A);
	DrawGlow(Painter, FirstCore, Look.Element, X, Y, Picture, Scale, Glow * Tint.A);
	DrawPart(Second, Look.SecondDesign, SecondCore);
	DrawPart(First, Look.Design, FirstCore);
	Painter.SpriteScaled(FName(*FString::Printf(TEXT("wire_%d"), Picture)), X, Y, Scale, Tint);
}

void RPGWandArt::DrawSlot(FRPGArtPainter& Painter, const FRPGWandSlotView& View, int32 X, int32 Y, float Time, float SinceReady)
{
	using namespace RPGWandArtPrivate;
	constexpr int32 Inset = 5;
	constexpr int32 PictureSize = 40;

	Painter.Sprite(TEXT("wandslot_back"), X + Inset, Y + Inset);
	if (View.bLocked)
	{
		Painter.Sprite(TEXT("wandslot_lock"), X + Inset, Y + Inset);
		Painter.Forged(TEXT("slot_Locked"), X, Y);
		if (View.UnlockLevel > 0)
		{
			Painter.Text(FString::Printf(TEXT("Lv %d"), View.UnlockLevel), X + SlotSize / 2, Y + 33, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
		}
		return;
	}
	if (!View.bHasWand)
	{
		Painter.Sprite(TEXT("wand_ghost"), X + Inset, Y + Inset);
		Painter.Forged(TEXT("slot_Empty"), X, Y);
		return;
	}

	const bool bCooling = View.CooldownRemaining > 0.f;
	const float Remaining = bCooling ? FMath::Clamp(View.CooldownRemaining / FMath::Max(0.01f, View.CooldownTotal), 0.f, 1.f) : 0.f;
	const bool bFlare = !bCooling && SinceReady >= 0.f && SinceReady < FlareTime;
	// The head goes dark after the cast and comes back toward the end. Quick wands only dim.
	const float Breath = 0.78f + 0.16f * FMath::Sin(Time * 2.2f + X * 0.05f);
	const float Glow = !View.bEnoughMana ? 0.f : bCooling ? (View.CooldownTotal > LongCooldown ? 0.3f * FMath::Square(1.f - Remaining) : 0.5f) : bFlare ? 1.f : Breath;
	const FLinearColor Tint = View.bEnoughMana ? FLinearColor::White : WeakTint;
	DrawWand(Painter, View.Look, X + Inset, Y + Inset, PictureSize, Glow, Tint);
	if (bCooling)
	{
		Painter.CooldownSweep(X + Inset, Y + Inset, Remaining, PictureSize);
	}

	Painter.Forged(FName(*(TEXT("slot_") + NameOf(View.Look.Rarity))), X, Y);
	const FLinearColor ElementColor = GetElementColor(View.Look.Element);
	if (bCooling && View.CooldownTotal - View.CooldownRemaining < CastFlash)
	{
		Painter.Sprite(TEXT("wandslot_glow"), X - 3, Y - 3, RPGArtColor::Cream);
	}
	if (bFlare)
	{
		const float Progress = SinceReady / FlareTime;
		const int32 Step = FMath::Clamp(FMath::FloorToInt32(Progress * 3.f), 0, 2);
		const FIntPoint Head = GetHead(View.Look.IsMerged() ? GetCore(First, View.Look.Design, View.Look.Element, PictureSize)
			: GetCore(Alone, View.Look.Design, View.Look.Element, PictureSize));
		Painter.Sprite(TEXT("wandslot_glow"), X - 3, Y - 3, ElementColor.CopyWithNewOpacity(1.f - Progress));
		Painter.SpriteCentered(FName(*FString::Printf(TEXT("flare_%d"), Step)), X + Inset + Head.X, Y + Inset + Head.Y,
			FMath::Lerp(FLinearColor::White, ElementColor, Progress));
	}

	if (View.Spell)
	{
		// The emblem of the attack, away from the head.
		Painter.SpellIcon(*View.Spell, X + 1, Y + 1, 16, View.bEnoughMana ? FLinearColor::White : Tint);
	}
	if (View.CooldownRemaining > LongCooldown)
	{
		Painter.Text(FString::FromInt(FMath::CeilToInt32(View.CooldownRemaining)), X + SlotSize / 2 + 1, Y + 17, ERPGPixelFont::Title,
			RPGArtColor::Cream, ERPGTextAlign::Center);
	}
	DrawPrice(Painter, View, X + 44, Y + 32);
}

void RPGWandArt::DrawPrice(FRPGArtPainter& Painter, const FRPGWandSlotView& View, int32 Right, int32 Y)
{
	if (!View.bEnoughMana && View.bPlainBlows)
	{
		Painter.Text(TEXT("plain"), Right, Y, ERPGPixelFont::Text, FLinearColor(FColor(214, 190, 172)), ERPGTextAlign::Right);
	}
	else if (View.Cost > 0)
	{
		Painter.Text(FString::FromInt(View.Cost), Right, Y, ERPGPixelFont::Bold, View.bEnoughMana ? View.CostColor : RPGArtColor::Red, ERPGTextAlign::Right);
	}
}

// --- Tooltip ---------------------------------------------------------------------------------------------------------

int32 RPGWandArt::MeasureCard(const FRPGWandCard& Card)
{
	using namespace RPGWandArtPrivate;
	const FCardLayout Layout = LayOut(Card);
	return CardPadding * 2 + Layout.HeaderHeight + 12 + Layout.AttackHeight + 6 + Layout.StatsHeight + (Layout.TraitsHeight > 0 ? Layout.TraitsHeight + 6 : 0);
}

void RPGWandArt::DrawCard(FRPGArtPainter& Painter, const FRPGWandCard& Card, const FRPGArtRect& Area)
{
	using namespace RPGWandArtPrivate;
	const FCardLayout Layout = LayOut(Card);
	const FLinearColor RarityColor = RPGArtColor::Rarity(Card.Look.Rarity);
	const int32 Left = Area.X + CardPadding;
	int32 Y = Area.Y + CardPadding;
	Painter.Tooltip(Area);

	// Picture, name and rarity.
	Painter.SpriteStretched(FName(*(TEXT("rarity_") + NameOf(Card.Look.Rarity))), Left, Y, 42, 42);
	DrawWand(Painter, Card.Look, Left + 1, Y + 1, 40);
	Painter.NineSlice(TEXT("cell_rim"), { Left - 1, Y - 1, 44, 44 }, 4, false, RarityColor);
	for (int32 Index = 0; Index < Layout.NameLines.Num(); ++Index)
	{
		Painter.Text(Layout.NameLines[Index], Left + CardNameLeft, Y + 3 + Index * LineHeight, ERPGPixelFont::Bold, RarityColor);
	}
	Painter.Text(NameOf(Card.Look.Rarity) + (Card.Look.IsMerged() ? TEXT(" merged wand") : TEXT(" wand")), Left + CardNameLeft,
		Y + 4 + Layout.NameLines.Num() * LineHeight, ERPGPixelFont::Text, RPGArtColor::Muted);
	Y += Layout.HeaderHeight;
	Painter.Divider(Area.CenterX(), Y + 2);
	Y += 12;

	// The attack.
	if (Card.Spell)
	{
		Painter.SpellIcon(*Card.Spell, Left, Y, 32);
	}
	Painter.Text(Card.AttackName, Left + CardAttackLeft, Y + 2, ERPGPixelFont::Bold, GetElementColor(Card.Look.Element));
	for (int32 Index = 0; Index < Layout.AttackLines.Num(); ++Index)
	{
		Painter.Text(Layout.AttackLines[Index], Left + CardAttackLeft, Y + 2 + (Index + 1) * LineHeight);
	}
	Y += Layout.AttackHeight + 6;

	// Three numbers side by side.
	const FString Values[3] = { FormatNumber(Card.Damage), FormatNumber(Card.ManaCost), FormatNumber(Card.Cooldown) + TEXT(" s") };
	const TCHAR* const Labels[3] = { TEXT("Damage"), TEXT("Mana"), TEXT("Cooldown") };
	const FLinearColor Colors[3] = { RPGArtColor::Red, RPGArtColor::Blue, RPGArtColor::Gold };
	for (int32 Index = 0; Index < 3; ++Index)
	{
		const int32 Middle = Left + CardTextWidth * (2 * Index + 1) / 6;
		Painter.Text(Values[Index], Middle, Y + 2, ERPGPixelFont::Bold, Colors[Index], ERPGTextAlign::Center);
		Painter.Text(Labels[Index], Middle, Y + 15, ERPGPixelFont::Text, RPGArtColor::Muted, ERPGTextAlign::Center);
	}
	Y += Layout.StatsHeight + 6;

	for (const TArray<FString>& Lines : Layout.TraitLines)
	{
		Painter.Sprite(TEXT("bullet"), Left, Y - 2);
		for (const FString& Line : Lines)
		{
			Painter.Text(Line, Left + 13, Y, ERPGPixelFont::Text, RPGArtColor::Key);
			Y += LineHeight;
		}
	}
}

// --- Crafting table --------------------------------------------------------------------------------------------------

FRPGTableLayout RPGWandArt::GetTableLayout(int32 X, int32 Y)
{
	constexpr int32 Socket = 64;
	constexpr int32 Circle = 132;
	const int32 SocketY = Y + (Circle - Socket) / 2;
	return { { X, SocketY, Socket, Socket }, { X + TableWidth - Socket, SocketY, Socket, Socket }, { X + (TableWidth - Circle) / 2, Y, Circle, Circle } };
}

void RPGWandArt::DrawTable(FRPGArtPainter& Painter, int32 X, int32 Y, const FRPGWandLook* FirstLook, const FRPGWandLook* SecondLook,
	const FRPGWandLook* Result, float Time)
{
	const FRPGTableLayout Layout = GetTableLayout(X, Y);
	const FRPGWandLook* const Looks[2] = { FirstLook, SecondLook };
	const FRPGArtRect Sockets[2] = { Layout.First, Layout.Second };
	const bool bBoth = FirstLook && SecondLook;

	for (int32 Index = 0; Index < 2; ++Index)
	{
		const FRPGArtRect& Socket = Sockets[Index];
		Painter.Sprite(TEXT("socket"), Socket.X, Socket.Y);
		if (Looks[Index])
		{
			DrawWand(Painter, *Looks[Index], Socket.X + 12, Socket.Y + 12, 40, 0.8f + 0.2f * FMath::Sin(Time * 2.f + Index));
		}
		else
		{
			Painter.Sprite(TEXT("wand_ghost"), Socket.X + 12, Socket.Y + 12);
		}
		// The arrows light up in the colour of the wand they come from.
		const FLinearColor ArrowTint = Looks[Index] ? FMath::Lerp(FLinearColor::White, GetElementColor(Looks[Index]->Element), 0.35f) : FLinearColor(0.35f, 0.35f, 0.4f, 1.f);
		const int32 ArrowX = Index == 0 ? Socket.Right() + 9 : Socket.X - 9 - 34;
		Painter.Sprite(Index == 0 ? TEXT("arrow_right") : TEXT("arrow_left"), ArrowX, Socket.Y + 23, ArrowTint);
	}

	const FRPGArtRect& Circle = Layout.Result;
	Painter.Sprite(TEXT("ritual_circle"), Circle.X, Circle.Y);
	if (bBoth)
	{
		const FLinearColor Mixed = FMath::Lerp(GetElementColor(FirstLook->Element), GetElementColor(SecondLook->Element), 0.5f + 0.5f * FMath::Sin(Time * 1.3f));
		Painter.Sprite(TEXT("ritual_glow"), Circle.X, Circle.Y, Mixed.CopyWithNewOpacity(0.55f + 0.15f * FMath::Sin(Time * 3.f)));
		static const FName Flames[4] = { TEXT("ritual_flame_0"), TEXT("ritual_flame_1"), TEXT("ritual_flame_2"), TEXT("ritual_flame_3") };
		const int32 Frame = FMath::FloorToInt32(Time * 9.f);
		if (Result)
		{
			// Two low fires beside the wand.
			for (int32 Side = 0; Side < 2; ++Side)
			{
				Painter.Sprite(Flames[(Frame + Side * 2) & 3], Circle.CenterX() - 20 + (Side == 0 ? -34 : 34), Circle.Y + 50, FLinearColor(1.f, 1.f, 1.f, 0.6f));
			}
		}
		else
		{
			Painter.Sprite(Flames[Frame & 3], Circle.CenterX() - 20, Circle.Y + 36);
		}
	}
	if (Result)
	{
		DrawWand(Painter, *Result, Circle.CenterX() - 40, Circle.Y + 26, 80, 0.85f + 0.15f * FMath::Sin(Time * 2.6f));
	}
}
