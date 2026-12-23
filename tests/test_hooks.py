"""Check the hooks and their installer in a home directory of their own."""

import json
import os
import shlex
import shutil
import subprocess
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parent.parent
ADAPTERS = REPOSITORY / "hooks/adapters"
CLAUDE_SCRIPTS = ("adapters/claude.py", "merged-worktrees.py", "no-long-sleep.py")
CLAUDE_SETTINGS = ".claude/settings.json"
ANTIGRAVITY_HOOKS = ".gemini/config/hooks.json"
ANTIGRAVITY_GROUP = "cy-skills"
ANTIGRAVITY_TIMEOUTS = {"PreInvocation": 10, "PreToolUse": 10, "PostToolUse": 30, "Stop": 30}
OMP_EXTENSION = ".omp/agent/extensions/cy-skills-hooks.ts"
OPENCODE_PLUGIN = ".config/opencode/plugins/cy-skills-hooks.js"
HARNESS_DIRECTORIES = (".claude", ".gemini/config", ".omp/agent", ".config/opencode")
OWNER_ONLY = 0o600

# What another tool keeps in each harness, in the shape that harness holds it
FOREIGN_GROUP = {"matcher": "*", "hooks": [{"type": "command", "command": "other-tool"}]}
FOREIGN_HANDLER = {"type": "command", "command": "other-tool", "timeout": 5}
FOREIGN_ANTIGRAVITY_GROUP = {
    "PreInvocation": [FOREIGN_HANDLER],
    "PreToolUse": [{"matcher": "run_command", "hooks": [FOREIGN_HANDLER]}],
}
FOREIGN_FILES = (".omp/agent/extensions/other-tool.ts", ".config/opencode/plugins/other-tool.js")
FOREIGN_SOURCE = "export default () => {}\n"
OUR_SLEEP_HOOK = REPOSITORY / "hooks/no-long-sleep.py"
ANOTHER_S_SCRIPT_KINDS = (
    "a different file",
    "a file with our bytes",
    "a link into another repository",
)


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


def environment_of(home: Path) -> dict[str, str]:
    """Return an environment with another home, keeping uv's real cache and interpreters."""
    data_home = os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))
    cache_home = os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))
    return os.environ | {
        "HOME": str(home),
        "XDG_DATA_HOME": data_home,
        "XDG_CACHE_HOME": cache_home,
    }


def install(home: Path, *flags: str) -> subprocess.CompletedProcess:
    command = [str(REPOSITORY / "install.sh"), *flags]
    environment = environment_of(home)
    return subprocess.run(command, env=environment, capture_output=True, text=True, check=False)


def read_json(home: Path, file_name: str) -> dict:
    return json.loads((home / file_name).read_text())


def read_settings(home: Path) -> dict:
    return read_json(home, CLAUDE_SETTINGS)


def hook_state(home: Path) -> dict[str, tuple]:
    """Return every entry of the four harness directories but the skills, with its change time."""
    state = {}
    for directory in HARNESS_DIRECTORIES:
        for entry in sorted((home / directory).rglob("*")):
            name = str(entry.relative_to(home))
            if name.startswith(".claude/skills"):
                continue
            changed = entry.lstat().st_mtime_ns
            if entry.is_symlink():
                state[name] = ("link", os.readlink(entry), changed)
            elif entry.is_file():
                state[name] = ("file", entry.read_bytes(), changed)
            else:
                state[name] = ("directory",)
    return state


def registries(home: Path) -> list[str]:
    """Return what the two hook files hold, key order included."""
    return [json.dumps(read_json(home, name)) for name in (CLAUDE_SETTINGS, ANTIGRAVITY_HOOKS)]


def hook_directory_entries(home: Path) -> set[str]:
    """Return the entries of the three directories a harness loads hooks from."""
    directories = (".claude/hooks", ".omp/agent/extensions", ".config/opencode/plugins")
    return {
        str(entry.relative_to(home))
        for directory in directories
        for entry in (home / directory).rglob("*")
    }


def session_environment(home: Path) -> dict[str, str]:
    """Return the environment of a session of that home which Orca did not start."""
    return {name: value for name, value in environment_of(home).items() if "ORCA_" not in name}


