#include "Enemies/RPGChoir.h"

#include "Core/RPGEventSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGVisualComponent.h"
#include "Enemies/RPGEnemyHazard.h"
#include "Engine/World.h"
#include "FX/RPGFXEffects.h"
#include "FX/RPGFXField.h"
#include "GameFramework/Pawn.h"
#include "RPG.h"

namespace RPGChoirTuning
{
	constexpr int32 Heads = 3;
	constexpr float FirstSong = 4.5f;
	constexpr float SongEvery = 15.f;
	/** The tune is sung once. */
	constexpr float NoteSeconds = 0.95f;
	constexpr float SongWindup = Heads * NoteSeconds + 0.35f;
	/** Then it has to be answered, while the robe turns this many degrees in a second. */
	constexpr float AnswerSeconds = 11.f;
	constexpr float TurnSpeed = 62.f;
	/** A head looks at the player when it is at most this many degrees off. */
	constexpr float Facing = 48.f;
	constexpr float LostPerWrongNote = 0.5f;
	constexpr float SongArmor = 0.4f;
	constexpr float BreakDaze = 5.f;
	constexpr float BreakShare = 0.09f;

	constexpr float FinaleWindup = 1.3f;
	constexpr float RingEvery = 1.05f;
	constexpr float RingStart = 80.f;
	constexpr float RingReach = 1000.f;
	constexpr float RingSpeed = 620.f;
	constexpr float FinaleRecover = 1.4f;

	constexpr float VerseWindup = 1.1f;
	constexpr float VerseGap = 0.75f;
	constexpr float VerseLength = 880.f;
	constexpr float VerseHalfWidth = 62.f;
	constexpr float VerseRange = 700.f;

	constexpr float BreathWindup = 1.9f;
	constexpr float BreathRadius = 290.f;
	constexpr float BreathRange = 430.f;
	/** They breathe in for this share of the wind-up. What is left is enough to walk out of the circle. */
	constexpr float InhaleShare = 0.42f;
	constexpr float InhalePull = 0.42f;
	constexpr float InhaleReach = 620.f;

	const FName MouthBones[Heads] = { TEXT("jaw"), TEXT("jaw2"), TEXT("jaw3") };
	/** One clip for each of them, in which it sings and the others hum. */
	const FName NoteClips[Heads] = { TEXT("Sleep"), TEXT("Heft"), TEXT("Show") };
	const FName NoteCues[Heads] = { TEXT("ChoirNote1"), TEXT("ChoirNote2"), TEXT("ChoirNote3") };
	const ERPGFXRamp NoteRamps[Heads] = { ERPGFXRamp::Danger, ERPGFXRamp::Lightning, ERPGFXRamp::Nature };
	const ERPGElement NoteElements[Heads] = { ERPGElement::Physical, ERPGElement::Lightning, ERPGElement::Nature };
	const FLinearColor NoteColors[Heads] = { FLinearColor(1.f, 0.14f, 0.10f), FLinearColor(0.16f, 0.40f, 1.f), FLinearColor(0.20f, 1.f, 0.32f) };

	ARPGFXField* GetField(const UObject* WorldContext)
	{
		ARPGFXField* Field = ARPGFXField::Get(WorldContext);
		return Field && Field->HasArt() ? Field : nullptr;
	}

	FRPGFXLook GetLook(int32 Head)
	{
		return FRPGFXLook(NoteElements[Head], NoteElements[Head] == ERPGElement::Physical ? FLinearColor(1.f, 0.22f, 0.16f) : FRPGFXLook::ElementColor(NoteElements[Head]));
	}

	/** A light of one frame in the colour of a note. */
	void Gleam(ARPGFXField& Field, const FVector& Where, int32 Head, float Size, float Opacity)
	{
		FRPGFXSprite Light;
		Light.Sheet = ERPGFXSheet::Glow;
		Light.SetRamps(NoteRamps[Head], NoteRamps[Head]);
		Light.Location = Where;
		Light.SetSize(Size);
		Light.Lifetime = 0.08f;
		Light.FadeOut = 0.04f;
		Light.Opacity = Opacity;
		Light.Glow = 1.7f;
		Light.Cover = 0.f;
		Light.Pull = 70.f;
		Light.Importance = ERPGFXImportance::Key;
		Field.Spawn(Light);
	}
}

// --- Heads -----------------------------------------------------------------------------------------------------------

