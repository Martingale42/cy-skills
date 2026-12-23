#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Answer Antigravity's hook events from the neutral scripts, in Antigravity's output shapes.

One named group in Antigravity's `hooks.json` runs this script on four events:

- `PreInvocation`: before the first model call of a message, inject what `session_note.py` prints
- `PreToolUse` on `run_command`: deny what `no-long-sleep.py --neutral` refuses
- `PostToolUse` on `write_file` and `edit_file`: add the findings of the project's own
  `scripts/doc-lint.py --from-hook` to the tool result
- `Stop`: continue the turn once with the findings of `scripts/doc-lint.py --diff`

Antigravity parses stdout strictly and lets the call through on anything else, so every path
prints the event's own empty answer, and a failure prints it too and exits 0.
"""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

# Resolved first, so the adapter finds the scripts when it is reached through a link
HOOKS = Path(__file__).resolve().parent.parent
SESSION_NOTE = HOOKS / "session_note.py"
NO_LONG_SLEEP = HOOKS / "no-long-sleep.py"
SHELL_TOOL = "run_command"
FILE_WRITING_TOOLS = frozenset({"write_file", "edit_file"})
NORMAL_TURN_END = "NO_TOOL_CALL"
TAIL_BYTES = 4 * 1024 * 1024

# What only the script's question about a hand-off says, whatever the session's role
HANDOFF_QUESTION = "question tool whether to hand off"
PRE_INVOCATION_MARKER = "injected by a PreInvocation hook:"

# The shell tool sends every command to the background after `WaitMsBeforeAsync`, and its schema
# tells the model to pass this minimum for a command that is meant to run there.
BACKGROUND_WAIT_MS = 500
BACKGROUND_OPTION = f"In Antigravity that option is WaitMsBeforeAsync at {BACKGROUND_WAIT_MS}."

DOC_LINT = Path("scripts/doc-lint.py")
DOC_LINT_FINDINGS_EXIT = 2

# A project's script is not ours to trust with the whole of the registration's timeout
DOC_LINT_BUDGET_SECONDS = 10.0
WRITE_FINDINGS = "scripts/doc-lint.py found, in what this write added:"
TURN_END_FINDINGS = (
    "scripts/doc-lint.py found, in the files changed since the last commit. "
    "Fix these before ending the turn:"
)
NO_ANSWER: dict[str, Any] = {}
STOP_ALLOWED = {"decision": ""}


def is_main_conversation(hook_input: dict[str, Any]) -> bool:
    """Return whether the event belongs to the session itself and not to one of its subagents."""
    root_conversation = hook_input.get("rootConversationId")
    return not root_conversation or root_conversation == hook_input.get("conversationId")


def latest_context_tokens(transcript_path: str) -> int | None:
    """Return the tokens the latest model call read, or None when no call is recorded."""
    with open(transcript_path, "rb") as transcript:
        transcript.seek(0, os.SEEK_END)
        transcript.seek(max(0, transcript.tell() - TAIL_BYTES))
        rows = transcript.read().splitlines()
    for row in reversed(rows):
        try:
            record = json.loads(row)
        except ValueError:
            continue
        tokens = record.get("input_tokens", 0) + record.get("cache_read_tokens", 0)
        if tokens:
            return tokens
    return None


def is_injected_by_hook(transcript_path: str, text: str) -> bool:
    """Return whether an earlier PreInvocation hook added a line that holds the text."""
    needle = text.encode()
    with open(transcript_path, "rb") as transcript:
        matching_rows = [row for row in transcript if needle in row]

    # Antigravity writes PreInvocation hook injections as SYSTEM_SDK system messages,
    # whereas subagent and peer mail arrive as SYSTEM system messages.
    for row in matching_rows:
        try:
            record = json.loads(row)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        content = record.get("content")
        if (
            record.get("type") == "SYSTEM_MESSAGE"
            and record.get("source") == "SYSTEM_SDK"
            and isinstance(content, str)
            and PRE_INVOCATION_MARKER in content
            and text in content
        ):
            return True
    return False


def context_fields(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return the part of the script's input that comes from the event and the transcript."""
    model = hook_input.get("modelName") or None
    fields: dict[str, Any] = {
        "model": model,
        "context_tokens": None,
        "window_notice_given": False,
        "handoff_question_sent": False,
    }
    transcript_path = os.path.expanduser(hook_input.get("transcriptPath") or "")

    # A session that has made no model call can have no transcript file yet
    if os.path.isfile(transcript_path):
        fields["context_tokens"] = latest_context_tokens(transcript_path)
        fields["handoff_question_sent"] = is_injected_by_hook(transcript_path, HANDOFF_QUESTION)
        if model:
            window_notice = f"No context window is recorded for {model};"
            fields["window_notice_given"] = is_injected_by_hook(transcript_path, window_notice)
    return fields


