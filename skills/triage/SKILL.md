---
name: triage
description: The owner's sitting over the tracker. Show what needs attention, verify each claim against the code, and move it to needs-info, needs-decision, ready-for-agent or wontfix.
disable-model-invocation: true
---

Run only when the user explicitly requests this skill, not on an automatic hand-off.

# Triage

Triage is the sitting that moves deferred work through the tracker's states.
The tracker itself, its five states and the shape of a brief are defined once,
in `../ticketing/references/tracker.md`; read that file first
and work from it. This skill adds only what it leaves to the sitting: how an
item is shown, verified and moved, where a rejection's reason is kept, the
signal that opens an architecture round, the sweep of unseen tickets, and the
one-time pass over an older list.

Why a sitting at all: a list that is only appended to is never read back, so
the work deferred into it returns as a fresh finding at the next review, and
the owner decides the same question twice. Triage is the read-back, and every
item leaves it in a state that says what happens next.

A sitting starts from what the owner asks for: an overview opens "Show what
needs attention", a named item opens "Triage one item", an outright state
change is the shortcut at the end of that section, a sweep opens "The unseen
sweep", and an older list opens "The one-time pass".

## Show what needs attention

Query the tracker (`gh issue list` with the state labels, or the Status-line
grep in the tracker reference when the tracker is files) and present, oldest
first:

1. `needs-triage`: logged, not yet evaluated.
2. `needs-info` where the missing piece has since arrived: a reply, a dataset
   now in the repository, a run that exists.
3. `needs-decision`: the owner's batch.

Below the three, the tickets that carry the tracker reference's `unseen` tag,
whatever their state, as a group of their own and in none of the three. The
group carries no recommendation to brief: an unseen ticket waits for a run or
for a sweep the owner asks for.

A count per group and one line per item; the owner picks. Done when every
unseen ticket is in the unseen group, and every other `needs-triage` and
`needs-decision` item, and every `needs-info` item whose missing piece has
arrived, appears in its group.

## Triage one item

1. **Gather what exists.** Read the item in full, including notes from an
   earlier sitting, so a question already answered is not asked again. Read
   the out-of-scope note (below) and name any heading this item resembles,
   matching on the concept rather than the words: a prior rejection settles
   the item unless the owner reconsiders. Done when you can say what is
   claimed, what was established before, and whether it was rejected before.

2. **Verify the claim against the code.** Before any brief, notes or
   recommendation is written, find the code path the item is about and check
   what it does now: run the reproduction or the relevant test for a bug or a
   review finding; search by concept for a requested behaviour, since it may
   already exist under another name. Report one of three results: holds, with
   the code path; does not hold, with what the code does instead; cannot
   tell, with what is missing. Why first: a deferred finding was graded in a
   review round against a tree that has since moved, so some are resolved by
   other work and some were never true, and a brief written on an unverified
   claim sends an implementer to fix what is not broken. Done when the report
   names the code path or the missing piece.

3. **Recommend a state, with the reason, and wait for the owner.** The
   verification result and the kind of item pick the state:

   - The behaviour already exists: `wontfix` as the tracker reference says.
     A claim that does not hold closes the same way, pointing at what the
     code does instead, since nothing was rejected.
   - Cannot tell: `needs-info`, each missing piece specific enough that
     whoever supplies it knows when they are done.
   - Holds, and doing it passes the test in the tracker reference's
     `needs-decision` row: `needs-decision`. A correction that moves a
     checked number is still the owner's call, because the people
     downstream of that number decided on the old one.
   - Holds, and the fix is a behaviour an implementer can be told:
     `ready-for-agent`, with the brief in the tracker reference's shape,
     check included. When the expected behaviour is not yet settled enough
     to write that brief, the item needs an interview, and `interviewing`
     runs it before the brief is written.
   - The owner rejects it: `wontfix`, with the reason in the out-of-scope
     note.

   Done when the owner has agreed a state or named another.

