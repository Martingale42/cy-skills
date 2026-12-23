#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Refuse a foreground sleep long enough to hold a session's turn open.

Without an argument, read Claude Code's hook input and print its decision.
With `--neutral`, read `{"command": <string>, "is_background": <bool>,
"background_option": <string>}` on stdin, only the first key required, and print
the reason as plain text, or nothing when the command may run. The last key names
what the harness's shell tool has for a background run. An adapter calls it for a
main session only.
"""

import argparse
import json
import re
import sys

MAX_SLEEP_SECONDS = 60
SLEEP_COMMAND = re.compile(r"(?:^|[;&|\n(]|\bdo\b)\s*sleep\s+(\d+)([smh]?)")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1(.*?)^\s*\2\s*$", re.DOTALL | re.MULTILINE)
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.DOTALL)
SECONDS_PER_UNIT = {"": 1, "s": 1, "m": 60, "h": 3600}
PROBLEM = (
    "A foreground sleep over 60 s holds this turn open, so no message from another session arrives."
)
CLAUDE_CODE_REMEDY = (
    "Run the wait with run_in_background and end the turn, its end starts a new one."
)

# The rule does not read a trailing `&`, so the remedy must not send the agent to it
NEUTRAL_REMEDY = (
    "End the turn instead. If the wait is needed, run it with {background_option}, not with `&`."
)
DEFAULT_BACKGROUND_OPTION = "the shell tool's own background option"


def holds_turn_open(command: str, *, is_background: bool) -> bool:
    """Return whether a shell command sleeps in the foreground past the limit."""
    if is_background:
        return False

    # Text a command only writes or searches for is no command
    executed_text = QUOTED.sub("", HEREDOC.sub("", command))
    sleeps = SLEEP_COMMAND.findall(executed_text)
    return any(int(count) * SECONDS_PER_UNIT[unit] > MAX_SLEEP_SECONDS for count, unit in sleeps)


def answer_neutral(payload: dict) -> None:
    """Print the refusal's reason for an adapter to put in its harness's own shape."""
    if holds_turn_open(payload["command"], is_background=payload.get("is_background", False)):
        background_option = payload.get("background_option") or DEFAULT_BACKGROUND_OPTION
        print(f"{PROBLEM} {NEUTRAL_REMEDY.format(background_option=background_option)}")


def answer_claude_code(payload: dict) -> None:
    """Print Claude Code's decision to deny the tool call."""

    # A subagent may miss the notice that would resume it, so only the main session is held
    if payload.get("agent_id"):
        return
    tool_input = payload.get("tool_input") or {}
    is_background = bool(tool_input.get("run_in_background"))
    if not holds_turn_open(tool_input.get("command", ""), is_background=is_background):
        return
    reason = f"{PROBLEM} {CLAUDE_CODE_REMEDY}"
    decision = {"permissionDecision": "deny", "permissionDecisionReason": reason}
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **decision}}))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--neutral", action="store_true")
    arguments = parser.parse_args()
    payload = json.load(sys.stdin)
    if arguments.neutral:
        answer_neutral(payload)
    else:
        answer_claude_code(payload)


if __name__ == "__main__":
    main()
