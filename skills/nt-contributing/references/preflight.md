# NT environment setup and pre-flight commands

> Digest of NautilusTrader's own docs, extracted from `develop` at 75a1812dc5 (2026-09-16). Paths are relative to the NT repo root. Line numbers are hints from that snapshot: when one misses, grep the quoted wording in the named file. The NT docs are the source of truth; this digest exists so a subagent can carry the rules without reading 14k lines.

## 1. One-time machine setup (verbatim, in order)

Source: `docs/developer_guide/environment_setup.md:26-72` (quick path), detail at `:78-252`.

Platform tools first — Ubuntu (`environment_setup.md:33-36`) / macOS (`:38-40`):
```bash
sudo apt-get update
sudo apt-get install -y build-essential clang lld curl git make pkg-config
# macOS: xcode-select --install
```
Then (`environment_setup.md:44-72`):
```bash
git clone --branch develop https://github.com/nautechsystems/nautilus_trader
cd nautilus_trader

curl https://sh.rustup.rs -sSf | sh
source "$HOME/.cargo/env"

curl -LsSf https://astral.sh/uv/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

cargo install cargo-binstall --locked
make install-tools
./scripts/install-capnp.sh

make sync
source python/.venv/bin/activate

export PYO3_PYTHON="$PWD/python/.venv/bin/python"

if [ "$(uname -s)" = "Linux" ]; then
  PYTHON_LIB_DIR="$("$PYO3_PYTHON" -c 'import sysconfig; print(sysconfig.get_config_var("LIBDIR"))')"
  export LD_LIBRARY_PATH="$PYTHON_LIB_DIR${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi

export PYTHONHOME="$("$PYO3_PYTHON" -c 'import sys; print(sys.base_prefix)')"

prek install
make build-debug
```
Rules attached:
- `cargo install cargo-binstall --locked` is a one-off prerequisite of `make install-tools`; enforced by `check-binstall-installed` (`Makefile:737-744`, `environment_setup.md:130-140`).
- `make install-tools` installs: cargo-audit, cargo-deny, cargo-edit, cargo-llvm-cov, cargo-nextest, cargo-vet, cargo-codspeed, cargo-fuzz, cargo-hawk, cargo-machete, cbindgen, flamegraph, lychee, prek, osv-scanner, uv (`environment_setup.md:102-112`; `Makefile:585-598`). Versions come only from `.nautilus-engineering/tools.toml`, `Cargo.toml [workspace.metadata.tools]`, `rust-toolchain.toml`, `python/pyproject.toml`, `tools.toml` (`environment_setup.md:142-167`).
- capnp is NOT installed by `install-tools`; version pinned in `.nautilus-engineering/tools.toml`; install via `./scripts/install-capnp.sh`, `brew install capnp`, source build, or `choco install capnproto`; verify `capnp --version` (`environment_setup.md:12-14, 114-115, 406-445`).
- Optional toolchains: `rustup toolchain install nightly` (cargo-fuzz), `rustup toolchain install "$(bash scripts/tool-version.sh nightly)" --profile minimal` (docs.rs check) (`environment_setup.md:117-128`).
- Env vars are Linux/macOS-required for PyO3; `PYTHONHOME` required for `make cargo-test`; `LD_LIBRARY_PATH` Linux-only (`environment_setup.md:208-244`). Fish variants at `:226-235`.
- venv lives at `python/.venv` only. Remove any `UV_PROJECT_ENVIRONMENT` export; do not create a root `.venv` (`environment_setup.md:189-206`; `AGENTS.md` working rules).
- Re-run `prek install` after hook-type changes (`environment_setup.md:177`).
- Services for integration tests: `make init-services` (`environment_setup.md:508-536`).

## 2. Per-change pre-flight before a PR

