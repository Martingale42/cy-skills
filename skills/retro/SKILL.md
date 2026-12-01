---
name: retro
description: Retrospective on a session or round — reads its primary sources and proposes the smallest change to the environment, or the line to delete.
disable-model-invocation: true
---

# Retro

The owner has asked for a retrospective: a round ended, or the process itself
hurt. The output is a set of proposals to change the agent's **environment**
(the files, checks and pointers an agent works inside) so the next run goes
better, with the owner deciding which land. This is the steering files'
pruning loop: it removes as readily as it adds, because a skill set edited
only by addition after each incident grows into sediment nobody reads back.

## Steps

1. **Read the primary sources** of the session the owner names (the current
   one when they name none). The transcript lives under
   `~/.claude/projects/<slug>/<session-id>.jsonl`, where the slug is the
   working directory's path with every `/` and `.` turned into `-`; each
   line is one JSON
   event, and `user` and `assistant` events carry the turns, tool calls and
   tool results. Read with it the branch diff, the commits and the review
   ledger (the findings and what became of each). Memory of the session is a
   summary that already dropped the detail, so a friction point counts once
   you can cite where it happened and what it cost: the turns spent, the tool
   calls repeated, the rule argued with, the wrong thing merged. Done when
   every friction point has a citation and a cost.

2. **Classify each friction point** before thinking about a fix. The class
   decides where the change lives, and misfiling is how a one-off incident
   becomes a universal rule:

   - **Mechanical**: a fixed pattern a script can decide without reading
     intent (a banned flag, an import shape, a subject line's form, a file
     that only ever grows). Becomes a **deterministic check**: a linter rule,
     a pre-commit hook, a CI job, a `PreToolUse` hook in the relevant
     `settings.json`. Read the repository's existing check command first (its
     lint and test scripts, its pre-commit config, its CI workflow); a check
     that exists but is unwired or silently broken is the finding, and a
     repository with no check at all is one too.
   - **Judgment**: several valid answers, context decides (consistency across
     files, whether a name says what the value is, whether an abstraction is
     speculative). Becomes a **reviewer standard**: a line in the
     repository's documented rules that `reviewing`'s Standards axis reads.
     The reviewer gets a diff and no exploration, so it carries standards
     better than the implementer, who is already under context pressure.
   - **Hard to find**: the agent took many turns to locate a file, a
     dependency or a fact. Becomes a **navigation pointer**: one line in the
     repository's `CLAUDE.md`, or a skill description, naming where the thing
     is and when to reach for it. Pointers are what a `CLAUDE.md` is for; a
     rule in it is a sign the rule has no better home yet.
   - **No-op or sediment**: an instruction in a steering file (a skill, a
     `CLAUDE.md`, a memory file) that the agent already obeys by default, that
     a tool now enforces, or that describes a world that has changed. Becomes
     a **deletion**. The test for each line: would removing it cause a
     mistake; is a tool already enforcing it; does it change behaviour at all.

   An expensive tool call repeated through the session, or a fact the agent
   could not reach (a server's logs, a read-only view of a service), is an
   environment change too: a script for the first, access for the second.

   Done when each friction point carries one class and the reason it is that
   class.

3. **Scope the proposal to the failure.** Write the smallest instruction that
   addresses what was observed, placed where only the situations that showed
   the failure will meet it. Name the situations the proposal would also
   fire on; if it fires on work that never showed the failure, narrow it
   until it does not, or move it to a per-situation home (an option in a
   reference the spec picks from, a check in the one repository that needs
   it) rather than a section every design carries. A rule that applies to
   everything is the failure this loop exists to catch, and the question
   "does this apply here?" asked on every later run is its cost.

   The instruction goes in the steering file; the incident that produced it
   goes in the commit body, so the skill stays short and the history keeps
   the story. Done when each proposal names its file, its text, and the
   situations it fires on.

4. **Give each proposal its check.** A change to a skill is checked by
   running the skill on the recorded scenario with a fresh subagent that
   sees only the skill and the scenario, before and after the change, and
   comparing the process taken. The method is in `writing-great-skills`
   (user-invoked, so that hop is the owner's; the method's file,
   `~/.claude/skills/writing-great-skills/testing-skills-with-subagents.md`,
   reads as plain reference).
   A deterministic check is checked by running it against the incident's
   input and watching it fail there and pass on a clean one. Done when each
   proposal states the scenario it must pass.

5. **Present to the owner in severity order**, by cost: a wrong merge or a
   false "accepted" outranks turns wasted, which outrank tokens. Each entry
   gives the friction point with its citation, the class, the change and its
   file, the scenario that checks it, and the incident line for the commit
   body. Proposals the owner accepts become tickets in the repository's
   tracker (`~/.claude/skills/ticketing/references/tracker.md` for the
   rule), one per proposal, so an implementer can take one without this
   conversation. Done when every friction point from step 1 has a proposal
   or a written reason it needs none.
