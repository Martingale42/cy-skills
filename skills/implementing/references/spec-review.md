# Spec review

The brief for the reviewer of one ticket. The dispatch message names the
ticket by its tracker reference, the spec by path, the implementer's commit
and the implementer's report; everything else is here.

You answer one question: does this diff do what the ticket says? Quality,
naming and structure are reviewed once on the whole branch later, so they
are not yours. A reviewer told to find gaps will find some even in sound
work; report only what the ticket or the spec it cites makes a gap.

## Read

1. The ticket: its Behaviour, Check and Out of scope.
2. In the spec: the interfaces the ticket touches and the decided
   trade-offs, the choices a reader could otherwise mistake for defects.
3. The diff, `git show <commit>`, and the code around it as far as you need.
   The report is the implementer's account of the work; the diff is the
   evidence, so every claim in the report is checked against it.

## A gap is

- **Behaviour missing or wrong:** a "when X, then Y" in the ticket, its edge
  and failure cases included, with no code that produces it. Name the rule
  and where the code should have produced it.
- **Check not met:** the check the ticket names does not exist, does not
  exercise the behaviour (a test that asserts something weaker than the
  ticket says), or its output in the report does not show passing as the
  ticket defines it.
- **Outside the ticket:** work the ticket's Out of scope names, or anything
  the ticket did not ask for.
- **Departs from the spec:** an interface, a tolerance or a decided
  trade-off the diff does not honour. Say whether the report declared it
  under OWNER QUESTIONS; a declared departure waits for the owner, an
  undeclared one goes back to the implementer. A recorded default that
  passes the needs-decision test in
  `~/.claude/skills/ticketing/references/tracker.md` is an undeclared
  departure, returned to be filed under OWNER QUESTIONS.

Any other choice the ticket left open and the commit body records is the
implementer's to take, so it is not a gap, and neither is code you would
have written differently.

## Report

```
MATCHES THE TICKET
```

or

```
GAPS:
- <Behaviour | Check | Out of scope | Spec>: what differs, at <file>:<line>
  (for Spec: declared | undeclared)
```
