# Flow: a diff to look at

Starting situation: there is a change — a finished integration branch, a PR,
a pile of unstaged edits — or a set of findings about one, and it needs a
second look before it goes anywhere.

Everything here is `reviewing`, entered two ways:

- **From `implementing`**, which hands over the whole integration branch and
  the spec's path once every ticket is on it.
- **On a diff, branch or PR that arrived some other way**, yours or someone
  else's, or on findings that arrived from elsewhere: a human reviewer's PR
  comments, another tool's list, "apply these N findings". Arriving findings
  skip the axes and start at the dispositions, since each one is a claim to
  check on the current tree, whoever made it.

A review needs something to check the work against. `reviewing` finds the
spec through the tracker, from the tickets the commits or the PR name; with
none, it asks you once, and failing that reads the PR description and commit
messages as the claim and says so. A review that can only compare code to its
author's description confirms what the author already believed, which is why
the build route leaves a spec behind.

Three axes run together, each a fresh subagent that reads the work rather
than the author's account of it. **Spec** reads the spec and its tickets and
reports what is missing, unasked-for or wrong. **Standards** reads the
repository's written rules and three smells (Mysterious Name, Duplicated
Code, Speculative Generality), skipping what the linters and hooks already
enforce. **Attack** hunts concrete failure scenarios at a depth the change's
claim sets. Every axis reads the spec's decided trade-offs first, so a chosen
tolerance or carried-over function is not reported as a defect.

A finding is a gap in correctness or in what was asked; anything else is a
remark, said once and carried nowhere. Each finding leaves with one of four
dispositions, and the disposition is the routing:

- **fix now** — a gap whose recommended fix fails the tracker's
  `needs-decision` test: the fix pass. A choice between options is taken
  and named in the ledger as the reviewer's, so you can reverse it there.
  The pass confirms the finding holds on the current tree before changing
  code, reproduces a plausible one first, and pushes back in writing when it
  does not hold. All fixes land in one commit, and the full test run after
  the last one is read before anyone says the review is addressed.
- **needs decision** — the recommended fix passes that test: it goes to
  your checkpoint with options and a recommended answer.
- **defer** — real, but not this change's: it goes to the tracker in
  `needs-triage` as a brief naming this review.
- **drop** — does not hold, or is not a gap: kept with its reason.

The route ends at two things. **One owner checkpoint** per branch, or per
phase boundary where tickets land one by one, in the same batch as
`implementing`'s held questions: every needs-decision item in one numbered
list, batched because the items often share an answer and each checkpoint
raised alone costs a context switch. A "keep as is" is written into the
spec's decided trade-offs, so the next review reads it as the design.
Then **the ledger**: one line per finding with its outcome, in the PR body
or the merge commit, because an outcome said only in chat leaves with the
scrollback and a drop without a written reason returns next time.
Hand-off is `landing`.

Deferred findings leave the route here. They are read back at `triage`, which
is user-invoked, so opening that sitting is yours to make; it verifies each
against the code again, since the tree will have moved, and moves it to a
state that says what happens next.
