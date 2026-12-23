# cy-skills

Twenty-five agent skills for Claude Code and other agents that read the
`SKILL.md` format. Together they cover one working loop: interview the owner
until the decisions are settled, cut the spec into tickets, dispatch the
tickets to implementers in their own worktrees, review the branch on three
axes, and land it. The set was assembled from two MIT-licensed upstream sets
and locally written skills, then rewritten far enough that it no longer tracks
either upstream.

This is the set its maintainer works with every day. It is published as a
reference for how the pieces fit, not as a product: the skills assume one
person who owns the decisions and agents that do the rest.

## The loop

Six stations form an automatic hand-off chain. Each one is model-invoked, so
the station before it can reach it without the owner typing anything.

```
interviewing ──> ticketing ──> implementing ──> reviewing ──> landing
     │
     └─ spike   (a question whose answer is a number is run, not guessed)
```

| Station | What it does |
|---|---|
| `interviewing` | Facts are the agent's to look up, decisions are the owner's. Questions come in rounds with a recommended answer each, scenarios and populations before parameters. A one-sentence change is designed in the conversation and built; anything larger becomes a spec with its decided trade-offs and one verification step chosen for the claim the change makes. |
| `spike` | Interviewing's branch for a question whose answer is a number: run in scratch under a run id, and the number returns to the spec as a decided trade-off. |
| `ticketing` | Spec to tickets with blocking edges and a check each, published to the tracker: GitHub issues, or `docs/plans/*-tickets.md` when there is no GitHub remote. |
| `implementing` | Dispatches the tracker's frontier to fresh implementers in their own worktrees, spec-reviews each ticket, and merges it onto one integration branch (or a pull request per ticket when the owner reviews each landing). Held questions are reconciled against the spec and reach the owner as amendments, once per phase. Needs Orca. |
| `reviewing` | One review of the whole branch on three axes (Spec, Standards, Attack). Every finding leaves with one disposition (fix now, needs decision, defer, drop), and the needs-decision items reach the owner at one checkpoint per branch. Also the entrance for findings that arrive from elsewhere. |
| `landing` | Runs the project's checks, merges or opens the pull request with the review ledger, closes the tickets and cleans the worktree and its branches, local and remote. |

What reaches the owner is defined once, in
`skills/ticketing/references/tracker.md`: a question is the owner's when its
answer departs from what the spec decided, sets exposure the spec never set,
or cannot be undone by one commit. Everything else is a default the agent
takes and records.

## The rest of the set

| Skill | Role |
|---|---|
| `pragmatic-testing` | Where tests earn their place: public API, core logic, FFI, bug fixes. Crosses every station. |
| `domain-modeling` | The project's domain language; keeps `CONTEXT.md` a glossary and writes ADRs. |
| `codebase-design` | Module, interface, depth, seam, adapter, and the deletion test. |
| `diagnosing-bugs` | Refuses to theorise until a command goes red on this bug. User-invoked. |
| `diagnosing-unexpected-reboot` | Forensics for a host that rebooted or died with no warning, where a power loss cannot be re-run. Ships a read-only sweep script that needs no root. |
| `improve-codebase-architecture` | Scans for deepening candidates and ranks them. User-invoked. |
| `research` | Investigates a question against primary sources and files the findings in the repository. |
| `resolving-merge-conflicts` | Takes over when a merge stops. |
| `using-git-worktrees` | Makes sure work starts in an isolated workspace. |
| `handoff` | Carries work into a new session in its own worktree, which this session starts through Orca as its child. Needs Orca. |
| `browser-iteration` | Visual iteration in a real browser. |
| `maintaining-project-docs` | Where each document lives and which event rewrites it. Ships templates, a scaffold script and a document shape linter. |
| `explainer` | Someone else's research (a paper, a repository, executed notebooks, a model, a backtest), run or checked first, then explained as an interactive page with an offline copy. Writes Traditional Chinese by design. |
| `change-report` | Finished work as a plain-language report page on the same template. Writes Traditional Chinese by design. |
| `nt-contributing` | A contribution to NautilusTrader upstream from request to an approval package. Specific to that project; kept as a worked example of binding the loop to one repository's rules. |
| `orient` | The map over the set and its five flows (build, diagnose, review, maintain, setup). User-invoked. |
| `triage` | A sitting over the tracker: verify each item against the code and move it to the state that says what happens next. User-invoked. |
| `retro` | Reads a session back and proposes the smallest change to the environment, or the line to delete. User-invoked. |
| `writing-great-skills` | The vocabulary for editing these skills. User-invoked. |

