# Study 02 (idea stage): how harness size and model size combine

**Status:** ideas only. Nothing here has been run, planned as an iteration or approved. Study 01 (prediction from behavioral fingerprints) comes first; this file collects ideas for the next paper so they are not lost.

## The question in one sentence

Does a bigger harness help a bigger model more, or does it mostly help a small model?

## Why it is a good question

- **Simple and open.** Many people believe scaffolding matters less as models get stronger ("the bitter lesson"). Others build ever larger harnesses for strong models. Few have measured the trade-off cleanly.
- **The answer is a curve, not a yes/no.** It gives a result whatever the outcome.
- **Cheap.** Small open models of several sizes run on one laptop; the harness panel, runner and Spider tasks from study 01 can be reused.

## Two competing hypotheses (both plausible)

| | Hypothesis | Mechanism |
|---|---|---|
| **A** | A bigger harness is used better by a bigger model | More memory, instructions and feedback mean more text to keep track of; a small model gets lost in it, a large one exploits it |
| **B** | The harness compensates for a weak model | A small model needs support (memory, reminders, error messages); a large model manages without |
| A/B crossover | A large harness hurts small models and helps large ones | A "phase boundary" at some model size |

## Minimal design

- **Harness size** `h`: the number of factors switched on in the existing panel (memory, instructions, feedback): 0 (H000) to 3 (H111). Alternative: tokens of scaffolding text the harness adds.
- **Model size** `N`: one family first, several sizes (e.g. Qwen3 0.6B, 1.7B, 4B, 8B). Later: other families (Llama, Gemma, Phi, ...) as a test of universality.
- **The same harness YAML files for every model;** only the model config changes. Model-side settings (e.g. thinking mode off) are standardized.
- **One model, physicist style:**

$$\text{logit}(p) = a + \beta \log N + \gamma h + \delta \, h \log N$$

  The whole question is the sign of the interaction $\delta$: $> 0$ supports A, $< 0$ supports B, $\approx 0$ means the harness only shifts the level.

- **Difficulty as a third axis.** Spider's official hardness levels (easy / medium / hard / extra, computed from the gold SQL) are an outside difficulty scale. A sharper version of A: a large harness helps a large model only on hard questions.

## Analogy: urban scaling

In city scaling ($Y = Y_0 N^\beta$, Bettencourt et al. 2007), the scaling law gives the coarse structure and a city's deviation from it (its scale-adjusted residual) is its persistent "character". Here, model size plays the role of city size and the harness effect is the residual. Two questions carry over directly:
- Does the harness change only the level ($Y_0$) or the exponent ($\beta$)?
- Is the effect universal across model families, as scaling exponents were across countries?

## Known pitfalls (plan for them from the start)

- **Floor and ceiling effects create fake interactions.** A model that solves almost nothing (or almost everything) cannot be helped. Analyze on the logit scale and use tasks where every model is between about 10 % and 90 % (difficulty levels help).
- **Short range.** Four sizes span little more than one order of magnitude; an exponent from that is weak. Say so.
- **Family and size are confounded** across families (training data, chat template, tool-use ability). Keep within-family and between-family analyses apart.
- **Format failures.** Small models from other families may fail the action format rather than the task. A short pilot per model is needed.
- **What is "size"?** Parameters are a crude measure; a capability scale (success on a fixed task set) may be fairer across families.
- **Task dependence.** In study 01 memory mattered a lot on our own templates and little on Spider (Qwen3 4B), so harness effects depend on the task; this is a further interaction to report, not to hide.
- **Measurement reliability first.** Use the reliability gate from study 01 (iteration 07) before reading any effect.

## Cost (rough)

One model × 8 harnesses × 400 Spider questions took 18.5 h for Qwen3 4B on a 16 GB M1 (iteration 07). Smaller models are faster, 8B slower. Ways to cut: fewer harnesses (e.g. 4), fewer questions (if the gate allows), one family first. Electricity is negligible (well under 1 kWh per run).

## Reusable from study 01

Harness panel and interpreter, `run_spider.py`, the frozen Spider selection, the reliability gate, the iteration process, and the Qwen3 4B results from iteration 07 as the first point on the size axis.
