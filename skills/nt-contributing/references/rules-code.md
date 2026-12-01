# NT code, test, commit and doc standards

> Digest of NautilusTrader's own docs, extracted from `develop` at 75a1812dc5 (2026-09-16). Paths are relative to the NT repo root. Line numbers are hints from that snapshot: when one misses, grep the quoted wording in the named file. The NT docs are the source of truth; this digest exists so a subagent can carry the rules without reading 14k lines.

# Comments / docstrings

- Leave **one blank line above** every comment block or docstring — coding_standards.md:26
- Use *sentence case*: capitalize first letter, rest lowercase unless proper nouns/acronyms — coding_standards.md:27
- No double spaces after periods — coding_standards.md:28
- **Single-line comments must not end with a period** unless the line ends with a URL or inline Markdown link — coding_standards.md:29
- **Multi-line comments** separate sentences with commas (not period-per-line); final line *should* end with a period — coding_standards.md:30
- Keep comments concise; explain only the non-obvious — coding_standards.md:31
- No emoji symbols in text — coding_standards.md:32
- **Rust** doc comments in **indicative mood** ("Returns the account ID", not "Return the account ID") — coding_standards.md:36, rust.md:591
- **Python** docstrings in **imperative mood** ("Return a cached client.") — python.md:56
- Spaces only, never hard tabs (all source files) — coding_standards.md:12
- Lines generally below **100 characters** — coding_standards.md:13
- American English spelling (`color`, `serialize`, `behavior`); `.typos.toml` enforces; `prek run typos --all-files` — coding_standards.md:14
- No `", got"` in error messages; use `", was"`, `", received"`, `", found"` — coding_standards.md:43, rust.md:290
- Use "hardcoded" (one word) — coding_standards.md:47
- Caught error variable is `e`: `Err(e)`/`|e|` in Rust, `except X as e:` in Python — coding_standards.md:49, rust.md:285
- Error messages and logs use full words ("price precision", not "price prec") — coding_standards.md:59
- Blank line above each `///` or `//!` doc comment — rust.md:180
- End public field and enum variant docs with a period — rust.md:592
- No box-style banner/separator comments in Rust modules (copyright header excepted) — rust.md:86
- No Arrange/Act/Assert separator comments in tests — rust.md:766

# Commit messages

- Subject: capitalized **imperative** verb (`Add`, `Fix`, `Improve`, `Refine`, `Update`, `Remove`, `Refactor`, `Standardize`) — coding_standards.md:143,148
- Subject must name the affected surface (crate, adapter, subsystem, type) — coding_standards.md:150
- Subject **≥ 10 characters** — coding_standards.md:151
- Subject target **≤ 60 characters**; hook warns without failing — coding_standards.md:152 [manual]
- Subject must **not** end with a period — coding_standards.md:155
- Subject must **not** contain `#<number>` in any position (hook rejects) — coding_standards.md:156
- Forbidden shapes: `feat(bybit): ...` (Conventional Commits), `fix: bug`, `Fixed ... .` (past tense + period), `Update stuff`, `Fix the post-only flag (#4544)`, `Fix PR #4544 review feedback` — coding_standards.md:169-176
- Do **NOT** use Conventional Commits syntax in commit messages **or pull request titles** — coding_standards.md:180
- Body separated from subject by a blank line — coding_standards.md:190
- Body lines **≤ 79 characters** — coding_standards.md:191
- Body bullets may keep imperative voice, need no terminating periods — coding_standards.md:192
- Issue refs in body, typically final line: `Resolves #4534` / `Related to #4547` — coding_standards.md:197
- Body should say *why*, not restate the diff — coding_standards.md:187 [manual]
- PR title short enough that appended `(#NNNN)` leaves ≤ 60 chars — coding_standards.md:205 [manual]

# Rust — error handling & panics

