# NT contribution process and policy rules

> Digest of NautilusTrader's own docs, extracted from `develop` at 75a1812dc5 (2026-09-16). Paths are relative to the NT repo root. Line numbers are hints from that snapshot: when one misses, grep the quoted wording in the named file. The NT docs are the source of truth; this digest exists so a subagent can carry the rules without reading 14k lines.

## 1. Flow: "I want to change X" → PR opened

- Never file a security vulnerability as a public issue; follow SECURITY.md instead — CONTRIBUTING.md:11
- Substantial change (new feature, integration, design change): open a GitHub issue or comment on an existing one, **then wait for a maintainer to agree on the problem and approach** before starting — CONTRIBUTING.md:34-36
- "Small, self-contained fixes, such as typos, obvious documentation corrections, or narrowly scoped bug fixes with focused tests, do not need prior agreement." — CONTRIBUTING.md:36-37 (echoed: README.md:632-634)
- PRs for substantial changes without prior discussion and agreement may be closed without review — CONTRIBUTING.md:37-39
- Before starting, check the issue and open PRs for an implementation already under review; do not submit a competing implementation — add context to the existing issue instead — CONTRIBUTING.md:41-43
- If an existing PR looks inactive: ask on it or its linked issue and wait for a maintainer to confirm the work is available before starting — CONTRIBUTING.md:43-45
- Check ROADMAP open-source scope first; read CODE_OF_CONDUCT.md — CONTRIBUTING.md:47-48 (also README.md:636)
- Sign the CLA before work can merge; CLA Assistant prompts automatically on first PR — CONTRIBUTING.md:50-51 (also README.md:638-640, :665)
- New integrations require discussion and approval **before any PR is opened** (RFC path) — CONTRIBUTING.md:53-59
- Put the change in the right package: Rust workspace `crates/`, PyO3 Python package `python/`; see MIGRATION_V2.md for ports from legacy v1 on `develop_v1`; if unsure, ask in the issue — CONTRIBUTING.md:61-65
- Fork the repo and branch from `develop`; merge upstream changes regularly to keep the fork current — CONTRIBUTING.md:69
- Install pinned dev tools + hooks: `cargo install cargo-binstall --locked`, `make install-tools`, `prek install` (installs both hook types) — CONTRIBUTING.md:75-81
- Include tests covering changed behavior/logic; run `make cargo-test` (Rust) and `make pytest` (Python) locally — CONTRIBUTING.md:90-94
- Rust tests must use `#[rstest]`, not `#[test]`, including non-parameterized ones (pre-commit enforces); `#[tokio::test]` allowed for async — CONTRIBUTING.md:96-98
- Docs changes follow `docs/developer_guide/docs.md`; sentence case for headings H2 and below — CONTRIBUTING.md:100-103
- Open a PR only when the change is complete, locally validated, and review-ready — unless a maintainer asks for an early draft — CONTRIBUTING.md:109-110
- Do not use draft/WIP PRs as a development workspace; iterate on your branch before opening — CONTRIBUTING.md:110-112
- Run `make format`, then `make pre-commit`, and confirm it passes before opening a PR **or pushing an update to one** — CONTRIBUTING.md:118-119
- Run all tests relevant to the change locally; summarizing validation in the PR is optional, exact commands/full output not required — CONTRIBUTING.md:120-121
- Changed PyO3 bindings or the Rust docs behind them → run `make py-stubs` and commit generated output (CI fails on drift; never hand-edit) — CONTRIBUTING.md:122-124
- New Rust files need the standard copyright header — CONTRIBUTING.md:125-126
- Optional higher assurance: `make pre-flight` (does not replace `make pre-commit`) — CONTRIBUTING.md:135-136
- CI confirms locally validated work; do not use an open PR as the primary development loop — each push starts another CI run, cancels in-progress work, and obscures failures — CONTRIBUTING.md:140-143
- Batch related corrections into coherent updates: fix locally → rerun checks/tests → push one complete update — CONTRIBUTING.md:145-146
- If a platform/access/local-resource constraint blocks a relevant check, discuss with a maintainer before requesting review and state it clearly in the PR — CONTRIBUTING.md:146-148
- Open the PR **against `develop`** with a concise summary and reference to any relevant issue; keep it small and focused — CONTRIBUTING.md:152-153 (also README.md:644; branch roles README.md:217-219)
- PR description must be accurate, specific, easy to review; remove generic/bloated prose — CONTRIBUTING.md:155-156
- Opening a PR = confirming you read CONTRIBUTING.md (and AI_POLICY.md if AI used) and that you understand and can explain every change and all PR-description info — CONTRIBUTING.md:158-160
- Expect a response within a couple of days — CONTRIBUTING.md:162
- Review bar: "all pull requests are held to a very high standard for correctness, reliability, testing, clarity, and maintainability"; maintainers may decline when review/maintenance cost is disproportionate to value; blocking feedback must be resolved before merge — CONTRIBUTING.md:15-24
- New-integration path is 3 steps: RFC issue first → maintainer evaluation (stability, demand, technical fit, bandwidth) → PR only if approved — ROADMAP.md:83-98