Minimum required by docs (`environment_setup.md:179-187`; `AGENTS.md` "Pull request readiness"):
```bash
make format
make pre-commit
# plus all tests relevant to the change
```
Expansions:
| Step | Command | Expands to (`Makefile`) | Covers |
|---|---|---|---|
| Format | `make format` | `cargo +nightly fmt`; `uv run --project python --no-sync ruff format . --config python/pyproject.toml --force-exclude` | `Makefile:430-433` |
| Lint | `make check-code` | `cargo clippy --locked --workspace --lib --tests --features "$(CARGO_FEATURES)" --profile nextest -- -D warnings`; `ruff check . --fix` | `Makefile:443-448`; `HYPERSYNC=true` adds hypersync |
| Lint (all targets) | `make check-all-targets` | `cargo clippy --locked --workspace --all-targets --features "$(CARGO_FEATURES),examples" --profile nextest -- -D warnings` | `Makefile:464-468` |
| Lint (std precision) | `make check-code-standard-precision` | clippy with `--workspace --exclude nautilus-blockchain --no-default-features --lib --tests --features "ffi,python"` | `Makefile:450-454`, `208` |
| Lint (DST sim) | `make check-code-sim` | clippy over SIM_PACKAGES `--features simulation` with `RUSTFLAGS=--cfg madsim` | `Makefile:456-462` |
| Clippy strict | `make clippy` / `clippy-fix` / `clippy-fix-nightly` / `clippy-pedantic-crate-<crate>` | `cargo clippy --locked --all-targets --all-features -- -D warnings` (+`--fix`, +pinned nightly, +pedantic/unwrap/expect/todo) | `Makefile:521-548` |
| Docs | `make docs` = `docs-python` + `docs-rust` | `sphinx-build -M html ./docs/api_reference ./api_reference`; `cargo +nightly doc --locked --all-features --no-deps --workspace` | `Makefile:621-635` |
| Docs (docs.rs) | `make docsrs-check` | `cargo +$(DOCSRS_TOOLCHAIN) hack --workspace ... doc --locked --no-deps` with `DOCS_RS=1`, `RUSTDOCFLAGS=--cfg docsrs -D warnings` | `Makefile:637-647` |
| Docs (markdown/links) | `make check-markdown`, `make docs-check-links` | markdownlint-cli2 + table check; lychee | `Makefile:661-698` |
| Rust tests | `make cargo-test` | `cargo nextest run --locked --workspace --lib --tests --features "$(CARGO_FEATURES)" --no-fail-fast --profile $(NEXTEST_PROFILE) --cargo-profile $(CARGO_CI_PROFILE)` | `Makefile:920-930` |
| Rust doctests | `make cargo-test-doc` | `cargo test --locked --quiet --doc --workspace --features ... --profile $(CARGO_CI_PROFILE)` (nextest cannot run doctests) | `Makefile:964-978` |
| Stubs | `make py-stubs` | runs `python generate_stubs.py` when inputs change; required after changing exported Rust types/signatures | `Makefile:356-364`; `adapters.md:1929-1932` |
| Stub drift | `make check-generated-drift` | `scripts/ci/check-generated-drift.bash` — generated stubs/docstrings must be committed | `Makefile:366-368` |
| Python tests | `make pytest` (depends on `build-debug`) | pytest over `python/tests/` (splits out `tests/unit/test_live_node.py`) | `Makefile:1369-1373` |
| Pre-commit | `make pre-commit` | `prek run --all-files` | `Makefile:435-439` |
| Full gate | `make pre-flight` | see below | `Makefile:485-515` |

`make pre-flight` (`Makefile:485-515`): refuses to run with unstaged changes (`git add .` first), runs everything under `scripts/strip-adapter-env.bash` (all adapter env vars unset), then in order: `sync` → `format` → `test-scripts-quiet` → `check-code EXTRA_FEATURES="capnp,hypersync"` → `check-code-sim` → `cargo-test-sim` → `cargo-test-extras` → `cargo-test-postgres-changed` → `build-debug` → `check-generated-drift` → `pytest` → `pytest-doctest ty` → `pytest-isolated` → `security-audit`. Exports `CARGO_TARGET_DIR=$(TARGET_DIR)`.

## 3. Test targets by scope

