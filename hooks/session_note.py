#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Print the lines a session is told before a message, one per line, for any harness.

Read one JSON object on stdin, each key null when the harness does not know it:

- `terminal_handle`: the session's Orca terminal
- `context_tokens`: the tokens in context at the latest model call
- `context_window`: the window the harness measured, null to take the one `context-windows.toml` has
- `model`: the model id, only a model that table records gets a line about its context
- `window_notice_given`: whether the session was told that its model has no recorded window
- `handoff_question_sent`: whether the session was told to ask the owner about a hand-off
- `cwd`: the session's working directory

The harness's adapter builds that object and wraps the lines in its own output, so a failure here
prints no line and exits 0.
"""

import json
import os
import re
import signal
import subprocess
import sys
import time
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WORKER_HANDLE_PREFIX = "structworker_"
LOOKUP_BUDGET_SECONDS = 5.0
WORKER_ROWS_PER_PAGE = 100
ORCA_ID = re.compile(r"[\w-]+")
CONTEXT_WINDOWS = Path(__file__).resolve().with_name("context-windows.toml")
NEW_TASK_PERCENT = 50
HANDOFF_PERCENT = 80


@dataclass(frozen=True)
class Role:
    """What a session is to Orca: the Run it coordinates and the Dispatch it works, if any."""

    run_id: str | None
    dispatch_id: str | None
    is_worker: bool = False


@dataclass(frozen=True)
class OrcaLookups:
    """Where and until when the `orca orchestration` lookups of one call run."""

    cli_command: str
    directory: str | None
    deadline: float

    def result(self, *arguments: str) -> dict[str, Any]:
        """Return the result of one lookup, raising when it fails or outlives the deadline."""
        process = subprocess.Popen(
            [self.cli_command, "orchestration", *arguments, "--json"],
            cwd=self.directory,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            start_new_session=True,
        )

        # A child of the command can outlive it, so past the deadline its whole group is stopped
        try:
            output, _ = process.communicate(timeout=max(0.0, self.deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            raise
        reply = json.loads(output)
        if process.returncode != 0 or reply.get("ok") is not True:
            raise RuntimeError(f"orca orchestration {arguments[0]} failed")
        return reply["result"]


def orca_id(value: object) -> str | None:
    """Return an Orca id as it came, or None for null, raising on anything that is not an id."""
    if value is None:
        return None
    if not isinstance(value, str) or not ORCA_ID.fullmatch(value):
        raise ValueError("an Orca lookup returned something that is not an id")
    return value


def worker_dispatch_id(terminal_handle: str, lookups: OrcaLookups) -> str | None:
    """Return the Dispatch of the newest worker row whose terminal is the handle, if any."""
    cursor: str | None = None
    while True:
        page_arguments = ["--cursor", cursor] if cursor else []
        page = lookups.result("worker-list", "--limit", str(WORKER_ROWS_PER_PAGE), *page_arguments)
        for worker in page["workers"]:
            if worker.get("terminal") == terminal_handle:
                return orca_id(worker["dispatchId"])
        cursor = page.get("nextCursor")
        if not cursor:
            return None


def find_role(terminal_handle: str | None, lookups: OrcaLookups) -> Role:
    """Return the session's role, each half read from Orca's own record of it."""
    run_id = orca_id(lookups.result("run-current").get("runId"))
    is_worker = isinstance(terminal_handle, str) and terminal_handle.startswith(
        WORKER_HANDLE_PREFIX
    )
    dispatch_id = worker_dispatch_id(terminal_handle, lookups) if is_worker else None
    return Role(run_id=run_id, dispatch_id=dispatch_id, is_worker=is_worker)


def role_lines(role: Role) -> list[str]:
    """Return one pointer line per role the session holds."""
    lines: list[str] = []
    if role.run_id:
        lines.append(f"You coordinate Run {role.run_id}. Its state: orca orchestration task-list.")
    if role.dispatch_id:
        lines.append(
            f"You are the worker of Dispatch {role.dispatch_id}. "
            f"Your brief: orca orchestration brief --dispatch {role.dispatch_id}."
        )
    return lines


def recorded_window(model: str) -> int | None:
    """Return the window of the longest prefix in the table that the model id starts with."""
    windows = tomllib.loads(CONTEXT_WINDOWS.read_text())

    # A router's id names the model's maker first, as in `anthropic/claude-opus-5`
    bare_model = model.rsplit("/", maxsplit=1)[-1]
    prefixes = [prefix for prefix in windows if bare_model.startswith(prefix)]
    return windows[max(prefixes, key=len)]["window"] if prefixes else None


def handoff_request(role: Role) -> str:
    """Return what a session past the hand-off line is asked to do, by its role."""
    if role.is_worker:
        return "You are a worker: finish the step in hand, commit, and report what remains."

    # The adapters find this question in the session's record by "question tool whether to hand off"
    question = (
        "Before taking on more work, ask the owner with your harness's question tool whether to "
        "hand off now. The answers are yes, no, or the owner's own, naming another model and "
        "effort."
    )
    if role.run_id:
        return f"{question} If you hand off, name Run {role.run_id} in the kickoff."
    return question


def context_lines(note_input: dict[str, Any], role: Role) -> list[str]:
    """Return the reminder the context size calls for, or the notice that its window is unknown."""
    model = note_input.get("model")
    if not model:
        return []
    measured_window = note_input.get("context_window")
    table_window = recorded_window(model)

    # A harness that measures the window itself is left to compact a model the table lacks
    if table_window is None:
        if measured_window or note_input.get("window_notice_given"):
            return []
        return [f"No context window is recorded for {model}; add it to hooks/context-windows.toml."]
    window = measured_window or table_window
    tokens = note_input.get("context_tokens")
    if tokens is None:
        return []

    size = f"Context is {tokens // 1000}k tokens"
    is_past_handoff_line = tokens * 100 >= HANDOFF_PERCENT * window

    # An owner who was asked has decided, so from then on only a new main task calls for a proposal
    if is_past_handoff_line and (role.is_worker or not note_input.get("handoff_question_sent")):
        hand_off_line = f"the owner's hand-off line at {HANDOFF_PERCENT}% of {window // 1000}k"
        return [f"{size}, past {hand_off_line}. {handoff_request(role)}"]
    if tokens * 100 >= NEW_TASK_PERCENT * window:
        new_task_request = (
            "If the previous main task is finished and this prompt starts a new main task, "
            "propose a handoff before starting it."
        )
        return [f"{size}, past {NEW_TASK_PERCENT}% of {window // 1000}k. {new_task_request}"]
    return []


def session_role(note_input: dict[str, Any]) -> Role:
    """Return the session's role, which a session outside Orca does not have."""
    cli_command = os.environ.get("ORCA_CLI_COMMAND")
    if not cli_command:
        return Role(run_id=None, dispatch_id=None)
    directory = note_input.get("cwd")
    lookups = OrcaLookups(
        cli_command=cli_command,
        directory=directory if directory and os.path.isdir(directory) else None,
        deadline=time.monotonic() + LOOKUP_BUDGET_SECONDS,
    )
    return find_role(note_input.get("terminal_handle"), lookups)


def main() -> None:
    note_input = json.load(sys.stdin)
    role = session_role(note_input)
    lines = role_lines(role)

    # The role line does not depend on the context size, so a failure here costs the reminder alone
    try:
        lines += context_lines(note_input, role)
    except Exception as exc:
        print(f"session_note: context: {type(exc).__name__}: {exc}", file=sys.stderr)
    if lines:
        print("\n".join(lines))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # A line that cannot be built must never block a prompt
        print(f"session_note: {type(exc).__name__}: {exc}", file=sys.stderr)
