import json
from pathlib import Path, PurePosixPath
import sys
from types import SimpleNamespace

import pytest

import ueagent
from Tools import setup
from Tools.setup import install_skills


SKILLS = Path(__file__).resolve().parents[1] / "Skills"
EXPECTED_SKILLS = {
    "ue-development-workflow",
    "ue-editor-connection",
    "ue-automation-evidence",
    "ue-project-hygiene",
}


def test_install_discovers_all_skills_and_can_be_repeated(tmp_path):
    paths = [Path(path) for path in install_skills(tmp_path)]
    assert {path.parent.name for path in paths} == EXPECTED_SKILLS
    for path in paths:
        assert path.read_bytes() == (SKILLS / path.relative_to(tmp_path)).read_bytes()
    assert install_skills(tmp_path) == [str(path) for path in paths]


def test_upgrade_conflict_preserves_custom_skill_and_leaves_no_partial_install(tmp_path):
    custom = tmp_path / "ue-project-hygiene" / "SKILL.md"
    custom.parent.mkdir()
    custom.write_text("Project-specific instructions", encoding="utf-8")

    with pytest.raises(ValueError, match="Existing skill differs"):
        install_skills(tmp_path)

    assert custom.read_text(encoding="utf-8") == "Project-specific instructions"
    assert list(tmp_path.glob("*/SKILL.md")) == [custom]


def test_packaged_skills_can_be_located_outside_the_active_environment(tmp_path, monkeypatch):
    site_packages = tmp_path / "cached-wheel" / "Lib" / "site-packages"
    site_packages.mkdir(parents=True)
    monkeypatch.setattr(setup, "__file__", str(site_packages / "Tools" / "setup.py"))
    monkeypatch.setattr(setup.sys, "prefix", str(tmp_path / "active-environment"))
    entries = [
        PurePosixPath("../../share/ueagentdevkit/skills") / name / "SKILL.md"
        for name in sorted(EXPECTED_SKILLS)
    ]
    for entry in entries:
        cached_file = site_packages / entry
        cached_file.parent.mkdir(parents=True)
        cached_file.write_bytes((SKILLS / entry.parent.name / entry.name).read_bytes())
    monkeypatch.setattr(
        setup, "distribution",
        lambda name: SimpleNamespace(files=entries, locate_file=lambda entry: site_packages / entry),
    )

    installed = [Path(path) for path in install_skills(tmp_path / "installed")]
    assert {path.parent.name for path in installed} == EXPECTED_SKILLS
    assert all(path.read_bytes() == (SKILLS / path.parent.name / path.name).read_bytes()
               for path in installed)


@pytest.fixture
def profile(tmp_path, monkeypatch):
    home = tmp_path / "测试 用户"
    local = home / "App Data"
    project = tmp_path / "游戏 项目"
    home.mkdir()
    project.mkdir()
    monkeypatch.chdir(project)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    monkeypatch.delenv("CODEX_HOME", raising=False)
    assert Path.home() == home
    return SimpleNamespace(home=home, project=project, instructions=home / ".codex/AGENTS.md",
                           skills=home / ".agents/skills", data=local / "UEAgentDevKit")


@pytest.fixture
def run(profile, monkeypatch, capsys):
    def invoke(*flags, expected=0):
        monkeypatch.setattr(sys, "argv", ["ueagent", "setup", *flags])
        assert ueagent.main() == expected
        return json.loads(capsys.readouterr().out)
    return invoke


@pytest.mark.parametrize("custom_dir", [False, True])
def test_global_ignores_codex_unless_requested(profile, run, custom_dir):
    legacy = profile.home / ".codex/skills/ue-project-hygiene/SKILL.md"
    legacy.parent.mkdir(parents=True)
    legacy.write_bytes(b"Local custom skill")
    profile.instructions.write_bytes(b"Personal rules")
    dest = profile.home / "Other Agent" if custom_dir else profile.skills
    args = ["--skills-dir", str(dest)] if custom_dir else []
    assert run("--global", *args)["complete"]
    status = run("--global-status", *args)
    assert status["complete"] and status["version"]
    assert Path(status["skills_dir"]) == dest
    assert {p.parent.name for p in dest.glob("*/SKILL.md")} == EXPECTED_SKILLS
    assert (profile.data / "EXPERIENCE.md").is_file()
    assert profile.instructions.read_bytes() == b"Personal rules"
    run("--remove-global", *args)
    assert not list(dest.glob("*/SKILL.md"))
    assert legacy.read_bytes() == b"Local custom skill"
    assert profile.instructions.read_bytes() == b"Personal rules"