A model-invoked skill's description is charged on every turn; a user-invoked
one costs nothing until it is typed. `./scripts/audit.sh` prints the split and
the bill: 19 model-invoked, 6 user-invoked, about 1,240 tokens of
descriptions per turn.

## The hooks

A skill says what to do; a hook holds a session to it. One of these exists
because the rule was already in a skill and was not followed: a round of
parallel tickets left its merged worktrees on disk until the disk was almost full.
They run in Claude Code, Antigravity, OMP and OpenCode 2, on every project of
the machine. Each rule is one script, and `hooks/adapters/` holds one file per
harness that turns its events into that script's input.

| Hook | What it does | Runs in |
|---|---|---|
| `session_note.py` | Tells a session its role in an Orca Run. Past 50% of the model's context window it reminds the session to propose a `handoff` before a new main task; past 80% it tells the session once to ask you whether to hand off, or a worker to report. A model `context-windows.toml` does not record gets neither. | all four |
| `no-long-sleep.py` | Refuses a foreground `sleep` over 60 s in a main session, which would hold its turn open and keep messages from other sessions out. | all four |
| a project's own `scripts/doc-lint.py` | After a file is written and when a turn ends, hands the model what the project's doc-lint finds. | Antigravity, OMP and OpenCode 2; Claude Code runs it from the project's own `.claude/settings.json`, which `scaffold-docs.sh` writes |
| `merged-worktrees.py` | After a `git merge` or `cherry-pick`, names the session's own merged subagent worktrees, and refuses a new subagent while one is left. It names them and deletes nothing. | Claude Code |

`install.sh` puts them into every harness whose directory it finds and says
which it skipped. It changes only entries that resolve into this repository,
so other tools' hooks in the same files and directories stay as they are.

| Harness | What `install.sh` adds |
|---|---|
| Claude Code | links under `~/.claude/hooks/`, registrations in `~/.claude/settings.json` |
| Antigravity | the group `cy-skills` in `~/.gemini/config/hooks.json` |
| OMP | the link `~/.omp/agent/extensions/cy-skills-hooks.ts` |
| OpenCode 2 | the link `~/.config/opencode/plugins/cy-skills-hooks.js` |

## Install

```bash
git clone https://github.com/Martingale42/cy-skills.git
cd cy-skills
./install.sh                    # symlink every skill into ~/.claude, ~/.codex, ~/.agents, install the hooks
./install.sh --all              # the same, creating the directories that are missing
./install.sh --no-hooks         # skills alone
./install.sh ~/.claude/skills   # one target only, no hooks
./install.sh --copy             # copy instead of symlinking
./install.sh --uninstall        # remove the links into this clone and the hooks' registrations
```

The script links each skill under the name in its frontmatter and skips any
entry of the same name it did not create, unless `--force` is given. Install
is a symlink, so an edit in the clone changes every agent at once.

