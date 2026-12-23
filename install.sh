#!/usr/bin/env bash
#
# install.sh — make every skill in skills/ discoverable by symlinking each one
# into the agent skills directories, and install the hooks in hooks/ for the
# four harnesses that run them: registered in Claude Code's settings.json and
# in Antigravity's hooks.json beside whatever is there, linked as an OMP
# extension and as an OpenCode 2 plugin.
#
# Usage:
#   ./install.sh                 # symlink into every target dir that exists
#   ./install.sh --all           # ...and create any missing target dirs
#   ./install.sh DIR [DIR...]    # install only into the given dir(s), no hooks
#   ./install.sh --no-hooks      # skills alone
#   ./install.sh --copy          # copy the skills instead of symlinking
#   ./install.sh --force         # overwrite an entry of the same name that is not ours
#   ./install.sh --uninstall     # remove installs that point at this repo
#   ./install.sh --help
#
# Default targets: ~/.claude/skills  ~/.codex/skills  ~/.agents/skills
# Hooks go to ~/.claude, ~/.gemini/config, ~/.omp/agent and ~/.config/opencode.
# One that is absent is skipped, or made with --all. A hook is always a link,
# since an adapter finds the scripts it shares through its own real path.
# The hooks run through uv, so without it the skills install and the hooks do not.

set -euo pipefail

# The physical path, so that "resolves into this repo" means one thing here and in
# scripts/register-hooks.py.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
PAYLOAD="$SCRIPT_DIR/skills"

DEFAULT_TARGETS=("$HOME/.claude/skills" "$HOME/.codex/skills" "$HOME/.agents/skills")

MODE="install"
METHOD="symlink"
FORCE=0
CREATE_MISSING=0
WITH_HOOKS=1
EXPLICIT_TARGETS=()

usage() { sed -n '2,23p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --uninstall|-u) MODE="uninstall" ;;
    --copy)         METHOD="copy" ;;
    --force|-f)     FORCE=1 ;;
    --all)          CREATE_MISSING=1 ;;
    --no-hooks)     WITH_HOOKS=0 ;;
    -h|--help)      usage 0 ;;
    -*)             echo "unknown flag: $1" >&2; usage 1 ;;
    *)              EXPLICIT_TARGETS+=("$1") ;;
  esac
  shift
done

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

