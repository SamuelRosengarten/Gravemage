using UnrealBuildTool;

public class RPG : ModuleRules
{
	public RPG(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput",
			"Niagara", "UMG", "Slate", "SlateCore",
			"Json", "JsonUtilities", "RHI", "RenderCore"
		});

		// Includes are written relative to the module root: #include "Core/RPGTypes.h"
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
