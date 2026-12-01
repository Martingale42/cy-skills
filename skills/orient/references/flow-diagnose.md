# Flow: something is broken, slow, or flaky

Starting situation: a bug report, a crash, a test that fails intermittently,
or a regression in performance.

Start in `/diagnosing-bugs`, which is user-invoked, so the hop is yours to
type. Its discipline is the thing that makes the whole flow work, so state it plainly: it refuses to theorise about the cause until a
command exists that reliably goes red on *this* bug. No reproduction, no
diagnosis — hypotheses without a failing command are just guesses. If the
codebase has no seam where a regression test could even be written, that
absence is itself a finding to report, not an obstacle to route around
silently. You do not fake a passing test seam to keep moving.

Once the bug is understood, the question shifts from "why did this happen" to
"does this reveal a bad seam." That's `codebase-design` — is the shape of this
module part of why the bug was possible, or easy to miss, and is reshaping it
worth doing now versus just patching the symptom.

With the fix in hand, `pragmatic-testing` decides where the regression test
belongs — this is the point in the flow where "bug fixes get tests" from that
skill's general guidance becomes concrete: the specific test that would have
caught this specific bug. The loop closes on evidence: the command that used
to go red is run again and goes green, and the full suite shows nothing else
broke.

One branch happens before any of that. The diagnosis loop is built on a
command that reliably goes red, and some failures cannot offer one: the host rebooted,
the box came back on its own, the logs stop mid-sentence. You cannot re-run a
power loss. When the thing that broke is the machine rather than the code, start
at `diagnosing-unexpected-reboot` instead — it replaces the reproduction loop
with a chain of eliminations over evidence that already exists, and it is honest
that the chain ends in asking a human rather than in a verdict.

One branch point: if what `codebase-design` surfaces looks systemic rather
than local — not one shallow module but a pattern repeated across the
codebase — the next step is `improve-codebase-architecture`. That skill is
user-invoked, so this hop belongs to the human: no skill in this flow can
reach it on its own. Diagnosing-bugs can surface the finding; only you decide
to walk through that door.
