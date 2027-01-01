// Plays one attack with the real code of Source/RPG/FX and writes every quad and light of some moments. See Tools/FX/bench.py.
//     bench <scene> <moment in seconds> ...

#include "Crafting/RPGWandFX.h"
#include "FX/RPGFXBlades.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "Magic/RPGMeleeFX.h"
#include "Magic/RPGSpellFXManager.h"

// How the game plays a cut that a hand leads, and a lunge. With BENCH_OLD for sources from before the crescents.
#ifdef BENCH_OLD
#define BENCH_CUT(...)
#define BENCH_LUNGE(Start, End, Width, Look) RPGMeleeFX::Streak(&World, Start, End, Width, Look)
#else
#define BENCH_CUT(Seconds, Reach, Arc, bBack, Style, Look) At(Seconds, [=] { RPGMeleeFX::Crescent(&World, Mage, Way, Reach, Arc, bBack, Style); })
#define BENCH_LUNGE(Start, End, Width, Look) RPGMeleeFX::Streak(&World, Start, End, Width, Look, ERPGBlowWeight::Finisher)
#endif

namespace
{
	UWorld World;
	ARPGFXField* Field = nullptr;
	ARPGSpellFXManager* FX = nullptr;
	const FVector Mage(0.0, 0.0, 90.0);
	/** Where most victims stand: to the right of the player and a little up the screen. */
	FVector Way = FVector(0.25, 1.0, 0.0).GetSafeNormal();

	std::vector<std::pair<float, std::function<void()>>> Later;
	std::function<void(float)> EveryFrame;
	void At(float Seconds, std::function<void()> Do) { Later.emplace_back(Seconds, Do); }

