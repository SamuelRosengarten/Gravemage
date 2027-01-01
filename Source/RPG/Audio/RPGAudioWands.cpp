// The voices of the wands. Part of URPGAudioSubsystem.
//
// Every attack of Content/Data/Spells.json may bring sounds of its own, named by its id: WandCast_NailSpray, WandFly_NailSpray and so
// on (see EVoice). What an attack does not have comes from its shape and element, so a new row is never silent. A fused attack speaks
// with the voices of its parts, lower and with more weight.

#include "Audio/RPGAudioSubsystem.h"

#include "Audio/RPGAudioMixer.h"
#include "Components/ActorComponent.h"
#include "Core/RPGDataSubsystem.h"
#include "Core/RPGHealthComponent.h"
#include "Core/RPGInterfaces.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"

namespace RPGWandAudio
{
	/** How many loops may run at once. RPGAudioMix::MaxVoices leaves room for them. */
	constexpr int32 MaxFlightLoops = 3;
	constexpr int32 MaxFieldLoops = 2;
	constexpr float FlightFade = 0.06f;
	constexpr float FieldFade = 0.3f;
	constexpr float ReleaseFade = 0.12f;

	/** The same as in RPGSpellProjectile.cpp and RPGSpellGroundArea.cpp. */
	constexpr float ExplosiveRadius = 120.f;
	constexpr float FurrowStep = 0.95f;
	constexpr float MeteorFallTime = 0.62f;
	constexpr float MeteorScatter = 1.9f;
	constexpr float AftershockDelay = 0.45f;
	/** What CastAt leaves of a storm inside another attack. */
	constexpr float InnerStormCount = 0.6f;
	constexpr float InnerStormDuration = 0.75f;

	constexpr float HearingRange = 2600.f;
	/** Eruptions closer together than this blur into one noise. */
	constexpr float EruptionStep = 240.f;
	/** A held stream is cast again and again. It only ends when no new cast follows within this time. */
	constexpr double StreamGrace = 0.15;
	constexpr double BlastInterval = 0.25;
	/** Twice as strong as in nature, because everything here is slow for sound. */
	constexpr float DopplerSpeed = 17000.f;
	/** A new key is heard after the first notes of the new level. */
	constexpr float SlotOpenDelay = 0.8f;

	/** Fused attacks sound larger with every part. */
	float GetPitch(const FRPGSpellRow& Row)
	{
		switch (Row.Ingredients.Num())
		{
		case 0: return 1.f;
		case 1:
		case 2: return 0.84f;
		default: return 0.74f;
		}
	}

	bool IsStream(const FRPGSpellRow& Row)
	{
		return Row.Shape == ERPGSpellShape::Beam && Row.Duration > 0.f;
	}

	FString GetElementName(ERPGElement Element)
	{
		return StaticEnum<ERPGElement>()->GetNameStringByValue(static_cast<int64>(Element));
	}

	/** Attacks of this shape hit at once, so their release and their blow are one sound. */
	bool IsInstant(const FRPGSpellRow& Row)
	{
		return Row.Shape == ERPGSpellShape::Nova || Row.Shape == ERPGSpellShape::Chain || Row.Shape == ERPGSpellShape::Beam;
	}
}

// --- Voices ----------------------------------------------------------------------------------------------------------

FName URPGAudioSubsystem::FindVoice(EVoice Voice, const FRPGSpellRow& Simple) const
{
	const FString Id = Simple.Id.ToString();
	FName Name;
	switch (Voice)
	{
	case EVoice::Gather: Name = JoinCue("WandGather_", Id); break;
	case EVoice::Cast: Name = JoinCue("WandCast_", Id); break;
	case EVoice::Fly: Name = JoinCue("WandFly_", Id); break;
	case EVoice::Erupt: Name = JoinCue("WandErupt_", Id); break;
	case EVoice::End: Name = JoinCue("WandEnd_", Id); break;
	case EVoice::Hit: Name = JoinCue("WandHit_", Id); break;
	}
	return Mixer && Mixer->HasCue(Name) ? Name : FName();
}