points_here() {  # $1 = path; true when it is a symlink into this repo, its target there or gone
  [[ -L "$1" ]] || return 1
  case "$(readlink -f "$1" 2>/dev/null || readlink "$1")" in
    "$SCRIPT_DIR"/*) return 0 ;;
    *) return 1 ;;
  esac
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
ANTIGRAVITY_DIR="$HOME/.gemini/config"
OMP_DIR="$HOME/.omp/agent"
OPENCODE_DIR="$HOME/.config/opencode"
OMP_EXTENSION="$OMP_DIR/extensions/cy-skills-hooks.ts"
OPENCODE_PLUGIN="$OPENCODE_DIR/plugins/cy-skills-hooks.js"

present=0
for harness_dir in "$CLAUDE_DIR" "$ANTIGRAVITY_DIR" "$OMP_DIR" "$OPENCODE_DIR"; do
  if [[ ! -d "$harness_dir" && $CREATE_MISSING -eq 1 && "$MODE" == "install" ]]; then
    mkdir -p "$harness_dir"
  fi
  if [[ -d "$harness_dir" ]]; then present=$((present+1))
  else echo "skip hooks (absent): $harness_dir"; fi
done
[[ $present -gt 0 ]] || exit 0
if ! command -v uv >/dev/null; then
  echo "hooks not changed: uv is missing, install it (https://docs.astral.sh/uv/) and run this again" >&2
  exit 1
fi
register() { uv run --quiet --script "$SCRIPT_DIR/scripts/register-hooks.py" "$@"; }

# What Claude Code is registered to run is what gets linked, so the two cannot drift
claude_script_lines="$(register claude --scripts)"
CLAUDE_SCRIPTS=()
while IFS= read -r script; do CLAUDE_SCRIPTS+=("$script"); done <<<"$claude_script_lines"

is_claude_script() {  # $1 = path below ~/.claude/hooks
  local script
  for script in "${CLAUDE_SCRIPTS[@]}"; do [[ "$script" == "$1" ]] && return 0; done
  return 1
}

link_hook() {  # $1 = file in this repo, $2 = where a harness reads it
  # A link that is already right is left alone, so a running session never finds it missing
  if [[ -L "$2" && "$(readlink "$2")" == "$1" ]]; then echo "hook already linked: $2"; return 0; fi
  mkdir -p "$(dirname "$2")"
  rm -f -- "$2"
  ln -s "$1" "$2"
  echo "linked hook $(basename "$1") -> $2"
}

place_adapter() {  # $1 = adapter in this repo, $2 = the file its harness loads
  if [[ "$MODE" == "uninstall" ]]; then
    if points_here "$2"; then rm -- "$2"; echo "removed $2"; fi
    return 0
  fi
  if [[ ( -e "$2" || -L "$2" ) && $FORCE -eq 0 ]] && ! points_here "$2"; then
    echo "skip (exists, not ours): $2"; return 0
  fi
  link_hook "$1" "$2"
}

# A registration never names a script that is not there: it goes first on the
# way out and last on the way in.
if [[ "$MODE" == "uninstall" ]]; then
  if [[ -d "$CLAUDE_DIR" ]]; then
    register claude --remove "$CLAUDE_DIR/settings.json"
    for dest in "$CLAUDE_DIR"/hooks/* "$CLAUDE_DIR"/hooks/adapters/*; do
      if points_here "$dest"; then rm -- "$dest"; echo "removed $dest"; fi
    done
    rmdir "$CLAUDE_DIR/hooks/adapters" 2>/dev/null || true
  fi
  if [[ -d "$ANTIGRAVITY_DIR" ]]; then
    register antigravity --remove "$ANTIGRAVITY_DIR/hooks.json"
  fi
  if [[ -d "$OMP_DIR" ]]; then place_adapter "$SCRIPT_DIR/hooks/adapters/omp.ts" "$OMP_EXTENSION"; fi
  if [[ -d "$OPENCODE_DIR" ]]; then
    place_adapter "$SCRIPT_DIR/hooks/adapters/opencode.js" "$OPENCODE_PLUGIN"
  fi
  exit 0
fi

# A script of our name that is not a link into this repo is another's, whatever its bytes,
# and it is looked for before anything is changed, so a refusal leaves every harness as it was.
if [[ -d "$CLAUDE_DIR" ]]; then
  for script in "${CLAUDE_SCRIPTS[@]}"; do
    dest="$CLAUDE_DIR/hooks/$script"
    if [[ ( -e "$dest" || -L "$dest" ) && $FORCE -eq 0 ]] && ! points_here "$dest"; then
      echo "hooks not registered: $dest is not a link into this repo, compare it with" \
           "$SCRIPT_DIR/hooks/$script, then use --force" >&2
      exit 1
    fi
  done
fi

if [[ -d "$CLAUDE_DIR" ]]; then
  for script in "${CLAUDE_SCRIPTS[@]}"; do
    link_hook "$SCRIPT_DIR/hooks/$script" "$CLAUDE_DIR/hooks/$script"
  done
  register claude "$CLAUDE_DIR/settings.json"

  # A retired hook leaves its link behind, and until this run its registration too, which
  # register-hooks.py has just dropped by that link.
  for dest in "$CLAUDE_DIR"/hooks/* "$CLAUDE_DIR"/hooks/adapters/*; do
    if points_here "$dest" && ! is_claude_script "${dest#"$CLAUDE_DIR/hooks/"}"; then
      rm -- "$dest"; echo "pruned hook $(basename "$dest") (no longer registered)"
    fi
  done
fi
if [[ -d "$ANTIGRAVITY_DIR" ]]; then
  if [[ $FORCE -eq 1 ]]; then register antigravity --force "$ANTIGRAVITY_DIR/hooks.json"
  else register antigravity "$ANTIGRAVITY_DIR/hooks.json"; fi
fi
if [[ -d "$OMP_DIR" ]]; then place_adapter "$SCRIPT_DIR/hooks/adapters/omp.ts" "$OMP_EXTENSION"; fi
if [[ -d "$OPENCODE_DIR" ]]; then
  place_adapter "$SCRIPT_DIR/hooks/adapters/opencode.js" "$OPENCODE_PLUGIN"
fi
