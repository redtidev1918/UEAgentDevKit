from pathlib import Path, PurePosixPath
from types import SimpleNamespace

import pytest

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
