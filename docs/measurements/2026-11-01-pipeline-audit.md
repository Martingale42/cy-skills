# Pipeline audit: where implementer questions came from (2026-11-01)

Measured in one session on 2026-11-01 from the transcripts of one private
project under `~/.claude/projects` (three repositories, 2026-10-22 to
2026-11-01), those repositories' git histories and GitHub issues, and the
skill text of this repository at `3ad41d0`. Every implementer report
(`STATUS … OWNER QUESTIONS`) was extracted from sixteen coordinator and
implementer transcripts, deduplicated, and classified by four subagents
against the spec and ticket text *as of dispatch* (`git show` of the spec,
issue edit history). Raw extracts lived in the session scratchpad and are not
kept; this file is the record. **V** = counted from a transcript, a
repository or an issue; **I** = inferred from those counts.

This is the public copy: the project, its repositories and its domain detail
are generalised, and every count is unchanged.

The owner's question was: implementers keep coming back with decisions the
design or the tickets did not settle, and designs carry no diagrams; which
station leaks?

## Classification

One row per distinct owner question or `DONE_WITH_CONCERNS` concern (V):

| Class | Meaning | live service 10-26 | replay core 10-22/25 | repository topology, phase 2 10-28 | research study and misc 10-25/27/29 | Total |
|---|---|---|---|---|---|---|
| A | spec and ticket silent; a decision the interview should have put | 1 | 2 | 6 | 8 | 17 |
| B | spec or ticket already decided it | 3 | 2 | 2 | 5 | 12 |
| C | spec wrong or self-contradictory, found by building | 3 | 13 | 3 | 11 | 30 |
| D | true owner gate (deviation, keys, money, irreversible) | 2 | 1 | 0 | 2 | 5 |
| E | a default: one commit undoes it, asked anyway | 13 | 16 | 4 | 11 | 44 |
| F | an environment fact, not a decision | 8 | 4 | 2 | 11 | 25 |
| | | 30 | 38 | 17 | 48 | 133 |

Reading: E and F together are 69 of 133; the spec leaked (A plus C) on 47;
implementers not reading the spec (B) is 12. In 9 of the live service's 13 E
rows and 9 of the replay core's 16 the implementer had already built the
recommended option and asked for confirmation (V).

What the owner answered when a question reached them (V):

- Interview for the research study (2026-10-29): two rounds of 8 and 6
  numbered questions, each answered "all as recommended"; approval one word.
- Review checkpoints on 2026-10-27: 7, 4 and 6 `needs-decision` items on
  two CI pull requests, every one answered "all as recommended".
- Implementer questions forwarded in the four batches: accepted as
  recommended on all but five, which changed the design.

## The three spec leaks (A and C)

Each batch's A and C rows fall in one cluster, and the amendments the specs
took after approval match the clusters (V for the rows, I for the grouping):

- **Restart and state ownership** (live service): the spec's one sentence on
  what a restart restores, and from where, was rewritten three times after
  approval; three later questions about state that crosses a mode switch or
  a restart all descend from it.
- **Package boundaries and the freeze, pin and tag lifecycle** (topology):
  one section limited a package's dependencies to two libraries while a
  later section of the same spec had measured 130 calls into a third; the
  release section was four sentences and deferred where wheels are
  published to a later step. The design took 2 commits at creation and 27
  on 2026-10-28; seven docs pull requests landed that day, and the last one
  rewrote four sections with the flowchart, state diagram and version
  flowchart the questions had asked for.
- **Populations and data slices, and interface prose written past its
  evidence** (research study): which records define a population, which
  rows enter a model fit, what a one-word label in a decision means; and a
  type listed without a field its consumer needs, a lookup "inside" a
  component that has none, a quantity signed per one key but consumed per
  another, a mode test on a record with no mode. Two decided trade-offs
  (7 and 18 answers) were added after approval; tickets grew from 16 at the
  cut to 22 within three days.

The A rows are scenario and population questions; the interview rounds that
preceded them asked parameter questions (labels, estimators, grids, freeze
conditions) whose recommendations the owner accepted unread (I from the two
facts above). Many C rows were a lookup away at interview time: the parity
fixtures are 16 and 24 MB against a 100 KB hook cap, the repository is
private, a callback the spec asked for already existed, a data directory is
root-owned (V).

