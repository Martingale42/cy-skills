# The tracker

Where open work lives, the states an item moves through, and the shape of a
ticket an agent can pick up unattended. The reason for having a tracker at
all: a list nobody reads back is not a tracker.

## Issues or files

Open work goes to GitHub issues when the repository has a GitHub remote that
`gh` can reach: `git remote -v` names a `github.com` URL and `gh auth status`
passes. Otherwise it goes to files under `docs/plans/`, and the moment the
files are written, ask the owner whether to open them as issues and delete the
files.

Why issues first: an issue carries blocking edges, a state label and closure as
native fields, so the frontier is a query, closing is one action, and a
blocker that closes is visible from every ticket it gated. A file can only
imitate those in text, and the text drifts. Files are the fallback for a
repository that has no reachable GitHub remote, not a quieter alternative.

On GitHub:

- One issue per ticket, published blockers first so that every blocking edge
  names a real issue number. Use the repository's blocking relationship where
  it has one; where it does not, a `Blocked by` section lists the issue
  numbers.
- The five state names below are the label strings, one state label per
  issue. Create a missing label, a state or the `unseen` tag below, with
  `gh label create <name>` rather than inventing a local synonym; `wontfix`
  already exists in a new repository.
- The landing commit or PR body says `Resolves #N`, so closure needs no
  second action.
- The frontier: `gh issue list --label ready-for-agent --state open`, keeping
  the issues whose blockers are closed or already merged on the integration
  branch.

On files, the form is the last section of this file.

A spec is not a ticket and carries no state. It stays one committed file,
`docs/plans/YYYY-MM-DD-<topic>-design.md`, the copy the reviewer reads, so
there is never a second one to drift from it. On GitHub it is recorded by one
parent issue with no state label whose body links that path; the tickets cut
from it are its sub-issues, or name it under a `Parent` line. With files, the
ticket file's first line names the spec's path, or, for tickets that came
from no spec (a one-time pass over an older list), their source.

## The five states

An item carries exactly one state at a time. A new item that is not yet a
brief starts in `needs-triage`.

| State | What it means | Who moves an item into it |
|---|---|---|
| `needs-triage` | Logged, not yet evaluated: the claim has not been checked against the code and no brief exists. | Whoever defers work: a review finding with the defer disposition, a question parked during an interview, a row carried over from an older list. |
| `needs-info` | The claim cannot be verified or specified without something that is not in the repository: a reproduction, a dataset, a run, a reporter's answer. The notes say what was established and what is missing. | The triage sitting, after trying to verify. The item returns to `needs-triage` when the missing piece arrives. |
| `needs-decision` | The next move is the owner's: the answer does what one commit does not undo (changes the money or risk a live order carries from what was decided, or sets an order's exposure where the spec set none: its size, notional or leverage, a position or loss limit, whether it is sent at all; uses a write-capable key; deletes data; moves a published or parity-checked output others rely on; changes a layout, a schema or a contract a reader or another repository relies on, or a policy another repository owns; sets the project's direction), changes the reason under a decided trade-off, or has two options the owner could plausibly split on rather than one every implementer would take, since those are decided with whoever bears them. A choice that only sends fewer or smaller orders adds no exposure and stays a default. A spec rule that cannot be built as written is not this state by itself: when every way to build it keeps the decided trade-off and one commit undoes the choice (a signature, a field a type lacks, a key's spelling, a sentence another section contradicts), the agent takes the way it would defend, corrects the spec in the same commit, and writes the choice where the work is recorded with the section it corrected, so the owner reverses it from there instead of being asked for it; a wrong spelling put to the owner costs a round-trip and comes back as the same spelling. Any other choice is not this state either, even when it is already built and the agent would rather be confirmed: it is taken, with its reason written where the work is recorded. The item names the options and a recommended answer with its reason. | The agent moves an item in; only the owner's answer moves it out, recorded by whoever applies it. The list is carried to one batched checkpoint, not raised one by one. |
| `ready-for-agent` | A durable brief with its check is attached; an implementer with no other context can start. | The triage sitting once the claim is verified and the brief written, or ticketing directly, since a ticket cut from an approved spec is born in this state. |
| `wontfix` | Will not be done. The ticket closes and its reason lives in an out-of-scope note, so the same request returns to the note instead of to a fresh debate. | The owner decides; the agent proposes with the reason written out. An item that turns out already implemented also closes here, pointing at where the behaviour lives, with no out-of-scope note. |

A blocker is cleared for the frontier the moment its ticket is on the
integration branch with its check green; the tracker records the closure when
that branch lands (`Resolves #N` in the landing commit or PR body; a Status
line flipped to `closed @<short sha>` in a commit on the branch that lands). The frontier at any
moment is the set of `ready-for-agent` tickets whose blockers are all cleared;
implementing dispatches from it and nothing else.

## Owner actions

An owner action is a step only the owner can perform: a command that needs
sudo or a credential the agent does not hold, a payment, a click in a
console. It is not a decision and has no options, so the `needs-decision`
test does not apply to it. It carries the exact command or step, where it
lives (a file and line, or inline), what it unblocks (a ticket, or a
verification step that runs after landing), and the check the agent will
run to confirm it was done. Every path in it names a checkout that still
exists when the owner reads it, since a merge removes the worktree the
report was written in. One an implementer reports that matters only after
landing holds nothing: it is written on its ticket where the closure is
recorded, and `landing` delivers it with the pending step, since its check
needs the code on the base. The reason: an action put as a question gets
options it does not have, and its command stays where the owner never
looks.

