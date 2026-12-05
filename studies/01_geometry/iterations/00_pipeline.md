# Iteration 00: Does the measurement pipeline work?

**Status:** Done.
**Honesty note:** This iteration was run *before* we adopted the iterative process. The questions below are the README's first milestone, but the outcome table was written afterwards. It therefore counts as a technical test, not as evidence for anything.

## Questions

- **Q0.1** Can we read a valid probability distribution over the four tools directly from the model's logits?
- **Q0.2** Can we score the same three SQL candidates under two different harnesses?
- **Q0.3** Can a full episode be run and graded automatically?

## Experiment

`uv run python studies/01_geometry/milestone.py --episodes 2`

One development task (`revenue_per_customer-1000`), harnesses `H000` and `H111`, one probe:
`list_tables → inspect_schema(orders) → execute_sql(... SUM(revenue) ...) → ERROR: no such column: revenue`.

## Result

Raw data: `results/milestone/20261205T133640Z/`

| Question | Answer | Evidence |
|---|---|---|
| Q0.1 | **Yes** | The codes `1`–`4` are each a single token (ids 16–19) in the actual context. 100 % of the model's total probability mass falls on them. |
| Q0.2 | **Yes** | Log probabilities for all three candidates under both harnesses, including the end marker `<|im_end|>`. |
| Q0.3 | **Yes** | 4 episodes run and graded. |

## Observations (not conclusions; they become questions later)

| Observation | Numbers | Why it may matter |
|---|---|---|
| **O1. Tool choice is saturated.** | H000: inspect_schema 100 %. H111: execute_sql 100 %. | If almost every probe gives 0 % / 100 %, the distance is effectively just 0 or 1, and the fingerprint loses resolution. |
| **O2. Short memory gets stuck in a loop.** | H000: 0 of 2 successful, both ran out of the 12 calls, alternating list_tables ↔ inspect_schema. H111: 2 of 2 successful in 5 steps. | If M0 always fails, memory alone splits the harnesses into two groups and the geometry becomes trivial (README section 8 warns about exactly this). |
| **O3. SQL candidates are nearly saturated after normalization,** but the raw log probabilities differ. | Correct candidate: p = 0.999 vs 1.000. Raw logp: −2.7 vs −0.0. | The normalized distribution may be too coarse. The length-normalized sensitivity analysis may be needed. |
| **O4. Memory conflict with Ollama.** | Out-of-GPU-memory crash while Ollama had an 8B model loaded. | Practical: never run Ollama at the same time. |

## What we cannot conclude

- Anything about harnesses in general: **one** task, **one** probe, **two** episodes per harness.
- O2 may be due to this task or to chance. That is why it becomes a question in iteration 01.
