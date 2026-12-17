#!/usr/bin/env bash
#
# install.sh — make every skill in skills/ discoverable by symlinking each one
# into the agent skills directories, and install the hooks in hooks/ for
# Claude Code: each script linked into ~/.claude/hooks, each registration
# merged into ~/.claude/settings.json beside whatever is there.
#
# Usage:
#   ./install.sh                 # symlink into every target dir that exists
#   ./install.sh --all           # ...and create any missing target dirs
#   ./install.sh --portable      # create ~/.agents/skills only, no hooks
#   ./install.sh DIR [DIR...]    # install only into the given dir(s), no hooks
#   ./install.sh --no-hooks      # skills alone
#   ./install.sh --copy          # copy instead of symlinking
#   ./install.sh --force         # overwrite a non-symlink entry of the same name
#   ./install.sh --uninstall     # remove installs that point at this repo
#   ./install.sh --help
#
# Default targets: ~/.claude/skills  ~/.codex/skills  ~/.agents/skills
# The hooks run through uv, so without it the skills install and the hooks do not.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PAYLOAD="$SCRIPT_DIR/skills"

DEFAULT_TARGETS=("$HOME/.claude/skills" "$HOME/.codex/skills" "$HOME/.agents/skills")

MODE="install"
METHOD="symlink"
FORCE=0
CREATE_MISSING=0
WITH_HOOKS=1
PORTABLE=0
EXPLICIT_TARGETS=()

usage() { sed -n '2,/^$/p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --uninstall|-u) MODE="uninstall" ;;
    --copy)         METHOD="copy" ;;
    --force|-f)     FORCE=1 ;;
    --all)          CREATE_MISSING=1 ;;
    --portable)     PORTABLE=1 ;;
    --no-hooks)     WITH_HOOKS=0 ;;
    -h|--help)      usage 0 ;;
    -*)             echo "unknown flag: $1" >&2; usage 1 ;;
    *)              EXPLICIT_TARGETS+=("$1") ;;
  esac
  shift
done

if [[ $PORTABLE -eq 1 ]]; then
  if [[ ${#EXPLICIT_TARGETS[@]} -eq 0 ]]; then EXPLICIT_TARGETS=("$HOME/.agents/skills"); fi
  if [[ $MODE == install ]]; then CREATE_MISSING=1; fi
fi
if [[ ${#EXPLICIT_TARGETS[@]} -gt 0 ]]; then
  TARGETS=("${EXPLICIT_TARGETS[@]}")
  WITH_HOOKS=0
else
  TARGETS=("${DEFAULT_TARGETS[@]}")
fi

# Every directory under skills/ that carries a SKILL.md is a skill.
SKILLS=()
while IFS= read -r -d '' md; do SKILLS+=("$(dirname "$md")"); done \
  < <(find "$PAYLOAD" -mindepth 2 -maxdepth 2 -name SKILL.md -print0 | sort -z)

[[ ${#SKILLS[@]} -eq 0 ]] && { echo "no skills found under $PAYLOAD" >&2; exit 1; }

points_here() {  # $1 = path; true when it is a symlink resolving inside this repo
  [[ -L "$1" ]] || return 1
  case "$(readlink -f "$1")" in "$SCRIPT_DIR"/*) return 0 ;; *) return 1 ;; esac
}

installed=0 skipped=0 removed=0 pruned=0

for target in "${TARGETS[@]}"; do
  if [[ ! -d "$target" ]]; then
    if [[ $CREATE_MISSING -eq 1 ]]; then mkdir -p "$target"
    else echo "skip (absent): $target"; continue; fi
  fi

  for src in "${SKILLS[@]}"; do
    name="$(sed -n 's/^name:[[:space:]]*//p' "$src/SKILL.md" | head -1)"
    name="${name:-$(basename "$src")}"
    dest="$target/$name"

    if [[ "$MODE" == "uninstall" ]]; then
      if points_here "$dest"; then rm -- "$dest"; removed=$((removed+1)); echo "removed $dest"; fi
      continue
    fi

    if [[ -e "$dest" || -L "$dest" ]]; then
      if points_here "$dest" || [[ $FORCE -eq 1 ]]; then rm -rf -- "$dest"
      else echo "skip (exists, not ours): $dest"; skipped=$((skipped+1)); continue; fi
    fi

    if [[ "$METHOD" == "copy" ]]; then cp -r "$src" "$dest"; else ln -sfn "$src" "$dest"; fi
    installed=$((installed+1)); echo "linked $name -> $dest"
  done

  # A retired skill leaves its link behind, dangling. Sweep links that resolve
  # into this repo but no longer resolve to anything.
  if [[ "$MODE" == "install" ]]; then
    for entry in "$target"/*; do
      [[ -L "$entry" ]] || continue
      case "$(readlink "$entry")" in
        "$SCRIPT_DIR"/*) [[ -e "$entry" ]] || { rm -- "$entry"; pruned=$((pruned+1)); echo "pruned $(basename "$entry") (target gone)"; } ;;
      esac
    done
  fi
done

if [[ "$MODE" == "uninstall" ]]; then echo "removed $removed"
else echo "installed $installed, skipped $skipped, pruned $pruned"; fi

[[ $WITH_HOOKS -eq 1 ]] || exit 0
CLAUDE_DIR="$HOME/.claude"
if [[ ! -d "$CLAUDE_DIR" ]]; then
  echo "skip hooks (absent): $CLAUDE_DIR"
  exit 0
fi
if ! command -v uv >/dev/null; then
  echo "hooks not changed: uv is missing, install it (https://docs.astral.sh/uv/) and run this again" >&2
  exit 1
fi
register() { uv run --quiet --script "$SCRIPT_DIR/scripts/register-hooks.py" "$@" "$CLAUDE_DIR/settings.json"; }

# A registration never names a script that is not there: it goes first on the
# way out and last on the way in.
mkdir -p "$CLAUDE_DIR/hooks"
if [[ "$MODE" == "uninstall" ]]; then
  register --remove
  for src in "$SCRIPT_DIR"/hooks/*.py; do
    dest="$CLAUDE_DIR/hooks/$(basename "$src")"
    if points_here "$dest" || { [[ -f "$dest" ]] && cmp -s "$src" "$dest"; }; then
      rm -- "$dest"; echo "removed $dest"
    fi
  done
  exit 0
fi
for src in "$SCRIPT_DIR"/hooks/*.py; do
  dest="$CLAUDE_DIR/hooks/$(basename "$src")"
  if [[ ( -e "$dest" || -L "$dest" ) && $FORCE -eq 0 ]] && ! points_here "$dest" \
     && ! cmp -s "$src" "$dest"; then
    echo "hooks not registered: $dest differs from $src, compare them, then use --force" >&2
    exit 1
  fi
done
for src in "$SCRIPT_DIR"/hooks/*.py; do
  dest="$CLAUDE_DIR/hooks/$(basename "$src")"
  rm -f -- "$dest"
  if [[ "$METHOD" == "copy" ]]; then cp "$src" "$dest"; else ln -s "$src" "$dest"; fi
  echo "linked hook $(basename "$src") -> $dest"
done
register