	/** What the camera would be asked to draw this frame. */
	void Dump(float Moment)
	{
		std::printf("frame %f\n", Moment);
		for (UInstancedStaticMeshComponent* Mesh : BenchMeshes())
		{
			const UMaterialInstanceDynamic* Material = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(0));
			for (int32 Index = 0; Index < Mesh->Instances.Num(); ++Index)
			{
				const FTransform& T = Mesh->Instances[Index];
				if (T.Scale.X == 0.0)
				{
					continue;
				}
				const FVector X = T.Rotation.RotateVector(FVector(T.Scale.X * 100.0, 0, 0)), Y = T.Rotation.RotateVector(FVector(0, T.Scale.Y * 100.0, 0));
				std::printf("quad %ls %ls %d %.2f %.2f %.2f %.3f %.3f %.3f %.3f %.3f %.3f", Material->Name.c_str(), Material->Sheet.c_str(), Mesh->Priority,
					T.Location.X, T.Location.Y, T.Location.Z, X.X, X.Y, X.Z, Y.X, Y.Y, Y.Z);
				for (int32 Item = 0; Item < Mesh->Floats; ++Item)
				{
					std::printf(" %.3f", Mesh->Custom[Index * Mesh->Floats + Item]);
				}
				std::printf("\n");
			}
		}
		for (UPointLightComponent* Light : BenchLights())
		{
			if (Light->bVisible && Light->Intensity > 0.f)
			{
				const FVector P = Light->GetComponentLocation();
				std::printf("light %.1f %.1f %.1f %.3f %.3f %.3f %.2f %.1f %d\n", P.X, P.Y, P.Z, Light->Color.R, Light->Color.G, Light->Color.B, Light->Intensity, Light->Radius, Light->bShadows ? 1 : 0);
			}
		}
	}

	FRPGBlowLook MakeBlow(ERPGBlowKind Kind, ERPGBlowWeight Weight)
	{
		FRPGBlowLook Blow;
		Blow.Kind = Kind;
		Blow.Weight = Weight;
		Blow.Way = Way;
		return Blow;
	}

	void Strike(const FVector& Place, ERPGBlowKind Kind, ERPGBlowWeight Weight, const FRPGFXLook& Look)
	{
		RPGFX::Struck(*Field, Place, MakeBlow(Kind, Weight), Look, false);
	}

	/** A blade in a hand, as URPGBladeTrailComponent follows it. Angles are seen from above, from the way of the blow. */
	void Swing(float Begin, float Seconds, float From, float To, float Length, float High, float Low, const FRPGTrailStyle& Whole)
	{
		FRPGTrailStyle Style = Whole;
#ifndef BENCH_OLD
		// As in URPGMeleeComponent::FollowWeapon
		Style.Life *= 0.55f;
		Style.Width *= 0.6f;
#endif
		struct FHand { FVector Hilt, Tip; bool bKnown = false; };
		auto Hand = std::make_shared<FHand>();
		auto Older = EveryFrame;
		EveryFrame = [=](float Now)
		{
			if (Older)
			{
				Older(Now);
			}
			if (Now < Begin || Now > Begin + Seconds)
			{
				return;
			}
			const double Share = (Now - Begin) / Seconds;
			const double Eased = Share * Share * (3.0 - 2.0 * Share);
			const FVector Out = Way.RotateAngleAxis(FMath::Lerp(From, To, static_cast<float>(Eased)), FVector::UpVector);
			FHand Fresh;
			Fresh.Hilt = FVector(Mage.X, Mage.Y, FMath::Lerp(High, Low, static_cast<float>(Eased)) * 0.5 + 40.0) + Out * 45.0;
			Fresh.Tip = FVector(Mage.X, Mage.Y, FMath::Lerp(High, Low, static_cast<float>(Eased))) + Out * (45.0 + Length);
			Fresh.bKnown = true;
			if (Hand->bKnown)
			{
				RPGFX::TrailStep(*Field, Hand->Hilt, Hand->Tip, Fresh.Hilt, Fresh.Tip, Style);
			}
			*Hand = Fresh;
		};
	}

	/** A shot of the staff from the player to Distance, with everything around it. */
	void Shoot(const FRPGFXLook& Look, float Body, float Speed, float Distance, float Blast, float Cast)
	{
		const FVector Muzzle = Mage + Way * 55.0 + FVector(0.0, 0.0, 20.0);
		if (Cast > 0.f)
		{
			At(0.f, [=] { FX->BeginCast(Muzzle, Look, Cast, 1.f); });
		}
		At(Cast, [=] { FX->CastFlash(Muzzle, Way, Look, Blast > 100.f ? 1.3f : 0.8f); });
		USceneComponent* Shot = new USceneComponent;
		Shot->Outer = new AActor;
		Shot->Relative = Muzzle;
		Shot->Turned = Way.Rotation();
		At(Cast, [=] { FX->AttachProjectile(Shot, Look, Body); FX->AttachLight(Shot, Look.LightColor(), Blast > 100.f ? 240.f : 45.f, Blast > 100.f ? 1100.f : 500.f); });
		const float Lands = Cast + Distance / Speed;
		auto Older = EveryFrame;
		EveryFrame = [=](float Now)
		{
			if (Older)
			{
				Older(Now);
			}
			if (Now >= Cast)
			{
				Shot->Relative = Muzzle + Way * FMath::Min(Distance, (Now - Cast) * Speed);
			}
		};
		At(Lands, [=]
		{
			FX->Detach(Shot);
			FX->ReleaseLight(Shot);
			Shot->bGone = true;
			const FVector Place = Muzzle + Way * Distance;
			FX->Explosion(Place, Blast, Look, 1.f);
			RPGFX::Hit(*Field, Place, Way, Look, false);
		});
	}

	FRPGFXLook Elements(const std::string& Name)
	{
		const char* const Names[] = { "arcane", "fire", "frost", "lightning", "nature", "void", "physical" };
		for (int32 Index = 0; Index < 7; ++Index)
		{
			if (Name.find(Names[Index]) != std::string::npos)
			{
				return FRPGFXLook(static_cast<ERPGElement>(Index));
			}
		}
		return FRPGFXLook(ERPGElement::Physical);
	}

	bool Stage(const std::string& Name)
	{
		const FRPGFXLook Look = Elements(Name);
		const FRPGFXLook Steel(ERPGElement::Physical);
		const auto Begins = [&Name](const char* Text) { return Name.rfind(Text, 0) == 0; };
		if (Begins("quick-"))
		{
			Shoot(Look, 24.f, 3000.f, 400.f, 42.f, 0.f);
		}
		else if (Begins("burst-"))
		{
			Shoot(Look, 36.8f, 2300.f, 350.f, 115.f, 0.12f);
		}
		else if (Begins("blast-"))
		{
			Shoot(Look, 60.f, 1500.f, 300.f, 230.f, 0.2f);
		}
		else if (Begins("nova-"))
		{
			At(0.f, [=] { RPGFX::FrostNova(*Field, Mage, 300.f, Look); });
		}
		else if (Begins("bolt-"))
		{
			At(0.f, [=] { RPGFX::Lightning(*Field, Mage + Way * 50.0 + FVector(0.0, 0.0, 30.0), Mage + Way * 520.0, Look, 11.f); });
		}
		else if (Begins("beam-"))
		{
			At(0.f, [=] { RPGFX::Beam(*Field, Mage + Way * 50.0 + FVector(0.0, 0.0, 20.0), Mage + Way * 560.0, Look, 45.f, 0.35f); });
		}
		else if (Begins("rift-"))
		{
			AActor* Host = new AActor;
			USceneComponent* Core = new USceneComponent;
			USceneComponent* Ground = new USceneComponent;
			Core->Outer = Ground->Outer = Host;
			Core->Relative = FVector(Way * 330.0) + FVector(0.0, 0.0, 95.0);
			Ground->Relative = FVector(Way * 330.0);
			At(0.f, [=] { FX->AttachRift(Core, Ground, Look, 230.f); FX->AttachLight(Core, Look.LightColor(), 420.f, 690.f); RPGFX::Shockwave(*Field, Ground->Relative, 230.f, Look, 0.4f); });
			for (int32 Pulse = 0; Pulse < 4; ++Pulse)
			{
				At(0.1f + 0.4f * Pulse, [=] { RPGFX::Gather(*Field, Core->Relative, Look, 230.f, 5, 0.32f); });
			}
		}
		else if (Begins("eruption-"))
		{
			At(0.f, [=] { RPGWandFX::Eruption(&World, Way * 260.0, 110.f, Look, 0.f); });
		}
		else if (Begins("impact-"))
		{
			At(0.f, [=] { RPGMeleeFX::Impact(&World, Way * 180.0, 170.f, Look, 1.f, Look.Element != ERPGElement::Physical); });
		}
		else if (Begins("slam-"))
		{
			At(0.f, [=] { RPGFX::Slam(*Field, Way * 200.0, 200.f, Look.Element); });
		}
		else if (Begins("crash-"))
		{
			At(0.f, [=] { RPGFX::Crash(*Field, Way * 200.0, 130.f, Look.Element); });
		}
		else if (Begins("warrior-sweep"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Name.size() > 14 ? Look : Steel, ERPGWeaponFamily::Greatsword, ERPGBlowWeight::Medium);
			Swing(0.02f, 0.2f, -95.f, 95.f, 165.f, 130.f, 60.f, Style);
			BENCH_CUT(0.13f, 235.f, 150.f, false, Style, Name.size() > 14 ? Look : Steel);
			At(0.13f, [=] { Strike(Mage + Way * 190.0, ERPGBlowKind::Cut, ERPGBlowWeight::Medium, Name.size() > 14 ? Look : Steel); });
		}
		else if (Begins("warrior-finisher"))
		{
			const FRPGFXLook Mine = Name.size() > 17 ? Look : Steel;
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Mine, ERPGWeaponFamily::Greatsword, ERPGBlowWeight::Finisher);
			auto Older = EveryFrame;
			auto Hilt = std::make_shared<FVector>(FVector::ZeroVector);
			auto Tip = std::make_shared<FVector>(FVector::ZeroVector);
			EveryFrame = [=](float Now)
			{
				if (Now < 0.12f || Now > 0.3f)
				{
					return;
				}
				const double Angle = FMath::DegreesToRadians(FMath::Lerp(140.0, -12.0, FMath::Pow((Now - 0.12) / 0.18, 1.6)));
				const FVector Out = Way * std::cos(Angle) + FVector::UpVector * std::sin(Angle);
				const FVector NewHilt = Mage + FVector(0, 0, 20) + Out * 40.0, NewTip = Mage + FVector(0, 0, 20) + Out * 205.0;
				if (!Tip->IsNearlyZero())
				{
					RPGFX::TrailStep(*Field, *Hilt, *Tip, NewHilt, NewTip, Style);
				}
				*Hilt = NewHilt;
				*Tip = NewTip;
			};
			At(0.3f, [=]
			{
				RPGMeleeFX::Impact(&World, Way * 150.0, 150.f, Mine, 1.2f, Mine.Element != ERPGElement::Physical);
				Field->FlashLight(Way * 150.0 + FVector(0.0, 0.0, 80.0), Mine.LightColor(), 300.f, 600.f, 0.25f);
				RPGMeleeFX::Split(&World, Way * 240.0, Way, 430.f, 120.f, Mine);
				Strike(Mage + Way * 170.0, ERPGBlowKind::Slam, ERPGBlowWeight::Finisher, Mine);
			});
		}
		else if (Begins("guardian-cut"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Steel, ERPGWeaponFamily::SwordShield, ERPGBlowWeight::Medium);
			Swing(0.02f, 0.15f, 80.f, -80.f, 125.f, 110.f, 70.f, Style);
			BENCH_CUT(0.1f, 190.f, 120.f, true, Style, Steel);
			At(0.1f, [=] { Strike(Mage + Way * 150.0, ERPGBlowKind::Cut, ERPGBlowWeight::Medium, Steel); });
		}
		else if (Begins("guardian-bash"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Steel, ERPGWeaponFamily::SwordShield, ERPGBlowWeight::Heavy);
			At(0.05f, [=] { RPGMeleeFX::Blow(&World, ERPGBlowKind::Bash, Mage, Way, 160.f, 95.f, false, Style); Strike(Mage + Way * 130.0, ERPGBlowKind::Bash, ERPGBlowWeight::Heavy, Steel); });
		}
		else if (Begins("guardian-finisher"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Steel, ERPGWeaponFamily::SwordShield, ERPGBlowWeight::Finisher);
			At(0.05f, [=] { RPGMeleeFX::Blow(&World, ERPGBlowKind::Stab, Mage, Way, 265.f, 32.f, false, Style); Strike(Mage + Way * 210.0, ERPGBlowKind::Stab, ERPGBlowWeight::Finisher, Steel); });
		}
		else if (Begins("guardian-guard"))
		{
			auto Handle = std::make_shared<FRPGFXHandle>();
			EveryFrame = [=](float Now) { RPGMeleeFX::HoldGuard(&World, *Handle, Mage, Way, Steel, Now > 0.35f ? FMath::Max(0.f, 1.f - (Now - 0.35f) * 3.f) : 0.f); };
			At(0.35f, [=] { RPGMeleeFX::Block(&World, Mage + Way * 95.0, Way, Steel, true); });
		}
		else if (Begins("assassin-cuts"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Steel, ERPGWeaponFamily::Dagger, ERPGBlowWeight::Light);
			Swing(0.f, 0.08f, -75.f, 70.f, 90.f, 120.f, 60.f, Style);
			Swing(0.08f, 0.08f, 75.f, -70.f, 90.f, 110.f, 70.f, Style);
			BENCH_CUT(0.04f, 160.f, 105.f, false, Style, Steel);
			BENCH_CUT(0.12f, 160.f, 105.f, true, Style, Steel);
			At(0.05f, [=] { Strike(Mage + Way * 125.0, ERPGBlowKind::Cut, ERPGBlowWeight::Light, Steel); });
			At(0.13f, [=] { Strike(Mage + Way * 125.0, ERPGBlowKind::Cut, ERPGBlowWeight::Light, Steel); });
		}
		else if (Begins("assassin-finisher"))
		{
			At(0.05f, [=] { BENCH_LUNGE(Mage, Mage + Way * 400.0, 70.f, Steel); });
			At(0.14f, [=] { Strike(Mage + Way * 260.0, ERPGBlowKind::Stab, ERPGBlowWeight::Finisher, Steel); });
			At(0.17f, [=] { RPGMeleeFX::Stitches(&World, Mage, Mage + Way * 400.0, Steel); });
		}
		else if (Begins("assassin-spin"))
		{
			const FRPGTrailStyle Style = RPGMeleeFX::MakeStyle(Steel, ERPGWeaponFamily::Dagger, ERPGBlowWeight::Medium);
			At(0.03f, [=] { RPGMeleeFX::Blow(&World, ERPGBlowKind::Spin, Mage, Way, 185.f, 360.f, false, Style); });
			At(0.1f, [=] { Strike(Mage + Way * 150.0, ERPGBlowKind::Spin, ERPGBlowWeight::Medium, Steel); });
		}
		else if (Begins("enemy-cut"))
		{
			At(0.02f, [=] { RPGFX::Cut(*Field, Way * 300.0, Way * 120.0, 110.f, ERPGElement::Physical); });
		}
		else
		{
			return false;
		}
		return true;
	}
}

