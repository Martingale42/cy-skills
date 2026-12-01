#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Measure the fixed context a session or subagent carries before its first word.

For every transcript on or after --since, take the first assistant call and its
prompt size (input + cache read + cache write tokens), together with how much
user text came before it. Grouped into main sessions and subagents by type,
the regression of prompt size on that text gives an intercept: the tokens paid
before any prompt arrives — system prompt, tool schemas, skill and agent
listings, instruction files, hook output. Re-run after pruning skills or
plugins to see what the edit saved.
"""

from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import json
import statistics
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    """Parse the command line."""
    p = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    p.add_argument("--since", default=(dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=30)).isoformat(),
                   help="first day to count, YYYY-MM-DD (default: 30 days ago)")
    p.add_argument("--project", default="",
                   help="only project directories whose name contains this text, e.g. myproject")
    p.add_argument("--root", type=Path, default=Path.home() / ".claude" / "projects",
                   help="Claude Code projects directory")
    p.add_argument("--min-n", type=int, default=5, help="smallest group to report")
    p.add_argument("--csv", type=Path, help="also write one row per transcript to this file")
    return p.parse_args()


def text_len(content: object) -> int:
    """Return the character count of a message's text and tool-result blocks."""
    if isinstance(content, str):
        return len(content)
    n = 0
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "text":
            n += len(block.get("text", ""))
        elif block.get("type") == "tool_result":
            n += len(json.dumps(block.get("content", ""), ensure_ascii=False))
    return n


def first_call(path: Path, since: str) -> dict | None:
    """Return the first assistant call's prompt size and the user text before it, or None."""
    user_chars = 0
    with path.open(errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("type") == "user":
                user_chars += text_len((rec.get("message") or {}).get("content"))
            elif rec.get("type") == "assistant":
                usage = (rec.get("message") or {}).get("usage")
                if not usage:
                    continue
                if (rec.get("timestamp") or "") < since:
                    return None
                return {
                    "path": str(path),
                    "ts": rec.get("timestamp"),
                    "model": rec["message"].get("model"),
                    "prompt_tokens": usage.get("input_tokens", 0)
                    + usage.get("cache_read_input_tokens", 0)
                    + usage.get("cache_creation_input_tokens", 0),
                    "user_chars_before": user_chars,
                }
    return None


def intercept(xs: list[float], ys: list[float]) -> tuple[float, float]:
    """
    Definition: Ordinary least-squares line of prompt tokens on preceding user characters.
    Formula:    b = cov(x, y) / var(x); a = mean(y) - b * mean(x); returns (a, b).
    Domain:     n >= 2 pairs; if every x is equal, var(x) = 0 and the line is
                undefined, so a = median(y), b = 0. Sensitive to a few huge pasted
                prompts; read it beside the median.
    Returns:    (a, b): a in tokens, the prompt size with no user text, i.e. the
                fixed overhead; b in tokens per character, roughly 0.25-0.35.
    """
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    var = sum((x - mx) ** 2 for x in xs)
    if var == 0:
        return statistics.median(ys), 0.0
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / var
    return my - b * mx, b


def main() -> None:
    """Scan the transcripts and print the overhead per group."""
    args = parse_args()
    rows: list[dict] = []
    for pdir in sorted(p for p in args.root.iterdir() if p.is_dir()):
        if args.project and args.project not in pdir.name:
            continue
        for f in pdir.glob("*.jsonl"):
            r = first_call(f, args.since)
            if r:
                rows.append({**r, "group": "main"})
        for f in pdir.glob("*/subagents/*.jsonl"):
            r = first_call(f, args.since)
            if not r:
                continue
            try:
                agent = json.loads(f.with_suffix(".meta.json").read_text()).get("agentType")
            except (OSError, json.JSONDecodeError):
                agent = None
            rows.append({**r, "group": f"sub:{agent or 'unknown'}"})

    groups: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        groups[r["group"]].append(r)
    print(f"{len(rows)} transcripts since {args.since}, project filter {args.project or '(none)'}\n")
    print(f"{'group':36s} {'n':>5} {'median':>9} {'intercept':>10} {'tok/char':>9}")
    for name, rs in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        if len(rs) < args.min_n:
            continue
        ys = [float(r["prompt_tokens"]) for r in rs]
        a, b = intercept([float(r["user_chars_before"]) for r in rs], ys)
        print(f"{name:36s} {len(rs):5d} {statistics.median(ys):9.0f} {a:10.0f} {b:9.3f}")

    if args.csv:
        with args.csv.open("w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["group", "path", "ts", "model", "prompt_tokens", "user_chars_before"])
            w.writeheader()
            w.writerows(rows)
        print(f"\nrows written to {args.csv}", file=sys.stderr)


if __name__ == "__main__":
    main()