bool URPGAudioSubsystem::PlayVoice(EVoice Voice, const FRPGSpellRow& Simple, const FVector& Location, float Volume, float Pitch)
{
	const FName Name = FindVoice(Voice, Simple);
	if (Name.IsNone())
	{
		return false;
	}
	Play(Name, Location, Volume, Pitch);
	return true;
}

const FRPGSpellRow* URPGAudioSubsystem::FindAttack(FName WandId) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGItemRow* Wand = Data && !WandId.IsNone() ? Data->FindItem(WandId) : nullptr;
	return Wand ? Data->FindSpell(Wand->Wand.SpellId) : nullptr;
}

const FRPGSpellRow& URPGAudioSubsystem::GetCarrier(const FRPGSpellRow& Row) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FName Id : Row.Ingredients)
	{
		const bool bPayload = Row.Payloads.ContainsByPredicate([Id](const FRPGSpellPayload& Payload) { return Payload.SpellId == Id; });
		const FRPGSpellRow* Simple = bPayload || !Data ? nullptr : Data->FindSpell(Id);
		if (Simple)
		{
			return *Simple;
		}
	}
	return Row;
}

const FRPGSpellRow& URPGAudioSubsystem::GetPart(const FRPGSpellRow& Row, ERPGElement Element) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	const FRPGSpellRow& Carrier = GetCarrier(Row);
	if (Carrier.Element == Element || !Data)
	{
		return Carrier;
	}
	for (const FRPGSpellPayload& Payload : Row.Payloads)
	{
		const FRPGSpellRow* Simple = Data->FindSpell(Payload.SpellId);
		if (Simple && Simple->Element == Element)
		{
			return *Simple;
		}
	}
	return Carrier;
}

const FRPGSpellRow* URPGAudioSubsystem::FindPayload(const FRPGSpellRow& Row, ERPGSpellShape Shape) const
{
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (const FRPGSpellPayload& Payload : Row.Payloads)
	{
		const FRPGSpellRow* Simple = Data ? Data->FindSpell(Payload.SpellId) : nullptr;
		if (Simple && Simple->Shape == Shape)
		{
			return Simple;
		}
	}
	return nullptr;
}

void URPGAudioSubsystem::PlayRelease(const FRPGSpellRow& Simple, const FVector& Location, float Volume, float Pitch)
{
	if (PlayVoice(EVoice::Cast, Simple, Location, Volume, Pitch))
	{
		return;
	}
	switch (Simple.Shape)
	{
	case ERPGSpellShape::Projectile:
		if (Simple.Path == ERPGSpellPath::Furrow || Simple.Element == ERPGElement::Fire)
		{
			// Heard while it was gathered, and from here on by what it does on its way.
			break;
		}
		if (Simple.Element == ERPGElement::Lightning)
		{
			Play(Cue("LightningZap"), Location, 0.7f * Volume, Pitch);
			break;
		}
		Play(Cue("ArcaneBolt"), Location, Volume, Pitch * (Simple.Element == ERPGElement::Void ? 0.7f : 1.f));
		break;

	case ERPGSpellShape::Nova:
		switch (Simple.Element)
		{
		case ERPGElement::Fire: Play(Cue("FireExplosion"), Location, Volume, Pitch); break;
		case ERPGElement::Lightning: Play(Cue("LightningZap"), Location, Volume, Pitch); break;
		case ERPGElement::Void: Play(Cue("VoidCollapse"), Location, Volume, Pitch); break;
		default: Play(Cue("FrostNova"), Location, Volume, Pitch); break;
		}
		break;

	case ERPGSpellShape::GroundArea:
		Play(Cue("VoidOpen"), Location, Volume, Pitch);
		break;

	case ERPGSpellShape::Chain:
	case ERPGSpellShape::Beam:
		Play(Cue("LightningZap"), Location, Volume, Pitch);
		break;

	case ERPGSpellShape::Blink:
		Play(Cue("Blink"), Location, Volume, Pitch);
		break;

	case ERPGSpellShape::Shield:
		Play(Cue("ShieldUp"), Location, Volume, Pitch);
		break;
	}
}

