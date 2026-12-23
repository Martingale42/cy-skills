#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# ///
"""Register this repository's hooks in a harness's own hook file, or remove them.

`hooks/hooks.json` holds the registrations of the two harnesses that read them from a file:
Claude Code's `settings.json` and Antigravity's `hooks.json`. An entry of either file is ours
when the script it runs resolves into this repository, and no other entry is changed.
"""

import argparse
import json
import os
import shlex
import shutil
import stat
import sys
from pathlib import Path
from typing import Any

REPOSITORY = Path(__file__).resolve().parent.parent
HOOKS = REPOSITORY / "hooks"
MANIFEST = HOOKS / "hooks.json"
BACKUP_SUFFIX = ".before-cy-skills"
HOME_SPELLINGS = ("$HOME", "${HOME}", "~")
ANTIGRAVITY_GROUP = "cy-skills"
SHELL_METACHARACTERS = frozenset(";&|<>`$\n")
NEW_FILE_MODE = 0o666
SUMMARY = "Register this repository's hooks in a harness's own hook file, or remove them."

Registry = dict[str, Any]
Manifest = dict[str, list[dict[str, Any]]]


def resolves_here(path: str | Path) -> bool:
    """Return whether an absolute path leads into this repository, its file there or gone."""
    try:
        return os.path.isabs(path) and Path(os.path.realpath(path)).is_relative_to(REPOSITORY)
    except (OSError, ValueError):
        return False


def command_words(command: str) -> list[str]:
    """Return the words of a shell command, split on spaces alone when its quoting is broken."""
    try:
        return shlex.split(command)
    except ValueError:
        return command.split()


def named_paths(command: str, home: Path) -> list[Path]:
    """Return a command's words as paths, with that home in place of each spelling of it."""
    paths = []
    for word in command_words(command):
        spelling = next((name for name in HOME_SPELLINGS if word.startswith(name + "/")), None)
        paths.append(Path(str(home) + word.removeprefix(spelling) if spelling else word))
    return paths


def is_claude_command_ours(command: str, scripts: set[str], claude_directory: Path) -> bool:
    """Return whether a command runs, from that home's hooks directory, a link into this repository.

    A script the manifest names with nothing installed under its name counts as ours too, since
    nothing there is another's and the command can only fail.
    """
    hooks_directory = claude_directory / "hooks"
    for installed in named_paths(command, claude_directory.parent):
        if not installed.is_relative_to(hooks_directory):
            continue
        if installed.is_symlink():
            is_ours = resolves_here(installed)
        else:
            script = installed.relative_to(hooks_directory).as_posix()
            is_ours = script in scripts and not installed.exists()
        if is_ours:
            return True
    return False


def claude_handler(entry: dict[str, Any]) -> dict[str, Any]:
    """Return one manifest entry in the shape settings.json holds."""
    handler = {
        "type": "command",
        "command": f'uv run --script "$HOME/.claude/hooks/{entry["script"]}"',
        "timeout": entry["timeout"],
    }
    matcher = {"matcher": entry["matcher"]} if "matcher" in entry else {}
    return {**matcher, "hooks": [handler]}


def claude_settings(
    settings: Registry, manifest: Manifest, claude_directory: Path, is_removal: bool
) -> Registry:
    """Return the settings with our registrations taken out and, on an install, put back last."""
    scripts = {entry["script"] for entries in manifest.values() for entry in entries}
    kept_events: dict[str, list[dict[str, Any]]] = {}
    for event, groups in settings.get("hooks", {}).items():
        kept_groups = []
        for group in groups:
            handlers = group.get("hooks", [])
            kept = [
                handler
                for handler in handlers
                if not is_claude_command_ours(handler.get("command", ""), scripts, claude_directory)
            ]
            if kept or not handlers:
                kept_groups.append({**group, "hooks": kept} if handlers else group)
        if kept_groups:
            kept_events[event] = kept_groups
    if not is_removal:
        for event, entries in manifest.items():
            kept_events.setdefault(event, []).extend(claude_handler(entry) for entry in entries)
    wanted = {**settings, "hooks": kept_events}
    if not kept_events:
        del wanted["hooks"]
    return wanted


def antigravity_handler(entry: dict[str, Any]) -> dict[str, Any]:
    """Return one manifest entry in the shape Antigravity holds, flat when it has no matcher."""
    handler = {
        "type": "command",
        "command": shlex.quote(str(HOOKS / entry["script"])),
        "timeout": entry["timeout"],
    }
    return {"matcher": entry["matcher"], "hooks": [handler]} if "matcher" in entry else handler


