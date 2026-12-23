# Worktree cleanup

Reached from step 7 of `landing` once `WORKTREE_PATH`
names the worktree holding `<feature-branch>`.

**Provenance decides who removes it.** `using-git-worktrees` leaves a marker,
`created-by`, in the worktree's admin directory when it creates one. A path
prefix is not proof: a harness may use `.worktrees/` too, and removing its
workspace deletes its work.

```bash
[ -n "$WORKTREE_PATH" ] || { echo "WORKTREE_PATH empty — re-run the lookup"; exit 1; }
[ -f "$(git -C "$WORKTREE_PATH" rev-parse --absolute-git-dir)/created-by" ] \
  || { echo "no marker: $WORKTREE_PATH belongs to the host environment — hand it back first"; exit 0; }
```

**With the marker, we own cleanup.** Substitute the path you just read;
`$WORKTREE_PATH` does not survive into a later tool call, and `git -C ""` means
*stay put* — it would clean the main repo and report success.

```bash
cd "$(git -C "$(git rev-parse --git-common-dir)/.." rev-parse --show-toplevel)"
git -C "$WORKTREE_PATH" clean -fdX  # -X, not -x: clears what git already ignores
                                    # — the artifacts the step 2 checks left, which
                                    # block the removal — and keeps everything else
git worktree remove "$WORKTREE_PATH"
git worktree prune  # Self-healing: clean up any stale registrations
rmdir "$(dirname "$WORKTREE_PATH")" 2>/dev/null || true  # an emptied .worktrees/ goes with it;
                                                          # rmdir refuses anything that still holds files
```

`remove` still refusing after that means a file the merge did not take: a tracked
one modified, or an untracked one never committed — a `.env`, a scratch file. Show
it and stop. Both `--force` and `clean -x` would delete it instead.

**Without the marker:** the host environment made this workspace, and
removing it while its session is live pulls it out from under that session.
Hand it back first: ask the user to hand it back, or remove the worktree
with the command in `~/.claude/skills/handoff/references/harness.md`
("Create and remove a worktree") once they agree to that session by name.
Then re-run `git worktree list`:

- **Gone:** the host removed it.
- **Still there, local session:** the host kept it because it holds
  uncommitted changes. Discarding them is the user's call; stop here.
- **Still there, remote session** (the session list says whether it is
  remote, per "Message another session" in the harness reference): the host's
  cleanup reaches only the computer the app runs on.
  Remove it yourself with the **With the marker** block; `remove` refusing
  means uncommitted work, so show it and stop.

When the workspace is this session's own, the list above does not apply:
archiving it ends the conversation mid-flow. Leave it, finish the remaining
steps, and close the report by asking the user to archive this session; on a
remote host, add that the worktree and branch then need `git worktree remove`
and `git branch -d` from another session.