void URPGAudioSubsystem::PlayFlavour(const FRPGSpellRow& Simple, const FVector& Location, float Volume, float Pitch)
{
	if (PlayVoice(EVoice::Gather, Simple, Location, Volume, Pitch))
	{
		return;
	}
	if (Simple.Element == ERPGElement::Fire)
	{
		Play(Cue("FireCast"), Location, Volume, Pitch);
	}
	else if (Simple.Shape == ERPGSpellShape::Projectile)
	{
		PlayRelease(Simple, Location, Volume, Pitch);
	}
	else if (!PlayVoice(EVoice::Hit, Simple, Location, Volume, Pitch))
	{
		Play(JoinCue("Hit", RPGWandAudio::GetElementName(Simple.Element)), Location, Volume, Pitch);
	}
}

void URPGAudioSubsystem::PlayBlast(const FRPGSpellRow& Simple, const FVector& Location)
{
	const UWorld* World = GetWorld();
	const double Time = World ? World->GetTimeSeconds() : 0.0;
	if (Time < NextBlast)
	{
		return;
	}
	NextBlast = Time + RPGWandAudio::BlastInterval;
	PlayRelease(Simple, Location, 0.75f, 0.88f);
}

// --- The toolbar -----------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::WatchBelt(const APawn& Pawn, double Now)
{
	const IRPGSpellSource* Source = nullptr;
	for (UActorComponent* Component : Pawn.GetComponents())
	{
		Source = Cast<IRPGSpellSource>(Component);
		if (Source)
		{
			break;
		}
	}
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (!Source || !Data)
	{
		return;
	}

	const int32 Count = Source->GetSpellSlotCount();
	const bool bFirstLook = Slots.Num() != Count;
	Slots.SetNum(Count);
	const FRPGSpellRow* Started = nullptr;
	int32 Arrived = 0;
	int32 Opened = 0;
	bool bApart = false;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FRPGSpellSlotView View = Source->GetSpellSlot(Index);
		const FSlotMemory Memory = Slots[Index];
		Slots[Index].WandId = View.WandId;
		Slots[Index].Cooldown = View.CooldownRemaining;
		Slots[Index].bUnlocked = View.bUnlocked;
		if (bFirstLook)
		{
			continue;
		}

		Opened += View.bUnlocked && !Memory.bUnlocked ? 1 : 0;
		if (View.WandId != Memory.WandId)
		{
			if (!View.WandId.IsNone())
			{
				Arrived += Index == RPGWandBelt::Skill ? 1 : 0;
				const FRPGItemRow* Before = Memory.WandId.IsNone() ? nullptr : Data->FindItem(Memory.WandId);
				bApart |= Before && Before->Wand.Parents.Contains(View.WandId);
			}
			continue;
		}
		// The cooldown of a wand only grows when it is cast.
		if (!View.WandId.IsNone() && View.CooldownRemaining > Memory.Cooldown + 0.02f)
		{
			Started = Data->FindSpell(View.SpellId);
		}
	}

	if (Started)
	{
		StartSpell(*Started);
	}
	if (Now < BeltKnownFrom)
	{
		return;
	}
	if (Opened > 0)
	{
		After(RPGWandAudio::SlotOpenDelay, [this]() { Play(Cue("WandSlotOpen"), GetPlayerLocation()); });
	}
	if (bApart && Now >= BeltQuietUntil)
	{
		Play(Cue("WandApart"), Pawn.GetActorLocation());
	}
	// Two keys change when wands swap places. More than that is a save being loaded.
	else if (Arrived > 0 && Arrived <= 2 && Now >= BeltQuietUntil)
	{
		Play(Cue("WandPlace"), Pawn.GetActorLocation());
	}
}

