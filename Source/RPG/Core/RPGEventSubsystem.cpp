#include "Core/RPGEventSubsystem.h"

#include "Engine/World.h"

URPGEventSubsystem* URPGEventSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	return World ? World->GetSubsystem<URPGEventSubsystem>() : nullptr;
}

void URPGEventSubsystem::PlayCue(const UObject* WorldContext, FName Cue)
{
	if (const URPGEventSubsystem* Events = Get(WorldContext))
	{
		Events->OnSoundCue.Broadcast(Cue);
	}
}
