#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Remind Claude to hand off when the main session's context grows past the owner's thresholds."""

import json
import os
import sys

NEW_TASK_THRESHOLD = 500_000
HANDOFF_THRESHOLD = 800_000
TAIL_BYTES = 4 * 1024 * 1024


def last_context_tokens(transcript_path: str) -> int | None:
    """Return the prompt size of the latest main-thread assistant turn, or None if absent."""
    with open(transcript_path, "rb") as transcript:
        transcript.seek(0, os.SEEK_END)
        size = transcript.tell()
        transcript.seek(max(0, size - TAIL_BYTES))
        lines = transcript.read().splitlines()
    for raw in reversed(lines):
        try:
            record = json.loads(raw)
        except ValueError:
            continue
        if record.get("type") != "assistant" or record.get("isSidechain"):
            continue
        usage = (record.get("message") or {}).get("usage")
        if usage:
            return (
                usage.get("input_tokens", 0)
                + usage.get("cache_read_input_tokens", 0)
                + usage.get("cache_creation_input_tokens", 0)
            )
    return None


def main() -> None:
    payload = json.load(sys.stdin)
    tokens = last_context_tokens(payload["transcript_path"])
    if tokens is None or tokens < NEW_TASK_THRESHOLD:
        return
    kilotokens = tokens // 1000
    if tokens >= HANDOFF_THRESHOLD:
        context = (
            f"Context is {kilotokens}k tokens, past the owner's 800k hand-off line. Finish or "
            "checkpoint the current step, then propose a handoff before taking on more work."
        )
        output = {"systemMessage": f"context {kilotokens}k ≥ 800k: finish up, then change session"}
    else:
        context = (
            f"Context is {kilotokens}k tokens. If the previous main task is finished and this "
            "prompt starts a new main task, propose a handoff before starting it."
        )
        output = {}
    output["hookSpecificOutput"] = {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": context,
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # A reminder must never block a prompt.
        print(f"context-watch: {exc}", file=sys.stderr)
