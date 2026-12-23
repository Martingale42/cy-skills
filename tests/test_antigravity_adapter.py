"""Check what the Antigravity adapter answers to each hook event Antigravity sends it."""

import json
import shutil
import time
from pathlib import Path
from typing import Any

import pytest
from test_hooks import git
from test_session_note import (
    COORDINATOR_LINE,
    HANDOFF_QUESTION,
    HOOK_TIMEOUT_SECONDS,
    NEW_TASK_REMINDER,
    REAPING_SECONDS,
    UNRECORDED_MODEL,
    WINDOW_NOTICE,
    WORKER_HANDLE,
    WORKER_LINE,
    WORKER_REMINDER,
    WORKER_ROWS,
    is_running,
    orca_stub,
    run_in_session,
    run_reply,
    workers_reply,
)

REPOSITORY = Path(__file__).resolve().parent.parent
ADAPTER = REPOSITORY / "hooks/adapters/antigravity.py"
DOC_LINT_TEMPLATE = REPOSITORY / "skills/maintaining-project-docs/templates/doc-lint.template.py"
CONVERSATION = "11111111-2222-4333-8444-555555555555"
RECORDED_MODEL = "gemini-4-neon-high"
STOP_ALLOWED = {"decision": ""}
SLEEP_REFUSAL = "A foreground sleep over 60 s"
BACKGROUND_OPTION = "In Antigravity that option is WaitMsBeforeAsync at 500."
TOOL_RESULT = "Created file."
DATED_README = "# Project\n\nSince 2026-01-01 the tool reads TOML.\n"
README_FINDING = "README.md:3: readme-history: README says how to run and configure"
WRITE_FINDINGS = "scripts/doc-lint.py found, in what this write added:"
TURN_END_FINDINGS = "scripts/doc-lint.py found, in the files changed since the last commit."

# Event-specific fields Antigravity sends on PreInvocation and Stop
FIRST_CALL_OF_A_MESSAGE = {"initialNumSteps": 5, "invocationNum": 0}
LATER_CALL_OF_A_MESSAGE = {"initialNumSteps": 7, "invocationNum": 1}
NORMAL_TURN_END = {
    "continuationActive": False,
    "error": "",
    "executionNum": 0,
    "fullyIdle": True,
    "terminationReason": "NO_TOOL_CALL",
}

INJECTED = (
    "The following is a <SYSTEM_MESSAGE> not actually sent by the user. It is provided by the "
    "system as important information to pay attention to.\n\n<SYSTEM_MESSAGE>\n"
    "The following system message was injected by a PreInvocation hook:\n{lines}\n"
    "</SYSTEM_MESSAGE>"
)

# Exits like a script that broke, or hangs with a child of its own
CRASHING_DOC_LINT = "import sys\nsys.exit(1)\n"
HANGING_DOC_LINT = """import subprocess
from pathlib import Path

helper = subprocess.Popen(["sleep", "20"])
Path(__file__).with_name("helper.pid").write_text(str(helper.pid))
helper.wait()
"""


def event(directory: Path, event_name: str, **fields: Any) -> dict[str, Any]:
    """Return an Antigravity hook event payload with its common fields, in that directory."""
    session = directory / "brain" / CONVERSATION
    common = {
        "artifactDirectoryPath": str(session),
        "conversationId": CONVERSATION,
        "cwd": str(directory),
        "hookEventName": event_name,
        "lastUserInput": "Which colour?",
        "modelName": RECORDED_MODEL,
        "rootConversationId": CONVERSATION,
        "transcriptPath": str(session / ".system_generated/logs/transcript_full.jsonl"),
        "workspacePaths": [str(directory)],
    }
    return common | fields


def first_call(directory: Path, **fields: Any) -> dict[str, Any]:
    return event(directory, "PreInvocation", **FIRST_CALL_OF_A_MESSAGE) | fields


def tool_event(directory: Path, event_name: str, tool: str, **arguments: Any) -> dict[str, Any]:
    """Return a tool event's input, whose result and error only the later event carries."""
    tool_call = {"id": "toolu_01", "name": tool, "args": arguments}
    outcome = {"result": TOOL_RESULT, "error": ""} if event_name == "PostToolUse" else {}
    return event(directory, event_name, toolCall=tool_call, stepIdx=6) | outcome


