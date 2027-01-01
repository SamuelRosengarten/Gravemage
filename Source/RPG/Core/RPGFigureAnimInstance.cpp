#include "Core/RPGFigureAnimInstance.h"

#include "Animation/AnimationPoseData.h"
#include "Animation/AnimNodeBase.h"
#include "Animation/AnimSequence.h"
#include "AnimationRuntime.h"

namespace RPGFigurePrivate
{
	/** See human_bones in Tools/Blender/courtiers.py. */
	const FName HeadBone(TEXT("head"));
	const FName ChestBone(TEXT("body"));
	constexpr float ChestShare = 0.33f;

	void Sample(const UAnimSequence* Sequence, double Time, FPoseContext& Output)
	{
		if (!Sequence)
		{
			Output.ResetToRefPose();
			return;
		}
		FAnimationPoseData Data(Output);
		Sequence->GetAnimationPose(Data, FAnimExtractContext(FMath::Clamp(Time, 0.0, static_cast<double>(Sequence->GetPlayLength()))));
	}

	/** Lays another clip over what is there. */
	void Lay(const UAnimSequence* Sequence, double Time, float Weight, FPoseContext& Output)
	{
		if (!Sequence || Weight <= 0.f)
		{
			return;
		}
		if (Weight >= 1.f)
		{
			Sample(Sequence, Time, Output);
			return;
		}
		FPoseContext Other(Output);
		Sample(Sequence, Time, Other);
		FAnimationPoseData Result(Output);
		const FAnimationPoseData Second(Other);
		FAnimationRuntime::BlendTwoPosesTogetherInPlace(Result, Second, 1.f - Weight);
	}

	/** Turns a bone around the axes of the whole body and not its own, which may point anywhere after the export. */
	void Turn(FCompactPose& Pose, FName Bone, const FRotator& By)
	{
		const FBoneContainer& Bones = Pose.GetBoneContainer();
		const int32 MeshIndex = Bones.GetPoseBoneIndexForBoneName(Bone);
		if (MeshIndex == INDEX_NONE)
		{
			return;
		}
		const FCompactPoseBoneIndex Index = Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(MeshIndex));
		if (Index.GetInt() == INDEX_NONE)
		{
			return;
		}
		FQuat Parent = FQuat::Identity;
		for (FCompactPoseBoneIndex Up = Pose.GetParentBoneIndex(Index); Up.GetInt() != INDEX_NONE; Up = Pose.GetParentBoneIndex(Up))
		{
			Parent = Pose[Up].GetRotation() * Parent;
		}
		Pose[Index].SetRotation((Parent.Inverse() * By.Quaternion() * Parent * Pose[Index].GetRotation()).GetNormalized());
	}
}

void FRPGFigureProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);
	Pose = CastChecked<URPGFigureAnimInstance>(InAnimInstance)->Pose;
}

bool FRPGFigureProxy::Evaluate(FPoseContext& Output)
{
	using namespace RPGFigurePrivate;
	Sample(Pose.Loop, Pose.LoopTime, Output);
	Lay(Pose.From, Pose.FromTime, Pose.FromWeight, Output);
	Lay(Pose.Act, Pose.ActTime, Pose.ActWeight, Output);
	if (!Pose.Look.IsNearlyZero())
	{
		Turn(Output.Pose, ChestBone, Pose.Look * ChestShare);
		Turn(Output.Pose, HeadBone, Pose.Look * (1.f - ChestShare));
	}
	return true;
}
