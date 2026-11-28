using UnrealBuildTool;

public class AgentDevTestHostEditorTarget : TargetRules
{
    public AgentDevTestHostEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("AgentDevTestHost");
    }
}