def test_global_cli_status_install_repair_remove(profile, run):
    def snapshot():
        return {p: p.read_bytes() for p in profile.home.rglob("*") if p.is_file()}

    assert not run("--global-status", "--codex")["complete"]
    assert not list(profile.home.iterdir())
    run("--global", "--codex")
    status = run("--global-status", "--codex")
    assert status["complete"] and Path(status["instructions"]) == profile.instructions
    notes = profile.data / "EXPERIENCE.md"
    assert Path(status["experience"]) == notes
    assert notes.stat().st_size
    assert b"EXPERIENCE.md" in profile.instructions.read_bytes()
    before = snapshot()
    run("--global", "--codex")
    assert snapshot() == before

    skill = profile.skills / "ue-project-hygiene/SKILL.md"
    for path in (skill, profile.instructions, notes):
        path.unlink()
        assert not run("--global-status", "--codex")["complete"]
        assert not path.exists()
        run("--global", "--codex")
        assert path.read_bytes() == before[path]
    run("--remove-global", "--codex")
    assert not run("--global-status", "--codex")["complete"]
    assert not list(profile.skills.glob("*/SKILL.md"))
    assert not profile.instructions.exists() or not profile.instructions.read_bytes().strip()
    assert notes.read_bytes() == before[notes]
    assert not list(profile.project.iterdir())


@pytest.mark.parametrize("active_override", [False, True])
def test_global_selects_one_instruction_file_and_preserves_bytes(profile, monkeypatch, active_override):
    codex = profile.home / "自定义 Codex"
    codex.mkdir()
    monkeypatch.setenv("CODEX_HOME", str(codex))
    default = codex / "AGENTS.md"
    override = codex / "AGENTS.override.md"
    original = "<!-- Other:BEGIN -->\r\n用户规则\r\n<!-- Other:END -->".encode("utf-8-sig")
    default.write_bytes(original)
    override.write_bytes(original if active_override else b" \r\n")
    selected, other = (override, default) if active_override else (default, override)
    untouched = other.read_bytes()

    assert setup.global_setup("install", codex=True)["complete"]
    content = selected.read_bytes()
    assert content.startswith(original)
    assert b"\n" not in content.replace(b"\r\n", b"")
    assert b"EXPERIENCE.md" in content
    assert other.read_bytes() == untouched
    assert any(p.read_bytes() == original for p in codex.glob(selected.name + "*.bak"))
    assert not profile.instructions.exists()
    assert (profile.skills / "ue-project-hygiene/SKILL.md").is_file()
    assert not setup.global_setup("remove", codex=True)["conflicts"]
    assert selected.read_bytes() == original
    assert other.read_bytes() == untouched


@pytest.mark.parametrize("repair", [False, True])
def test_global_override_created_after_install(profile, run, repair):
    default = profile.instructions
    override = default.with_name("AGENTS.override.md")
    default.parent.mkdir()
    default.write_bytes(b"User defaults\r\n")
    run("--global", "--codex")
    installed = default.read_bytes()
    override.write_bytes(b"New user rules")
    status = run("--global-status", "--codex")
    assert not status["complete"] and not status["guide_installed"]
    assert Path(status["instructions"]) == override and default.read_bytes() == installed
    if repair:
        assert run("--global", "--codex")["complete"]
        assert default.read_bytes() == b"User defaults\r\n"
        assert override.read_bytes().count(setup._BEGIN.encode()) == 1
        assert not run("--global", "--codex")["changes"]
    run("--remove-global", "--codex")
    assert default.read_bytes() == b"User defaults\r\n"
    assert override.read_bytes() == b"New user rules"
    assert any(p.read_bytes() == installed for p in default.parent.glob("AGENTS.md.*.bak"))


@pytest.mark.parametrize("edited", [False, True])
def test_global_removes_intact_blocks_from_both_files(profile, run, edited):
    run("--global", "--codex")
    default = profile.instructions
    override = default.with_name("AGENTS.override.md")
    override.write_bytes(default.read_bytes() + b"My later rules")
    if edited:
        changed = default.read_bytes().replace(b"EXPERIENCE.md", b"notes.md")
        default.write_bytes(changed)
    assert not run("--global-status", "--codex")["complete"]
    result = run("--remove-global", "--codex", expected=int(edited))
    assert bool(result["conflicts"]) == edited
    assert default.read_bytes() == (changed if edited else b"")
    assert override.read_bytes() == b"My later rules"


@pytest.mark.parametrize("codex", [False, True])
def test_global_upgrade_preserves_user_files(profile, monkeypatch, tmp_path, codex):
    keep = {
        profile.data / "EXPERIENCE.md": "我的经验".encode(),
        profile.data / "storage.json": b'{"reserveGiB": 43}\r\n',
        profile.data / "Resources/jobs.sqlite3": b"existing job history",
        profile.skills / "other/SKILL.md": b"another tool",
        profile.skills / "ue-project-hygiene/notes.md": b"user notes",
    }
    for path, content in keep.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    assert setup.global_setup("install", codex=codex)["complete"]

    # Simulate new packaged content, leaving the source checkout untouched.
    release = tmp_path / "upgrade"
    install_skills(release / "Skills")
    relative = "ue-project-hygiene/SKILL.md"
    updated = (SKILLS / relative).read_bytes() + b"\nNew guidance\n"
    (release / "Skills" / relative).write_bytes(updated)
    monkeypatch.setattr(setup, "__file__", str(release / "Tools/setup.py"))
    assert not setup.global_setup("status", codex=codex)["complete"]
    assert setup.global_setup("install", codex=codex)["complete"]
    assert (profile.skills / relative).read_bytes().startswith(updated)
    assert not setup.global_setup("remove", codex=codex)["conflicts"]
    assert not (profile.skills / relative).exists()
    for path, content in keep.items():
        assert path.read_bytes() == content


