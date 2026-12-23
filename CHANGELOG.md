# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- `AGENTS.md` now holds the project instructions and `CLAUDE.md` imports it,
  so harnesses that read only `AGENTS.md` get the project rules.

- `skills/handoff/references/harness.md` — the commands for a child session,
  a message, a worktree, a subagent, an owner question, a transcript and a
  task list, Orca CLI first and each harness's native tool after it, plus
  coordinating a Run, learning whether a session is its coordinator or a
  worker, and picking a tier from the roster. `verify-design.sh` fails on a
  harness tool name anywhere in `skills/` outside this reference — the
  baseline that used to record exceptions is gone — and on a reference file
  no pointer names.

- The roster — the owner's file `~/.agents/roster.toml`, outside the
  repository — says which harness, model and effort each tier of work takes,
  and picks the reviewer of any work as the first review entry whose `agent`
  differs from the author's. Its orchestrator entries are what a session that
  coordinates a Run runs on, and `handoff` offers them to the owner who starts
  one. `skills/handoff/references/harness.md`, "Pick a tier from the roster",
  documents its shape; with no roster or no tier for the work, every role runs
  in the coordinator's own harness.

- `hooks/` — the hooks the skills rely on travel with them: `session_note.py`
  tells a session its role in an Orca Run, reminds it at 50% of its context
  window to propose a hand-off before a new main task and has it ask the
  owner once at 80%, for the models `context-windows.toml` records,
  `no-long-sleep.py` refuses a long foreground sleep, and
  `merged-worktrees.py`, Claude Code's alone, names merged subagent worktrees.
  `hooks/adapters/` holds one file per harness, so the same rules run in
  Claude Code, Antigravity, OMP and OpenCode 2. `install.sh` links the
  scripts and puts each adapter where its harness reads it, touching only
  entries that resolve into this repository; `--no-hooks` leaves them out.
  `tests/` runs the hooks and the installer in temporary home directories.

- `explainer` — someone else's research (a paper, a code repo, executed
  notebooks whose code is missing, a trained model, a strategy backtest) is
  run or checked first, then delivered as four pieces: a verdict-first
  Traditional-Chinese chat analysis, a lesson-book page published as a private
  Artifact, an offline single-file copy with subset fonts embedded, and a
  report of what was and was not checked. Every claim carries one of four
  labels (已驗證, 推論, 照錄, 論文聲稱), and every number on the page comes from
  a claims ledger. One reference per input type, plus `lesson-book.md` for the
  page; `templates/lesson-book.html` carries the shared design system;
  `scripts/build_page.py` injects exported data, `scripts/build_offline.py`
  downloads and checks the four OFL fonts on first use and refuses a file that
  still reaches the network, and `scripts/check_page.py` renders desktop and
  phone in both themes and fails on errors, overflow, cut-off chart labels and,
  offline, on network attempts or glyphs the subset lacks. Succeeds the retired
  `paper-reader`, whose paper-upload triggers it keeps; `verify-design.sh`
  now flags any reference to `paper-reader`.

- `nt-contributing` — a NautilusTrader upstream contribution from request to
  approval package, the user speaking only at the two ends. Classifies the
  request against CONTRIBUTING.md (fix, issue-first feature, RFC), opens a
  worktree off upstream `develop`, then runs parallel explorers, an
  implementer, `/code-review low`, a targeted reviewer for the rules no tool
  checks, and the local gate (`make format`, `make pre-commit`, crate tests,
  the commit-msg hook), three rounds at most. Carries digests of NT's
  process, code and environment rules under `references/`, prompt templates
  for each subagent, `scripts/nt-env.bash` (the documented PyO3 environment
  scoped to one shell, plus a user-level gawk and the venv's `python3` on
  PATH) and `scripts/nt-env-check.bash` (18 PASS/FAIL checks, run before
  anything else). Upstream is read-only until stage F; a fix after a push is
  a new commit, never an amend. Succeeds the retired `nautilus-contributing`.
  `change-report` gains a PR contribution mode that renders the skill's
  five-section plain-language outline; `orient` gains the entry.

- `change-report` — turns a finished batch of work into a plain-language
  Traditional-Chinese HTML report (Kami print-style, hand-drawn SVG flow
  diagrams, infographic stat cards), published as light and dark Artifacts.
  Carries its own Kami token template (`templates/kami-report.html`, both
  palettes embedded so the upstream repo never needs re-fetching) and a
  byte-verified full-width punctuation script (`scripts/fullwidth_punct.py`)
  that protects thousands separators, times, SVG path data, and `<style>`
  blocks. `finishing-a-development-branch` gains Step 7: after a merge or PR
  (Options 1/2) it offers the report — offer, not auto-run.

