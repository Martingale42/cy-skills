#!/usr/bin/env bash
#
# Scaffold a project's documentation by copying the maintaining-project-docs
# templates VERBATIM into a target project. Deterministic and no-clobber: the
# model never re-derives the format, so cross-project structure cannot drift.
#
# Usage:
#   scaffold-docs.sh <project-dir> [--agent | --portable] [--audit-report <scope>]
#
#   <project-dir>          target project root
#   --agent                also drop the agent layer: AGENTS.md (canonical
#                          instructions), CLAUDE.md (imports it), the path-scoped
#                          docs rule, the Claude Code hooks, and scripts/doc-lint.py
#                          with its measuring script
#   --portable             AGENTS.md and lint scripts, without Claude Code files
#   --audit-report <scope> also drop docs/audits/<today>-<scope>.md  (pass the
#                          date as the AUDIT_DATE env var; scripts cannot read
#                          the clock deterministically)
#
# Existing files are never overwritten — they are reported as "skip".
# After running: fill the <PLACEHOLDERS> and delete the <!-- HINT --> comments.

set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TPL="$HERE/templates"

DEST="${1:-}"
if [ -z "$DEST" ] || [ ! -d "$DEST" ]; then
  echo "usage: scaffold-docs.sh <project-dir> [--agent | --portable] [--audit-report <scope>]" >&2
  exit 2
fi
shift

WANT_AGENT=0
PORTABLE=0
AUDIT_SCOPE=""
while [ $# -gt 0 ]; do
  case "$1" in
    --agent) WANT_AGENT=1; shift ;;
    --portable) WANT_AGENT=1; PORTABLE=1; shift ;;
    --audit-report) AUDIT_SCOPE="${2:-}"; shift 2 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

copy() { # <template-file> <dest-relative-path>
  local src="$TPL/$1" dst="$DEST/$2"
  if [ -e "$dst" ]; then
    echo "skip   $2 (exists)"
  else
    mkdir -p "$(dirname "$dst")"
    cp "$src" "$dst"
    echo "create $2"
  fi
}

copy ROADMAP.template.md   ROADMAP.md
copy CHANGELOG.template.md CHANGELOG.md
copy AUDIT.template.md     AUDIT.md

if [ "$WANT_AGENT" = 1 ]; then
  copy AGENTS.template.md              AGENTS.md
  if [ "$PORTABLE" = 0 ]; then
    copy CLAUDE.template.md              CLAUDE.md
    copy docs-rule.template.md           .claude/rules/docs.md
    copy claude-settings.template.json   .claude/settings.json
  fi
  copy doc-lint.template.py            scripts/doc-lint.py
  copy doc-lint-measure.template.py    scripts/doc-lint-measure.py
  chmod +x "$DEST/scripts/doc-lint.py" "$DEST/scripts/doc-lint-measure.py"
fi

if [ -n "$AUDIT_SCOPE" ]; then
  date="${AUDIT_DATE:-YYYY-MM-DD}"
  copy audit-report.template.md "docs/audits/${date}-${AUDIT_SCOPE}.md"
fi

echo "done. Fill the <PLACEHOLDERS> and delete the <!-- HINT --> comments."
if [ "$PORTABLE" = 1 ]; then
  echo "agent layer: run scripts/doc-lint.py --diff locally or in CI; re-measure its limits before the first release."
elif [ "$WANT_AGENT" = 1 ]; then
  echo "agent layer: keep .claude/settings.json and .claude/rules/ tracked (ignore only .claude/settings.local.json); re-measure the limits in scripts/doc-lint.py before the first release."
fi
exit 0
