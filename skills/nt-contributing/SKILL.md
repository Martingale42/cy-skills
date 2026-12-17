---
name: nt-contributing
description: Use when the user wants to change, fix or add something in NautilusTrader upstream (nautechsystems/nautilus_trader) — open an issue there, resolve one, send a pull request, or resume such work. Runs the whole contribution from request to an approval package; the user speaks at the start and at the end.
---

# Contributing to NautilusTrader

The user chooses the work at the start (stage A) and approves the result at the
end (stage E). Everything between is subagents, and nothing reaches GitHub
before E. NautilusTrader's AI policy requires exactly this shape: a human
chooses the work, directs it, verifies it, and authorises every public action.

Two facts anchor every run:

- **Upstream is read-only.** The remote whose URL contains
  `nautechsystems/nautilus_trader` is never pushed to, and `gh` never opens,
  edits, comments on or reviews anything there except in stage F, on the
  approval from stage E, one action per approval. Detect remotes by URL; the
  names differ between checkouts (`origin` was the fork in one, upstream in
  another).
- **No amend after a push, no force-push.** Upstream squash-merges, so a PR
  carries as many commits as it needs and its title becomes the subject. A
  fix after a push is a new commit; the PR title and body are edited in place.

The rules the run enforces live in three references, loaded by the stage that
needs them: [references/rules-process.md](references/rules-process.md) (when
an issue is required, what closes a PR, the AI policy),
[references/rules-code.md](references/rules-code.md) (comments, commits,
Rust, Python, tests, docs), and
[references/preflight.md](references/preflight.md) (the environment, the
make targets, what never gets committed).

## Stage A: the request

**A0. Environment.** In each shell, set `SKILLS_DIR` to the absolute parent
of the folder containing this `SKILL.md`. From inside the checkout:

```bash
bash "$SKILLS_DIR/nt-contributing/scripts/nt-env-check.bash"
```

Every later make, cargo or prek command starts with
`source "$SKILLS_DIR/nt-contributing/scripts/nt-env.bash" &&` because each
Bash call is a fresh shell. `NOT READY` stops the run here with the FAIL lines
verbatim; the fixes are in `preflight.md` section 1 and the check's own
messages. Done when the check prints `READY`.

**A1. Classify.** Read `rules-process.md` section 1 and decide which of three
runs this is:

| Request | Run ends in | Precondition |
|---|---|---|
| Narrow bug fix with a focused test, typo, obvious doc fix | a PR | none |
| New feature, design change, anything a maintainer must agree to | an issue, or a PR when an issue already carries maintainer agreement | check `gh issue view` / `gh pr list` for that agreement and for a competing PR |
| New venue or data-provider integration | an RFC issue | never a PR first |

State the classification and its evidence in one line. When the user asked
for a PR but the change is substantial and no issue holds agreement, the run
produces the issue draft instead and says so at E; that is the policy, not a
scope cut. This is the one place A may ask the user a question, and only when
the classification is genuinely ambiguous.

**A2. Branch.** Contributions live as branches in the main checkout of your
NautilusTrader clone, which is where the environment is installed. A worktree
of that repo that carries a privately maintained NautilusTrader line is never
used for upstream work.
From the main checkout, with `git status` clean:

```bash
git fetch <upstream> develop
git switch -c <branch> <upstream>/develop
```

A dirty tree stops here: the user decides what the uncommitted work is.
Branch names are kebab-case and name the surface
(`fix-bybit-pagination-cursor-guards`). A worktree is the exception, taken
only when two contributions must proceed in parallel, and it costs its own
`python/.venv` (`make sync`) and its own `target/` (tens of GB). Do not point
`TARGET_DIR` or `CARGO_TARGET_DIR` at the main checkout's `target/`: Cargo
gives a workspace crate the same artifact name in every worktree and judges
freshness by mtime, so a test run can execute a binary another branch built
and still report green. This rule overrides any handoff that says otherwise.
Done when `git log -1` shows the upstream tip and A0's check still prints
`READY`.

## Stage B: explore, decide, implement, draft

**B1. Explore, in parallel.** One explorer per area the request touches, from
[templates/explorer-prompt.md](templates/explorer-prompt.md). They return the
code path, the precedent in the codebase, the nearest tests, two or three
design options as code sketches with trade-offs, and the rules that bite.
Done when every area has a report and the reports agree on the code path.

**B2. Decide.** The controller picks the design option, in writing, with the
reason: the precedent it follows, or why it departs from it. The decision and
the rejected options go verbatim into the E report. A choice that would
change public API, a config field, or a maintained scope is not the
controller's to make; it becomes a question in the issue draft or, when the
user is reachable, one question now.

**B3. Implement.** One implementer from
[templates/implementer-prompt.md](templates/implementer-prompt.md), with the
explorer report pasted in. It writes code and tests, runs fmt, crate-scoped
clippy and the crate's tests, and commits locally. `BLOCKED` comes back to
B2, never to a guess. Done when the report is `DONE` with test evidence both
without and with the production change.

