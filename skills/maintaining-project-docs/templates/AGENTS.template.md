# <PROJECT> — Agent Instructions

<!-- HINT: Keep ONLY what is unique to this project and not derivable. Point at
     the lifecycle docs; never restate the system-level ~/.claude/CLAUDE.md (if a
     rule is global it already applies). Verify every command and fact before
     writing it. Delete all <!-- HINT --> comments when done. -->

## What this is

<2-3 sentences: domain, stack/language, current status, test count>

## Commands

```bash
<build>
<test>                 # the exact invocation — e.g. cargo test  /  uv run pytest
<lint / format>
<run / bench>
<regenerate generated artifacts, if any>
```

## Architecture

<!-- HINT: one paragraph + pointers to docs/concepts/ and ROADMAP.md. Do NOT
     duplicate the layer map that lives in ROADMAP.md. -->

## Project-specific conventions

<!-- HINT: only what the system-level config does NOT already cover — frozen
     contracts, fixture/golden discipline, tolerance conventions, factor-once
     objects, hot-path rules. -->

## Gotchas

<!-- HINT: hard-won, non-obvious traps. Verify each before writing it — a wrong
     fact here misleads every future session. -->

## Lifecycle docs

`ROADMAP.md` (map) · `CHANGELOG.md` · `AUDIT.md` (index → `docs/audits/`) ·
open work: <GitHub issues | `docs/plans/*-tickets.md`>. Maintenance SOP: the
`maintaining-project-docs` skill.