// --- Casting ---------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::StartSpell(const FRPGSpellRow& Row)
{
	const FVector Origin = GetPlayerLocation();
	const FRPGSpellRow& Carrier = GetCarrier(Row);
	const float Pitch = RPGWandAudio::GetPitch(Row);
	ReleasedSpell = &Row;
	bFieldPending = Row.Shape == ERPGSpellShape::GroundArea;

	// Fire is heard while it is being gathered, everything else when it leaves the hand, unless it says otherwise.
	if (!PlayVoice(EVoice::Gather, Carrier, Origin, 1.f, Pitch) && Carrier.Element == ERPGElement::Fire)
	{
		Play(Cue("FireCast"), Origin, 1.f, Pitch);
	}

	if (Row.CastTime <= 0.01f)
	{
		ReleaseSpell(Row);
		return;
	}
	After(Row.CastTime, [this, Spell = &Row]()
	{
		const URPGHealthComponent* Health = PlayerHealth.Get();
		if (Health && Health->IsAlive())
		{
			ReleaseSpell(*Spell);
		}
	});
}

void URPGAudioSubsystem::ReleaseSpell(const FRPGSpellRow& Row)
{
	const FVector Origin = GetPlayerLocation();
	const FRPGSpellRow& Carrier = GetCarrier(Row);
	const float Pitch = RPGWandAudio::GetPitch(Row);

	if (RPGWandAudio::IsStream(Row))
	{
		const double Time = GetWorld()->GetTimeSeconds();
		if (!Stream)
		{
			PlayRelease(Carrier, Origin, 1.f, Pitch);
		}
		Stream = &Row;
		StreamUntil = Time + Row.Duration + RPGWandAudio::StreamGrace;
	}
	else
	{
		if (Row.Shape == ERPGSpellShape::Beam)
		{
			// There is only one beam at a time.
			StreamUntil = 0.0;
		}
		// Fields are heard where they open.
		if (Row.Shape != ERPGSpellShape::GroundArea)
		{
			PlayRelease(Carrier, Origin, 1.f, Pitch);
		}
	}

	if (!Row.IsFused())
	{
		return;
	}
	Play(Cue("WandWeight"), Origin, 0.9f, Row.Ingredients.Num() > 2 ? 0.85f : 1.f);
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	for (int32 Index = 0; Data && Index < Row.Payloads.Num(); ++Index)
	{
		const FRPGSpellRow* Inner = Data->FindSpell(Row.Payloads[Index].SpellId);
		if (!Inner)
		{
			continue;
		}
		// A ring and a leap go off together with what they are in.
		const bool bNow = RPGWandAudio::IsInstant(*Inner) && (Row.Shape == ERPGSpellShape::Nova || Row.Shape == ERPGSpellShape::Blink);
		After(0.04f * (Index + 1), [this, Inner, bNow, Pitch]()
		{
			if (bNow)
			{
				PlayBlast(*Inner, GetPlayerLocation());
			}
			else
			{
				PlayFlavour(*Inner, GetPlayerLocation(), 0.6f, Pitch);
			}
		});
	}
}

// --- In the air ------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::NoteArrival(AActor& Actor)
{
	FArrival& Arrival = NewActors.AddDefaulted_GetRef();
	Arrival.Actor = &Actor;
	// Right after a hit it is something that the hit released.
	Arrival.Cause = LastHitFrame == GFrameCounter ? LastHitSpell : nullptr;
	Arrival.bAtPlayer = FVector::DistSquared2D(Actor.GetActorLocation(), GetPlayerLocation()) < 25.0;
}