- Single Rust crate: `make cargo-test-crate-<crate_name>` → `cargo nextest run --locked --lib -p <crate> --features "$(./scripts/crate-test-features.sh <crate>)"` (`Makefile:1100-1104`); coverage variants `cargo-test-coverage-crate-<crate>` / `cargo-test-coverage-crate-html-<crate>` (`Makefile:1106-1121`, accept `FEATURES=`).
- Adapters: `make cargo-test-adapters` (workspace-compiled lane, filterset over `ADAPTER_CRATES`, `Makefile:276-282, 1015-1025`). A single adapter = `make cargo-test-crate-nautilus-<adapter>`.
- Core crates: `make cargo-test-core` (workspace compile + filterset) vs `make cargo-test-core-local` / `cargo-test-core-selected` (direct `-p` selection, faster local compile) (`Makefile:986-1013`); debug variants `cargo-test-core-debug`, `cargo-test-core-local-debug` (`Makefile:1052-1062`).
- Whole workspace: `cargo-test`, `cargo-test-extras` (= `cargo-test EXTRA_FEATURES="capnp,hypersync"`, `Makefile:932-934`), `cargo-test-lib`, `cargo-test-debug`, `cargo-test-standard-precision`, `cargo-test-coverage`, `cargo-test-coverage-html`, `cargo-test-doc`, `cargo-test-sim`.
- Miri: `cargo-miri`, `cargo-miri-core`, `cargo-miri-core-ffi`, `cargo-miri-model`, `cargo-miri-plugin` (`Makefile:1194-1254`).
- Python: `make pytest`, `make pytest-doctest`, `make pytest-isolated`, `make pytest-memray`, `make pytest-collect-fast`, `make ty` (`Makefile:1360-1392`).
- Scripts: `make test-scripts` (`Makefile:859-904`).
- Integration tests needing services: `make init-services` (= `start-services` + 10s wait + `init-db`, `Makefile:1325-1332`); also `start-services`, `stop-services`, `purge-services`, `init-db`. Single service: `docker compose -f .docker/docker-compose.yml up -d postgres` (`environment_setup.md:518-521`). PostgreSQL lane: `make cargo-test-postgres-ci` / `cargo-test-postgres-changed` (runs only when staged files in `POSTGRES_BOOTSTRAP_INPUTS` changed, `Makefile:936-962`). Large fixtures: `cargo run --locked -p nautilus-testkit --bin prepare-test-data` (`test_datasets.md:16-18`).
- Subsets: nextest filtersets via `-E` (see `SIM_FILTERSET`, `Makefile:212-217`); `EXTRA_FEATURES="capnp,hypersync"`, `HYPERSYNC=true`, `DEFI=false`, `FAIL_FAST=true`, `NEXTEST_VERBOSE=true`, `NEXTEST_PROFILE=ci`, `NEXTEST_TEST_THREADS=8`, `V=1` (`Makefile:34-47, 82-86, 157-183`; `environment_setup.md:538-550`).

## 4. Benchmarks: when required, and the templates

Required when (`BENCHMARKING.md:83-96, 136-138`; `benchmarking.md:54-58`):
- A PR materially changes a hot path outside the CodSpeed subset → run a local Criterion comparison against `develop`.
- A new optimization/refactor needs a baseline; a performance-sensitive path lacks coverage; a reviewer asks for evidence.
- Any performance claim in a PR description or release note must reference a benchmark or profile (`BENCHMARKING.md:60-62`).
- Substantive optimization/restructuring PRs include a headline comparison with hardware, toolchain, and build profile (`BENCHMARKING.md:203-210`); publication runs use `bench-lto`, quiesced host, ASLR off: `setarch "$(uname -m)" -R cargo bench --profile bench-lto -p <crate> --bench <name>` (`benchmarking.md:187-217`).
- Not required for straight-line no-alloc code, cold admin paths (startup/config/diagnostics), or work already covered by a higher-level bench (`BENCHMARKING.md:90-95`).
- New adapters: Phase 8 canonical benches `benches/data.rs`, `benches/exec.rs`, `benches/micros.rs` with fixtures in `benches/common/` (`adapters.md:347-357, 1939-1969`).
- Registration: add `[[bench]]` in the crate `Cargo.toml` with `harness = false`; add the crate to `CI_BENCH_CRATES` for the nightly workflow; add deterministic Criterion targets to `CODSPEED_BENCH_TARGETS`. Do not add iai, `iter_custom`, `with_filter`, OS-dependent, or concurrent benchmarks to CodSpeed (`benchmarking.md:39-58`; `Makefile:1260-1275`).
- Local run: `cargo bench -p <crate>`, `--bench <name>`, `-- <pattern>`, `-- --quick`, `make cargo-ci-benches`, `make cargo-codspeed-build`, `make cargo-codspeed-run` (`benchmarking.md:129-141`; `Makefile:1285-1298`).