## 2. AI_POLICY.md hard requirements

- AI may assist, but "active human thinking and judgment remain essential"; AI-assisted work held to the same quality standard — AI_POLICY.md:3-5
- "The human contributor remains responsible for every issue, change, review, and comment they submit." — AI_POLICY.md:9-10
- Before submitting: review in full, verify, understand and be able to explain every part — including *why* it fits the architecture and maintained scope — AI_POLICY.md:12-14
- Do not submit speculative, untested, or unnecessarily complex output for maintainers to validate — AI_POLICY.md:14-15
- "A human must choose the work, direct the implementation, and verify the result. They must authorize every public interaction with GitHub and remain accountable for each one." — AI_POLICY.md:17-19
- Agents must not act on GitHub without explicit human direction/authorization: opening or editing issues or PRs, requesting review, tagging/pinging maintainers, posting comments, responding to maintainers — AI_POLICY.md:19-22
- Fully autonomous contributions (agent acting without meaningful human direction and review) are not accepted — AI_POLICY.md:22-23
- Do not use AI to copy, rewrite, or disguise third-party code you could not otherwise submit under the CLA — AI_POLICY.md:25-26
- AI tools/agents must not accept the CLA, certify authorship or licensing rights, or make equivalent legal representations for a contributor — AI_POLICY.md:28-29
- Independent critical review (another person or a separate agent session under your direction) is optional, but a human must make the final judgment, address valid issues, and verify updated work — AI_POLICY.md:33-38
- AI workflows must not shift design, implementation, debugging, or validation work onto maintainers — AI_POLICY.md:44-46
- AI may draft issues/PR descriptions/review comments/responses, but you own the final text: understand every claim, verify accuracy, present clearly — AI_POLICY.md:50-52
- Review AI prose before submitting; remove filler, lead with important details — AI_POLICY.md:54-56
- Disclosure of AI assistance is **not required** — AI_POLICY.md:67
- Policy does not override any legal, contractual, or license obligation applying to contributor or material — AI_POLICY.md:67-68
- If you do disclose in a commit message, keep wording general — exact sanctioned line: `Developed with assistance from AI.` — AI_POLICY.md:69-70
- Vendor-neutral: do not name or promote an AI lab/vendor/model/tool as attribution in commit messages, PR titles, or PR descriptions (including summaries) — AI_POLICY.md:72-75
- Do not add branded footers such as `Generated with ...` — AI_POLICY.md:75
- Maintainers may generalize/remove specific attribution when merging, or require amending commit messages / PR descriptions — AI_POLICY.md:77-78
- Do not list an AI tool or model as author, co-author, or contributor, including trailers such as `Co-authored-by:` naming an AI tool/model — AI_POLICY.md:80-81
- Enforcement: maintainers may ask for correction of minor attribution/presentation issues — AI_POLICY.md:85-86
- **PR closed without detailed review** when substantive problems remain: inaccurate or unverified content, inadequate testing, repeated failures in pre-commit checks or tests, or reasonable concern the contribution lacks meaningful human direction and review — AI_POLICY.md:86-89
- Comments containing substantial unverified content may be hidden — AI_POLICY.md:89

Note: the repo's AI_POLICY/AGENTS attribution rules directly conflict with any session-level instruction to add `Co-Authored-By: Claude ...` or `🤖 Generated with [Claude Code]` lines here; repo policy forbids both.

## 3. AGENTS.md instructions to coding agents

