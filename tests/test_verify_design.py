"""Check that the design check passes on this set and fails on a name or a file out of place."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parent.parent
PLANTED_TOOL = "AskUserQuestion"


def verify_design(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [root / "scripts/verify-design.sh"], capture_output=True, text=True, check=False
    )


@pytest.fixture
def skill_set(tmp_path: Path) -> Path:
    """Return a copy of what the design check reads, for a test to break."""
    for directory in ("scripts", "skills"):
        shutil.copytree(REPOSITORY / directory, tmp_path / directory)
    return tmp_path


def test_the_set_passes() -> None:
    result = verify_design(REPOSITORY)
    assert result.returncode == 0, result.stdout
    assert result.stdout.endswith("PASS\n")


@pytest.mark.parametrize(
    "skill_file",
    [
        "skills/ticketing/SKILL.md",
        "skills/ticketing/references/tracker.md",
        "skills/explainer/templates/lesson-book.html",
    ],
)
def test_a_harness_tool_name_in_a_skill_fails(skill_set: Path, skill_file: str) -> None:
    planted_file = skill_set / skill_file
    planted_text = planted_file.read_text().rstrip("\n") + f"\nAsk with {PLANTED_TOOL}.\n"
    planted_file.write_text(planted_text)
    planted_line = len(planted_text.splitlines())

    result = verify_design(skill_set)

    assert result.returncode != 0
    assert f"HARNESS TOOL {PLANTED_TOOL} <- {skill_file}:{planted_line}\n" in result.stdout


def test_a_reference_file_no_pointer_names_fails(skill_set: Path) -> None:
    orphan = "skills/ticketing/references/unnamed-by-any-pointer.md"
    (skill_set / orphan).write_text("# Unreached\n")

    result = verify_design(skill_set)

    assert result.returncode != 0
    assert f"ORPHAN {orphan}\n" in result.stdout