- Typed `Result<T, E>` for reusable library/domain API; `anyhow::Result<T>` for application/adapter orchestration; `CorrectnessResult<T>` for public input validation — rust.md:280-282
- Define typed errors with `thiserror` when callers inspect or recover — rust.md:284
- `anyhow::bail!` for early return; `anyhow::anyhow!` when an error value is required (e.g. `ok_or_else`) — rust.md:286
- `.context()` messages start **lowercase** (preserve leading proper noun/acronym caps) — rust.md:288
- Import only `anyhow::Context`; fully qualify `anyhow` macros and `anyhow::Result` — rust.md:239
- Contract ladder: types/lifetimes → `check_*` from `nautilus_core::correctness` → `new_checked()` + `new()` → `Result<T,E>` → `debug_assert!` → `assert!` — rust.md:258-265
- Never use `debug_assert!` for public input validation or a soundness condition — rust.md:267
- Prefix debug-assert messages with `Invariant:` and state the positive rule — rust.md:271
- Document reachable panics in public Rust APIs; panic message names the violated invariant — rust.md:311
- `clippy::panic`, `clippy::unwrap_used`, `clippy::expect_used` from `make clippy-strict-audit` are **review prompts**, not gates — rust.md:313-318 [manual]
- `clippy::panic_in_result_fn` is enforced by the required workspace Clippy gate — rust.md:320
- Add `#[must_use]` to constructors, accessors, pure conversions, consuming `with_*` methods — rust.md:221
- `#[allow(clippy::missing_errors_doc, reason = "...")]` — suppressions of `missing_panics_doc`/`missing_errors_doc` must carry a reason — rust.md:226-233
- `new_checked()` returns `CorrectnessResult`; `new()` wraps with `.expect_display(FAILED)`; document error on `new_checked`, panic on `new` — rust.md:435-451
- Use `bon` builder (`#[bon::bon]`, `start_fn = builder, finish_fn = build`) for long optional-field constructors; one validation path — rust.md:453-466
- `From` only for infallible complete conversions; `TryFrom` when source may be invalid; `FromStr` for parsing — rust.md:470-472
- Do not copy panicking `From<T: AsRef<str>>` into new APIs — rust.md:473
- Keep venue wire enums distinct from domain enums; convert explicitly at the boundary — rust.md:475
- `Price::from_decimal_dp`/`Quantity::from_decimal_dp`, `Money::from_decimal`; do not route wire values through `f64` constructors — rust.md:486-492

# Rust — logging

- Fully qualify log macros: `log::debug!`, `log::info!` — rust.md:358
- Messages start with a **capitalized word**, **no terminal period** — rust.md:359
- `// log-period-ok` on the call or within three lines above when a trailing period is part of the value — rust.md:360
- `INFO` for connection/client lifecycle, reconnection, reconciliation, mass-status summaries — rust.md:362
- `DEBUG` for subscription detail, per-order confirmations, instrument counts, auth, WebSocket internals — rust.md:364
- Warn/error only when handled locally; **do not log an error that still propagates** through `?` or `anyhow::bail!` — rust.md:366
- Blank line above a log call unless it is the function's first line — rust.md:368
- No stdout/stderr writes or process termination from production library code — rust.md:369

# Rust — imports, qualification, naming

