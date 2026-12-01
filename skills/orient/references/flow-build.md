# Flow: an idea to build

Starting situation: you have an idea and nothing exists yet — a feature, a
refactor, a new tool, a research round.

Start in `interviewing`. Facts are its to find, from the code, the docs and
the tracker; decisions are yours. It puts the decisions to you in rounds, each
one only once everything it depends on is answered, each with the answer it
would pick and why, so agreeing costs a word. It sizes the change first, and
the size decides how much paper follows:

- **Nothing is being built yet.** You want a plan, a decision or a half-formed
  thought stress-tested. The interview is the deliverable: it runs until no
  decision is open, states them in the conversation, and stops. If it lands
  on something worth building, it says so and carries on as below.
- **The whole diff fits in one sentence.** The conversation is the design:
  the sentence and the check that shows it worked, your word on it, the
  change made in that session and handed straight to `landing`.
- **Anything else gets a spec** in `docs/plans/`, including a small diff
  that claims something a reviewer would check (it reproduces the reference,
  behaviour is unchanged). The section that matters most downstream is
  **decided trade-offs**: every choice a reviewer could otherwise report as a
  defect, with its reason. The spec also names one verification step, chosen
  from the options `interviewing` lists with what each is for and what it
  costs, so a soak or a freeze appears only where the change calls for one.

A question on the frontier whose answer is a number (does this method
reproduce, does a library version change the output, how long does the full
run take) goes to `spike`: a scratch run under a run id, whose number returns
into decided trade-offs and whose code stays in scratch unless production
needs the same computation. The interview ends when you approve the spec and
it is recorded in the tracker.

`ticketing` cuts the approved spec into tickets: each one observable
behaviour with its own check, blocked by another only when it needs that
one's behaviour to exist, so the open frontier is always readable. You see
the cut once as one list. The tickets go to GitHub issues when the repository
has a GitHub remote `gh` can reach, and to files under `docs/plans/`
otherwise.

`implementing` runs the whole set without checking in between tickets: an
integration branch, a fresh implementer per ready ticket in its own worktree
(`using-git-worktrees`), a spec review per ticket asking only whether the
diff does what the ticket says, and a merger that builds the whole workspace
after each merge. Choices one commit can undo take the default and are
recorded in the commit body; deviations from the spec, money and anything
irreversible are held and reach you in one batch at the phase boundary.
There is no per-ticket quality review, because quality is reviewed once, on
the whole branch.

`reviewing` is that review: three axes on the whole branch, every finding
routed by its disposition, one checkpoint for you, a ledger of outcomes. The
detail is `flow-review`.

`landing` runs the project's checks and shows their output, reads what
"accepted" means from the spec's verification step (there is no second
ceremony), merges or opens the PR with the review ledger in its body, closes
the tickets and cleans the worktree. `maintaining-project-docs` runs on the
branch first, so the CHANGELOG line travels with the merge. If the merge
stops on conflicts, `resolving-merge-conflicts` resolves them and hands back;
it is a detour inside landing, not a stop on the route. After the merge,
`change-report` is offered for the times the work deserves a readable record,
and `handoff` starts the next round in a session of its own.

One skill runs across the whole route rather than at one point in it:
`pragmatic-testing` decides where tests earn their place as the work
proceeds; a ticket's check names its tier, so the implementer reads the
decision instead of making it again.

Two references sharpen whichever step you are on. `codebase-design` is the
vocabulary the spec's interfaces section names its seams in (module,
interface, seam, adapter), and the same vocabulary the review reads them
with. `domain-modeling` settles a term used two ways, or records as an ADR a
choice that is hard to reverse later.
