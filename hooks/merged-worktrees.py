#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Report idle, clean worktrees whose commits have been integrated. Never remove them."""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

MERGE_COMMAND = re.compile(r"\bgit\b[^;&|\n]*\b(merge|cherry-pick)\b")
AGENT_PREFIX = "agent-"


def git(directory: str, *arguments: str) -> str | None:
    """Keep failed checks distinct from an empty status or cherry list."""
    result = subprocess.run(["git", "-C", directory, *arguments], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def list_worktrees(directory: str) -> list[dict[str, str]]:
    """Return each worktree of the repository as its porcelain fields."""
    blocks = (git(directory, "worktree", "list", "--porcelain") or "").split("\n\n")
    return [
        dict(line.partition(" ")[::2] for line in block.splitlines())
        for block in blocks
        if block.strip()
    ]


def integrated(directory: str, target: str, head: str) -> bool:
    if not git(directory, "merge-base", target, head):
        return False
    changes = git(directory, "cherry", target, head)
    return changes is not None and not any(line.startswith("+") for line in changes.splitlines())


def merged_worktrees(directory: str, subagents_dir: Path | None, idle: set[Path] | None = None) -> list[str]:
    """Return the session's idle, clean agent worktrees that hold no unmerged commit."""
    worktrees = list_worktrees(directory)
    if idle is not None:
        # Only the caller can attest ownership and idleness on an arbitrary host.
        current = git(directory, "rev-parse", "--show-toplevel")
        target = git(directory, "rev-parse", "--verify", "HEAD")
        if not current or not target:
            raise SystemExit("Run from the integration checkout with a commit.")
        candidates = idle - {Path(current.rstrip("\n")).resolve()}
        agent_trees = [t for t in worktrees if Path(t["worktree"]).resolve() in candidates]
        target_heads = {target.strip()}
    else:
        agent_trees = [
            tree for tree in worktrees if Path(tree["worktree"]).name.startswith(AGENT_PREFIX)
        ]
        target_heads = {
            tree["HEAD"] for tree in worktrees if tree not in agent_trees and "HEAD" in tree
        }
    merged = []
    for tree in agent_trees:
        path = Path(tree["worktree"])

        if "locked" in tree or "HEAD" not in tree or not path.is_dir():
            continue
        if subagents_dir is not None and not (subagents_dir / f"{path.name}.jsonl").exists():
            continue
        if git(str(path), "status", "--porcelain") != "":
            continue
        if any(integrated(directory, head, tree["HEAD"]) for head in target_heads):
            merged.append(str(path))
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--idle", type=Path, nargs="+", help="owned idle worktrees to check against HEAD")
    args = parser.parse_args()
    if args.idle:
        for path in merged_worktrees(".", None, {path.resolve() for path in args.idle}):
            print(path)
        return

    payload = json.load(sys.stdin)

    # Only the main session merges, a subagent must not remove its siblings' worktrees
    if payload.get("agent_id"):
        return
    event = payload["hook_event_name"]
    command = (payload.get("tool_input") or {}).get("command", "")
    if event == "PostToolUse" and not MERGE_COMMAND.search(command):
        return
    subagents_dir = Path(payload["transcript_path"]).parent / payload["session_id"] / "subagents"
    merged = merged_worktrees(payload["cwd"], subagents_dir)
    if not merged:
        return
    text = (
        f"{len(merged)} subagent worktrees are merged and still on disk. Remove them now: copy out "
        "what a ticket cites from each one's results/, then `git worktree remove <path>` without "
        "--force and `git branch -D worktree-<name>`. A later fix goes to a fresh subagent.\n"
        + "\n".join(merged)
    )
    if event == "PreToolUse":
        decision = {"permissionDecision": "deny", "permissionDecisionReason": text}
    else:
        decision = {"additionalContext": text}
    print(json.dumps({"hookSpecificOutput": {"hookEventName": event, **decision}}))


if __name__ == "__main__":
    main()