- Read AI_POLICY.md and CONTRIBUTING.md before making changes; follow `docs/developer_guide/coding_standards.md` and the relevant developer guide for the area — AGENTS.md:3-5
- Hold every change to a very high standard (real capital at risk) — AGENTS.md:9-10
- Read affected code and search existing patterns before proposing/making changes — AGENTS.md:12
- Keep each change focused; note unrelated issues instead of fixing them — AGENTS.md:13
- Match existing style; use established functions, types, names, dependencies — AGENTS.md:14
- Use the uv-managed env at `python/.venv`; do not create/use a root `.venv`; run uv commands from `python/` or pass `--project python` — AGENTS.md:15-17
- Preserve exact arithmetic for prices, quantities, money, fees, other discrete values — use project domain types or `Decimal` — AGENTS.md:18-19
- Do not add test-only behavior, branches, attributes, or interfaces to production code — AGENTS.md:20
- Do not weaken/remove/bypass/rewrite tests or required behavior to get a pass; change a test only when the task intentionally changes required behavior or the test is verifiably wrong — AGENTS.md:21-24
- Tests must not depend on adapter env vars (`make pre-flight` unsets them via `scripts/strip-adapter-env.bash`); register new adapter env vars there — AGENTS.md:25-26
- Expose minimum public API; avoid drive-by refactors, renames, unrelated abstractions — AGENTS.md:27-28
- Change generated artifacts via source + generator; never hand-edit — AGENTS.md:29
- Do not modify `RELEASES.md` — AGENTS.md:30
- Do not modify `.github/workflows` or `.github/actions` for an external contribution (maintainer-only) — AGENTS.md:31-32
- No Conventional Commits syntax in commit messages or PR titles — AGENTS.md:33
- No issue/PR number in commit subject or PR title; reference from the commit body — AGENTS.md:34-35
- Run the smallest relevant test while developing; before opening/updating a PR run `make format`, `make pre-commit`, and all relevant tests locally and confirm they pass — AGENTS.md:41-44
- If a required check cannot run, report the limitation and do not claim the change is ready — AGENTS.md:43-44
- Follow the PR template when preparing the PR description — AGENTS.md:44-45
- Validation is evidence only for the exact tested change; rerun affected checks after any later edit or rebase — AGENTS.md:47-48
- `make pre-flight` for higher assurance — AGENTS.md:50-51
- CI is confirmation, not a development loop or substitute for local compute; if a maintainer asks for an early draft, agree on its scope before opening it; batch review fixes into one coherent update — AGENTS.md:53-56
- Base work on `develop` and target `develop` — AGENTS.md:60
- Do not commit, amend, push, or change remote state unless the user explicitly asks — AGENTS.md:61
- Do not open/edit/comment on/review/interact with GitHub issues or PRs unless the user explicitly asks — AGENTS.md:62-64
- When drafting, preserve the contributor's choices and voice rather than generic prose — AGENTS.md:65-67
- Disclosure/attribution rules mirrored for agents: general wording `Developed with assistance from AI.`, no vendor naming, no AI author/co-author, no `Co-authored-by:` for AI, no `Generated with ...` footers — AGENTS.md:71-81

## 4. PR template checklist + issue template fields (verbatim-ish)

PR template — .github/pull_request_template.md
- Banner: PRs held to a very high standard for correctness, reliability, testing, clarity, maintainability — :3-4
- "External contributions must not modify files under `.github/workflows` or `.github/actions`; workflow changes are maintainer-only." — :6-7
- Title rule: capitalized, imperative subject naming the affected surface (e.g. "Fix Bybit post-only rejection flag"); NOT Conventional Commits (`feat:`, `fix:`); do not add "(#9999)"; aim for ≤60 characters — :9-12
- [ ] "A maintainer agreed on the problem and approach in an issue, or this is a small, self-contained fix that does not need prior discussion" — :14-15
- [ ] "I have read and followed CONTRIBUTING.md and, if I used AI, AI_POLICY.md" — :16-19
- [ ] "I understand and can explain every submitted change and all information in this PR description" — :20
- [ ] "This change is complete, locally validated, and ready for review, or a maintainer requested this draft" — :21-22
- [ ] "I ran `make format`, then ran `make pre-commit` locally and confirmed it passed, or I described an agreed limitation below" — :23-24
- [ ] "I ran all relevant tests locally, no tests apply to this change, or I described an agreed limitation below" — :25-26
- [ ] "I have not modified `RELEASES.md` (maintainers keep it current to avoid merge conflicts)" — :27
- Summary: brief, accurate *what*/*why*/impact (2-3 sentences); remove generic or bloated prose; "Do not add branded footers or attribution that names a specific AI lab, vendor, tool, or model." — :29-34
- Related issues/PRs: list e.g. `Closes #123`, `Related to #456` — :36-38
- Type of change (select all): Bug fix (non-breaking) / New feature (non-breaking) / Improvement (non-breaking) / Breaking change (impacts existing behavior) / Documentation update / Maintenance / chore — :40-49
- Breaking change details: impact + migration steps — :51-53
- Documentation: [ ] follows style guide (`docs/developer_guide/docs.md`); [ ] for PyO3 binding or wrapped Rust doc changes, ran `make py-stubs` and committed generated output — :55-58
- Testing: "**New or changed logic must be covered by tests.**" select all: [ ] already covered by test suite; [ ] added/updated tests; [ ] no logic changed (docs, comments, metadata only) — :60-66
- Optional validation summary; if a relevant check could not run, state why and the limitation discussed with a maintainer — :68-70

