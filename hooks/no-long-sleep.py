#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Refuse a foreground sleep long enough to hold a session's turn open."""

import argparse
import json
import re
import sys

MAX_SLEEP_SECONDS = 60
SLEEP_COMMAND = re.compile(r"(?:^|[;&|\n(]|\bdo\b)\s*sleep\s+(\d+)([smh]?)")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1(.*?)^\s*\2\s*$", re.DOTALL | re.MULTILINE)
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.DOTALL)
SECONDS_PER_UNIT = {"": 1, "s": 1, "m": 60, "h": 3600}


def long_sleep(command: str) -> bool:
    # Text a command only writes or searches for is no command
    command = QUOTED.sub("", HEREDOC.sub("", command))
    sleeps = SLEEP_COMMAND.findall(command)
    return any(int(count) * SECONDS_PER_UNIT[unit] > MAX_SLEEP_SECONDS for count, unit in sleeps)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check a foreground command on stdin")
    if parser.parse_args().check:
        if long_sleep(sys.stdin.read()):
            sys.exit("Foreground sleep over 60 s: use a background wait or a shorter poll.")
        return

    payload = json.load(sys.stdin)
    tool_input = payload.get("tool_input") or {}
    if payload.get("agent_id") or tool_input.get("run_in_background"):
        return
    if not long_sleep(tool_input.get("command", "")):
        return
    reason = (
        "A foreground sleep over 60 s holds this turn open, so no message from another session "
        "arrives. Run the wait with run_in_background and end the turn, its end starts a new one."
    )
    decision = {"permissionDecision": "deny", "permissionDecisionReason": reason}
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", **decision}}))


if __name__ == "__main__":
    main()
