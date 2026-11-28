using UnrealBuildTool;
public class ViewportCapture : ModuleRules {
    public ViewportCapture(ReadOnlyTargetRules Target) : base(Target) {
        PrivateDependencyModuleNames.AddRange(new[]{"Core","CoreUObject","Engine","Slate","SlateCore","MovieSceneCapture","RHI","RenderCore"});
    }
}
