#include "Enemies/RPGEnemyTelegraphComponent.h"

#include "Components/StaticMeshComponent.h"
#include "Enemies/RPGEnemyCharacter.h"
#include "Engine/StaticMesh.h"
#include "FX/RPGBladeTrailComponent.h"
#include "FX/RPGFXBlow.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Actor.h"
#include "RPG.h"

namespace RPGEnemyTelegraph
{
	constexpr float BorderWidth = 9.f;
	const FLinearColor DangerColor(1.f, 0.08f, 0.03f);
	/** The blow lands in the same frame in which the warning ends, give or take one long frame. */
	constexpr float StrikeTolerance = 0.06f;
	/** Wider lanes are charges, narrower ones only show where a shot will go. */
	constexpr float ChargeHalfWidth = 32.f;
	/** Smaller circles around a boss only say that something is coming. */
	constexpr float SlamRadius = 250.f;
	/** The animation swings in the last part of the wind-up and a little beyond the blow. Seconds. */
	constexpr float SwingBefore = 0.14f;
	constexpr float SwingAfter = 0.12f;
	/** Of a weapon in the hand of someone of ordinary size, in cm. */
	constexpr float WeaponLength = 92.f;
}

URPGEnemyTelegraphComponent::URPGEnemyTelegraphComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	SetUsingAbsoluteLocation(true);
	SetUsingAbsoluteRotation(true);
	SetUsingAbsoluteScale(true);
}

void URPGEnemyTelegraphComponent::ShowCircle(const FVector& Center, float Radius, float Duration, const FLinearColor& Color)
{
	bLane = false;
	Extent = FVector2D(Radius * 2.f, Radius * 2.f);
	Place(Center, FVector::ForwardVector);
	Show(ERPGEnemyShape::Cylinder, Duration, Color);
}

void URPGEnemyTelegraphComponent::ShowLane(const FVector& Start, const FVector& Direction, float Length, float HalfWidth, float Duration, const FLinearColor& Color)
{
	bLane = true;
	Extent = FVector2D(Length, HalfWidth * 2.f);
	Place(Start, Direction);
	Show(ERPGEnemyShape::Cube, Duration, Color);
}

void URPGEnemyTelegraphComponent::ShowNothing(float Duration)
{
	HideTelegraph();
	bQuiet = true;
	Elapsed = 0.f;
	FillDuration = FMath::Max(0.05f, Duration);
	SetComponentTickEnabled(true);
}

void URPGEnemyTelegraphComponent::SetEarthen()
{
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (FRPGFXSprite* Sprite = Field && Mark.Index != INDEX_NONE ? Field->Find(Mark) : nullptr)
	{
		Sprite->SetRamps(ERPGFXRamp::Bark, ERPGFXRamp::Bark);
		Sprite->Glow = 0.75f;
	}
}

void URPGEnemyTelegraphComponent::Place(const FVector& Location, const FVector& Direction)
{
	SetWorldLocationAndRotation(Location, FRotator(0.0, Direction.Rotation().Yaw, 0.0));
	if (Mark.Index != INDEX_NONE)
	{
		if (ARPGFXField* Field = ARPGFXField::Get(this))
		{
			UpdateMark(*Field);
		}
	}
}

bool URPGEnemyTelegraphComponent::IsBossOwner() const
{
	const ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(GetOwner());
	return Enemy && Enemy->IsBoss();
}