FVector ARPGChoir::GetMouth(int32 Head) const
{
	const FVector Fallback = GetActorLocation() + FRotator(0.0, GetActorRotation().Yaw - 120.0 * Head, 0.0).Vector() * 42.0 + FVector(0.0, 0.0, 55.0);
	return RPGEnemyCombat::GetBonePlace(Visual, RPGChoirTuning::MouthBones[Head], Fallback);
}

float ARPGChoir::GetHeadYaw(int32 Head) const
{
	const FVector Way = (GetMouth(Head) - GetActorLocation()).GetSafeNormal2D();
	return static_cast<float>((Way.IsNearlyZero() ? GetActorForwardVector() : Way).Rotation().Yaw);
}

int32 ARPGChoir::FindFacing() const
{
	const float Player = static_cast<float>(GetTargetDirection().Rotation().Yaw);
	for (int32 Head = 0; Head < RPGChoirTuning::Heads; ++Head)
	{
		if (FMath::Abs(FMath::FindDeltaAngleDegrees(GetHeadYaw(Head), Player)) <= RPGChoirTuning::Facing)
		{
			return Head;
		}
	}
	return INDEX_NONE;
}

float ARPGChoir::GetTurnLeft(int32 Head) const
{
	const float Player = static_cast<float>(GetTargetDirection().Rotation().Yaw);
	const float Left = FMath::FindDeltaAngleDegrees(GetHeadYaw(Head), Player) * TurnWay;
	return Left < -RPGChoirTuning::Facing ? Left + 360.f : FMath::Max(0.f, Left);
}

ERPGWandererSign ARPGChoir::GetSign() const
{
	if (!IsAnswering() || !Tune.IsValidIndex(Right) || Struck != INDEX_NONE)
	{
		return ERPGWandererSign::None;
	}
	// A test script does not have to stand in the right place.
	return WantsAnswer() || FindFacing() == Tune[Right] ? ERPGWandererSign::Strike : ERPGWandererSign::Wait;
}

float ARPGChoir::GetSecondsToStrike() const
{
	if (!IsAnswering() || !Tune.IsValidIndex(Right))
	{
		return 0.f;
	}
	return FMath::Max(0.f, GetTurnLeft(Tune[Right]) - RPGChoirTuning::Facing) / RPGChoirTuning::TurnSpeed;
}

// --- Course ----------------------------------------------------------------------------------------------------------

void ARPGChoir::OnFightStarted()
{
	Super::OnFightStarted();
	URPGEventSubsystem::PlayCue(this, TEXT("BossRoar_Choir"));
	NextSong = Clock + RPGChoirTuning::FirstSong;
	Struck = INDEX_NONE;
	Right = 0;
}

void ARPGChoir::OnKilled()
{
	Super::OnKilled();
	if (ARPGFXField* Field = RPGChoirTuning::GetField(this))
	{
		// One last breath out of every neck.
		for (int32 Head = 0; Head < RPGChoirTuning::Heads; ++Head)
		{
			const FVector Mouth = GetMouth(Head);
			RPGFX::Debris(*Field, Mouth, 9, 760.f, 14.f, ERPGFXRamp::Blood);
			RPGFX::Sparks(*Field, Mouth, FVector::UpVector, 50.f, 10, 620.f, RPGChoirTuning::GetLook(Head));
		}
	}
}

void ARPGChoir::TickStalk(float DeltaSeconds)
{
	using namespace RPGChoirTuning;

	const float Gap = GetTargetGap();
	if (Clock >= NextAttackTime)
	{
		if (Clock >= NextSong && Gap < VerseRange)
		{
			Tune.Reset();
			Tune.Append({ 0, 1, 2 });
			for (int32 Index = Heads - 1; Index > 0; --Index)
			{
				Tune.Swap(Index, FMath::RandRange(0, Index));
			}
			Sung = 0;
			Right = 0;
			Struck = INDEX_NONE;
			TurnWay = FMath::RandBool() ? 1.f : -1.f;
			BeginMove(Song, nullptr, SongWindup);
			// Stands still for it.
			AimShare = 0.f;
			AttackDirection = GetActorForwardVector();
			return;
		}
		if (Gap < BreathRange && FMath::FRand() < 0.5f)
		{
			bTornAway = false;
			BeginMove(Breath, TEXT("Cast"), BreathWindup);
			TrackEffect(ARPGEnemyHazard::SpawnBlow(GetWorld(), MakeAttack(TEXT("Breath"), 1.25f, 640.f), GetGroundLocation(), GetGroundLocation(),
				BreathRadius, BreathWindup, MakeShared<bool>(false)));
			return;
		}
		if (Gap < VerseRange && HasLineOfSight())
		{
			bSecondStar = false;
			BeginMove(Verse, TEXT("Attack"), VerseWindup);
			AimShare = 0.f;
			SpawnStar(static_cast<float>(AttackDirection.Rotation().Yaw), VerseWindup);
			return;
		}
	}
	TurnTowards(GetTargetDirection(), DeltaSeconds, 220.f);
	if (Gap > 120.f && Target.Pawn)
	{
		WalkTo(Target.Pawn->GetActorLocation(), 1.f);
	}
}

