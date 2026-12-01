#!/usr/bin/env bash
#
# audit.sh — what is in this set, how each is invoked, and what it costs.
#
# A model-invoked skill's description sits in every context window; its body only
# loads when the skill fires. A user-invoked skill costs nothing until you type it.
# The total below is therefore the per-turn price of the whole set.

set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

# Length of the description field, including YAML block scalars that span lines.
desc_bytes() {
  awk '
    NR==1 && /^---[[:space:]]*$/ {fm=1; next}
    fm && /^---[[:space:]]*$/ {exit}
    fm && /^description:[[:space:]]*/ {
      d=1; line=$0; sub(/^description:[[:space:]]*/,"",line); n+=length(line)+1; next }
    fm && d && /^[A-Za-z_-]+:/ {d=0}
    fm && d {sub(/^[[:space:]]+/,"",$0); n+=length($0)+1}
    END {print n+0}
  ' "$1"
}

total=0; model=0; user=0; rows=()
for f in skills/*/SKILL.md; do
  name="$(basename "$(dirname "$f")")"
  if grep -q '^disable-model-invocation:[[:space:]]*true' "$f"; then
    user=$((user+1)); rows+=("$(printf '%-4s %6s  %s' "U" "-" "$name")")
  else
    b="$(desc_bytes "$f")"; total=$((total+b)); model=$((model+1))
    rows+=("$(printf '%-4s %6s  %s' "M" "$b" "$name")")
  fi
done

# Piping the loop into sort would run it in a subshell and lose the counters.
printf '%-4s %6s  %s\n' "INV" "BYTES" "SKILL"
printf '%s\n' "${rows[@]}" | sort -k1,1 -k2,2nr

printf '\n  %s skills — %s model-invoked, %s user-invoked\n' "$((model+user))" "$model" "$user"
printf '  resident: %s bytes (~%s tokens per turn)\n' "$total" "$((total/4))"
