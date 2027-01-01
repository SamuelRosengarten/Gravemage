// Just enough of the engine to run Source/RPG/FX outside of it, for Tools/FX/bench.py. Never part of the game.
// Kept stricter than the engine where there is doubt, so that what passes here has a good chance to compile there.
#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cwchar>
#include <functional>
#include <initializer_list>
#include <map>
#include <memory>
#include <random>
#include <set>
#include <string>
#include <type_traits>
#include <vector>

typedef uint8_t uint8;
typedef uint16_t uint16;
typedef uint32_t uint32;
typedef uint64_t uint64;
typedef int8_t int8;
typedef int16_t int16;
typedef int32_t int32;
typedef int64_t int64;
typedef wchar_t TCHAR;

#define TEXT(x) L##x
#define RPG_API
#define UCLASS(...)
#define USTRUCT(...)
#define UENUM(...)
#define UPROPERTY(...)
#define UFUNCTION(...)
#define UMETA(...)
#define GENERATED_BODY() public: using Super = BENCH_SUPER;
#define check(x)
#define ensure(x) (!!(x))
#define UE_LOG(...)
#define UE_CLOG(...)
#define UE_ARRAY_COUNT(a) (static_cast<int32>(sizeof(a) / sizeof(a[0])))
#define UE_SMALL_NUMBER (1.e-8f)
#define UE_KINDA_SMALL_NUMBER (1.e-4f)
#define UE_DOUBLE_SMALL_NUMBER (1.e-8)
#define UE_PI (3.1415926535897932f)
#define UE_TWO_PI (6.28318530717958647692f)
#define UE_DOUBLE_HALF_PI (1.57079632679489661923)
constexpr int32 INDEX_NONE = -1;
enum EForceInit { ForceInit, ForceInitToZero };
namespace EAxis { enum Type { None, X, Y, Z }; }

// Numbers

struct FVector;
struct FVector2D;

struct FMath
{
	static std::mt19937& Engine() { static std::mt19937 E(1); return E; }
	static void RandInit(int32 Seed) { Engine().seed(static_cast<uint32>(Seed)); }
	static float FRand() { return static_cast<float>(Engine()() / 4294967296.0); }
	static int32 RandHelper(int32 A) { return A > 0 ? std::min(A - 1, static_cast<int32>(FRand() * A)) : 0; }
	static int32 RandRange(int32 A, int32 B) { return A + RandHelper(B - A + 1); }
	static bool RandBool() { return RandRange(0, 1) == 1; }
	static float FRandRange(float A, float B) { return A + (B - A) * FRand(); }
	static double FRandRange(double A, double B) { return A + (B - A) * FRand(); }
	static FVector VRand();
	static FVector VRandCone(const FVector& Dir, float HalfAngle);
	static FVector2D RandPointInCircle(float Radius);

	template <class T> static constexpr T Max(const T A, const T B) { return B < A ? A : B; }
	template <class T> static constexpr T Min(const T A, const T B) { return A < B ? A : B; }
	template <class T> static constexpr T Max3(const T A, const T B, const T C) { return Max(Max(A, B), C); }
	template <class T> static constexpr T Min3(const T A, const T B, const T C) { return Min(Min(A, B), C); }
	template <class T> static constexpr T Clamp(const T X, const T A, const T B) { return Max(Min(X, B), A); }
	static double Clamp(double X, float A, float B) { return Clamp<double>(X, A, B); }
	template <class T> static constexpr T Abs(const T A) { return A < T(0) ? -A : A; }
	template <class T> static constexpr T Square(const T A) { return A * A; }
	template <class T, class U> requires(!std::is_same_v<T, double> || !std::is_same_v<U, float>) static T Lerp(const T& A, const T& B, const U& S) { return static_cast<T>(A + (B - A) * S); }
	static double Lerp(double A, double B, float S) { return A + (B - A) * S; }
	static double Lerp(float A, double B, float S) { return A + (B - A) * S; }
#define BENCH_FLOATS(Name, Call) static float Name(float V) { return Call(V); } static double Name(double V) { return Call(V); }
	BENCH_FLOATS(Sin, std::sin) BENCH_FLOATS(Cos, std::cos) BENCH_FLOATS(Tan, std::tan) BENCH_FLOATS(Acos, std::acos) BENCH_FLOATS(Asin, std::asin)
	BENCH_FLOATS(Sqrt, std::sqrt) BENCH_FLOATS(Exp, std::exp) BENCH_FLOATS(Loge, std::log) BENCH_FLOATS(Frac, Fraction)
	static float Fraction(float V) { return V - std::floor(V); }
	static double Fraction(double V) { return V - std::floor(V); }
	static float Atan2(float A, float B) { return std::atan2(A, B); }
	static double Atan2(double A, double B) { return std::atan2(A, B); }
	static float Pow(float A, float B) { return std::pow(A, B); }
	static double Pow(double A, double B) { return std::pow(A, B); }
	static float Fmod(float A, float B) { return std::fmod(A, B); }
	static double Fmod(double A, double B) { return std::fmod(A, B); }
	static int32 CeilToInt32(double V) { return static_cast<int32>(std::ceil(V)); }
	static int32 FloorToInt32(double V) { return static_cast<int32>(std::floor(V)); }
	static int32 RoundToInt32(double V) { return static_cast<int32>(std::floor(V + 0.5)); }
	static constexpr float DegreesToRadians(float V) { return V * (UE_PI / 180.f); }
	static constexpr double DegreesToRadians(double V) { return V * (3.14159265358979323846 / 180.0); }
	static constexpr float RadiansToDegrees(float V) { return V * (180.f / UE_PI); }
	static constexpr double RadiansToDegrees(double V) { return V * (180.0 / 3.14159265358979323846); }
	template <class T> static T DivideAndRoundUp(T A, T B) { return (A + B - 1) / B; }
	static float PerlinNoise1D(float V) { return std::sin(V * 2.1f) * 0.5f + std::sin(V * 5.3f + 1.f) * 0.3f; }
	static bool IsNearlyZero(double V, double E = 1.e-8) { return std::abs(V) <= E; }
};

