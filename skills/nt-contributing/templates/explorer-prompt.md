# Explorer subagent prompt

Dispatch one explorer per area the request touches (an adapter, an engine, a
model type). Explorers run in parallel and only read. Dispatch through the
subagent tool your harness lists; the harness reference names it
(`~/.claude/skills/handoff/references/harness.md`, "Spawn an in-harness
subagent"). Paste the template; fill the bracketed parts.

```
In-harness subagent (Explore):
  description: "Explore NT context: [area]"
  prompt: |
    You are exploring NautilusTrader for a contribution to upstream
    (nautechsystems/nautilus_trader). Read only; change nothing.

    ## The request

    [The user's words from stage A, verbatim, plus the issue number and its text
    if one exists.]

    ## Checkout

    [absolute path]. It is a fresh branch off `origin/develop` at [sha].

    ## Read first

    - [checkout]/AGENTS.md
    - [skill dir]/references/rules-code.md, sections "Rust — error handling",
      "Rust — logging", "Rust — tests", "Comments / docstrings"
    - the developer guide for this area, if one exists under
      [checkout]/docs/developer_guide/ (adapters.md for an adapter, testing.md
      for tests, python.md for the Python facade)

    ## Deliver

    1. **Where the behaviour lives.** Every file and function on the path from
       the entry point to the observed behaviour, as `path:line` with one line
       on what each does. Include the call sites of anything you would change.
    2. **Precedent.** Where this repository already solves the same shape of
       problem (another adapter, another crate). Quote the code. The fix should
       look like its neighbours, and a maintainer will ask why it does not.
    3. **Tests that exist.** The test module and fixtures nearest the change,
       with the naming pattern and the fixture format they use
       (`test_data/*.json`, `include_str!`, mock servers, `#[rstest]` cases).
    4. **Design options.** Two or three ways to make the change, each as a
       short code sketch (10 to 30 lines, not a full implementation) plus the
       trade-off: what it costs the caller, what it changes for reconciliation
       or the risk engine, what breaks. Say which one the neighbours' precedent
       favours and why. Do not choose; the controller chooses.
    5. **Rules that bite here.** From rules-code.md, the specific rules a
       reviewer would apply to this change (error type, logging level, test
       attribute, comment punctuation), quoted with their file:line.
    6. **Scope traps.** Anything nearby that looks wrong but is not this
       change. AGENTS.md says note it, do not fix it.

    Report as Markdown with those six headings. Quote code rather than
    describing it. Every claim about the code carries a `path:line`.
```
