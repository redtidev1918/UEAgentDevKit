"""Seed a known Blueprint once in the disposable UE 5.9 TestHost."""
import unreal

directory = "/Game/DevKitPreview"
name = "BP_PreviewPawn"
assets = unreal.EditorAssetLibrary
if not assets.does_asset_exist(f"{directory}/{name}"):
    factory = unreal.BlueprintFactory()
    factory.set_editor_property("parent_class", unreal.DefaultPawn)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, directory, unreal.Blueprint, factory
    )
    if not asset:
        raise RuntimeError("Could not create the preview Blueprint")
    unreal.BlueprintEditorLibrary.compile_blueprint(asset)
    if not assets.save_loaded_asset(asset, False):
        raise RuntimeError("Could not save the preview Blueprint")
