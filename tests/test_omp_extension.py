"""Check the OMP extension from each OMP event to what it hands back, through the real scripts."""

import json
import os
import shutil
import subprocess
import sys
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
    REAPING_SECONDS,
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
DRIVER = REPOSITORY / "tests/drive_omp_extension.mjs"
DOC_LINT_TEMPLATE = REPOSITORY / "skills/maintaining-project-docs/templates/doc-lint.template.py"

# OMP runs an extension in Bun, and Node reads the same file by dropping its types
JS_RUNTIME = shutil.which("bun") or shutil.which("node")
SHORT_SCRIPT_TIMEOUT_MS = 300
HANDLER_SECONDS = 5

PROBED_USAGE = {"tokens": 15258, "contextWindow": 262144, "percent": 5.82}
HALF_FULL_USAGE = {"tokens": 131072, "contextWindow": 262144, "percent": 50.0}
FULL_USAGE = {"tokens": 236000, "contextWindow": 262144, "percent": 90.03}
NEARLY_FULL_USAGE = {"tokens": 215000, "contextWindow": 262144, "percent": 82.02}
PROMPT: dict[str, Any] = {
    "type": "before_agent_start",
    "reason": "prompt",
    "prompt": "go on",
    "systemPrompt": [],
}
COMPACTION_END: dict[str, Any] = {
    "type": "auto_compaction_end",
    "action": "context-full",
    "result": {"summary": "earlier work", "firstKeptEntryId": "e1", "tokensBefore": 240000},
    "aborted": False,
    "willRetry": False,
}
RUN_STOP: dict[str, Any] = {
    "type": "session_stop",
    "messages": [],
    "turn_id": 0,
    "session_id": "01a29ef1",
    "stop_hook_active": False,
}
TOOL_OUTPUT = {"type": "text", "text": "Wrote the file"}
NOTE_MESSAGE = {"customType": "session-note", "display": False}
CLEAN_ROADMAP = "# Roadmap\n\n**Updated** One sentence.\n"
ROADMAP_WITH_ADDENDUM = CLEAN_ROADMAP + "\nAddendum: one more round.\n"
ADDENDUM_FINDING = "ROADMAP.md:5: roadmap-addendum: rewrite the section instead of annotating it."
SLEEP_REFUSAL = "A foreground sleep over 60 s holds this turn open"

# Hangs with a child of its own, as `uv` does while the script it runs is stuck
HANGING_UV = """#!{python}
import subprocess
from pathlib import Path

helper = subprocess.Popen(["sleep", "20"])
Path(__file__).with_name("helper.pid").write_text(str(helper.pid))
helper.wait()
"""

pytestmark = pytest.mark.skipif(JS_RUNTIME is None, reason="needs bun or node on PATH")