URPGAudioSubsystem::FThrown URPGAudioSubsystem::Identify(const AActor& Actor, const FArrival& Arrival, ERPGSpellShape Shape,
	const FRPGSpellRow* Latest) const
{
	FThrown Thrown;
	Thrown.bFromHand = Arrival.bAtPlayer && Latest && Latest->Shape == Shape;
	// The spell may have signed it with its id. Otherwise the place and the moment tell enough.
	const URPGDataSubsystem* Data = URPGDataSubsystem::Get(this);
	if (Data && Actor.Tags.Num() > 0)
	{
		Thrown.Spell = Data->FindSpell(Actor.Tags[0]);
	}
	if (!Thrown.Spell && Thrown.bFromHand)
	{
		Thrown.Spell = Latest;
	}
	const FRPGSpellRow* Cause = Arrival.Cause ? Arrival.Cause : Latest;
	if (!Thrown.Spell && Cause)
	{
		const FRPGSpellRow* Inner = FindPayload(*Cause, Shape);
		Thrown.Spell = Inner ? Inner : (Cause->Shape == Shape ? Cause : nullptr);
	}
	return Thrown;
}

FName URPGAudioSubsystem::MakeLoopKey()
{
	return FName(TEXT("WandLoop"), ++LoopCount);
}

void URPGAudioSubsystem::LetGo(FName Key, FName Loop, const FVector& Location)
{
	if (Mixer && !Loop.IsNone())
	{
		Mixer->HoldAt(Key, Loop, Location, 0.f, true, RPGWandAudio::ReleaseFade);
	}
}

void URPGAudioSubsystem::BeginFlight(AActor& Actor, const FArrival& Arrival)
{
	const FThrown Thrown = Identify(Actor, Arrival, ERPGSpellShape::Projectile, ReleasedSpell);
	if (!Thrown.Spell)
	{
		return;
	}
	Flying.Add(&Actor, Thrown);

	FFlight* Known = Flights.FindByPredicate([&Thrown](const FFlight& Flight)
	{
		return Flight.BirthFrame == GFrameCounter && Flight.Spell == Thrown.Spell && Flight.bFromHand == Thrown.bFromHand;
	});
	if (Known)
	{
		Known->Actors.Add(&Actor);
		return;
	}

	int32 Loops = 0;
	for (const FFlight& Flight : Flights)
	{
		Loops += Flight.Loop.IsNone() ? 0 : 1;
	}
	const FVector Location = Actor.GetActorLocation();
	FFlight& Flight = Flights.AddDefaulted_GetRef();
	Flight.Actors.Add(&Actor);
	Flight.Spell = Thrown.Spell;
	Flight.bFromHand = Thrown.bFromHand;
	Flight.BirthFrame = GFrameCounter;
	Flight.Key = MakeLoopKey();
	Flight.Loop = Loops < RPGWandAudio::MaxFlightLoops ? FindVoice(EVoice::Fly, GetCarrier(*Thrown.Spell)) : FName();
	Flight.Location = Location;
	Flight.Distance = static_cast<float>(FVector::Dist2D(Location, GetPlayerLocation()));
	Flight.Pitch = RPGWandAudio::GetPitch(*Thrown.Spell);
	if (!Thrown.bFromHand)
	{
		// Released by a blow somewhere else, so nobody has heard it leave yet.
		PlayRelease(GetCarrier(*Thrown.Spell), Location, 0.45f, 0.92f);
	}
}

