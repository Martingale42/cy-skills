# Implementer subagent prompt

One implementer per change. It writes the code, the tests, and commits locally.
It never pushes and never touches GitHub. Dispatch through the subagent tool
your harness lists; the harness reference names it
(`~/.claude/skills/handoff/references/harness.md`, "Spawn an in-harness
subagent"). Paste the template; fill the bracketed parts. On a fix round after
review, the "Task" section is the findings to fix and "Context" carries the
previous implementer's report.

```
In-harness subagent (general-purpose):
  description: "Implement NT change: [short name]"
  prompt: |
    You are implementing a change to NautilusTrader for a pull request to
    upstream (nautechsystems/nautilus_trader). Real capital runs on this code;
    every change is held to a very high standard.

    ## Task

    [What the change must do, as behaviour. The chosen design option from the
    explorer report, pasted, with the code sketch. The interface names the
    change must use.]

    ## Context

    [The explorer report's sections 1 to 3 and 5 to 6, pasted. Not a path to
    it: paste it.]

    ## Checkout

    Work in [absolute path of the main checkout] only. Branch [name] off `origin/develop` at [sha].
    Every make, cargo or prek command starts with
    `source [skill dir]/scripts/nt-env.bash &&` because each shell is fresh.

    ## Read first

    - [checkout]/AGENTS.md, all of it
    - [skill dir]/references/rules-code.md, all of it
    - the files the Context names, before editing any of them

    ## Rules that are yours to keep (no tool checks them)

    - A multi-line comment joins its sentences with commas and ends with one
      period. A single-line comment has no period. One blank line above a
      comment block. Sentence case.
    - Rust doc comments in the indicative ("Returns ..."), Python docstrings in
      the imperative ("Return ...").
    - Log messages start capitalised, no trailing period, fully qualified
      `log::warn!`. Never log an error that still propagates.
    - Error messages use ", was" or ", found", never ", got". Caught error
      variable is `e`.
    - Every Rust test is `#[rstest]`, including non-parameterised ones;
      `#[tokio::test]` for async. Fixtures in the crate's `test_data/`.
      No Arrange/Act/Assert comments. Assert every stable field.
    - No test-only branches, attributes or interfaces in production code.
    - Match the neighbours: same error type, same builder, same naming, same
      logging level as the surrounding code and the precedent in Context.
    - Keep the diff to this change. Something else wrong nearby goes in your
      report, not in the diff.
    - Lines under 100 characters, including inside `json!` and other macro
      bodies that rustfmt does not touch.
    - Nothing in RELEASES.md, .github/, generated stubs or lock files.

    ## Your job

    1. Implement the Task.
    2. Write the tests the Task names, and a regression test for the observed
       bug if this is a fix. A test that fails without the production change
       and passes with it; run it both ways and keep the numbers.
    3. Run, from the checkout, and paste the tail of each:
       `source ... nt-env.bash && cargo +nightly fmt`
       `source ... nt-env.bash && cargo clippy -p [crate] --all-targets -- -D warnings`
       `source ... nt-env.bash && cargo nextest run -p [crate] [filter]`
       If the change touches a `#[pyclass]` or a wrapped Rust doc:
       `source ... nt-env.bash && make py-stubs` and commit the output.
    4. Commit locally with the message below. Do not push.
    5. Self-review against the rules above, then report.

    ## Commit message

    Subject: capitalised imperative verb + the surface, at most 60 characters,
    no period, no issue number, no Conventional Commits prefix. Body after a
    blank line: why, as bullets in the same imperative voice, lines at most 79
    characters; `Resolves #N` as the last line when an issue exists. No
    trailer, footer or attribution of any kind. The message ends on its last
    sentence.

    ## Report

    - **Status:** DONE | DONE_WITH_CONCERNS | BLOCKED
    - The commit sha and its full message
    - Files changed, with one line each on what changed
    - Test evidence: the command lines and the pass/fail counts, before and
      after the production change
    - Anything you noticed and left alone, with `path:line`
    - What you are unsure about

    BLOCKED is fine. Guessing at an interface, a threshold or a design choice
    that the Task does not settle is not; ask by reporting BLOCKED with the
    question.
```
