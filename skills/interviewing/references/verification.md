# Choosing the verification step

A spec carries one end-to-end verification step, the one whose purpose matches
the claim the change makes. The claim decides: "it works" is not the same claim
as "nothing changed", and neither is "it survives a day". Pick the option whose
purpose is that claim, write which and why in the spec's Verification section,
and write what passing looks like before the run so the result decides, not the
mood after seeing it. A change with no long-running process and no decision
pending on a number has one of the first two options, chosen in a sentence. Where the project has a deterministic check for a step
(a test suite, a frozen-path hook), the step names it instead of restating it.

## Run once with a sanity check

For: a change that claims a behaviour now exists or now works (a new feature,
a report, a bug fix with a reproduction). The run is the feature exercised
end to end on real or recorded input; the sanity check is the one observation
that distinguishes working from not (the value expected at a known position,
the reproduction no longer failing, the row count the input implies).

Costs: one run, usually minutes. The spec states the command and the expected
observation.

## Deterministic rerun

For: a change that claims behaviour is unchanged (a port from a notebook or
another language, a refactor, a dependency upgrade, performance work). The
reference output comes from the old path on a fixed input; the new path runs
on the same input; the two are compared under a stated tolerance.

Costs: the reference output must exist or be produced first, with its pins
(versions, seed, data slice) recorded, so the step includes pinning the
reference run. The tolerance is a decided trade-off: byte-identical, one ulp,
or a range, with the reason. A rerun of the new code against itself shows only
that it is deterministic; the reference is the old behaviour.

A spike settles the same question at design time, with the port run in
scratch against the reference and the measured difference recorded under
decided trade-offs with its run id; this step keeps that comparison as the
acceptance test (`pragmatic-testing` covers how it is written), so the parity
holds after the change lands.

## Soak

For: a long-running process whose change meets periodic phenomena: a restart
cycle, a reconnect, a session open, a day rollover, a funding interval. The
process runs untouched under real or mirrored conditions for a window long
enough that each phenomenon the change touches completes at least once and
ideally twice; the derivation is written, not just the number ("a weekly
expiry from any start needs eight days to see it once; that also covers eight
session opens").

Costs: wall-clock time after deployment. The code lands before the step
passes, and landing names the step as pending in the spec's words. A soak
needs a reading: pair it with a log sweep, and where the claim has a specific
observable, say what each occurrence must show (the limits version used at
each re-check, the subscription re-established after each restart).

## Freeze or pre-registration

For: a decision someone will make after seeing numbers (a parity study, a
model comparison, a threshold chosen from a run). Freeze only what the result
depends on: the data slice, the code paths that produce the number, the seed.
Pre-registration is the same move applied to the reading: write which result
decides which way before the number exists, so the number is read rather than
interpreted. Lift the freeze when the run is done and the reading is recorded.

Costs: edits under the frozen paths wait for the run; everything else moves.
The deterministic form is the repository's frozen-path check, which refuses
edits under the named paths while a run is live; where the repository has
one, the spec names the paths it covers, and where it has none, the frozen
paths are a list in the spec and holding to it is the implementer's.

## Log sweep

For: a long run whose log is the record of what the stack did, after a soak or
a batch run that logs. Every class of warning and error in the run's logs is
listed with a disposition: fixed, or accepted with the reason. A class without
a disposition holds the step.

Costs: minutes once the logs exist. `scripts/log-sweep.py` beside this skill
folds raw logs into the class table, timestamps and ids stripped so one shape
is one row. Set `SKILLS_DIR` to the absolute parent of the installed
`interviewing` folder:

```bash
docker logs <container> 2>&1 | "$SKILLS_DIR/interviewing/scripts/log-sweep.py"
```