void URPGAudioSubsystem::WatchFlights()
{
	const float Delta = GetWorld()->GetDeltaSeconds();
	const FVector Ears = GetPlayerLocation();
	for (int32 Index = Flights.Num() - 1; Index >= 0; --Index)
	{
		FFlight& Flight = Flights[Index];
		FVector Middle = FVector::ZeroVector;
		int32 Count = 0;
		for (const TWeakObjectPtr<AActor>& Weak : Flight.Actors)
		{
			if (const AActor* Actor = Weak.Get())
			{
				Middle += Actor->GetActorLocation();
				++Count;
			}
		}
		if (Count == 0)
		{
			LetGo(Flight.Key, Flight.Loop, Flight.Location);
			Flights.RemoveAt(Index);
			continue;
		}
		Middle /= Count;

		const FRPGSpellRow& Carrier = GetCarrier(*Flight.Spell);
		const float Step = static_cast<float>(FVector::Dist2D(Middle, Flight.Location));
		const float Distance = static_cast<float>(FVector::Dist2D(Middle, Ears));
		const float Leaving = Delta > UE_KINDA_SMALL_NUMBER ? (Distance - Flight.Distance) / Delta : 0.f;
		Flight.Location = Middle;
		Flight.Distance = Distance;
		Flight.Travelled += Step;
		Flight.Doppler = FMath::FInterpTo(Flight.Doppler, FMath::Clamp(Leaving / RPGWandAudio::DopplerSpeed, -0.2f, 0.2f), Delta, 14.f);

		if (Flight.Spell->Path == ERPGSpellPath::Returning && !Flight.bComingBack && Flight.Travelled > 200.f && Leaving < -200.f)
		{
			Flight.bComingBack = true;
			PlayRelease(Carrier, Middle, 0.6f, Flight.Pitch * 1.12f);
		}
		if (Flight.Spell->Path == ERPGSpellPath::Furrow && Flight.Travelled >= Flight.NextEruption)
		{
			Flight.NextEruption = Flight.Travelled + FMath::Max(RPGWandAudio::EruptionStep, Flight.Spell->Radius * RPGWandAudio::FurrowStep);
			PlayVoice(EVoice::Erupt, Carrier, FVector(Middle.X, Middle.Y, 20.0), Flight.bFromHand ? 1.f : 0.6f, Flight.Pitch);
		}
		if (Mixer && !Flight.Loop.IsNone())
		{
			Mixer->HoldAt(Flight.Key, Flight.Loop, Middle, Flight.bFromHand ? 1.f : 0.45f, true, RPGWandAudio::FlightFade, Flight.Pitch * (1.f - Flight.Doppler));
		}
	}
}

void URPGAudioSubsystem::EndFlight(AActor& Actor)
{
	const TWeakObjectPtr<AActor> Key(&Actor);
	FThrown Thrown;
	if (!Flying.RemoveAndCopyValue(Key, Thrown))
	{
		// It ended in the frame in which it was thrown, before the cast was noticed. If it hit someone, the hit knows the attack.
		const FArrival* Arrival = NewActors.FindByPredicate([&Key](const FArrival& Entry) { return Entry.Actor == Key; });
		if (Arrival)
		{
			Thrown = Identify(Actor, *Arrival, ERPGSpellShape::Projectile, LastHitSpell && LastHitFrame == GFrameCounter ? LastHitSpell : ReleasedSpell);
		}
	}
	const FVector Location = Actor.GetActorLocation();
	const float Distance = static_cast<float>(FVector::Dist2D(Location, GetPlayerLocation()));
	// Also skips what is cleared away with the old zone, because the player has already left it.
	if (!Thrown.Spell || Distance > RPGWandAudio::HearingRange)
	{
		return;
	}

	const FRPGSpellRow& Row = *Thrown.Spell;
	const FRPGSpellRow& Carrier = GetCarrier(Row);
	const float Volume = Thrown.bFromHand ? 1.f : 0.55f;
	const float Pitch = RPGWandAudio::GetPitch(Row);
	if (Row.Path == ERPGSpellPath::Returning)
	{
		// Back in the hand.
		if (Distance < 170.f)
		{
			PlayVoice(EVoice::End, Carrier, Location, Volume, Pitch);
		}
		return;
	}
	if (Row.Path == ERPGSpellPath::Furrow)
	{
		return;
	}

	if (Thrown.bFromHand)
	{
		for (const ERPGSpellShape Shape : { ERPGSpellShape::Nova, ERPGSpellShape::Chain, ERPGSpellShape::Beam })
		{
			if (const FRPGSpellRow* Inner = FindPayload(Row, Shape))
			{
				PlayBlast(*Inner, Location);
			}
		}
	}

	// Large ones explode wherever they stop.
	if (Row.Radius >= RPGWandAudio::ExplosiveRadius)
	{
		switch (Row.Element)
		{
		case ERPGElement::Fire: Play(Cue("FireExplosion"), Location, Volume, Pitch); break;
		case ERPGElement::Frost: Play(Cue("FrostNova"), Location, Volume, Pitch); break;
		case ERPGElement::Lightning: Play(Cue("LightningZap"), Location, Volume, Pitch); break;
		case ERPGElement::Void: Play(Cue("VoidCollapse"), Location, Volume, Pitch); break;
		default: Play(Cue("WandBlow"), Location, Volume, Pitch); break;
		}
		return;
	}
	// The hit itself is heard in HandleDamage. This is for walls and for the end of the range.
	if (LastHitFrame == GFrameCounter && FVector::DistSquared2D(LastHitLocation, Location) < FMath::Square(200.0))
	{
		return;
	}
	const bool bOwnVoice = PlayVoice(EVoice::End, Carrier, Location, 0.8f * Volume, Pitch);
	if (!bOwnVoice && FindVoice(EVoice::Cast, Carrier).IsNone())
	{
		Play(JoinCue("Hit", RPGWandAudio::GetElementName(Row.Element)), Location, 0.55f * Volume, Pitch);
	}
}

