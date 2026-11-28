"""Run inside the generated movement lab before PIE. Called by Tools/pie_behavior.py."""
import unreal

directory = "/Game/DevKitMovement"
assets = unreal.EditorAssetLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()


def blueprint(name, parent):
    path = directory + "/" + name
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", parent)
    return tools.create_asset(name, directory, unreal.Blueprint, factory)


pawn_bp = blueprint("BP_InputPawn", unreal.DefaultPawn)
pawn = unreal.get_default_object(pawn_bp.generated_class())
pawn.modify()
pawn.set_editor_property("add_default_movement_bindings", bindings_enabled)
unreal.BlueprintEditorLibrary.compile_blueprint(pawn_bp)
if not assets.save_loaded_asset(pawn_bp, False):
    raise RuntimeError("Could not save test pawn")
mode_bp = blueprint("BP_InputMode", unreal.GameModeBase)
mode = unreal.get_default_object(mode_bp.generated_class())
mode.modify()
mode.set_editor_property("default_pawn_class", pawn_bp.generated_class())
unreal.BlueprintEditorLibrary.compile_blueprint(mode_bp)
if not assets.save_loaded_asset(mode_bp, False):
    raise RuntimeError("Could not save fixture game mode")
print(unreal.get_default_object(pawn_bp.generated_class()).get_editor_property("add_default_movement_bindings"))
