#!/usr/bin/env bash
# nt-env.bash — the environment every make/cargo/prek command in an NT worktree
# needs, as docs/developer_guide/environment_setup.md prescribes it, scoped to
# the current shell instead of the user's login profile.
#
# Usage (from anywhere inside a NautilusTrader checkout or worktree):
#   source /path/to/nt-env.bash && make pre-commit
#
# The Bash tool starts a fresh shell per call, so every command sources this
# first. Sourcing is idempotent.
#
# What it sets, and why:
#   PATH            python/.venv/bin first, so the `python3` that `language: system`
#                   hooks and pyo3's build script find is the venv's (>=3.12), and a
#                   user-level gawk so the awk-based lock validator sees GNU awk
#   PYO3_PYTHON     the venv interpreter, for cargo clippy/doc/test against pyo3
#   LD_LIBRARY_PATH the interpreter's libdir (Linux only), for the pyo3 link step
#   PYTHONHOME      the interpreter's base prefix, required by `make cargo-test`
#   NT_ROOT         the worktree root, for scripts that want it

if [ -n "${BASH_SOURCE[0]:-}" ] && [ "${BASH_SOURCE[0]}" = "$0" ]; then
  echo "nt-env.bash must be sourced, not executed" >&2
  exit 2
fi

_nt_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [ -z "$_nt_root" ] || [ ! -f "$_nt_root/python/pyproject.toml" ]; then
  echo "nt-env.bash: not inside a NautilusTrader checkout (no python/pyproject.toml above $PWD)" >&2
  return 2
fi
export NT_ROOT="$_nt_root"

_nt_venv="$NT_ROOT/python/.venv"
if [ ! -x "$_nt_venv/bin/python" ]; then
  echo "nt-env.bash: $_nt_venv is missing; run 'make sync' in $NT_ROOT first" >&2
  return 2
fi

_nt_gawk_bin="$HOME/.local/opt/gawk/bin"

case ":$PATH:" in
  *":$_nt_venv/bin:"*) ;;
  *) PATH="$_nt_venv/bin:$PATH" ;;
esac
if [ -x "$_nt_gawk_bin/awk" ]; then
  case ":$PATH:" in
    *":$_nt_gawk_bin:"*) ;;
    *) PATH="$_nt_gawk_bin:$PATH" ;;
  esac
fi
export PATH

export PYO3_PYTHON="$_nt_venv/bin/python"

if [ "$(uname -s)" = "Linux" ]; then
  _nt_libdir="$("$PYO3_PYTHON" -c 'import sysconfig; print(sysconfig.get_config_var("LIBDIR"))')"
  case ":${LD_LIBRARY_PATH:-}:" in
    *":$_nt_libdir:"*) ;;
    *) export LD_LIBRARY_PATH="$_nt_libdir${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" ;;
  esac
fi

PYTHONHOME="$("$PYO3_PYTHON" -c 'import sys; print(sys.base_prefix)')"
export PYTHONHOME

unset _nt_root _nt_venv _nt_gawk_bin _nt_libdir
