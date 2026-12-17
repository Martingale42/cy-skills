---
name: explainer
description: 把研究素材做成 explainer：先實跑或驗算，再講成繁中白話、結論先行的分析，加互動課本頁（Artifact）與離線 HTML。Use when the user uploads or pastes a paper (PDF、圖片、文字) and wants it read, explained, reproduced or judged — even without saying 論文 — or wants a code repo, executed notebooks, a trained model or a strategy backtest analysed and explained（「幫我讀這篇」「實際跑跑看」「做成網頁給朋友看」）, or wants a published page saved offline. Not for reporting your own finished changes (change-report).
---

# Explainer

An explainer turns someone else's research into four deliverables:

1. a chat analysis;
2. a lesson-book page, published privately when Artifacts are available;
3. an offline single-file copy of that page that opens with no network;
4. a report of what was checked and what was not.

The reader is whoever the owner shares it with: smart, outside the field unless the owner says
colleagues, and owed the truth about what was actually run.

## The four labels

Every claim, in chat and on the page, carries exactly one of these words. Use these words, in
Chinese, every time.

- **已驗證**: I recomputed or reran it here and it matched.
- **推論**: my reading, or a figure I derived, such as a t statistic from a paper's printed table.
  It names the numbers it rests on.
- **照錄**: copied from the material's own output or docs. The data behind it is not available to
  recompute.
- **論文聲稱**: the paper says so, and nothing here can check it.

A real-data run that tests a paper's idea on other data is an **analogue**: its numbers are
已驗證, and the page names it 類比, not 重現.

## Depth

A question about one formula, figure, cell or table gets a chat answer:

- the verdict comes first;
- every symbol gets a definition;
- the labels apply;
- check it numerically when that is cheap, with the input reference's checks;
- offer the page in one line.

Steps 1, 2 and 4's ledger are for whole readings.

Reading the material as a whole means all four deliverables, unless the owner chose fewer in step 1.

## Step 1. Name the input and settle what can run

Name the input type and read its reference before anything else. A paper that ships code is
both types.

| Input | Reference |
|---|---|
| Code repository | [references/input-code-repo.md](references/input-code-repo.md) |
| Executed notebooks or result files whose code is missing | [references/input-outputs-only.md](references/input-outputs-only.md) |
| Paper | [references/input-paper.md](references/input-paper.md) |
| Trained model, model development | [references/input-model.md](references/input-model.md) |
| Strategy design, backtests | [references/input-strategy.md](references/input-strategy.md) |

Explore read-only until the decisions below can be asked with real facts: what exists on this
host, what is missing, what the data covers. Ask the open decisions in one message or
question form. Each decision has a recommended default. Record any decision the owner already
stated, and leave it out of the question.

- **What can run:** full rerun, outputs only, or a synthetic world plus an analogue.
- **Compute:** GPU or CPU, and the budget past which you stop and ask.
- **Holdout:** a date or split the work must never read. A project that already keeps a holdout
  states its boundary, and that boundary stands. When the material itself reports results past
  the boundary, ask before using them.
- **Deliverables:** all four by default.

Done when every decision has an answer or a stated default.

## Step 2. Keep a stable work directory

For each shell, set `SKILLS_DIR` to the absolute parent of the folder containing this
`SKILL.md`. Reuse an existing report directory on updates. New reports need durable
inputs outside the checkout; use `${XDG_DATA_HOME:-$HOME/.local/share}/cy-skills/handoff/<slug>/`:

- `input/` holds copies of the PDF, notebooks or result files;
- `src/` and `config/` hold scripts and TOML;
- `results/` holds Parquet and CSV;
- `page/` holds the template, exported data and the built fragment.

Its `README.md` lists every command that regenerates the results, the page and the offline file,
plus the Artifact URL once it exists. An update from another session must pass that URL, or it
creates a new Artifact.

Done when the README's commands, run in order, would rebuild everything.

## Step 3. Read end to end

