"""Export the numeric rows of a change report's claims ledger as the page's data.json.

A row is exported when its `claim` is a dotted ASCII key (`tests.after`, `prs.0.files`) and its
`value` is one number. Every other row (a sentence claim, a sha, a date) stays in the ledger only.
A dotted key whose value is not a number, or a key that is both a number and a parent of another
key, is an error, so the page cannot bind to something the ledger does not say.

Usage:
    uv run --no-project python export_data.py claims.csv page/data.json
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("export_data")
DESCRIPTION = "Export the numeric rows of a claims ledger as nested JSON."
KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z0-9_]+)+", re.ASCII)
COLUMNS = ("claim", "value", "source", "label", "check")
NUMBER = re.compile(r"-?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?([eE][-+]?\d+)?", re.ASCII)


def parse_number(text: str | None) -> int | float:
    """Return text as an int when it is integral, else as a float; raise ValueError otherwise.

    Commas are accepted only as thousands separators, so two numbers in one cell are refused.
    """
    cleaned = (text or "").strip()
    if not NUMBER.fullmatch(cleaned):
        raise ValueError(cleaned)
    cleaned = cleaned.replace(",", "")
    try:
        return int(cleaned)
    except ValueError:
        return float(cleaned)


def export(ledger: Path, out: Path) -> dict[str, Any]:
    """Write the nested data of ledger's keyed rows to out and return it."""
    data: dict[str, Any] = {}
    with ledger.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        missing = set(COLUMNS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{ledger} lacks columns {sorted(missing)}")
        for line, row in enumerate(reader, start=2):
            key = row["claim"].strip()
            if not KEY.fullmatch(key):
                continue
            try:
                value = parse_number(row["value"])
            except ValueError:
                raise ValueError(f"{ledger}:{line}: {key} is a data key but {row['value']!r} is not one number") from None
            node = data
            *parents, leaf = key.split(".")
            for part in parents:
                node = node.setdefault(part, {})
                if not isinstance(node, dict):
                    raise ValueError(f"{ledger}:{line}: {key} nests under a number")
            if leaf in node:
                raise ValueError(f"{ledger}:{line}: {key} is set twice or is already a parent")
            node[leaf] = value
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    logger.info("wrote %s", out)
    return data


def main() -> None:
    """Parse arguments and export."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    export(args.ledger, args.out)


if __name__ == "__main__":
    main()
