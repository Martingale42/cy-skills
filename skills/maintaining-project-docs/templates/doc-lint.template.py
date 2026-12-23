#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""doc-lint: keep agent-written docs and comments in shape.

Checks are mechanical and the limits are measured, not guessed. Each limit
names the commit it was measured on so it can be re-derived.

Exit codes: 0 clean, 2 violations (reasons on stderr, one per line, in the
form `path:line: rule: what to do`). Exit 2 is the Claude Code hook contract:
PostToolUse feeds stderr back to the model, Stop refuses to end the turn.

Usage:
  doc-lint.py FILE...              lint the given files
  doc-lint.py --diff               lint files changed vs HEAD (staged + unstaged)
  doc-lint.py --base REF           lint files changed vs REF (working tree included)
  doc-lint.py --all                lint every tracked file that has a rule
  doc-lint.py --rev REV [--all]    lint a git revision without checking it out
  doc-lint.py --from-hook          read Claude Code hook JSON on stdin, lint tool_input.file_path

The change-scoped modes (--diff, --base, --from-hook) report only findings the
change introduced, matched against the base version by rule and offending line.
A tree carrying old debt can therefore be gated on "adds none" while the debt
is cleared separately; --all and explicit files report everything.
"""
from __future__ import annotations

import collections
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# ---------------------------------------------------------------- limits
# STARTING VALUES, measured on another project (2026-09-07). Before the first
# release, run scripts/doc-lint-measure.py on this repo's last healthy revision and
# replace each number and its provenance comment. A limit with no provenance is a guess.
README_PROSE_LINES = 120      # early README, two crates documented: 94 prose lines; x1.2, code fences excluded
ROADMAP_UPDATED_LINES = 2     # first release: one wrapped sentence, 2 physical lines
CHANGELOG_ENTRY_CHARS = 200   # first-release entries: 60-120 chars each; one sentence plus a pointer
ROADMAP_ITEM_STATUS_LINES = 4 # a status is one sentence; allow a wrapped sentence plus a pointer
COMMENT_BLOCK_LINES = 15      # four source crates, blocks without process refs: p95 = 14
MODULE_DOC_BLOCK_LINES = 40   # module headers (//!): 18-56 lines; a crate overview is the one place a long doc belongs
MATH_DOC_BLOCK_LINES = 40     # same set, blocks carrying Definition/Formula/Domain/Returns: max 36

STACK_MARKERS = re.compile(r"補註|addendum|Addendum|〔|follow-up note|carryover")
# A commit hash is seven hex digits with at least one letter among them: a
# pure digit run (`0.9999995`, `1000000`) is a number.
COMMIT_HASH = r"\b(?=[0-9]*[a-f])[0-9a-f]{7}\b(?![0-9a-f])"
PROCESS_REF = re.compile(
    r"\bTasks?[- ]?\d+\b|pre-Task-\d|\bround-\d\b|\bround \d\b|\bOB-\d+\b|spec §|\bM[1-5]\b|\bD[1-9]\b"
    r"|" + COMMIT_HASH + r"|deviation \d|偏差 \d|carryover|quality[- ]review|spec[- ]review"
)
# A ticket in a TODO/FIXME is the one process reference a comment may carry,
# and only as the comment's opening word: `// TODO(OB-12): ...`.
TODO_COMMENT = re.compile(r"//[/!]?\s*(?:TODO|FIXME)\(")
MATH_DOC_LABELS = ("Definition:", "Formula:", "Domain:", "Returns:")


def is_math_doc(text: str) -> bool:
    """A math docstring carries all four labels; a block with only a
    `Returns:` line is an ordinary doc comment and gets no exemption."""
    return all(label in text for label in MATH_DOC_LABELS)


HISTORY_SENTENCE = re.compile(r"\b20\d\d-\d\d-\d\d\b|previously|used to|no longer|起改為|先前|自 v0\.")


@dataclass
class Finding:
    path: str
    line: int
    rule: str
    advice: str
    anchor: str = ""  # text of the offending line, so a finding can be matched across versions

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule}: {self.advice}"

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.path, self.rule, self.anchor)


def anchored(findings: list[Finding], text: str) -> list[Finding]:
    lines = text.splitlines()
    for f in findings:
        f.anchor = lines[f.line - 1].strip()[:120] if 0 < f.line <= len(lines) else ""
    return findings


# ---------------------------------------------------------------- readers
def read(path: str, rev: str | None) -> str | None:
    if rev:
        r = subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, text=True)
        return r.stdout if r.returncode == 0 else None
    p = Path(path)
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else None


# ---------------------------------------------------------------- rules
def lint_roadmap(path: str, text: str) -> list[Finding]:
    out: list[Finding] = []
    lines = text.splitlines()
    for i, l in enumerate(lines):
        if l.startswith("**Updated**"):
            n = 0
            for m in lines[i:]:
                if m.startswith("**Purpose**") or not m.strip():
                    break
                n += 1
            if n > ROADMAP_UPDATED_LINES:
                out.append(Finding(path, i + 1, "roadmap-updated-length",
                                   f"{n} lines, limit {ROADMAP_UPDATED_LINES}. Updated is one sentence about the current "
                                   "state; history lives in CHANGELOG and git."))
        if re.match(r"\s*\*\*狀態|\s*\*\*Status", l):
            n = 0
            for m in lines[i:]:
                if not m.strip() or re.match(r"^\d+\.\s|^#", m):
                    break
                n += 1
            if n > ROADMAP_ITEM_STATUS_LINES:
                out.append(Finding(path, i + 1, "roadmap-status-length",
                                   f"{n} lines, limit {ROADMAP_ITEM_STATUS_LINES}. Rewrite the status; do not append rounds."))
        if STACK_MARKERS.search(l):
            out.append(Finding(path, i + 1, "roadmap-addendum", "rewrite the section instead of annotating it."))
    return out


def lint_changelog(path: str, text: str) -> list[Finding]:
    out: list[Finding] = []
    lines = text.splitlines()
    start: int | None = None
    buf = ""

    def close() -> None:
        if start is not None and len(buf) > CHANGELOG_ENTRY_CHARS:
            out.append(Finding(path, start + 1, "changelog-entry-length",
                               f"{len(buf)} chars, limit {CHANGELOG_ENTRY_CHARS}. One user-visible change, one sentence: "
                               "what changed and where. The why belongs in the commit message."))

    for i, l in enumerate(lines):
        if re.match(r"^\s*- ", l):
            close()
            start, buf = i, l.strip()
        elif start is not None and l.strip() and not l.startswith("#"):
            buf += " " + l.strip()
        else:
            close()
            start, buf = None, ""
    close()
    return out


def lint_readme(path: str, text: str) -> list[Finding]:
    out: list[Finding] = []
    fence = False
    prose = 0
    for i, l in enumerate(text.splitlines()):
        if l.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            continue
        prose += 1
        if HISTORY_SENTENCE.search(l):
            out.append(Finding(path, i + 1, "readme-history",
                               "README says how to run and configure, not when something changed. Drop the date or move the note to CHANGELOG."))
    if prose > README_PROSE_LINES:
        out.append(Finding(path, 1, "readme-length",
                           f"{prose} prose lines, limit {README_PROSE_LINES}. Keep quick start, configuration and layout; "
                           "move operational narrative to docs/guides/."))
    return out


def lint_design_doc(path: str, text: str) -> list[Finding]:
    out: list[Finding] = []
    for i, l in enumerate(text.splitlines()):
        if re.match(r"^#+\s*(實作回寫|Implementation write-back|補註|Addendum)", l):
            out.append(Finding(path, i + 1, "design-writeback",
                               "design docs are write-once. Distill what shipped into docs/concepts/ instead of writing back here."))
    return out


def lint_rust(path: str, text: str) -> list[Finding]:
    out: list[Finding] = []
    lines = text.splitlines()
    block: list[tuple[int, str]] = []
    refs: list[Finding] = []  # process-ref findings of the open block, dropped if it is a math docstring

    def close() -> None:
        if not block:
            return
        joined = "\n".join(t for _, t in block)
        if is_math_doc(joined):
            limit = MATH_DOC_BLOCK_LINES  # symbols like M2 or M4 are statistics there, not milestones
        else:
            out.extend(refs)
            limit = MODULE_DOC_BLOCK_LINES if block[0][1].startswith("//!") else COMMENT_BLOCK_LINES
        if len(block) > limit:
            out.append(Finding(path, block[0][0] + 1, "comment-block-length",
                               f"{len(block)} consecutive comment lines, limit {limit}. Say why the code is so in a few "
                               "lines; the rest belongs in a docs/concepts/ page or nowhere."))

    for i, l in enumerate(lines):
        s = l.strip()
        if s.startswith("//"):
            block.append((i, s))
            if PROCESS_REF.search(s) and not TODO_COMMENT.match(s):
                refs.append(Finding(path, i + 1, "comment-process-ref",
                                    "comments say why the code is so, not which task, round, ticket or commit produced it. "
                                    "That is the commit message's job."))
        else:
            close()
            block, refs = [], []
    close()
    return out


RULES = [
    (re.compile(r"(^|/)ROADMAP\.md$"), lint_roadmap),
    (re.compile(r"(^|/)CHANGELOG\.md$"), lint_changelog),
    (re.compile(r"(^|/)README\.md$"), lint_readme),
    (re.compile(r"docs/plans/.*-design\.md$"), lint_design_doc),
    (re.compile(r"\.rs$"), lint_rust),
]


def lint_path(path: str, rev: str | None) -> list[Finding]:
    for pat, fn in RULES:
        if pat.search(path):
            text = read(path, rev)
            return anchored(fn(path, text), text) if text is not None else []
    return []


def introduced(path: str, base: str) -> list[Finding]:
    """Findings present now but absent at `base`: the change may not add debt,
    and is not asked to clear what it did not create. Matched by rule and the
    offending line's text, so shifted line numbers do not count as new."""
    before = collections.Counter(f.key for f in lint_path(path, base))
    out: list[Finding] = []
    for f in lint_path(path, None):
        if before[f.key] > 0:
            before[f.key] -= 1
        else:
            out.append(f)
    return out