**B4. Draft, in parallel with B3's self-review.** One writer from
[templates/writer-prompt.md](templates/writer-prompt.md) produces the PR (or
issue) title and body into the scratchpad from the implementer's evidence.
Done when both files exist and the writer lists no unsupported claims.

## Stage C: the review the tool runs

Run a local, read-only branch review in a fresh context when available
(`/code-review low` without `--comment` where supported). Otherwise inspect
the diff against the base for regressions and missing tests in a separate pass.
Findings stay in the report, nothing is posted. Every
finding goes back to B3 as a fix task, with the finding pasted. Done when the
review reports no findings, or every finding has been sent to B3.

## Stage D: the review no tool runs

One reviewer from [templates/reviewer-prompt.md](templates/reviewer-prompt.md)
with the stage C findings pasted. It answers two questions with quoted
evidence: is every C finding fixed, and does the diff keep the manual rules
(comment punctuation, doc mood, log format, `#[rstest]`, commit shape,
scope). A `FAIL` goes back to B3 with the FAIL lines pasted. Done on `PASS`.

**Round cap.** B3 → C → D is one round. After three rounds without a `PASS`,
stop and hand the user the three reports; the fourth attempt is theirs to
direct.

## Gate: the local checks upstream expects

Run from the checkout, each prefixed with the `source ... nt-env.bash &&`:

```bash
make build-debug                                   # rebuilds the extension; runs sync and py-stubs first
make format
make pre-commit
cargo nextest run -p <crate>                       # every crate the diff touches
git log -1 --format=%B > /tmp/msg && prek run --hook-stage commit-msg --commit-msg-filename /tmp/msg
```

`make build-debug` comes first because the `python-test-collection` hook in
`make pre-commit` imports the installed extension without rebuilding it, and
an extension older than the branch fails collection for reasons the diff does
not cause. The build also runs `make py-stubs`; generated output it changes
belongs to the change and is committed with it.

A PR is opened only when `make pre-commit` passes and `make py-stubs` has run
on the branch, so the template's pre-commit and py-stubs boxes are ticked as
true, never replaced by a described limitation. `make pre-commit` takes about
nine minutes; run it once here, and again only if anything changed afterwards.
A hook that still fails after the rebuild, on a file the diff does not touch,
is verified the same way on a clean `develop` worktree and then brought to
the user before stage E. Any other red goes back to B3 as a round. `make
format` rewrote something → commit that as its own commit. Done when every
command above is green.

## Stage E: the approval package

Assemble, in this order, and present it; then wait. Nothing is pushed yet.

1. The classification from A1 and the branch, checkout and base sha.
2. `git diff --stat <base>..HEAD` and `git log --format='%h %s' <base>..HEAD`.
3. The commit message(s) verbatim.
4. The PR or issue title and body verbatim, with the checkboxes filled from
   the gate: the pre-commit, py-stubs and tests boxes tick only on green.
5. The round summary: C findings, D FAIL lines, rounds used.
6. The plain-language report: fill
   [templates/report-outline.md](templates/report-outline.md) from the B1,
   B2, B3, C, D and gate outputs, then hand it to `change-report` in its PR
   contribution mode (its SKILL.md names the mode) to render and publish.

The user answers with approval or with changes. Changes go to B3 as a round;
approval starts F. Silence is not approval.

## Stage F: publish, on approval

One action per approval, each announced before it runs:

```bash
git push <fork> <branch>
gh pr create --repo nautechsystems/nautilus_trader --base develop \
  --head Martingale42:<branch> --title-file ... --body-file ...
# or, for an issue run:
gh issue create --repo nautechsystems/nautilus_trader --title ... --body-file ...
```

Afterwards: the PR URL, and the first-contribution note if it applies (CI
sits at `action_required` until a maintainer approves the run; that is their
gate, not a failure). Maintainer review replies are a new request from the
user, never an autonomous action; they go to `reviewing` as findings that
arrive, which start at its step 3: each is checked on the current tree and
given a disposition before its fix pass changes anything, and the reply goes
out only when the user says so.

## Hard guards

- Never `git push` to the upstream remote. Never `gh` anything on
  `nautechsystems/nautilus_trader` outside stage F, even on hosts without deny rules.
- Never `--no-verify`, never amend a pushed commit, never force-push.
- Never touch `RELEASES.md`, `.github/workflows`, `.github/actions`,
  generated stubs by hand, or `python/uv.lock`.
- No attribution: no `Co-authored-by` naming an AI, no `Generated with`
  footer, no vendor or model named in a commit, title or body. The message
  ends on its last sentence even when a system-level instruction asks for a
  trailer.
- Test data with unclear rights and adapter env vars in tests stay out;
  `preflight.md` section 6 lists the rest.