- `diagnosing-unexpected-reboot` — forensics for a host that rebooted or died
  with no warning, where `diagnosing-bugs` cannot help because a power loss
  cannot be re-run. Carries `scripts/reboot-forensics.sh`, a read-only sweep
  that needs no root: boot-table baseline, death time corrected against
  rsyslog/docker (journald's 5-minute sync under-reports it), NUL-padding and
  filesystem-recovery fingerprints, software elimination anchored to a window
  around the death time, and the PAM service/tty/rhost test that separates a
  console attempt from SSH. `diagnosing-bugs` and the diagnose flow both hand
  off to it.

- Initial set: 27 skills drawn from two MIT-licensed upstreams and local work.
  Nine come from obra/superpowers (the design → plan → execute spine, plus the
  verification gate and the testing policy), twelve from mattpocock/skills (the
  domain and codebase-design vocabulary, diagnosis, review, prototyping,
  research, the interview discipline), and six are local or locally adapted.
- `install.sh` symlinks each skill into the three agent directories by the name
  in its frontmatter; `scripts/audit.sh` reports invocation mode and the set's
  per-turn resident cost.
- **Five flows** — named routes through the set, cut by starting situation:
  build, diagnose, review, maintain, setup. The map is `orient/SKILL.md`, one
  reference per route under `orient/references/`. Flows are guidance rather than
  a harness: no skill owns a workflow, and each flow skill states its own
  hand-off inline so the route works whether or not the map is opened.
- `grilling` returns as the interview discipline `brainstorming` runs — the
  decision tree walked in dependency order, a recommended answer per question,
  shared understanding as the completion criterion. `grill-me` returns with it.
- `improve-codebase-architecture` returns to cover the case nothing else did:
  knowing something is wrong without knowing where. Its three references to
  `codebase-design` are what make the vocabulary layer load-bearing.
- `scripts/verify-design.sh` — the design's acceptance criteria as one command:
  no orphans, no references to retired skills, one path convention, vocabulary
  reachable from a real caller rather than only from the map.

### Fixed

- `finishing-a-development-branch` left every worktree without a
  `created-by` marker in place for the host to remove, and on a remote host
  nothing ever did. The desktop app's cleanup, archive included, reaches only
  the computer the app runs on, so six merged worktrees of SSH sessions on
  a remote host stayed on disk with their branches after their sessions were
  archived. The cleanup reference now hands the workspace back first (archive
  the session), checks `git worktree list`, and removes a remote session's
  leftover itself with `git worktree remove` without `--force`. A local
  leftover means uncommitted changes and stays the user's call, and the
  session's own workspace is left until the report asks the user to archive
  it, since archiving it ends the conversation.
- `domain-modeling` had **no inbound references at all** — its upstream entry
  point was never carried over — and `diagnosing-bugs` built all of Phase 5 on
  *seam* without naming `codebase-design`, which defines it. Both layers now
  have callers at the points where their vocabulary is actually needed.
- Four references named skills that no longer exist: `code-review` pointed at a
  setup skill and a config file that would never be there,
  `pragmatic-testing` at `systematic-debugging`, and
  `subagent-driven-development` at `requesting-code-review` twice.
- `finishing-a-development-branch` merged without any path for a conflict,
  leaving the branch mid-merge with its worktree intact and no next step.
- `change-report` Step 5 instructed the model to "run a script" to derive the
  dark report, but no such script shipped — the swap was left as a byte-level
  block edit inside a 13 KB stylesheet, which half-applies silently and shows
  up only as "the colours look a bit off". `scripts/make_dark.py` now performs
  it, refusing rather than writing a partial file when the token block is
  missing or the size delta exceeds a token-sized change.
- `finishing-a-development-branch` never cleaned up a worktree, and its local
  merge could be stranded — four defects on the Option 1 path, each found by
  running the skill against a real repo rather than reading it. Step 6 asked
  "am I in a worktree?" by comparing `--git-dir` with `--git-common-dir`, both
  answered relative to the current directory, *after* Options 1 and 4 `cd` to
  the main repo root — so it always said "normal repo", skipped cleanup, and
  left `git branch -d` to fail on a worktree still holding the branch; the
  skill's own Common Mistakes prescribed the cure its step order made
  unreachable. It now asks which worktree holds the branch, which reads the
  same from anywhere. Detection alone was not enough: `git worktree remove`
  refuses on a dirty tree and Step 1 dirties it by running the suite there, so
  `clean -fdX` clears what git already ignores — capital X, since the lowercase
  form also deletes an unstaged `.env` before `remove` gets the chance to refuse
  and say so. `git pull` ran unconditionally and exits 1 in a local-only repo,
  stranding the merge behind it; an `&&` guard inherits `rev-parse`'s 128 and
  strands it the same way, so the guard is an `if`. The clean step now requires
  a non-empty path: `git -C ""` means *stay put*, so an unset variable would
  have cleaned the main repo and reported success. Remaining worktree defects
  are `FDB-1`–`FDB-3` in `BACKLOG.md`.

### Changed

- `handoff` and `implementing` run only inside Orca, and stop with one
  sentence outside it. `handoff` starts its next session as an Orca child on
  the harness, model and effort the roster's tier names; `implementing`
  coordinates one Run of implementer, spec reviewer and merger workers, each
  at its tier, waiting by ending its turn. They no longer run in Claude Code
  Desktop: the annotated tag `ccd-last-supported` marks the last commit on
  the default branch where they did.

- A merged ticket leaves nothing behind. `implementing`'s merge step ends only
  when the ticket's worktrees are gone and its branch is deleted here and on
  the remote; a fix found later goes to a fresh implementer. `landing` deletes
  the branch and its set's ticket branches on the remote too. The coordinator
  waits by ending its turn; every report, question and escalation arrives as
  a message, and no timer stands behind the wait.

- The rules a spec states about its types are found by search, not
  recalled. `interviewing`'s step 4 builds a field trace before the
  scratch compile: every sentence or view cell, in the spec and in each
  document it cites, that says a value is read from, carried by, written
  into or reported through a type the spec relies on is a row naming the
  field that holds it, and the compile has one line per row. A row with no
  field goes back before approval; one keyed by a string (a dictionary,
  configuration or JSON key, a column name) gets a lookup per producer
  instead of a line, and the spec records the trace's counts. Step 2 takes
  the earliest lookup that answers a claim, so a source read beats a run
  after landing, and counts one claim per producer at a seam. `ticketing`'s
  walking skeleton enters a seam with two producers once through each, in
  the shape that producer really emits.

- A spec meets its dependencies before approval, not in held tickets.
  `interviewing`'s step 2 treats a design rule as an environment claim
  whenever the dependency behaving otherwise would falsify it, verifies the
  path through a file rather than the quoted line, and marks a fact about
  another repository `pending <ref>` until that ref exists; step 4 compiles
  the spec's types and signatures in a scratch crate with one line per rule
  that reads a field. `ticketing` cuts a walking-skeleton ticket first when
  the spec draws more than one seam, and reads the set for shared stores
  beside shared terms. The tracker's `needs-decision` test no longer counts
  "cannot be built as written" by itself: a one-commit correction that
  keeps the decided trade-off is the controller's, written on the ticket
  and into the spec, and a held ticket holds only the dependents that read
  the changed interface. A phase-boundary message quotes the spec's current
  sentence beside the proposed one and reaches the owner verbatim.

- A step only the owner can perform is an owner action, defined once in
  the tracker reference beside the needs-decision test: command or step,
  location, what it unblocks and the check the agent runs afterwards.
  `implementing`'s report gains `OWNER ACTIONS`, the phase boundary puts
  each action verbatim in the text the owner reads and runs its check once
  reported done, and `landing` delivers the ones that wait for the merge.
  A brief names the command behind each environment fact it asserts, run
  from where the fact holds, and the spec template says what a `verified`
  mark names for an environment fact, an external interface, or a pattern
  seen in another repository.

- A ticket no run has hit carries the `unseen` tag, defined once in the
  tracker reference: `reviewing` writes it when it defers a finding only
  its own reading backs and reports a stopping signal when a review raises
  more unseen tickets than the change delivers; `triage` lists unseen
  tickets as a group of their own and sweeps them only when the owner asks,
  after a run has exercised what they describe; the tag leaves with
  promotion, so the frontier is unchanged.

- Held review items have an owner in the per-ticket model: the set ends
  at one more phase boundary carrying the last review's held items,
  whoever applies an answer flips the item closed, a fix after the review
  session has ended goes to a follow-up on the waiting pull request's
  branch, and `landing` reads the held-for-the-owner lines unless
  `reviewing` handed over. A declined amendment is kept under decided
  trade-offs (or on the ticket when there is no spec) and an overturned
  merged choice reruns every ticket that carries it.

- The owner hears from the pipeline less, and about the design. The
  tracker's `needs-decision` row now holds the one test for what reaches
  the owner (a departure from what the spec decided, exposure the spec
  never set, what one commit cannot undo); `implementing`'s report gains a
  `NOTES` line and its `OWNER QUESTIONS` line carries the gap hit and what
  was built; the controller reconciles held questions by spec section,
  answers what the spec decides, and puts the rest to the owner as
  amendments rather than option lists, once per phase boundary;
  `reviewing` gates `needs decision` on the same test, reconciles the same
  way, holds one checkpoint per branch or phase, bounds a gate fix's
  re-attacks and sends a kept-as-built that declines a gated fix to the
  owner; `spec-review` treats a recorded default that passes the test as
  an undeclared departure; `triage` and `orient`'s review flow point at the
  row. Measured in `docs/measurements/2026-11-01-pipeline-audit.md`.
- Specs show their structure. `interviewing`'s step 2 marks each interface
  claim verified or inferred and verifies or spikes an inferred one a
  ticket builds on; step 3 draws the view while explaining and walks
  scenarios and populations before parameters; the spec template's Files
  and interfaces gains Lifecycle, Producer → consumer and Data flow views
  with a notation default and a status mark per row.
- Tickets carry their slice. `ticketing` reads the set's terms before the
  cut is shown and settles an unbound one with `domain-modeling`; each
  brief gains a `Slice` line naming the view it implements; the cut shown
  to the owner carries a section-to-ticket table so every edited document
  section has one owner.
- `implementing` names both landing models (integration branch by default,
  a pull request per ticket when the owner reviews each landing, accepted
  answers riding as one spec commit per phase), tells parallel implementers
  to keep scratch under their worktree and to stop what they started and
  confirm nothing remains, and keeps the dispatch brief to what the ticket
  cannot know.

- The harness is rebuilt as six stations: `interviewing` (with `spike` as its
  branch for numeric questions), `ticketing`, `implementing`, `reviewing` and
  `landing` replace `brainstorming`, `writing-plans`,
  `subagent-driven-development`, `finishing-a-development-branch` and the
  review layers (per-task quality review, the simplify pass, the merge gate,
  `requesting-code-review`, `receiving-code-review`). `reviewing` runs once
  per branch, and every finding leaves with one of four dispositions (fix
  now, needs decision, defer, drop), with the needs-decision items reaching
  the owner at one checkpoint. The verification step is chosen per change
  from `interviewing/references/verification.md` instead of a runbook, soak
  and log sweep on every design. Open work lives in a tracker (GitHub issues,
  or `docs/plans/*-tickets.md`) defined once in
  `ticketing/references/tracker.md`, replacing `BACKLOG.md`; `triage` and
  `retro` are added, both user-invoked, to read it back and to prune the set.
  `executing-plans` and `find-skills` are deleted, and `prototype` becomes
  `spike`. Evidence: `docs/measurements/2026-10-22-harness-audit.md`.

- The review gate in `finishing-a-development-branch` fixes before it grades:
  in Claude Code it runs `/code-review <level> <path> --fix`, and elsewhere a
  subagent attacks from `references/attack-without-code-review.md` and
  `receiving-code-review` fixes. Only a skipped Important now goes through
  `writing-plans`, only a skipped Minor reaches `BACKLOG.md`, and every
  outcome is written down by `receiving-code-review`'s new "Keeping the
  ledger". `requesting-code-review` fixes any finding smaller than a commit
  on the spot, whatever its grade.

- `change-report` is rebuilt on `explainer`'s lesson-book template and its
  `build_page.py` and `check_page.py`, so a report of finished work reads as
  part of the same series instead of a separate Kami design. The page carries
  both themes in one file and one Artifact, its numbers come from a claims
  ledger bound with `data-b`, each one labelled 已驗證, 照錄 or 推論, and the
  render check runs before publishing. `scripts/export_data.py` turns the
  ledger's dotted-key rows into `data.json` and refuses a key without one
  number behind it. A harness without the Artifact tool
  gets `explainer`'s offline single file, replacing the bundled artifact-skill
  snapshots. `fullwidth_punct.py` now leaves `<script>`, `<pre>` and `<code>`
  untouched, counts what it left in scripts separately, exits non-zero on
  anything it could not convert, and holds its full-width characters as ASCII
  escapes. `explainer`'s `lesson-book.md` gains an SVG width gotcha and settles
  its colour rule against `artifact-diagramming`'s.
  The PR contribution mode keeps its name; `nt-contributing`'s outline now
  calls it by that name, and its rules on numbers win over the page's.
  Removed: `templates/kami-report.html`, `scripts/make_dark.py` and
  `references/`.
- `finishing-a-development-branch`'s review gate tops out at `xhigh`: a
  "cannot happen" claim and a repository's max-first rule now run `xhigh`, and
  `max` runs only when the user types it, because a `max` costs about 75
  minutes and 2M output tokens per branch. A new `high` row sits between
  `medium` and `xhigh` for a claim that something works under timing, ordering
  or outside state (concurrency, reconnect, state machines, wire formats, persisted
  data, order and money paths); on someone else's repository either row
  prompts the question the stateful-diff rule used to ask. The quota gate
  covers both levels and records each run's wall time for FDB-4.
  `subagent-driven-development` and `flow-review` follow.
- `nt-contributing`'s writer keeps each paragraph and list item of an issue,
  comment or PR body on one line instead of wrapping at 100 characters,
  because GitHub renders a single newline there as a line break.
- `nt-contributing`'s gate rebuilds the Python extension (`make build-debug`,
  which also runs `make py-stubs`) before `make pre-commit`, and a PR is opened
  only when `make pre-commit` passes and `make py-stubs` has run, so both PR
  template boxes are ticked as true. The owner's rule after nautilus_trader
  #5111, whose first gate failed `python-test-collection` only because the
  local extension was 158 commits older than the branch; describing that as an
  environment limitation left the pre-commit box unticked.