def shell_call(directory: Path, command: str, **arguments: Any) -> dict[str, Any]:
    shell_arguments = {"CommandLine": command, "WaitMsBeforeAsync": 10000, "toolSummary": "Wait"}
    return tool_event(directory, "PreToolUse", "run_command", **shell_arguments | arguments)


def model_call(input_tokens: int, cache_read_tokens: int) -> dict[str, Any]:
    """Return one Antigravity transcript row for a model call."""
    return {
        "step_index": 3,
        "source": "MODEL",
        "type": "PLANNER_RESPONSE",
        "status": "DONE",
        "created_at": "2026-12-22T16:37:37Z",
        "model": RECORDED_MODEL,
        "input_tokens": input_tokens,
        "cache_read_tokens": cache_read_tokens,
        "output_tokens": 112,
        "content": "Asked.",
    }


def transcript_row(row_type: str, source: str, content: str) -> dict[str, Any]:
    row = {"step_index": 0, "source": source, "type": row_type, "status": "DONE"}
    return row | {"content": content}


USER_INPUT = transcript_row("USER_INPUT", "USER_EXPLICIT", "Which colour?")
TOOL_OUTPUT = transcript_row("GENERIC", "MODEL", "Command exited with code 0.") | {"exit_code": 0}


def write_transcript(hook_input: dict[str, Any], *rows: dict[str, Any]) -> dict[str, Any]:
    """Write the rows where the event says the transcript is, and return the event."""
    transcript = Path(hook_input["transcriptPath"])
    transcript.parent.mkdir(parents=True, exist_ok=True)
    transcript.write_text("".join(json.dumps(row) + "\n" for row in rows))
    return hook_input


def answer(
    hook_input: dict[str, Any], cli_command: Path | None = None, terminal_handle: str | None = None
) -> dict[str, Any]:
    """Return the adapter's answer, which Antigravity only reads as one JSON object."""
    result = run_in_session(ADAPTER, json.dumps(hook_input), cli_command, terminal_handle)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def injected_lines(
    hook_input: dict[str, Any], cli_command: Path | None = None, terminal_handle: str | None = None
) -> list[str]:
    """Return the lines the adapter injects as one system message, empty when it injects none."""
    injection = answer(hook_input, cli_command, terminal_handle)
    if not injection:
        return []
    ((step,),) = injection.values()
    lines = step["systemMessage"]["systemMessage"]
    assert injection == {"injectSteps": [{"systemMessage": {"systemMessage": lines}}]}
    return lines.splitlines()


@pytest.mark.parametrize(
    ("run_id", "terminal_handle", "expected"),
    [
        ("run_a1", None, [COORDINATOR_LINE]),
        (None, WORKER_HANDLE, [WORKER_LINE]),
        (None, None, []),
    ],
    ids=["coordinator", "worker", "neither"],
)
def test_the_first_call_of_a_message_carries_the_role_line(
    tmp_path: Path, run_id, terminal_handle, expected
) -> None:
    replies = {"run-current": run_reply(run_id), "worker-list": workers_reply(WORKER_ROWS)}
    stub = orca_stub(tmp_path, replies)
    assert injected_lines(first_call(tmp_path), stub, terminal_handle) == expected


def test_only_the_first_call_of_the_session_s_own_message_is_told(tmp_path: Path) -> None:
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    later_call = event(tmp_path, "PreInvocation", **LATER_CALL_OF_A_MESSAGE)
    subagent_call = first_call(tmp_path, conversationId="a-subagent-s-conversation")
    for untold in (later_call, subagent_call, event(tmp_path, "SessionStart")):
        assert answer(untold, stub) == {}
    assert injected_lines(first_call(tmp_path), stub) == [COORDINATOR_LINE]


