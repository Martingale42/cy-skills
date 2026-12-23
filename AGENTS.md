# cy-skills — Agent Instructions

## What this is

The agent skills its maintainer's machines load, assembled from a
superpowers subset, a mattpocock subset, and locally-written ones, then edited
enough that upstream sync is no longer wanted. `~/.claude/skills/*`,
`~/.codex/skills/*` and `~/.agents/skills/*` symlink here.

## Commands

```bash
./install.sh                    # symlink every skills/* into ~/.claude/skills, ~/.codex/skills,
                                # ~/.agents/skills; install the hooks for Claude Code,
                                # Antigravity, OMP and OpenCode 2, skipping an absent one
./install.sh --uninstall        # remove only the links and registrations that resolve
                                # into this repo
./install.sh ~/.claude/skills   # one target, no hooks

./scripts/audit.sh              # invocation mode + per-turn resident cost of the set
./scripts/verify-design.sh      # no orphans, no dangling refs, one path convention,
                                # vocabulary layer reachable — exits non-zero on any
uvx pytest tests                # the hooks and install.sh, in temporary home directories
```

The skills have no build or test step; the Markdown is the deliverable. Validate a skill
edit by dispatching subagents against it — see the `writing-great-skills` skill.

## Architecture

One directory per skill under `skills/`, each with a `SKILL.md` and optionally
`references/` (loaded on demand via a context pointer) or `scripts/`. There is no
build step — the Markdown is the deliverable. `install.sh` resolves each skill's
name from its frontmatter, not its directory name.

`hooks/` holds the hooks that enforce what the skills only say, in four
harnesses. The scripts at its top level decide: `session_note.py` the lines a
session is told, `no-long-sleep.py` the refusal, and a project's own
`scripts/doc-lint.py` its findings. One file per harness in `hooks/adapters/`
turns that harness's events into their input and their answer into its output
shape, so a rule is written once. `merged-worktrees.py` is Claude Code's alone.

`install.sh` puts each adapter where its harness reads it. Claude Code gets
links under `~/.claude/hooks/` and registrations in `~/.claude/settings.json`;
Antigravity one group, `cy-skills`, in `~/.gemini/config/hooks.json`; OMP the
link `~/.omp/agent/extensions/cy-skills-hooks.ts`; OpenCode 2 the link
`~/.config/opencode/plugins/cy-skills-hooks.js`. `hooks/hooks.json` holds the
event, matcher and timeout of each registration, and
`scripts/register-hooks.py` merges them into the two files beside what other
tools keep there. An entry is ours when the script it runs resolves into this
repository, and the installer changes no other. A hook another tool needs (a
terminal's, an app's) stays with that tool.

The set has a spine of stations: `interviewing` → `ticketing` →
`implementing` → `reviewing` → `landing`, with `spike` as interviewing's branch
for a question whose answer is a number and `pragmatic-testing` crossing all
of it. The tracker vocabulary the stations share (issues or files, the five
states, the brief) is defined once in `skills/ticketing/references/tracker.md`;
other skills point at it rather than restate it.

Five flows name the routes through the set, cut by starting situation. They live
in `skills/orient/`: `SKILL.md` is the map — which route fits, and the skill to
start at — and `references/flow-{build,diagnose,review,maintain,setup}.md` carry
one route each, loaded only when that branch is taken. `orient` is user-invoked
and is what `~/.claude/CLAUDE.md` points at. A flow is guidance, not a harness:
skills carry their own hand-offs inline, so the route works whether or not
anyone opens the map.

## Project-specific conventions

- **Invocation is the load-bearing decision.** `disable-model-invocation: true`
  means only a human can fire the skill — *no other skill can reach it either*.
  The spine above, `interviewing` through `landing` with `spike`, is an
  automatic hand-off chain, so every station stays model-invoked. Only leaves
  of the graph can be user-invoked, as `triage` and `retro` are.
- **A description is charged every turn.** Model-invoked descriptions sit in the
  window on every request; the body only loads when the skill fires. Edit
  descriptions with that asymmetry in mind — triggers earn their place, identity
  statements do not.
