# Input: strategy design, backtests, controller comparisons

"A beats B" holds only when both faced the same world. The work is to make the comparison fair,
then to say how sure it is.

## Make it comparable

- Same data, same period, same costs, same starting capital, and one metric definition.
  - Use the project's metric module.
  - A missing definition is a question for the owner, not a new formula.
- When one side has no backtest on the shared data, say so and stop at what can be compared.
  Comparing two strategies on different markets needs each one's benchmark, such as buy-and-hold.
- Paired comparisons beat side-by-side averages. Run the same episodes, days or random numbers
  through both, and difference them per pair.

## Say how sure

- **Bootstrap intervals** on the paired differences. State the number of draws and the seed. An
  in-browser bootstrap uses different draws, so the page gives both intervals.
- **Agreement across training seeds or sub-periods.**
  - The judging rule is fixed before looking at the results, for example: the interval excludes 0
    and every seed agrees in sign.
  - "Not separated" is a valid verdict.
- **Decomposition, so the verdict has a cause.** Split the result into its parts, such as PnL
  minus terminal penalty, and make the numbers close.
- **Costs, turnover, capacity and latency caveats.** These say whether the result could be traded.

## The page

1. **Judging-flow diagram.** Show the rule as a decision tree: score → aggregate → paired
   difference → interval → seed check → verdict.
2. **Scoreboard.** A scenario × mode grid where every cell shows its verdict and interval.
3. **Replay.** Real episodes, step by step, both sides on the same dice.
4. **Caveats.** What the comparison cannot say.
