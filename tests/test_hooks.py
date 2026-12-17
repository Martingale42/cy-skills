"""Check the hooks and their installer in a home directory of their own."""

import json
import os
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parent.parent
SCRIPTS = ("context-watch.py", "merged-worktrees.py", "no-long-sleep.py")
FOREIGN_GROUP = {"matcher": "*", "hooks": [{"type": "command", "command": "other-tool"}]}


def run_hook(script: str, payload: dict) -> dict:
    """Return what a hook printed for a payload, or an empty dict when it stayed silent."""
    result = subprocess.run(
        ["uv", "run", "--quiet", "--script", str(REPOSITORY / "hooks" / script)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(result.stdout)["hookSpecificOutput"] if result.stdout else {}


def git(directory: Path, *arguments: str) -> None:
    identity = ("-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null")
    subprocess.run(["git", "-C", directory, *identity, *arguments], check=True, capture_output=True)


def install(home: Path, *flags: str) -> subprocess.CompletedProcess:
    """Run install.sh with another home, keeping uv's real cache and interpreters."""
    data_home = os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))
    cache_home = os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))
    environment = os.environ | {
        "HOME": str(home),
        "XDG_DATA_HOME": data_home,
        "XDG_CACHE_HOME": cache_home,
    }
    command = [str(REPOSITORY / "install.sh"), *flags]
    return subprocess.run(command, env=environment, capture_output=True, text=True)


def read_settings(home: Path) -> dict:
    return json.loads((home / ".claude/settings.json").read_text())


@pytest.fixture
def home(tmp_path: Path) -> Path:
    (tmp_path / ".claude").mkdir()
    settings = {"model": "x", "hooks": {"PreToolUse": [FOREIGN_GROUP]}, "theme": "dark"}
    (tmp_path / ".claude/settings.json").write_text(json.dumps(settings))
    return tmp_path


def test_an_empty_machine_gets_skills_and_hooks(tmp_path: Path) -> None:
    result = install(tmp_path, "--all")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / ".claude/skills/implementing/SKILL.md").exists()
    for script in SCRIPTS:
        assert (tmp_path / ".claude/hooks" / script).exists()
    commands = json.dumps(read_settings(tmp_path))
    assert all(script in commands for script in SCRIPTS)


def test_other_settings_stay_and_a_second_run_changes_nothing(home: Path) -> None:
    assert install(home).returncode == 0
    settings = read_settings(home)
    assert list(settings) == ["model", "hooks", "theme"]
    assert settings["hooks"]["PreToolUse"][0] == FOREIGN_GROUP
    assert install(home).returncode == 0
    assert read_settings(home) == settings


def test_a_registration_by_hand_is_replaced_and_not_doubled(home: Path) -> None:
    command = "uv run --script /home/a/.claude/hooks/no-long-sleep.py"
    by_hand = {"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}
    (home / ".claude/settings.json").write_text(json.dumps({"hooks": {"PreToolUse": [by_hand]}}))
    assert install(home).returncode == 0
    assert json.dumps(read_settings(home)["hooks"]).count("no-long-sleep.py") == 1


def test_uninstall_gives_the_settings_back(home: Path) -> None:
    before = read_settings(home)
    install(home)
    assert install(home, "--uninstall").returncode == 0
    assert read_settings(home) == before
    assert not list((home / ".claude/hooks").iterdir())


def test_a_different_script_of_the_same_name_is_not_overwritten(home: Path) -> None:
    (home / ".claude/hooks").mkdir()
    changed = home / ".claude/hooks/no-long-sleep.py"
    changed.write_text("changed here")
    assert install(home).returncode == 1
    assert changed.read_text() == "changed here"
    assert read_settings(home)["hooks"] == {"PreToolUse": [FOREIGN_GROUP]}


def test_named_directories_and_no_hooks_leave_the_settings_alone(home: Path) -> None:
    before = read_settings(home)
    (home / "elsewhere").mkdir()
    assert install(home, str(home / "elsewhere")).returncode == 0
    assert install(home, "--no-hooks").returncode == 0
    assert read_settings(home) == before


@pytest.mark.parametrize(
    ("payload", "is_refused"),
    [
        ({"tool_input": {"command": "cp a b; sleep 595; tail log"}}, True),
        ({"tool_input": {"command": "sleep 2m"}}, True),
        ({"tool_input": {"command": "while true; do sleep 90; done"}}, True),
        ({"tool_input": {"command": "sleep 5; ls"}}, False),
        ({"tool_input": {"command": 'grep "a; sleep 595" log'}}, False),
        ({"tool_input": {"command": "cat > f <<'EOF'\nsleep 595\nEOF\nls"}}, False),
        ({"tool_input": {"command": "cat > f <<'EOF'\ntext\nEOF\nsleep 595"}}, True),
        ({"tool_input": {"command": "sleep 1800", "run_in_background": True}}, False),
        ({"agent_id": "a", "tool_input": {"command": "sleep 595"}}, False),
    ],
)
def test_only_a_long_foreground_sleep_of_the_main_session_is_refused(payload, is_refused) -> None:
    decision = run_hook("no-long-sleep.py", payload)
    assert (decision.get("permissionDecision") == "deny") is is_refused


@pytest.mark.parametrize(
    ("tokens", "expected"),
    [(499_999, None), (500_000, "new main task"), (800_000, "hand-off line")],
)
def test_context_watch_speaks_past_its_thresholds(tmp_path: Path, tokens, expected) -> None:
    transcript = tmp_path / "session.jsonl"
    turn = {"type": "assistant", "message": {"usage": {"input_tokens": tokens}}}
    transcript.write_text(json.dumps(turn))
    context = run_hook("context-watch.py", {"transcript_path": str(transcript)})
    if expected is None:
        assert context == {}
    else:
        assert expected in context["additionalContext"]


def test_only_the_session_s_own_merged_idle_clean_worktrees_are_named(tmp_path: Path) -> None:
    repository, trees = tmp_path / "repository", tmp_path / "trees"
    subagents = tmp_path / "session/subagents"
    repository.mkdir()
    subagents.mkdir(parents=True)
    git(repository, "init", "-b", "main")
    git(repository, "commit", "--allow-empty", "-m", "base")
    for name in ("merged", "picked", "open", "dirty", "running", "foreign"):
        tree = trees / f"agent-{name}"
        git(repository, "worktree", "add", "-b", name, str(tree))
        (tree / name).write_text(name)
        git(tree, "add", ".")
        git(tree, "commit", "-m", name)
        if name != "foreign":
            (subagents / f"agent-{name}.jsonl").touch()
    git(repository, "merge", "--no-ff", "-m", "merge", "merged")
    git(repository, "cherry-pick", "picked", "dirty", "running", "foreign")
    (trees / "agent-dirty/left").touch()
    git(repository, "worktree", "lock", str(trees / "agent-running"))
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(repository),
        "session_id": "session",
        "transcript_path": str(tmp_path / "session.jsonl"),
    }
    reason = run_hook("merged-worktrees.py", payload)["permissionDecisionReason"]
    named = {Path(line).name for line in reason.splitlines()[1:]}
    assert named == {"agent-merged", "agent-picked"}
    assert run_hook("merged-worktrees.py", payload | {"agent_id": "a"}) == {}
    other = payload | {"hook_event_name": "PostToolUse", "tool_input": {"command": "git log"}}
    assert run_hook("merged-worktrees.py", other) == {}
