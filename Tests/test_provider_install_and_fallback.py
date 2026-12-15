import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from Tools import provider_install


def test_installer_checks_build_and_publishes_pinned_package(tmp_path, monkeypatch):
    monkeypatch.setattr(provider_install.sys, "platform", "win32")
    project = tmp_path / "Game/Game.uproject"
    project.parent.mkdir()
    project.write_text("{}")
    engine = tmp_path / "UE"
    modules = Path("Binaries/Win64/UnrealEditor.modules")
    engine_modules = engine / "Engine" / modules
    engine_modules.parent.mkdir(parents=True)
    engine_modules.write_text('{"BuildId":"different"}')

    archive = io.BytesIO()
    with ZipFile(archive, "w") as zip_file:
        zip_file.writestr("Probe/Probe.uplugin", '{"VersionName":"1.0"}')
        zip_file.writestr("Probe/" + modules.as_posix(),
                          '{"BuildId":"match","Modules":{"Probe":"Probe.dll"}}')
        zip_file.writestr("Probe/Binaries/Win64/Probe.dll", b"fixture")
    payload = archive.getvalue()
    monkeypatch.setattr(provider_install, "urlopen", lambda *a, **kw: io.BytesIO(payload))
    package = ("Probe", "1.0", "https://example.invalid/archive.zip",
               hashlib.sha256(payload).hexdigest())
    with pytest.raises(ValueError, match="engine build"):
        provider_install.install(project, engine, package, lambda: None)
    assert not (project.parent / "Plugins/Probe").exists()
    engine_modules.write_text('{"BuildId":"match"}')
    result = provider_install.install(project, engine, package, lambda: None)
    assert Path(result["descriptor"]).is_file()
    with pytest.raises(ValueError, match="preserved"):
        provider_install.install(project, engine, package, lambda: None)


def test_mac_source_install_checks_mac_modules_and_engine_build(tmp_path, monkeypatch):
    import Tools.Hygiene.lifecycle
    from Tools.Hygiene import build_policy, jobs
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "jobs")
    monkeypatch.setattr(build_policy, "plan", lambda *a: {"allowed": True})

    monkeypatch.setattr(provider_install.sys, "platform", "darwin")
    monkeypatch.setattr(Tools.Hygiene.lifecycle, "space_budget", lambda *_: {"allowed": True})
    project = tmp_path / "Game.uproject"
    project.write_text("{}")
    engine = tmp_path / "UE"
    modules = engine / "Engine/Binaries/Mac/UnrealEditor.modules"
    modules.parent.mkdir(parents=True)
    modules.write_text('{"BuildId":"engine"}')
    archive = io.BytesIO()
    with ZipFile(archive, "w") as package:
        package.writestr("Fixture/Fixture.uplugin", '{"VersionName":"1.0"}')
    payload = archive.getvalue()
    monkeypatch.setattr(provider_install, "urlopen", lambda *a, **kw: io.BytesIO(payload))

    def build(selected, descriptor, output):
        assert selected == engine
        assert descriptor.name == "Fixture.uplugin"
        binaries = output / "Binaries/Mac"
        binaries.mkdir(parents=True)
        (binaries / "UnrealEditor.modules").write_text(
            '{"BuildId":"engine","Modules":{"Fixture":"libFixture.dylib"}}')
        (binaries / "libFixture.dylib").touch()
        manifest = output / descriptor.name
        manifest.write_bytes(descriptor.read_bytes())
        return manifest

    monkeypatch.setattr(provider_install, "build_mac_source", build)
    pinned = ("Fixture", "1.0", "https://example.invalid/source.zip", hashlib.sha256(payload).hexdigest())
    result = provider_install.install(project, engine, pinned, lambda: None, source=True)
    assert result["source_build"]
    assert (Path(result["descriptor"]).parent / "Binaries/Mac/libFixture.dylib").is_file()
    assert provider_install.package_for("monolith", "5.8.4") is None
    assert provider_install.package_for("monolith", "5.8.4", source=True)


def test_archive_blocks_paths_outside_project(tmp_path):
    archive = io.BytesIO()
    with ZipFile(archive, "w") as zip_file:
        zip_file.writestr("../escaped", b"fixture")
    with ZipFile(archive) as zip_file, pytest.raises(ValueError, match="Unexpected path"):
        provider_install.unpack(zip_file, tmp_path / "stage")
    assert not (tmp_path / "escaped").exists()


@pytest.mark.parametrize("has_animgraph", [False, True])
def test_connect_falls_back_when_preferred_endpoint_is_missing(tmp_path, monkeypatch, has_animgraph):
    tools = Path(__file__).resolve().parents[1] / "Tools"
    monkeypatch.syspath_prepend(str(tools))
    monkeypatch.syspath_prepend(str(tools / "provider/scripts"))
    import connect
    import connect_editor
    import discover

    project = tmp_path / "Game.uproject"
    project.write_text('{"EngineAssociation":"5.8"}')
    monkeypatch.setattr(connect_editor, "find_engine", lambda *args: tmp_path)
    monkeypatch.setattr(discover, "discover", lambda *args: {
        "errors": [], "editor_pids": [4],
        "build_version": {"MajorVersion": 5, "MinorVersion": 8, "PatchVersion": 4},
        "http_candidates": [{"listener_pids": [4], "provider_hint": "ModelContextProtocol",
                             "url": "http://127.0.0.1:5000/mcp"}],
    })
    monkeypatch.setattr(connect, "plugin_state", lambda project, engine, provider, model: [
        {"enabled": True, "declared_engine": "5.8.0"}] if provider != "generalblueprint" else [])
    calls = []
    def connect_one(args, expected):
        calls.append((args.provider, expected))
        return {"ok": True, "provider": args.provider,
                "viewport": {"verified": True},
                "graph": {"role": "animgraph", "verified": has_animgraph}}

    monkeypatch.setattr(connect_editor, "connect_one", connect_one)
    args = SimpleNamespace(project=project, engine=None, capability="animgraph", provider="auto",
                           client="dsh", dry_run=False, auto_enable=True, no_install=False)
    report = connect_editor.auto(args)
    assert report["ok"] is has_animgraph and report["provider"] == "epic-mcp"
    assert report["verified_capabilities"] == (["animgraph"] if has_animgraph else [])
    assert report["readiness"] == ("ready" if has_animgraph else "transport-only")
    assert any(a["provider"] == "monolith" and a["state"] == "failed"
               for a in report["roles"][0]["attempts"])
    assert calls == [("epic-mcp", ("http://127.0.0.1:5000/mcp", 4))]
