#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Make a session remove each subagent worktree whose commits it has merged."""

import json
import re
import subprocess
import sys
from pathlib import Path

MERGE_COMMAND = re.compile(r"\bgit\b[^;&|\n]*\b(merge|cherry-pick)\b")
AGENT_PREFIX = "agent-"


def git(directory: str, *arguments: str) -> str:
    """Return git's output in a directory, or an empty string if git fails."""
    result = subprocess.run(["git", "-C", directory, *arguments], capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else ""


def list_worktrees(directory: str) -> list[dict[str, str]]:
    """Return each worktree of the repository as its porcelain fields."""
    blocks = git(directory, "worktree", "list", "--porcelain").split("\n\n")
    return [
        dict(line.partition(" ")[::2] for line in block.splitlines())
        for block in blocks
        if block.strip()
    ]


def merged_worktrees(directory: str, subagents_dir: Path) -> list[str]:
    """Return the session's idle, clean agent worktrees that hold no unmerged commit."""
    worktrees = list_worktrees(directory)
    agent_trees = [
        tree for tree in worktrees if Path(tree["worktree"]).name.startswith(AGENT_PREFIX)
    ]
    target_heads = {
        tree["HEAD"] for tree in worktrees if tree not in agent_trees and "HEAD" in tree
    }
    merged = []
    for tree in agent_trees:
        path = Path(tree["worktree"])

        # Claude Code locks a worktree while its agent runs
        if "locked" in tree or not (subagents_dir / f"{path.name}.jsonl").exists():
            continue
        is_merged = any(
            "+"
            not in {line[:1] for line in git(directory, "cherry", head, tree["HEAD"]).splitlines()}
            for head in target_heads
            if git(directory, "merge-base", head, tree["HEAD"])
        )
        if is_merged and path.exists() and not git(str(path), "status", "--porcelain"):
            merged.append(str(path))
    return merged


def main() -> None:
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