def is_antigravity_command_ours(command: object) -> bool:
    """Return whether an Antigravity hook command runs only a file of this repository."""
    if not isinstance(command, str):
        return False
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        tokens = []
    if len(tokens) == 1 and command == shlex.quote(tokens[0]) and resolves_here(tokens[0]):
        return True

    # A legacy unquoted path with spaces has multiple words and exists as one file
    return (
        not any(char in SHELL_METACHARACTERS for char in command)
        and resolves_here(command)
        and os.path.isfile(command)
    )


def is_antigravity_group_ours(group: Any) -> bool:
    """Return whether a group has commands and each of them runs a file of this repository."""
    try:
        commands = [
            leaf["command"]
            for key, handlers in group.items()
            if not (key == "enabled" and isinstance(handlers, bool))
            for handler in handlers
            for leaf in handler.get("hooks", [handler])
        ]
    except (AttributeError, KeyError, TypeError):
        return False
    return bool(commands) and all(is_antigravity_command_ours(command) for command in commands)


def antigravity_groups(
    groups: Registry, manifest: Manifest, is_removal: bool, is_forced: bool
) -> Registry | None:
    """Return the groups with ours as wanted, or None when a group of our name is another's."""
    is_named = ANTIGRAVITY_GROUP in groups
    if is_removal:
        if not (is_named and is_antigravity_group_ours(groups[ANTIGRAVITY_GROUP])):
            return groups
        return {name: group for name, group in groups.items() if name != ANTIGRAVITY_GROUP}
    if is_named and not is_forced and not is_antigravity_group_ours(groups[ANTIGRAVITY_GROUP]):
        return None
    ours = {
        event: [antigravity_handler(entry) for entry in entries]
        for event, entries in manifest.items()
    }

    # A group already there keeps its place, a new one goes last, so that a refusal of ours
    # never ends an event for another tool's group.
    return {**groups, ANTIGRAVITY_GROUP: ours}


def write_registry(registry: Path, wanted: Registry) -> None:
    """Replace the file in one step, keeping its mode and a copy of what it held."""
    if registry.exists():
        shutil.copy2(registry, registry.with_name(registry.name + BACKUP_SUFFIX))

    # A harness rereads the file while it runs, so it must never see half of it, and a settings
    # file can hold secrets, so the new one is never more readable than the old.
    real_path = registry.resolve()
    mode = stat.S_IMODE(real_path.stat().st_mode) if real_path.exists() else NEW_FILE_MODE
    partial = real_path.with_name(real_path.name + ".partial")
    partial.unlink(missing_ok=True)
    descriptor = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with open(descriptor, "w", encoding="utf-8") as partial_file:
        partial_file.write(json.dumps(wanted, indent=2, ensure_ascii=False) + "\n")
    if real_path.exists():
        shutil.copymode(real_path, partial)
    partial.replace(real_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=SUMMARY)
    parser.add_argument("harness", choices=("claude", "antigravity"))
    parser.add_argument("registry", type=Path, nargs="?", help="the harness's own hook file")
    parser.add_argument("--remove", action="store_true")
    parser.add_argument(
        "--force", action="store_true", help="replace an Antigravity group of our name"
    )
    parser.add_argument(
        "--scripts", action="store_true", help="print the scripts the harness runs, and stop"
    )
    arguments = parser.parse_args()
    manifest: Manifest = json.loads(MANIFEST.read_text())[arguments.harness]
    if arguments.scripts:
        scripts = {entry["script"] for entries in manifest.values() for entry in entries}
        print("\n".join(sorted(scripts)))
        return
    if arguments.registry is None:
        parser.error("name the harness's hook file")
    registry = arguments.registry.absolute()

    try:
        before = json.loads(registry.read_text()) if registry.exists() else {}
    except ValueError as exc:
        sys.exit(f"hooks not changed: {registry} is not JSON ({exc})")
    if not isinstance(before, dict):
        sys.exit(f"hooks not changed: {registry} does not hold a JSON object")

    if arguments.harness == "claude":
        wanted = claude_settings(before, manifest, registry.parent, arguments.remove)
    else:
        wanted = antigravity_groups(before, manifest, arguments.remove, arguments.force)
    if wanted is None:
        print(f"skip (exists, not ours): group {ANTIGRAVITY_GROUP} in {registry}")
        return
    if wanted == before:
        print(f"hooks already as wanted in {registry}")
        return
    write_registry(registry, wanted)
    print(f"{'removed' if arguments.remove else 'registered'} hooks in {registry}")


if __name__ == "__main__":
    main()