@pytest.mark.parametrize(
    ("calls", "reminder"),
    [
        ([model_call(2121, 15149)], None),
        ([model_call(100_000, 399_999)], None),
        ([model_call(100_000, 400_000)], NEW_TASK_REMINDER),
        ([model_call(1, 799_999)], HANDOFF_QUESTION),
        ([model_call(1, 899_999), model_call(2121, 15149)], None),
        ([model_call(2121, 15149), model_call(900_000, 0), TOOL_OUTPUT], HANDOFF_QUESTION),
    ],
    ids=["small usage", "below half", "half", "four fifths", "shrunk", "tool output last"],
)
def test_the_context_size_is_what_the_latest_model_call_read(
    tmp_path: Path, calls, reminder
) -> None:
    lines = injected_lines(write_transcript(first_call(tmp_path), USER_INPUT, *calls))
    assert [reminder in line for line in lines] == [True] * bool(reminder)


def test_a_worker_past_the_hand_off_line_is_told_to_report(tmp_path: Path) -> None:
    replies = {"run-current": run_reply(None), "worker-list": workers_reply(WORKER_ROWS)}
    hook_input = write_transcript(first_call(tmp_path), model_call(1, 799_999))
    role_line, reminder = injected_lines(hook_input, orca_stub(tmp_path, replies), WORKER_HANDLE)
    assert role_line == WORKER_LINE
    assert WORKER_REMINDER in reminder and "ask the owner" not in reminder


@pytest.mark.parametrize("run_id", ["run_a1", None], ids=["coordinator", "neither"])
def test_the_hand_off_question_comes_once_in_a_session(tmp_path: Path, run_id) -> None:
    stub = orca_stub(tmp_path, {"run-current": run_reply(run_id)})
    hook_input = first_call(tmp_path)
    call = model_call(12_345, 800_000)
    first_lines = injected_lines(write_transcript(hook_input, call), stub)
    assert HANDOFF_QUESTION in first_lines[-1]
    assert ("Run run_a1" in first_lines[-1]) is (run_id is not None)

    quoted = transcript_row("USER_INPUT", "USER_EXPLICIT", f"What is this? {first_lines[-1]}")
    assert injected_lines(write_transcript(hook_input, quoted, call), stub) == first_lines
    peer_mail = transcript_row("SYSTEM_MESSAGE", "SYSTEM", f"[Message] {first_lines[-1]}")
    assert injected_lines(write_transcript(hook_input, peer_mail, call), stub) == first_lines
    content = INJECTED.format(lines="\n".join(first_lines))
    injected = transcript_row("SYSTEM_MESSAGE", "SYSTEM_SDK", content)
    later_line = injected_lines(write_transcript(hook_input, injected, call), stub)[-1]
    assert NEW_TASK_REMINDER in later_line and HANDOFF_QUESTION not in later_line


def test_a_malformed_transcript_line_with_the_marker_does_not_drop_reminders(
    tmp_path: Path,
) -> None:
    hook_input = first_call(tmp_path)
    call = model_call(12_345, 800_000)
    transcript = Path(hook_input["transcriptPath"])
    transcript.parent.mkdir(parents=True, exist_ok=True)
    malformed = f'{{"broken": "{HANDOFF_QUESTION}"\n'
    transcript.write_text(malformed + json.dumps(call) + "\n")
    (line,) = injected_lines(hook_input)
    assert HANDOFF_QUESTION in line


def test_an_unrecorded_model_says_so_at_the_first_message_only(tmp_path: Path) -> None:
    first_message = first_call(tmp_path, modelName=UNRECORDED_MODEL)
    assert injected_lines(first_message) == [WINDOW_NOTICE]

    # Antigravity keeps what a hook injected as a system message row of the transcript
    quoted = transcript_row("USER_INPUT", "USER_EXPLICIT", f"What does this mean? {WINDOW_NOTICE}")
    injected = transcript_row("SYSTEM_MESSAGE", "SYSTEM_SDK", INJECTED.format(lines=WINDOW_NOTICE))
    calls = [model_call(1, 899_999)]
    assert injected_lines(write_transcript(first_message, quoted, *calls)) == [WINDOW_NOTICE]
    assert injected_lines(write_transcript(first_message, injected, *calls)) == []


