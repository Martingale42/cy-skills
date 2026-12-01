---
name: ticketing
description: Cut an approved spec into tickets with blocking edges and publish them to the tracker. Use when interviewing hands over an approved spec, or the user asks to break a spec down into tickets.
---

# Ticketing

Cut an approved spec into tickets that an implementer with no other context
can pick up, and publish them where the open frontier can be read. Whether
tickets become issues or files, the five states, the brief each ticket
follows, the file form and the frontier query are defined in
`references/tracker.md`; read it first, since every step below writes into
its shapes.

The input is a spec that `interviewing` wrote and the owner approved. Without
one, the work starts at `interviewing`, because a ticket inherits its
decisions from the spec and has nowhere else to get them.

## Steps

1. **Read the spec and the code at its seams.** Out of the spec: every
   behaviour it asks for; Files and interfaces, whose seams the cut follows;
   Out of scope; each entry under Decided trade-offs (a parity range, logic
   carried over and what it still owes, a spike's answer with its run id);
   Failure semantics, where present; and the Verification step. Then read the code at the seams it names,
   enough to see whether the change would land easily there or needs the
   ground reshaped first, and the project's documents beside them for each
   section the change edits or leaves untrue. Done when you can list every
   behaviour, trade-off, failure entry, document section and the
   verification step, each as something a ticket will have to carry.

2. **Cut the tickets.** Each ticket is a tracer bullet: one observable
   behaviour cut narrow through every layer it needs, verifiable on its own,
   small enough for one fresh implementer's context. Write each in the brief
   shape `references/tracker.md` gives, its Slice read off the views in the
   spec's Files and interfaces. The spec's paths stay in the spec, and the
   ticket names the spec as its parent.

   A ticket is blocked by another only when it needs that one's behaviour or
   interface to exist; every other pair runs side by side. The frontier
   `implementing` dispatches from is these edges, so a missing one lets two
   implementers race on the same ground and a needless one serialises the
   run.

   - **Prefactor first.** When the code would make the change awkward, the
     reshaping is its own ticket, behaviour unchanged as its check, and the
     behaviour tickets are blocked by it: make the change easy, then make the
     easy change, so each behaviour diff is about behaviour alone.
   - **Skeleton first.** When the spec draws more than one seam, the first
     ticket is a walking skeleton: one synthetic unit through every seam the
     Data flow view draws, on the trivial path only (one write, one
     read-back, one record and one rerun, one of each transition the
     Lifecycle view draws), with the check that the unit comes out the far
     end unchanged and the rerun changes nothing; every ticket that writes
     at a seam is blocked by it. Where a Producer → consumer row names more
     than one producer, the unit enters once through each, in the shape
     that producer really emits (a record it stored, or one its own parsing
     code builds from a captured input), since a unit built by hand carries
     the spec's spelling of each key and passes the producer that spells it
     otherwise. It is where the spec first meets its
     dependencies, so what the spec got wrong about them (a type the
     dependency cannot decode, a file that cannot be appended, two rules
     that clear each other's rows) arrives in one implementer's report
     before the set fans out, instead of in several held tickets each
     holding its dependents. The behaviour tickets then replace its trivial
     path seam by seam.
   - **Expand-contract for a wide mechanical change.** A rename or retype
     that fans across the codebase cannot land green as one slice: expand
     first (the new form beside the old), migrate the callers in batches each
     blocked by the expand, contract last, blocked by every batch, so every
     ticket's check stays green on its own.

   Carry each decided trade-off into the ticket it constrains: a parity
   range becomes that ticket's tolerance; carried-over logic brings what it
   owes (names, docstrings, the test that the output did not change) into
   its behaviour; a failure entry goes into the behaviour of the ticket whose
   result it changes; the spec's out-of-scope items fill each ticket's Out of
   scope where they border it. A spike's answer goes where it decides something: its
   number into the check, with the run id so the implementer can rerun it,
   and a decision the spike pinned more precisely than prose can is inlined
   as `references/tracker.md` allows, marked as coming from `spike`. The
   spec's verification step becomes the check of the ticket that completes
   the behaviour it covers, so it runs while implementing rather than first
   at landing. A document section the change edits or leaves untrue goes the
   same way, into the behaviour of the one ticket that completes what the
   section describes, and each other ticket whose seam borders it names the
   section and that ticket under Out of scope, since two implementers who
   each find the section beside their seam each believe the other updates it.

   Each check is something the implementer runs: a command, or an
   observation with what passing looks like. Mark the test it calls for with
   its `pragmatic-testing` tier in a word: must, defer (with the reason), or
   skip, so the implementer reads the decision instead of making it again.
   When the check needs an environment the implementer cannot provision (a
   live service, credentials, a display), the ticket's check is an offline
   rehearsal with the externals stubbed and the real entry point exercised;
   the live run stays in the spec's verification step, because otherwise the
   wiring is first executed at acceptance.

   Then read the set's tickets together for their terms and their stores. A
   store is a place two tickets write (a directory, a custom family, a
   table, a file name): each is named in both tickets with which one's write
   may remove the other's rows, since a replace that clears a span two
   tickets share is found at the seam between them and in neither ticket
   alone. A word is a term
   when two readings of it would build different code or pass different
   checks: a time stamp, a record, an event, a state the code produces or a
   check compares against. Each term resolves to one definition the spec
   holds, bound to the name that produces it; a term that resolves to none,
   or that two tickets or the current code read two ways, is settled with
   `domain-modeling` and written into the spec, committed, before the cut is
   shown. The sitting knows what each term meant; an implementer reads only
   its ticket.

   Done when every behaviour and every document section the change edits
   sits in exactly one ticket, every trade-off, failure entry and the
   verification step sit in the ticket they constrain, every edge names a
   dependency you could state in a sentence, and every term the set names
   resolves to one definition in the spec.

3. **Show the cut once.** The owner approved the spec, not the cut. Put the
   breakdown to them as one numbered list, each ticket's title, blocked by,
   what it delivers and its check in a phrase, and under it a table of each
   document section the cut edits against the ticket that edits it, so a
   section with no owner or two shows on sight; then one question: publish
   as shown? Recommend yes, so agreeing costs a word; a change you would make
   belongs in the cut before you show it. Fold in what the owner changes, reading
   the terms of every ticket it touched again as step 2 does; show the list
   again only if the change moved an edge. Done when the owner has said yes.

4. **Publish.** Per `references/tracker.md`: issues or files by its rule,
   blockers first, each ticket born `ready-for-agent`, tied to the spec the
   way it records one. For files, ask its issues question the moment the file
   is written. Done when every ticket is in the tracker with its state and
   its edges, and, for files, the owner has answered the issues question.

Done when every published ticket names a check its implementer can run
without asking anyone. Hand-off: `implementing`, which dispatches from the
frontier.