- `writing-plans` no longer writes the implementation. A task now carries
  Behaviour (observable "when … then …" rules), Interface (signatures, schemas,
  keys — no bodies), Tests (named cases with their assertions, no test code)
  and Numbers (every threshold with its measurement, spec citation, or a
  calibration step). Function bodies and test bodies in a plan are plan
  failures; a number with no source is one too. Tasks are cut by behaviour,
  not by minutes, and a plan past twice its design doc's length is a scope
  signal. The engineer is assumed to read the design doc and the code the
  plan points at, so the header gains a **Read first** list. Reason: a
  2,900-line plan that was 69 % pasteable code shipped a risk layer whose
  bugs were all *in the plan's code* — implementers pasted it and reviewers
  compared code to code, so nobody asked whether the behaviour was right, and
  every threshold was a literal nobody had measured.
- `maintaining-project-docs`: every trigger action is a rewrite, only CHANGELOG
  appends; `AGENTS.md` is canonical and `CLAUDE.md` imports it; README gets a
  role and a trigger.
- `scaffold-docs.sh --agent` also drops `.claude/rules/docs.md`, the hook
  settings, and `scripts/doc-lint.py`, a measured-limit shape checker
  (see `docs/research/2026-09-07-agent-doc-bloat-best-practices.md`).
