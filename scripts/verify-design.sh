#!/usr/bin/env bash
# verify-design.sh — the structural acceptance checks of the set's design:
# the flows and their map, kept current for the six stations of the spine.
set -uo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
fail=0

echo "1. no orphans"
listed="$(cat skills/orient/references/flow-*.md skills/orient/SKILL.md 2>/dev/null)"
for d in skills/*/; do
  n="$(basename "$d")"
  [ "$n" = "orient" ] && continue
  grep -qw -- "$n" <<<"$listed" || { echo "   MISSING from map: $n"; fail=1; }
done

echo "2. no references to retired skills"
# code-review is deliberately absent from this list: nt-contributing calls the
# built-in /code-review on purpose, the one reference to it the set keeps; and
# -w would match it inside other hyphenated names anyway, since a hyphen is a
# word boundary.
for n in setup-matt-pocock-skills systematic-debugging grilling grill-me \
         orchestrator-driven-development dispatching-parallel-agents \
         grill-with-docs to-tickets to-spec wayfinder \
         verification-before-completion paper-reader \
         brainstorming writing-plans subagent-driven-development executing-plans \
         requesting-code-review receiving-code-review \
         finishing-a-development-branch find-skills; do
  hits="$(grep -Rlw --include='*.md' -- "$n" skills 2>/dev/null | grep -v "^skills/$n/")"
  [ -n "$hits" ] && { echo "   DANGLING $n <- $hits"; fail=1; }
done
# prototype and simplify are also ordinary English ("a working prototype",
# "can I simplify"), so a word match would flag prose. Only a backticked name,
# `prototype` or `/simplify`, reads as a reference to the retired skill.
for n in prototype simplify; do
  hits="$(grep -RlE --include='*.md' -- "\`/?$n\`" skills 2>/dev/null | grep -v "^skills/$n/")"
  [ -n "$hits" ] && { echo "   DANGLING $n <- $hits"; fail=1; }
done
# The set has no namespace: every hand-off names a bare skill. A prefix left
# from an upstream copy points at a skill that does not exist here.
hits="$(grep -Rl 'superpowers:' --include='*.md' skills 2>/dev/null)"
[ -n "$hits" ] && { echo "   STALE PREFIX superpowers: in: $hits"; fail=1; }

echo "3. one path convention"
# flow-setup names the old layout on purpose: its probe recognises a project that
# still uses docs/superpowers so it can record that rather than migrate it. Every
# other mention would be a skill still telling someone to write there.
hits="$(grep -Rl 'docs/superpowers' --include='*.md' skills 2>/dev/null \
        | grep -v '^skills/orient/references/flow-setup\.md$')"
[ -n "$hits" ] && { echo "   STALE PATH in: $hits"; fail=1; }

echo "4. vocabulary reachable"
for n in codebase-design domain-modeling; do
  callers="$(grep -Rlw --include='*.md' -- "$n" skills | grep -v "^skills/$n/" | grep -v '^skills/orient/')"
  [ -z "$callers" ] && { echo "   $n has no caller outside orient"; fail=1; }
done

echo "5. references to user-invoked skills say so"
# Naming a skill in prose reads as an instruction to invoke it. A user-invoked
# skill cannot be reached by any skill, so a reference to one has to say whose
# hop it is. orient is not exempt: listing a skill by design settles whether the
# map may name it, not whether it has to say who makes the hop.
for d in skills/*/; do
  n="$(basename "$d")"
  grep -q '^disable-model-invocation:[[:space:]]*true' "$d/SKILL.md" 2>/dev/null || continue
  # Match only backticked references — `name` or `/name`. Several skill names are
  # ordinary English (handoff, code-review, research), and prose using the word
  # is not an instruction to invoke the skill.
  #
  # Look for the flag beside the reference, not anywhere in the file: one flagged
  # mention elsewhere would otherwise excuse every unflagged one.
  while IFS=: read -r c ln _; do
    [ -n "$c" ] || continue
    case "$c" in skills/"$n"/*) continue ;; esac
    # Five lines, not two: one flag above a list has to reach the last bullet,
    # and one above a table has to clear the header and separator rows.
    #
    # Every phrase below is specific to whose hop it is. "tell the user" and
    # "ask the user" were tried and dropped — they are ordinary instruction
    # phrasing, so any nearby "Which option?" prompt silently excused a real
    # violation, which is the failure this check exists to prevent.
    sed -n "$(( ln > 5 ? ln - 5 : 1 )),$(( ln + 5 ))p" "$c" \
      | grep -qi "user-invoked\|yours to make\|theirs to make\|yours to type\|yours to launch" \
      || { echo "   UNFLAGGED $n <- $c:$ln"; fail=1; }
  done <<<"$(grep -RnE --include='*.md' -- "\`/?$n\`" skills 2>/dev/null)"
done

echo "6. every bundled .md is named by a pointer"
# A reference file exists only if a context pointer names it. Any file in the
# skill's directory may hold the pointer (a scaffold script names its templates).
for d in skills/*/; do
  while IFS= read -r f; do
    b="$(basename "$f")"
    grep -rqF --exclude="$b" -- "$b" "$d" || { echo "   ORPHAN $f"; fail=1; }
  done <<<"$(find "$d" -name '*.md' ! -name SKILL.md)"
done

echo "7. harness tool names stay in the harness reference"
# A skill says what it needs in one generic sentence and points at
# $HARNESS_REF for the command, so the same text works in every harness. Every
# text file counts, since a skill's templates and scripts reach the agent too.
#
# OMP's `task`, `ask` and `todo` and OpenCode 2's `subagent` and `question`
# are ordinary words, so like `prototype` in check 2 they match only backticked.
HARNESS_REF=skills/handoff/references/harness.md
HARNESS_TOOLS='mcp__[A-Za-z0-9_]+'
HARNESS_TOOLS+='|\b(ListAgents|SendMessage|AskUserQuestion|EnterWorktree|ExitWorktree|WorktreeCreate)\b'
HARNESS_TOOLS+='|\b(TaskCreate|TaskUpdate|TaskList|TaskGet|TodoWrite|todowrite|ToolSearch|invoke_subagent|subagent_type)\b'
HARNESS_TOOLS+='|\b(ask_question|update_steps|define_subagent|manage_subagents)\b'
HARNESS_TOOLS+='|\b(spawn_task|archive_session|get_session)\b'
HARNESS_TOOLS+='|isolation: "worktree"|\b(Agent|Task) (tool|call)\b'
HARNESS_TOOLS+='|`(task|subagent|ask|todo|question)`'
while IFS=: read -r f ln tool; do
  [ -n "$f" ] || continue
  echo "   HARNESS TOOL $tool <- $f:$ln"; fail=1
done <<<"$(grep -RnoIE -- "$HARNESS_TOOLS" skills 2>/dev/null | grep -v "^$HARNESS_REF:")"

[ $fail -eq 0 ] && echo "PASS" || echo "FAIL"
exit $fail