def run_session(
    events: list[dict[str, Any]], cwd: Path, environment: dict[str, str] | None = None, **session
) -> dict[str, Any]:
    """Return what the extension did with the events of one OMP session, in order."""
    assert JS_RUNTIME is not None
    outside_orca = {
        name: value for name, value in os.environ.items() if not name.startswith("ORCA_")
    }
    result = subprocess.run(
        [JS_RUNTIME, str(DRIVER)],
        input=json.dumps({"cwd": str(cwd), "events": events, **session}),
        env=outside_orca | (environment or {}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def as_worker(directory: Path) -> dict[str, str]:
    """Return the environment of an OMP session that Orca started as a worker."""
    replies = {"run-current": run_reply(None), "worker-list": workers_reply(WORKER_ROWS)}
    return {
        "ORCA_CLI_COMMAND": str(orca_stub(directory, replies)),
        "ORCA_TERMINAL_HANDLE": WORKER_HANDLE,
    }


def as_coordinator(directory: Path) -> dict[str, str]:
    """Return the environment of an OMP session that coordinates a Run."""
    return {"ORCA_CLI_COMMAND": str(orca_stub(directory, {"run-current": run_reply("run_a1")}))}


def note_lines(result: dict[str, Any] | None) -> list[str]:
    return result["message"]["content"].splitlines() if result else []


def shell_call(command: str, **tool_input) -> dict[str, Any]:
    call_input = {"command": command, **tool_input}
    return {"type": "tool_call", "toolCallId": "call_1", "toolName": "bash", "input": call_input}


def tool_result(tool_name: str, tool_input: dict[str, Any], **fields) -> dict[str, Any]:
    result = {"type": "tool_result", "toolCallId": "call_1", "toolName": tool_name}
    return result | {"input": tool_input, "content": [TOOL_OUTPUT], "isError": False} | fields


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Return a repository that carries the doc-lint template as its own script."""
    root = tmp_path / "project"
    (root / "scripts").mkdir(parents=True)
    shutil.copy(DOC_LINT_TEMPLATE, root / "scripts/doc-lint.py")
    (root / "ROADMAP.md").write_text(CLEAN_ROADMAP)
    git(root, "init", "--quiet")
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "--message", "Start")
    return root


def test_a_message_to_a_worker_carries_its_role_line_as_hidden_context(tmp_path: Path) -> None:
    session = run_session([PROMPT], tmp_path, as_worker(tmp_path), context_usage=PROBED_USAGE)
    assert session["results"] == [{"message": NOTE_MESSAGE | {"content": WORKER_LINE}}]
    assert session["notices"] == []


def test_a_message_to_a_session_with_no_role_and_room_left_adds_nothing(tmp_path: Path) -> None:
    session = run_session([PROMPT], tmp_path, context_usage=PROBED_USAGE)
    assert session["results"] == [None]


def test_the_reminder_follows_the_usage_omp_reports(tmp_path: Path) -> None:
    session = run_session(
        [PROMPT],
        tmp_path,
        as_worker(tmp_path),
        context_usage=NEARLY_FULL_USAGE,
        model_id=MILLION_TOKEN_MODEL,
    )
    role_line, reminder = note_lines(session["results"][0])
    assert role_line == WORKER_LINE
    assert reminder.startswith(
        "Context is 215k tokens, past the owner's hand-off line at 80% of 262k"
    )
    assert WORKER_REMINDER in reminder


def test_an_unrecorded_model_gets_the_role_line_alone(tmp_path: Path) -> None:
    session = run_session(
        [PROMPT],
        tmp_path,
        as_coordinator(tmp_path),
        context_usage=FULL_USAGE,
        model_id=UNRECORDED_MODEL,
    )
    assert note_lines(session["results"][0]) == [COORDINATOR_LINE]
    assert session["notices"] == []


def test_a_recorded_model_at_half_its_window_is_reminded_of_a_new_task(tmp_path: Path) -> None:
    session = run_session(
        [PROMPT],
        tmp_path,
        as_coordinator(tmp_path),
        context_usage=HALF_FULL_USAGE,
        model_id=f"anthropic/{MILLION_TOKEN_MODEL}",
    )
    role_line, reminder = note_lines(session["results"][0])
    assert role_line == COORDINATOR_LINE
    assert reminder.startswith("Context is 131k tokens, past 50% of 262k")
    assert NEW_TASK_REMINDER in reminder


def test_the_question_about_a_hand_off_comes_once_in_a_session(tmp_path: Path) -> None:
    context = {"context_usage": NEARLY_FULL_USAGE, "model_id": MILLION_TOKEN_MODEL}
    environment = as_coordinator(tmp_path)
    events = [PROMPT, COMPACTION_END, PROMPT]
    session = run_session(events, tmp_path, environment, **context)
    first, _, later = session["results"]
    assert HANDOFF_QUESTION in note_lines(first)[-1]
    assert "Run run_a1" in note_lines(first)[-1]
    assert NEW_TASK_REMINDER in note_lines(later)[-1]
    assert HANDOFF_QUESTION not in note_lines(later)[-1]

    # OMP measures the context again at the message this note is read with
    assert [sent["message"]["content"] for sent in session["sentMessages"]] == [COORDINATOR_LINE]

    # A session OMP resumes has the note among its entries
    entries = [{"type": "custom_message", **first["message"]}]
    resumed = run_session([PROMPT], tmp_path, environment, entries=entries, **context)
    assert NEW_TASK_REMINDER in note_lines(resumed["results"][0])[-1]


def test_only_a_note_of_the_extension_counts_as_the_question(tmp_path: Path) -> None:
    entries = [
        {"type": "message", "message": {"role": "user", "content": HANDOFF_QUESTION}},
        {"type": "custom_message", "customType": "other", "content": HANDOFF_QUESTION},
        {"type": "custom_message", **NOTE_MESSAGE, "content": NEW_TASK_REMINDER},
    ]
    session = run_session(
        [PROMPT],
        tmp_path,
        entries=entries,
        context_usage=NEARLY_FULL_USAGE,
        model_id=MILLION_TOKEN_MODEL,
    )
    assert HANDOFF_QUESTION in note_lines(session["results"][0])[-1]


@pytest.mark.parametrize("model_id", [MILLION_TOKEN_MODEL, UNRECORDED_MODEL, None])
@pytest.mark.parametrize(
    "context",
    [
        {"context_usage": None},
        {"context_usage": "unreadable"},
        {"context_usage": FULL_USAGE | {"contextWindow": 0}},
        {"context_usage": FULL_USAGE, "entries": "unreadable"},
    ],
    ids=["no usage", "unreadable usage", "no window", "unreadable entries"],
)
def test_a_context_omp_cannot_give_costs_no_role_line(tmp_path: Path, context, model_id) -> None:
    session = run_session([PROMPT], tmp_path, as_worker(tmp_path), model_id=model_id, **context)
    assert note_lines(session["results"][0]) == [WORKER_LINE]


@pytest.mark.parametrize(
    ("event", "agent_kind"),
    [(PROMPT | {"reason": "revive", "prompt": ""}, "main"), (PROMPT, "sub")],
)
def test_a_revived_or_spawned_subagent_gets_no_line(tmp_path: Path, event, agent_kind) -> None:
    session = run_session([event], tmp_path, as_worker(tmp_path), agent_kind=agent_kind)
    assert session["results"] == [None]


def test_a_failing_orca_command_adds_nothing_and_lets_the_message_through(tmp_path: Path) -> None:
    refused = {"run-current": {"ok": False, "error": {"code": "runtime_unavailable"}}}
    environment = {"ORCA_CLI_COMMAND": str(orca_stub(tmp_path, refused))}
    session = run_session([PROMPT], tmp_path, environment)
    assert session["results"] == [None]


def test_an_automatic_compaction_is_followed_by_the_line_without_a_turn(tmp_path: Path) -> None:
    session = run_session([COMPACTION_END], tmp_path, as_worker(tmp_path))
    assert session["results"] == [None]
    assert session["sentMessages"] == [
        {
            "message": NOTE_MESSAGE | {"content": WORKER_LINE},
            "options": {"deliverAs": "nextTurn"},
        }
    ]


@pytest.mark.parametrize(
    "outcome",
    [{"aborted": True}, {"skipped": True}, {"errorMessage": "no model"}],
    ids=["aborted", "skipped", "failed"],
)
def test_a_compaction_that_did_not_happen_sends_nothing(tmp_path: Path, outcome) -> None:
    session = run_session([COMPACTION_END | outcome], tmp_path, as_worker(tmp_path))
    assert session["sentMessages"] == []


def test_a_long_foreground_sleep_is_refused_with_the_reason(tmp_path: Path) -> None:
    refusal = run_session([shell_call("sleep 90")], tmp_path)["results"][0]
    assert refusal["block"] is True
    assert refusal["reason"].startswith(SLEEP_REFUSAL)

    # OMP's shell tool has no background option, and the rule refuses its `cmd &`
    assert "background option" not in refusal["reason"]
    assert "the shell tool's `name`" in refusal["reason"]


@pytest.mark.parametrize(
    "event",
    [
        shell_call("sleep 30"),
        shell_call("echo 'sleep 90'"),
        shell_call("sleep 90", name="wait"),
        shell_call("sleep 90") | {"toolName": "write"},
        shell_call("sleep 90") | {"input": {}},
    ],
    ids=["short", "only mentioned", "a named service", "another tool", "no command"],
)
def test_any_other_tool_call_goes_through(tmp_path: Path, event) -> None:
    assert run_session([event], tmp_path)["results"] == [None]


def test_a_blank_service_name_backgrounds_nothing(tmp_path: Path) -> None:
    refusal = run_session([shell_call("sleep 90", name=" ")], tmp_path)["results"][0]
    assert refusal["block"] is True


def test_a_subagent_may_sleep(tmp_path: Path) -> None:
    session = run_session([shell_call("sleep 90")], tmp_path, agent_kind="sub")
    assert session["results"] == [None]


@pytest.mark.parametrize(
    ("tool_name", "tool_input"),
    [
        ("write", {"path": "ROADMAP.md", "content": ROADMAP_WITH_ADDENDUM}),
        ("edit", {"input": "@@:open ROADMAP.md\n@@:find\nOne sentence.\n@@:after\nAddendum"}),
        ("edit", {"input": "[ROADMAP.md#a1b2]\n+ Addendum", "paths": ["ROADMAP.md"]}),
    ],
    ids=["write", "edit, from its header", "edit, from the paths OMP derived"],
)
def test_a_write_that_breaks_a_doc_rule_shows_the_finding_in_its_result(
    project: Path, tool_name, tool_input
) -> None:
    (project / "ROADMAP.md").write_text(ROADMAP_WITH_ADDENDUM)
    session = run_session([tool_result(tool_name, tool_input)], project)
    finding = {"type": "text", "text": f"scripts/doc-lint.py found:\n{ADDENDUM_FINDING}"}
    assert session["results"] == [{"content": [TOOL_OUTPUT, finding]}]
    assert session["notices"] == []


def test_the_template_lints_the_file_the_adapter_names_from_a_subdirectory(project: Path) -> None:
    (project / "docs").mkdir()
    (project / "ROADMAP.md").write_text(ROADMAP_WITH_ADDENDUM)
    written = tool_result("write", {"path": "../ROADMAP.md", "content": ROADMAP_WITH_ADDENDUM})
    report = run_session([written], project / "docs")["results"][0]["content"][-1]["text"]
    assert ADDENDUM_FINDING in report


@pytest.mark.parametrize(
    "event",
    [
        tool_result("write", {"path": "ROADMAP.md", "content": CLEAN_ROADMAP}),
        tool_result("write", {"path": "notes.txt", "content": "Addendum"}),
        tool_result("bash", {"command": "echo Addendum >> ROADMAP.md"}),
        tool_result("write", {"path": "ROADMAP.md", "content": ""}, isError=True),
    ],
    ids=["a clean file", "a file with no rule", "another tool", "a failed write"],
)
def test_a_result_with_nothing_to_report_is_left_alone(project: Path, event) -> None:
    if event["toolName"] == "bash" or event["isError"]:
        (project / "ROADMAP.md").write_text(ROADMAP_WITH_ADDENDUM)
    assert run_session([event], project)["results"] == [None]


def test_a_repository_without_a_doc_lint_script_is_left_alone(project: Path) -> None:
    (project / "scripts/doc-lint.py").unlink()
    (project / "ROADMAP.md").write_text(ROADMAP_WITH_ADDENDUM)
    written = tool_result("write", {"path": "ROADMAP.md", "content": ROADMAP_WITH_ADDENDUM})
    assert run_session([written, RUN_STOP], project)["results"] == [None, None]


def test_a_run_that_stops_with_a_finding_continues_with_it_once(project: Path) -> None:
    (project / "ROADMAP.md").write_text(ROADMAP_WITH_ADDENDUM)
    stop_of_the_continuation = RUN_STOP | {"turn_id": 1, "stop_hook_active": True}
    continuation, second_stop = run_session([RUN_STOP, stop_of_the_continuation], project)[
        "results"
    ]
    assert continuation["continue"] is True
    assert continuation["additionalContext"].startswith("scripts/doc-lint.py --diff found")
    assert continuation["additionalContext"].endswith(f"\n{ADDENDUM_FINDING}")
    assert second_stop is None


def test_a_run_that_stops_with_nothing_found_is_left_to_stop(project: Path) -> None:
    assert run_session([RUN_STOP], project)["results"] == [None]


def test_a_crashing_doc_lint_lets_the_call_through_and_warns_once(project: Path) -> None:
    (project / "scripts/doc-lint.py").write_text("import sys\nsys.exit(1)\n")
    written = tool_result("write", {"path": "ROADMAP.md", "content": ROADMAP_WITH_ADDENDUM})
    session = run_session([written, RUN_STOP], project)
    assert session["results"] == [None, None]
    (notice,) = session["notices"]
    assert notice["level"] == "warning"
    assert notice["message"].startswith("cy-skills hooks: tool_result: ")
    assert "exited 1" in notice["message"]


def test_a_missing_uv_lets_every_call_through_and_says_so_once(tmp_path: Path) -> None:
    events = [shell_call("sleep 90"), PROMPT, shell_call("sleep 90")]
    session = run_session(events, tmp_path, {"PATH": str(tmp_path)})
    assert session["results"] == [None, None, None]
    (notice,) = session["notices"]
    assert notice["level"] == "warning"
    assert notice["message"].startswith("cy-skills hooks: tool_call: ")


def test_a_hanging_script_and_its_children_stop_at_the_limit(tmp_path: Path) -> None:
    stub = tmp_path / "uv"
    stub.write_text(HANGING_UV.format(python=sys.executable))
    stub.chmod(0o755)
    environment = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    started = time.monotonic()
    session = run_session(
        [shell_call("sleep 90")], tmp_path, environment, script_timeout_ms=SHORT_SCRIPT_TIMEOUT_MS
    )
    assert time.monotonic() - started < HANDLER_SECONDS
    assert session["results"] == [None]
    assert f"ran past {SHORT_SCRIPT_TIMEOUT_MS} ms" in session["notices"][0]["message"]
    helper_pid = int((tmp_path / "helper.pid").read_text())
    reaped_by = time.monotonic() + REAPING_SECONDS
    while is_running(helper_pid) and time.monotonic() < reaped_by:
        time.sleep(0.05)
    assert not is_running(helper_pid)