// --- On the ground ---------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::OpenField(AActor& Actor, const FArrival& Arrival)
{
	FArrival Known = Arrival;
	// The carrier opens first and its payloads follow.
	Known.bAtPlayer = bFieldPending;
	bFieldPending = false;
	const FThrown Thrown = Identify(Actor, Known, ERPGSpellShape::GroundArea, ReleasedSpell);
	if (!Thrown.Spell)
	{
		return;
	}
	const FRPGSpellRow& Row = *Thrown.Spell;
	const FRPGSpellRow& Carrier = GetCarrier(Row);
	const FVector Location = Actor.GetActorLocation();
	if (Row.Count > 1)
	{
		DropMeteors(Location, Row, Thrown.bFromHand);
		return;
	}

	const float Pitch = RPGWandAudio::GetPitch(Row);
	PlayRelease(Carrier, Location, Thrown.bFromHand ? 1.f : 0.75f, Pitch);
	const FName Own = FindVoice(EVoice::Fly, Carrier);
	int32 Loops = 0;
	for (const FOpenField& Other : Fields)
	{
		Loops += Other.Loop.IsNone() ? 0 : 1;
	}
	FOpenField& Field = Fields.AddDefaulted_GetRef();
	Field.Actor = &Actor;
	Field.Spell = &Row;
	Field.Key = MakeLoopKey();
	if (Loops < RPGWandAudio::MaxFieldLoops)
	{
		Field.Loop = Own.IsNone() ? Cue("VoidLoop") : Own;
	}
	Field.Location = Location;
	Field.Pitch = Pitch;
	Field.NextEruption = GetWorld()->GetTimeSeconds() + 0.35;
}

void URPGAudioSubsystem::DropMeteors(const FVector& Center, const FRPGSpellRow& Row, bool bFromHand)
{
	const int32 Count = bFromHand ? Row.Count : FMath::Max(3, FMath::RoundToInt(Row.Count * RPGWandAudio::InnerStormCount));
	const float Interval = Row.Duration * (bFromHand ? 1.f : RPGWandAudio::InnerStormDuration) / Count;
	const float Pitch = RPGWandAudio::GetPitch(Row);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		// The storm does not say where its rocks fall, only how far around.
		const FVector2D Scatter = Index == 0 ? FVector2D::ZeroVector : FMath::RandPointInCircle(Row.Radius * RPGWandAudio::MeteorScatter);
		const FVector At = Center + FVector(Scatter.X, Scatter.Y, 0.0);
		const float Fall = Interval * Index;
		After(Fall, [this, At, Pitch]() { Play(Cue("MeteorWhistle"), At + FVector(0.0, 0.0, 300.0), 1.f, Pitch); });
		After(Fall + RPGWandAudio::MeteorFallTime, [this, At, Pitch]() { Play(Cue("MeteorImpact"), At, 1.f, Pitch); });
		if (Row.Twist == ERPGSpellTwist::Aftershock)
		{
			After(Fall + RPGWandAudio::MeteorFallTime + RPGWandAudio::AftershockDelay, [this, At, Pitch]() { Play(Cue("MeteorImpact"), At, 0.7f, Pitch * 0.88f); });
		}
	}
}

