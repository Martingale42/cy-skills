# <Audit | Post-Remediation Re-Audit> — <SCOPE>

**Date**: <YYYY-MM-DD>
**Scope**: <what was examined — diff range, approx LOC, test count green at audit time>
**Purpose**: <what this pass was looking for>
**Method**: <independent finder passes (correctness / cleanup / architecture angles),
then adversarial verification; empirical reproduction mandatory — numbers checked
against an independent reference, never against this project's own output>

## Verdict

<!-- HINT: 2-4 sentences. Overall judgment + the count of findings by severity +
     the recurring theme. -->

This file holds the **evidence**. Live status lives in the tracker item; do not
edit findings here once written.

---

## Critical

### <ID> <one-line title>

- **Where**: `<path:line>`
- **Mechanism**: <root cause>
- **Measured**: <numbers vs the independent reference>
- **Impact**: <consequence for a consumer>
- **Fix direction**: <approach; note any stream / semver impact>

## High

### <ID> <title>

<!-- same finding shape -->

## Medium

### <ID> <title>

<!-- same finding shape -->

## Notable clean results (verified, no action)

<!-- HINT: record what was checked and found correct — this is the evidence base
     for the project's conventions, and it scopes the next audit. -->

## Process observations for the next run

<!-- HINT: what this audit teaches about how to review — these become binding
     review dimensions recorded in ROADMAP / AUDIT index. -->