- Imports at top of file/module; local import only when narrow scope materially improves clarity — rust.md:58
- Run `rustfmt`; do not hand-order imports — rust.md:175
- Import Nautilus domain types and use short names — rust.md:240
- Fully qualify Tokio time/sync/task paths; use `std::time::Duration` — rust.md:241
- Import `Debug`/`Display` traits; use `std::fmt::Formatter` and `std::fmt::Result` at the impl — rust.md:242-243
- Import `nautilus_actor!`/`nautilus_strategy!`, then call unqualified — rust.md:244
- `debug_struct(stringify!(TypeName))` in manual `Debug` impls — rust.md:246
- `// nautilus-import-ok` only where a macro/generated/conditional import requires a fully qualified Nautilus type — rust.md:248
- `// tokio-import-ok` only when fully qualified form or shared runtime cannot serve that site — rust.md:392
- Adapters use `nautilus_common::live::get_runtime` (not `live::runtime`); `get_runtime().block_on()` for sync→async — rust.md:389-390
- `#[tokio::test]` runtime in tests; `tokio::spawn()` valid there — rust.md:391
- `biased;` in `tokio::select!` on the DST path / control-plane paths — rust.md:403, testing.md:91
- Module decl order in `mod.rs`: `#[macro_use]` → public → `pub(crate)` → non-test `#[cfg]` → private → test-only; alphabetize within section, blank line between — rust.md:44-51
- Narrowest visibility; workspace denies unreachable `pub` — rust.md:54
- `const` before `static`/`thread_local!` at module top — rust.md:64
- Primary type + inherent impl near top; private fns/types below their callers — rust.md:69,80
- PyO3: prefix `#[pyo3(name = "...")]` Rust fn with `py_`; Rust-only wrapper types prefixed `Py` — rust.md:663-665
- PyO3 errors via `to_pyvalue_err`, `to_pytype_err`, `to_pyruntime_err`, `to_pykey_err`, `to_pyexception`, `to_pynotimplemented_err` — rust.md:667
- Domain integer enums use `frozen`, `eq`, `eq_int`, `from_py_object`, `rename_all = "SCREAMING_SNAKE_CASE"` — rust.md:682
- Never add PyO3 `hash` to an `eq_int` enum; implement `const fn __hash__(&self) -> isize { *self as isize }` — rust.md:684-695
- Stub annotations required: `gen_stub_pyclass` / `gen_stub_pyclass_enum` / `gen_stub_pymethods` / `gen_stub_pyfunction`, placed per the stated positions — rust.md:702-712
- Never hand-edit generated `.pyi` or `crates/**/src/python/` wrapper `///` docs; run `make py-stubs` and commit the artifacts — rust.md:718-726, 738
- Naming: `Execution` in public PascalCase type names (`BinanceExecutionClientConfig`); `Exec` reserved for `ExecAlgorithmId`/`ExecTester`/`exec_*`/venue terms — coding_standards.md:61-66
- `Live` qualifier only for real-time runtime semantics; omit from ordinary adapter client family — coding_standards.md:68-74
- Adapter factory configs named `<Venue>DataClientConfig` / `<Venue>ExecutionClientConfig` — coding_standards.md:76
- `bin/` sources snake_case, executable names kebab-case; `doc = false` on bin/example targets, `test = false` on bins — rust.md:159-161
- Library crate-type order: `rlib`, `staticlib`, `cdylib` — rust.md:162

# Rust — Cargo / feature flags

- Workspace inheritance for shared deps (`serde = { workspace = true }`); pin only when not workspace-managed — rust.md:94
- Blank-line-separated, alphabetized dependency groups; optional crates in their own group — rust.md:97-101
- Canonical section order: package, lints, library, features, cargo-machete, docs.rs, deps, dev-deps, build-deps, benches, bins, examples, tests — rust.md:102
- `[lints] workspace = true` on every crate with a lib or bin target — rust.md:105
- Adapter deps only in `# Adapter dependencies`; core crates must not depend on them — rust.md:106
- `[package.metadata.cargo-machete] ignored` lists only declared deps — rust.md:111
- Remove unused root `[workspace.dependencies]` / `[workspace.package]` entries — rust.md:112-114
- `[workspace] members` entries are literal paths (no globs) — rust.md:115
- `libfuzzer-sys` in adapters comes via `nautilus-live`, never directly — rust.md:117
- `[package]` prefix fields required as listed; omit `readme`; `publish`/`build`/`include` after `homepage.workspace` — rust.md:128-144
- Preserve the crate's existing default feature contract — rust.md:149
- Include `"python"` in every `extension-module` feature, next to `"pyo3/extension-module"` — rust.md:151
- Propagate `high-precision` to dependent crates storing/constructing fixed-point values — rust.md:152
- Document each public non-default feature once, alphabetically, under `## Feature flags` (README) and `# Feature Flags` (lib docs) — rust.md:154
- Only `nautilus-core` and `nautilus-model` may expose an `ffi` feature or `src/ffi` module — rust.md:838,846