- Implementer prompt: comment policy in Codex's wording. Code and spec
  reviewers: flag narrating comments, stop asking for more documentation.
- `brainstorming`: a round names the ROADMAP item or recorded failure it
  fixes; the design carries an Acceptance section (runbook, derived soak
  window, log sweep). `verification-before-completion` gains the acceptance
  claim and `scripts/log-sweep.py`; `finishing-a-development-branch` lands
  *code complete* only, *accepted* needs the three artifacts linked.
- The execution side follows: `executing-plans` and the
  `subagent-driven-development` implementer prompt read the listed material
  first, write the bodies themselves, produce every named test, and stop to ask
  rather than invent a number; the spec reviewer checks Behaviour, Interface,
  Tests and Numbers section by section; model selection drops the "mechanical
  task → cheap model" rule, since writing bodies is judgment work.
- `docs/superpowers/{specs,plans}` collapse into `docs/plans/`, distinguished by
  a `-design` / `-plan` filename suffix. The two were one idea in two
  directories, under a name that no longer described anything here. A project
  already using the old layout keeps it — `flow-setup` probes and records the
  convention rather than migrating it.
- `finishing-a-development-branch`: the review gate stops at `medium`. `low` and
  `medium` are the model's to run; `high`, `xhigh`, `max` and `ultra` are typed
  by hand, because the coverage those levels buy comes from reporting findings
  they are not certain of, and someone has to adjudicate those. A change whose
  value is a claim that something *cannot* happen is therefore reviewable only
  above the ceiling — so rather than block the branch until a human is free, the
  gate runs `medium` and hands off: **Option 1 becomes Option 2**, pushing a PR
  instead of merging locally, where `max` can still run before anything lands.
  The PR body gains a `## Review` heading carrying both the level the branch was
  reviewed at and the level it wants, since a level named only in chat leaves
  with the scrollback. The level is now always spelled out — given none the
  built-in reuses the last one typed in the session, the one path by which a
  bare invocation could inherit a `max` from some earlier branch. `flow-review`
  and the `subagent-driven-development` tool list follow.

