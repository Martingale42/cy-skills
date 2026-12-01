# Input: a trained model, or model development

The question is what the model actually learned. Answer it from the real checkpoint, never from
its docstring.

## Locate

Find the real checkpoint or fitted parameters, the data they were trained on, and the training
log.

If any of them is missing on this host, ask the owner where it is before analysing a stand-in.
A retrained copy is a different model, and the page says so.

## Query the real thing

- **Parameters that carry meaning:**
  - transition matrices and expected durations;
  - emission means and covariances;
  - the parameter count per module.
- **Behaviour over a grid:**
  - value maps;
  - gradients and the policy they imply;
  - decision boundaries.
- **A closed form, where the model has one:** compare it with the model's output over the whole
  grid, and print the measured gap rather than a rounded promise.
- **Training curves and ablations from the logs:** say what each ablation removes. A peak or a
  dip gets an explanation only if the data supports one, and is otherwise labelled 推論.
- **Stability across retrains or seeds:**
  - match states or units across versions before comparing them;
  - report how often the labels swap.

## In-browser reimplementations

A playground that reimplements the model in JavaScript is a demo, and the page labels it 示範.

Validate it before publishing:

- put the JS in one module shared by the page and a node test;
- feed both the real implementation and the JS the same inputs;
- compare first-step statistics.

A gap usually means a term the JS left out, such as a smoothing penalty. Find it before publishing.

## The page

The internals lesson shows each model as **input → thinking → output**, side by side in the
template's `.brains` grid.

- Every term gets a one-line plain definition.
- Every formula gets its intuition in one sentence.
- When the owner asks for more depth, an advanced model-structure lesson follows, with a slider
  over a real parameter.