# Rust — blank lines / formatting (hook + review)

- Blank line between functions (including tests) — rust.md:180
- Blank line above standalone `if`, `match`, `for`, `while`, `loop` — rust.md:182
- Blank line above task spawn calls, incl. `spawn_local`/`spawn_blocking` — rust.md:183
- Blank line before a `let` containing a multiline braced expression (unless it starts a block) — rust.md:184
- Blank line before a multiline struct literal or direct qualified `Type::new(...)` call — rust.md:185
- Blank line after a statement containing a multiline braced expression — rust.md:186
- Add only blank lines `rustfmt` preserves; skip macro bodies and `rustfmt::skip` regions — rust.md:195
- Use inline format args: `anyhow::bail!("Failed to subtract {n} months from {datetime}")` — rust.md:215-219
- **Review conventions only** (hook does not enforce): multiline statement spacing, construction spacing, `spawn_local`/`spawn_blocking` spacing — rust.md:206-211 [manual]

# Rust — rustdoc

- Doc comments on public items; private behavior via normal comment only when non-obvious — rust.md:585
- Module docs on public modules and non-obvious contracts; no boilerplate on private leaf modules — rust.md:587
- Rustdoc headings in **Title Case**: `# Examples`, `# Errors`, `# Panics`, `# Safety`, `# Notes`, `# Thread Safety`, `# Feature Flags` — rust.md:603-611
- Single condition = one sentence; multiple = bullets with terminating periods — rust.md:613-629
- `# Errors` only on fns returning `Result`/`PyResult`/`Option` — rust.md:631
- `# Panics` only when the fn can panic; remove rather than state "does not panic" — rust.md:631
- `// panics-doc-ok` / `// errors-doc-ok` immediately above the doc block for the stated exceptions — rust.md:635-638
- Annotate every doc fence: `rust`, `rust,no_run`, `ignore`, `compile_fail`, `text`, `bash`/`json`; prefer `no_run` over `ignore` — rust.md:644-653
- Put examples on public items — rust.md:656
- Match documentation density to neighboring items; no filler comments — rust.md:593 [manual]

# Rust — unsafe / FFI

- `# Safety` section on every unsafe fn stating the caller's complete obligations — rust.md:820, ffi.md:106
- `SAFETY:` comment directly above each unsafe operation — rust.md:822
- One `unsafe { ... }` block per unsafe operation (`unsafe_op_in_unsafe_fn` denied) — rust.md:824
- Always-on checks for null, alignment, provenance — rust.md:826
- Panics must never unwind across `extern "C"`; route through `nautilus_core::ffi::abort_on_panic` — ffi.md:18
- `CVec` from `Vec<T>` transfers ownership; foreign caller calls the matching `vec_drop_*` **exactly once** — ffi.md:30
- Empty `CVec` (`len==0`, `cap==0`) pointer is a sentinel and must not be dereferenced; use `CVec::into_vec` / `CVec::as_slice` — ffi.md:36-38
- Exported fn taking a caller `CVec`: must be `unsafe extern "C" fn`, have `# Safety`, validate `len`/`cap`/null, use the concrete element type — ffi.md:43-46
- No generic `cvec_drop`; add the type-specific drop beside its producer; test the empty sentinel — ffi.md:49-57
- Foreign-allocated memory must not be reconstructed as `Vec<T>` — ffi.md:61
- Every opaque-pointer constructor has a matching drop function — ffi.md:69
- Plug-ins: only `#[repr(C)]` types from `nautilus_plugin::boundary` cross the boundary; `String`, `Vec`, `Box<dyn Trait>` must never cross; panics must not unwind across it — plugins.md:52-56
- Plug-in: `nautilus_plugin!` once per artifact at module scope; `crate-type = ["cdylib"]` — plugins.md:29

# Rust — collections

