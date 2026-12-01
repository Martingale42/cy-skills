# Harness audit: review debt, ceremony gates and skill use (2026-10-22)

Measured in one session on 2026-10-22 from the session transcripts under
`~/.claude/projects` (3,493 `.jsonl` files, oldest 2026-07-31), the git
histories of `cy-skills` and two private repositories (project A, a research
codebase, and project B, a notes repository), and the skill text of
`cy-skills` and `mattpocock-skills`. Raw extracts lived in the session
scratchpad and are not kept; this file is the record. **V** = counted from a
transcript, a repository or a file; **I** = inferred from those counts.

This is the public copy: the two private repositories and their file names
are generalised, and every count is unchanged.

## Skill use

Skill tool calls plus typed slash commands, all projects (V):

| cy-skill | calls | sessions |
|---|---|---|
| pragmatic-testing | 81 | 15 |
| finishing-a-development-branch | 72 | 71 |
| writing-plans | 63 | 62 |
| change-report | 59 | 57 |
| brainstorming | 59 | 59 |
| subagent-driven-development | 58 | 58 |
| maintaining-project-docs | 49 | 47 |
| handoff | 29 | 28 |
| research | 25 | 15 |
| nt-contributing | 20 | 20 |
| receiving-code-review | 13 | 12 |
| resolving-merge-conflicts | 12 | 11 |
| explainer | 8 (+29 random-suffix copies) | 7 |
| domain-modeling | 7 | 7 |
| requesting-code-review | 6 (plus indirect use as the per-task quality template) | 6 |
| diagnosing-bugs | 5 | 5 |
| using-git-worktrees | 4 | 4 |
| orient | 3 | 3 |
| diagnosing-unexpected-reboot, browser-iteration | 2 each | 2 |
| writing-great-skills | 1 | 1 |
| prototype, improve-codebase-architecture, find-skills, executing-plans, codebase-design | 0 | 0 |

Built-ins on the same path: `code-review` 116 calls plus 4 typed, `simplify`
22 (V). Nothing in `brainstorming`, `writing-plans`,
`subagent-driven-development` or `finishing-a-development-branch` points at
`codebase-design`, `prototype` or `improve-codebase-architecture`; only
`orient` and `diagnosing-bugs` do (V).

## cy-skills growth

- 87 commits touch `skills/`: 66 grew the line count, 11 shrank it, 10 even
  (V). Lifetime +14,216 / −2,915 lines (V).
- Markdown under `skills/`: 6,268 lines on 2026-08-15, 8,243 now (V).
- Against the superpowers baseline, `finishing-a-development-branch` went
  from 251 to 543 lines; the six core workflow skills total 2,476 lines
  against about 350 for mattpocock's `to-spec`, `implement-spec`,
  `code-review`, `grilling` and `triage` (V).
- Seven incident anecdotes are written into skill bodies (V).

## Review outcomes

`ReportFindings` calls that carried outcomes, all projects: 302 findings (V).

| finding type | n | fixed | skipped | no change |
|---|---|---|---|---|
| efficiency, altitude, simplification, reuse | 53 | 17 | 35 | 1 |
| correctness, security | 146 | 91 | 49 | 6 |
| other (conventions, test coverage, docs…) | 103 | 85 | 17 | 1 |

77 of 96 skipped findings came from `/code-review` runs without `--fix`,
where the session graded and routed them itself (V).

## Project A: review rounds and debt

14 branches reached the finishing skill, 13 merged (V).

- Gate rounds: 13, one per branch, 0 re-runs; levels 5 medium, 2 high,
  5 xhigh, 1 low (V). `ReportFindings` has no severity field, so the
  "Critical re-runs the gate" and "Important holds the landing" rules never
  fired (V).
- Gate findings: 96; 55 fixed, 38 skipped, 3 no change (V).
- Per-task reviewer subagents: 182 for 108 plan tasks on the 9 planned
  branches (1.69 per task); with simplify and gate rounds, 200 (1.85) (V).
- Gate-fix commits: 1,281 lines of 114,401 branch-diff lines, 1.1% (V).
- 8 of 96 gate findings sit on a line last written by the simplify pass, 21
  within ±3 lines (V). One simplify commit introduced a fixed `.tmp`
  name in a file-replacing helper; the gate flagged the concurrent-writer race
  and a later commit fixed it (V).
- The gate re-reported 6 findings already in `BACKLOG.md` (V).

