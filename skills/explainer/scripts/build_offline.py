"""Turn a published Artifact page fragment into a self-contained offline HTML file.

The fragment is the file passed to the Artifact tool (no doctype, Google Fonts links at the top).
This script subsets the fonts to the characters the page uses, embeds them as woff2 data URIs,
drops the Google Fonts links and wraps the page in a full document skeleton. It refuses to write
a file that still loads anything over the network.

Usage:
    uv run --no-project python build_offline.py FRAGMENT.html OUT.html [--fonts-dir DIR] [--extra-chars CHARS]

Needs `uvx` (fonttools[woff] is fetched on demand). The full TTFs are downloaded once from
github.com/google/fonts (all SIL OFL 1.1) into the cache directory and checked by SHA-256.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import logging
import os
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path

logger = logging.getLogger("build_offline")
DESCRIPTION = "Turn a published Artifact page fragment into a self-contained offline HTML file."

FONTS_BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTTOOLS = "fonttools[woff]==4.67.0"

# (family, CSS weight, cache file name, path under FONTS_BASE, SHA-256 of the TTF)
FACES = (
    ("LXGW WenKai TC", "400", "wenkai-regular.ttf", "lxgwwenkaitc/LXGWWenKaiTC-Regular.ttf",
     "4fcc5aec11cbbf737b0cfab7b63796f7f280087a7a656b2f13342cd5e5318d95"),
    ("LXGW WenKai TC", "700", "wenkai-bold.ttf", "lxgwwenkaitc/LXGWWenKaiTC-Bold.ttf",
     "5c9feadfd928f3ae3860e7d001ad3d0d0c55b0157fff08cd4d51b51aca677f23"),
    ("Noto Sans TC", "100 900", "notosanstc.ttf", "notosanstc/NotoSansTC%5Bwght%5D.ttf",
     "864727d210d54f2537bbe23b3a839436c3992af72de9322af5270897246bd44f"),
    ("JetBrains Mono", "100 800", "jetbrainsmono.ttf", "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
     "48715a42ec242c21e9f02692891e147d022299a52e48d5e413e1a942193ffeda"),
)

# Glyphs that scripts may render at run time without them appearing in the page source
EXTRA_CHARS = "−±×÷≈≠≤≥∞√∂∈ΣΔδαβθρπτφωλγμσεξ∇‖·°‰ᵀ²³₀₁₂₉→←↑↓‹›…・　，。：；「」（）"
RESET = (
    ":root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);"
    "padding-bottom:env(safe-area-inset-bottom,0px)}\n"
    "body{margin:0;font:14px system-ui,sans-serif}\nimg{max-width:100%}\n"
    "[hidden]{display:none!important}\n"
)


def default_fonts_dir() -> Path:
    """Return the per-user cache directory for the full TTFs."""
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "explainer-fonts"


def sha256(path: Path) -> str:
    """Return the hex SHA-256 of a file."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def ensure_font(fonts_dir: Path, name: str, remote: str, digest: str) -> Path:
    """Return the cached TTF, downloading and checking it first if it is missing or wrong."""
    path = fonts_dir / name
    if path.exists() and sha256(path) == digest:
        return path
    fonts_dir.mkdir(parents=True, exist_ok=True)
    url = FONTS_BASE + remote
    logger.info("downloading %s", url)
    part = path.with_suffix(".part")
    with urllib.request.urlopen(url, timeout=120) as resp, part.open("wb") as fh:
        while block := resp.read(1 << 20):
            fh.write(block)
    got = sha256(part)
    if got != digest:
        part.unlink()
        raise ValueError(f"{url} has SHA-256 {got}, expected {digest}; google/fonts changed the file")
    part.replace(path)
    return path


def subset(ttf: Path, chars_file: Path, out: Path) -> None:
    """Subset one font to the characters in chars_file and write it as woff2."""
    subprocess.run(
        ["uvx", "--from", FONTTOOLS, "pyftsubset", str(ttf), f"--text-file={chars_file}",
         "--flavor=woff2", "--layout-features=*", "--no-hinting", f"--output-file={out}"],
        check=True, capture_output=True,
    )


def build(fragment: Path, out: Path, fonts_dir: Path, extra: str = "") -> None:
    """Write the offline document for fragment to out."""
    page = fragment.read_text(encoding="utf-8")
    if re.match(r"\s*<!doctype", page, re.I):
        raise ValueError(f"{fragment} is a full document; pass the fragment given to the Artifact tool")
    if "</style>" not in page:
        raise ValueError(f"{fragment} has no <style> block to anchor the head")
    cut = page.index("</style>") + len("</style>")
    head, body = page[:cut], page[cut:]
    head = re.sub(r"<link[^>]*fonts\.(googleapis|gstatic)\.com[^>]*>\n?", "", head)
    chars = (set(page) | {chr(c) for c in range(0x20, 0x7F)} | set(EXTRA_CHARS) | set(extra)) - set("\n\r\t")
    faces = []
    with tempfile.TemporaryDirectory() as tmp:
        chars_file = Path(tmp) / "chars.txt"
        chars_file.write_text("".join(sorted(chars)), encoding="utf-8")
        for family, weight, name, remote, digest in FACES:
            ttf = ensure_font(fonts_dir, name, remote, digest)
            woff2 = Path(tmp) / (Path(name).stem + ".woff2")
            subset(ttf, chars_file, woff2)
            data = base64.b64encode(woff2.read_bytes()).decode()
            faces.append(
                f'@font-face{{font-family:"{family}";font-style:normal;font-weight:{weight};'
                f'font-display:swap;src:url(data:font/woff2;base64,{data}) format("woff2")}}\n'
            )
            logger.info("%s %s: %.0f KiB", family, weight, woff2.stat().st_size / 1024)
    doc = (
        '<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"<style>\n{RESET}{''.join(faces)}</style>\n{head}\n</head>\n<body>\n{body}\n</body>\n</html>\n"
    )
    external = re.findall(r'(?:src|href)\s*=\s*["\']?(https?://[^"\'\s>]+)', doc)
    external += re.findall(r'url\(\s*["\']?(https?://[^"\')]+)', doc)
    external += re.findall(r'@import\s+["\'](https?://[^"\']+)', doc)
    if external:
        raise ValueError(f"the page still loads external resources: {sorted(set(external))}")
    out.write_text(doc, encoding="utf-8")
    logger.info("wrote %s (%.2f MiB, %d characters)", out, out.stat().st_size / 2**20, len(chars))


def main() -> None:
    """Parse arguments and build."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("fragment", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--fonts-dir", type=Path, default=default_fonts_dir())
    parser.add_argument("--extra-chars", default="", help="characters scripts render that the source lacks")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    build(args.fragment, args.out, args.fonts_dir, args.extra_chars)


if __name__ == "__main__":
    main()
