# Third-party material

This repository contains material derived from two MIT-licensed skill sets.
Each licence asks that its copyright and permission notice travel with copies
or substantial portions, so both texts are kept at the repository root and
this file says which files they cover. "Copied" means the text matches an
upstream revision apart from small edits such as frontmatter; "edited" means
sections were added, cut or rewritten here.

## obra/superpowers

Copyright (c) 2025 Jesse Vincent. Licence: `LICENSE.superpowers`.
Source: <https://github.com/obra/superpowers>.

| File here | Upstream file | State |
|---|---|---|
| `skills/using-git-worktrees/SKILL.md` | `skills/using-git-worktrees/SKILL.md` | edited |
| `skills/diagnosing-bugs/references/root-cause-tracing.md` | `skills/systematic-debugging/root-cause-tracing.md` | copied |
| `skills/diagnosing-bugs/references/defense-in-depth.md` | `skills/systematic-debugging/defense-in-depth.md` | copied |
| `skills/diagnosing-bugs/references/condition-based-waiting.md` | `skills/systematic-debugging/condition-based-waiting.md` | copied |
| `skills/diagnosing-bugs/references/condition-based-waiting-example.ts` | `skills/systematic-debugging/condition-based-waiting-example.ts` | copied |
| `skills/writing-great-skills/testing-skills-with-subagents.md` | `skills/writing-skills/testing-skills-with-subagents.md` | edited |

`skills/pragmatic-testing/SKILL.md` was written in a fork of superpowers as a
replacement for its test-driven-development skill. `skills/landing` and
`skills/implementing` replaced superpowers skills and keep ideas from them
(worktree cleanup, the per-task spec review) in rewritten text.

## mattpocock/skills

Copyright (c) 2026 Matt Pocock. Licence: `LICENSE.mattpocock`.
Source: <https://github.com/mattpocock/skills>.

| File here | Upstream file | State |
|---|---|---|
| `skills/codebase-design/` (3 files) | `skills/engineering/codebase-design/` | copied |
| `skills/domain-modeling/` (3 files) | `skills/engineering/domain-modeling/` | copied |
| `skills/diagnosing-bugs/SKILL.md` | `skills/engineering/diagnosing-bugs/SKILL.md` | edited |
| `skills/diagnosing-bugs/scripts/hitl-loop.template.sh` | `skills/engineering/diagnosing-bugs/scripts/hitl-loop.template.sh` | copied |
| `skills/improve-codebase-architecture/SKILL.md` | `skills/engineering/improve-codebase-architecture/SKILL.md` | edited |
| `skills/improve-codebase-architecture/HTML-REPORT.md` | `skills/engineering/improve-codebase-architecture/HTML-REPORT.md` | copied |
| `skills/research/SKILL.md` | `skills/engineering/research/SKILL.md` | copied |
| `skills/resolving-merge-conflicts/SKILL.md` | `skills/engineering/resolving-merge-conflicts/SKILL.md` | copied |
| `skills/writing-great-skills/SKILL.md`, `GLOSSARY.md` | `skills/productivity/writing-great-skills/` | edited |

`interviewing`, `ticketing`, `implementing`, `reviewing`, `triage`, `retro` and
`handoff` were rebuilt on the shapes of mattpocock's `grilling`, `to-spec`,
`to-tickets`, `implement-spec`, `code-review`, `triage`, `retro` and `handoff`.
Their text was rewritten here.

## NautilusTrader

`skills/nt-contributing/references/` holds digests of the contribution and
coding rules in NautilusTrader's own documentation
(<https://github.com/nautechsystems/nautilus_trader>, LGPL-3.0-or-later),
written as paraphrase with a pointer to the source line of each rule. The
upstream documents are the source of truth.

## Fetched at run time, not redistributed

`skills/explainer/scripts/build_offline.py` downloads four font files from
`google/fonts` (SIL Open Font License 1.1) on first use and embeds subsets in
the page it builds. No font file is stored in this repository.
