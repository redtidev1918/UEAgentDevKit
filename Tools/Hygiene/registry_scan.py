"""Runs inside a disposable UE editor commandlet."""

import json
import os
from pathlib import Path
import unreal

registry = unreal.AssetRegistryHelpers.get_asset_registry()
registry.search_all_assets(True)
options = unreal.AssetRegistryDependencyOptions()
for key in (
    "include_soft_package_references",
    "include_hard_package_references",
    "include_searchable_names",
    "include_soft_management_references",
    "include_hard_management_references",
):
    options.set_editor_property(key, True)
packages = sorted(
    {str(a.package_name) for a in registry.get_assets_by_path("/Game", recursive=True)}
)
rows = {
    name: sorted(map(str, registry.get_referencers(name, options) or []))
    for name in packages
}
Path(os.environ["DEVKIT_ASSET_REPORT"]).write_text(
    json.dumps(
        dict(
            referencers=rows,
            scope="Asset Registry only; dynamic loads and entry maps remain protected",
        )
    ),
    encoding="utf8",
)
