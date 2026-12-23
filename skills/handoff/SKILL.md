---
name: handoff
description: Use when a hook says the context passed the hand-off line, when a main task is done and the next one starts, or when work should move to a new session in its own worktree.
argument-hint: "What will the next session be used for?"
---

A handoff carries work into a new session in its own worktree, which this
session starts through Orca as its child. Never clear this session to continue
in it: a cleared session starts no turn on its own.

If `ORCA_CLI_COMMAND` is unset, stop here with one sentence saying that handoff
needs Orca and this session runs outside it.

The commands are in [references/harness.md](references/harness.md); each step
below names the section it needs.

If the user passed arguments, treat them as what the next session will focus on
and tailor the kickoff to it.

## 1. Free the work in flight

The new worktree starts from the default branch and sees nothing of this one.
In the worktree that holds the branch, which may not be this session's own,
commit what is in flight (a WIP commit is fine), then `git switch --detach`:
worktrees share branches, and git refuses to check out a branch another
worktree holds. What git cannot carry, such as a running stack or files under
an ignored path, the kickoff names by absolute path.

## 2. Write the kickoff

It stands alone; the new session sees nothing of this one:

- the goal, what done means, and where the work stands;
- first step: `git fetch`, then `git switch <branch>` for work in flight, or
  `git switch -c <new-branch> origin/<base-branch>` for new work, naming the
  base explicitly;
- the decisions made and why, with specs, plans, ADRs, issues, commits and
  diffs referenced by path or URL instead of copied;
- if this session coordinates a Run ("Learn your role"), the Run's id and the
  command that takes the Run over ("Coordinate a Run"), written out in full;
- the owner gates: what it must stop and ask about;
- a "suggested skills" section naming the skills it should invoke;
- last step: "When done, report to `orca_session_id:<this session's id>` the
  way `~/.claude/skills/handoff/references/harness.md`, 'Message another
  session', says: the PR link, the acceptance numbers, the open questions. If
  that fails, report to the owner directly." Fill in the id from "Learn your
  own session id".

Redact API keys, passwords and personal information.

## 3. Start the session

Settle the harness, model and effort by the first case that holds:

1. **The owner named a model or an effort**, in asking for the hand-off or in
   answering the hook's question at 80% of the context: use what they named, on
   the harness they named, or else on this session's own if it lists the model,
   or else on the one that does. With only an effort named, keep this session's
   model; with only a model named, leave the effort out.
2. **This session coordinates a Run and the owner answered that question yes**:
   use this session's own harness, model and effort ("Learn your own harness,
   model and effort"), so the Run stays on the model the owner picked for it.
3. **The next session will coordinate a Run**: use one of the roster's
   orchestrator entries ("Pick a tier from the roster"). If the owner started
   this hand-off, ask them which in one question ("Ask the owner a question"):
   the entries in file order, each with the fields it has, the first marked as
   recommended. Otherwise, as after their yes at 80%, or with only one entry,
   take the first without asking.
4. **Anything else**: use the tier that fits the work, from the same section.

Then start a child session on it, with the kickoff as its prompt ("Start a
child session"). Keep the kickoff file outside every worktree, where it cannot
block a worktree's removal.

Done when the command's result says the kickoff arrived. Tell the user the new
session's worktree and harness; this session's part ends there.
