"""Check what the OpenCode 2 plugin does at each hook, from OpenCode's event to what it hands back.

The fixtures carry the OpenCode 2 hook event shapes, a model with its context window, and sample
session input-token sums across consecutive model steps.
"""

import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

import pytest
from test_hooks import git
from test_session_note import (
    COORDINATOR_LINE,
    HANDOFF_QUESTION,
    MILLION_TOKEN_MODEL,
    NEW_TASK_REMINDER,
    UNRECORDED_MODEL,
    WORKER_HANDLE,
    WORKER_LINE,
    WORKER_REMINDER,
    WORKER_ROWS,
    is_running,
    orca_stub,
    run_reply,
    workers_reply,
)

REPOSITORY = Path(__file__).resolve().parent.parent
PLUGIN = REPOSITORY / "hooks/adapters/opencode.js"
DRIVER = Path(__file__).with_name("opencode_plugin_driver.mjs")
DOC_LINT_TEMPLATE = REPOSITORY / "skills/maintaining-project-docs/templates/doc-lint.template.py"
JAVASCRIPT_RUNTIME = shutil.which("bun") or shutil.which("node")
SCENARIO_TIMEOUT_SECONDS = 120
SCRIPT_LIMIT_SECONDS = 10
REAPING_SECONDS = 5
SESSION_ID = "ses_main"
PROVIDER_ID = "llmserver"
PROBED_WINDOW = 262144
PROBED_INPUT_SUMS = (16794, 31835, 47155)
LATEST_PROBED_STEP_THOUSANDS = (PROBED_INPUT_SUMS[2] - PROBED_INPUT_SUMS[1]) // 1000
EMPTY_STORAGE: dict[str, Any] = {}
BASE_SYSTEM = [{"type": "text", "text": "You are OpenCode."}]
WRITE_OUTPUT = "Wrote file successfully: README.md"
CLEAN_README = "# Fixture\n\nIt runs.\n"
README_WITH_HISTORY = "# Fixture\n\nIt previously ran slower.\n"
README_FINDING = "README.md:3: readme-history:"
SLEEP_PROBLEM = "A foreground sleep over 60 s holds this turn open"

# Hangs with a child of its own, past the limit the plugin gives a script
HANGING_SCRIPT = """import subprocess
from pathlib import Path

helper = subprocess.Popen(["sleep", "60"])
Path(__file__).with_name("helper.pid").write_text(str(helper.pid))
helper.wait()
"""

pytestmark = pytest.mark.skipif(
    JAVASCRIPT_RUNTIME is None, reason="the plugin runs on bun or node, and neither is on PATH"
)