template <class T> struct TBenchVector2
{
	T X = 0, Y = 0;
	static const TBenchVector2 ZeroVector;
	TBenchVector2() = default;
	explicit TBenchVector2(T V) : X(V), Y(V) {}
	TBenchVector2(T InX, T InY) : X(InX), Y(InY) {}
	TBenchVector2 operator+(const TBenchVector2& O) const { return { X + O.X, Y + O.Y }; }
	TBenchVector2 operator-(const TBenchVector2& O) const { return { X - O.X, Y - O.Y }; }
	TBenchVector2 operator*(T S) const { return { X * S, Y * S }; }
	TBenchVector2 operator/(T S) const { return { X / S, Y / S }; }
	TBenchVector2& operator*=(T S) { X *= S; Y *= S; return *this; }
	TBenchVector2 GetAbs() const { return { std::abs(X), std::abs(Y) }; }
	TBenchVector2 ComponentMax(const TBenchVector2& O) const { return { std::max(X, O.X), std::max(Y, O.Y) }; }
	T Size() const { return std::sqrt(X * X + Y * Y); }
	T SizeSquared() const { return X * X + Y * Y; }
};
template <class T> const TBenchVector2<T> TBenchVector2<T>::ZeroVector;
typedef TBenchVector2<float> FVector2f;
struct FVector2D : TBenchVector2<double>
{
	using TBenchVector2<double>::TBenchVector2;
	FVector2D() = default;
	FVector2D(const TBenchVector2<double>& O) : TBenchVector2<double>(O) {}
	explicit inline FVector2D(const FVector& V);
};

struct FRotator;