Bug Report — .github/ISSUE_TEMPLATE/bug_report.md
- Use only for issues matching the **Bug** definition (behavior contradicting documented/intended design); auto-applies `bug` label, triaged higher priority — :10-21
- Expectation mismatches and design-level concerns → Discussions or RFCs, not bug reports; absence of a feature = enhancement request, not expectation mismatch — :22-23
- Confirmation checkboxes: "I've re-read the relevant sections of the documentation." / "I've searched existing issues and discussions to avoid duplicates." / "I've reviewed or skimmed the source code (or examples) to confirm the behavior is not by design." / "I've tested this issue using a recent pre-release or development wheel (`2.0.0rcN`, `dev` develop, or `a` nightly) and can still reproduce it." — :29-33
- `pip install -U nautilus_trader --pre` (the `--pre` flag is required) and branch dev wheels via `--index-url https://packages.nautechsystems.io/simple` — :38-49
- Fields: Expected behavior; Actual behavior; Steps to reproduce (1./2./3., ideally from the Minimal Reproducible Example template); Code snippets or logs; Specifications — :53-73
- Specifications fields (run the given python snippet and paste): OS platform, Python version, `nautilus_trader` version, Installed from (PyPI wheel, package index wheel, or built from source), Adapter/venue (if applicable) — :75-97

Feature Request — .github/ISSUE_TEMPLATE/feature_request.md
- Labels `enhancement`; check open-source scope first; broad changes, major refactorings, and process changes belong in an RFC instead; new venue integrations always start as an RFC — :4, :10-13
- [ ] "I've searched existing issues and discussions to avoid duplicates." — :15
- Fields: Problem statement (problem + current limitations); Proposed solution; Example usage (python code block); Alternatives considered (and why this one); Additional context — :17-37

RFC — .github/ISSUE_TEMPLATE/rfc.md
- Labels `RFC`; for significant changes: new features, major refactorings, process improvements, broad impact — :4, :12-14
- New venue integrations always start here — :16-20
- [ ] "I've searched existing issues and discussions to avoid duplicates." — :24
- [ ] "I have no other RFC open. Please keep to one at a time so each proposal gets the attention it deserves." — :25-26
- Fields: Context (what you propose); Considerations (tradeoffs e.g. performance vs complexity, technical feasibility, user impact); Alternatives — :28-40

Issue config — .github/ISSUE_TEMPLATE/config.yml
- `blank_issues_enabled: false` — must use one of the three templates — :1
- General questions ("How do I achieve x?") → Discussions; chat → Discord — :2-8

## 5. Things that get a PR rejected / closed

