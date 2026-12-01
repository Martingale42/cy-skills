#!/usr/bin/env bash
# nt-env-check.bash — is this machine and worktree ready to run NautilusTrader's
# full local gate (make format, make pre-commit, tests)? One line per check,
# PASS or FAIL with the reason, non-zero exit on any FAIL.
#
# Usage (from inside a NautilusTrader checkout or worktree):
#   bash /path/to/nt-env-check.bash
#
# It sources nt-env.bash itself, so the checks see the same environment the
# gate commands will.

set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
fail=0

pass() { printf 'PASS  %s\n' "$1"; }
failed() { printf 'FAIL  %s\n' "$1"; fail=1; }

root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$root" ] || [ ! -f "$root/python/pyproject.toml" ]; then
  failed "not inside a NautilusTrader checkout"
  exit 1
fi
cd "$root" || exit 1

# 1. venv exists, else nothing below can be sourced
if [ -x python/.venv/bin/python ]; then
  pass "python/.venv exists"
else
  failed "python/.venv missing: run 'make sync' here"
  exit 1
fi

# shellcheck source=nt-env.bash
if source "$here/nt-env.bash"; then
  pass "nt-env.bash sourced"
else
  failed "nt-env.bash refused to source"
  exit 1
fi

# 2. interpreter that hooks and pyo3 will see
pyver="$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null || echo none)"
if python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 12) else 1)' 2>/dev/null; then
  pass "python3 on PATH is $pyver ($(command -v python3))"
else
  failed "python3 on PATH is $pyver, need >= 3.12 (nt-env.bash should have put the venv first)"
fi
if python3 -c 'import tomllib' 2>/dev/null; then
  pass "tomllib importable (nautilus_engineering and dependency-policy hooks)"
else
  failed "tomllib not importable from python3"
fi
if [ -x "${PYO3_PYTHON:-}" ]; then
  pass "PYO3_PYTHON=$PYO3_PYTHON"
else
  failed "PYO3_PYTHON unset or not executable"
fi
if python -c 'import ty' 2>/dev/null; then
  pass "ty installed in venv (ty hook)"
else
  failed "ty missing from python/.venv: run 'make sync' here"
fi

# 3. awk that the lock validator needs
if echo 'x = "aaaa"' | awk '$0 ~ /"a{4}"/ {found=1} END {exit found ? 0 : 1}' 2>/dev/null; then
  pass "awk supports interval quantifiers ($(command -v awk))"
else
  failed "awk lacks {n} intervals: install gawk under ~/.local/opt/gawk (see SKILL.md)"
fi

# 4. rust toolchain
want="$(sed -n 's/^channel = "\(.*\)"/\1/p' rust-toolchain.toml)"
have="$(rustc --version 2>/dev/null | awk '{print $2}')"
if [ -n "$want" ] && [ "$have" = "$want" ]; then
  pass "rustc $have matches rust-toolchain.toml"
else
  failed "rustc is '$have', rust-toolchain.toml wants '$want' (rustup toolchain install $want)"
fi
if cargo +nightly fmt --version >/dev/null 2>&1; then
  pass "nightly rustfmt present (make format uses cargo +nightly fmt)"
else
  failed "cargo +nightly fmt unavailable: rustup toolchain install nightly"
fi

# 5. pinned dev tools; prek and nextest are compared with the pin, because a
#    uv-managed copy in ~/.local/bin shadows the one make install-tools puts in
#    ~/.cargo/bin
for tool in cargo-binstall uv; do
  case "$tool" in
    cargo-binstall) ok=$(cargo binstall -V >/dev/null 2>&1 && echo y) ;;
    *) ok=$(command -v "$tool" >/dev/null 2>&1 && echo y) ;;
  esac
  if [ "${ok:-}" = y ]; then pass "$tool installed"; else failed "$tool missing: make install-tools"; fi
done

prek_want="$(bash scripts/tool-version.sh prek 2>/dev/null || true)"
prek_have="$(prek --version 2>/dev/null | awk '{print $NF}')"
if [ -n "$prek_want" ] && [ "$prek_have" = "$prek_want" ]; then
  pass "prek $prek_have matches tools.toml ($(command -v prek))"
else
  failed "prek is '${prek_have:-none}', tools.toml wants '$prek_want' (uv tool install prek==$prek_want --force, or make install-tools)"
fi

nextest_want="$(bash scripts/cargo-tool-version.sh cargo-nextest 2>/dev/null || true)"
nextest_have="$(cargo nextest --version 2>/dev/null | awk 'NR==1 {print $2}')"
if [ -n "$nextest_want" ] && [ "$nextest_have" = "$nextest_want" ]; then
  pass "cargo-nextest $nextest_have matches the workspace pin"
else
  failed "cargo-nextest is '${nextest_have:-none}', workspace pins '$nextest_want' (make install-tools)"
fi

capnp_want="$(bash scripts/tool-version.sh capnp 2>/dev/null || true)"
capnp_have="$(capnp --version 2>/dev/null | awk '{print $NF}')"
if [ -n "$capnp_want" ] && [ "$capnp_have" = "$capnp_want" ]; then
  pass "capnp $capnp_have matches tools.toml"
else
  failed "capnp is '${capnp_have:-none}', tools.toml wants '$capnp_want' (CAPNP_PREFIX=\$HOME/.local ./scripts/install-capnp.sh)"
fi

# 6. remotes: which one is upstream, which one is the fork
upstream_remote=""; fork_remote=""
while read -r name url _; do
  case "$url" in
    *nautechsystems/nautilus_trader*) upstream_remote="$name" ;;
    *nautilus_trader*) fork_remote="$name" ;;
  esac
done < <(git remote -v | awk '$3 == "(push)"')
if [ -n "$upstream_remote" ]; then pass "upstream remote is '$upstream_remote' (never push here)"; else failed "no remote points at nautechsystems/nautilus_trader"; fi
if [ -n "$fork_remote" ]; then pass "fork remote is '$fork_remote'"; else failed "no fork remote configured"; fi

# 7. gh can act as the contributor
if gh auth status >/dev/null 2>&1; then
  pass "gh authenticated as $(gh api user -q .login 2>/dev/null)"
else
  failed "gh not authenticated"
fi

# 8. hooks are not installed into the shared .git (the skill runs the gate explicitly)
hooks_dir="$(git rev-parse --git-common-dir)/hooks"
if [ -e "$hooks_dir/pre-commit" ]; then
  pass "git pre-commit hook installed (prek install); the skill still runs make pre-commit itself"
else
  pass "no git hooks installed; the skill runs make pre-commit and the commit-msg hook explicitly"
fi

[ $fail -eq 0 ] && echo "READY" || echo "NOT READY"
exit $fail