Installing the hooks edits two files that other tools write too,
`~/.claude/settings.json` and `~/.gemini/config/hooks.json`: the
registrations are merged in beside whatever is there, and each file as it was
is kept next to it under its name plus `.before-cy-skills`. The hooks run
through [`uv`](https://docs.astral.sh/uv/); without it the skills install and
the hooks do not. Running the script again changes nothing.

What the set assumes from its surroundings:

- An agent harness with skills, subagents and git worktrees. No skill names
  a harness's tool: each says what it needs in one sentence and points at
  `skills/handoff/references/harness.md`, which holds the commands for
  Claude Code, Antigravity, OMP and OpenCode 2.
- [Orca](https://github.com/stablyai/orca) for `handoff` and `implementing`.
  `handoff` starts its next session as an Orca child, and `implementing`
  coordinates one Orca Run of implementer, reviewer and merger workers.
  Outside Orca both stop with one sentence. The tag `ccd-last-supported`
  marks the last commit whose two skills run in Claude Code Desktop.
- A roster of your own, `~/.agents/roster.toml`, saying which harness, model
  and effort each tier of work takes; the harness reference gives its shape
  under "Pick a tier from the roster". Without one, every role runs in the
  coordinator's own harness.
- `git`, and `gh` for projects whose tracker is GitHub issues. The Python
  scripts run through `uv`.
- `orient` is user-invoked, so nothing reaches it unless the user's global
  instruction file tells the agent it exists. One line there is enough.
- Some skills refer to "the owner's global agent file" for house rules such
  as naming and explanation style. Without one, those references are inert.

## How a change to a skill is checked

A skill is prose that steers an agent, so reading an edit does not show what
it does. These are the checks this repository holds, and what each covers.

| Check | What it shows | Where |
|---|---|---|
| Structure | Seven checks in one command: no skill missing from the map, no reference to a retired skill, one path convention, the vocabulary skills reachable from a real caller, every reference to a user-invoked skill says whose hop it is, every bundled reference file named by a pointer, no harness tool name outside the harness reference. | `scripts/verify-design.sh` |
| Hooks | What each hook refuses and lets through in each of the four harnesses, and that the installer keeps other tools' entries, can run twice and can be undone, each in a temporary home directory. The OMP and OpenCode 2 tests need `bun` or `node` and are skipped without one. | `tests/` |
| Resident cost | Invocation mode per skill and the description bytes charged per turn. | `scripts/audit.sh` |
| Behaviour benchmark | Old skill text against new on scripted scenarios. Each run gets a fresh copy of a scratch repository and only the path of the `SKILL.md` under test; mechanical items are checked by script, judgement items by a separate grader against a fixed rubric with quoted evidence. Three runs per variant. | `docs/measurements/2026-09-18-spine-pruning-benchmark.md`, `docs/measurements/2026-10-06-sdd-ready-scheduling.md` |
| Field audit | What the skills did in real use, counted from session transcripts, git histories and issues: which skills fire, where review findings go, which questions implementers send back and why. Two audits; each led to a redesign recorded in the changelog. | `docs/measurements/2026-10-22-harness-audit.md`, `docs/measurements/2026-11-01-pipeline-audit.md` |
| Usage | Skill calls, slash commands and subagent types since a date, and the fixed tokens a session carries before its first word. | `scripts/skill-usage.py`, `scripts/measure-overhead.py` |

The limits of that evidence:

- The two behaviour benchmarks cover the four spine skills of the earlier
  design and one scheduling rule. Those skills were later replaced by the
  six stations, which have field audits behind them but no benchmark of the
  same kind. Not every skill has been benchmarked.
- Three runs per cell. A difference of one run is not evidence, and the
  records say so.
- The run scripts, rubrics and raw transcripts lived in session scratch
  space and were not kept. The records describe the method and the results;
  there is no runnable benchmark harness in this repository.
- The field audits were measured on private projects. Their public copies
  generalise the project names and domain detail and keep every count.
- Each change to a station since the redesign was specified as a ticket with
  a check, usually a fresh subagent given the revised text and a recorded
  case. The ticket format is in `skills/ticketing/references/tracker.md`;
  this repository's own tickets are kept in a private tracker.

`CHANGELOG.md` is the history of the set. The repository was published as a
snapshot, so the commit ids cited in the changelog and the measurement
records refer to a private history.

## Provenance and licence

Both upstream sets are MIT-licensed. Their licence texts are
`LICENSE.superpowers` and `LICENSE.mattpocock`, and `NOTICE.md` lists which
files derive from which.

- **[obra/superpowers](https://github.com/obra/superpowers)** (Jesse
  Vincent): `using-git-worktrees`, three references under `diagnosing-bugs`,
  one under `writing-great-skills`, and the original design, plan and execute
  spine that the stations replaced.
- **[mattpocock/skills](https://github.com/mattpocock/skills)** (Matt
  Pocock): `codebase-design`, `domain-modeling`, `diagnosing-bugs`,
  `improve-codebase-architecture`, `research`, `resolving-merge-conflicts`,
  `writing-great-skills`, and the shapes that `interviewing`, `ticketing`,
  `implementing`, `reviewing`, `triage`, `retro` and `handoff` were rebuilt
  on.
- Written here: the current text of those seven rebuilt skills, `spike`,
  `landing`, `orient`, `browser-iteration`, `maintaining-project-docs`,
  `explainer`, `change-report`, `diagnosing-unexpected-reboot`,
  `nt-contributing` and the hooks. `pragmatic-testing` was written in a fork of
  superpowers, where it replaced the test-driven-development skill.

The material written here is MIT-licensed as well: see `LICENSE`.
