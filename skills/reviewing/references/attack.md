# Attack

The Attack axis's brief, and how deep to set it. A passing suite and a
clean spec review both describe the path the author intended; only an
attempt to break a rule shows the rule holds. So Attack is told what the
change claims and hunts the input or sequence that makes the claim false.

## How deep

Depth follows what the change claims, not how large the diff is: the more
of its value rests on something not happening, the harder the attack. Read
the claim you wrote in step 1 against these and give the brief every
paragraph up to the deepest one it reaches; a change that claims several
things is attacked at its deepest claim.

- **Nothing to attack** (docs, comments, formatting, a dependency bump):
  read once for what a reader would trip on: a wrong statement, a broken
  link, a command that would not run.
- **Something now works** (a feature, a refactor, a fix): every claim that
  it works: wrong or inverted conditions, off-by-one, dropped errors,
  broken callers, missing awaits.
- **It works under timing, ordering or outside state** (concurrency or task
  ordering, reconnect and retry, a state machine, a wire format, persisted
  data or a migration, an order or money path): every path that depends on
  them, traced end to end through restarts, retries, reconnects and partial
  failures.
- **Something cannot happen** (a security boundary, a data isolation rule
  such as a holdout that never reaches training, an invariant, a gate, an
  access check, a path that stays inside its directory, a fingerprint that
  changes whenever its input does): build the input or sequence that
  bypasses each invariant, limit or isolation rule the diff adds or relies
  on. These claims are where a reviewer who reads for plausibility does
  worst, because the bypass reads as uncertain until someone traces it.

## Fail-open in guard code

Code that guards something (a gate, a limit, a heartbeat, a reconciliation,
a kill path, an integrity check) fails worst when its failure reads as
success. Hunt it there in every attack, at any depth: a swallowed error
(`unwrap_or_default()`, `.ok()`, `let _ =`, `filter_map(Result::ok)`,
`if let Ok(..)` with no else, `except Exception: pass`, `.get(key, default)`
on a key that must exist), log-and-continue, a `_ =>` arm or `matches!` that
takes an unknown or newly added variant as safe, a timeout or an empty read
taken as "nothing to do". Each is a finding unless the spec names that
fallback.

## The brief

Dispatch one fresh subagent with no session history, this brief filled in,
and the common tail from `SKILL.md` step 2 appended.

```
Review `git -C <path> diff <base>...HEAD`, plus `git -C <path> diff HEAD`
for changes not yet committed, for real bugs, opening the surrounding files
as needed.

The change claims: <the claim from step 1>.

Attack at this depth:
<the paragraphs from "How deep", up to the deepest the claim reaches>

<the "Fail-open in guard code" paragraph>

Report only what you can tie to a concrete scenario in which the code
misbehaves: the input or sequence, and what goes wrong. Names, structure
and style belong to the other axes; leave them out. Order the
findings by what their scenario would cost, worst first.
```