struct FVector
{
	double X = 0, Y = 0, Z = 0;
	static const FVector ZeroVector, UpVector, RightVector, ForwardVector, BackwardVector, OneVector;
	FVector() = default;
	explicit FVector(double V) : X(V), Y(V), Z(V) {}
	FVector(double InX, double InY, double InZ) : X(InX), Y(InY), Z(InZ) {}
	explicit FVector(const FVector2D& V, double InZ) : X(V.X), Y(V.Y), Z(InZ) {}
	FVector operator+(const FVector& O) const { return { X + O.X, Y + O.Y, Z + O.Z }; }
	FVector operator-(const FVector& O) const { return { X - O.X, Y - O.Y, Z - O.Z }; }
	FVector operator-() const { return { -X, -Y, -Z }; }
	FVector operator*(double S) const { return { X * S, Y * S, Z * S }; }
	FVector operator*(const FVector& O) const { return { X * O.X, Y * O.Y, Z * O.Z }; }
	FVector operator/(double S) const { return { X / S, Y / S, Z / S }; }
	FVector& operator+=(const FVector& O) { X += O.X; Y += O.Y; Z += O.Z; return *this; }
	FVector& operator-=(const FVector& O) { X -= O.X; Y -= O.Y; Z -= O.Z; return *this; }
	FVector& operator*=(double S) { X *= S; Y *= S; Z *= S; return *this; }
	double operator|(const FVector& O) const { return X * O.X + Y * O.Y + Z * O.Z; }
	FVector operator^(const FVector& O) const { return { Y * O.Z - Z * O.Y, Z * O.X - X * O.Z, X * O.Y - Y * O.X }; }
	static FVector CrossProduct(const FVector& A, const FVector& B) { return A ^ B; }
	static double DotProduct(const FVector& A, const FVector& B) { return A | B; }
	static double Dist(const FVector& A, const FVector& B) { return (A - B).Size(); }
	static double DistSquared(const FVector& A, const FVector& B) { return (A - B).SizeSquared(); }
	static double Dist2D(const FVector& A, const FVector& B) { return (A - B).Size2D(); }
	double Size() const { return std::sqrt(X * X + Y * Y + Z * Z); }
	double Size2D() const { return std::sqrt(X * X + Y * Y); }
	double SizeSquared() const { return X * X + Y * Y + Z * Z; }
	double GetMax() const { return std::max({ X, Y, Z }); }
	double GetMin() const { return std::min({ X, Y, Z }); }
	FVector GetAbs() const { return { std::abs(X), std::abs(Y), std::abs(Z) }; }
	FVector ComponentMax(const FVector& O) const { return { std::max(X, O.X), std::max(Y, O.Y), std::max(Z, O.Z) }; }
	bool IsNearlyZero(double E = 1.e-4) const { return std::abs(X) <= E && std::abs(Y) <= E && std::abs(Z) <= E; }
	bool Equals(const FVector& O, double E = 1.e-4) const { return (*this - O).IsNearlyZero(E); }
	FVector GetSafeNormal(double E = 1.e-8, const FVector& Else = ZeroVector) const { const double S = SizeSquared(); return S < E ? Else : *this / std::sqrt(S); }
	FVector GetSafeNormal2D(double E = 1.e-8, const FVector& Else = ZeroVector) const { return FVector(X, Y, 0.0).GetSafeNormal(E, Else); }
	inline FVector RotateAngleAxis(double Degrees, const FVector& Axis) const;
	inline FRotator Rotation() const;
};
inline FVector operator*(double S, const FVector& V) { return V * S; }
inline const FVector FVector::ZeroVector(0, 0, 0), FVector::UpVector(0, 0, 1), FVector::RightVector(0, 1, 0), FVector::ForwardVector(1, 0, 0), FVector::BackwardVector(-1, 0, 0), FVector::OneVector(1, 1, 1);
inline FVector2D::FVector2D(const FVector& V) : TBenchVector2<double>(V.X, V.Y) {}

struct FVector3f
{
	float X = 0, Y = 0, Z = 0;
	static const FVector3f ZeroVector;
	FVector3f() = default;
	FVector3f(float A, float B, float C) : X(A), Y(B), Z(C) {}
	FVector3f operator/(float S) const { return { X / S, Y / S, Z / S }; }
	static float DistSquared(const FVector3f& A, const FVector3f& B) { return FMath::Square(A.X - B.X) + FMath::Square(A.Y - B.Y) + FMath::Square(A.Z - B.Z); }
	bool Equals(const FVector3f& O, float E) const { return std::abs(X - O.X) <= E && std::abs(Y - O.Y) <= E && std::abs(Z - O.Z) <= E; }
};
inline const FVector3f FVector3f::ZeroVector(0, 0, 0);

struct FBox2D
{
	FVector2D Min, Max;
	bool bIsValid = false;
	FBox2D() = default;
	explicit FBox2D(EForceInit) {}
	FBox2D(const FVector2D& A, const FVector2D& B) : Min(A), Max(B), bIsValid(true) {}
	bool IsInsideOrOn(const FVector2D& P) const { return P.X >= Min.X && P.X <= Max.X && P.Y >= Min.Y && P.Y <= Max.Y; }
};

struct FQuat
{
	double X = 0, Y = 0, Z = 0, W = 1;
	static const FQuat Identity;
	FQuat() = default;
	FQuat(double A, double B, double C, double D) : X(A), Y(B), Z(C), W(D) {}
	FQuat(const FVector& Axis, double Angle) { const double S = std::sin(Angle / 2); X = Axis.X * S; Y = Axis.Y * S; Z = Axis.Z * S; W = std::cos(Angle / 2); }
	FVector RotateVector(const FVector& V) const { const FVector Q(X, Y, Z); const FVector T = (Q ^ V) * 2.0; return V + T * W + (Q ^ T); }
	FQuat operator*(const FQuat& O) const
	{
		const FVector A(X, Y, Z), B(O.X, O.Y, O.Z), V = B * W + A * O.W + (A ^ B);
		return { V.X, V.Y, V.Z, W * O.W - (A | B) };
	}
	FVector GetUpVector() const { return RotateVector(FVector(0, 0, 1)); }
	FVector GetForwardVector() const { return RotateVector(FVector(1, 0, 0)); }
	static FQuat FindBetweenNormals(const FVector& A, const FVector& B)
	{
		const double D = A | B;
		if (D < -0.999999) { const FVector Axis = (std::abs(A.X) > 0.9 ? FVector(0, 1, 0) : FVector(1, 0, 0)) ^ A; return FQuat(Axis.GetSafeNormal(), 3.14159265358979); }
		const FVector C = A ^ B;
		const double L = std::sqrt(C.SizeSquared() + (1 + D) * (1 + D));
		return { C.X / L, C.Y / L, C.Z / L, (1 + D) / L };
	}
	static FQuat Slerp(const FQuat& A, const FQuat& InB, double T)
	{
		FQuat B = InB;
		double D = A.X * B.X + A.Y * B.Y + A.Z * B.Z + A.W * B.W;
		if (D < 0) { B = { -B.X, -B.Y, -B.Z, -B.W }; D = -D; }
		double P = 1 - T, Q = T;
		if (D < 0.9999) { const double O = std::acos(D), S = std::sin(O); P = std::sin(P * O) / S; Q = std::sin(T * O) / S; }
		return { A.X * P + B.X * Q, A.Y * P + B.Y * Q, A.Z * P + B.Z * Q, A.W * P + B.W * Q };
	}
};
inline const FQuat FQuat::Identity(0, 0, 0, 1);
inline FVector FVector::RotateAngleAxis(double Degrees, const FVector& Axis) const { return FQuat(Axis, FMath::DegreesToRadians(Degrees)).RotateVector(*this); }