void URPGEnemyTelegraphComponent::ShowMark(ARPGFXField& Field, float Duration)
{
	Field.Release(Mark);
	Field.Release(Rune, 0.1f);

	FRPGFXSprite Sprite;
	Sprite.Sheet = ERPGFXSheet::Telegraph;
	Sprite.SetFrames(static_cast<int32>(bLane ? ERPGFXMark::Lane : ERPGFXMark::Circle), 1);
	// Always the same warning red, whoever attacks.
	Sprite.SetRamps(ERPGFXRamp::Danger, ERPGFXRamp::Danger);
	Sprite.SizeStart = Sprite.SizeEnd = FVector2f(Extent);
	Sprite.bFlat = true;
	Sprite.Lifetime = 0.f;
	Sprite.FadeIn = 0.07f;
	Sprite.Glow = 1.1f;
	Sprite.Cover = 0.75f;
	Sprite.Importance = ERPGFXImportance::Key;
	// Gone as soon as the attacker is.
	Sprite.Follow = this;
	Mark = Field.Spawn(Sprite);

	if (IsBossOwner() && !bLane && Extent.X * 0.5 <= RPGEnemyTelegraph::SlamRadius)
	{
		const ARPGEnemyCharacter* Boss = Cast<ARPGEnemyCharacter>(GetOwner());
		const ERPGFXRamp Ramp = RPGFX::GetHostileRamp(Boss->GetRow().Element);
		FRPGFXSprite Crown;
		Crown.Sheet = ERPGFXSheet::Runes;
		Crown.SetFrames(3, 1);
		Crown.SetRamps(Ramp, Ramp);
		Crown.SetSize(static_cast<float>(Extent.X) * 2.1f);
		Crown.bFlat = true;
		Crown.RollSpeed = -35.f;
		Crown.Lifetime = 0.f;
		Crown.FadeIn = 0.1f;
		Crown.ProgressStart = 0.f;
		Crown.ProgressTime = FMath::Max(0.1f, Duration * 0.75f);
		Crown.Glow = 1.2f;
		Crown.Cover = 0.45f;
		Crown.Importance = ERPGFXImportance::Key;
		Crown.Follow = this;
		Rune = Field.Spawn(Crown);
	}

	Elapsed = 0.f;
	bSwingSeen = false;
	bTrailed = false;
	FillDuration = FMath::Max(0.05f, Duration);
	UpdateMark(Field);
	SetComponentTickEnabled(true);
}

void URPGEnemyTelegraphComponent::UpdateMark(ARPGFXField& Field)
{
	if (FRPGFXSprite* Sprite = Field.Find(Mark))
	{
		const FVector Direction = GetForwardVector();
		Sprite->Location = bLane ? Direction * (Extent.X * 0.5) : FVector::ZeroVector;
		Sprite->Heading = Direction;
		Sprite->ProgressStart = Sprite->ProgressEnd = FMath::Clamp(Elapsed / FillDuration, 0.02f, 0.999f);
	}
}

void URPGEnemyTelegraphComponent::PlayStrike(ARPGFXField& Field) const
{
	const ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(GetOwner());
	if (!Enemy)
	{
		// Hazards play their own strike.
		return;
	}

	const ERPGElement Element = Enemy->GetRow().Element;
	const float HalfWidth = static_cast<float>(Extent.Y) * 0.5f;
	const FVector Center = GetComponentLocation();
	if (bLane)
	{
		if (HalfWidth > RPGEnemyTelegraph::ChargeHalfWidth)
		{
			Field.Attach(Enemy->GetRootComponent(), ERPGFXBody::Rush, FRPGFXLook(Element), HalfWidth * 1.7f);
		}
	}
	else if (!Enemy->IsBoss())
	{
		const FVector Body = Enemy->GetActorLocation();
		RPGFX::Cut(Field, FVector(Body.X, Body.Y, Center.Z), Center, HalfWidth, Element, bTrailed);
	}
	else if (HalfWidth > RPGEnemyTelegraph::SlamRadius)
	{
		RPGFX::Slam(Field, Center, HalfWidth, Element);
	}
}

void URPGEnemyTelegraphComponent::Show(ERPGEnemyShape Shape, float Duration, const FLinearColor& Color)
{
	bQuiet = false;
	ARPGFXField* Field = ARPGFXField::Get(this);
	if (Field && Field->HasArt())
	{
		ShowMark(*Field, Duration);
		return;
	}

	if (!Border)
	{
		Border = RPGEnemyCombat::AddShape(GetOwner(), this, Shape, RPGEnemyTelegraph::DangerColor);
		Background = RPGEnemyCombat::AddShape(GetOwner(), this, Shape, Color);
		Fill = RPGEnemyCombat::AddShape(GetOwner(), this, Shape, Color);
	}

	UStaticMesh* ShapeMesh = RPGEnemyCombat::LoadShape(Shape);
	Border->SetStaticMesh(ShapeMesh);
	Background->SetStaticMesh(ShapeMesh);
	Fill->SetStaticMesh(ShapeMesh);

	// The dark background keeps the fill readable on ground of the same colour.
	RPGEnemyCombat::SetShapeColor(Background, FLinearColor(Color.R * 0.1f + 0.05f, Color.G * 0.1f, Color.B * 0.1f));
	RPGEnemyCombat::SetShapeColor(Fill, Color);

	// Engine shapes are 100 cm wide. Layers are stacked to avoid z-fighting.
	const FVector2D Inner = Extent - FVector2D(RPGEnemyTelegraph::BorderWidth * 2.f);
	const double CenterX = bLane ? Extent.X * 0.5 : 0.0;
	Border->SetRelativeLocation(FVector(CenterX, 0.0, 1.0));
	Border->SetRelativeScale3D(FVector(Extent.X / 100.0, Extent.Y / 100.0, 0.02));
	Background->SetRelativeLocation(FVector(CenterX, 0.0, 2.5));
	Background->SetRelativeScale3D(FVector(FMath::Max(Inner.X, 1.0) / 100.0, FMath::Max(Inner.Y, 1.0) / 100.0, 0.02));

	Elapsed = 0.f;
	FillDuration = FMath::Max(0.05f, Duration);
	UpdateFill();
	SetVisibility(true, true);
	SetComponentTickEnabled(true);
}