It reaches the owner verbatim, command and location, in the text of the
reply itself, since tool results, files, subagent reports and the next-step
box are not what the owner sees. Once the owner reports it done, the agent
runs the check it names, which answers whether it ran.

## The unseen tag

One tag rides beside the state. `unseen` marks a ticket raised by a reviewer's
scenario or reading that no run has hit: its only evidence is the review, so
its Seen in names no run. A run is the work meeting the mechanism for real (a
session using it, an implementer's report, a recorded case), not a reviewer
tracing the text. On GitHub the tag is a label beside the state label; in the
file form it follows the state on the Status line. The reason: a ticket with no
run behind it costs the review its fix calls for, and that review raises more
of its kind, so rounds cut from such tickets feed on review output rather than
on what the work met.

An unseen ticket is not triaged on its own, nor counted into a cluster or a
next round. Whoever hits it in a run adds the run to its Seen in and drops the
tag, and from then on it is triaged like any item; the owner naming one drops
the tag the same way, since the owner has chosen to spend the review it calls
for. Once a round has exercised the mechanism it describes, a triage sitting
sweeps the unseen tickets: those the round hit drop the tag the same way, and
those it could have hit and did not go to the owner as `wontfix` or keep, a
kept one staying unseen. A ticket carries the tag only while it is
`needs-triage` or `needs-info`: whoever moves it to any other state, after a
run, at a sweep or because the owner named it, drops the tag in the same edit,
so the frontier test needs no second rule for it.

## The brief

A ticket in `ready-for-agent` is a contract an implementer works from without
the conversation that produced it. It holds, in this order:

- **Title**: one observable behaviour, stated as what the system does, not as
  the layer touched.
- **Behaviour**: when X, the system does Y. For a bug, what happens now and
  what should happen instead. Edge cases and failure semantics only where they
  change a result.
- **Slice**, for a ticket cut from a spec: in one line, each view of the
  spec's structure it implements by the view's name, and the edges, states or
  rows by theirs, so the implementer reads where its seam sits in the whole
  instead of rebuilding the whole from prose; "none" for a view the spec
  says the change lacks, and "no views drawn" for a spec without them, since
  only the first says the structure was considered.
- **Check**: what the implementer runs and what passing looks like, concrete
  enough that done is not a judgment call.
- **Blocked by**: the tickets that gate this one, or "none".
- **Out of scope**: the adjacent change that looks related and is not this
  ticket's, so the implementer does not pick it up by accident.

Durable across renames: the brief may wait weeks while the code moves under
it, so it describes interfaces, types and behaviour rather than file paths,
line numbers or code. One exception is a decision a spike pinned more precisely
than prose can (a schema, a state machine, a type shape): inline the
decision-rich part and say it came from the spike. The other is a document
section the ticket owns, named by its document and heading text rather than
a section number, since a heading survives the renumbering a number does
not.

A deferred review finding enters `needs-triage` in the same shape minus the
check: title, behaviour as observed and as expected, blocked by, out of
scope, plus **Seen in**: the review round, the commit under review, and any
run that already hit it, since the `unseen` tag above turns on that line. A
finding no run has hit carries the tag. The check is written when triage
verifies the claim and moves it to `ready-for-agent`.

The example below is in the file form; on GitHub the title is the issue title
and the state is a label.

```markdown
### Ticket 3: Truncated descriptions end on a word boundary

**Status:** ready-for-agent

**Behaviour:** a description longer than the limit is cut at the last word
boundary before the limit and ends in an ellipsis. Shorter descriptions pass
through unchanged.

**Check:** the loader's test suite gains a case for a description over the
limit and one under it; both pass.

**Blocked by:** 1.

**Out of scope:** the limit's value; multi-line descriptions.
```

## The file form

When the tracker is files, one file holds one set of tickets on one topic:
`docs/plans/YYYY-MM-DD-<topic>-tickets.md`, numbered from 1 in dependency
order, blockers first. The plan files already under `docs/plans/` have this
shape; the ticket file adds the Status line and drops what a brief does not
carry. The same file takes the topic's deferred findings as new numbered
tickets, so the work and what the review deferred from it stay together.

Each ticket is a `### Ticket N: <title>` heading followed by the brief, with
`**Status:**` as its first line holding one of the five states or
`closed @<short sha>`, the state followed by `, unseen` when the ticket
carries the tag (`**Status:** needs-triage, unseen`). A `needs-decision`
ticket carries `**Options:**` and `**Recommended:**` where a brief has its
check, since the check is written once the owner has chosen. A `wontfix`
ticket keeps its Status line and a one-line reason under it, pointing at
its out-of-scope heading when it has one. A blocker in another file is written as the file's path
plus the ticket number. The file is committed like any other document under
`docs/plans/`, so an implementer in another clone sees it, and a ticket closes
when the branch commit that flips its Status line lands, the way `Resolves #N`
closes an issue.

The frontier reads from the files without opening every ticket:

```bash
grep -nE '^(### Ticket|\*\*Status:\*\*)' docs/plans/*-tickets.md
```

The tag comes after the state, so the grep returns tagged lines too and the
state is still the line's first word. A ticket is on the frontier when its
own line says `ready-for-agent` and every ticket its `Blocked by` names says
`closed` or is already merged on the integration branch.

Once the file is written, the question to the owner is one sentence: "The
tracker is files because `<remote>` is not a GitHub remote `gh` can reach;
open these N tickets as issues and delete the file, or keep the file?" A yes
publishes them blockers first as above and deletes the file in the same
commit.