struct FRotator
{
	double Pitch = 0, Yaw = 0, Roll = 0;
	static const FRotator ZeroRotator;
	FRotator() = default;
	FRotator(double P, double Y, double R) : Pitch(P), Yaw(Y), Roll(R) {}
	FVector Vector() const { const double P = FMath::DegreesToRadians(Pitch), Y = FMath::DegreesToRadians(Yaw); return { std::cos(P) * std::cos(Y), std::cos(P) * std::sin(Y), std::sin(P) }; }
};
inline const FRotator FRotator::ZeroRotator(0, 0, 0);
inline FRotator FVector::Rotation() const { return FRotator(FMath::RadiansToDegrees(std::atan2(Z, Size2D())), FMath::RadiansToDegrees(std::atan2(Y, X)), 0); }

struct FRotationMatrix
{
	FVector Axes[3];
	explicit FRotationMatrix(const FRotator& R)
	{
		const double P = FMath::DegreesToRadians(R.Pitch), Y = FMath::DegreesToRadians(R.Yaw), L = FMath::DegreesToRadians(R.Roll);
		const double SP = std::sin(P), CP = std::cos(P), SY = std::sin(Y), CY = std::cos(Y), SR = std::sin(L), CR = std::cos(L);
		Axes[0] = { CP * CY, CP * SY, SP };
		Axes[1] = { SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP };
		Axes[2] = { -(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP };
	}
	FVector GetUnitAxis(EAxis::Type Axis) const { return Axes[Axis - 1]; }
	static FRotationMatrix MakeFromX(const FVector& X) { return MakeFromXY(X, std::abs(X.GetSafeNormal().Z) < 0.99 ? FVector(0, 0, 1) ^ X : FVector(0, 1, 0)); }
	static FRotationMatrix MakeFromXY(const FVector& X, const FVector& Y)
	{
		FRotationMatrix M(FRotator::ZeroRotator);
		M.Axes[0] = X.GetSafeNormal();
		M.Axes[2] = (M.Axes[0] ^ Y.GetSafeNormal()).GetSafeNormal();
		M.Axes[1] = M.Axes[2] ^ M.Axes[0];
		return M;
	}
	FQuat ToQuat() const
	{
		const double M00 = Axes[0].X, M10 = Axes[0].Y, M20 = Axes[0].Z, M01 = Axes[1].X, M11 = Axes[1].Y, M21 = Axes[1].Z, M02 = Axes[2].X, M12 = Axes[2].Y, M22 = Axes[2].Z;
		const double T = M00 + M11 + M22;
		if (T > 0) { const double S = std::sqrt(T + 1) * 2; return { (M21 - M12) / S, (M02 - M20) / S, (M10 - M01) / S, S / 4 }; }
		if (M00 > M11 && M00 > M22) { const double S = std::sqrt(1 + M00 - M11 - M22) * 2; return { S / 4, (M01 + M10) / S, (M02 + M20) / S, (M21 - M12) / S }; }
		if (M11 > M22) { const double S = std::sqrt(1 + M11 - M00 - M22) * 2; return { (M01 + M10) / S, S / 4, (M12 + M21) / S, (M02 - M20) / S }; }
		const double S = std::sqrt(1 + M22 - M00 - M11) * 2;
		return { (M02 + M20) / S, (M12 + M21) / S, S / 4, (M10 - M01) / S };
	}
};

struct FTransform
{
	FQuat Rotation;
	FVector Location, Scale = FVector(1.0);
	FTransform() = default;
	FTransform(const FQuat& R, const FVector& L, const FVector& S) : Rotation(R), Location(L), Scale(S) {}
	FVector GetLocation() const { return Location; }
};

struct FLinearColor
{
	float R = 0, G = 0, B = 0, A = 1;
	static const FLinearColor White;
	FLinearColor() = default;
	constexpr FLinearColor(float InR, float InG, float InB, float InA = 1.f) : R(InR), G(InG), B(InB), A(InA) {}
	FLinearColor operator*(const FLinearColor& O) const { return { R * O.R, G * O.G, B * O.B, A * O.A }; }
	FLinearColor operator*(float S) const { return { R * S, G * S, B * S, A * S }; }
	FLinearColor operator+(const FLinearColor& O) const { return { R + O.R, G + O.G, B + O.B, A + O.A }; }
	FLinearColor operator-(const FLinearColor& O) const { return { R - O.R, G - O.G, B - O.B, A - O.A }; }
};
inline const FLinearColor FLinearColor::White(1, 1, 1, 1);

inline FVector FMath::VRand() { for (;;) { const FVector V(FRand() * 2 - 1, FRand() * 2 - 1, FRand() * 2 - 1); const double L = V.SizeSquared(); if (L <= 1 && L > 1.e-4) { return V / std::sqrt(L); } } }
inline FVector FMath::VRandCone(const FVector& Dir, float HalfAngle)
{
	if (HalfAngle <= 0.f) { return Dir.GetSafeNormal(); }
	const double Phi = FRand() * 2 * 3.14159265358979, Cosine = 1 - FRand() * (1 - std::cos(std::min<double>(HalfAngle, 3.14159))), Sine = std::sqrt(std::max(0.0, 1 - Cosine * Cosine));
	const FVector D = Dir.GetSafeNormal(), A = (std::abs(D.Z) < 0.9 ? D ^ FVector::UpVector : D ^ FVector::ForwardVector).GetSafeNormal(), B = D ^ A;
	return D * Cosine + A * (std::cos(Phi) * Sine) + B * (std::sin(Phi) * Sine);
}
inline FVector2D FMath::RandPointInCircle(float Radius) { const double A = FRand() * 2 * 3.14159265, R = std::sqrt(FRand()) * Radius; return FVector2D(std::cos(A) * R, std::sin(A) * R); }

// Containers and text

template <int32 N> struct TInlineAllocator {};
struct FBenchHeap {};

template <class T, class Alloc = FBenchHeap> class TArray
{
public:
	// bool would be packed by the standard library
	using Item = T;
	std::vector<Item> Data_;
	TArray() = default;
	TArray(std::initializer_list<T> L) : Data_(L) {}
	int32 Num() const { return static_cast<int32>(Data_.size()); }
	bool IsEmpty() const { return Data_.empty(); }
	bool IsValidIndex(int32 I) const { return I >= 0 && I < Num(); }
	T& operator[](int32 I) { if (!IsValidIndex(I)) { std::fprintf(stderr, "array index %d of %d\n", I, Num()); std::abort(); } return Data_[I]; }
	const T& operator[](int32 I) const { return const_cast<TArray*>(this)->operator[](I); }
	int32 Add(const T& V) { Data_.push_back(V); return Num() - 1; }
	int32 AddDefaulted(int32 Count = 1) { const int32 First = Num(); Data_.resize(Data_.size() + Count); return First; }
	T& AddDefaulted_GetRef() { Data_.emplace_back(); return Data_.back(); }
	void Append(const T* P, int32 Count) { Data_.insert(Data_.end(), P, P + Count); }
	T Pop() { T V = Data_.back(); Data_.pop_back(); return V; }
	T& Last() { return Data_.back(); }
	void Reset() { Data_.clear(); }
	void SetNum(int32 N) { Data_.resize(N); }
	void SetNumUninitialized(int32 N) { Data_.resize(N); }
	void Init(const T& V, int32 N) { Data_.assign(N, V); }
	void RemoveAt(int32 I) { Data_.erase(Data_.begin() + I); }
	void RemoveAtSwap(int32 I) { Data_[I] = Data_.back(); Data_.pop_back(); }
	template <class P> int32 RemoveAll(P Predicate) { const int32 Old = Num(); Data_.erase(std::remove_if(Data_.begin(), Data_.end(), Predicate), Data_.end()); return Old - Num(); }
	template <class P> void Sort(P Predicate) { std::stable_sort(Data_.begin(), Data_.end(), Predicate); }
	T* GetData() { return Data_.data(); }
	const T* GetData() const { return Data_.data(); }
	auto begin() { return Data_.begin(); }
	auto end() { return Data_.end(); }
	auto begin() const { return Data_.begin(); }
	auto end() const { return Data_.end(); }
};

template <class T> class TConstArrayView
{
	const T* P = nullptr;
	int32 N = 0;
public:
	TConstArrayView() = default;
	template <class A> TConstArrayView(const TArray<T, A>& V) : P(V.GetData()), N(V.Num()) {}
	int32 Num() const { return N; }
	const T& operator[](int32 I) const { return P[I]; }
	const T* begin() const { return P; }
	const T* end() const { return P + N; }
};

template <class K, class V> class TMap
{
	std::map<K, V> M;
public:
	V* Find(const K& Key) { auto I = M.find(Key); return I == M.end() ? nullptr : &I->second; }
	void Add(const K& Key, const V& Value) { M[Key] = Value; }
};

class FString
{
	std::wstring S;
public:
	FString() = default;
	FString(const TCHAR* T) : S(T) {}
	const TCHAR* operator*() const { return S.c_str(); }
	FString operator/(const TCHAR* T) const { return FString((S + L"/" + T).c_str()); }
	template <class... A> static FString Printf(const TCHAR* Format, A... Args) { wchar_t B[1024]; std::swprintf(B, 1024, Format, Args...); return FString(B); }
};

struct FName
{
	std::wstring S;
	FName() = default;
	FName(const TCHAR* T) : S(T) {}
};
inline const FName NAME_None;

struct FPackageName
{
	static bool DoesPackageExist(const FString&) { return true; }
	static FString GetShortName(const FString& S) { const std::wstring T(*S); return FString(T.substr(T.rfind(L'/') + 1).c_str()); }
};

template <class Sig> class TFunction;
template <class R, class... A> class TFunction<R(A...)> : public std::function<R(A...)> { using std::function<R(A...)>::function; };

#define DECLARE_MULTICAST_DELEGATE_TwoParams(Name, A, B) struct Name { void Broadcast(A, B) {} };

// Objects. Nothing is ever freed, and what was destroyed is remembered.

class UWorld;
class UObject
{
public:
	UObject* Outer = nullptr;
	bool bGone = false;
	virtual ~UObject() = default;
	virtual UWorld* GetWorld() const { return Outer ? Outer->GetWorld() : nullptr; }
};

template <class T> class TObjectPtr
{
	T* P = nullptr;
public:
	TObjectPtr() = default;
	TObjectPtr(T* In) : P(In) {}
	operator T*() const { return P; }
	T* operator->() const { return P; }
	T* Get() const { return P; }
};

template <class T> class TWeakObjectPtr
{
	T* P = nullptr;
public:
	TWeakObjectPtr() = default;
	TWeakObjectPtr(T* In) : P(In) {}
	T* Get() const { return P && !P->bGone ? P : nullptr; }
	bool IsValid() const { return Get() != nullptr; }
	bool IsExplicitlyNull() const { return P == nullptr; }
	void Reset() { P = nullptr; }
	T* operator->() const { return Get(); }
};

template <class T, class U> T* Cast(U* O) { return dynamic_cast<T*>(static_cast<UObject*>(O)); }
template <class T, class U> T* Cast(const TObjectPtr<U>& O) { return dynamic_cast<T*>(static_cast<UObject*>(O.Get())); }
template <class T> T* NewObject(UObject* Outer);

class UClass : public UObject {};
class UStaticMesh : public UObject { public: struct FBounds { FVector BoxExtent = FVector(50.0); }; FBounds GetBounds() const { return {}; } };
class UTexture2D : public UObject { public: std::wstring Name; };
class UMaterialInterface : public UObject { public: std::wstring Name; };
class UMaterialInstanceDynamic : public UMaterialInterface
{
public:
	static UMaterialInstanceDynamic* Create(UMaterialInterface* Parent, UObject* InOuter) { auto* M = new UMaterialInstanceDynamic; M->Outer = InOuter; M->Name = Parent ? Parent->Name : L""; return M; }
	void SetTextureParameterValue(const FName& Key, UTexture2D* V) { if (Key.S == L"Sheet" && V) { Sheet = V->Name; } }
	std::wstring Sheet = L"-";
	void SetScalarParameterValue(const FName&, float) {}
	void SetVectorParameterValue(const FName& Key, const FLinearColor& V) { if (Key.S == L"Color") { Color = V; } }
	FLinearColor Color;
};
class UNiagaraSystem : public UObject {};

/** Every asset that is asked for exists, apart from Niagara systems. */
template <class T> T* LoadObject(UObject*, const TCHAR* Path)
{
	const std::wstring Name(Path);
	UObject* Made = nullptr;
	if (Name.find(L"T_FX_") != std::wstring::npos) { auto* V = new UTexture2D; V->Name = Name; Made = V; }
	else if (Name.find(L"M_FX_") != std::wstring::npos) { auto* V = new UMaterialInterface; V->Name = Name; Made = V; }
	return dynamic_cast<T*>(Made);
}
namespace ConstructorHelpers { template <class T> struct FObjectFinder { T* Object; explicit FObjectFinder(const TCHAR*) : Object(new T) {} }; }

struct FSoftObjectPath
{
	std::wstring S;
	FSoftObjectPath() = default;
	explicit FSoftObjectPath(const FString& In) : S(*In) {}
	bool IsNull() const { return S.empty(); }
	FString GetLongPackageName() const { return FString(S.c_str()); }
	bool operator<(const FSoftObjectPath& O) const { return S < O.S; }
};
struct FSoftClassPath : FSoftObjectPath { using FSoftObjectPath::FSoftObjectPath; template <class T> UClass* TryLoadClass() const { return nullptr; } };

namespace EComponentMobility { enum Type { Static, Stationary, Movable }; }
namespace ECollisionEnabled { enum Type { NoCollision, QueryOnly }; }
namespace EAttachLocation { enum Type { SnapToTarget }; }
enum class ELightUnits : uint8 { Unitless, Candelas };
enum class ESpawnActorCollisionHandlingMethod : uint8 { Undefined, AlwaysSpawn };
struct FAttachmentTransformRules { static const FAttachmentTransformRules KeepRelativeTransform; };
inline const FAttachmentTransformRules FAttachmentTransformRules::KeepRelativeTransform;
enum ETickingGroup { TG_PrePhysics, TG_PostPhysics, TG_PostUpdateWork };
enum ELevelTick { LEVELTICK_All };
struct FTickFunction { bool bCanEverTick = false; bool bStartWithTickEnabled = true; ETickingGroup TickGroup = TG_PrePhysics; };
typedef FTickFunction FActorComponentTickFunction;

class AActor;
class UActorComponent : public UObject
{
public:
	AActor* GetOwner() const;
	void RegisterComponent() {}
};
class USceneComponent : public UActorComponent
{
public:
	USceneComponent* Parent = nullptr;
	FVector Relative, RelativeScale = FVector(1.0);
	FRotator Turned;
	bool bVisible = true;
	void SetMobility(EComponentMobility::Type) {}
	void SetupAttachment(USceneComponent* In) { Parent = In; }
	void AttachToComponent(USceneComponent* In, const FAttachmentTransformRules&) { Parent = In; }
	FVector GetComponentLocation() const { return Parent ? Parent->GetComponentLocation() + Relative : Relative; }
	FVector GetComponentScale() const { return Parent ? Parent->GetComponentScale() * RelativeScale : RelativeScale; }
	FVector GetForwardVector() const { return Turned.Vector(); }
	void SetWorldLocation(const FVector& V) { Relative = Parent ? V - Parent->GetComponentLocation() : V; }
	void SetRelativeLocation(const FVector& V) { Relative = V; }
	void SetRelativeScale3D(const FVector& V) { RelativeScale = V; }
	void SetVisibility(bool b) { bVisible = b; }
	bool GetVisibleFlag() const { return bVisible; }
	void SetHiddenInGame(bool) {}
};
class UPrimitiveComponent : public USceneComponent
{
public:
	TMap<int32, UMaterialInterface*> Materials;
	FTransform World;
	int32 Priority = 0;
	void SetCollisionEnabled(ECollisionEnabled::Type) {}
	void SetGenerateOverlapEvents(bool) {}
	void SetCanEverAffectNavigation(bool) {}
	void SetCastShadow(bool) {}
	void SetReceivesDecals(bool) {}
	void SetVisibleInRayTracing(bool) {}
	void SetAffectDynamicIndirectLighting(bool) {}
	void SetTranslucentSortPriority(int32 V) { Priority = V; }
	void SetMaterial(int32 I, UMaterialInterface* M) { Materials.Add(I, M); }
	UMaterialInterface* GetMaterial(int32 I) { UMaterialInterface** M = Materials.Find(I); return M ? *M : nullptr; }
	void SetWorldTransform(const FTransform& T) { World = T; }
};
class UInstancedStaticMeshComponent;
class UPointLightComponent;
inline std::vector<UInstancedStaticMeshComponent*>& BenchMeshes() { static std::vector<UInstancedStaticMeshComponent*> All; return All; }
inline std::vector<UPointLightComponent*>& BenchLights() { static std::vector<UPointLightComponent*> All; return All; }
class UStaticMeshComponent : public UPrimitiveComponent { public: bool SetStaticMesh(UStaticMesh*) { return true; } };
class UInstancedStaticMeshComponent : public UStaticMeshComponent
{
public:
	bool bDisableCollision = false;
	int32 Floats = 0;
	UInstancedStaticMeshComponent() { BenchMeshes().push_back(this); }
	TArray<FTransform> Instances;
	TArray<float> Custom;
	void SetNumCustomDataFloats(int32 N) { Floats = N; }
	int32 GetInstanceCount() const { return Instances.Num(); }
	TArray<int32> AddInstances(const TArray<FTransform>& In, bool, bool, bool) { for (const FTransform& T : In) { Instances.Add(T); } Custom.SetNum(Instances.Num() * Floats); return {}; }
	bool BatchUpdateInstancesTransforms(int32 First, const TArray<FTransform>& In, bool, bool, bool) { for (int32 I = 0; I < In.Num(); ++I) { Instances[First + I] = In[I]; } return true; }
	void SetCustomData(int32 First, int32 Last, TConstArrayView<float> In, bool) { for (int32 I = 0; I < (Last - First + 1) * Floats; ++I) { Custom[First * Floats + I] = In[I]; } }
};
class UPointLightComponent : public USceneComponent
{
public:
	FLinearColor Color;
	float Intensity = 0.f, Radius = 0.f;
	bool bShadows = false;
	UPointLightComponent() { BenchLights().push_back(this); }
	void SetCastShadows(bool b) { bShadows = b; }
	void SetIntensityUnits(ELightUnits) {}
	void SetSourceRadius(float) {}
	void SetLightColor(const FLinearColor& C) { Color = C; }
	void SetAttenuationRadius(float R) { Radius = R; }
	void SetVolumetricScatteringIntensity(float) {}
	void SetIntensity(float I) { Intensity = I; }
};

class AActor : public UObject
{
public:
	FTickFunction PrimaryActorTick;
	TObjectPtr<USceneComponent> RootComponent;
	UWorld* World = nullptr;
	AActor() { RootComponent = new USceneComponent; RootComponent->Outer = this; }
	UWorld* GetWorld() const override { return World; }
	USceneComponent* GetRootComponent() const { return RootComponent; }
	FVector GetActorLocation() const { return RootComponent ? RootComponent->GetComponentLocation() : FVector::ZeroVector; }
	template <class T> T* CreateDefaultSubobject(const TCHAR*) { return NewObject<T>(this); }
	virtual void PostInitializeComponents() {}
	virtual void Tick(float) {}
};
inline AActor* UActorComponent::GetOwner() const { for (UObject* O = Outer; O; O = O->Outer) { if (AActor* A = dynamic_cast<AActor*>(O)) { return A; } } return nullptr; }
template <class T> T* NewObject(UObject* InOuter) { T* V = new T; V->Outer = InOuter; return V; }

class APawn : public AActor {};
class APlayerCameraManager : public AActor
{
public:
	FVector Place;
	FRotator Look;
	FVector GetCameraLocation() const { return Place; }
	FRotator GetCameraRotation() const { return Look; }
};
class UCameraShakeBase : public UObject {};
class APlayerController : public AActor
{
public:
	TObjectPtr<APlayerCameraManager> PlayerCameraManager;
	APawn* Pawn = nullptr;
	APawn* GetPawn() const { return Pawn; }
	void ClientStartCameraShake(UClass*, float) {}
};

struct FActorSpawnParameters { ESpawnActorCollisionHandlingMethod SpawnCollisionHandlingOverride; };
class UWorld : public UObject
{
public:
	bool bIsTearingDown = false;
	double Seconds = 0.0;
	std::vector<AActor*> Actors;
	APlayerController* Player = nullptr;
	UWorld* GetWorld() const override { return const_cast<UWorld*>(this); }
	bool IsGameWorld() const { return true; }
	double GetTimeSeconds() const { return Seconds; }
	APlayerController* GetFirstPlayerController() const { return Player; }
	template <class T> T* SpawnActor(const FVector&, const FRotator&, const FActorSpawnParameters&) { T* A = new T; A->World = this; Actors.push_back(A); static_cast<AActor*>(A)->PostInitializeComponents(); return A; }
};
template <class T> class TActorIterator
{
	T* Found = nullptr;
public:
	explicit TActorIterator(const UWorld* World) { for (AActor* A : World->Actors) { if ((Found = dynamic_cast<T*>(A)) != nullptr) { break; } } }
	explicit operator bool() const { return Found != nullptr; }
	T* operator*() const { return Found; }
};

class IConsoleVariable { public: float GetFloat() const { return 1.f; } int32 GetInt() const { return 2; } };
class IConsoleManager { public: static IConsoleManager& Get() { static IConsoleManager M; return M; } IConsoleVariable* FindConsoleVariable(const TCHAR*) { return nullptr; } };
template <class T> struct TAutoConsoleVariable { T V; TAutoConsoleVariable(const TCHAR*, T In, const TCHAR*) : V(In) {} T GetValueOnGameThread() const { return V; } };
struct UNiagaraFunctionLibrary
{
	static void SpawnSystemAtLocation(const UObject*, UNiagaraSystem*, FVector, FRotator) {}
	static void SpawnSystemAttached(UNiagaraSystem*, USceneComponent*, FName, FVector, FRotator, EAttachLocation::Type, bool) {}
};