`docs/dev_templates/` contains exactly two starter files (`benchmarking.md:289-297`):
- `docs/dev_templates/criterion_template.rs` — Criterion bench skeleton.
- `docs/dev_templates/iai_template.rs` — iai bench skeleton.
Workflow: copy into the target crate's `benches/`, adjust imports and group names, register in `Cargo.toml`, then measure.

## 5. Makefile environment a contributor should know

- `CARGO_CI_PROFILE ?= nextest` (`Makefile:138-140`) — shared Cargo profile for Rust tests, stub generation, and `build-debug`.
- `TARGET_DIR ?= $(CURDIR)/target` (`Makefile:53-54`) — where Cargo artifacts go; used for `CARGO_TARGET_DIR` in builds, stub stamps `$(TARGET_DIR)/.py-stubs.stamp`, and the cooldown cache `.cargo-cooldown.json`.
- `UV_SYNC_FLAGS ?= --inexact` (`Makefile:49-51`) — keeps packages not in `python/uv.lock`; set `UV_SYNC_FLAGS=` to prune.
- `RUSTFLAGS`: `SIM_RUSTFLAGS := --cfg madsim` is *prepended* to inherited `RUSTFLAGS` for `check-code-sim` and `cargo-test-sim` (`Makefile:220-228, 457, 1042`) — an exported `RUSTFLAGS` would otherwise drop the cfg and silently compile out all `cfg(madsim)` code. `RUSTDOCFLAGS` is set by `docs-rust` and `docsrs-check` (`Makefile:633, 639`).
- `CC`/`CXX` default to `clang`/`clang++` (required by `ed25519-blake2b`), auto-wrapped with `sccache` when present (`SCCACHE=` to disable), which also sets `RUSTC_WRAPPER` and `CARGO_INCREMENTAL=0` (`Makefile:56-76`).
- `CARGO_BUILD_JOBS` capped at 32 and `NEXTEST_TEST_THREADS` capped at 64 by host CPU count locally (uncapped when `CI=true` or `NEXTEST_PROFILE=ci`) (`Makefile:88-136`).
- `BASE_FEATURES` from `scripts/cargo-features.bash`; `DEFI ?= true`, `HYPERSYNC ?= false`, `EXTRA_FEATURES`, `FAIL_FAST ?= false`, `NEXTEST_PROFILE ?= default`, `NEXTEST_VERBOSE ?= false` (`Makefile:41-47, 82-86, 164-198`).
- `RUST_BACKTRACE=1` exported by every `cargo-test*`/`cargo-miri*` target. macOS sets `CARGO_BUILD_WARNINGS=warn` for build targets (`Makefile:244-250`).
- `PYTHON_TEST_ENV` forces `PYTHONWARNDEFAULTENCODING=1` and `error::EncodingWarning` (`Makefile:1358`).
- Cargo dependency cooldown gate runs before any compilation; `make check-cargo-cooldown` on demand; cache at `$(CARGO_TARGET_DIR|TARGET_DIR)/.cargo-cooldown.json` — treat as local state, do not restore from an untrusted source (`Makefile:706-708`; `environment_setup.md:314-349`).

## 6. Must NOT run / NOT commit