4. **Apply the outcome.** Set the one state (label or Status line), attach
   what the state requires (brief, notes, the reason and its note), close
   what closes. Done when the item carries exactly one state and the
   artefact that state promises.

When the owner says "move #42 to ready-for-agent" outright, confirm in one
line what will change and apply it; the sitting is theirs to shortcut. A move
to `ready-for-agent` without a brief is the one case to ask about, because the
state promises an implementer can start with no other context.

## The out-of-scope note

Rejections live in one file, `docs/plans/out-of-scope.md`, one heading per
rejected concept. Under each heading: what was asked, the decision, the reason,
and the items that asked for it. On GitHub the closing comment links to the
heading; with a file tracker the `wontfix` ticket's one-line reason points at
it. One file rather than a note per concept because the note is read at the
start of every sitting, and a single file gets opened where a directory of
one-paragraph files does not.

The reason is written to still hold next year: the project's scope, a
technical constraint, a trade-off chosen instead. "Not now" is a deferral, not
a rejection, so the note does not grow: the item goes to `needs-decision` with
its verification result kept and the condition that would reopen it written
beside it, and it returns to the owner's batch when that condition is met.
When the owner reconsiders a concept, mark its heading reconsidered with the
date rather than deleting it, since closed issues link to it; the item that
prompted it then goes through triage like any other.

## The architecture-round signal

Several refactor-type items on one module are a symptom, not a list of tasks:
each one fixes a corner of a module whose interface is too shallow for its
implementation, and briefing them one by one deepens nothing. When the sitting
sees such a cluster outside the unseen group, report it as one entry to the
owner: the module, the items in it, and the recommendation to open an
architecture round rather than brief them separately. That round is
`improve-codebase-architecture`, which is user-invoked, so the hop is the
owner's to make; the skill cannot start it. The clustered items go to
`needs-decision` as one question, open the round or brief them one by one, and
stay there until the owner answers. A round that runs ends in a spec whose
tickets supersede them.

## The unseen sweep

When the owner asks for a sweep, take the unseen tickets one at a time and read
the runs (sessions, implementer reports, recorded cases) since each was raised
or last kept, less those its keep names, for the mechanism it describes. A run
that hit it goes into its Seen in, the tag drops, and the item goes through
"Triage one item". Runs that exercised the mechanism and did not hit it make
the ticket the owner's: recommend `wontfix` or keep, naming those runs. A
`wontfix` closes pointing at them with no out-of-scope note, as a claim that
does not hold does, since nothing was rejected and a later run that hits it
must not meet a rejection; that run reopens it at `needs-triage` with the run
in its Seen in. A keep is written on the ticket with the sweep's date and the
runs it weighed, so the next sweep reads only the runs it has not weighed and
the owner is not asked the same question twice. A ticket whose mechanism no run
has exercised yet stays as it is, since the sweep has nothing to judge it by.
Done when every unseen ticket is promoted, has the owner's answer applied, or
is named as not yet exercised.

## The one-time pass over an older list

A repository that kept an append-only list (`BACKLOG.md` or its equivalent)
before it had a tracker gets one pass, after which open work lives only in the
tracker. Each row is triaged as above: verified against the code first, then
moved. Rows that turn out done close with the pointer to where the behaviour
lives; rows whose reason to exist left with a skill, a gate or a component
that no longer exists close as `wontfix` with that reason, and when that
component was removed by a decision, the decision gets its out-of-scope
heading so the request does not return; the rest become
tickets in the state the verification earned. A design question parked in the
list is checked against the stations that now exist, since a question written
before the current workflow may already be answered by it; one that is still
open becomes a `needs-decision` item with the options written out.

When the pass is complete the list is deleted in the commit that ends the
pass, and that commit's body records each row closed without a ticket (the
row, its closure and where the behaviour lives), since the deleted file was
its only other record. The tracker's own state fields, labels or Status lines, are the index of open
work, and a second index drifts from the first within a few rounds. Done when
every row has a ticket or a recorded closure and the file is gone.