@pytest.mark.parametrize("transcript", ['[]\n"text"\n', '{"input_tokens": "many"}\n'])
def test_an_unreadable_transcript_costs_no_role_line(tmp_path: Path, transcript) -> None:
    hook_input = write_transcript(first_call(tmp_path))
    Path(hook_input["transcriptPath"]).write_text(transcript)
    stub = orca_stub(tmp_path, {"run-current": run_reply("run_a1")})
    assert injected_lines(hook_input, stub) == [COORDINATOR_LINE]


def test_a_failing_orca_command_injects_nothing(tmp_path: Path) -> None:
    refused = {"run-current": {"ok": False, "error": {"code": "runtime_unavailable"}}}
    hook_input = write_transcript(first_call(tmp_path), model_call(1, 899_999))
    assert answer(hook_input, orca_stub(tmp_path, refused), WORKER_HANDLE) == {}


@pytest.mark.parametrize(
    ("command", "arguments", "is_refused"),
    [
        ("sleep 90", {}, True),
        ("cp a b; sleep 90; tail log", {"WaitMsBeforeAsync": 501}, True),
        ("sleep 90", {"IsDaemon": False}, True),
        ("sleep 60", {}, False),
        ('grep "a; sleep 90" log', {}, False),
        ("sleep 90", {"WaitMsBeforeAsync": 500}, False),
        ("sleep 90", {"WaitMsBeforeAsync": 500.0}, False),
        ("while true; do date; sleep 90; done", {"IsDaemon": True}, False),
    ],
)
def test_only_a_long_sleep_the_model_keeps_in_the_foreground_is_denied(
    tmp_path: Path, command, arguments, is_refused
) -> None:
    decision = answer(shell_call(tmp_path, command, **arguments))
    if is_refused:
        assert decision.pop("reason").startswith(SLEEP_REFUSAL)
        assert decision == {"decision": "deny"}
    else:
        assert decision == {}


def test_the_denial_names_antigravity_s_own_background_option(tmp_path: Path) -> None:
    assert answer(shell_call(tmp_path, "sleep 90"))["reason"].endswith(BACKGROUND_OPTION)