void ARPGChoir::SpawnStar(float Yaw, float Seconds)
{
	using namespace RPGChoirTuning;

	// All of its rays together hurt once.
	const TSharedRef<bool> Contact = MakeShared<bool>(false);
	for (int32 Ray = 0; Ray < Heads; ++Ray)
	{
		const FVector Direction = FRotator(0.f, Yaw + 360.f * Ray / Heads, 0.f).Vector();
		TrackEffect(ARPGEnemyHazard::SpawnLane(GetWorld(), ERPGEnemyHazardStyle::Cleave, MakeAttack(TEXT("Verse"), 1.f, 420.f),
			GetGroundLocation() + Direction * (GetBodyRadius() * 0.6f), Direction, VerseLength, VerseHalfWidth, Seconds, Contact));
	}
}

void ARPGChoir::SingNote(int32 Index)
{
	using namespace RPGChoirTuning;

	const int32 Head = Tune[Index];
	Visual->PlayAction(NoteClips[Head], NoteSeconds);
	URPGEventSubsystem::PlayCue(this, NoteCues[Head]);
	if (ARPGFXField* Field = GetField(this))
	{
		RPGFX::Shockwave(*Field, GetGroundLocation(), 230.f + 50.f * Index, RPGChoirTuning::GetLook(Head), 0.5f);
		Field->FlashLight(GetMouth(Head), NoteColors[Head], 80.f, 800.f, NoteSeconds * 0.8f);
	}
}

void ARPGChoir::DrawTune(int32 First) const
{
	using namespace RPGChoirTuning;

	ARPGFXField* Field = GetField(this);
	for (int32 Index = First; Field && Index < Tune.Num(); ++Index)
	{
		// From left to right on the screen, and the next one is the largest.
		const FVector Place = GetActorLocation() + FVector(0.0, (Index - 1) * 52.0, 185.0);
		Gleam(*Field, Place, Tune[Index], Index == First ? 74.f : 46.f, Index == First ? 1.f : 0.8f);
	}
}

void ARPGChoir::TickWarning(float DeltaSeconds)
{
	using namespace RPGChoirTuning;

	Super::TickWarning(DeltaSeconds);
	ARPGFXField* Field = GetField(this);
	switch (Move)
	{
	case Song:
	{
		if (Sung < Tune.Num() && StateTime >= Sung * NoteSeconds)
		{
			SingNote(Sung++);
		}
		if (Field && Sung > 0)
		{
			const float Since = StateTime - (Sung - 1) * NoteSeconds;
			const float Loud = FMath::Clamp(1.f - FMath::Abs(Since / NoteSeconds - 0.4f) * 1.6f, 0.f, 1.f);
			Gleam(*Field, GetMouth(Tune[Sung - 1]), Tune[Sung - 1], 90.f + 230.f * Loud, 0.4f + 0.6f * Loud);
		}
		break;
	}

	case Breath:
	{
		const float Share = GetWindupShare();
		if (Share > InhaleShare || bTornAway || GetTargetGap() > InhaleReach || !Target.IsValidTarget() || !HasLineOfSight())
		{
			break;
		}
		// Whoever dashes is out of it for good.
		bTornAway = !RPGEnemyCombat::DragTarget(Target, -GetTargetDirection(), GetTargetGap() < 40.f ? 0.f : InhalePull);
		if (Field && FMath::FRand() < DeltaSeconds * 24.f)
		{
			const int32 Head = FMath::RandHelper(Heads);
			const FVector From = GetActorLocation() + FRotator(0.f, FMath::FRandRange(0.f, 360.f), 0.f).Vector() * FMath::FRandRange(260.f, 480.f);
			FRPGFXSprite Dust;
			Dust.Sheet = ERPGFXSheet::Wisp;
			Dust.SetRamps(ERPGFXRamp::Bone, NoteRamps[Head]);
			Dust.Location = From;
			Dust.Travel = GetMouth(Head) - From;
			Dust.Heading = Dust.Travel.GetSafeNormal();
			Dust.bEaseIn = true;
			Dust.Ease = 2.f;
			Dust.SetSize(90.f, 30.f);
			Dust.Lifetime = 0.5f;
			Dust.FadeIn = 0.1f;
			Dust.Opacity = 0.7f;
			Field->Spawn(Dust);
		}
		break;
	}

	case Verse:
		if (!bSecondStar && GetWindupShare() > 0.5f)
		{
			// Between the rays of the first one, where everybody is standing by now.
			bSecondStar = true;
			SpawnStar(static_cast<float>(AttackDirection.Rotation().Yaw) + 60.f, VerseWindup * 0.5f + VerseGap);
		}
		break;

	default:
		break;
	}
}

