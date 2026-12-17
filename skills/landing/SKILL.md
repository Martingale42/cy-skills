---
name: landing
description: Land a reviewed branch. Run the project's checks, merge or open the PR with the review ledger, close its tickets and clean its worktree. Use when reviewing hands over, or when the user says "merge", "open a PR", "ship it", or asks what to do with a branch.
---

# Landing

Put a reviewed branch where it belongs, with its evidence, its tickets closed
and its workspace gone. Landing adds no review and no acceptance of its own:
the checks are the project's, the ledger is `reviewing`'s, and "accepted"
means the spec's verification step passed. Anything more would be a second
ceremony that measures what the spec already chose how to measure.

**Evidence.** Every claim in the PR body, the merge commit or the report to
the owner cites output read in this turn: a command run now (the checks,
the verification step's command, `git log`, a subagent's diff rather than its
account), or a recorded run's output together with the command that shows it
still describes the tip. A claim that cites no command is the author's belief, and the reader
of a merge commit cannot tell the two apart.

## Steps

1. **Find the branch, its worktree, its base and its spec.** Look the
   worktree up by branch, which answers the same from any directory:

   ```bash
   WORKTREE_PATH=$(git worktree list --porcelain \
     | awk -v b="refs/heads/<branch>" \
           '/^worktree /{n++; p=substr($0,10)} /^branch /{if(n>1 && substr($0,8)==b) print p}')
   ```

   The first record is always the main checkout, so it is skipped. Empty
   means the branch is not in a linked worktree: checked out in the main
   checkout, or already cleaned. The base is the
   branch it split from (`git merge-base HEAD main`, or ask when that is
   unclear). Find the spec the way
   `~/.claude/skills/ticketing/references/tracker.md` records one, and the
   tickets the branch delivers. Take the ledger `reviewing` wrote: its
   `## Review` section, from the open PR or as handed over. Unless
   `reviewing`'s hand-off brings you here, read the ledger's
   held-for-the-owner lines and the tracker's `needs-decision` items that
   name this pull request: one that questions code this branch carries
   stops you, named to the owner, until its tracker item is closed (the
   issue, or its Status line on this branch or on the base), since
   `reviewing` hands over only once none is open and landing puts on the
   base what nobody agreed; a held line whose item cannot be found stops
   you the same way. A branch with a spec and no ledger goes to
   `reviewing` first, unless it carries only spec and Status-line commits;
   a one-sentence change agreed in conversation has no spec and lands with
   that sentence and its check in place of both. A detached HEAD has no
   branch to merge: it is the host's
   workspace, pushed as a new branch for a PR only when the owner asks, and
   left for the host to clean. Done when the worktree path (or its absence),
   base, spec path or agreed sentence, tickets and ledger are known.

2. **Run the project's checks** in the branch's worktree: the commands its
   agent file (AGENTS.md, CLAUDE.md) lists, its test suite, linters and
   pre-commit hooks. These are the deterministic layer; landing runs them
   and shows them rather than restating what they enforce. A failure is
   fixed on the branch before anything else happens. Done when every check
   passes with its output in this turn.

3. **Read what "accepted" means here.** The spec's Verification section
   names one step and what passing looks like.

   - **The step runs before landing** (a deterministic rerun, a run once with
     a sanity check): cite its passing output and the commit it ran on.
     When a commit since then changes what the step exercises
     (`git diff --stat <run-sha>..HEAD -- <the paths it reads>` is
     non-empty, as after a review fix), run it again on the tip, since the
     pass described other code. Commits that touch only docs, the spec or
     Status lines, step 5's included, leave the pass standing.
   - **The step runs only after deploy** (a soak, the log sweep that reads
     it): the code lands now, and "code complete, <step> pending", with
     the step named in the spec's own words, goes into the landing body,
     the report and, through `maintaining-project-docs`, the project's
     ROADMAP where it keeps one. The spec stays as approved, since a spec
     carries no state; on GitHub its parent issue stays open until the
     step passes. The tickets still close, because they describe code and
     the code is complete.
   - **A one-sentence change**: the agreed check is the step.

   A part of the step only the owner can perform (a deploy or a run that
   needs sudo) is written as an owner action, the shape
   `~/.claude/skills/ticketing/references/tracker.md` defines, and reaches
   the owner as that file says, together with any action an implementer
   wrote on a ticket for after landing. One the step needs before landing holds
   the merge until its check passes, since a merge before it lands code
   whose step never ran. The spec settled which case applies when it was
   approved, so no question here goes back to the owner. Done when the
   step has passed with cited output, or its pending sentence is written
   for step 5.