Read the material through before claiming anything, in the order the input reference gives.

Done when you can point every headline claim of the material at the place that produces it:
`file:line`, notebook cell, or page and equation.

## Step 4. Run or verify, and keep the ledger

Run the ladder in the input reference.

Keep a claims ledger, `results/claims.csv`, with columns `claim, value, source, label, check`.
Every number that will appear in chat or on the page gets a row. The ledger is what the page
binds to and what the report counts.

Done when every headline claim of the material has a ledger row, and no row labelled 已驗證 lacks
a `check`.

## Step 5. Chat analysis

Write the analysis in the owner's explanation style:

- the verdict comes first;
- then the causal chain, with real numbers from the ledger;
- every claim carries its label;
- one sentence closes it.

Name the page and the offline file that follow.

## Step 6. The lesson-book page

1. If available, run Artifact `quickstart` with `intent: "other"`.
2. Use `dataviz` and `artifact-diagramming` if available; otherwise use the bundled template.
3. Read [references/lesson-book.md](references/lesson-book.md), which covers lesson order, the
   design system, checks and gotchas.
4. Start from `templates/lesson-book.html`.
5. Export the page's data from the ledger and the results as JSON.
6. Build the fragment:

   ```bash
   uv run --no-project python "$SKILLS_DIR/explainer/scripts/build_page.py" --data page/data.json --template page/template.html --out page/<slug>.html
   ```

7. Check it before publishing:

   ```bash
   uv run --no-project --with playwright python "$SKILLS_DIR/explainer/scripts/check_page.py" page/<slug>.html --out page/shots
   ```

   Then look at the tiles yourself.
8. With Artifacts, publish privately, record the URL in the README and reuse it on updates.
   Otherwise deliver the checked offline file from Step 7 by path; do not upload it elsewhere.

Done when:

- `check_page.py` passes;
- you have looked at the desktop and phone tiles in both themes;
- every number in a caption or verdict card is bound to the data or matches a ledger row.

## Step 7. Offline copy

A request for only the offline copy of an existing page starts here. Build from the fragment in the
page's work directory. If the published Artifact may be newer, read it with Artifact `read` first.

1. Build it:

   ```bash
   uv run --no-project python "$SKILLS_DIR/explainer/scripts/build_offline.py" page/<slug>.html <slug>-offline.html
   uv run --no-project --with playwright python "$SKILLS_DIR/explainer/scripts/check_page.py" <slug>-offline.html --out page/shots-offline --offline
   ```

   `build_offline.py` downloads the four OFL fonts into `~/.cache/explainer-fonts/` on first use
   and checks their SHA-256. It subsets the fonts to the page's characters and embeds them. It
   refuses to write a file that still loads anything over the network.
2. Check the result with the second command. `--offline` blocks the network, checks that the fonts
   loaded, and clicks every control to catch glyphs the subset lacks. Rebuild with
   `--extra-chars` for any it lists.
3. Send the file with SendUserFile and leave it untracked.
4. Tell the owner two things:
   - the fonts are SIL OFL, so they may travel with the file;
   - some chat apps' in-app viewers do not run JavaScript, so a friend should open the file in a
     browser.

Done when the offline check passes and the file is sent.

## Step 8. Report

Close with what is true:

- the ledger's count per label;
- the commands that were rerun and how they compared;
- what was not checked, such as browsers other than Chromium, widths not looked at after the last
  fix, and numbers copied without recomputation;
- the open questions.

### When a sub-session did the run

Before relaying its report, verify these yourself:

- the deliverables exist;
- its log shows the GPU it claims, for example `jax.devices()`;
- the maximum timestamp in its data caches is inside the holdout boundary;
- the offline file has no external URLs.

Say which of its numbers you did not recompute.

## Follow-ups

A question after delivery gets a chat answer, verdict first. If the answer belongs on the page,
offer it as the next numbered lesson. Then republish to the same URL and rebuild the offline copy.