- `IndexMap`/`IndexSet` for observable insertion-order iteration; `AHashMap`/`AHashSet` for hot lookup with no observable order; `HashMap`/`HashSet` for untrusted keys or external API — rust.md:563-568
- Make iteration deterministic when order affects emitted events, venue traffic, persisted output, or RNG consumption — rust.md:570-573
- `AHash` is not cryptographically secure — use `HashMap`/`HashSet` where hash-flooding resistance is a security boundary — rust.md:580

# Rust — tests

- `mod tests` for ordinary inline tests — rust.md:757
- `#[rstest]` instead of `#[test]`, **including for non-parameterized tests** — rust.md:758
- `#[tokio::test]` for a non-parameterized async test — rust.md:759
- `#[cfg(test)]` on test modules/files; no test behavior or interfaces in production code — rust.md:760
- JSON fixtures in the crate's `test_data/`, loaded with `include_str!` — rust.md:762
- Distinct non-default inputs, exact expected values; assert every stable field — rust.md:763
- Group assertions after setup and actions — rust.md:764, testing.md:242
- No Arrange/Act/Assert separator comments — rust.md:766
- Every workspace member appears exactly once in `CORE_CRATES`, `ADAPTER_CRATES`, or `NO_TEST_CRATES` in the `Makefile` — rust.md:767
- Parametrize with `#[case(...)]` when the same behavior applies to several inputs — rust.md:771-780
- Test specs: gate with `#[cfg(any(test, feature = "test-support"))]`, derive `bon::Builder` with `finish_fn = into_spec`, default event IDs via `test_uuid()`, forward `build()` through the production constructor, pin every default in one test — rust.md:784-794
- Property tests: prefix names `prop_`, retain `#[rstest]` inside `proptest!` — rust.md:811
- In tests compare `.as_decimal()` with `dec!(value)` — rust.md:492
- `unwrap`/`expect`/`panic!`/`assert` are fine inside tests — testing.md:244
- Do **not** capture log output to assert on log messages — testing.md:246
- Name tests after what they exercise; no need to encode assertions in the name — testing.md:239
- Prefer notification channel / `wait_until_async(...)` from `nautilus_common::testing` over polling; fixed sleep only when the window itself is under test — testing.md:274-279
- Prefer hand-written stubs over mocking frameworks; `MagicMock` only for call-count/arg assertions — testing.md:283
- No `debug_assert!` where no test can reach it — testing.md:70
- Do not duplicate a live spec acceptance card as an integration test — testing.md:76
- Do not assert language/framework guarantees (`Option::is_some` after `Some(..)`) — testing.md:77
- DST seam usage (time/task/runtime/signal via `nautilus_common::live::dst`, no `Instant::now()`/`SystemTime::now()`/`ctrl_c`/`thread::spawn`/`spawn_blocking`) — **"Enforcement is by review"** — testing.md:84-101 [manual]

# Python

- All function/method signatures **must** include type annotations — python.md:25
- PEP 604 unions (`Instrument | None`), not `Optional[Instrument]` — python.md:34-41
- Python 3.12 type parameter syntax for generics (`def first[T](...)`) — python.md:44
- `if foo is None:` / `is not None` — do not use truthiness for non-collections — python.md:11-15
- Use truthiness for empty collections (`if not my_list:`) — python.md:18
- NumPy docstring spec throughout — python.md:53
- Docstrings in **imperative mood** — python.md:56
- **No docstrings on private methods** (`_`-prefixed); exceptions only for very complex methods; prefer a short `#` comment — python.md:63-74
- PyO3 `#[getter]` for cheap side-effect-free attribute views; plain method for actions/allocations/args; gray-area getters that clone → method — python.md:78-91
- Do not call `Python::attach` from Tokio worker tasks in Python live trading; route through a runner event channel; keep callback bodies short; no adapter business logic in Python — python.md:110-115
- Ruff rules in `python/pyproject.toml`; ignores carry commented justifications — python.md:132
- `__all__` in each adapter `__init__.py` is the single source of truth, copied to `.pyi` by `python/generate_stubs.py` — coding_standards.md:104-107
- Keep the adapter facade thin: no raw HTTP/WebSocket clients, wire models, URL resolvers (`get_*_url`, `*_HTTP_URL`), or caches in `__all__` — coding_standards.md:117
- Do not hand-order `__all__`; `RUF022` owns sort order — coding_standards.md:123
- Free functions for stateless data ingestion; class only when instances retain state/resources — coding_standards.md:83-85
- Naming: `load_*` eager, `scan_*` lazy, `stream_*` incremental, `write_*` eager write, `sink_*` lazy/streaming write — coding_standards.md:91-95
- Ingestion names ordered verb → source → logical data → optional representation — coding_standards.md:97
- Wrapped args on a new line at the next logical indent (no hanging vanity alignment); closing paren on its own line at logical indent; trailing comma on hanging args — coding_standards.md:127-138

