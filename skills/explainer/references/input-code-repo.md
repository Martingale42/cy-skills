# Input: a code repository

The claim to test is "the delivered results come from this code". Rerunning the code settles it
better than reading it.

## Read

Read in this order, and note where the code departs from the design:

1. README;
2. specs and design docs;
3. results docs;
4. the core modules those docs name.

A departure from the design is a finding, not a footnote.

## Run, cheapest first

1. **Environment.** Install with the project's own tool (`uv sync`, the lock file).
   - Check `nvidia-smi` before any GPU job. Other services may share the card, so keep to one GPU
     process at a time.
   - Point the project's results and cache directories at the work directory through its own
     environment variables, so upstream `results/` stays untouched.
2. **Default tests.** Record the pass count and the wall time.
3. **Smoke run.** It may come out INVALID by design, for example with no GPU or a toy training
   budget. Explain every failing row before moving on.
4. **Real run from an empty cache.** Run it at the delivered profile and on the owner's chosen
   device. If the commit behind the delivered results is gone, rerun at HEAD only after the
   project's own hash or neutrality check shows the code is the same, and say so.
5. **Compare against the delivered results** with the project's own compare tool, then `cmp` the
   tables that should be identical.
   - Report it as "bit-identical", or as "N diffs, of which M numeric".
   - Explain every numeric diff, or label the affected claims 照錄.
6. **Minimal reproduction of the core formula.** Compute the expected values by hand first, then
   run the code on the same inputs, including one edge case such as a cap or a boundary.

## Export for the page

- Export traces of real runs for a replay lesson.
- Query the real checkpoint over a grid, for example a value map, and export the result.
- Export the judging tables.
- Record the commit, run id and profile beside the data.

Read [input-model.md](input-model.md) when the repo trains a model, and
[input-strategy.md](input-strategy.md) when it compares strategies or controllers.
