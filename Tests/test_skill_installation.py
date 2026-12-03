from pathlib import Path

import pytest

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