### Notes

- Where the two upstreams overlapped, one survived and the other's material was
  folded in: `diagnosing-bugs` kept its feedback-loop discipline and absorbed
  superpowers' root-cause-tracing, defense-in-depth and condition-based-waiting
  as references; `writing-great-skills` absorbed testing-skills-with-subagents.
  `systematic-debugging`, `requesting-code-review` and `writing-skills` are not
  installed.
- Copies are edited, not tracked: invocation modes reassigned against the real
  call graph, descriptions cut, restated sections removed. Upstream sync is not
  intended.
- `maintaining-project-docs`, previously its own repo, moved in with its
  `templates/` and `scaffold-docs.sh` intact — one repo now holds everything
  `~/.claude/skills` loads.


### Added (post-merge)

- **A review gate before integration.** `finishing-a-development-branch` now
  runs `/code-review` at the head of Option 1 (merge) and Option 2 (push + PR),
  with the effort chosen by what the change claims: `max` when any part of its
  value is a claim that something *cannot* happen — a boundary, an invariant, a
  gate — and the default otherwise. A passing suite shows the normal path works;
  only an attempt to violate a rule shows the rule holds. One reviewed PR
  shipped 531 green tests and a `max` review then found 15 bypasses of its
  integrity mechanisms.
- **Findings now have somewhere to go.** Grade decides routing: Critical is
  fixed on the spot and re-runs the gate, Important becomes a plan through
  `writing-plans` in the reviewer's own leverage order, Minor goes to
  `BACKLOG.md`, and a rejected finding is recorded with its reasoning so the
  next review does not raise it again. `writing-plans` accepts a graded finding
  set as a second kind of input alongside a spec — findings are in some ways
  readier, since each already carries a file, a line and a reproduction.
