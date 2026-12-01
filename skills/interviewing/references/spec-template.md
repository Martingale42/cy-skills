# Spec template

Copy the sections below into `docs/plans/YYYY-MM-DD-<topic>-design.md` and
fill them. Each section is sized to what the change needs: a sentence where a
sentence settles it, a table where there are several of a kind. Decided
trade-offs and Verification are always present; Failure semantics is present
only when a failure changes a result. The text under each heading below says
what the section holds and is replaced, not kept.

---

# <Topic> design

**Status:** draft | approved <date>. **Tracker:** <issue or file path>.
**Spikes:** <run ids, or none>. **Compile:** <the scratch crate's path,
and its field trace's count of rows, compile lines and key lookups; or
none>.

## Problem

The observed failure or the roadmap item this round addresses, where it was
seen, and what done looks like from the owner's side. One round, one problem:
a second problem found on the way becomes a tracker item, not a section here.

## Files and interfaces

The modules touched and, for each, the interface change: which seam it sits
at (an existing one preferred, the highest one that works), what moves behind
it, what a caller must know (invariants, ordering, error modes, configuration).
Written in `codebase-design` vocabulary. Paths are as of today; the tickets cut
from this spec describe behaviour, not paths.

Beside the prose, draw the structure the change has, since a reader who
rebuilds state, flow and ownership from sentences finds two that contradict
only by building, while a drawn edge or a table row shows it on sight. Three
views, each present when the change has that structure and sized to it:

- **Lifecycle**, where a process starts, restarts, switches mode, or freezes
  and releases: each piece of state, who writes and who reads it, what
  survives a crash and what crosses the switch; a release (tag, rerun,
  publish, record) is drawn as its steps in order.
- **Producer → consumer**, where fields or messages pass between modules: one
  row per field with its producer, its cadence (once per market at open, per
  onset, every second), the key it is held per (coin, market, token) and its
  consumer. Fields that share all four may share a row; a type assembled from
  several messages is broken into its fields, since the field whose source
  is left out of a row is the one an implementer stops on.
- **Data flow**, where one part's output is another part's input (a run
  directory a later stage reads, a type one module returns and another
  takes): each artefact and the stages that write and read it, so who
  consumes an output is an edge rather than an inference.

A view the change has no structure for is omitted with a line that says so
("No restart or mode switch."), one line for all three when none applies, so
the reader knows it was considered and a short spec stays short. Notation by
default: mermaid for lifecycle and data flow, since the hosting renders it
and its source diffs as text; a table for producer → consumer, since every
row has the same columns; ascii only for a shape mermaid cannot draw. Reread
the prose against the views before approval: a sentence a view contradicts
is fixed then, because catching it is what the view is for.

Every claim here about what already exists, a view's row or edge the
change finds rather than creates or a rule in the prose, carries its status
as `interviewing`'s step 2 sets it: `verified` with the lookup that read it,
so a reviewer can rerun it, or `inferred` with the lookup that would settle
it, so the implementer knows which claim to check before building on it, or
`pending <ref>` for a fact about another repository that holds only once a
named tag, branch or ticket exists. A rule of the design is a claim too when
the dependency behaving otherwise would make it false, so a sentence that
says what a library call returns, what a writer does with an existing file
or what a reader sees across a rename carries a status like any fact.
For a fact about this environment (what this host or a container reaches,
what is installed, what a port answers) the lookup is a command run from
where the fact holds, and for an external interface or library it is the
document or source read; a pattern in another repository, or a reading of
its files, says what holds there and is `inferred` here. A table carries it
in a Status column, a mermaid edge in its label, a sentence in a
parenthesis after the claim.

## Out of scope

Each adjacent change that looks like part of this round and is not, with the
one-line reason, so the reviewer and the next request find the answer here.

## Decided trade-offs

The section the reviewer reads before judging the diff. Every choice a reviewer
could otherwise report as a defect, one entry each: the choice, what it gives
up, and why. Among them:

- a parity range or tolerance, and the reference it is measured against
- an approximation chosen over the exact method
- logic carried over unchanged from a notebook, a paper or another
  repository, and what it still owes on the way in (names, docstrings, a test
  that the output did not change), and whether in this round or a later one
- a spike's answer: the question, the number, the reading it met, the run id
  and the pins it ran under
- an owner's "keep as is" from an earlier review, so it is not raised again

## Failure semantics

Only the failures whose handling changes a result someone reads: what
happens, what the caller or the downstream consumer sees, and why that way. A
failure that only has to surface as an error is covered by the project's
conventions and is left out.

## Verification

One end-to-end step, chosen from `verification.md`: which option, why this one
for this change, and what passing looks like, written before the run (the
command or the observation, the tolerance or the window and its derivation).
At landing, "accepted" means this step passed.
