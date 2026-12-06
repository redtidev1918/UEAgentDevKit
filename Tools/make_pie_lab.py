"""Create an isolated content-only test host using a locally available Monolith installation."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from Tools.Hygiene.lifecycle import begin, finish, budget, save
from Tools.Hygiene.recovery import ART, guarded
from Tools.Hygiene.audit import digest
from Tools.Hygiene.packages import exclusive
from Tools.Hygiene.storage import policy
from Tools.environment import find_engine, read_json
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--monolith", type=Path, required=True, help="Path to the locally licensed Monolith.uplugin")
parser.add_argument("--name", default="ProviderLab", help="New directory and uproject name under Artifacts/Labs")
parser.add_argument("--graph-providers", action="store_true", help="Also enable locally installed Nwiro and UmgMcp")
parser.add_argument("--movement-fixture", action="store_true", help="Use the editable input-binding regression blueprint")
args = parser.parse_args()
if not args.name.isidentifier() or args.monolith.name != "Monolith.uplugin":
    parser.error("Expected a simple project name and Monolith.uplugin")
source = args.monolith.resolve(strict=True)
dest = guarded(ART / "Labs" / args.name)
if dest.is_relative_to(source.parent):
    parser.error("Destination is inside the source plugin")
plugins = ["Monolith", "ModelContextProtocol", "EditorToolset"]
if args.graph_providers:
    plugins.extend(["NwiroIntegrationKit", "UmgMcp"])
project = dest / (args.name + ".uproject")
association = json.loads((ROOT / "Tools/TestHost/AgentDevTestHost.uproject").read_text())["EngineAssociation"]
def inputs(root, excluded, prefix=Path()):
    rows = {}
    for item in (root / prefix).iterdir():
        key = prefix / item.name
        if key.as_posix() in excluded:
            continue
        if item.is_symlink() or getattr(item.lstat(), "st_file_attributes", 0) & 1024:
            raise ValueError(f"Refusing linked lab input {item}")
        if item.is_dir():
            rows.update(inputs(root, excluded, key))
        else:
            rows[key.as_posix()] = digest(item)
    return rows


dest.parent.mkdir(parents=True, exist_ok=True)
with exclusive(dest.parent / (args.name + ".lock")):
    engine = find_engine(association, None) / "Engine"
    excluded = {".git", "Saved", "Intermediate"}
    plugin_inputs = inputs(source.parent, excluded)
    platform = "Mac" if sys.platform == "darwin" else "Win64"
    identity = dict(source=str(source), plugin=plugin_inputs, providers=plugins, movement=args.movement_fixture,
                    engine=str(engine), build=digest(engine / "Binaries" / platform / "UnrealEditor.modules"))
    generated = {"Saved", "Intermediate", "DerivedDataCache", "Plugins/Monolith/Intermediate",
                 "Plugins/Monolith/Saved", "lifecycle.json", "disk-budget.json", "lab-inputs.json"}
    if dest.exists():
        receipt = read_json(guarded(dest / "lab-inputs.json"))
        if (not policy()["reuseCompatibleLabs"] or receipt["identity"] != identity or
                receipt["files"] != inputs(dest, generated) or
                read_json(guarded(dest / "lifecycle.json"))["state"] != "READY"):
            parser.error("Lab inputs or contents changed. Preserve this lab and select another name.")
    else:
        dest.mkdir()
        begin(dest, source, "pie-lab", {"argv":sys.argv[1:]})
        budget(dest, sum((source.parent / name).stat().st_size for name in plugin_inputs), policy()["reserveGiB"])
        for name in plugin_inputs:
            output = dest / "Plugins/Monolith" / name
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source.parent / name, output)
        project.write_text(json.dumps(dict(FileVersion=3, EngineAssociation=association,
                           Plugins=[dict(Name=p, Enabled=True) for p in plugins]), indent=2), encoding="utf-8")
        if args.movement_fixture:
            (dest / "Config").mkdir()
            (dest / "Config/DefaultEngine.ini").write_text("[/Script/EngineSettings.GameMapsSettings]\n"
                "GlobalDefaultGameMode=/Game/DevKitMovement/BP_InputMode.BP_InputMode_C\n", encoding="utf-8")
        copied = inputs(dest, generated)
        if any(copied.get("Plugins/Monolith/" + name) != sha for name, sha in plugin_inputs.items()):
            raise ValueError("Plugin inputs changed during the copy")
        save(dest / "lab-inputs.json", dict(identity=identity, files=copied))
        finish(dest,"READY",project=str(project),engine_association=association)
    print(project)
