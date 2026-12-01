---
name: spike
description: Settle a question whose answer is a number by running it in scratch, so the spec decides on the number rather than a guess. Use when interviewing meets one on its frontier, or the user asks one while a spec is in play — does this method reproduce, does a library version change the output, how long does the full run take.
---

# Spike

A spike is a scratch run that turns a question into a number. `interviewing`
opens one when a question on its frontier has a numeric answer; the number and
its run id return into the spec's decided trade-offs, where the reviewer reads
them.

## Steps

1. **Write the question and its reading before the code.** One paragraph at
   the top of the script: the inputs (data slice, versions, seed, commit), the
   quantity measured, and which result decides which way ("max abs diff within
   one ulp: polars takes this path; larger: pandas stays"). The reading is
   written before the number exists so the number decides, not the mood after
   seeing it. Done when someone who has not seen the run could say what number
   would settle the question.

2. **Run in scratch under a run id.** A run id names one directory outside the
   source and test trees (the session scratchpad, or the project's results area
   if it has one), such as `<date>-<slug>` or the commit plus a slug. The
   script, the pins it ran under (library versions, data slice, seed; the
   machine and what else it was running, for a timing question) and the output
   saved as a small table live there together. Nothing imports or collects what
   sits outside the tree, so a spike cannot become production by drift. Done
   when rerunning the script from that directory reproduces the saved number.

3. **Return the answer to the spec.** Two or three lines under decided
   trade-offs in the spec (`interviewing`'s spec template): the question, the
   number, the reading it met, the run id and the pins. Done when a reviewer
   reading the spec knows which way it decided and where to rerun it. With no
   spec yet, the same lines go to the conversation for `interviewing` to carry
   in; the run directory stays so the number can be found again.

4. **Leave the code in scratch, or rewrite it on the way in.** The number is
   the deliverable; by default the script stays in the run directory. It enters
   the tree only when the production change needs the same computation, and
   then as production code: names, docstrings and types to the repository's
   standard, with a test asserting the production function reproduces the
   saved number from step 2 (`pragmatic-testing` covers the test). Spike code
   that sits in the tree by inertia carries notebook names and missing
   docstrings into production, and a port done as-is skips the rename rule.
   Done when the tree is untouched by the spike, or the port has its parity
   test green.

## Not a spike

- "What should this look like" has no number in its answer: it is
  `browser-iteration`'s when there is a rendered surface to drive, and
  otherwise a question for the owner, not a build.
- "Does this state model feel right" is a judgment the interview works through
  with the owner; it becomes a spike once phrased as a number, such as how many
  of the recorded cases the model handles.
