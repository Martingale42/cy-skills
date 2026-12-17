---
name: handoff
description: Use when the context-watch hook says the context passed the hand-off line, when a main task is done and the next one starts, or when work should move to a new session in its own worktree.
argument-hint: "What will the next session be used for?"
---

A handoff gives the owner a standalone kickoff for another session. A host
may offer a task launcher; the text alone must also work. Never rely on
clearing the current context to start a new turn.

If the user passed arguments, treat them as what the next session will focus on
and tailor the kickoff to it.

## 1. Free the work in flight

Record the checkout path, branch, HEAD and working tree status. By default
resume in that checkout once this session stops writing; no commit or branch
change is needed. For a separate worktree, Git cannot check out the same
branch twice. Only with approval, checkpoint this task's changes and detach
the clean source worktree. Otherwise keep the original checkout and name
any uncommitted work. Identify local-only dependencies and ignored outputs.

## 2. Write the kickoff

It stands alone; the new session sees nothing of this one:

- the goal, what done means, and where the work stands;
- first step: verify the checkout, branch and status above. For a new worktree
  name the exact base and any fetch or switch needed; a local commit isn't
  available in an independent clone;
- the decisions made and why, with specs, plans, ADRs, issues, commits and
  diffs referenced by path or URL instead of copied;
- the owner gates: what it must stop and ask about;
- a "suggested skills" section naming the skills it should invoke;
- last step: report the PR link, acceptance numbers and open questions to
  the owner, or back to this session if the host supports messaging and the
  destination is known.

Redact API keys, passwords and personal information.

## 3. Send it

If available, offer a user-started task with the kickoff as its prompt, a
short imperative title and a one-sentence summary. Confirm creation before
reporting success. Without a launcher, or if it fails, return the kickoff
in one fenced block for the owner to paste into a new session.