def session_record(
    directory: Path,
    input_sum: int = 0,
    *,
    cached_tokens: int = 0,
    parent_id: str | None = None,
    session_id: str = SESSION_ID,
    model_id: str = MILLION_TOKEN_MODEL,
) -> dict[str, Any]:
    """Return a session as `session.get` answers, its input sum split between fresh and cached."""
    cache = {"read": cached_tokens // 2, "write": cached_tokens - cached_tokens // 2}
    tokens = {"input": input_sum - cached_tokens, "output": 0, "reasoning": 0, "cache": cache}
    record: dict[str, Any] = {
        "id": session_id,
        "model": {"providerID": PROVIDER_ID, "id": model_id},
        "tokens": tokens,
        "location": {"directory": str(directory)},
    }
    if parent_id:
        record["parentID"] = parent_id
    return record


def listed_models(window: int) -> list[dict[str, Any]]:
    """Return a model list where only the provider and the id together name the running model."""
    running_ids = [MILLION_TOKEN_MODEL, f"anthropic/{MILLION_TOKEN_MODEL}", UNRECORDED_MODEL]
    return [
        {"providerID": "other", "id": MILLION_TOKEN_MODEL, "limit": {"context": 1000}},
        {"providerID": PROVIDER_ID, "id": "other-model", "limit": {"context": 1000}},
        *(
            {"providerID": PROVIDER_ID, "id": model_id, "limit": {"context": window}}
            for model_id in running_ids
        ),
    ]


def prompt_step(record: dict[str, Any], text: str = "go on") -> dict[str, Any]:
    event = {
        "sessionID": record["id"],
        "messageID": "msg_1",
        "prompt": {"text": text},
        "delivery": "steer",
    }
    return {"hook": "session.prompt", "sessions": [record], "event": event}


def request_step(hook_name: str, record: dict[str, Any]) -> dict[str, Any]:
    """Return a step for the hook before a model request, `context` or `compaction`."""
    event = {
        "sessionID": record["id"],
        "agent": "build",
        "model": record["model"],
        "system": BASE_SYSTEM,
        "messages": [{"role": "user", "content": [{"type": "text", "text": "go on"}]}],
        "options": {},
        "tools": {},
    }
    return {"hook": f"session.{hook_name}", "sessions": [record], "event": event}


def tool_step(
    hook_name: str, record: dict[str, Any], tool: str, tool_input: dict[str, Any], **outcome: Any
) -> dict[str, Any]:
    event = {
        "tool": tool,
        "codemode": False,
        "sessionID": record["id"],
        "agent": "build",
        "messageID": "msg_2",
        "id": "call_1",
        "input": tool_input,
    }
    return {"hook": f"tool.{hook_name}", "sessions": [record], "event": event | outcome}


def idle_step(
    record: dict[str, Any], background: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    event = {"sessionID": record["id"], "background": background or []}
    return {"hook": "session.experimental.idle", "sessions": [record], "event": event}


def run_plugin_raw(
    steps: list[dict[str, Any]],
    *,
    cli_command: Path | None = None,
    terminal_handle: str | None = None,
    window: int = PROBED_WINDOW,
    plugin: Path = PLUGIN,
    plugin_arguments: tuple[str, ...] = (),
    extra_environment: dict[str, str] | None = None,
    storage: dict[str, Any] | None = EMPTY_STORAGE,
) -> subprocess.CompletedProcess[str]:
    """Run the steps through the plugin and return the completed driver process."""
    environment = {
        name: value for name, value in os.environ.items() if not name.startswith("ORCA_")
    }
    if cli_command:
        environment["ORCA_CLI_COMMAND"] = str(cli_command)
    if terminal_handle:
        environment["ORCA_TERMINAL_HANDLE"] = terminal_handle
    result = subprocess.run(
        [str(JAVASCRIPT_RUNTIME), str(DRIVER), str(plugin), *plugin_arguments],
        input=json.dumps({"models": listed_models(window), "storage": storage, "steps": steps}),
        env=environment | (extra_environment or {}),
        capture_output=True,
        text=True,
        check=False,
        timeout=SCENARIO_TIMEOUT_SECONDS,
    )
    assert result.returncode == 0, result.stderr
    return result


def run_plugin(
    steps: list[dict[str, Any]],
    *,
    cli_command: Path | None = None,
    terminal_handle: str | None = None,
    window: int = PROBED_WINDOW,
    plugin: Path = PLUGIN,
    plugin_arguments: tuple[str, ...] = (),
    extra_environment: dict[str, str] | None = None,
    storage: dict[str, Any] | None = EMPTY_STORAGE,
) -> dict[str, Any]:
    """Run the steps through the plugin as an OpenCode server of that Orca session would."""
    result = run_plugin_raw(
        steps,
        cli_command=cli_command,
        terminal_handle=terminal_handle,
        window=window,
        plugin=plugin,
        plugin_arguments=plugin_arguments,
        extra_environment=extra_environment,
        storage=storage,
    )
    return json.loads(result.stdout)


def noted(text: str, *lines: str) -> str:
    """Return a prompt's text with the lines added the way the plugin adds them."""
    return f"{text}\n\n<session-note>\n" + "\n".join(lines) + "\n</session-note>"


def linted_repository(directory: Path) -> Path:
    """Make a repository whose doc-lint script is the template, with a clean README committed."""
    (directory / "scripts").mkdir(parents=True)
    shutil.copy(DOC_LINT_TEMPLATE, directory / "scripts/doc-lint.py")
    (directory / "README.md").write_text(CLEAN_README)
    git(directory, "init", "-b", "main")
    git(directory, "add", ".")
    git(directory, "commit", "-m", "base")
    return directory


@pytest.mark.parametrize(
    ("run_id", "terminal_handle", "expected_lines"),
    [
        ("run_a1", None, [COORDINATOR_LINE]),
        (None, WORKER_HANDLE, [WORKER_LINE]),
        (None, None, []),
    ],
    ids=["coordinator", "worker", "neither"],
)
def test_a_prompt_carries_the_line_of_the_session_role(
    tmp_path: Path, run_id, terminal_handle, expected_lines
) -> None:
    replies = {"run-current": run_reply(run_id), "worker-list": workers_reply(WORKER_ROWS)}
    steps = [prompt_step(session_record(tmp_path))]
    output = run_plugin(
        steps, cli_command=orca_stub(tmp_path, replies), terminal_handle=terminal_handle
    )
    expected = noted("go on", *expected_lines) if expected_lines else "go on"
    assert output["results"][0]["event"]["prompt"]["text"] == expected


def test_the_plugin_finds_its_scripts_when_it_is_reached_through_a_link(tmp_path: Path) -> None:
    link = tmp_path / "plugins/cy-skills-hooks.js"
    link.parent.mkdir()
    link.symlink_to(PLUGIN)
    replies = {"run-current": run_reply("run_a1")}
    steps = [prompt_step(session_record(tmp_path))]
    output = run_plugin(steps, cli_command=orca_stub(tmp_path, replies), plugin=link)
    assert output["results"][0]["event"]["prompt"]["text"] == noted("go on", COORDINATOR_LINE)


def test_a_subagent_session_gets_no_line(tmp_path: Path) -> None:
    replies = {"run-current": run_reply("run_a1")}
    steps = [prompt_step(session_record(tmp_path, parent_id="ses_parent"))]
    output = run_plugin(steps, cli_command=orca_stub(tmp_path, replies))
    assert output["results"][0]["event"]["prompt"]["text"] == "go on"


def test_a_session_of_the_shared_service_gets_no_role_from_the_service_environment(
    tmp_path: Path,
) -> None:
    replies = {"run-current": run_reply("run_a1"), "worker-list": workers_reply(WORKER_ROWS)}
    steps = [prompt_step(session_record(tmp_path))]
    output = run_plugin(
        steps,
        cli_command=orca_stub(tmp_path, replies),
        terminal_handle=WORKER_HANDLE,
        plugin_arguments=("serve", "--service"),
    )
    assert output["results"][0]["event"]["prompt"]["text"] == "go on"


@pytest.mark.parametrize("cached_share", [0.0, 0.9], ids=["no cache", "mostly cached"])
@pytest.mark.parametrize(
    ("sum_at_prompt", "window", "expected_reminder"),
    [
        (PROBED_INPUT_SUMS[2], PROBED_WINDOW, None),
        (PROBED_INPUT_SUMS[2], 30000, f"Context is {LATEST_PROBED_STEP_THOUSANDS}k tokens"),
        (PROBED_INPUT_SUMS[2] + 20500, 30000, "Context is 20k tokens, past 50% of 30k"),
        (PROBED_INPUT_SUMS[2], 19000, WORKER_REMINDER),
    ],
    ids=["probed window", "step still running", "step ended", "past 80%"],
)
def test_the_context_size_is_the_input_of_the_latest_step_against_the_model_window(
    tmp_path: Path, cached_share, sum_at_prompt, window, expected_reminder
) -> None:
    def record(input_sum: int) -> dict[str, Any]:
        return session_record(tmp_path, input_sum, cached_tokens=int(input_sum * cached_share))

    replies = {"run-current": run_reply(None), "worker-list": workers_reply(WORKER_ROWS)}
    steps = [request_step("context", record(input_sum)) for input_sum in PROBED_INPUT_SUMS]
    steps.append(prompt_step(record(sum_at_prompt)))
    output = run_plugin(
        steps,
        cli_command=orca_stub(tmp_path, replies),
        terminal_handle=WORKER_HANDLE,
        window=window,
    )
    lines = output["results"][-1]["event"]["prompt"]["text"].splitlines()
    assert WORKER_LINE in lines
    reminders = [line for line in lines if line.startswith("Context is")]
    if expected_reminder is None:
        assert reminders == []
    else:
        assert len(reminders) == 1
        assert expected_reminder in reminders[0]


def steps_to_a_prompt(directory: Path, model_id: str) -> list[dict[str, Any]]:
    """Return the steps of a session across the probed input sums, ending at a prompt."""
    records = [
        session_record(directory, input_sum, model_id=model_id) for input_sum in PROBED_INPUT_SUMS
    ]
    return [*(request_step("context", record) for record in records), prompt_step(records[-1])]


def lines_at_prompts(output: dict[str, Any]) -> list[list[str]]:
    """Return the lines the plugin added to each prompt of the scenario."""
    texts = [
        result["event"]["prompt"]["text"]
        for result in output["results"]
        if "prompt" in result["event"]
    ]
    return [
        text.split("<session-note>\n")[1].removesuffix("\n</session-note>").splitlines()
        for text in texts
    ]


def test_an_unrecorded_model_gets_the_role_line_alone(tmp_path: Path) -> None:
    steps = steps_to_a_prompt(tmp_path, UNRECORDED_MODEL)
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    completed = run_plugin_raw(steps, cli_command=stub, window=17000)
    assert lines_at_prompts(json.loads(completed.stdout)) == [[COORDINATOR_LINE]]
    assert completed.stderr == ""


def test_a_recorded_model_at_half_its_window_is_reminded_of_a_new_task(tmp_path: Path) -> None:
    steps = steps_to_a_prompt(tmp_path, f"anthropic/{MILLION_TOKEN_MODEL}")
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    output = run_plugin(steps, cli_command=stub, window=30640)
    ((role_line, reminder),) = lines_at_prompts(output)
    assert role_line == COORDINATOR_LINE
    assert reminder.startswith("Context is 15k tokens, past 50% of 30k")
    assert NEW_TASK_REMINDER in reminder
    assert output["storage"] == {}


def test_the_question_about_a_hand_off_comes_once_in_a_session(tmp_path: Path) -> None:
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    steps = steps_to_a_prompt(tmp_path, MILLION_TOKEN_MODEL)
    output = run_plugin([*steps, steps[-1]], cli_command=stub, window=19000)
    first, later = lines_at_prompts(output)
    assert HANDOFF_QUESTION in first[-1] and "Run run_a1" in first[-1]
    assert NEW_TASK_REMINDER in later[-1] and HANDOFF_QUESTION not in later[-1]

    # A plugin that loads again knows it from its storage, and another session is still asked
    another = [
        step
        | {"sessions": [step["sessions"][0] | {"id": "ses_other"}]}
        | {"event": step["event"] | {"sessionID": "ses_other"}}
        for step in steps
    ]
    reloaded = run_plugin(
        [*steps, *another], cli_command=stub, window=19000, storage=output["storage"]
    )
    resumed, other_session = lines_at_prompts(reloaded)
    assert NEW_TASK_REMINDER in resumed[-1]
    assert HANDOFF_QUESTION in other_session[-1]


def test_an_unreadable_storage_costs_the_reminder_alone(tmp_path: Path) -> None:
    steps = steps_to_a_prompt(tmp_path, MILLION_TOKEN_MODEL)
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    completed = run_plugin_raw(steps, cli_command=stub, window=19000, storage=None)
    assert lines_at_prompts(json.loads(completed.stdout)) == [[COORDINATOR_LINE]]
    assert completed.stderr == "[cy-skills] context: Error: storage is closed\n"


def test_a_model_opencode_lists_no_window_for_gets_no_notice(tmp_path: Path) -> None:
    steps = steps_to_a_prompt(tmp_path, UNRECORDED_MODEL)
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    output = run_plugin(steps, cli_command=stub, window=0)
    assert lines_at_prompts(output) == [[COORDINATOR_LINE]]


def test_the_steps_after_a_compaction_carry_the_line_until_the_next_prompt(tmp_path: Path) -> None:
    replies = {"run-current": run_reply("run_a1")}
    steps = [
        request_step("context", session_record(tmp_path, 16794)),
        request_step("context", session_record(tmp_path, 31835)),
        request_step("compaction", session_record(tmp_path, 31835)),
        request_step("context", session_record(tmp_path, 40000)),
        request_step("context", session_record(tmp_path, 55000)),
        prompt_step(session_record(tmp_path, 55000)),
        request_step("context", session_record(tmp_path, 55000)),
    ]

    # At this window the step before the compaction is past 80%, and the one after it too
    output = run_plugin(steps, cli_command=orca_stub(tmp_path, replies), window=18000)
    systems = [result["event"].get("system") for result in output["results"]]
    with_line = [*BASE_SYSTEM, {"type": "text", "text": COORDINATOR_LINE}]
    assert systems == [
        BASE_SYSTEM,
        BASE_SYSTEM,
        BASE_SYSTEM,
        with_line,
        with_line,
        None,
        BASE_SYSTEM,
    ]
    prompt_lines = output["results"][5]["event"]["prompt"]["text"].splitlines()
    assert COORDINATOR_LINE in prompt_lines
    assert any(
        "Context is 15k tokens" in line and HANDOFF_QUESTION in line for line in prompt_lines
    )


@pytest.mark.parametrize(
    "has_step_after_compaction", [False, True], ids=["manual compaction", "step running"]
)
def test_a_size_read_across_a_compaction_is_not_used(
    tmp_path: Path, has_step_after_compaction
) -> None:
    # The compaction's own request is in the sum, here as large as the step before it
    sum_after_compaction = PROBED_INPUT_SUMS[1] + 15000
    replies = {"run-current": run_reply("run_a1")}
    steps = [
        request_step("context", session_record(tmp_path, PROBED_INPUT_SUMS[0])),
        request_step("context", session_record(tmp_path, PROBED_INPUT_SUMS[1])),
        request_step("compaction", session_record(tmp_path, PROBED_INPUT_SUMS[1])),
    ]
    if has_step_after_compaction:
        steps.append(request_step("context", session_record(tmp_path, sum_after_compaction)))
    steps.append(prompt_step(session_record(tmp_path, sum_after_compaction)))
    output = run_plugin(steps, cli_command=orca_stub(tmp_path, replies), window=18000)
    assert output["results"][-1]["event"]["prompt"]["text"] == noted("go on", COORDINATOR_LINE)


@pytest.mark.parametrize(
    ("tool", "tool_input", "parent_id", "is_refused"),
    [
        ("shell", {"command": "sleep 90"}, None, True),
        ("shell", {"command": "make build && sleep 2m"}, None, True),
        ("shell", {"command": "sleep 90", "background": True}, None, False),
        ("shell", {"command": "sleep 30"}, None, False),
        ("shell", {"command": "grep -r 'sleep 90' docs"}, None, False),
        ("shell", {"command": "sleep 90"}, "ses_parent", False),
        ("write", {"path": "notes.md", "content": "sleep 90"}, None, False),
    ],
    ids=[
        "long foreground sleep",
        "long sleep after a command",
        "backgrounded by the tool",
        "short sleep",
        "sleep only mentioned",
        "subagent",
        "another tool",
    ],
)
def test_a_long_foreground_sleep_in_the_shell_tool_is_rejected(
    tmp_path: Path, tool, tool_input, parent_id, is_refused
) -> None:
    record = session_record(tmp_path, parent_id=parent_id)
    output = run_plugin([tool_step("execute.before", record, tool, tool_input)])
    result = output["results"][0]
    assert result["event"]["input"] == tool_input
    if is_refused:
        assert SLEEP_PROBLEM in result["rejection"]
    else:
        assert result["rejection"] is None


@pytest.mark.parametrize(
    ("session_subdirectory", "tool_path"),
    [(".", "README.md"), (".", "{repository}/README.md"), ("nested", "../README.md")],
    ids=["relative", "absolute", "relative to a subdirectory"],
)
@pytest.mark.parametrize("tool", ["write", "edit"])
def test_a_written_file_that_breaks_a_doc_rule_shows_the_finding_in_the_tool_result(
    tmp_path: Path, tool, session_subdirectory, tool_path
) -> None:
    repository = linted_repository(tmp_path / "repository")
    (repository / "nested").mkdir()
    (repository / "README.md").write_text(README_WITH_HISTORY)
    record = session_record(repository / session_subdirectory)
    tool_input = {"path": tool_path.format(repository=repository)}
    step = tool_step(
        "execute.after", record, tool, tool_input, status="completed", result={"output": WRITE_OUTPUT}
    )

    # A server started from a Claude Code session inherits this, and it names another project
    output = run_plugin([step], extra_environment={"CLAUDE_PROJECT_DIR": str(tmp_path)})
    result = output["results"][0]["event"]["result"]
    assert result["output"] == WRITE_OUTPUT
    assert result["content"][0] == {"type": "text", "text": WRITE_OUTPUT}
    findings = result["content"][1]["text"].splitlines()
    assert len(result["content"]) == 2
    assert len(findings) == 2
    assert findings[1].startswith(README_FINDING)


@pytest.mark.parametrize(
    ("has_script", "readme", "tool", "outcome"),
    [
        (True, CLEAN_README, "write", {"status": "completed", "result": {"output": WRITE_OUTPUT}}),
        (False, README_WITH_HISTORY, "write", {"status": "completed", "result": {"output": "ok"}}),
        (True, README_WITH_HISTORY, "read", {"status": "completed", "result": {"output": "ok"}}),
        (True, README_WITH_HISTORY, "write", {"status": "error", "error": {"message": "denied"}}),
    ],
    ids=["clean file", "no doc-lint script", "a tool that writes nothing", "failed write"],
)
def test_a_tool_result_with_nothing_to_report_is_left_as_it_was(
    tmp_path: Path, has_script, readme, tool, outcome
) -> None:
    repository = linted_repository(tmp_path / "repository")
    if not has_script:
        (repository / "scripts/doc-lint.py").unlink()
    (repository / "README.md").write_text(readme)
    record = session_record(repository)
    step = tool_step("execute.after", record, tool, {"path": "README.md"}, **outcome)
    output = run_plugin([step])
    assert output["results"][0] == {"event": step["event"], "rejection": None}


def test_a_turn_ending_with_a_finding_is_continued_once(tmp_path: Path) -> None:
    repository = linted_repository(tmp_path / "repository")
    (repository / "README.md").write_text(README_WITH_HISTORY)
    record = session_record(repository)
    subagent = session_record(repository, parent_id=SESSION_ID, session_id="ses_child")
    steps = [idle_step(subagent), idle_step(record), idle_step(record)]
    steps += [prompt_step(record), idle_step(record)]
    output = run_plugin(steps)
    messages = output["syntheticMessages"]
    assert [message["sessionID"] for message in messages] == [SESSION_ID, SESSION_ID]
    for message in messages:
        findings = message["text"].splitlines()
        assert len(findings) == 2
        assert findings[1].startswith(README_FINDING)


def test_a_turn_ending_with_no_finding_goes_idle(tmp_path: Path) -> None:
    repository = linted_repository(tmp_path / "repository")
    output = run_plugin([idle_step(session_record(repository))])
    assert output["syntheticMessages"] == []


def test_an_idle_event_with_background_tasks_running_does_not_lint_or_consume_continuation(
    tmp_path: Path,
) -> None:
    repository = linted_repository(tmp_path / "repository")
    (repository / "README.md").write_text(README_WITH_HISTORY)
    record = session_record(repository)
    background_job = [{"id": "bg_1", "kind": "shell", "command": "sleep 90"}]
    steps = [idle_step(record, background=background_job), idle_step(record)]
    output = run_plugin(steps)
    assert len(output["syntheticMessages"]) == 1
    assert README_FINDING in output["syntheticMessages"][0]["text"]


def test_a_crashing_doc_lint_reports_a_warning_and_lets_the_call_through(tmp_path: Path) -> None:
    repository = linted_repository(tmp_path / "repository")
    (repository / "scripts/doc-lint.py").write_text("import sys\nsys.exit(1)\n")
    record = session_record(repository)
    step = tool_step(
        "execute.after",
        record,
        "write",
        {"path": "README.md"},
        status="completed",
        result={"output": WRITE_OUTPUT},
    )
    completed = run_plugin_raw([step, idle_step(record)])
    output = json.loads(completed.stdout)
    assert output["results"][0] == {"event": step["event"], "rejection": None}
    assert output["syntheticMessages"] == []
    assert "[cy-skills] execute.after:" in completed.stderr
    assert "[cy-skills] experimental.idle:" in completed.stderr


def test_a_failing_session_lookup_lets_every_call_through(tmp_path: Path) -> None:
    repository = linted_repository(tmp_path / "repository")
    (repository / "README.md").write_text(README_WITH_HISTORY)
    record = session_record(repository)
    replies = {"run-current": run_reply("run_a1")}
    written = {"status": "completed", "result": {"output": WRITE_OUTPUT}}
    steps = [
        prompt_step(record),
        request_step("compaction", record),
        request_step("context", record),
        tool_step("execute.before", record, "shell", {"command": "sleep 90"}),
        tool_step("execute.after", record, "write", {"path": "README.md"}, **written),
        idle_step(record),
    ]
    for step in steps:
        step["sessionLookupFails"] = True
    output = run_plugin(steps, cli_command=orca_stub(tmp_path, replies))
    expected = [{"event": step["event"], "rejection": None} for step in steps]
    assert output == {"results": expected, "syntheticMessages": [], "storage": {}}


def test_a_script_that_hangs_is_stopped_with_its_children_and_lets_the_prompt_through(
    tmp_path: Path,
) -> None:
    plugin = tmp_path / "hooks/adapters/opencode.js"
    plugin.parent.mkdir(parents=True)
    shutil.copy(PLUGIN, plugin)
    (tmp_path / "hooks/session_note.py").write_text(HANGING_SCRIPT)
    started = time.monotonic()
    output = run_plugin([prompt_step(session_record(tmp_path))], plugin=plugin)
    assert time.monotonic() - started < SCRIPT_LIMIT_SECONDS + REAPING_SECONDS
    assert output["results"][0]["event"]["prompt"]["text"] == "go on"
    helper_process_id = int((tmp_path / "hooks/helper.pid").read_text())
    reaping_deadline = time.monotonic() + REAPING_SECONDS
    while is_running(helper_process_id) and time.monotonic() < reaping_deadline:
        time.sleep(0.1)
    assert not is_running(helper_process_id)