- `improve-codebase-architecture` gains step 4, **Land it**. It used to stop at
  the agreed design, which meant the work got implemented with nothing written
  down and the later review had only a commit message to check against. It now
  hands to `brainstorming`'s Full path, rejoining `flow-build`.

### Changed (post-merge)

- The `code-review` skill is retired in favour of the built-in `/code-review`,
  which takes an effort level and runs a multi-agent review. Three skills
  answered to that name — ours, the official plugin, and the plugin's listing —
  and typing it reached the 87-line one. Its Fowler smell baseline moved into
  `requesting-code-review/code-reviewer.md`, so the twelve named smells survive
  where a reviewer subagent actually reads them.
- `grilling` and `grill-me` are folded into `brainstorming`, which now carries
  the interview discipline directly — relentless until shared understanding, the
  decision tree walked in dependency order, a recommended answer on every
  question — and gains an **Exploratory** path for stress-testing an idea
  without committing to build it. Three entrances for one job was cognitive
  load with nothing bought: `grilling` had two callers, and one of them ended
  at agreement with nowhere to go.
- `flow-review` stops being a third parallel route and becomes `flow-build`'s
  closing loop, entered either independently (a diff to look at) or by the gate.
  That leaves `flow-setup` as the only flow that is purely a starting point.
- `orient/SKILL.md` is bounded by structure rather than a line budget: one
  paragraph on what a flow is, one section per flow, the tool list, the
  user-invoked note. The budget it replaced was set from a count three commits
  stale, and the first edit to hit it spent longer being argued with than the
  edit took.

### Fixed (post-merge)

- `requesting-code-review` is back. It was retired during assembly for
  overlapping with `code-review`, and the review *dimensions* do overlap — but
  it also carries the pinned git range, the reviewer prompt template, and the
  grading of what comes back (Critical now, Important before proceeding, Minor
  recorded, wrong pushed back on). None of that exists elsewhere, and without
  the last part a review produces findings with nowhere to go.
  `subagent-driven-development` had been repointed at `code-review` in the same
  change, swapping a 168-line reviewer template for a skill with no output
  structure; that reference is restored.
- `install.sh` now prunes links that resolve into this repo but no longer
  resolve to anything. Retiring a skill used to leave its link behind, and the
  three agent directories reported one more skill than the repo contained.

### Fixed (gate review)

- The gate distinguishes the built-in `/code-review`, which reviews the working
  branch and so fits both integration options, from a same-named plugin command
  that reviews a pull request and therefore fits neither. It also states what the
  gate is for: `/code-review` attacks the change, while `requesting-code-review`
  asks whether the work matches the plan — a question already answered once per
  task inside `subagent-driven-development`. Gating on the second would gate on
  what was already checked.
- The gate said to use `handoff` for an oversized fix set. `handoff` is
  user-invoked, so no skill can reach it — the same defect the gate had just
  been corrected for with `/code-review`, two paragraphs above.
- "Return to Step 1" walked back through Step 4, which re-asks the option and
  re-enters the gate — the outcome the same sentence claimed to prevent. It now
  says to re-run the test command, not the step.
- Nothing said Important findings hold the merge, while the row above said Minor
  does not. The contrast read as permission to merge with them outstanding.
- Pushed-back reasoning was filed to "the plan's not doing section" in a routing
  table that elsewhere says small sets get no plan. `writing-plans` gains that
  section in its header template, and both tables now name a fallback for when
  no plan exists.
- `requesting-code-review` routed every Important finding through
  `writing-plans`, which reviews each task it produces, whose Important findings
  route back — unbounded. It now carries the same size cut-off the gate has.
- `verify-design.sh` gains a fifth check: a backticked reference to a
  user-invoked skill must say whose hop it is, within five lines of the
  reference — enough for one flag above a list to reach its last bullet, or one
  above a table to clear the header and separator rows. The invariant it guards
  — no skill can reach a user-invoked one — was violated three times in one day
  and caught by a human every time, because the other four checks ask whether a
  skill is on the map, not whether it can be reached. The check matches only
  backticked names, since `handoff`, `code-review` and `research` are also
  ordinary English, and flags only on phrasing specific to whose hop it is:
  `tell the user` and `ask the user` were tried and dropped, being ordinary
  instruction phrasing that let any nearby "Which option?" prompt excuse a real
  violation.