`BACKLOG.md`, 43 commits between 2026-10-11 and 2026-10-22: +213 bullets,
−24; 12 ever closed, 6 of them on purpose through a hand-off prompt (V). No
session opened the file to choose work (V). Inflow by source: per-task
review Minors 115, simplify skips 42, gate skips 23, other 33 (V, the
largest batch attributions are I). The file never used the
`maintaining-project-docs` template: 193 lines, 0 table rows, no IDs (V).

Classification of the 189 open bullets, each checked against the code (V):

| dimension | counts |
|---|---|
| kind | refactor 54, correctness 44, robustness 33, perf 23, test-gap 17, cosmetic 13, doc 5 |
| size | S 102, M 73, L 14 |
| would change a parity-checked output | yes 55 (34 of them correctness) |
| status | open 183, already resolved 6 |

Effort at S = 0.5 h, M = 0.5 d, L ≥ 1 d: about 56 person-days before any
parity rerun (I). One sampled "behaviour-changing" finding was a false
positive: the rounding helper returns `Decimal('NaN')` for a NaN input, it
does not raise (V).

## Skipped findings traced to their designs

14 skipped findings across 8 repos (V):

- 6 had the behaviour specified in the design or plan, 3 partly, 5 not at
  all.
- 7 were behaviour the design or plan itself mandated (parity ranges,
  "copy verbatim", chosen approximations).
- 9 were visible at design time (mostly I), 4 only once the code ran.
- 9 were written in the branch, 3 predate it, 2 mixed.
- 10 went to `BACKLOG.md` (8 still open), 1 to the next design, 1 to a task
  card, 1 to a merge commit body, 1 vanished.
- Of 13 design contexts, 5 had an error-handling section; none covered the
  flagged case (V). `brainstorming` asks only for "error handling";
  `writing-plans` for "error and edge paths" (V).

## Ceremony gates

- The three-part acceptance (runbook, soak, log sweep) entered
  `brainstorming` on 2026-09-07 after a long-running
  service passed on a five-minute observation (V). The rule
  states no scope.
- Project A designs: 11 of 13 carry a soak section, nearly all opening with
  why soak does not apply to batch work; 10 of 13 mention byte-identical
  results; 9 mention reruns (V). The project's roadmap defines a research
  round's soak as a byte-identical deterministic rerun; one study design
  cites it (V).
- `AskUserQuestion` calls whose text mentions soak, freeze, pre-registration,
  byte-identical or parity: 120, 36 of them in project B (V).
  Pre-registration first appears in my own proposals (2026-10-02, and as the
  recommended option on 2026-10-06); no skill, CLAUDE.md or memory asks for
  it (V).
- One study's frozen-path list covers four source packages and the Rust
  crates; 38 of 71 pandas source files and 38 of 66 files with naming hits
  sit inside it (V).

## Naming and pandas (project A)

- One function and its single-letter body came verbatim from an uploaded
  notebook; the commit that brought it in added only the docstring; the rebuild
  plan said "copy with docstrings, only imports change" (V).
- Functions with a `Formula:` docstring use single-letter names 55% of the
  time against 35% without one (V).
- pylint `invalid-name` with a two-character minimum: 993 hits in 133 files;
  comprehension variables add 1,201 it does not see; 4 short arguments are
  called by keyword, all in tests; no short keys in TOML or YAML (V).
- pandas: 132 files import it (71 source, 61 tests), 2,045 `pd.*` call sites;
  three libraries the code depends on hand back pandas (V).
  Polars 2.0.0 against pandas 3.0.6 on one 5,000-row series: rolling mean
  and rank bit-identical, rolling std and sum differ by one ulp (V).

## The three design skills

- "seam" appears in 1 of 13 project A designs and 15 times across code and
  plans, with local names (source seam, replay seam, time seam) (V).
- Spikes: 8 commits and 11 plans mention them; spike code remains in two
  test files (one of 488 lines) and two source files (V); a backlog item
  notes the spike helpers lack docstrings (V).
- Largest source files: 2,702, 2,546, 2,449, 1,224 and 1,195 lines (V).

## Global CLAUDE.md

89 lines. Lines a linter already enforces in two repos (`T20` print ban) or
could (magic numbers, type hints, comment punctuation, commit subject
shape) and two no-ops (the attribution guard, "check both before sending")
account for roughly half (V for the counts, I for "could").
