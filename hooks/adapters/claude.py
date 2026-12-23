#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Tell a Claude Code session what `session_note.py` prints, as context added to the event.

When those lines tell it to ask about a hand-off, the owner sees the context size on screen too.
"""

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Resolved first, so the adapter finds the script when it is reached through a link
SESSION_NOTE = Path(__file__).resolve().parent.parent / "session_note.py"
PROMPT_EVENT = "UserPromptSubmit"
SESSION_START_EVENT = "SessionStart"
NOTED_SESSION_STARTS = frozenset({"resume", "compact"})
TAIL_BYTES = 4 * 1024 * 1024

# What only the script's question about a hand-off says, whatever the session's role
HANDOFF_QUESTION = "question tool whether to hand off"


@dataclass(frozen=True)
class ContextUse:
    """What the transcript says of the main thread's latest model call."""

    tokens: int
    model: str


def is_noted(hook_input: dict[str, Any]) -> bool:
    """Return whether the event is a prompt, or a session start that follows no prompt."""
    event_name = hook_input.get("hook_event_name")
    if event_name == PROMPT_EVENT:
        return True
    return event_name == SESSION_START_EVENT and hook_input.get("source") in NOTED_SESSION_STARTS


def latest_context_use(transcript_path: str) -> ContextUse | None:
    """Return the latest main-thread model call since the last compaction, or None without one."""
    with open(transcript_path, "rb") as transcript:
        transcript.seek(0, os.SEEK_END)
        transcript.seek(max(0, transcript.tell() - TAIL_BYTES))
        rows = transcript.read().splitlines()
    for row in reversed(rows):
        try:
            record = json.loads(row)
        except ValueError:
            continue
        if record.get("subtype") == "compact_boundary":
            return None
        if record.get("type") != "assistant" or record.get("isSidechain"):
            continue
        message = record.get("message") or {}
        usage = message.get("usage") or {}
        tokens = (
            usage.get("input_tokens", 0)
            + usage.get("cache_read_input_tokens", 0)
            + usage.get("cache_creation_input_tokens", 0)
        )

        # Claude Code writes its own error messages as assistant rows with zero usage
        if tokens:
            return ContextUse(tokens=tokens, model=message["model"])
    return None


def is_added_by_hook(transcript_path: str, text: str) -> bool:
    """Return whether an earlier event of the session added a line that holds the text."""
    needle = text.encode()
    with open(transcript_path, "rb") as transcript:
        return any(needle in row and b'"hook_additional_context"' in row for row in transcript)


def context_fields(hook_input: dict[str, Any]) -> dict[str, Any]:
    """Return the part of the script's input that comes from the transcript, empty if unknown."""
    transcript_path = hook_input.get("transcript_path")

    # SessionStart fires before any prompt after compaction or resume, so only role lines go
    # there and the prompt hook sends the context reminder and on-screen notice once.
    if not transcript_path or hook_input.get("hook_event_name") == SESSION_START_EVENT:
        return {}
    context_use = latest_context_use(transcript_path)
    if context_use is None:
        return {}
    window_notice = f"No context window is recorded for {context_use.model};"
    return {
        "context_tokens": context_use.tokens,
        "model": context_use.model,
        "window_notice_given": is_added_by_hook(transcript_path, window_notice),
        "handoff_question_sent": is_added_by_hook(transcript_path, HANDOFF_QUESTION),
    }


def main() -> None:
    hook_input = json.load(sys.stdin)
    if not is_noted(hook_input):
        return
    note_input = {
        "terminal_handle": os.environ.get("ORCA_TERMINAL_HANDLE") or None,
        "context_tokens": None,
        "context_window": None,
        "model": None,
        "window_notice_given": None,
        "handoff_question_sent": None,
        "cwd": hook_input.get("cwd"),
    }

    # The role line does not depend on the context size, so a failure here costs the reminder alone
    try:
        note_input |= context_fields(hook_input)
    except Exception as exc:
        print(f"adapters/claude: context: {type(exc).__name__}: {exc}", file=sys.stderr)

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
        return
    added_context = {"hookEventName": hook_input["hook_event_name"], "additionalContext": lines}
    output: dict[str, Any] = {"hookSpecificOutput": added_context}
    if HANDOFF_QUESTION in lines:
        kilotokens = note_input["context_tokens"] // 1000
        output["systemMessage"] = (
            f"context {kilotokens}k: past your hand-off line, the session will ask whether to "
            "hand off"
        )
    print(json.dumps(output))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # A line that cannot be built must never block a prompt
        print(f"adapters/claude: {type(exc).__name__}: {exc}", file=sys.stderr)
