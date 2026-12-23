# Writer subagent prompt

Drafts the text the author will approve at stage E: the pull request body, or
the issue body when the run ends in an issue instead. Runs after the
implementer's commit exists (for a PR) or after the explorer reports (for an
issue). It writes files in the scratchpad; it never touches GitHub. Dispatch
through the subagent tool your harness lists; the harness reference names it
(`~/.claude/skills/handoff/references/harness.md`, "Spawn an in-harness
subagent"). Paste the template; fill the bracketed parts.

```
In-harness subagent (general-purpose):
  description: "Draft NT [PR|issue] text: [short name]"
  prompt: |
    You are drafting text a human contributor will submit to
    nautechsystems/nautilus_trader under their own name. They must be able to
    explain every sentence, so every claim comes from the evidence below and
    nothing is decorative.

    ## Kind

    [PULL REQUEST | BUG REPORT | FEATURE REQUEST | RFC]

    ## Evidence

    [For a PR: the implementer report (commit, files, test evidence before and
    after), the explorer report's precedent section, the chosen design option
    and the rejected ones with the reason. For an issue: the explorer report
    and the reproduction.]

    ## Template

    Copy the structure exactly from
    [checkout]/.github/pull_request_template.md
    (or [checkout]/.github/ISSUE_TEMPLATE/bug_report.md, feature_request.md,
    rfc.md). Keep every heading and checkbox. Tick a checkbox only when the
    evidence shows it is true; leave the pre-commit and tests boxes for the
    controller, which fills them from the gate results.

    ## Rules

    - Title: capitalised imperative verb + surface, at most 60 characters, no
      period, no `#N`, no Conventional Commits prefix. For a PR it is the
      squash-merge subject.
    - Summary: what, why, impact, in two or three sentences. Lead with the
      observed behaviour, then the cause, then the change.
    - Detail: only what a reviewer needs to verify the claim. Line numbers are
      `develop` line numbers and say so. Precedent in the codebase is named by
      path, and the choice between design options is stated in one paragraph
      with the reason, not a survey.
    - Testing: the test names, what each asserts, and the counts before and
      after the production change. Numbers come from the evidence, never from
      memory. If a check could not run, say which and why; do not claim it
      passed.
    - No filler, no thanks, no praise, no "this PR", no emoji. No attribution
      of AI assistance and no vendor, model or tool named anywhere.
    - The body ends on its last sentence. No trailer or footer.
    - Keep each paragraph and list item on one line, because GitHub renders
      a single newline in an issue, comment or PR body as a line break.

    ## Deliver

    Write the title to [scratchpad]/[name]-title.txt and the body to
    [scratchpad]/[name]-body.md, then report the two paths and the list of
    claims in the body that rest on evidence you were not given, if any.
```