def place_another_s_script(home: Path, kind: str) -> Path:
    """Put a script of our hook's name that is not ours under ~/.claude/hooks, and return it."""
    installed = home / ".claude/hooks/no-long-sleep.py"
    installed.parent.mkdir()
    if kind == "a different file":
        installed.write_text("changed here")
    elif kind == "a file with our bytes":
        installed.write_bytes(OUR_SLEEP_HOOK.read_bytes())
    else:
        elsewhere = home / "another-repository/hooks/no-long-sleep.py"
        elsewhere.parent.mkdir(parents=True)
        elsewhere.write_bytes(OUR_SLEEP_HOOK.read_bytes())
        installed.symlink_to(elsewhere)
    return installed


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """Return a home with all four harnesses, each holding another tool's hooks."""
    for directory in HARNESS_DIRECTORIES:
        (tmp_path / directory).mkdir(parents=True)
    settings = {"model": "x", "hooks": {"PreToolUse": [FOREIGN_GROUP]}, "theme": "dark"}
    (tmp_path / CLAUDE_SETTINGS).write_text(json.dumps(settings))
    antigravity_hooks = tmp_path / ANTIGRAVITY_HOOKS
    antigravity_hooks.write_text(json.dumps({"other-tool": FOREIGN_ANTIGRAVITY_GROUP}))
    antigravity_hooks.chmod(OWNER_ONLY)
    for name in FOREIGN_FILES:
        (tmp_path / name).parent.mkdir()
        (tmp_path / name).write_text(FOREIGN_SOURCE)
    return tmp_path