# Python tests

- pytest-style **free functions and fixtures**; **do not use test classes** — testing.md:253-255
- `@pytest.fixture` for shared setup; prefer `yield` fixtures when teardown is needed — testing.md:256
- `@pytest.mark.parametrize` for multiple inputs — testing.md:258
- Import model types from `nautilus_trader.model`, **not** `nautilus_trader._libnautilus` — testing.md:260
- Use `TestInstrumentProvider` / `TestDataProvider` from `python/tests/providers.py` — testing.md:262
- Unfinished-feature tests get `@pytest.mark.skip(reason="WIP: <description>")`, not deletion — testing.md:264
- Descriptive test names explaining the scenario, annotated `-> None` — python.md:119-129
- Do **not** probe Rust panic paths in-process with `pytest.raises(BaseException)` or similar broad catches — testing.md:162
- Run via `make pytest`, not pytest directly — testing.md:157
- `pragma: no cover` restricted to abstract-method `NotImplementedError` assertions and untestable final if-else conditions; remove when no longer applicable — testing.md:298-306

# Docs / Markdown

- ATX headings (`#`, `##`, ...); one H1 as the first heading — markdown_style.md:53-54
- **Title case for H1, sentence case for H2 and below** — markdown_style.md:55-56, docs.md:101
- No skipped heading levels; one blank line above and below each heading — markdown_style.md:57-58
- `index.md` exception: headings/nav links naming a document use that document's exact H1 capitalization — docs.md:105
- Capitalize proper nouns at any heading level — docs.md:108
- One blank line between paragraphs; **no consecutive blank lines** — markdown_style.md:61-62
- Prose line-length target **100-120 characters**; code blocks/tables/long links may exceed — markdown_style.md:63-66
- `-` for unordered lists; ordered lists only when sequence matters — markdown_style.md:69-70
- **Transitional:** `1.` for every ordered-list source item (MD029 disabled) — markdown_style.md:71, 214 [manual]
- One blank line before and after a list — markdown_style.md:75
- End list items with periods when they are complete sentences — docs.md:115
- Tables: GFM pipe tables, leading and trailing pipes, vertically aligned pipes — markdown_style.md:116-118
- Pad each column to its widest cell plus one space either side (Prettier default); pad delimiter cells (`| ----- |`, not `|-----|`) — markdown_style.md:119-124
- The `normalize markdown table padding` pre-commit hook rewrites tables to this form — markdown_style.md:125
- Prefer left-aligned text columns, right-aligned numeric columns; delimiter row matches intended alignment — markdown_style.md:126-127
- Avoid HTML tables unless Markdown cannot express the structure — markdown_style.md:128
- Backtick-fenced code blocks (not indented); **Transitional:** language on every opening fence, `text` for plain output (MD040 disabled) — markdown_style.md:142-144, 214 [manual]
- Inline code for commands, file names, functions, types, env vars, config keys, identifiers — markdown_style.md:146
- `*italic*` for emphasis, `**bold**` for strong; avoid meaningless emphasis — markdown_style.md:163-165
- Thematic break is three hyphens — markdown_style.md:169-173
- Descriptive link text; prefer inline links (reference-style when a destination repeats); avoid bare URLs; keep internal links relative; images need useful alt text — markdown_style.md:177-183
- Prefer portable Markdown over raw HTML — markdown_style.md:187
- UTF-8, LF endings, one trailing newline, no trailing whitespace / hard-break trailing spaces — markdown_style.md:195-198
- Do not hand-edit generated Markdown — markdown_style.md:46
- Do not reformat unrelated sections — markdown_style.md:209
- Admonitions: `:::note`, `:::info`, `:::tip`, `:::warning`, `:::danger` with the stated purposes; avoid overuse — docs.md:141-149
- Notes and descriptions have terminating periods and use sentence case — docs.md:69-71
- Support indicators: `✓` supported, `-` unsupported (not `✗`); italicize unsupported notes `*Not supported by <venue>*` / `*Not currently implemented*`; empty cells when no content — docs.md:85-90
- Reference code as `file_path::function_name` / `file_path::ClassName`, never line numbers — docs.md:96
- Tabs: list **Rust before Python** so Rust is the default; blank line above/below inner `<Tab>` content — docs.md:159, 175
- Active voice, present tense (future only for planned features); no filler words "basically", "simply", "just"; parallel structure in lists — docs.md:55-60 [manual]
- One Divio page type per page (`tutorials/`, `how_to/`, `concepts/`, `api_reference/`); link across types instead of inlining — docs.md:18-51 [manual]