void ARPGChoir::PerformMove()
{
	using namespace RPGChoirTuning;

	ARPGFXField* Field = GetField(this);
	switch (Move)
	{
	case Song:
		// From here on in TickMove.
		Right = 0;
		Struck = INDEX_NONE;
		break;

	case Finale:
		Sung = 0;
		break;

	case Breath:
		RPGEnemyCombat::StrikeWorld(*this, GetGroundLocation(), BreathRadius, Row.Element, 4.f);
		if (Field)
		{
			RPGFX::Slam(*Field, GetGroundLocation(), BreathRadius, Row.Element);
			for (int32 Head = 0; Head < Heads; ++Head)
			{
				RPGFX::Sparks(*Field, GetMouth(Head), FRotator(0.f, GetHeadYaw(Head), 0.f).Vector(), 45.f, 12, 900.f, RPGChoirTuning::GetLook(Head));
			}
		}
		EndMove(1.f, FMath::FRandRange(0.6f, 1.1f));
		break;

	default:
		if (Field)
		{
			for (int32 Head = 0; Head < Heads; ++Head)
			{
				RPGFX::Debris(*Field, GetMouth(Head), 4, 620.f, 11.f, ERPGFXRamp::Blood);
			}
		}
		EndMove(VerseGap + 0.5f, FMath::FRandRange(0.5f, 1.f));
		break;
	}
}

// --- The song --------------------------------------------------------------------------------------------------------

void ARPGChoir::TickMove(float DeltaSeconds)
{
	using namespace RPGChoirTuning;

	if (Move == Finale)
	{
		if (Sung < Heads && StateTime >= Sung * RingEvery)
		{
			// The same tune once more, and now it goes through everybody.
			const int32 Head = Tune[Sung];
			FRPGEnemyAttack Note = MakeAttack(TEXT("Finale"), 1.f, 460.f);
			Note.Element = NoteElements[Head];
			Note.Color = NoteColors[Head];
			TrackEffect(ARPGEnemyHazard::SpawnShockwave(GetWorld(), Note, GetGroundLocation(), RingStart, RingReach, RingSpeed));
			SingNote(Sung);
			++Sung;
		}
		else if (Sung >= Heads && StateTime >= Heads * RingEvery)
		{
			NextSong = Clock + SongEvery;
			EndMove(FinaleRecover, 0.6f);
		}
		return;
	}
	if (Move != Song || !Tune.IsValidIndex(Right))
	{
		Super::TickMove(DeltaSeconds);
		return;
	}
	if (Struck != INDEX_NONE)
	{
		TakeBlow();
		if (Move != Song || !Tune.IsValidIndex(Right))
		{
			return;
		}
	}
	if (StateTime >= AnswerSeconds)
	{
		UE_LOG(LogRPG, Log, TEXT("Wanderer: the Choir sings to the end, %d of its notes were struck"), Right);
		BeginMove(Finale, TEXT("Cast"), FinaleWindup);
		return;
	}

	SetActorRotation(FRotator(0.0, GetActorRotation().Yaw + TurnWay * TurnSpeed * DeltaSeconds, 0.0));
	DrawTune(Right);
	const int32 Next = Tune[Right];
	const bool bNow = GetSign() == ERPGWandererSign::Strike;
	if (ARPGFXField* Field = GetField(this))
	{
		for (int32 Head = 0; Head < Heads; ++Head)
		{
			// Those who are silenced are dark, and the one whose turn it is beats.
			const bool bDone = Tune.Find(Head) < Right;
			if (!bDone && !(bNow && Head == Next))
			{
				Gleam(*Field, GetMouth(Head), Head, Head == Next ? 130.f + 55.f * FMath::Sin(Clock * 9.f) : 65.f, Head == Next ? 0.9f : 0.5f);
			}
		}
	}
	if (bNow)
	{
		Shine(GetMouth(Next), 1.f);
	}
}