def test_a_sleep_outside_the_session_s_own_shell_tool_is_let_through(tmp_path: Path) -> None:
    other_tool = tool_event(tmp_path, "PreToolUse", "write_file", CommandLine="sleep 90")
    subagent = shell_call(tmp_path, "sleep 90") | {"conversationId": "a-subagent-s-conversation"}
    no_command = tool_event(tmp_path, "PreToolUse", "run_command", WaitMsBeforeAsync=10000)
    for allowed in (other_tool, subagent, no_command):
        assert answer(allowed) == {}


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """Return a repository with a clean README committed beside the doc-lint template."""
    root = tmp_path / "project"
    (root / "scripts").mkdir(parents=True)
    (root / "docs").mkdir()
    shutil.copy(DOC_LINT_TEMPLATE, root / "scripts/doc-lint.py")
    (root / "README.md").write_text("# Project\n")
    git(root, "init", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    return root


def written(directory: Path, tool: str, path: str) -> dict[str, Any]:
    arguments = {
        "write_file": {"Content": DATED_README},
        "edit_file": {"Target": "# Project\n", "Replacement": DATED_README},
    }
    return tool_event(directory, "PostToolUse", tool, Path=path, **arguments[tool])


@pytest.mark.parametrize(
    ("tool", "working_directory", "path"),
    [
        ("write_file", "", "{root}/README.md"),
        ("edit_file", "", "README.md"),
        ("edit_file", "docs", "../README.md"),
    ],
)
def test_a_write_that_breaks_a_doc_rule_adds_the_finding_to_the_tool_result(
    project: Path, tool, working_directory, path
) -> None:
    (project / "README.md").write_text(DATED_README)
    hook_input = written(project / working_directory, tool, path.format(root=project))
    added = f"{TOOL_RESULT}\n\n{WRITE_FINDINGS}\n{README_FINDING}"
    assert answer(hook_input)["overwriteResult"].startswith(added)


def test_the_doc_lint_root_is_the_adapter_s_and_not_another_harness_s(
    project: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (project / "README.md").write_text(DATED_README)
    claude_code_project = tmp_path / "another"
    claude_code_project.mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(claude_code_project))
    hook_input = written(project, "write_file", str(project / "README.md"))
    assert f"\n{README_FINDING}" in answer(hook_input)["overwriteResult"]


def test_a_write_with_nothing_to_report_leaves_the_tool_result_alone(
    project: Path, tmp_path: Path
) -> None:
    clean = written(project, "write_file", "README.md")
    (project / "README.md").write_text(DATED_README)
    (tmp_path / "README.md").write_text(DATED_README)
    failed = written(project, "write_file", "README.md") | {"error": "permission denied"}
    read = tool_event(project, "PostToolUse", "read_file", Path="README.md")
    elsewhere = written(project, "write_file", str(tmp_path / "README.md"))
    no_script = written(tmp_path, "write_file", "README.md")
    for untouched in (failed, read, elsewhere, no_script):
        assert answer(untouched) == {}
    git(project, "checkout", "README.md")
    assert answer(clean) == {}


def turn_end(directory: Path, **fields: Any) -> dict[str, Any]:
    return event(directory, "Stop", **NORMAL_TURN_END) | fields


def test_a_turn_that_ends_with_a_finding_in_its_changes_continues_once(project: Path) -> None:
    (project / "README.md").write_text(DATED_README)
    decision = answer(turn_end(project))
    label, finding = decision.pop("reason").split("\n", 1)
    assert decision == {"decision": "continue"}
    assert label.startswith(TURN_END_FINDINGS)
    assert finding.startswith(README_FINDING)
    assert answer(turn_end(project, continuationActive=True, executionNum=1)) == STOP_ALLOWED


def test_a_turn_with_nothing_to_report_is_allowed_to_end(project: Path, tmp_path: Path) -> None:
    assert answer(turn_end(project)) == STOP_ALLOWED
    (project / "README.md").write_text(DATED_README)
    (tmp_path / "README.md").write_text(DATED_README)
    canceled = turn_end(project, terminationReason="USER_CANCELED")
    background_running = turn_end(project, fullyIdle=False)
    subagent = turn_end(project, conversationId="a-subagent-s-conversation")
    for ending in (
        canceled,
        background_running,
        subagent,
        turn_end(tmp_path),
        turn_end(tmp_path / "removed"),
    ):
        assert answer(ending) == STOP_ALLOWED


def test_a_doc_lint_that_breaks_lets_the_write_and_the_turn_end_through(project: Path) -> None:
    (project / "scripts/doc-lint.py").write_text(CRASHING_DOC_LINT)
    assert answer(written(project, "write_file", "README.md")) == {}
    assert answer(turn_end(project)) == STOP_ALLOWED


def test_a_hanging_doc_lint_and_its_children_stop_inside_the_timeout(project: Path) -> None:
    (project / "scripts/doc-lint.py").write_text(HANGING_DOC_LINT)
    started = time.monotonic()
    assert answer(turn_end(project)) == STOP_ALLOWED
    assert time.monotonic() - started < HOOK_TIMEOUT_SECONDS + REAPING_SECONDS
    helper_pid = int((project / "scripts/helper.pid").read_text())
    reaped_by = time.monotonic() + REAPING_SECONDS
    while is_running(helper_pid) and time.monotonic() < reaped_by:
        time.sleep(0.05)
    assert not is_running(helper_pid)


@pytest.mark.parametrize(
    ("stdin_text", "expected"),
    [
        ("not JSON", {}),
        ("[]", {}),
        (json.dumps({"hookEventName": "PostInvocation", "invocationNum": 0}), {}),
        (json.dumps({"hookEventName": "PreToolUse", "toolCall": "run_command"}), {}),
        (json.dumps({"hookEventName": "Stop", "cwd": {}, **NORMAL_TURN_END}), STOP_ALLOWED),
        (json.dumps({"hookEventName": "Stop", "cwd": [1], **NORMAL_TURN_END}), STOP_ALLOWED),
    ],
    ids=[
        "not JSON",
        "not an object",
        "another event",
        "malformed tool call",
        "stop with no directory",
        "malformed stop",
    ],
)
def test_an_input_the_adapter_cannot_answer_gets_the_event_s_empty_answer(
    stdin_text, expected
) -> None:
    result = run_in_session(ADAPTER, stdin_text, None, None)
    assert (result.returncode, json.loads(result.stdout)) == (0, expected)