- The fifth check briefly exempted `orient` on the grounds that the map lists
  everything by design. That settles whether the map may *name* a user-invoked
  skill, not whether it has to say who makes the hop — a different proposition,
  and the four references the exemption was hiding were all real. The exemption
  is gone and the four are flagged.
- `orient`'s tool list introduced seven skills as "reached by their own
  description". True of four; false of the three that are user-invoked, whose
  descriptions never enter the model's context at all — the sentence named the
  exact mechanism `disable-model-invocation` removes. The section then closed by
  flagging `improve-codebase-architecture` alone, which turned the other three's
  silence into a claim that they were fine. The list is now split by how each is
  reached, and the closing note states the rule instead of one instance of it.
- The gate called `/code-review` user-invoked and unlaunchable. Only `ultra` is,
  because it is billed; the CLI describes `high`, `xhigh` and `max` as launched
  by the skill itself. The gate now stops and waits for the one effort that
  needs a human and runs the rest itself, and `flow-review` drops the matching
  claim that the built-in is "yours to invoke rather than something a flow
  reaches" — the gate is a flow reaching it.

### Changed (spine pruning)

- The five spine bodies drop from 1375 to 887 lines with no rule removed.
  What only some runs reach now sits behind a context pointer:
  `writing-plans/references/task-examples.md` (the three worked tasks),
  `subagent-driven-development/references/example-run.md` (the transcript),
  `finishing-a-development-branch/references/worktree-cleanup.md` (Step 6,
  reached only when `WORKTREE_PATH` is non-empty).
- Review-finding routes have one source: `requesting-code-review`. The copies
  of the Grade→Route table in `writing-plans` and
  `finishing-a-development-branch` are one pointer plus what each skill adds
  at its own step. The no-plan fallback for pushed-back reasoning is covered by
  the source's "where the next review will see it".
- `writing-plans` hands off to `subagent-driven-development` by default and
  names `executing-plans` in one clause, matching the build flow; the "Which
  approach?" menu and the claim that `brainstorming` creates a worktree are
  gone.
- `verification-before-completion` keeps its four live blocks (Iron Law, Gate
  Function, Common Failures, Acceptance) and states the hedge rule positively:
  "should" and "probably" are a command not yet run.
- `verify-design.sh` gains two checks: no `superpowers:` prefix anywhere, and
  every bundled `.md` is named by some file in its skill.
- The pruning was measured, not only read: three Sonnet runs per variant on
  four scenarios, old skills against new. Plan, execution and verification
  behaviour is unchanged; the only differences are the intended hand-off and
  announce edits and FDB-3. See `docs/measurements/2026-09-18-spine-pruning-benchmark.md`.

### Removed (spine pruning)

- Eighteen `superpowers:` hand-offs, a namespace that never existed here.
- Five "Announce at start" lines: the global instructions already ask the agent
  to name the skill it enters.
- Two reviewer prompt templates nothing pointed at since the import
  (`brainstorming/spec-document-reviewer-prompt.md`,
  `writing-plans/plan-document-reviewer-prompt.md`), and two dead links in
  `writing-great-skills/testing-skills-with-subagents.md`.