void ARPGChoir::OnStruck(const FRPGDamageInfo& Info, float Applied)
{
	static const FName Console(TEXT("Console"));
	if (IsAnswering() && Struck == INDEX_NONE && Tune.IsValidIndex(Right))
	{
		// On its next step, because this blow is still on its way through everyone who hears of it.
		Struck = Info.SourceId == Console ? Tune[Right] : FindFacing();
	}
}

void ARPGChoir::TakeBlow()
{
	using namespace RPGChoirTuning;

	const int32 Head = Struck;
	Struck = INDEX_NONE;
	ARPGFXField* Field = GetField(this);
	if (Head == Tune[Right])
	{
		++Right;
		UE_LOG(LogRPG, Log, TEXT("Wanderer: a head of the Choir falls silent, %d of %d"), Right, Heads);
		URPGEventSubsystem::PlayCue(this, TEXT("ChoirSilenced"));
		if (Field)
		{
			const FVector Mouth = GetMouth(Head);
			RPGFX::Debris(*Field, Mouth, 10, 720.f, 13.f, ERPGFXRamp::Blood);
			RPGFX::Sparks(*Field, Mouth, FVector::UpVector, 70.f, 14, 760.f, RPGChoirTuning::GetLook(Head));
			RPGFX::Shockwave(*Field, GetGroundLocation(), 260.f, RPGChoirTuning::GetLook(Head), 0.35f);
			Field->Shake(0.5f);
		}
		if (Right >= Heads)
		{
			BreakSong();
		}
		return;
	}
	// Between two heads it is nobody's, and the one that was silenced last may still look over here. Neither does any harm.
	if (Head == INDEX_NONE || Right == 0 || Head == Tune[Right - 1])
	{
		return;
	}
	UE_LOG(LogRPG, Log, TEXT("Wanderer: a wrong note, the tune of the Choir begins anew"));
	Right = 0;
	StateTime += LostPerWrongNote;
	URPGEventSubsystem::PlayCue(this, TEXT("ChoirWrongNote"));
	if (Field)
	{
		for (int32 Other = 0; Other < Heads; ++Other)
		{
			RPGFX::Sparks(*Field, GetMouth(Other), FVector::UpVector, 80.f, 8, 520.f, RPGChoirTuning::GetLook(Other));
		}
	}
}

void ARPGChoir::BreakSong()
{
	using namespace RPGChoirTuning;

	UE_LOG(LogRPG, Log, TEXT("Wanderer: the song of the Choir is broken"));
	NextSong = Clock + BreakDaze + SongEvery;
	URPGEventSubsystem::PlayCue(this, TEXT("ChoirBreaks"));
	Celebrate(GetActorLocation(), 560.f);
	if (ARPGFXField* Field = GetField(this))
	{
		for (int32 Head = 0; Head < Heads; ++Head)
		{
			RPGFX::Debris(*Field, GetMouth(Head), 12, 900.f, 15.f, ERPGFXRamp::Blood);
		}
	}
	Daze(BreakDaze);

	FRPGDamageInfo Info;
	Info.Amount = Row.MaxHealth * BreakShare;
	Info.SourceTeam = ERPGTeam::Player;
	Info.SourceId = TEXT("Choir_Broken");
	Info.HitLocation = GetMouth(0);
	Info.Instigator = Target.Pawn;
	Health->ApplyDamage(Info);
}

void ARPGChoir::FilterDamage(const FRPGDamageInfo& Info, float& Amount)
{
	Super::FilterDamage(Info, Amount);
	// While they sing, only the right head feels anything.
	Amount *= Move == Song && GetSign() != ERPGWandererSign::Strike ? RPGChoirTuning::SongArmor : 1.f;
}
