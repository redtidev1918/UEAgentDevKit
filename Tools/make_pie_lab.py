"""Create an isolated content-only test host using a locally available Monolith installation."""
import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from Tools.Hygiene.lifecycle import begin, finish, budget
from Tools.Hygiene.recovery import ART
from Tools.Hygiene.audit import files
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--monolith", type=Path, required=True, help="Path to the locally licensed Monolith.uplugin")
parser.add_argument("--name", default="ProviderLab", help="New directory and uproject name under Artifacts/Labs")
parser.add_argument("--graph-providers", action="store_true", help="Also enable locally installed Nwiro and UmgMcp")
parser.add_argument("--movement-fixture", action="store_true", help="Use the editable input-binding regression blueprint")
args = parser.parse_args()
if not args.name.isidentifier() or args.monolith.name != "Monolith.uplugin":
    parser.error("Expected a simple project name and Monolith.uplugin")
source = args.monolith.resolve(strict=True)
dest = ART / "Labs" / args.name
if dest.is_relative_to(source.parent):
    parser.error("Destination is inside the source plugin")
dest.mkdir(parents=True, exist_ok=False)
begin(dest, source, "pie-lab", {"argv":sys.argv[1:]})
errors=[]
budget(dest,sum(size for _,size in files(source.parent,errors)))
if errors:
    raise OSError(errors[0])
shutil.copytree(source.parent, dest / "Plugins/Monolith", ignore=shutil.ignore_patterns(".git","Saved"))
plugins = ["Monolith", "ModelContextProtocol", "EditorToolset"]
if args.graph_providers:
    plugins.extend(["NwiroIntegrationKit", "UmgMcp"])
project = dest / (args.name + ".uproject")
association = json.loads((ROOT / "Tools/TestHost/AgentDevTestHost.uproject").read_text())["EngineAssociation"]
project.write_text(json.dumps(dict(FileVersion=3, EngineAssociation=association,
                   Plugins=[dict(Name=p, Enabled=True) for p in plugins]), indent=2), encoding="utf-8")
print(project)
if args.movement_fixture:
    (dest / "Config").mkdir()
    (dest / "Config/DefaultEngine.ini").write_text("[/Script/EngineSettings.GameMapsSettings]\n"
        "GlobalDefaultGameMode=/Game/DevKitMovement/BP_InputMode.BP_InputMode_C\n", encoding="utf-8")
finish(dest,"READY",project=str(project),engine_association=association)
