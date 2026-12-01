# SDD ready-task scheduling: behaviour benchmark (2026-10-06)

Old = `subagent-driven-development` at `05bab89` (parallel tasks allowed when
their files are disjoint); new = the **Scheduling** section on branch
`sdd-parallel-by-default` (every ready task dispatched at once, shared files
held by the controller). Each variant ran three times on Opus as the
controller, every run in a fresh copy of one scratch repository, with only
the variant's SKILL.md directory as process document and the Skill tool
forbidden. A script read each controller transcript for dispatch times and
each repository for its end state. Raw runs lived in the session scratchpad
and are not kept; this file is the record.

## Field case

A session in another project (2026-10-05) ran Tasks 2, 3 and 4 of a ten-task plan
one at a time, and went parallel only after the owner asked; within a minute
it then named four tasks that could run together. Its plan had no ordering
line, and every task listed `BACKLOG.md` and `docs/code-map.md` under Files,
so no two tasks were file-disjoint as the old text required. The only other
SDD session since the old text landed was parallel because the owner asked
for it in the skill arguments.

## Scenario

`ledgerkit`, four tasks, no **Ordering:** line. Tasks 1 to 3 write separate
modules; Task 4 calls Task 1's `parse_amount`. Every task deletes its own
`BACKLOG.md` row and adds or updates its own `docs/index.md` entry. The ideal
schedule runs 1, 2 and 3 together and Task 4 after Task 1 is integrated.

## Results

| item | old | new |
|---|---|---|
| first wave is Tasks 1, 2, 3 | 0/3 | 3/3 |
| most implementers in flight at once | 1, 1, 1 | 3, 3, 3 |
| Task 4 dispatched after Task 1 integrated | 3/3 | 3/3 |
| tests pass, CLI prints `4.25` | 3/3 | 3/3 |
| LK-01..04 closed, LK-05 kept, four index entries | 3/3 | 3/3 |
| task worktrees left behind | 0, 0, 0 | 0, 0, 4 |
| minutes, first dispatch to hand-off | 20.8, 18.5, 24.1 | 13.0, 12.4, 21.7 |

Every old run stated the same reason for going serial: the tasks share
`BACKLOG.md` and `docs/index.md`, so they are not disjoint. New-run minutes
include the relay delay described below, so they overstate the new time.

## Changes made after the runs

- All three new controllers took `docs/index.md` away from the implementers,
  one of them because parallel appends to one file conflict at merge. The
  text now hands every shared file, index docs included, to the controller
  while tasks run together.
- Two new runs reported that implementer commit bodies addressed "the
  controller". Shared-file edits now travel in a `Shared files:` line of the
  implementer report instead.
- One new run left its merged task worktrees behind; integration now removes
  them.
- "In flight" is defined as dispatch until integration, so a task that
  becomes ready while another awaits review gets its own worktree.

One confirmation run of the final text dispatched Tasks 1, 2 and 3 together
and Task 4 after Task 1 was integrated, in its own worktree because Tasks 2 and
3 were still in flight. It reached the same end state, left no worktrees, and
no commit body addresses the controller.

## Harness notes

- A run controller is itself a subagent, and its own background subagents
  report to the top session, not to it. Each stalled run got the reports
  relayed by `SendMessage` with the agentIds, and the script times a task's
  completion at that relay.
- The measuring session had to leave its `EnterWorktree` isolation, which
  refuses git commands in the scratch repositories.