4. **Choose the route.** The repository decides the common case:

   - **The owner's own repository with a GitHub remote `gh` can reach**
     (`gh repo view --json owner -q .owner.login` matches
     `gh api user -q .login`): open a PR.
   - **No GitHub remote** (a local bare path, or none): merge locally.
   - **Someone else's repository**: a PR there speaks for the owner in
     public, so it opens only when the owner asks. `nt-contributing` drives
     that case for NautilusTrader and stops at its approval package; for
     any other, say the branch is ready and ask.

   A landing the owner names in this session wins over the rule. Keeping the
   branch aside or discarding it happens only on the owner's word; a discard
   first lists the branch, its commits and its worktree, and waits for an
   explicit confirmation, since nothing brings them back.

   Done when
   the route is named with the fact that chose it (the remote URL, the two
   logins, the owner's words).

5. **Write the landing text.** First run `maintaining-project-docs` on the
   branch, so the doc rewrites and the CHANGELOG line travel with the merge
   instead of trailing it. Then write the body, for the PR or the merge
   commit:

   - what changed and why, in a few lines;
   - the checks and the verification step, with the output each cites, or
     the pending sentence from step 3;
   - the `## Review` ledger as `reviewing` wrote it;
   - closure per the tracker: `Resolves #N` for each issue the branch
     delivers, or, for files, each ticket's Status line flipped to
     `closed @<short sha>` (the commit that delivered it) in a commit on the
     branch, so the closure travels with the merge.

   Done when the docs commit is on the branch (or `maintaining-project-docs`
   matched no row), every delivered ticket has its closure, and every claim
   in the body cites this turn's output.

6. **Merge, or open the PR.**

   **Local merge**, from the main checkout, with a merge commit so the
   history keeps the branch's commits and the body has somewhere to live:

   ```bash
   cd "$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)"
   git checkout <base>
   # pull only when the base tracks a remote, or a local-only repository strands the merge
   if git rev-parse --symbolic-full-name '@{u}' >/dev/null 2>&1; then git pull; fi
   git merge --no-ff <branch> -F <body-file>
   ```

   Then run the step 2 checks on the merged result, here in the main
   checkout. When the base tracks a remote, push it.

   If the merge stops on conflicts, `resolving-merge-conflicts` takes over:
   it resolves and runs the project's checks. Finish the merge with
   `git commit -F <body-file>`, which keeps the ledger and both parents
   without the conflict list git would append to the message. When a resolved file is one the
   verification step exercises, run the step again on the merged result,
   since its pass described the code before the resolution. Then return here
   for step 7.

   **PR**: `git push -u origin <branch>`, then `gh pr create` with the
   step 5 body. Turn on the PR monitor where the harness has one, and watch
   CI in the background (`gh pr checks <n> --watch --fail-fast`, noting
   `gh pr view <n> --json headRefOid -q .headRefOid` first) so the session
   stays free. Merging waits for the owner's authorization in this session
   ("green, then merge"); with it and CI green,
   `gh pr merge <n> --merge --match-head-commit <sha>`, so a push after the
   watch began makes it refuse. Without it, report CI's result and wait;
   the worktree stays, because CI and review fixes land there.

   Done when the merge commit is on the base with the checks passing on it,
   or the PR is open with CI's result reported.

7. **Clean up** once the branch has merged, by either route, or on a
   confirmed discard. Re-run the step 1 lookup; when `WORKTREE_PATH` is
   non-empty, read [references/worktree-cleanup.md](references/worktree-cleanup.md)
   and follow it, since whether this session may remove the worktree depends
   on who created it. Anything under an ignored path that the landing text
   cites as evidence (a run's output directory) goes with the worktree, so
   copy it to the main checkout first. When the branch is checked out in the
   main checkout itself, check out the base there first. Then
   `git branch -d <branch>`, or `-D` for a discard, and delete on the remote
   the branch and every ticket branch of its set that is still there. An open
   PR, or a branch kept aside, keeps both. Done when the worktree is removed
   or handed back per the reference, and the branch is deleted in both places.

8. **Report and offer what comes next.** Tell the owner the route, the
   evidence, the verification status in the spec's words, each owner
   action still pending before or after the merge, delivered as
   `tracker.md` says, and how many
   tickets the review deferred with how many of them are `unseen` (the tag
   in `tracker.md`). After a merge, offer `change-report` in one line; for
   a PR left open, the same offer once. When tickets remain on the
   frontier or the next round is known, `handoff` starts it in a session
   of its own; unseen tickets are not one. Done when the report is sent
   with each claim citing this turn's output.
