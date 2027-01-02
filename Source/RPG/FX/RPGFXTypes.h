#pragma once

#include "CoreMinimal.h"
#include "Core/RPGTypes.h"

class USceneComponent;

/** Flipbooks drawn by Tools/FX/make_textures.py. The names are part of the texture names: T_FX_<Name>. */
enum class ERPGFXSheet : uint8
{
	Glow,
	Smoke,
	Flame,
	Comet,
	Explosion,
	Ember,
	Bolt,
	Arcs,
	Beam,
	Ice,
	Frost,
	Shard,
	Sparkle,
	Arcane,
	Orb,
	Void,
	Wisp,
	Slash,
	Ring,
	Impact,
	Skull,
	Roots,
	Boulder,
	Blob,
	Runes,
	Aftermath,
	Arrow,
	Fog,
	/** Leaves, moths, crows and drops, drawn by Tools/Textures/creatures.py. The only sheet that may be missing. */
	Nature,
	/** A strip of the sheet behind a blade: bright at the top, strands below. Torn a little more with each frame. Missing until it is imported, and then Beam stands in. */
	Edge,
	/** Marks on the ground that are drawn cold and, on top, hot. By element, see GetScarFrame. This one and the next three draw nothing until they are imported. */
	Scar,
	/** Strikes to the right: a spear of light, a slit in the air, the front of a shield, and a crown of earth that stands on the bottom edge. Four frames each. */
	Lance,
	/** Blood: a spray to the right, drops that fly to the right, stains, and a crown that stands on the bottom edge. Four frames each. */
	Splash,
	/** Cards of arcane glass. Rows are four signs, columns a turn. */
	Facet,
	/** Not a texture: circles, lanes and shock fronts drawn in centimetres by M_FX_Telegraph. */
	Telegraph,
	Count
};

/** Rows of T_FX_Ramps, in the order of RAMPS in Tools/FX/fxlib.py. The first seven follow ERPGElement. */
enum class ERPGFXRamp : uint8
{
	Arcane,
	Fire,
	Frost,
	Lightning,
	Nature,
	Void,
	Physical,
	Blood,
	Bone,
	Smoke,
	Rock,
	Bark,
	Ice,
	Gold,
	Danger,
	White
};

/** Frames of the Telegraph sheet. */
enum class ERPGFXMark : uint8
{
	Circle,
	Lane,
	ShockFront
};

/** Things that fly or hover and look after their own trail. */
enum class ERPGFXBody : uint8
{
	/** Picks the flying shape that suits the element. */
	Auto,
	Comet,
	Dart,
	IceShard,
	Orb,
	Blob,
	Skull,
	/** Barbed arrow trailing ghost fire. */
	Arrow,
	/** Burning rock of a meteor or of a falling hazard. */
	Boulder,
	/** The same rock without any fire around it. */
	Rock,
	/** Only the flames around something else. */
	Flames,
	/** Soft light around something else. */
	Halo,
	/** The hole in the middle of a rift. */
	VoidHeart,
	/** Turning circle on the ground. */
	GroundDisc,
	/** Small floating splinter. */
	Splinter,
	/** Fire and dust kicked up by a charging body. Ends by itself when the body slows down. */
	Rush
};

/** Endless background life for ARPGFXField::AddAmbient. */
enum class ERPGFXAmbient : uint8
{
	/** Sparks that rise and flicker out. Put them over fires, or everywhere for a burning place. */
	Embers,
	/** Long banks of mist that creep along the ground. */
	Fog,
	/** Tiny motes that hang in the light. */
	Dust,
	/** A soft disc of light around a flame or a lamp. Two of them overlap and breathe. */
	Halo,
	/** Leaves that swirl down, and lie for a while where they land. */
	Leaves,
	/** Grey flakes, and a few that still glow. */
	Ash,
	/** Lights that wander and go out. */
	Fireflies,
	/** Drops from above, each with a splash and a ring. */
	Drips,
	/** Small banks of mist close to the ground that part around the player. */
	Mist,
	/** What a lamp or a fire spits out now and then. */
	Sparks,
	/** Circle around a lamp. */
	Moths,
	/** Sit where they are put until somebody comes close or Startle is called. */
	Crows,
	/** Thin streaks that fall fast. Their rings on the ground are Drips. */
	Rain,
	/** Flakes that take their time, and lie for a moment. */
	Snow
};

/** A box that keeps Count sprites alive. */
struct FRPGFXAmbientArea
{
	ERPGFXAmbient Kind = ERPGFXAmbient::Dust;
	FVector Center = FVector::ZeroVector;
	/** Half the size of the box. */
	FVector Extent = FVector(500.f, 500.f, 100.f);
	int32 Count = 20;
	/** Multiplies the size of the sprites. */
	float Scale = 1.f;
	/** Colours: embers are Fire, fog is Smoke and dust is Gold unless this says otherwise. */
	ERPGFXRamp Ramp = ERPGFXRamp::Fire;
	bool bOwnRamp = false;
	FLinearColor Tint = FLinearColor::White;
	float Opacity = 1.f;
	/** Direction and speed of the air, in cm per second. */
	FVector Wind = FVector(0.f, 18.f, 0.f);
	/** The box moves with the view, and Center is its offset from the middle of what the player sees. Long areas need only one box. */
	bool bAroundView = false;
	/** When it is set, nothing appears outside of it. */
	FBox2D Within = FBox2D(ForceInit);
};

/** What goes first when there is too much on screen. */
enum class ERPGFXImportance : uint8
{
	Dust,
	Normal,
	Key
};

