# The lesson-book page

A lesson book teaches a friend the material in order, one lesson at a time. They can play with
the mechanism before they are asked to trust a verdict. This page is the same for every input
type; only the lessons' content changes.

## Anatomy

- **Hero**, in this order:
  - an eyebrow with the source, its version or commit, the date read, and what was done (重跑,
    照錄, or 重現＋類比);
  - a short name as `h1`, two to four words that also serve as `<title>`;
  - a lead paragraph saying what the material asks and what the page covers;
  - verdict cards, one finding each, as a sentence plus the number that carries it;
  - the method box with the label legend: where the numbers come from and what could not be got;
  - a table of contents.
- **Lessons**, numbered, because they are a real sequence. Each `h2` is a claim sentence or the
  question a friend would ask, never a topic label: 「快取搬到寫入端之後，讀取延遲少了一半」,
  not 「實驗結果」. The first sentence of each lesson gives its conclusion.
- **Glossary**: every term the page uses, a plain one-line definition each, acronyms spelled out.
  Define a term by what it does, never by another term.
- **Footer**: sources and paths, what came from reruns, and which in-browser pieces are
  reimplementations.

## Lesson order

The default arc, cut to what the material has:

1. **The world and the mechanism.** What is being modelled, in one concrete scene with one analogy.
2. **A playground.** The reader turns the knobs of the real formula and watches the effect.
3. **A replay of real runs.** Exported traces, step by step.
4. **Model internals.** Input → thinking → output for each model, side by side.
5. **Judging.** How a winner is decided, then the scoreboard.
6. **Caveats.** What the evidence cannot say, and the open questions.
7. **Advanced, optional.** The model structure in plain mathematics, added when the owner asks.

A material that is itself a chain of findings, such as two notebooks, follows its own logic
instead. Each lesson is one link, and captions point forward and back (「第 6 課從這裡接下去」).

## Interactive pieces

- Every chart is drawn from exported real data in the `__DATA__` JSON. Each one has a
  `<details>看表格` view of its numbers.
- Numbers in prose, captions and verdict cards are bound with `data-b="path:digits"`, so they
  cannot drift from the data. A number that cannot be bound must match a ledger row.
- Read every caption claim against the data before publishing. A caption that promises a size
  ("under 0.001", "rises with exploration") is the one most often wrong.
- A reimplementation in the browser is validated against the real output, as in
  [input-model.md](input-model.md), and labelled 示範.
- Use one analogy per concept, at most.

## Design system

The template carries it. Keep it, so the pages read as one series; `change-report` builds its
pages from the same template and scripts.

- **Fonts:**
  - LXGW WenKai TC for display;
  - Noto Sans TC for body;
  - JetBrains Mono for numbers and code.
- **Colours:** tokens on `:root`, redefined for dark mode under both
  `@media (prefers-color-scheme: dark)` and `:root[data-theme="dark"]`.
- **Series slots:** `--s1` blue, `--s2` orange and `--s3` aqua are slots from the dataviz reference
  palette.
  - Rename the `.who` classes per page, and keep the slot order.
  - A new colour passes the palette validator that `dataviz` names, in both themes.
  - A colour under 3:1 contrast gets direct labels.
- **Badges:**
  - `.ep.v` 已驗證, filled;
  - `.ep.i` 推論, dashed;
  - `.ep.c` 照錄, sunk;
  - `.ep` 論文聲稱, outlined.
- **Components:**
  - `.verdicts` for the hero cards;
  - `.panel` and `.two`/`.three` grids;
  - `.slider`, `.seg` and `.readout` for controls;
  - `.receipt` tables;
  - `.formula` blocks;
  - `.brains` for internals;
  - `.steps` only for a real sequence;
  - `.checks` for open questions;
  - `.glossary`.

## Gotchas

- **SVG colour:** set `fill` and `stroke` through `style`. The template's `el()` does this, because
  a `var()` in a presentation attribute does not resolve reliably. This rule wins over
  `artifact-diagramming`'s `currentColor` advice.
- **SVG width:** an SVG fills its column, so its text scales with the ratio of column to `viewBox`
  width. Give a diagram a `viewBox` about as wide as the column it sits in, or cap it with
  `max-width`, and check that its labels stay legible on the phone tiles.
- **Grid items:** they default to `min-width: auto` and grow to fit a wide child, which makes the
  whole page scroll sideways on a phone. The template sets `min-width: 0` on lesson, `.two`,
  `.three` and `.panel` children; a panel given an inline `display: grid` needs it as much as a
  grid class does.
- **Formula blocks:** they keep their line breaks. Split long formulas into lines by hand.
- **Long unbreakable labels:** source tags and paths take `overflow-wrap: anywhere`.
- **Wide charts on a phone:** inside `.scroll-x` they scroll sideways, and the phone tiles show them
  cut at the edge. `check_page.py` lists these boxes. Make sure each one is meant to scroll and its
  first screen still makes sense.
- **The data script's id:** keep it unique. The template uses `page-data`, so a lesson can be
  `#data`.
- **Rounding:** round to significant digits, not decimals, because decimals turn small values into
  0. `build_page.py` keeps five significant digits and rejects NaN.
- **Timestamps:** convert to the market's own zone and say which zone the page uses.
- **Font glyphs:** a glyph missing from the mono font falls back unevenly. Swap the character, for
  example ‖ for ||.

## Publishing

- Publish privately with an `icon`.
- Keep the `title` and the name as they are on every republish.
- Afterwards, state what was and was not looked at: which widths, which themes, and whether the
  last fix was re-screenshotted.
