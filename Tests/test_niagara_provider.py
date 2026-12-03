import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def probe_module(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "Tools/provider/scripts"))
    import probe

    return probe


@pytest.mark.parametrize(
    ("mode", "expected_stage"),
    [("valid", None), ("no-toolset", "toolset-discovery"), ("wrong-schema", "tool-schema"),
     ("missing-asset", "asset-read"), ("broken-result", "response")],
)
def test_niagara_readback_distinguishes_failure_stage(probe_module, mode, expected_stage):
    group = probe_module.NIAGARA_TOOLS
    asset = "/Game/FX/NS_Fixture"

    class Session:
        async def call_tool(self, name, args):
            if name == "list_toolsets":
                payload = f"- {group}: Niagara" if mode != "no-toolset" else "- Editor: Editor"
            elif name == "describe_toolset":
                assert args == {"toolset_name": group}
                schema = {"properties": {"system": {"properties": {"refPath": {"type": "string"}}}}}
                tool = {"name": group + ".GetSystemSummary", "inputSchema": schema}
                payload = json.dumps({"tools": [] if mode == "wrong-schema" else [tool]})
            else:
                assert name == "call_tool"
                assert args == {"toolset_name": group, "tool_name": "GetSystemSummary",
                                "arguments": {"system": {"refPath": asset + ".NS_Fixture"}}}
                payload = {
                    "missing-asset": '{"returnValue":{"systemName":"None","emitters":[]}}',
                    "broken-result": '{}',
                }.get(mode, '{"returnValue":{"systemName":"NS_Fixture","emitters":[{"emitterName":"Drops"}]}}')
            return SimpleNamespace(isError=False, content=[SimpleNamespace(type="text", text=payload)])

    report = asyncio.run(probe_module.read_epic_niagara(Session(), asset))
    assert report["verified"] is (expected_stage is None)
    assert report.get("stage") == expected_stage
    if report["verified"]:
        assert report["asset"] == asset + ".NS_Fixture"
        assert report["emitters"] == [{"emitterName": "Drops"}]


def test_invalid_niagara_path_never_contacts_editor(probe_module):
    report = asyncio.run(probe_module.read_epic_niagara(None, "Content/FX/NS_Fixture.uasset"))
    assert report["stage"] == "asset-path"
