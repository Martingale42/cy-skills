#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Register this repository's hooks in a Claude Code settings file, or remove them."""

import argparse
import json
import shutil
from pathlib import Path

MANIFEST = Path(__file__).resolve().parent.parent / "hooks" / "hooks.json"
BACKUP_SUFFIX = ".before-cy-skills"


def without_ours(settings_hooks: dict, scripts: set[str]) -> dict:
    """Return the registrations with every command that runs one of our scripts taken out."""
    markers = tuple(f"/.claude/hooks/{script}" for script in scripts)
    kept_events = {}
    for event, groups in settings_hooks.items():
        kept_groups = []
        for group in groups:
            handlers = group.get("hooks", [])
            kept = [
                handler
                for handler in handlers
                if not any(marker in handler.get("command", "") for marker in markers)
            ]
            if kept or not handlers:
                kept_groups.append({**group, "hooks": kept} if handlers else group)
        if kept_groups:
            kept_events[event] = kept_groups
    return kept_events


def registration(entry: dict) -> dict:
    """Return one manifest entry in the shape settings.json holds."""
    handler = {
        "type": "command",
        "command": f'uv run --script "$HOME/.claude/hooks/{entry["script"]}"',
        "timeout": entry["timeout"],
    }
    matcher = {"matcher": entry["matcher"]} if "matcher" in entry else {}
    return {**matcher, "hooks": [handler]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("settings", type=Path)
    parser.add_argument("--remove", action="store_true")
    arguments = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    scripts = {entry["script"] for entries in manifest.values() for entry in entries}

    before = arguments.settings.read_text() if arguments.settings.exists() else "{}"
    settings = json.loads(before)
    hooks = without_ours(settings.get("hooks", {}), scripts)
    if not arguments.remove:
        for event, entries in manifest.items():
            hooks.setdefault(event, []).extend(registration(entry) for entry in entries)
    after = {**settings, "hooks": hooks}
    if not hooks:
        del after["hooks"]
    if after == settings:
        print(f"hooks already as wanted in {arguments.settings}")
        return
    if arguments.settings.exists():
        backup = arguments.settings.with_name(arguments.settings.name + BACKUP_SUFFIX)
        shutil.copy2(arguments.settings, backup)

    # Claude Code rereads the file while it runs, so it must never see half of it
    real_path = arguments.settings.resolve()
    partial = real_path.with_name(real_path.name + ".partial")
    partial.write_text(json.dumps(after, indent=2, ensure_ascii=False) + "\n")
    if real_path.exists():
        shutil.copymode(real_path, partial)
    partial.replace(real_path)
    print(f"{'removed' if arguments.remove else 'registered'} hooks in {arguments.settings}")


if __name__ == "__main__":
    main()
