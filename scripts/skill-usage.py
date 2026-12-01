#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Count Skill tool calls, typed slash commands and subagent types in Claude Code transcripts.

Reads every transcript under the projects directory (main sessions and their
subagents), keeps records on or after --since, and prints three tables. A
skill that never shows up here is either unreachable or unneeded; compare two
runs a few weeks apart to see whether an edit changed how often it fires.
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
from pathlib import Path

CMD_RE = re.compile(r"<command-name>/?([^<]+)</command-name>")


def parse_args() -> argparse.Namespace:
    """Parse the command line."""
    p = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    p.add_argument("--since", default=(dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=30)).isoformat(),
                   help="first day to count, YYYY-MM-DD (default: 30 days ago)")
    p.add_argument("--project", default="",
                   help="only project directories whose name contains this text, e.g. myproject")
    p.add_argument("--root", type=Path, default=Path.home() / ".claude" / "projects",
                   help="Claude Code projects directory")
    p.add_argument("--top", type=int, default=40, help="rows per table")
    return p.parse_args()


def text_of(content: object) -> str:
    """Return the plain text of a message's content, string or block list."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def main() -> None:
    """Scan the transcripts and print the three tables."""
    args = parse_args()
    since = args.since
    skills: collections.Counter[tuple[str, str]] = collections.Counter()
    slash: collections.Counter[str] = collections.Counter()
    agents: collections.Counter[str] = collections.Counter()
    files = 0
    for f in args.root.glob("*/**/*.jsonl"):
        project = f.relative_to(args.root).parts[0]
        if args.project and args.project not in project:
            continue
        files += 1
        side_file = "subagents" in f.parts
        with f.open(errors="replace") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if (rec.get("timestamp") or "9999") < since:
                    continue
                side = side_file or bool(rec.get("isSidechain"))
                msg = rec.get("message") or {}
                if rec.get("type") == "assistant":
                    for block in msg.get("content") or []:
                        if not isinstance(block, dict) or block.get("type") != "tool_use":
                            continue
                        inp = block.get("input") or {}
                        if block.get("name") == "Skill":
                            skills[(inp.get("skill", "?"), "sub" if side else "main")] += 1
                        elif block.get("name") in ("Agent", "Task"):
                            agents[inp.get("subagent_type") or "general-purpose"] += 1
                elif rec.get("type") == "user" and not side and not rec.get("isMeta"):
                    for name in CMD_RE.findall(text_of(msg.get("content"))):
                        slash[name.strip()] += 1

    print(f"{files} transcripts, records since {since}, project filter {args.project or '(none)'}\n")
    names = sorted({n for n, _ in skills}, key=lambda n: -(skills[(n, "main")] + skills[(n, "sub")]))
    print(f"{'main':>6} {'sub':>5}  Skill tool call")
    for n in names[: args.top]:
        print(f"{skills[(n, 'main')]:6d} {skills[(n, 'sub')]:5d}  {n}")
    print(f"\n{'count':>6}  slash command typed")
    for n, c in slash.most_common(args.top):
        print(f"{c:6d}  {n}")
    print(f"\n{'count':>6}  subagent type dispatched")
    for n, c in agents.most_common(args.top):
        print(f"{c:6d}  {n}")


if __name__ == "__main__":
    main()
