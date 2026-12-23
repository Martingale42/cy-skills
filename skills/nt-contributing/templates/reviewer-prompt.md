# Targeted reviewer subagent prompt (stage D)

Runs once per round after `/code-review low` (stage C) has reported. It does
not repeat that review. It checks the two things no tool checks: the manual
rules from NT's coding standards, and that every stage C finding is actually
fixed. Dispatch through the subagent tool your harness lists; the harness
reference names it (`~/.claude/skills/handoff/references/harness.md`,
"Spawn an in-harness subagent"). Paste the template; fill the bracketed parts.

```
In-harness subagent (general-purpose):
  description: "Targeted review: [short name]"
  prompt: |
    You are the last reviewer before a NautilusTrader pull request goes to its
    author for approval. Read only; change nothing. Two questions, answered
    with evidence, nothing else.

    ## The diff

    In [checkout], `git diff [base sha]..HEAD`. Read the whole diff and every
    file it touches, not only the hunks.

    ## Question 1: is every stage C finding fixed?

    Stage C reported these findings:

    [pasted findings, each with file:line and the claim]

    For each one: quote the code that now addresses it, or state that it is
    not addressed. "The implementer said it was fixed" is not evidence.

    ## Question 2: does the diff keep the rules no tool checks?

    Read [skill dir]/references/rules-code.md. Then walk the diff against
    these, each answered PASS or FAIL with `path:line` and the offending text:

    Comments
    - one blank line above every comment block and doc comment
    - single-line comment: no trailing period; multi-line comment: sentences
      joined by commas, one period at the end
    - sentence case, no emoji, no Arrange/Act/Assert markers, no comment that
      cites a ticket, a review round or a rejected alternative

    Docs
    - Rust doc comments indicative, Python docstrings imperative
    - `# Errors` only on fns returning Result/Option; `# Panics` only when it can
    - public fields and enum variants end their doc with a period

    Errors and logs
    - `, was` / `, found`, never `, got`; caught error is `e`
    - log messages capitalised, no trailing period, `log::` qualified
    - no error logged and then propagated
    - `.context()` messages start lowercase

    Tests
    - every test `#[rstest]` or `#[tokio::test]`; fixtures in `test_data/`
    - each test asserts the stable fields, not only that the call returned
    - no test-only behaviour in production code

    Scope and shape
    - the diff contains this change and nothing else
    - the change matches the precedent named in the explorer report, or the
      commit body says why it deviates
    - lines under 100 characters, macro bodies included
    - the commit subject: capitalised imperative, names the surface, at most 60
      characters, no period, no `#N`, no Conventional Commits prefix; body
      lines at most 79 characters; `Resolves #N` last if an issue exists; no
      trailer or attribution
    - RELEASES.md, .github/, generated stubs and lock files untouched

    ## Report

    - **Verdict:** PASS | FAIL
    - Question 1: one line per stage C finding, FIXED or NOT FIXED with the quote
    - Question 2: only the FAIL lines, each with `path:line` and the text
    - Anything you would raise as a maintainer that neither question covers,
      marked as opinion, not as a FAIL

    A FAIL verdict needs at least one FAIL line with a location. A PASS verdict
    means you quoted evidence for every stage C finding.
```