@pytest.mark.parametrize("edit", ["skill", "instructions"])
def test_global_never_replaces_or_removes_local_edits(profile, run, edit):
    run("--global", "--codex")
    path = profile.skills / "ue-editor-connection/SKILL.md"
    if edit == "instructions":
        path = profile.instructions
        changed = path.read_bytes().replace(b"EXPERIENCE.md", b"my-own-notes.md", 1)
    else:
        changed = b"Custom lines " + path.read_bytes()
    path.write_bytes(changed)
    for flag, expected in [("--global-status", 0), ("--global", 1), ("--remove-global", 1)]:
        result = run(flag, "--codex", expected=expected)
        assert not result["complete"]
        assert result["conflicts"]
        assert path.read_bytes() == changed


def test_global_remove_does_not_claim_a_manual_skill_install(profile, run):
    manual = [Path(p) for p in install_skills(profile.skills)]
    run("--remove-global")
    for path in manual:
        assert path.read_bytes() == (SKILLS / path.relative_to(profile.skills)).read_bytes()


def test_global_inaccessible_notes_do_not_prevent_skill_install(profile, run, monkeypatch):
    notes = profile.data / "EXPERIENCE.md"
    original = Path.open

    def deny_notes(path, *args, **kwargs):
        if path == notes:
            raise PermissionError("cannot create local notes")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", deny_notes)
    result = run("--global")
    assert not result["complete"] and not notes.exists()
    assert {p.parent.name for p in profile.skills.glob("*/SKILL.md")} == EXPECTED_SKILLS
    run("--remove-global")


def test_global_without_localappdata_uses_the_storage_settings_directory(profile, monkeypatch):
    monkeypatch.delenv("LOCALAPPDATA")
    notes = profile.home / ".config/UEAgentDevKit/EXPERIENCE.md"
    assert setup.global_setup("install", codex=True)["complete"]
    assert notes.is_file()
    assert not setup.global_setup("remove", codex=True)["conflicts"]
    assert notes.is_file()


def test_global_remove_keeps_user_text_added_after_the_block_on_a_separate_line(profile):
    path = profile.instructions
    path.parent.mkdir()
    path.write_bytes(b"User rules")
    assert setup.global_setup("install", codex=True)["complete"]
    path.write_bytes(path.read_bytes() + b"Another rule")
    assert not setup.global_setup("remove", codex=True)["conflicts"]
    assert list(filter(None, path.read_bytes().splitlines())) == [b"User rules", b"Another rule"]


def test_global_migrates_stock_skills_only_after_resolving_a_conflict(profile):
    legacy = profile.home / ".codex/skills"
    files = [Path(p) for p in install_skills(legacy)]
    custom = files[-1]
    original = custom.read_bytes()
    custom.write_bytes(b"Legacy skill with local edits")
    assert setup.global_setup("install", codex=True)["conflicts"]
    assert custom.read_bytes() == b"Legacy skill with local edits"
    assert all(p.exists() for p in files)
    assert not profile.skills.exists()
    assert not profile.instructions.exists()

    custom.write_bytes(original)
    assert setup.global_setup("install", codex=True)["complete"]
    for path in files:
        assert not path.exists()
        relative = path.relative_to(legacy)
        assert (profile.skills / relative).read_bytes().startswith((SKILLS / relative).read_bytes())


@pytest.mark.parametrize("original", [b"\xff\xfeU\x00", b"<!-- UEAgentDevKit:BEGIN -->\npartial"])
def test_global_preserves_unreadable_or_damaged_instructions(profile, original):
    profile.instructions.parent.mkdir()
    profile.instructions.write_bytes(original)
    for mode in ("install", "remove"):
        assert setup.global_setup(mode, codex=True)["conflicts"]
        assert profile.instructions.read_bytes() == original


def test_global_preserves_concurrent_edit(profile, monkeypatch):
    profile.instructions.parent.mkdir()
    profile.instructions.write_text("Original", encoding="utf8")
    monkeypatch.setattr(setup.shutil, "copymode", lambda src, tmp: src.write_bytes(b"Concurrent edit"))
    result = setup.global_setup("install", codex=True)
    assert result["conflicts"]
    assert profile.instructions.read_bytes() == b"Concurrent edit"


def test_global_rejects_overlapping_source(profile, monkeypatch, tmp_path):
    source = tmp_path / "Skills"
    files = [Path(p) for p in install_skills(source)]
    before = [p.read_bytes() for p in files]
    monkeypatch.setattr(setup, "__file__", str(tmp_path / "Tools/setup.py"))
    for mode in ("install", "remove"):
        assert setup.global_setup(mode, skills_dir=source)["conflicts"]
        assert before == [p.read_bytes() for p in files]
