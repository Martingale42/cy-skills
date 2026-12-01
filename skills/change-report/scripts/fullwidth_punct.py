"""Convert half-width punctuation to full-width in the Chinese prose of an HTML page.

Converts , : ; ? ! when adjacent to CJK, and paired parentheses when their content or the
character before them is CJK, so thousands separators (39,335), times (09:00), SVG path data
and URLs stay untouched. <style>, <script>, <pre> and <code> blocks are left byte for byte:
CSS, the page's JSON data and its JavaScript would break, and code is quoted verbatim.

Chinese strings inside <script>, the page data and the labels JavaScript draws, are therefore not
converted. The run counts their half-width punctuation separately, to be fixed at the source.

Usage:
    uv run --no-project python fullwidth_punct.py PAGE.html [PAGE.html ...]

Exits non-zero when half-width punctuation still follows CJK in the prose or in a script.
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from pathlib import Path

logger = logging.getLogger("fullwidth_punct")
DESCRIPTION = "Convert half-width punctuation to full-width in the Chinese prose of an HTML page."

# Escapes rather than literals, since some write paths normalize full-width characters to half-width
CJK = "\u4e00-\u9fff\u3000-\u303f\uff01-\uff60"
FULL = {",": "\uff0c", ":": "\uff1a", ";": "\uff1b", "?": "\uff1f", "!": "\uff01"}
LPAREN, RPAREN = "\uff08", "\uff09"
PROTECTED = re.compile(r"(<(style|script|pre|code)\b[^>]*>.*?</\2\s*>)", re.S | re.I)
RESIDUAL = re.compile("[\u4e00-\u9fff][,:;?!(]")
SCRIPT_BLOCK = re.compile(r"<script\b", re.I)


def convert(text: str) -> str:
    """Return text with half-width punctuation next to CJK replaced by its full-width form."""

    def paren(m: re.Match[str]) -> str:
        inner = m.group(1)
        before = text[m.start() - 1] if m.start() > 0 else ""
        if re.search(f"[{CJK}]", inner) or re.match(f"[{CJK}]", before):
            return f"{LPAREN}{inner}{RPAREN}"
        return m.group(0)

    text = re.sub(r"\(([^()<>]*)\)", paren, text)
    for half, full in FULL.items():
        text = re.sub(f"(?<=[{CJK}]){re.escape(half)}", full, text)
        text = re.sub(f"{re.escape(half)}(?=[{CJK}])", full, text)
    return text


def process(path: Path) -> tuple[int, int]:
    """Convert path in place; return the residual counts in prose and in script blocks."""
    parts = PROTECTED.split(path.read_text(encoding="utf-8"))

    # split() yields [prose, block, tag name, prose, block, tag name, ..., prose]
    prose = [convert(s) for s in parts[0::3]]
    blocks = parts[1::3]
    out = prose[0] + "".join(b + p for b, p in zip(blocks, prose[1:]))
    path.write_text(out, encoding="utf-8")
    in_prose = sum(len(RESIDUAL.findall(s)) for s in prose)
    in_scripts = sum(len(RESIDUAL.findall(b)) for b in blocks if SCRIPT_BLOCK.match(b))
    logger.info("%s: residual half-width after CJK, prose %d, scripts %d", path, in_prose, in_scripts)
    if in_scripts:
        logger.info("%s: scripts are left as is; fix those strings in data.json or the template", path)
    return in_prose, in_scripts


def main() -> None:
    """Parse arguments, convert every file, and exit non-zero if any residual remains."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("pages", type=Path, nargs="+")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    residual = sum(sum(process(p)) for p in args.pages)
    sys.exit(1 if residual else 0)


if __name__ == "__main__":
    main()
