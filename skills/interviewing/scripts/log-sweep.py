#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""log-sweep: fold a run's logs into the class table acceptance needs.

Reads log lines (files, or stdin), keeps WARN/ERROR/panic/fail lines, strips
the parts that vary per occurrence (timestamps, uuids, hex ids, numbers), and
counts each remaining message shape. The output is the table the log-sweep
step of an acceptance fills in: one row per class, with an empty Disposition
column for "fixed" or "accepted: <why>".

Usage:
  log-sweep.py run.log [more.log ...]        # files
  docker logs some-container 2>&1 | log-sweep.py
  log-sweep.py --min 1 --top 60 run.log      # thresholds
Options:
  --min N     ignore classes seen fewer than N times (default 1)
  --top N     print at most N classes (default 80)
  --all       keep INFO lines too (default: WARN/ERROR/panic/fail only)
"""
from __future__ import annotations

import collections
import re
import sys

LEVEL = re.compile(r"\b(WARN|WARNING|ERROR|CRITICAL|FATAL|panic|fail(?:ed|ure)?)\b", re.I)
SCRUB = [
    (re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?Z?"), "<ts>"),
    (re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"), "<uuid>"),
    (re.compile(r"\b[0-9a-f]{12,}\b"), "<hex>"),
    (re.compile(r"\bO-\d{8}-\d{6}-[\d-]+"), "<order-id>"),
    (re.compile(r"-?\d+(?:\.\d+)?"), "<n>"),
    (re.compile(r"\s+"), " "),
]


def shape(line: str) -> str:
    for pat, rep in SCRUB:
        line = pat.sub(rep, line)
    return line.strip()[:160]


def main(argv: list[str]) -> int:
    min_n, top, keep_all = 1, 80, False
    files: list[str] = []
    it = iter(argv[1:])
    for a in it:
        if a == "--min":
            min_n = int(next(it))
        elif a == "--top":
            top = int(next(it))
        elif a == "--all":
            keep_all = True
        else:
            files.append(a)
    sources = [open(f, encoding="utf-8", errors="replace") for f in files] or [sys.stdin]
    counts: collections.Counter[str] = collections.Counter()
    total = 0
    for src in sources:
        for line in src:
            total += 1
            if keep_all or LEVEL.search(line):
                counts[shape(line)] += 1
    rows = [(n, s) for s, n in counts.items() if n >= min_n]
    rows.sort(key=lambda r: -r[0])
    print(f"| Count | Class | Disposition |\n|---:|---|---|")
    for n, s in rows[:top]:
        print(f"| {n} | `{s}` | |")
    print(f"\n{total} lines read, {sum(counts.values())} matched, {len(counts)} classes, {len(rows[:top])} shown.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