## How questions reached the owner

The `implementing` skill holds questions for one phase boundary. Two of the
five rounds did that (live service: 26 of 27 absorbed by the controller, one
question at the end; research study: batches at 16:49Z and 23:09Z). One
round amended the spec one to fourteen minutes after each report (V). Phase
2 of the topology ran one session per ticket with a pull request each into
`main` and no integration branch, so every accepted answer became its own
docs session, docs pull request and docs review, each gating the code pull
request it came from (V). `reviewing` added a checkpoint per pull request on
top: 17 items in one afternoon (V).

Vocabulary drift between tickets cut the same day is on record: one pull
request's body says a phase's tickets "carried inconsistent definitions" of
three terms, and adds a glossary section the next phase's tickets were held
for (V).

## Diagrams

- Specs with any diagram: the topology design only (five mermaid blocks and
  an ascii graph). The live-service and research-study designs have none. Of
  the later issues, only one carries a diagram. No station skill
  (`interviewing`, `ticketing`, `implementing`, `reviewing`, `spike`,
  `orient`) mentions a diagram, chart or flow (V).
- The topology diagrams exist because the owner asked twice in the 10-27
  interview ("show it with flow charts", "draw the flow charts") after three
  rounds of prose; the first chart drawn exposed a contradiction in the
  agent's own proposal, which the prose had carried unnoticed (V). One docs
  reviewer caught a wrong edge in an ascii graph that the surrounding prose
  did not show (V).
- Which diagram would have pre-empted which rows (I, each subagent judging
  its batch): a dependency graph alone almost none, since module-boundary
  questions were few; a state-ownership and lifecycle view (who writes and
  reads each state file; what survives a crash or crosses the mode switch;
  tag → rerun → push → release → record hash) covers the live service's A
  and C rows and five topology rows; a producer → consumer table of fields
  and messages (producer, cadence, key, consumer) covers six research-study
  rows; a cross-ticket data flow covers three or four replay-core rows.
  Together roughly 20 to 25 of the 47 A and C rows. None of the E and F
  rows, and none of the framework internals, which needed spikes.

## Smaller findings (V)

- Parallel implementers sharing one scratchpad clobbered each other's
  `make_check.log` and `commit_message.txt`; raised in five reports of one
  round, never acted on. `pkill -f pytest` from one worktree killed a
  sibling's `make check` twice.
- Dispatch briefs ran to five thousand characters restating the ticket and
  the spec; three F rows were the brief's own stale sentences.
- Closed issues keep their `ready-for-agent` label.

## Appendix: sample questions for re-filing

Paraphrases from the reports with their class, kept so a revised report
shape can be checked against them (V). Domain terms are generalised:

| Class | Question |
|---|---|
| E | Should a failed recovery block the start? Recommended (a), as built. |
| E | Host address and SSH user: bake in or env var? Recommended: keep the env var. |
| E | A counter in the report: count only days inside the stated range (implemented)? |
| E | Who deletes the two resolved `BACKLOG.md` lines, controller at landing, a later ticket, or me? |
| E | The spec does not name the long window; I took one hour. Recommend: keep it. |
| F | A data directory is root-owned and its `runs` subdirectory is missing. |
| F | Two type-check errors inherited from the probe commits. |
| F | The repository is private, so the asset URL 404s for `uv pip install`. |
| B | Use an input that arrives later in the day? (a) matches the spec's "resumes on its own". |
| B | Eight records of the first study have no row in the reference table; leave them out? |
| C | An input type lacks a field its consumer needs to recompute the output. |
| C | The spec's replay window is shorter than a restart can take, so a late restart loses state. |
| A | With state split per mode, how does the live side get its first input on switch day? |
| A | Which records does the snapshot take: the start day, or a fixed-size window? |
| A | One section says "the framework and the core package only"; three modules are pandas code. |
| D | A rounded amount can fall under the external minimum although the budget is above it: let the other side reject, skip, or round up? |