- Substantial change opened without prior discussion and maintainer agreement → may be closed without review — CONTRIBUTING.md:37-39
- Competing implementation of work already under review → don't submit — CONTRIBUTING.md:41-43
- Editing `RELEASES.md` → forbidden (maintainers keep it current; avoids merge conflicts) — CONTRIBUTING.md:127, AGENTS.md:30, .github/pull_request_template.md:27
- Conventional Commits syntax in commit messages or PR titles → forbidden; PR title becomes the squash-merge commit subject — CONTRIBUTING.md:128-130, .github/pull_request_template.md:10-11
- Issue/PR number in commit subject or PR title (incl. trailing `(#9999)`) → forbidden, squash merge appends it; use `Resolves #4534` in the commit body — CONTRIBUTING.md:131-133
- Missing tests for new/changed logic → blocking; "New or changed logic must be covered by tests." — .github/pull_request_template.md:62, CONTRIBUTING.md:90
- Stale/uncommitted `make py-stubs` output → CI fails on drift — CONTRIBUTING.md:122-124
- Scope creep / drive-by refactors, renames, unrelated abstractions, oversized PRs → keep small and focused — AGENTS.md:13,:27-28, CONTRIBUTING.md:153
- External PR touching `.github/workflows` or `.github/actions` → maintainer-only, not allowed — .github/pull_request_template.md:6-7, AGENTS.md:31-32
- Many other paths need `@nautechsystems/core` code-owner review: Cargo.toml/Cargo.lock/crates Cargo.toml, rust-toolchain.toml, deny.toml, security-audit.toml, .cargo/, .supply-chain/, python/pyproject.toml, python/uv.lock, Makefile, .config/nextest.toml, .pre-commit-config.yaml, .nautilus-engineering*, .pre-commit-hooks/, rustfmt.toml, clippy.toml, .taplo.toml, .markdownlint.jsonc, .yamllint.yaml, .gitignore, .gitattributes, .docker/, .dockerignore, scripts/, .codecov.yml, SECURITY.md, CODEOWNERS — .github/CODEOWNERS:12-81
- Draft/WIP PR used as a dev workspace, or frequent incremental pushes burning CI → explicitly discouraged; batch updates instead — CONTRIBUTING.md:110-112, :140-146
- Unresolved blocking review feedback → PR does not merge — CONTRIBUTING.md:22-24
- Disproportionate review/maintenance cost vs value → maintainers may decline — CONTRIBUTING.md:21-22
- Inaccurate/unverified content, inadequate testing, repeated pre-commit/test failures, or apparent lack of human direction → closed without detailed review — AI_POLICY.md:85-89
- Branded AI attribution/footers or AI co-author trailers → must be amended/removed — AI_POLICY.md:72-81, .github/pull_request_template.md:33-34
- Unsigned CLA → cannot merge — CONTRIBUTING.md:50-51
- No explicit force-push rule appears in any of these files; the closest rules are "batch related corrections into coherent updates" and "do not push/change remote state unless the user explicitly asks" — CONTRIBUTING.md:145-146, AGENTS.md:61

## 6. ROADMAP.md: wanted / unwanted contributions, alignment

- "Bug fixes and roadmap priorities take precedence over feature requests"; PRs for improvements and new features are still always welcome — ROADMAP.md:9-11
- Aligned work = the three priorities: stabilize the Rust-native core (PyO3 bindings/interop, close feature/API gaps fitting current scope, benchmark and tune hot paths); improve docs and tutorials; improve code ergonomics (type annotations/import resolution, naming and API consistency, config/setup friction, module/namespace refactors) — ROADMAP.md:21-40
- Also-planned enhancements: more venue/data-provider adapters; backtest engine features; order book execution dynamics (user order interactions, persistent book changes, microstructure sims); backtest visualization for local single-node workflows (plots, tear sheets, not full UI dashboards) — ROADMAP.md:44-49
- In scope: high-performance single-node backtesting that accurately simulates live trading; live trading on single-node infrastructure; community-contributed integrations for venues/data providers — ROADMAP.md:58-62
- Out of scope (do not propose): UI dashboards or frontends; distributed/massively parallel backtesting orchestration (built-in distributed runner); integrated hyper-parameter optimization or built-in AI/ML tooling; additional external integrations such as cloud services, databases, monitoring tools unless explicitly listed — ROADMAP.md:64-69
- New integrations: limited bandwidth for new official ones; RFC first (suitability, roadmap alignment, maintenance), maintainer evaluation, PR only after agreement; must follow existing Rust-based adapter patterns; inclusion still depends on long-term sustainability and resources; must fit the professional, performance-focused, high-reliability philosophy — ROADMAP.md:71-98
- For adapter tiers/community listings/support boundaries see ADAPTERS.md; for naming rules and disclaimers on independent projects see TRADEMARK.md — ROADMAP.md:100-102
- Live task tracking is the Kanban board (github.com/orgs/nautechsystems/projects/3); priorities may shift — ROADMAP.md:6-7

## README Contributing/Community (only the rules)

- Open an issue to discuss problem + approach before a substantial change; small self-contained fixes need no prior agreement — README.md:631-634
- Review the open-source scope before starting — README.md:636
- Follow CONTRIBUTING.md; sign the CLA — README.md:638-640, :665
- "Pull requests should target the `develop` branch (the default branch)." — README.md:644
- Branch roles: `master` = latest release/production, `nightly` = daily snapshot of develop (merged 14:00 UTC), `develop` = active contributor/feature branch — README.md:217-219
- Community/Discord is for chat and announcements; official comms only via nautilustrader.io, GitHub, Discord, @NautilusTrader on X; report suspicious activity to info@nautechsystems.io — README.md:650-660

