---
name: orient
description: Which skill or flow fits the situation right now — a map over this setup.
disable-model-invocation: true
---

Run only when the user explicitly requests this skill, not on an automatic hand-off.

# Orient

A flow is a named route through skills that already stand on their own — no
skill owns the workflow, and you can step off at any point. Flows are cut by
starting situation, the one thing you know when you sit down. Most skills
here are model-invoked and fire on their own; this map is for seeing the route
before walking it, or reaching for a step out of order.

## An idea to build

Start at `interviewing`: it finds the facts itself and puts only the decisions
to you, in rounds, each with the answer it recommends. A question whose answer
is a number goes to `spike` and comes back as a decided trade-off. A diff that
fits in one sentence is designed in the conversation and built; anything else
becomes a spec. From the spec, `ticketing` cuts tickets with blocking edges,
`implementing` puts them on one integration branch, `reviewing` reviews the
whole branch, and `landing` merges it or opens the PR. A plan, a decision or a
half-formed thought to stress-test, with nothing to build yet, is
`interviewing` too: the interview is the deliverable, and it stops at the
settled decisions. [references/flow-build.md](references/flow-build.md)

## Something is broken, slow, or flaky

Start at `/diagnosing-bugs`, which is user-invoked, so the hop is yours to
type: it refuses to theorise before a command reproduces the bug, then decides
whether the fix is local or the seam itself needs reshaping. [references/flow-diagnose.md](references/flow-diagnose.md)

## A diff to look at

Start at `reviewing`. It has two entrances: `implementing` hands it a finished
integration branch, or you bring it a diff, branch or PR, or findings that
arrived from elsewhere (PR comments, another tool's list), which it checks on
the current tree before touching code. Every finding leaves with one
disposition: fix now, needs decision, defer, or drop. The fix pass confirms
each one holds and pushes back in writing when it does not; the needs-decision
items reach you together at one checkpoint; every outcome goes into the
ledger. Deferred findings leave for the tracker, where `triage` reads them
back; it is user-invoked, so that sitting is yours to open.
[references/flow-review.md](references/flow-review.md)

## A change for NautilusTrader upstream

Start at `nt-contributing`: it classifies the request (fix, issue-first
feature, RFC), opens a worktree off upstream `develop`, and runs explore,
implement, local branch review, targeted review and the local gate.
You speak twice: the request, and the approval of the package it assembles,
rendered by `change-report` in its PR contribution mode. Nothing reaches
GitHub before that approval.

## Docs, open work or architecture have drifted

Three entrances, by what drifted. The docs: `maintaining-project-docs`.
Open work: `triage`, user-invoked, so the hop is yours to type. It reads the
tracker back, or makes one pass over an older append-only backlog nobody
reads back, verifying each item against the code before moving it to a
state. The architecture: `improve-codebase-architecture`, user-invoked too,
so that hop is yours to make; `triage` seeing refactor items cluster on one
module is the usual signal, and the round hands its chosen deepening to
`interviewing`. The skills themselves drift as well: `retro`, user-invoked
and yours to type, is the pruning loop after a round or whenever the process
hurt. [references/flow-maintain.md](references/flow-maintain.md)

## A project never configured for these skills

Start at `maintaining-project-docs`: it writes the project's own `AGENTS.md`,
after everything readable from the repo has been read — specs, ADRs, glossary,
build commands. The human answers at most one question.
[references/flow-setup.md](references/flow-setup.md)

## Tools outside any flow

Reached by their own description, not by a route:

- **`research`** — cited findings from primary sources, left as a file.
- **`browser-iteration`** — driving a real browser for visual correctness.
- **`explainer`** — someone else's research, run or checked, then taught as a lesson-book page.
- **`handoff`** — carry the work into a new session with a kickoff or task chip.

These are user-invoked, so no skill reaches them and neither does this map —
each is yours to type:

- **`triage`** — a sitting over the tracker: verify each item against the
  code and move it to the state that says what happens next.
- **`retro`** — after a round, or when the process hurt: the smallest change
  to the environment, or the line to delete.
- **`writing-great-skills`** — the vocabulary for editing these skills.

A user-invoked skill cannot be reached by another skill, this map included.
Where a flow passes through one, that hop is yours to make.
