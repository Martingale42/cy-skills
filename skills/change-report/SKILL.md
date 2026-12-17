---
name: change-report
description: 把已完成的改動寫成繁中白話的成果報告，做成 explainer 系列的 lesson-book 頁（Artifact，亮暗同一檔）。Use after landing merges a branch or opens its PR, when nt-contributing stage E hands over its report outline, or whenever the user asks for an HTML report of completed work（「產報告」「做個 html report」「開發報告」）, PR or not.
---

# Change Report

A change report tells the owner what a finished batch of work changed and why, in plain
Traditional Chinese, and they may pass it on. The work can be one or more PRs, a cycle, or a batch
of operations.

The page belongs to explainer's series. Explainer owns the template, the scripts and the design
system under `../explainer/`; this skill copies from them and decides what the report
says. A fix to those files is explainer's work, not part of a report.

## The three labels

Every number, and every claim about how the code now behaves, carries one of explainer's labels,
written in Chinese:

- **已驗證**: run in this session, and the output matched, or read in this session from the
  commit or file itself: tests, a command, a file count, what a file says.
- **照錄**: copied from a source this session did not rerun, such as CI, a subagent's report, a PR
  page or an earlier session's log. The page names the source.
- **推論**: my reading. Its `check` names the ledger rows it rests on.

The template's fourth label, 論文聲稱, has no use here. A number with no source stays off the page.

## Step 1. Keep a work directory

For each shell, set `SKILLS_DIR` to the absolute parent of the folder containing this
`SKILL.md`. Reuse an existing report directory on updates. For a new report use
`${XDG_DATA_HOME:-$HOME/.local/share}/cy-skills/handoff/<slug>/`, naming the repo and topic:

- `claims.csv` is the ledger;
- `src/` holds helper scripts and test files;
- `page/` holds the template copy, `data.json`, the built fragment and the screenshots;
- `README.md` lists the commands of Step 4 in order and, once it exists, the Artifact URL.

Every command in this skill runs from the work directory, and `<slug>` is its name. An update from
another session must pass the URL, or it creates a new Artifact.

## Step 2. Gather the facts into the ledger

`claims.csv` has explainer's columns: `claim, value, source, label, check`. A number the page
binds gets a row whose `claim` is a dotted ASCII key (`tests.after`, `prs.1.files`) and whose
`value` is that one number; `export_data.py` turns exactly those rows into `data.json`. Every other
fact, such as a sha, a date or a sentence, gets a row with a plain-language `claim`. Collect:

- the commits or PRs, one sentence each;
- what review found: each finding, its severity, and what was done about it, or that no review was
  recorded;
- the test numbers: rerun them now, or copy CI's and label them 照錄;
- what operations actually did: files moved, space freed, what was cleaned;
- what is left, each item with its ticket number;
- the timeline: when the work was planned, committed and merged.

Done when every number and date the page will show has a row, and every 已驗證 row's `check` names
the command this session ran or the file it read.

## Step 3. Outline the page

Read `../explainer/references/lesson-book.md` now, for its sections Anatomy,
Interactive pieces, Design system, Gotchas and Publishing. Its Lesson order is for research
material, and the chapters below replace it.

The hero follows Anatomy. Its change-report parts:

- the eyebrow: the repo, the branch or PRs, the date range, and which numbers were 重跑 and which
  照錄;
- verdict cards: two or three outcomes, each a sentence plus the number that carries it;
- the method box: what this session reran, what it copied and from where, and the legend with the
  three labels as defined above.

The default chapters, cut to what the work has:

1. **為什麼要做**: the problem in plain words, as the pain a user or operator felt.
2. **核心設計**: the one or two decisions that shaped the change, with an architecture diagram.
3. **機制**: how data or control flows now: a lifecycle, a state machine, before and after.
4. **改了什麼**: each fix as 現象 → 根因 → 修法, each new capability as 能做什麼 → 怎麼做到; the
   important ones drawn.
5. **成績單**: the timeline in `.steps`, the numbers in `.readout`, and a `.receipt` table of PRs,
   or of commits when there is no PR, with what review found. With no review recorded, one
   sentence says so in place of the column.
6. **還沒做的事**: a list, one item each, with its ticket or 沒有票號, and why it waits.

Each chapter's eyebrow reads 第 N 章 · 章名, and its `h2` is the chapter's conclusion as a sentence
(「過期改由寫入端負責，讀取端不再猜」), never the chapter's name. The first sentence under it carries
the evidence for that conclusion, a number or the fact that settles it, rather than restating it;
this replaces lesson-book's first-sentence rule.