void URPGEnemyTelegraphComponent::UpdateFill()
{
	if (!Fill)
	{
		// Drawn with sprites, and there was no room for this one.
		return;
	}
	const double Alpha = FMath::Clamp(Elapsed / FillDuration, 0.02f, 1.f);
	const FVector2D Inner = Extent - FVector2D(RPGEnemyTelegraph::BorderWidth * 2.f);
	const double SizeX = FMath::Max(Inner.X * Alpha, 1.0);
	const double SizeY = FMath::Max(bLane ? Inner.Y : Inner.Y * Alpha, 1.0);
	Fill->SetRelativeLocation(FVector(bLane ? RPGEnemyTelegraph::BorderWidth + SizeX * 0.5 : 0.0, 0.0, 4.0));
	Fill->SetRelativeScale3D(FVector(SizeX / 100.0, SizeY / 100.0, 0.02));
}

void URPGEnemyTelegraphComponent::HideTelegraph()
{
	if (Mark.Index != INDEX_NONE)
	{
		if (ARPGFXField* Field = ARPGFXField::Get(this))
		{
			const bool bStruck = Elapsed >= FillDuration - RPGEnemyTelegraph::StrikeTolerance;
			// The outline flares up when it was meant, and just goes out when the attacker was interrupted.
			if (FRPGFXSprite* Sprite = bStruck ? Field->Find(Mark) : nullptr)
			{
				Sprite->Glow = 2.f;
			}
			Field->Release(Mark, bStruck ? 0.14f : 0.06f);
			Field->Release(Rune, 0.25f);
			if (bStruck)
			{
				PlayStrike(*Field);
			}
			else
			{
				const ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(GetOwner());
				UE_CLOG(RPGCombatTrace::IsOn() && Enemy && Enemy->IsEnemyAlive(), LogRPG, Display, TEXT("Combat: the blow of %s is broken off"), *Enemy->GetRow().Id.ToString());
				URPGBladeTrailComponent* Trail = bTrailed ? GetOwner()->FindComponentByClass<URPGBladeTrailComponent>() : nullptr;
				if (Trail)
				{
					Trail->Stop();
				}
			}
		}
		Mark = FRPGFXHandle();
	}
	if (Border)
	{
		SetVisibility(false, true);
	}
	SetComponentTickEnabled(false);
}

void URPGEnemyTelegraphComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	Elapsed += DeltaTime;
	if (Elapsed > FillDuration + 0.08f)
	{
		HideTelegraph();
		return;
	}
	if (Mark.Index != INDEX_NONE)
	{
		if (ARPGFXField* Field = ARPGFXField::Get(this))
		{
			UpdateMark(*Field);
		}
		WatchSwing();
		return;
	}
	if (!bQuiet)
	{
		UpdateFill();
	}
}

void URPGEnemyTelegraphComponent::WatchSwing()
{
	using namespace RPGEnemyTelegraph;
	const ARPGEnemyCharacter* Enemy = Cast<ARPGEnemyCharacter>(GetOwner());
	if (bSwingSeen || bLane || !Enemy || Enemy->IsBoss() || Elapsed < FillDuration - SwingBefore)
	{
		return;
	}
	bSwingSeen = true;
	FRPGTrailPlan Plan;
	Plan.Style = RPGFX::MakeHostileStyle(Enemy->GetRow().Element);
	Plan.Length = WeaponLength * FMath::Max(0.5f, Enemy->GetRow().Scale);
	Plan.Seconds = FMath::Max(0.f, FillDuration - Elapsed) + SwingAfter;
	bTrailed = URPGBladeTrailComponent::FindOrAdd(*GetOwner())->Begin(Plan);
}