def test_an_empty_machine_gets_skills_and_the_hooks_of_all_four_harnesses(tmp_path: Path) -> None:
    result = install(tmp_path, "--all")
    assert result.returncode == 0, result.stderr
    assert (tmp_path / ".claude/skills/implementing/SKILL.md").exists()

    registered = read_settings(tmp_path)["hooks"]
    commands = [
        handler["command"]
        for groups in registered.values()
        for group in groups
        for handler in group["hooks"]
    ]
    named_scripts = {command.split("$HOME/.claude/hooks/")[1].rstrip('"') for command in commands}
    assert named_scripts == set(CLAUDE_SCRIPTS)
    for script in CLAUDE_SCRIPTS:
        assert (tmp_path / ".claude/hooks" / script).resolve() == REPOSITORY / "hooks" / script
    for event in ("UserPromptSubmit", "SessionStart"):
        assert "/adapters/claude.py" in json.dumps(registered[event])
    prompt = subprocess.run(
        registered["UserPromptSubmit"][0]["hooks"][0]["command"],
        shell=True,
        input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(tmp_path)}),
        env=session_environment(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert (prompt.returncode, prompt.stdout) == (0, ""), prompt.stderr

    group = read_json(tmp_path, ANTIGRAVITY_HOOKS)[ANTIGRAVITY_GROUP]
    adapter = str(ADAPTERS / "antigravity.py")
    flat = {"type": "command", "command": adapter}
    assert group == {
        "PreInvocation": [flat | {"timeout": 10}],
        "PreToolUse": [{"matcher": "run_command", "hooks": [flat | {"timeout": 10}]}],
        "PostToolUse": [{"matcher": "write_file|edit_file", "hooks": [flat | {"timeout": 30}]}],
        "Stop": [flat | {"timeout": 30}],
    }
    long_sleep = {
        "hookEventName": "PreToolUse",
        "cwd": str(tmp_path),
        "toolCall": {"name": "run_command", "args": {"CommandLine": "sleep 90"}},
    }
    refusal = subprocess.run(
        [group["PreToolUse"][0]["hooks"][0]["command"]],
        input=json.dumps(long_sleep),
        env=session_environment(tmp_path),
        capture_output=True,
        text=True,
        check=False,
    )
    assert json.loads(refusal.stdout)["decision"] == "deny", refusal.stderr

    assert (tmp_path / OMP_EXTENSION).resolve() == ADAPTERS / "omp.ts"
    assert (tmp_path / OPENCODE_PLUGIN).resolve() == ADAPTERS / "opencode.js"


def test_other_tools_entries_stay_and_a_second_run_changes_nothing(home: Path) -> None:
    assert install(home).returncode == 0
    settings = read_settings(home)
    assert list(settings) == ["model", "hooks", "theme"]
    assert settings["hooks"]["PreToolUse"][0] == FOREIGN_GROUP
    antigravity_groups = read_json(home, ANTIGRAVITY_HOOKS)
    assert list(antigravity_groups) == ["other-tool", ANTIGRAVITY_GROUP]
    assert antigravity_groups["other-tool"] == FOREIGN_ANTIGRAVITY_GROUP
    assert (home / ANTIGRAVITY_HOOKS).stat().st_mode & 0o777 == OWNER_ONLY
    for name in FOREIGN_FILES:
        assert (home / name).read_text() == FOREIGN_SOURCE
    after_first_run = hook_state(home)
    assert install(home).returncode == 0
    assert hook_state(home) == after_first_run


def sleep_hook_registration(script: str) -> dict:
    """Return settings that run a script before the shell tool, as a hand would register it."""
    by_hand = {"matcher": "Bash", "hooks": [{"type": "command", "command": f"uv run {script}"}]}
    return {"hooks": {"PreToolUse": [by_hand]}}


def test_a_registration_by_hand_is_replaced_and_not_doubled(home: Path) -> None:
    by_hand = sleep_hook_registration(f"--script {home}/.claude/hooks/no-long-sleep.py")
    (home / CLAUDE_SETTINGS).write_text(json.dumps(by_hand))
    assert install(home).returncode == 0
    assert json.dumps(read_settings(home)["hooks"]).count("no-long-sleep.py") == 1


def test_a_registration_of_our_script_s_name_in_another_directory_is_left(home: Path) -> None:
    elsewhere = sleep_hook_registration("/a-project/.claude/hooks/no-long-sleep.py")
    (home / CLAUDE_SETTINGS).write_text(json.dumps(elsewhere))
    assert install(home).returncode == 0
    assert read_settings(home)["hooks"]["PreToolUse"][0] == elsewhere["hooks"]["PreToolUse"][0]
    assert install(home, "--uninstall").returncode == 0
    assert read_settings(home) == elsewhere


def test_uninstall_drops_our_registration_when_its_link_is_already_gone(home: Path) -> None:
    install(home)
    (home / ".claude/hooks/no-long-sleep.py").unlink()
    assert install(home, "--uninstall").returncode == 0
    assert "no-long-sleep.py" not in json.dumps(read_settings(home))


def test_uninstall_gives_each_file_back(home: Path) -> None:
    before = registries(home)
    install(home)
    assert install(home, "--uninstall").returncode == 0
    assert registries(home) == before
    assert (home / ANTIGRAVITY_HOOKS).stat().st_mode & 0o777 == OWNER_ONLY
    assert hook_directory_entries(home) == set(FOREIGN_FILES)


def test_a_disabled_antigravity_group_of_ours_is_still_recognized_on_uninstall_and_reinstall(
    home: Path,
) -> None:
    install(home)
    hooks = read_json(home, ANTIGRAVITY_HOOKS)
    hooks[ANTIGRAVITY_GROUP]["enabled"] = False
    (home / ANTIGRAVITY_HOOKS).write_text(json.dumps(hooks))
    reinstall = install(home)
    assert reinstall.returncode == 0
    assert "skip (exists, not ours)" not in reinstall.stdout
    assert "enabled" not in read_json(home, ANTIGRAVITY_HOOKS)[ANTIGRAVITY_GROUP]

    hooks = read_json(home, ANTIGRAVITY_HOOKS)
    hooks[ANTIGRAVITY_GROUP]["enabled"] = False
    (home / ANTIGRAVITY_HOOKS).write_text(json.dumps(hooks))
    assert install(home, "--uninstall").returncode == 0
    assert ANTIGRAVITY_GROUP not in read_json(home, ANTIGRAVITY_HOOKS)


def test_antigravity_registration_quotes_a_repository_path_with_spaces(tmp_path: Path) -> None:
    spaced_repository = tmp_path / "my cy-skills"
    shutil.copytree(REPOSITORY / "hooks", spaced_repository / "hooks")
    (spaced_repository / "scripts").mkdir()
    register_script = spaced_repository / "scripts/register-hooks.py"
    shutil.copy2(REPOSITORY / "scripts/register-hooks.py", register_script)
    registry = tmp_path / "hooks.json"

    installed = subprocess.run(
        ["uv", "run", "--quiet", "--script", str(register_script), "antigravity", str(registry)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert installed.returncode == 0, installed.stderr
    group = json.loads(registry.read_text())[ANTIGRAVITY_GROUP]
    command = group["PreInvocation"][0]["command"]
    assert shlex.split(command) == [str(spaced_repository / "hooks/adapters/antigravity.py")]

    removed = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            "--script",
            str(register_script),
            "antigravity",
            str(registry),
            "--remove",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert removed.returncode == 0, removed.stderr
    assert ANTIGRAVITY_GROUP not in json.loads(registry.read_text())


@pytest.mark.parametrize(
    "command",
    [
        f"{ADAPTERS / 'antigravity.py'} && /usr/local/bin/other-tool",
        f"/usr/local/bin/other-tool --config {REPOSITORY / 'hooks/hooks.json'}",
        f"{ADAPTERS / 'antigravity.py'} --extra",
        f"{REPOSITORY / 'hooks'}/$(id)",
    ],
    ids=["chained command", "repo path as argument", "extra argument", "command substitution"],
)
def test_a_foreign_antigravity_command_mentioning_this_repo_is_left_alone(
    home: Path, command: str
) -> None:
    foreign = {"PreInvocation": [{"type": "command", "command": command, "timeout": 10}]}
    (home / ANTIGRAVITY_HOOKS).write_text(json.dumps({ANTIGRAVITY_GROUP: foreign}))
    for flags in ((), ("--uninstall",)):
        result = install(home, *flags)
        assert result.returncode == 0, result.stderr
        assert read_json(home, ANTIGRAVITY_HOOKS) == {ANTIGRAVITY_GROUP: foreign}


def test_antigravity_retired_script_in_path_with_safe_punctuation_is_still_ours(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "cy@skills+1"
    shutil.copytree(REPOSITORY / "hooks", repo / "hooks")
    (repo / "scripts").mkdir()
    register_script = repo / "scripts/register-hooks.py"
    shutil.copy2(REPOSITORY / "scripts/register-hooks.py", register_script)
    registry = tmp_path / "hooks.json"
    retired = str(repo / "hooks/retired-hook.py")
    registry.write_text(
        json.dumps({ANTIGRAVITY_GROUP: {"Stop": [{"type": "command", "command": retired}]}})
    )
    removed = subprocess.run(
        [
            "uv",
            "run",
            "--quiet",
            "--script",
            str(register_script),
            "antigravity",
            str(registry),
            "--remove",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert removed.returncode == 0, removed.stderr
    assert ANTIGRAVITY_GROUP not in json.loads(registry.read_text())


@pytest.mark.parametrize(
    "command",
    [
        "python3 -c " + "x" * 300,
        shlex.quote(str(REPOSITORY / "hooks/bad\x00name.py")),
    ],
    ids=["overlong command", "embedded nul byte"],
)
def test_unstatable_foreign_antigravity_commands_do_not_crash_installer(
    home: Path, command: str
) -> None:
    foreign = {"PreInvocation": [{"type": "command", "command": command, "timeout": 10}]}
    (home / ANTIGRAVITY_HOOKS).write_text(json.dumps({ANTIGRAVITY_GROUP: foreign}))
    for flags in ((), ("--uninstall",)):
        result = install(home, *flags)
        assert result.returncode == 0, result.stderr
        assert read_json(home, ANTIGRAVITY_HOOKS) == {ANTIGRAVITY_GROUP: foreign}
    assert install(home, "--force").returncode == 0
    assert list(read_json(home, ANTIGRAVITY_HOOKS)[ANTIGRAVITY_GROUP]) == list(ANTIGRAVITY_TIMEOUTS)


@pytest.mark.parametrize("flags", [(), ("--uninstall",)])
def test_a_retired_hook_loses_its_registration_and_its_link(home: Path, flags) -> None:
    hooks = home / ".claude/hooks"
    hooks.mkdir()
    (hooks / "context-watch.py").symlink_to(REPOSITORY / "hooks/context-watch.py")
    (hooks / "other-tool.py").write_text("pass\n")
    registered = {
        "UserPromptSubmit": [
            {"hooks": [{"type": "command", "command": f'python3 "$HOME/.claude/hooks/{script}"'}]}
            for script in ("context-watch.py", "other-tool.py")
        ]
    }
    (home / CLAUDE_SETTINGS).write_text(json.dumps({"hooks": registered}))
    assert install(home, *flags).returncode == 0
    commands = json.dumps(read_settings(home))
    assert "context-watch.py" not in commands
    assert "other-tool.py" in commands
    assert not (hooks / "context-watch.py").is_symlink()
    assert (hooks / "other-tool.py").read_text() == "pass\n"


def test_an_entry_of_our_name_that_is_another_s_is_left_until_forced(home: Path) -> None:
    by_hand = {"Stop": [{"type": "command", "command": "/elsewhere/antigravity.py", "timeout": 30}]}
    (home / ANTIGRAVITY_HOOKS).write_text(json.dumps({ANTIGRAVITY_GROUP: by_hand}))
    (home / OMP_EXTENSION).write_text(FOREIGN_SOURCE)
    (home / OPENCODE_PLUGIN).symlink_to(home / FOREIGN_FILES[1])
    for flags in ((), ("--uninstall",)):
        result = install(home, *flags)
        assert result.returncode == 0, result.stderr
        assert read_json(home, ANTIGRAVITY_HOOKS) == {ANTIGRAVITY_GROUP: by_hand}
        assert (home / OMP_EXTENSION).read_text() == FOREIGN_SOURCE
        assert (home / OPENCODE_PLUGIN).resolve() == home / FOREIGN_FILES[1]
    assert install(home).stdout.count("skip (exists, not ours)") == 3
    assert install(home, "--force").returncode == 0
    assert list(read_json(home, ANTIGRAVITY_HOOKS)[ANTIGRAVITY_GROUP]) == list(ANTIGRAVITY_TIMEOUTS)
    assert (home / OMP_EXTENSION).resolve() == ADAPTERS / "omp.ts"
    assert (home / OPENCODE_PLUGIN).resolve() == ADAPTERS / "opencode.js"
    assert (home / FOREIGN_FILES[1]).read_text() == FOREIGN_SOURCE


def test_an_absent_harness_is_skipped_and_not_made(tmp_path: Path) -> None:
    for directory in (".claude", ".omp/agent"):
        (tmp_path / directory).mkdir(parents=True)
    result = install(tmp_path)
    assert result.returncode == 0, result.stderr
    for directory in (".gemini/config", ".config/opencode"):
        assert f"skip hooks (absent): {tmp_path / directory}" in result.stdout
        assert not (tmp_path / directory).exists()
    assert "no-long-sleep.py" in json.dumps(read_settings(tmp_path))
    assert (tmp_path / OMP_EXTENSION).resolve() == ADAPTERS / "omp.ts"
    assert install(tmp_path, "--uninstall").returncode == 0
    assert not (tmp_path / OMP_EXTENSION).is_symlink()
    assert not (tmp_path / ".gemini").exists()


@pytest.mark.parametrize("kind", ANOTHER_S_SCRIPT_KINDS)
def test_another_s_script_of_our_name_stops_every_harness_s_hooks(home: Path, kind) -> None:
    place_another_s_script(home, kind)
    before = hook_state(home)
    result = install(home)
    assert result.returncode == 1
    assert "hooks not registered" in result.stderr
    assert hook_state(home) == before


def test_force_replaces_another_s_link_and_leaves_its_target(home: Path) -> None:
    installed = place_another_s_script(home, "a link into another repository")
    target = installed.resolve()
    assert install(home, "--force").returncode == 0
    assert installed.resolve() == OUR_SLEEP_HOOK
    assert target.read_bytes() == OUR_SLEEP_HOOK.read_bytes()


@pytest.mark.parametrize("kind", ANOTHER_S_SCRIPT_KINDS)
def test_uninstall_leaves_a_registration_whose_script_is_another_s(home: Path, kind) -> None:
    place_another_s_script(home, kind)
    by_hand = sleep_hook_registration('--script "$HOME/.claude/hooks/no-long-sleep.py"')
    (home / CLAUDE_SETTINGS).write_text(json.dumps(by_hand))
    before = hook_state(home)
    assert install(home, "--uninstall").returncode == 0
    assert hook_state(home) == before


def test_a_hook_file_that_is_not_json_is_left_as_it_is(home: Path) -> None:
    (home / ANTIGRAVITY_HOOKS).write_text("{not json")
    result = install(home)
    assert result.returncode == 1
    assert f"hooks not changed: {home / ANTIGRAVITY_HOOKS} is not JSON" in result.stderr
    assert (home / ANTIGRAVITY_HOOKS).read_text() == "{not json"


def test_named_directories_and_no_hooks_leave_every_harness_alone(home: Path) -> None:
    before = hook_state(home)
    (home / "elsewhere").mkdir()
    assert install(home, str(home / "elsewhere")).returncode == 0
    assert install(home, "--no-hooks").returncode == 0
    assert hook_state(home) == before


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
    ("payload", "is_refused"),
    [
        ({"command": "cp a b; sleep 595; tail log"}, True),
        ({"command": "sleep 61"}, True),
        ({"command": "sleep 60"}, False),
        ({"command": "sleep 595", "is_background": True}, False),
        ({"command": "sleep 595", "is_background": False}, True),
        ({"command": 'grep "a; sleep 595" log'}, False),
        ({"command": "cat > f <<'EOF'\nsleep 595\nEOF\nls"}, False),
    ],
)
def test_the_neutral_entry_prints_a_reason_or_nothing(payload, is_refused) -> None:
    script = str(REPOSITORY / "hooks/no-long-sleep.py")
    result = subprocess.run(
        ["uv", "run", "--quiet", "--script", script, "--neutral"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        check=True,
    )
    if is_refused:
        assert result.stdout.startswith("A foreground sleep over 60 s")
    else:
        assert result.stdout == ""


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