A diagram shows the mechanism: where data goes, which edge the change moved, how a state turns.
Every arrow carries its meaning (「publish 上傳」「3 天到期」). A before-and-after diagram makes the
changed edge findable, and where the comparison is the point, a `.seg` toggle switches the one
figure between the two states. A chart appears only for a real series, such as test counts per
round, and is drawn from `data.json`.

### PR 貢獻模式

`nt-contributing` stage E hands over its `templates/report-outline.md`, already filled. Its five
sections are the chapters, in order; the hero, the glossary and the `h2` rule stay. Copy its
numbers into the ledger instead of gathering anew, with the outline section and the subagent it
came from as the `source`. A number from a subagent's report is 照錄 unless this session reran it.

The outline's language rules win over everything here. Numbers go only in `.receipt` tables and
`.readout`, so verdict cards carry the sentence alone. Quote code HTML-escaped by you in
`<pre class="formula"><code>`, a before-and-after pair side by side in `.two`, and follow every
block with its plain explanation. A long block goes in a file under `page/`, already escaped, and
into the page through `build_page.py --include NAME=FILE`, which fills a `__NAME__` placeholder.

When the page is published, its link goes into stage E's approval package, and the run returns to
`nt-contributing`.

### Language

- Traditional Chinese in plain words: the conclusion first, and a term explained in one sentence
  where it first appears.
- Taiwanese computing terms (執行緒、記憶體、佇列、快取). A term with no established translation stays
  in English (feather、parquet、manifest、publish gate).
- No coined abbreviations. A longer sentence beats a stack of nouns.

## Step 4. Build the page

1. Run Artifact `quickstart` with `intent: "other"`; a harness with no Artifact tool skips it. Load
   `artifact-diagramming` for diagrams and `dataviz` for charts if available.
2. Copy `../explainer/templates/lesson-book.html` to `page/template.html` and write
   the chapters into it. Replace every placeholder: `<title>`, the hero, the table of contents,
   every legend line, and the footer. Remove the demo lesson and the demo code at the end of the
   script; keep the helpers and `bind()`.
3. Bind every number in prose, captions and verdict cards to its key with `data-b`
   (`data-b="tests.after:0"` for an integer). A number that cannot be bound, such as a date, a sha,
   an SVG label or quoted code, matches a ledger row.
4. Export, build, convert the punctuation, and check:

   ```bash
   uv run --no-project python "$SKILLS_DIR/change-report/scripts/export_data.py" claims.csv page/data.json
   uv run --no-project python "$SKILLS_DIR/explainer/scripts/build_page.py" --data page/data.json --template page/template.html --out page/<slug>.html
   uv run --no-project python "$SKILLS_DIR/change-report/scripts/fullwidth_punct.py" page/<slug>.html
   uv run --no-project --with playwright python "$SKILLS_DIR/explainer/scripts/check_page.py" page/<slug>.html --out page/shots
   ```

   `fullwidth_punct.py` converts `, : ; ? !` and paired parentheses next to CJK to full width, and
   leaves `<style>`, `<script>`, `<pre>` and `<code>` byte for byte. It exits non-zero on what it
   could not convert: a count in scripts is fixed where the string is written, the template's
   JavaScript or `data.json`'s source, and a count in prose in the template.
5. Look at the desktop and phone tiles in both themes yourself. The tiles show each `.seg` figure
   in its default state only: switch it in a short Playwright script in `src/` and look at the
   other state too.

Done when:

- every command above exits 0;
- you have looked at every tile and every `.seg` state;
- every number on the page is bound to the data or matches a ledger row.

## Step 5. Publish

Publish the fragment privately as one Artifact with an `icon`. The title is a short name, kept the
same on every republish. Record the URL in the README, hand the link to the user, and remind them
it stays private until they share it.

A harness with no Artifact tool builds the offline copy with explainer's Step 7 commands, writes it
to `docs/reports/<slug>.html` under the reported project's checkout, given as an absolute path since
the commands run from the work directory, and tells the user where it is. An offline copy the
user asks for alongside the Artifact follows explainer's Step 7 as written.

## Step 6. Close

Tell the user:

- the ledger's count per label;
- which tiles you looked at, and whether the last fix was re-screenshotted;
- what was not checked, such as numbers copied without a rerun.
