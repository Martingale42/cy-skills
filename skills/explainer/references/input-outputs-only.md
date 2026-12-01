# Input: executed notebooks or result files whose code is missing

Nothing can be rerun, so the work is to prove that the printed numbers agree with one another,
and to say plainly that this is all it proves.

## Check the premise first

"The code is missing" is often wrong. Search before accepting it:

- `git branch -a`;
- `git log --all -- <path>`;
- every ref;
- sibling checkouts;
- the import paths printed in the cells.

If the code turns up, stop and ask the owner whether to switch to a rerun with
[input-code-repo.md](input-code-repo.md).

## Read

Read each notebook as JSON, not as rendered HTML:

- markdown cells;
- code cells;
- `text/plain` and `text/html` outputs;
- error outputs.

Decode every PNG and look at it. Decode Plotly figures' binary arrays (base64 + struct) to
recover data that tables truncated.

## Extract

Parse every table into `results/tables.json`:

- polars and pandas HTML tables give a header row, a dtype row and the body;
- key each table by `(notebook, cell index from 1 counting markdown cells, k-th html output)`;
- give each table a readable name;
- fail on any unnamed or missing table;
- convert NaN to null.

## Check internally

Write `results/checks.csv` with columns `claim, reported, recomputed, tolerance, pass`. The checks
that pay off:

- **Identities:** a printed statistic against its definition from other printed numbers, such as
  VR(2) = 1 + acf₁ for every series.
- **Aggregates from rows:** medians and rankings recomputed from the per-row tables.
- **Models re-evaluated from fitted parameters:** variance shares, implied curves and implied
  slopes against what was printed.
- **Calendar and counts:** session minutes, regimes that sum to the total, events that add up.
- **Across notebooks:** one notebook's fitted components imply another's measured curve.
- **Narrators against outputs:** markdown, commit messages and config comments often describe an
  earlier run. A stale note is a finding.

## Label

- **已驗證:** a printed number that other printed numbers reproduce.
- **照錄:** a printed conclusion whose inputs were not printed.
- **The method box:** the page's hero says up front that nothing was rerun, and why.
- **Figures:** each one carries `照錄 · 出處：<notebook> 第 N 格`.
- **Host-specific values** such as absolute result paths and user names come out of the data before
  it is embedded.
