"""Run three isolated Monolith animation acceptance probes against engine tutorial assets."""
import argparse
import asyncio
import json
import math
from pathlib import Path
import sys
import time
import traceback
import uuid

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from mcp_readback import call
from scenario import connect_monolith
from Tools.Hygiene.lifecycle import begin, finish, save
from Tools.Hygiene.recovery import ART


ENGINE = "/Engine/Tutorial/SubEditors/TutorialAssets/Character/"
SKELETON, MESH, IDLE, WALK = [ENGINE + suffix for suffix in (
    "TutorialTPP_Skeleton", "TutorialTPP", "Tutorial_Idle", "Tutorial_Walk_Fwd")]


async def verify(connection, run):
    project = Path(connection["project"]).resolve()
    root = "/Game/DevKitRuntimeProof/" + run.name.replace("-", "_")
    abp, montage = root + "/ABP_Probe", root + "/MT_Probe"
    label = run.name.replace("-", "_")
    verdict = {key: "NOT_RUN" for key in ("layered_blend", "state_machine", "montage")}

    def stamp(action, detail):
        with (run / "calls.jsonl").open("a", encoding="utf8") as file:
            file.write(json.dumps(dict(action=action, detail=detail, monotonic=time.monotonic())) + "\n")

    async with streamablehttp_client(connection["endpoint"]) as io, ClientSession(*io[:2]) as session:
        assert (await session.initialize()).serverInfo.name.lower() == "monolith"

        async def rpc(tool, action, **params):
            result = await call(session, tool + "_query", dict(action=action, params=params))
            stamp(action, result)
            return result

        async def anim(action, **params):
            return await rpc("animation", action, asset_path=abp, **params)

        async def py(code):
            result = await rpc("editor", "run_python", unattended=True, command=f"exec({code!r}, {{}})")
            assert result["ok"], result
            return json.loads(result["output"][-1]["output"])

        async def node(node_type, **params):
            return (await anim("add_anim_graph_node", node_type=node_type, **params))["node_name"]

        async def wire(source, target, pin, previous_pin="Pose"):
            return await anim("connect_anim_graph_pins", source_node=source, source_pin=previous_pin,
                              target_node=target, target_pin=pin, compile=False)

        async def freeze(player, **scope):
            await anim("set_anim_graph_node_property", node_id=player, property_path="PlayRate",
                       value="0", **scope)

        ctx = await py("""import json, unreal
print(json.dumps(dict(project=unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path()),
playing=bool(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()))))""")
        assert Path(ctx["project"]).resolve() == project and not ctx["playing"], ctx
        skeletal = await rpc("animation", "get_skeleton_info", asset_path=SKELETON)
        names = [bone["name"] for bone in skeletal["bones"]]

        def select(*candidates):
            return next(name for candidate in candidates for name in names if name.casefold() == candidate)

        hand = select("hand_r", "b_righthand", "r_hand", "b_hand_r")
        spine = select("spine_01", "b_spine1", "spine1", "b_spine")
        pelvis = select("pelvis", "b_pelvis", "hips")
        foot = select("foot_l", "b_leftfoot", "l_foot", "b_foot_l")
        await anim("create_anim_blueprint", skeleton_path=SKELETON)
        for name, kind, default in (("ProbeWeight", "float", "0"), ("ProbeGo", "bool", "false"),
                                    ("ProbeReturn", "bool", "false")):
            await rpc("blueprint", "add_variable", asset_path=abp, name=name, type=kind, default_value=default)
        machine = await anim("build_state_machine", state_machine_name="ProbeMachine",
                             states=[{"name": "Idle"}, {"name": "Move"}], entry_state="Idle",
                             transitions=[{"from": "Idle", "to": "Move", "rule": "ProbeGo"},
                                          {"from": "Move", "to": "Idle", "rule": "ProbeReturn"}])
        machine_id = machine.get("node_name") or machine.get("node_id")
        if not machine_id:
            graph = await anim("get_nodes", graph_name="AnimGraph", include_anim_graph=True)
            machine_id = next(row["name"] for row in graph["nodes"]
                              if "StateMachine" in str(row) and "AnimGraphNode_StateMachine" in row["name"])
        for state, clip in (("Idle", IDLE), ("Move", WALK)):
            player = await node("SequencePlayer", state_name=state, graph_name="ProbeMachine", anim_asset=clip)
            await anim("set_state_result_source", machine_name="ProbeMachine", state_name=state, source_node=player)
            await freeze(player, graph_name="ProbeMachine", state_name=state)
        overlay = await node("SequencePlayer", anim_asset=WALK)
        await freeze(overlay, graph_name="AnimGraph")
        layered = await node("LayeredBoneBlend")
        await anim("set_layered_blend_bones", node_id=layered, layers=[{"bones": [{"bone": spine, "depth": 0}]}])
        await wire(machine_id, layered, "BasePose")
        await wire(overlay, layered, "BlendPoses_0")
        await anim("set_anim_node_pin_binding", node_id=layered, pin="BlendWeights_0",
                   array_index=0, path=["ProbeWeight"])
        slot = (await anim("add_slot_node", slot_name="DefaultSlot", source_node=layered))["node_name"]
        await anim("set_output_pose_source", source_node=slot)
        compiler = await rpc("blueprint", "compile_blueprint", asset_path=abp)
        assert not compiler.get("errors") and not compiler.get("error_count"), compiler
        await py(f"""import json, unreal
factory = unreal.AnimMontageFactory()
factory.set_editor_property('target_skeleton', unreal.load_asset({SKELETON!r}))
factory.set_editor_property('source_animation', unreal.load_asset({WALK!r}))
montage = unreal.AssetToolsHelpers.get_asset_tools().create_asset("MT_Probe", {root!r}, unreal.AnimMontage, factory)
print(json.dumps(montage.get_play_length()))
""")
        await rpc("animation", "set_montage_blend", asset_path=montage,
                  blend_in_time=0.18, blend_out_time=0.2, enable_auto_blend_out=True)
        montage_info = await rpc("animation", "get_montage_info", asset_path=montage)
        assert montage_info["duration"] > 0 and montage_info["slots"][0]["slot_name"] == "DefaultSlot", montage_info
        await rpc("editor", "save_packages", packages=[abp, montage])

        spawn = f"""import json, unreal
s = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = s.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(220, 0, 140))
a.set_actor_label({label!r})
c = a.get_editor_property("skeletal_mesh_component")
c.set_skeletal_mesh_asset(unreal.load_asset({MESH!r}))
c.set_anim_instance_class(unreal.load_class(None, {abp + '.ABP_Probe_C'!r}))
c.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
print(json.dumps(a.get_name()))
"""
        actor = await py(spawn)
        owns_pie = False
        lookup = f"""import json, unreal
w = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
a = next(x for x in unreal.GameplayStatics.get_all_actors_of_class(w, unreal.SkeletalMeshActor) if x.get_name() == {actor!r} or x.get_actor_label() == {label!r})
c = a.get_editor_property("skeletal_mesh_component")
i = c.get_anim_instance()
"""
        bones = [hand, pelvis, foot]

        async def sample():
            return await rpc("animation", "sample_pie_anim_instance", actor=label, bones=bones,
                             state_machines=["ProbeMachine"], variables=["ProbeWeight", "ProbeGo", "ProbeReturn"])

        def xyz(row, bone):
            point = next(b["location"] for b in row["bones"] if b["bone"] == bone)
            return tuple(point[k] for k in ("x", "y", "z"))

        try:
            owns_pie = (await rpc("editor", "start_pie"))["started"]
            if not owns_pie:
                raise ValueError("The animation probe did not start PIE")
            await asyncio.sleep(2)
            try:
                weights = []
                for weight in (0, .5, 1):
                    await py(lookup + f'i.set_editor_property("ProbeWeight", {float(weight)})\nprint(json.dumps(True))')
                    await asyncio.sleep(.25)
                    weights.append(await sample())
                from_zero = [math.dist(xyz(weights[0], hand), xyz(row, hand)) for row in weights]
                lower = {bone: max(math.dist(xyz(weights[0], bone), xyz(row, bone)) for row in weights)
                         for bone in (pelvis, foot)}
                assert [row["variables"]["ProbeWeight"] for row in weights] == [0, .5, 1], weights
                assert .1 < from_zero[1] < from_zero[2] and max(lower.values()) < .1, (from_zero, lower)
                verdict["layered_blend"] = dict(status="PASS", hand_delta_cm=from_zero, lower_body_max_cm=lower)
            except Exception as exc:
                verdict["layered_blend"] = dict(status="FAIL", error=str(exc))

            try:
                sequence = []
                for go, back in ((False, False), (True, False), (False, False), (False, True)):
                    await py(lookup + f'i.set_editor_property("ProbeGo", {go!r})\n'
                             f'i.set_editor_property("ProbeReturn", {back!r})\nprint(json.dumps(True))')
                    await asyncio.sleep(.5)
                    row = await sample()
                    sequence.append(row["state_machines"][0]["active_state"])
                assert sequence == ["Idle", "Move", "Move", "Idle"], sequence
                verdict["state_machine"] = dict(status="PASS", states=sequence)
            except Exception as exc:
                verdict["state_machine"] = dict(status="FAIL", error=str(exc))

            try:
                await py(lookup + 'i.set_editor_property("ProbeWeight", 0.0)\nprint(json.dumps(True))')
                await asyncio.sleep(.4)
                baseline = await sample()
                length = await py(lookup + f'm = unreal.load_asset({montage!r})\nprint(json.dumps(i.montage_play(m, 0.5)))')
                assert length > 0, length
                playing = []
                until = time.monotonic() + 20
                while time.monotonic() < until:
                    current = await sample()
                    if playing and not current["active_montage"]:
                        break
                    if current["active_montage"]:
                        playing.append(current)
                    await asyncio.sleep(.08)
                await asyncio.sleep(.35)
                recovered = await sample()
                recovery = max(math.dist(xyz(baseline, b), xyz(recovered, b)) for b in bones)
                maximum = max(math.dist(xyz(baseline, hand), xyz(row, hand)) for row in playing)
                assert playing and any(row["active_montage"]["is_playing"] for row in playing)
                assert not recovered["active_montage"] and maximum > 1 and recovery < .1, (maximum, recovery)
                verdict["montage"] = dict(status="PASS", duration_return=length, playing_samples=len(playing),
                                           blend_in_seconds=montage_info["blend_in_time"],
                                           blend_out_seconds=montage_info["blend_out_time"],
                                           hand_max_delta_cm=maximum, recovery_max_delta_cm=recovery)
            except Exception as exc:
                verdict["montage"] = dict(status="FAIL", error=str(exc))
        finally:
            if owns_pie:
                await rpc("editor", "stop_pie")
            async with asyncio.timeout(15):
                while await py("""import json, unreal
print(json.dumps(bool(unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world())))"""):
                    await asyncio.sleep(.2)
            await py(f"""import json, unreal
s = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
a = next(x for x in s.get_all_level_actors() if x.get_actor_label() == {label!r} and x.get_name() == {actor!r})
print(json.dumps(s.destroy_actor(a)))
""")
    return verdict


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Disposable project copy under UEAGENT_ARTIFACTS/Labs")
    parser.add_argument("--local-ddc", type=Path, help="Use an existing filesystem DDC directory on cold launch")
    args = parser.parse_args()
    project = args.project.resolve()
    if (not project.is_file() or project.suffix.casefold() != ".uproject"
            or not project.is_relative_to((ART / "Labs").resolve())):
        parser.error("Use a disposable .uproject under UEAGENT_ARTIFACTS/Labs")
    if args.local_ddc is not None and not args.local_ddc.is_dir():
        parser.error("--local-ddc must be an existing directory")
    run = ART / "Runs" / ("animation-" + uuid.uuid4().hex[:12])
    run.mkdir(parents=True)
    print(run, flush=True)
    begin(run, project, "animation", {})
    try:
        verdict = asyncio.run(verify(connect_monolith(project, run, args.local_ddc), run))
        result = dict(status="PASS" if all(check["status"] == "PASS" for check in verdict.values()) else "FAIL",
                      checks=verdict)
    except Exception as exc:
        result = dict(status="ERROR", detail=str(exc), trace=traceback.format_exc())
    save(run / "result.json", result)
    finish(run, result["status"], report="result.json")
    print(json.dumps(result), flush=True)
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    sys.exit(main())
