---
name: handoff
description: Use when the context-watch hook says the context passed the hand-off line, when a main task is done and the next one starts, or when work should move to a new session in its own worktree.
argument-hint: "What will the next session be used for?"
---

A handoff carries work into a new session in its own worktree, started from a
task chip the user clicks. Never clear this session to continue in it: a
cleared session starts no turn on its own, and one whose PR has merged is
archived the moment it goes idle.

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
- the owner gates: what it must stop and ask about;
- a "suggested skills" section naming the skills it should invoke;
- last step: "When done, find the session titled '<this session's title>' with
  ListAgents and report via SendMessage: the PR link, the acceptance numbers,
  the open questions. If it is no longer listed, report to the owner
  directly." The title comes from `mcp__ccd_session_mgmt__get_session` with
  `session_id: "self"`.

Redact API keys, passwords and personal information.

## 3. Send it

Call `mcp__ccd_session__spawn_task` with the kickoff as its prompt, a short
imperative title and a one-sentence tldr, then tell the user the chip is
ready. The user starts it with one click; this session's part ends there.