- **A `references/` file exists only if a context pointer names it.** Wording of
  the pointer, not its target, decides whether the agent reaches it.
- **A harness tool name lives in `skills/handoff/references/harness.md` and
  nowhere else.** A skill says what it needs in one generic sentence and
  points there, so the same text works in every harness.
- **`orient/SKILL.md` is bounded by structure, not line count.** It holds one
  paragraph on what a flow is, one section per flow, the tool list, and the note
  about user-invoked hops — nothing else. Anything that wants to be longer
  belongs in a `references/flow-*.md`. A line budget just gets stale and then
  gets argued with.
- Skill authoring vocabulary — context load, duplication, sediment, no-op,
  leading words — lives in the `writing-great-skills` skill.

## Gotchas

- **A hook edited here is live in every session of four harnesses at once.**
  Its scripts are reached through the same symlinks as the skills and start
  anew on each event, and a registration `install.sh` adds acts in the Claude
  Code sessions already running. Run the tests before merging: a hook that
  refuses wrongly stops every project.
- **A hook script deleted or renamed leaves its installed link dangling,** and
  a registered command that cannot open its script refuses the prompt or tool
  call it is registered on, in every Claude Code session. Run
  `./install.sh --uninstall` in the main checkout before such a merge and
  `./install.sh` after it. A later `./install.sh` also drops a registration
  whose link into this repo no longer resolves, but the refusals last until
  it runs.
- **Doc-lint is installed two ways.** In Claude Code it is the project's own
  registration in `.claude/settings.json`, written by
  `skills/maintaining-project-docs/scripts/scaffold-docs.sh`, and `install.sh`
  adds none. In the other three harnesses the adapters run the project's
  `scripts/doc-lint.py --from-hook` with an input they build in Claude Code's
  shape, so changing what that branch of `templates/doc-lint.template.py`
  reads means changing three adapters; their tests fail on a drift.
- Install is a **symlink**, so editing here changes every loaded agent
  immediately. No staging buffer.
- **A skill edited in a worktree is tested by its worktree path.**
  The installed path, `~/.claude/skills/<name>` or its `~/.codex` and
  `~/.agents` twin, resolves to the main checkout, so a subagent told to
  follow `~/.claude/skills/<name>/SKILL.md` reads the old text;
  give it the absolute path inside the worktree.
- **Run `./install.sh` from the main checkout, never from a worktree.** Links
  resolve to wherever the script sits, so from a worktree it skips every
  existing link as "not ours" and points new skills into a directory that gets
  cleaned away. Merge first, then install.
- **`grep -r` does not follow symlinks.** Auditing the call graph from
  an installed skills directory such as `~/.claude/skills` with `-r` silently
  reports zero references for everything.
  Use `grep -R`, or run it against this repo directly.
- Before flipping any skill to user-invoked, check nothing reaches it:
  `grep -RlwF <name> skills/ | grep -v "^skills/<name>/"`.
- `verify-design.sh` rejects retired skill names as whole words, except
  `prototype` and `simplify`, which are ordinary English and match only
  backticked (`prototype`, `/simplify`). Retiring another name that is also
  a common word needs the same treatment, or prose fails the check.
- `maintaining-project-docs` carries `templates/` and `scripts/scaffold-docs.sh`
  beside its `SKILL.md`, and the script resolves templates as `../templates`
  relative to itself. Keep those three together if the directory ever moves.
  This repo is its only copy — the standalone repo it came from is gone.
- Installing either upstream set beside this one overwrites this repo's links,
  since several skills keep their upstream names. `NOTICE.md` lists which.

## Lifecycle docs

`CHANGELOG.md`. There is no `BACKLOG.md`: open work lives in a tracker the
maintainer keeps outside this repository, in the file shape
`skills/ticketing/references/tracker.md` defines. Measurement records live in
`docs/measurements/`, one dated file per benchmark or audit. ROADMAP/AUDIT
would still be ceremony at this size; add them when the first one has
something real to hold.
