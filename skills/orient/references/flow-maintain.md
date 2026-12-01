# Flow: docs, open work or architecture have drifted

Starting situation: the codebase changed and something that describes it or
waits on it didn't keep up — a README claiming behaviour that no longer
exists, a list of deferred work nobody has read back, a module whose shape
stopped matching its own docs.

There are three entrances, chosen by which side drifted:

- **The documentation drifted** → `maintaining-project-docs`. It places and
  updates the project's documents (README, the agent files, CHANGELOG,
  ROADMAP, AUDIT, the `docs/` layout). Open work is not one of them: it
  writes a deferred item into the tracker and stops there.
- **Open work drifted** → `triage`, which is user-invoked, so the hop is
  yours to type. It is a sitting over the tracker: each item is verified
  against the code before anything is written about it, then moved to
  `needs-info`, `needs-decision`, `ready-for-agent` with a brief, or
  `wontfix` with its reason kept in one out-of-scope note. A repository that
  still keeps an append-only backlog, grown by review rounds and never read
  back, gets one pass through the same steps, after which the list is
  deleted and open work lives only in the tracker.
- **The architecture drifted** → `improve-codebase-architecture`, also
  user-invoked, so this hop is yours to make as well. It scans for
  deepening opportunities and reports them; you pick one.

The second entrance often leads to the third. Several refactor-type items on
one module are a symptom of an interface too shallow for its implementation,
and briefing them one by one deepens nothing. When `triage` sees such a
cluster it reports it as one entry and recommends an architecture round; the
items wait in `needs-decision` until you choose to open it.

An architecture round does not stop at agreement. A deepening changes an
interface, so its chosen candidate goes to `interviewing`, which writes the
spec, and on to `ticketing`; the tickets cut from it supersede the clustered
items. Implementing straight from the conversation would leave the review
with only a commit message to check against. This is where `flow-maintain`
rejoins `flow-build`.

Alongside, `domain-modeling` sharpens the terms that came up and records as
an ADR any decision that surfaced and is hard to reverse later.

The skills themselves drift too. `retro` is the set's pruning loop, run after
a round or whenever the process hurt; it is user-invoked, so starting it is
yours to type. It reads the session's own record, classifies each friction
point, and proposes the smallest change to the environment where only the
situations that showed the failure will meet it: a deterministic check for
something mechanical, a reviewer standard for a judgment call, a navigation
pointer for something hard to find, a deletion for a line that changes
nothing. It removes as readily as it adds, because a set edited only by
addition after each incident grows into sediment nobody reads back.