# Shell scripts

- Bash is default; POSIX `sh` only when a supported caller cannot rely on Bash — shell.md:2, coding_standards.md:20
- `.bash` → `#!/usr/bin/env bash`; `.sh` → `#!/usr/bin/env sh`; keep the shebang even when invoked via `bash`/`sh` — shell.md:44-49
- Do not rename an existing script only to change its extension — shell.md:60
- Bash 3.2 language floor; avoid `declare -A`, `readarray`/`mapfile`, `${var,,}`/`${var^^}` — shell.md:70-76
- Prefer options supported by both GNU and BSD utilities (`sed -i.bak`, detect `sha256sum` vs `shasum -a 256`, avoid `readlink -f`, `grep -E` over `grep -P`, avoid `date +%N`) — shell.md:85-95
- Quote paths and expansions; resolve repo-relative paths from the script location, not the caller's cwd — shell.md:97-99
- Placement: `scripts/`, `scripts/ci/`, `.pre-commit-hooks/`, or beside the component — shell.md:107-111
- Naming: lowercase kebab-case under `scripts/` and component dirs; `test-<script-name>.bash`/`.sh` for regression scripts; lowercase snake_case `check_*`/`test_check_*` under `.pre-commit-hooks/` — shell.md:113-116
- Standalone Bash starts with `#!/usr/bin/env bash` + `set -euo pipefail`; POSIX `sh` uses `set -eu` — shell.md:125-131
- Validate required args/env before changing state; print usage and exit nonzero on invalid input — shell.md:136
- Quote parameter expansions; use Bash arrays for argument lists; **do not use `eval`** — shell.md:138
- Machine-readable output to stdout, diagnostics to stderr — shell.md:140
- **Do not end routine status output with a terminating period** (keep it for full explanatory sentences) — shell.md:142
- Temp files via `mktemp`, cleanup via `trap`, cleanup constrained to exactly the created paths — shell.md:144
- Bound retries, report the final failure, return nonzero when the operation does not complete — shell.md:146
- **Do not print secrets or enable command tracing around credentials** — shell.md:148
- Comments only for constraints or behavior the commands do not make clear — shell.md:150
- Executable bit only for scripts called as `./path`; sourceable files need none — shell.md:152
- A sourceable Bash file must not call `exit` or change the caller's shell options; use `${BASH_SOURCE[0]}`, not `$0` — shell.md:157-158
- Define `main` first, called functions below callers, `main "$@"` after all definitions — shell.md:160
- Keep `${{ github.ref }}`, permissions, secrets, runner selection in the workflow; script exit status must remain the step's exit status — shell.md:34-36
- Keep `$GITHUB_OUTPUT`/`$GITHUB_ENV` at the workflow boundary for scripts that are also local commands — shell.md:175
- `shfmt` (two-space indent, indented case branches, Bash parser) then ShellCheck; run `prek run shfmt --files <path>` and `prek run shellcheck --files <path>` — shell.md:181-190
- ShellCheck suppressions on the narrowest applicable line with a nearby reason; never repo-wide — shell.md:197
- Companion tests: `mktemp -d` isolated state removed on exit, fake commands via temporary `PATH`, exact output/exit-status/side-effect assertions, cover success + invalid input + dependency failure + cleanup, fail (not skip) when a required command is missing, registered in `make test-scripts` — shell.md:214-220
- Review checklist items (right owner for workflow/Make/script split, cwd independence, every call site uses the final filename) — shell.md:228-236 [manual]

