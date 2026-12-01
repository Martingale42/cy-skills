"""Render a lesson-book page headless and report what a reader would hit.

Takes screenshots at desktop and phone width in light and dark, and fails on console or page
errors, on horizontal overflow and on chart labels cut off by a clipping box. With --offline it blocks every request that is not file: or
data:, fails on any attempt, checks the embedded fonts loaded, and clicks through every button
and slider end to list rendered characters the file does not contain (glyphs the subset lacks).

A fragment (no doctype, as passed to the Artifact tool) is wrapped in a minimal document first,
the way the Artifact host wraps it.

Usage:
    uv run --no-project --with playwright python check_page.py PAGE.html --out SHOTS_DIR [--offline]
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

logger = logging.getLogger("check_page")
DESCRIPTION = "Render a lesson-book page headless and report what a reader would hit."

# Where Playwright's own Chrome is not installed, its headless shell is
HEADLESS_SHELL = Path.home() / ".cache/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-linux64/chrome-headless-shell"
VIEWPORTS = {"desktop": (1280, 900), "phone": (390, 844)}
TILE = 2400

OVERFLOW_JS = """() => {
  const w = document.documentElement.clientWidth, out = [];
  for (const e of document.querySelectorAll('body *')) {
    const r = e.getBoundingClientRect();
    if (r.width && r.right > w + 1) {
      let p = e.parentElement, clipped = false;
      while (p && p !== document.body) {
        const s = getComputedStyle(p);
        if (['auto', 'scroll', 'hidden'].includes(s.overflowX)) { clipped = true; break; }
        p = p.parentElement;
      }
      if (!clipped) out.push(`${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\\s+/).join('.') : ''} +${Math.round(r.right - w)}px`);
    }
  }
  return { scrollWidth: document.documentElement.scrollWidth, width: w, offenders: out.slice(0, 12) };
}"""

# A chart label past the edge of the nearest box that clips it reads as cut off, even inside a scroller
CLIPPED_JS = """() => {
  const out = [];
  for (const t of document.querySelectorAll('svg text')) {
    const r = t.getBoundingClientRect();
    if (!r.width || !t.textContent.trim()) continue;
    let p = t.parentElement;
    while (p && p !== document.body) {
      const s = getComputedStyle(p);
      if (s.overflowX !== 'visible' || s.overflowY !== 'visible') break;
      p = p.parentElement;
    }
    if (!p || p === document.body) continue;
    const b = p.getBoundingClientRect(), s = getComputedStyle(p);
    // A scroller's reachable area is its whole scroll width; SVG text spilling out of its svg does not extend it
    const scrolls = ['auto', 'scroll'].includes(s.overflowX);
    const left = scrolls ? b.left - p.scrollLeft : b.left;
    const c = { left, right: scrolls ? left + p.scrollWidth : b.right };
    if (r.right > c.right + 1 || r.left < c.left - 1) out.push(`"${t.textContent.trim().slice(0, 24)}" past ${p.tagName.toLowerCase()}${p.id ? '#' + p.id : ''} by ${Math.round(Math.max(r.right - c.right, c.left - r.left))}px`);
  }
  return out.slice(0, 12);
}"""

# Scrollers that need a sideways swipe; their screenshots look cut at the edge but are not
SCROLLERS_JS = """() => [...document.querySelectorAll('body *')].filter((e) => {
  const s = getComputedStyle(e);
  return ['auto', 'scroll'].includes(s.overflowX) && e.scrollWidth > e.clientWidth + 1;
}).map((e) => `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} in #${e.closest('section')?.id || '?'} (${e.scrollWidth}/${e.clientWidth}px)`)"""

TEXT_JS = """() => {
  const parts = [document.body.innerText];
  document.querySelectorAll('svg text, svg tspan, title').forEach((t) => parts.push(t.textContent));
  return parts.join('');
}"""

EXERCISE_JS = """async () => {
  const seen = [];
  const grab = () => { seen.push(document.body.innerText); document.querySelectorAll('svg text, svg tspan').forEach((t) => seen.push(t.textContent)); };
  for (const b of document.querySelectorAll('button')) { b.click(); await new Promise((r) => setTimeout(r, 30)); grab(); }
  for (const r of document.querySelectorAll('input[type=range]')) {
    for (const v of [r.min, r.max, r.defaultValue]) { r.value = v; r.dispatchEvent(new Event('input', { bubbles: true })); r.dispatchEvent(new Event('change', { bubbles: true })); await new Promise((q) => setTimeout(q, 30)); grab(); }
  }
  for (const s of document.querySelectorAll('select')) {
    for (const o of s.options) { s.value = o.value; s.dispatchEvent(new Event('change', { bubbles: true })); await new Promise((q) => setTimeout(q, 30)); grab(); }
  }
  return seen.join('');
}"""

FONTS_JS = """async () => { await document.fonts.ready;
  const fams = ['LXGW WenKai TC', 'Noto Sans TC', 'JetBrains Mono'];
  await Promise.all(fams.map((f) => document.fonts.load(`16px "${f}"`, '字a1')));
  return [...document.fonts].map((f) => `${f.family.replace(/"/g, '')} ${f.weight} ${f.status}`); }"""


def wrap_fragment(path: Path, tmp: Path) -> Path:
    """Return path itself for a full document, or a wrapped copy for a fragment."""
    page = path.read_text(encoding="utf-8")
    if re.match(r"\s*<!doctype", page, re.I):
        return path
    doc = ('<!doctype html>\n<html lang="zh-Hant">\n<head>\n<meta charset="utf-8">\n'
           '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
           f"</head>\n<body>\n{page}\n</body>\n</html>\n")
    out = tmp / path.name
    out.write_text(doc, encoding="utf-8")
    return out


def shoot(page: Page, out: Path, stem: str) -> list[str]:
    """Save the full page as tiles of at most TILE pixels and return their names."""
    height = page.evaluate("document.documentElement.scrollHeight")
    width = page.viewport_size["width"]
    names = []
    for i, top in enumerate(range(0, height, TILE)):
        name = f"{stem}-{i + 1:02d}.png"
        page.screenshot(path=str(out / name), full_page=True,
                        clip={"x": 0, "y": top, "width": width, "height": min(TILE, height - top)})
        names.append(name)
    return names


def check(target: Path, out: Path, offline: bool) -> dict:
    """Render target in every viewport and theme and return the findings."""
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {"page": str(target), "offline": offline, "runs": [], "failures": []}
    exe = os.environ.get("CHECK_PAGE_CHROME", str(HEADLESS_SHELL))
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        doc = wrap_fragment(target, Path(tmp))
        source_chars = set(doc.read_text(encoding="utf-8"))
        browser = p.chromium.launch(executable_path=exe if Path(exe).exists() else None)
        for vp, (w, h) in VIEWPORTS.items():
            for theme in ("light", "dark"):
                ctx = browser.new_context(viewport={"width": w, "height": h}, color_scheme=theme)
                page = ctx.new_page()
                errors: list[str] = []
                blocked: list[str] = []
                page.on("console", lambda m: errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None)
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                if offline:
                    def route(r):
                        if r.request.url.startswith(("file:", "data:")):
                            r.continue_()
                        else:
                            blocked.append(r.request.url)
                            r.abort()
                    page.route("**/*", route)
                page.goto(doc.as_uri(), wait_until="load")
                fonts = page.evaluate(FONTS_JS)
                page.wait_for_timeout(300)
                run = {"viewport": vp, "theme": theme, "overflow": page.evaluate(OVERFLOW_JS),
                       "tiles": shoot(page, out, f"{vp}-{theme}"), "fonts": fonts}
                if offline and vp == "desktop" and theme == "light":
                    rendered = page.evaluate(TEXT_JS) + page.evaluate(EXERCISE_JS)
                    missing = sorted(set(rendered) - source_chars - set("\n\r\t "))
                    run["missing_glyphs"] = "".join(missing)
                    if missing:
                        report["failures"].append(f"{vp}/{theme}: rendered characters not in the file: {''.join(missing)}")
                    failed = [f for f in fonts if f.endswith("error") or f.endswith("unloaded")]
                    if failed:
                        report["failures"].append(f"{vp}/{theme}: fonts not loaded: {failed}")
                run["errors"], run["blocked"] = errors, blocked
                if errors:
                    report["failures"].append(f"{vp}/{theme}: {len(errors)} error(s): {errors[:3]}")
                if blocked:
                    report["failures"].append(f"{vp}/{theme}: tried the network: {sorted(set(blocked))[:5]}")
                ov = run["overflow"]
                if ov["scrollWidth"] > ov["width"] + 1 or ov["offenders"]:
                    report["failures"].append(f"{vp}/{theme}: horizontal overflow {ov}")
                run["scrollers"] = page.evaluate(SCROLLERS_JS)
                run["clipped"] = page.evaluate(CLIPPED_JS)
                if run["clipped"]:
                    report["failures"].append(f"{vp}/{theme}: chart labels cut off: {run['clipped']}")
                report["runs"].append(run)
                ctx.close()
        browser.close()
    (out / "check.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main() -> None:
    """Parse arguments, check, and exit non-zero on any failure."""
    parser = argparse.ArgumentParser(description=DESCRIPTION)
    parser.add_argument("page", type=Path)
    parser.add_argument("--out", type=Path, required=True, help="directory for screenshots and check.json")
    parser.add_argument("--offline", action="store_true", help="block the network and check embedded fonts")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    report = check(args.page.resolve(), args.out, args.offline)
    for run in report["runs"]:
        logger.info("%s/%s: %d tile(s), scrollWidth %s", run["viewport"], run["theme"], len(run["tiles"]), run["overflow"]["scrollWidth"])
        if run["scrollers"] and run["theme"] == "light":
            logger.info("  %d box(es) scroll sideways: %s", len(run["scrollers"]), "; ".join(run["scrollers"][:8]))
    for f in report["failures"]:
        logger.error("FAIL %s", f)
    logger.info("%s; screenshots and check.json in %s", "PASS" if not report["failures"] else "FAIL", args.out)
    sys.exit(1 if report["failures"] else 0)


if __name__ == "__main__":
    main()