int main(int Count, char** Words)
{
	FMath::RandInit(7);
	World.Player = new APlayerController;
	World.Player->PlayerCameraManager = new APlayerCameraManager;
	// The camera of the courtyard, as far away as it makes a man 110 of 1080 rows tall.
	const FRotator View(-33.0, 0.0, 0.0);
	World.Player->PlayerCameraManager->Look = View;
	World.Player->PlayerCameraManager->Place = Mage + FVector(70.0, 170.0, -40.0) - View.Vector() * 2960.0;
	World.Player->Pawn = new APawn;
	World.Player->Pawn->RootComponent->Relative = Mage;
	Field = ARPGFXField::Get(&World);
	FX = ARPGSpellFXManager::Get(&World);
	if (Count < 2 || !Stage(Words[1]))
	{
		std::fprintf(stderr, "No such scene\n");
		return 1;
	}
	std::vector<float> Moments;
	for (int32 Index = 2; Index < Count; ++Index)
	{
		Moments.push_back(static_cast<float>(std::atof(Words[Index])));
	}
	constexpr float Step = 1.f / 60.f;
	size_t Next = 0;
	int32 Most = 0, MostLights = 0;
	for (float Now = 0.f; Next < Moments.size() && Now < 6.f; Now += Step)
	{
		for (auto& Item : Later)
		{
			if (Item.second && Item.first <= Now + 1.e-4f)
			{
				const auto Do = Item.second;
				Item.second = nullptr;
				Do();
			}
		}
		if (EveryFrame)
		{
			EveryFrame(Now);
		}
		World.Seconds = Now;
		FX->Tick(Step);
		Field->Tick(Step);
		int32 Alive = 0, Lit = 0;
		for (UInstancedStaticMeshComponent* Mesh : BenchMeshes())
		{
			for (const FTransform& T : Mesh->Instances)
			{
				Alive += T.Scale.X != 0.0;
			}
		}
		for (UPointLightComponent* Light : BenchLights())
		{
			Lit += Light->bVisible;
		}
		Most = FMath::Max(Most, Alive);
		MostLights = FMath::Max(MostLights, Lit);
		while (Next < Moments.size() && Now + Step > Moments[Next] - 1.e-4f)
		{
			Dump(Moments[Next++]);
		}
	}
	std::printf("most %d %d\n", Most, MostLights);
	return 0;
}