# ---------------------------------------------------------------- entry
def tracked(rev: str | None) -> list[str]:
    cmd = ["git", "ls-tree", "-r", "--name-only", rev] if rev else ["git", "ls-files"]
    return subprocess.run(cmd, capture_output=True, text=True).stdout.split()


def changed(base: str = "HEAD") -> list[str]:
    a = subprocess.run(["git", "diff", "--name-only", base], capture_output=True, text=True).stdout.split()
    b = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True).stdout.split()
    return sorted(set(a) | set(b))


def main(argv: list[str]) -> int:
    rev = None
    if "--rev" in argv:
        i = argv.index("--rev")
        rev = argv[i + 1]
        del argv[i:i + 2]
    base: str | None = None  # set => report only findings the change introduced

    # Claude Code sends this input itself, and three cy-skills adapters build the same shape
    # for their harnesses: hooks/adapters/antigravity.py, omp.ts and opencode.js, so what is
    # read here changes together with all three.
    if "--from-hook" in argv:
        payload = json.load(sys.stdin)
        fp = (payload.get("tool_input") or {}).get("file_path")
        root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
        root = os.path.realpath(root)
        if fp and os.path.isabs(fp):
            real = os.path.realpath(fp)
            if not real.startswith(root + os.sep):
                return 0  # another repo's file: not this project's shapes to enforce
            fp = os.path.relpath(real, root)
        os.chdir(root)
        files = [fp] if fp else []
        base = "HEAD"
    elif "--base" in argv:
        i = argv.index("--base")
        base = argv[i + 1]
        files = changed(base)
    elif "--diff" in argv:
        base = "HEAD"
        files = changed()
    elif "--all" in argv:
        files = tracked(rev)
    else:
        files = [a for a in argv[1:] if not a.startswith("--")]
    findings: list[Finding] = []
    for f in files:
        findings.extend(introduced(f, base) if base and not rev else lint_path(f, rev))
    if "--summary" in argv:
        c = collections.Counter(x.rule for x in findings)
        for rule, n in sorted(c.items(), key=lambda kv: -kv[1]):
            print(f"{n:6d}  {rule}")
        print(f"{len(findings):6d}  total in {len(files)} files")
        return 2 if findings else 0
    for x in findings:
        print(x, file=sys.stderr)
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
