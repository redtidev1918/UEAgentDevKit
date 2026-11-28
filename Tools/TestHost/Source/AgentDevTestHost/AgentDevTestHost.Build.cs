using UnrealBuildTool;

public class AgentDevTestHost : ModuleRules
{
    public AgentDevTestHost(ReadOnlyTargetRules Target) : base(Target)
    {
        PrivateDependencyModuleNames.AddRange(new[] { "Core", "CoreUObject", "Engine" });
    }
}