- Restatements: `subagent-driven-development`'s Advantages and When-to-Use
  graph (routing is orient's job), `finishing-a-development-branch`'s Common
  Mistakes and Red Flags (each item already a step), and
  `verification-before-completion`'s rationalization table and incident log.

### Fixed (spine pruning)

- FDB-1: cleanup accepted a `.worktrees/` path prefix as proof this set made
  the worktree, so a harness using that ordinary name lost its workspaces.
  `using-git-worktrees` now writes a `created-by` marker into the worktree's
  admin directory, and `finishing-a-development-branch` removes only a
  worktree carrying it.
- FDB-2: Step 2 asked "where am I" with `git rev-parse --git-dir`, which from
  the main repo reads as a normal repo while the branch still sits in a
  worktree. It now asks which worktree holds `<feature-branch>`, from any
  directory, and Step 6 reuses the answer.
- FDB-3: removal left the emptied `.worktrees/` container behind; `rmdir`
  takes it, and refuses anything that still holds files.
- The three spine descriptions (`writing-plans`,
  `subagent-driven-development`, `finishing-a-development-branch`) stated
  identity and no triggers; each now names the phrasing that fires it, at a
  resident cost of about 110 tokens per turn across the three.

### Fixed (workflow spine)

- `subagent-driven-development` and `executing-plans` track tasks with
  `TaskCreate` and `TaskUpdate`; `TodoWrite`, which they named, is gone.
  Where a session has neither tool, `subagent-driven-development` keeps the
  schedule and each task's status in its replies.
- `subagent-driven-development` gives parallel implementers their worktrees
  only through `isolation: "worktree"`, because a worktree made with
  `git worktree add` leaves the subagent's cwd in the controller's worktree,
  where the Claude desktop app refuses its edits.

### Changed (workflow spine)

- `subagent-driven-development` dispatches every ready task in one message,
  a task being ready once every task it depends on is integrated. Dependencies
  come from the plan's **Ordering:** line or from interfaces and source files,
  so lifecycle and index files that every task touches no longer serialise a
  plan. Tasks in flight together get one isolated worktree and build directory
  each, reset to the integration branch by name, and merge in plan order after
  a `git merge-tree` check and before a workspace build; the controller edits
  those shared files while they run, from a `Shared files:` line in each
  implementer report. Measured in
  `docs/measurements/2026-10-06-sdd-ready-scheduling.md`.
- `writing-plans` headers carry an **Ordering:** line naming which tasks wait
  for which, and the self-review checks it against every task's Interface and
  Files.
- `subagent-driven-development` takes the recommended default on a Minor or
  reversible decision and logs it, asking only at owner gates, batched at a
  phase boundary after every independent task is dispatched.
- `subagent-driven-development` prompts name the plan file and task heading
  instead of pasting the task, and implementers report in a fixed five-line
  shape (status, commits, tests run, deviations, concerns).
- `subagent-driven-development` ends with a plan-coverage check instead of a
  final whole-branch review; the branch-level review is the code review that
  `finishing-a-development-branch` runs.
- The `subagent-driven-development` implementer loads `pragmatic-testing`
  before testing order, position, risk, ledger, adapter or FFI code, and its
  inline must-test list regains FFI boundaries and security-critical paths.
- `receiving-code-review` fires on the desktop's "Apply these N code-review
  findings" message and works a finding set as one batch: confirmed ones
  fixed, plausible ones reproduced first, push-backs written under
  `## Review`, one full test run after the set, gate fixes named.
- The reviewer template behind `requesting-code-review` and the SDD quality
  review hunts fail-open error handling in guard code: swallowed `Result`s,
  log-and-continue, unknown variants or empty reads taken as safe.
- `finishing-a-development-branch` invokes the review gate through the Skill
  tool with `medium <worktree path>` and works its findings through
  `receiving-code-review` before grading them.
- `finishing-a-development-branch` opens the PR without the option menu when
  the base repository belongs to the authenticated user, and never opens one
  on its own against someone else's repository.
- `finishing-a-development-branch` carries an opened PR through CI: monitor
  auto-fix on, a background `gh pr checks --watch`, a `--merge` pinned to the
  checked commit when the user pre-authorized it, then cleanup of what the
  session created, docs, the change report and a `/handoff` reminder.
- `diagnosing-bugs` is user-invoked: it fired five times in three months, each
  on an explicit "debug this", so its description no longer rides every turn
  and `/diagnosing-bugs` stays for the hard ones.
- `finishing-a-development-branch` picks the review level from the diff before
  any review runs: a project max-first rule goes straight to `max`, someone
  else's repository stays at `medium`, and every `max` passes a usage-quota
  gate first; the "high and above are the user's to type" rule is gone here
  and in `subagent-driven-development` and `flow-review`.
- `handoff` is model-invoked and has two modes: continue here (a file under
  `~/.claude/handoffs/`, path from its new `scripts/handoff-path.sh`, then a
  cleared session) and side task (a standalone kickoff sent as a task chip);
  `finishing-a-development-branch` invokes it after a merge.
- `finishing-a-development-branch` runs `/simplify` over a multi-task branch
  before the review gate, asking for helpers duplicated across tasks. On one
  multi-task diff it found six worthwhile cross-task dedupes with the full test
  suite still green, in about 26 minutes.
- `handoff` hands off through a task chip only. A cleared session starts no
  turn on its own and is archived as soon as it idles once its PR has merged,
  so continuing in place lost the work it was meant to carry. Work in flight
  is committed and its branch detached before the chip goes out.

### Added (workflow spine)

- `scripts/skill-usage.py` counts Skill calls, slash commands and subagent
  types since a date, and `scripts/measure-overhead.py` the fixed tokens a
  session or subagent carries before its first word; the README lists both.

### Removed (workflow spine)

- `verification-before-completion`, folded into `finishing-a-development-branch`:
  the acceptance vocabulary, the evidence rule and `scripts/log-sweep.py` moved
  there, and the flows now close on evidence without naming it. Its
  test-running half was already done by the spine, and it fired twice in three
  months.
- `ccc`, with its mentions in the README, `flow-setup`, `flow-maintain` and
  `maintaining-project-docs`; it was never invoked and no project had an index.
- `handoff`'s continue-here mode, its `scripts/handoff-path.sh` and the 接續
  trigger, with the SessionStart hook that pointed a cleared session at the
  file.
