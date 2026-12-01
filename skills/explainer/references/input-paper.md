# Input: a paper

A paper is mostly 論文聲稱 until something here checks it. The work is to turn as much of it as
possible into 已驗證, and to name exactly what is left.

## Read

- `pdftotext -layout` gives the text. Read the PDF pages themselves for every equation, figure and
  table the extraction garbles.
- Break the paper into a claims ledger: abstract and introduction claims against what the tables
  actually show. An abstract that says "all five metrics" over a table showing four is a finding.
- Note what is unspecified:
  - code;
  - data access;
  - feature or channel lists;
  - hyperparameters per baseline.

## Check, in this order

1. **Theorems numerically.**
   - Simulate a case where the theorem's assumptions hold, and show the identity closes, for
     example as a ratio near 1.
   - Then show what the theorem does not promise, typically the learned estimate rather than the
     optimal one.
2. **A fully specified synthetic experiment: rebuild it exactly.**
   - Use the paper's own data-generating process, sizes and training budget.
   - Compare number by number in a table of mine against the paper's.
   - Where the paper leaves a choice open, run each reasonable variant, and say the conclusion
     depends on it if it does.
3. **A real-data analogue.**
   - Test the paper's idea on data the owner has. It is an analogue: say what it tests and what
     it cannot.
   - Respect the holdout in code. The config carries the last date, and the loader raises on any
     file past it.
4. **What stays 論文聲稱.** Results on proprietary data or without code. Recompute what the
   printed tables allow:
   - relative against absolute gains;
   - seed-level t statistics;
   - Sharpe confidence intervals;
   - cost drag from turnover.

## GPU

When the owner chose GPU:

- training refuses to start on CPU;
- log `jax.devices()` or its equivalent at start;
- pick the freer card, and require a minimum free memory;
- stop and ask when a run would pass the compute budget from step 1.

## The page

The caveats lesson is 「讀這篇時要自己補上的問題」, a `.checks` list. It covers:

- code and data availability;
- unspecified settings the result depends on;
- the theorem's scope;
- costs and turnover;
- baseline fairness, such as default hyperparameters or a weaker readout for rivals;
- variance across seeds.