- Do not commit the Cranelift `Cargo.toml` patch — local only, breaks CI; remove with `git apply -R <patch>` before pushing (`environment_setup.md:459-461`).
- Do not hand-edit generated artifacts; change them through source + generator. Generated stubs/docstrings must be committed and match — `make check-generated-drift` / `scripts/ci/check-generated-drift.bash` (`AGENTS.md`; `Makefile:366-368`; `adapters.md:1929-1932`). Cap'n Proto generated files must be regenerated with `./scripts/regen-capnp.sh` (or `make regen-capnp`), never edited; `make check-capnp-schemas` fails on drift (`Makefile:808-832`).
- Do not modify `RELEASES.md` — maintainers keep it current (`AGENTS.md`). `releases.md:132-169` release-checklist steps (finalize RELEASES.md, version bumps, tagging, merges to `nightly`/`master`) are maintainer-only. Contributor-facing rules that remain: release-note wording/section conventions if asked to draft (`releases.md:171-336`); Security vs Fixes vs Internal Improvements classification (`releases.md:322-335`); measured user-visible improvements go under "Internal Improvements" with detail tables left in the PR (`BENCHMARKING.md:217-219`). Note `RELEASES.md` is excluded from markdownlint (`Makefile:658-659`).
- Do not modify `.github/workflows` or `.github/actions` for an external contribution (`AGENTS.md`).
- Do not export `UV_PROJECT_ENVIRONMENT`; do not create or use a root `.venv` (`environment_setup.md:198-206`; `AGENTS.md`).
- Do not add persistent `exclude-newer` package overrides to `python/pyproject.toml`; use the per-invocation `uv lock --exclude-newer-package` flag (`environment_setup.md:280-303`).
- Do not use `cargo publish --workspace` for CI releases (`releases.md:116`).
- Direct `cargo`/`maturin` invocations bypass the Make cooldown gate: run `make check-cargo-cooldown` first and pass `--locked` (`environment_setup.md:346-349`).
- Do not let tests depend on adapter env vars; register new ones in `scripts/strip-adapter-env.bash` (`AGENTS.md`; `Makefile:496-497`).
- Test data: do not upload restricted vendor datasets to public R2, do not commit vendor-derived Parquet with unclear rights, do not make default CI depend on vendor credentials or paid data; `test_data/local/` is gitignored (`test_datasets.md:154-161, 288`).
- `make distclean` requires `FORCE=1` and runs `git clean -fxd` (`Makefile:419-426`); `make purge-services` deletes dev volumes (`Makefile:1346-1349`; `environment_setup.md:535-536`); `nautilus database drop` destroys schema/role/data (`environment_setup.md:634-637`).
- Commit hygiene: no Conventional Commits, no issue/PR number in commit subject or PR title, no AI co-author/attribution trailers (`AGENTS.md`).

## When a PR must touch the four adapter docs

- `docs/developer_guide/adapters.md` (2048 lines) — normative guide for **in-tree Rust adapters**: conformance rule tables, crate structure, 9-phase implementation sequence, HTTP/WebSocket/task patterns, testing boundaries, canonical benchmarks, fuzzing, documentation. Touch it when adding or changing an in-tree adapter's shared rules/patterns, or when a new adapter needs a documented exception. Every adapter guide must carry a capability matrix.
- `docs/developer_guide/python_adapters.md` (574 lines) — interface contract for **out-of-tree** Python or independent Rust/PyO3 adapter packages: factories, registration, lifecycle, cache/typed output, data & execution hooks, v1 migration, wheel packaging. Touch it when the `DataClient`/`MarketDataClient`/`ExecutionClient`/factory public interface or the node registration contract changes.
- `docs/developer_guide/spec_data_testing.md` (1032 lines) — the shared `DataTester` acceptance matrix (TC-D01…TC-D73, groups 1-9; groups 1-4 = baseline data compliance). Adapters must pass the subset matching supported data types. Touch it when adding a new platform-wide data capability/test case, not for adapter-specific behavior (that goes in the adapter guide).
- `docs/developer_guide/spec_exec_testing.md` (2355 lines) — the shared `ExecTester` acceptance matrix (TC-E01…TC-E101, groups 1-10; groups 1-5 = baseline compliance). Same rule: platform-wide execution capabilities only. Referenced from `adapters.md:2034-2039`; run these in Phase 7.4 and record every skipped case with a venue/capability reason (`adapters.md:333-346`).