def answer_pre_invocation(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return the session's lines as a system message, for the first model call of a message."""
    if hook_input.get("invocationNum") != 0 or not is_main_conversation(hook_input):
        return NO_ANSWER
    note_input = {
        "terminal_handle": os.environ.get("ORCA_TERMINAL_HANDLE") or None,
        "context_tokens": None,
        "context_window": None,
        "model": None,
        "window_notice_given": None,
        "handoff_question_sent": None,
        "cwd": hook_input.get("cwd") or None,
    }

    # The role line does not depend on the context size, so a failure here costs the reminder alone
    try:
        note_input |= context_fields(hook_input)
    except Exception as exc:
        print(f"adapters/antigravity: context: {type(exc).__name__}: {exc}", file=sys.stderr)

    # The script bounds its own lookups and the registration bounds this call, so no timeout here
    note = subprocess.run(
        [sys.executable, str(SESSION_NOTE)],
        input=json.dumps(note_input),
        stdout=subprocess.PIPE,
        text=True,
        check=True,
    )
    lines = note.stdout.strip()
    if not lines:
        return NO_ANSWER
    return {"injectSteps": [{"systemMessage": {"systemMessage": lines}}]}


def is_sent_to_background(shell_arguments: dict[str, Any]) -> bool:
    """Return whether the model asked for the command to run in the background."""
    wait_ms = shell_arguments.get("WaitMsBeforeAsync")
    is_wait_minimal = (
        isinstance(wait_ms, (int, float))
        and not isinstance(wait_ms, bool)
        and wait_ms <= BACKGROUND_WAIT_MS
    )
    return is_wait_minimal or shell_arguments.get("IsDaemon") is True


def answer_pre_tool_use(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return a denial for a shell call that would hold the session's turn open."""
    tool_call = hook_input.get("toolCall") or {}

    # A subagent may miss the notice that would resume it, so only the main session is held
    if tool_call.get("name") != SHELL_TOOL or not is_main_conversation(hook_input):
        return NO_ANSWER
    shell_arguments = tool_call.get("args") or {}
    command = shell_arguments.get("CommandLine")
    if not isinstance(command, str):
        return NO_ANSWER
    sleep_input = {"command": command, "is_background": is_sent_to_background(shell_arguments)}
    refusal = subprocess.run(
        [sys.executable, str(NO_LONG_SLEEP), "--neutral"],
        input=json.dumps(sleep_input),
        stdout=subprocess.PIPE,
        text=True,
        check=True,
    ).stdout.strip()
    if not refusal:
        return NO_ANSWER
    return {"decision": "deny", "reason": f"{refusal} {BACKGROUND_OPTION}"}


def doc_linted_root(hook_input: dict[str, Any]) -> str | None:
    """Return the root of the working directory's repository when it has a doc-lint script."""
    directory = hook_input.get("cwd")
    if not directory or not os.path.isdir(directory):
        return None
    top_level = subprocess.run(
        ["git", "-C", directory, "rev-parse", "--show-toplevel"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        check=False,
    )
    root = top_level.stdout.strip()
    if top_level.returncode != 0 or not (Path(root) / DOC_LINT).is_file():
        return None
    return root


def doc_lint_findings(root: str, mode: str, mode_input: str = "") -> str:
    """Return what the project's doc-lint finds in that mode, empty when the change is clean."""

    # The script takes its root from this variable before its input, and the root here is ours
    environment = {
        name: value for name, value in os.environ.items() if name != "CLAUDE_PROJECT_DIR"
    }
    process = subprocess.Popen(
        ["uv", "run", "--quiet", "--script", str(DOC_LINT), mode],
        cwd=root,
        env=environment,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )

    # A child of the script can outlive it, so past the budget its whole group is stopped
    try:
        _, findings = process.communicate(input=mode_input, timeout=DOC_LINT_BUDGET_SECONDS)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.wait()
        raise
    if process.returncode == 0:
        return ""
    if process.returncode != DOC_LINT_FINDINGS_EXIT:
        raise RuntimeError(f"{DOC_LINT} {mode} exited {process.returncode}")
    return findings.strip()


def answer_post_tool_use(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return the tool result with the findings on the written file added, if it has any."""
    tool_call = hook_input.get("toolCall") or {}
    if tool_call.get("name") not in FILE_WRITING_TOOLS or hook_input.get("error"):
        return NO_ANSWER
    written_path = (tool_call.get("args") or {}).get("Path")
    root = doc_linted_root(hook_input)
    if not isinstance(written_path, str) or not root:
        return NO_ANSWER

    # The shape the script's hook mode reads, which is Claude Code's
    hook_mode_input = {
        "tool_input": {"file_path": os.path.join(hook_input["cwd"], written_path)},
        "cwd": root,
    }
    findings = doc_lint_findings(root, "--from-hook", json.dumps(hook_mode_input))
    if not findings:
        return NO_ANSWER
    result = hook_input.get("result") or ""
    return {"overwriteResult": f"{result}\n\n{WRITE_FINDINGS}\n{findings}".lstrip()}


def answer_stop(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return the decision to continue a turn that ends with findings in its changes, once."""
    is_first_normal_end = (
        hook_input.get("terminationReason") == NORMAL_TURN_END
        and not hook_input.get("continuationActive")
        and hook_input.get("fullyIdle") is not False
        and is_main_conversation(hook_input)
    )
    root = doc_linted_root(hook_input) if is_first_normal_end else None
    findings = doc_lint_findings(root, "--diff") if root else ""
    if not findings:
        return STOP_ALLOWED
    return {"decision": "continue", "reason": f"{TURN_END_FINDINGS}\n{findings}"}


ANSWERS = {
    "PreInvocation": answer_pre_invocation,
    "PreToolUse": answer_pre_tool_use,
    "PostToolUse": answer_post_tool_use,
    "Stop": answer_stop,
}


def main() -> None:
    event_name = None
    answer = NO_ANSWER
    try:
        hook_input = json.load(sys.stdin)
        event_name = hook_input.get("hookEventName")
        if event_name in ANSWERS:
            answer = ANSWERS[event_name](hook_input)
    except Exception as exc:  # A hook that fails must never block a prompt or a tool
        print(f"adapters/antigravity: {type(exc).__name__}: {exc}", file=sys.stderr)
    if not answer and event_name == "Stop":
        answer = STOP_ALLOWED
    print(json.dumps(answer))


if __name__ == "__main__":
    main()