/** What an effect is made of. Fused spells have a second element, which colours part of every sprite. */
struct RPG_API FRPGFXLook
{
	ERPGElement Element = ERPGElement::Arcane;
	/** Same as Element for ordinary spells. */
	ERPGElement Second = ERPGElement::Arcane;
	/** Shifts the element's colours, so that two spells of one element can differ. White changes nothing. */
	FLinearColor Tint = FLinearColor::White;

	FRPGFXLook() = default;
	/** Colour is a row colour, or the element's own when it is left out. */
	explicit FRPGFXLook(ERPGElement InElement);
	FRPGFXLook(ERPGElement InElement, const FLinearColor& Color);
	FRPGFXLook(ERPGElement InElement, ERPGElement InSecond);

	/** For callers that only know a colour. */
	static FRPGFXLook FromColor(const FLinearColor& Color);
	/** Colour of the element for lights, about as bright as the spell rows. */
	static FLinearColor ElementColor(ERPGElement InElement);

	bool IsFused() const { return Element != Second; }
	bool Has(ERPGElement InElement) const { return Element == InElement || Second == InElement; }
	ERPGFXRamp First() const { return static_cast<ERPGFXRamp>(Element); }
	ERPGFXRamp Other() const { return static_cast<ERPGFXRamp>(Second); }
	FLinearColor LightColor() const;
};

/** Points at a living sprite. Harmless once the sprite is gone. */
struct FRPGFXHandle
{
	int32 Index = INDEX_NONE;
	uint32 Serial = 0;
};

/** One quad. Everything is a closed-form function of its age, so sprites cost nothing but a few sums per frame. */
struct FRPGFXSprite
{
	ERPGFXSheet Sheet = ERPGFXSheet::Glow;
	ERPGFXRamp First = ERPGFXRamp::White;
	ERPGFXRamp Second = ERPGFXRamp::White;
	FLinearColor Tint = FLinearColor::White;

	/** World position, or the offset from Follow. */
	FVector Location = FVector::ZeroVector;
	/** Eased displacement over the whole lifetime. */
	FVector Travel = FVector::ZeroVector;
	/** Ballistic motion, added to Travel. It stops at the ground when there is gravity. */
	FVector Velocity = FVector::ZeroVector;
	float Gravity = 0.f;
	/** Without gravity as well, it stays where it reaches the ground. */
	bool bLands = false;
	/** Swings to and fro along Sway. Together with Orbit it goes round in an ellipse. */
	FVector Sway = FVector::ZeroVector;
	FVector Orbit = FVector::ZeroVector;
	/** Radians per second. */
	float SwayRate = 0.f;
	float SwayPhase = 0.f;
	/** Makes way for the player. */
	bool bShy = false;

	/** Full size in cm. */
	FVector2f SizeStart = FVector2f(50.f);
	FVector2f SizeEnd = FVector2f(50.f);
	/** 1 is linear. Higher starts fast and settles, or the reverse with bEaseIn. */
	float Ease = 1.f;
	bool bEaseIn = false;

	/** Degrees, clockwise on the screen or seen from above. */
	float Roll = 0.f;
	float RollSpeed = 0.f;
	/** Points the picture's right side along this world direction. Roll is added. */
	FVector Heading = FVector::ZeroVector;
	/** With Heading: the quad really lies along it, for beams and bolts whose ends have to meet. */
	bool bStretched = false;
	/** With bStretched: the quad lies in the plane of both, and the top of the picture points this way. Zero faces the camera. */
	FVector Side = FVector::ZeroVector;
	bool bFlipped = false;
	/** Lies on the ground. */
	bool bFlat = false;

	int32 FrameFirst = 0;
	int32 FrameCount = 1;
	/** Frames per second in a loop. 0 plays them once over the lifetime. */
	float FrameRate = 0.f;
	/** Where a loop starts, so that neighbours do not move as one. */
	int32 FramePhase = 0;

	/** 0 or less lives until it is released. */
	float Lifetime = 0.3f;
	float Delay = 0.f;
	float FadeIn = 0.f;
	float FadeOut = 0.f;
	float Opacity = 1.f;
	/** Above 1 the hot parts bloom. */
	float Glow = 1.f;
	/** How much it hides what is behind it: 0 is pure light, 1 is solid. */
	float Cover = 0.6f;
	/** Drawn part of a mark on the ground, or the fill of a telegraph, or the radius of a shock front in cm. */
	float ProgressStart = 1.f;
	float ProgressEnd = 1.f;
	/** Seconds to get from start to end. 0 takes the whole lifetime. */
	float ProgressTime = 0.f;
	/** Moves it towards the camera without changing how it looks, in cm. */
	float Pull = 0.f;

	/** The point of the picture that sits at Location, from its middle, as a share of its size. X is right, Y is down. */
	FVector2f Pivot = FVector2f::ZeroVector;

	ERPGFXImportance Importance = ERPGFXImportance::Normal;

	TWeakObjectPtr<const USceneComponent> Follow;

	void SetSize(float Start, float End) { SizeStart = FVector2f(Start); SizeEnd = FVector2f(End); }
	void SetSize(float Size) { SetSize(Size, Size); }
	void SetLook(const FRPGFXLook& Look) { First = Look.First(); Second = Look.Other(); Tint = Look.Tint; }
	void SetRamps(ERPGFXRamp InFirst, ERPGFXRamp InSecond) { First = InFirst; Second = InSecond; Tint = FLinearColor::White; }
	void SetFrames(int32 InFirst, int32 InCount, float InRate = 0.f) { FrameFirst = InFirst; FrameCount = InCount; FrameRate = InRate; }
};
