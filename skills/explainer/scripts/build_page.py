"""Inject exported data and HTML snippets into a lesson-book template and write the publishable fragment.

The template holds exactly one __DATA__ placeholder inside a JSON script tag. Other __NAME__
placeholders are filled from --include NAME=FILE, for an inline SVG diagram or a shared JS module.

Usage:
    uv run --no-project python build_page.py --data data.json --template template.html --out page.html \
        [--include ARCH=arch.svg.html] [--include CEM=cem.js] [--digits 5]
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger("build_page")
DESCRIPTION = "Inject exported data and snippets into a lesson-book template."
PLACEHOLDER = "__DATA__"
LEFTOVER = re.compile(r"__[A-Z][A-Z0-9_]*__")


def round_sig(x: Any, digits: int) -> Any:
    """
    Definition: Round every float in a nested structure to a fixed number of significant digits.
    Formula:    x -> float(f"{x:.{digits}g}"), applied recursively to dicts and lists.
    Domain:     Finite floats; NaN or infinity raises, since browsers reject them in JSON.
    Returns:    The same structure; significant digits keep tiny values (3e-5) from rounding to 0.
    """
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ValueError(f"non-finite value {x!r} in page data; export null instead")
        return float(f"{x:.{digits}g}")
    if isinstance(x, dict):
        return {k: round_sig(v, digits) for k, v in x.items()}
    if isinstance(x, list):
        return [round_sig(v, digits) for v in x]
    return x


def build(data: Path, template: Path, out: Path, includes: dict[str, Path], digits: int) -> None:
    """Write the fragment for template filled with data and includes to out."""
    page = template.read_text(encoding="utf-8")
    if page.count(PLACEHOLDER) != 1:
        raise ValueError(f"expected exactly one {PLACEHOLDER} in {template}")
    for name, path in includes.items():
        token = f"__{name}__"
        if token not in page:
            raise ValueError(f"{token} is not in {template}")
        page = page.replace(token, path.read_text(encoding="utf-8"))
    blob = json.dumps(round_sig(json.loads(data.read_text(encoding="utf-8")), digits),
                      ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    page = page.replace(PLACEHOLDER, blob.replace("</", "<\\/"))
    left = sorted(set(LEFTOVER.findall(page.replace(blob.replace("</", "<\\/"), ""))))
    if left:
        raise ValueError(f"unfilled placeholders: {left}")
    out.write_text(page, encoding="utf-8")
    logger.info("wrote %s (%.0f KiB, data %.0f KiB)", out, out.stat().st_size / 1024, len(blob) / 1024)


def main() -> None:
    """Parse arguments and build."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--include", action="append", default=[], metavar="NAME=FILE")
    parser.add_argument("--digits", type=int, default=5, help="significant digits kept for floats")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    includes = {}
    for item in args.include:
        name, _, file = item.partition("=")
        if not name or not file:
            parser.error(f"--include wants NAME=FILE, got {item!r}")
        includes[name] = Path(file)
    build(args.data, args.template, args.out, includes, args.digits)


if __name__ == "__main__":
    main()
