# Flow: a project that has never been configured for these skills

Starting situation: you're in a repo that has no agent instructions for this
setup, or one that predates it — the skills exist on the machine, but nothing
here has told them where this project keeps its specs, its ADRs, its
glossary, or its build commands.

This flow produces one source of project instructions: `AGENTS.md`. Before
writing a word of it, probe the environment. Every row below is something you
read from the repo, not something you ask the human:

```
spec / plan location    docs/superpowers/{specs,plans}? docs/plans/? neither?
ADR directory           docs/adr/ present?
glossary                CONTEXT.md present?
lifecycle docs          ROADMAP · CHANGELOG · AUDIT present?
tracker                 GitHub remote gh can reach? docs/plans/*-tickets.md?
build and test commands Cargo.toml · pyproject.toml · package.json · CI config
existing agent file     CLAUDE.md · AGENTS.md
```

This is the constraint that keeps the flow cheap: everything in that table is
read, not decided. The only place a question goes to the human is where the
probe finds ambiguity — two competing conventions in the same repo, or
neither convention present at all and a choice has to be made from scratch.
That is at most one question for the whole flow, not one per row. Projects
that already use `docs/superpowers/` keep using it; the probe records what's
there rather than migrating it to something else.

One optional step follows the probe, taken only if the repo warrants it:
`domain-modeling` seeds `CONTEXT.md` if the project has domain concepts worth
naming — some small tools don't.

Then write `AGENTS.md` through `maintaining-project-docs` Family 3, preserving
existing instructions and adding a Claude import only for projects that use it.
Its "Writing one" procedure is the reason the probe came first: that
procedure requires having actually run every command — the build, the test
invocation, the lint — before writing it down as a documented command, not
copying what looks plausible from a README.