# Security rules for ordinary code changes

*(security.md is scoped to the release pipeline; these are the parts that touch normal PRs.)*

- Use `HashMap`/`HashSet` where untrusted keys make hash-flooding resistance part of the security boundary — `AHash` is not cryptographically secure — rust.md:580
- Do not print secrets or enable tracing around credentials; pass secrets via environment or the tool's supported secret input — shell.md:148
- Fuzz targets required where untrusted/adversarial bytes cross a parser, decoder, or wire-format handler; goal is `Result::Err`, never panic/hang/leak — testing.md:46, 119-120
- Deserialize adapter payloads into wire models before constructing domain objects — rust.md:477
- Third-party GitHub Actions must be pinned to commit SHAs — security.md:33 [manual]
- Do not replace a release tag or GitHub release assets after publication — security.md:244 [manual]
- Manual crate publish requires an explicit `CRATES_IO_MANUAL_PUBLISH_EXCEPTIONS` entry plus `crates-manifest.json` `release_status: "manual_token_publish"` — security.md:246-249 [manual]
- Any future SLSA level claim must cite this architecture, name covered artifact classes, and add CI predicate validation — security.md:281 [manual]

# Rules explicitly NOT tooling-enforced (human/agent only)

- Multiline statement spacing, construction spacing, `spawn_local`/`spawn_blocking` spacing — "These remain review conventions" — rust.md:206-211
- `clippy::panic` / `unwrap_used` / `expect_used` audit findings — "Treat findings … as review prompts" — rust.md:313
- DST seam discipline — "The `surface` probe … does not check that callers actually use the seam. **Enforcement is by review.**" — testing.md:99-101
- Commit subject ≤ 60 chars — "The commit-message hook warns without failing … The project plans to enforce this limit in the future." — coding_standards.md:152
- PR title length so the appended `(#NNNN)` stays ≤ 60 chars — coding_standards.md:205
- Commit body content ("say why … rather than restate the diff") — coding_standards.md:187
- MD029 (`1.` ordered markers) and MD040 (fence languages) "remain disabled until existing documents receive separate mechanical migrations" — markdown_style.md:214-218
- MD060 checks pipe alignment but "ignores cell content" and does not check delimiter-cell padding — markdown_style.md:121-124
- Documentation density matching neighbors; "Do not add filler comments" — rust.md:593
- "Match nearby code when the tools do not settle a choice" — rust.md:31
- Docs tone/voice rules (active voice, present tense, no filler words, parallel lists) — docs.md:55-60
- Divio page-type separation — docs.md:18-51
- `check_test_network.py` is "a heuristic regression check: it does not resolve variable destinations, follow calls into other code, or enforce network isolation" — testing.md:144-146
- Shell review checklist (ownership split, cwd independence, filename propagation) — shell.md:228-236
- FFI review checklist (repr(C), panic containment, one release path per allocation, `# Safety` completeness, focused tests) — ffi.md:100-106
- Adapter facade thinness / `__all__` content judgment (only sort order is gated by RUF022) — coding_standards.md:117-123
- Callback-dispatch contract items listed as integration requirements, not implemented guarantees (root propagation on live channels, safe drain boundaries, busy-head detection, backend parity) — callback_dispatch.md:175-186
- Runtime conformance entries are "source references, not a record of a test run" — runtime_conformance.md:10