void URPGAudioSubsystem::WatchFields()
{
	const double Time = GetWorld()->GetTimeSeconds();
	for (int32 Index = Fields.Num() - 1; Index >= 0; --Index)
	{
		FOpenField& Field = Fields[Index];
		const FRPGSpellRow& Carrier = GetCarrier(*Field.Spell);
		if (!Field.Actor.IsValid())
		{
			LetGo(Field.Key, Field.Loop, Field.Location);
			if (FVector::DistSquared2D(Field.Location, GetPlayerLocation()) < FMath::Square(static_cast<double>(RPGWandAudio::HearingRange))
				&& !PlayVoice(EVoice::End, Carrier, Field.Location, 1.f, Field.Pitch))
			{
				Play(Cue("VoidCollapse"), Field.Location, 1.f, Field.Pitch);
			}
			Fields.RemoveAt(Index);
			continue;
		}
		if (Mixer && !Field.Loop.IsNone())
		{
			Mixer->HoldAt(Field.Key, Field.Loop, Field.Location, 1.f, true, RPGWandAudio::FieldFade, Field.Pitch);
		}
		if (Time >= Field.NextEruption)
		{
			Field.NextEruption = Time + FMath::Max(0.2f, Field.Spell->TickInterval);
			const FVector2D Offset = FMath::RandPointInCircle(Field.Spell->Radius * 0.8f);
			PlayVoice(EVoice::Erupt, Carrier, Field.Location + FVector(Offset.X, Offset.Y, 0.0), 0.8f, Field.Pitch);
		}
	}
}

// --- Held beams ------------------------------------------------------------------------------------------------------

void URPGAudioSubsystem::WatchStream()
{
	if (!Stream || !Mixer)
	{
		return;
	}
	const FName Key(TEXT("WandStream"));
	const FVector Location = GetPlayerLocation();
	const FRPGSpellRow& Carrier = GetCarrier(*Stream);
	const float Pitch = RPGWandAudio::GetPitch(*Stream);
	const FName Loop = FindVoice(EVoice::Fly, Carrier);
	const URPGHealthComponent* Health = PlayerHealth.Get();
	if (Health && Health->IsAlive() && GetWorld()->GetTimeSeconds() < StreamUntil)
	{
		if (!Loop.IsNone())
		{
			Mixer->HoldAt(Key, Loop, Location, 1.f, true, 0.09f, Pitch);
		}
		return;
	}
	LetGo(Key, Loop, Location);
	PlayVoice(EVoice::End, Carrier, Location, 1.f, Pitch);
	Stream = nullptr;
}

void URPGAudioSubsystem::SilenceWands()
{
	for (const FFlight& Flight : Flights)
	{
		LetGo(Flight.Key, Flight.Loop, Flight.Location);
	}
	for (const FOpenField& Field : Fields)
	{
		LetGo(Field.Key, Field.Loop, Field.Location);
	}
	if (Stream)
	{
		LetGo(FName(TEXT("WandStream")), FindVoice(EVoice::Fly, GetCarrier(*Stream)), GetPlayerLocation());
	}
	Flights.Reset();
	Fields.Reset();
	Stream = nullptr;
	bFieldPending = false;
}
