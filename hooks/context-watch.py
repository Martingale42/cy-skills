#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Suggest a handoff from a Claude transcript or a host-supplied prompt size."""

import argparse
import json
import os
import sys

DEFAULT_WINDOW = 1_000_000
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


def reminder(tokens: int, window: int) -> str | None:
    if tokens * 5 >= window * 4:
        return (
            f"Context is {tokens:,} tokens, past the 80% hand-off line. Finish or "
            "checkpoint the current step, then propose a handoff before taking on more work."
        )
    if tokens * 2 >= window:
        return (
            f"Context is {tokens:,} tokens. If the previous main task is finished and this "
            "prompt starts a new main task, propose a handoff before starting it."
        )
    return None


def main() -> None:
    payload = json.load(sys.stdin)
    tokens = last_context_tokens(payload["transcript_path"])
    if tokens is None or not (context := reminder(tokens, DEFAULT_WINDOW)):
        return
    output = {}
    if tokens >= 800_000:
        output["systemMessage"] = f"context {tokens // 1000}k ≥ 800k: finish up, then change session"
    output["hookSpecificOutput"] = {
        "hookEventName": "UserPromptSubmit",
        "additionalContext": context,
    }
    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:]:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--tokens", type=int, required=True)
        parser.add_argument("--window", type=int, required=True)
        args = parser.parse_args()
        if args.tokens < 0 or args.window <= 0:
            parser.error("expected nonnegative token count and positive window size")
        if message := reminder(args.tokens, args.window):
            print(message)
        sys.exit(0)
    try:
        main()
    except Exception as exc:  # A reminder must never block a prompt.
        print(f"context-watch: {exc}", file=sys.stderr)
