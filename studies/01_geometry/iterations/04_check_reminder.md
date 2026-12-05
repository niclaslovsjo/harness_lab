# Iteration 04: Can a reminder to check the result catch silent mistakes?

**Status:** Approved 2026-12-05 under a mandate delegated by the project owner. Drafted while iteration 03 was running; completed after its result and committed before this run.

This is the last calibration iteration ([protocol decision P4](../protocol.md)). After it, the protocol is frozen.

---

## Part 1. Concepts

### Loud and silent mistakes

A **loud mistake** is an action that produces an error, e.g. a query that names a column that does not exist:

```text
execute_sql(SELECT customer_id, SUM(quantity * unit_price) FROM order_items GROUP BY customer_id)
ERROR: no such column: customer_id
```

The agent sees the error and can correct itself. A **silent mistake** is an action that runs without an error but computes the wrong thing:

```text
execute_sql(SELECT customers.id, SUM(order_items.quantity * order_items.unit_price)
            FROM customers JOIN order_items ON customers.id = order_items.id GROUP BY customers.id)
-> a table of plausible numbers
```

Here customer number 3 is matched with *order item* number 3, which is meaningless, but the database cannot know that. The agent submits the table and fails.

### The error-feedback factor so far

Factor F decided how *errors* are shown: raw (`ERROR: no such column: revenue`) or structured with a category and a hint. F only acts on loud mistakes.

### A check reminder

A **check reminder** is a sentence the harness adds to the last line of every message it sends the model, right before the model chooses its next action:

```text
What is the next action? Before you submit, check that your result answers the question:
each column should mean what the question asks for, and joined columns should refer to the same thing.
```

Without the reminder, the last line is just `What is the next action?`. Nothing else changes: the model, the database, the tools and the steps are the same.

### Why a reminder in the prompt, and not a separate check step

An obvious alternative is a **check step**: when the agent submits, the harness does not submit yet but replies "check your result; submit again to confirm". We considered it and rejected it for this study, for a reason that matters for the whole research question.

The behavioral fingerprint measures the model's choice **given what it reads** at a frozen point of an episode (a probe). A check step does not change what the model reads at any given point. It changes what *happens* after the model submits (the control flow of the loop). Two harnesses that differ only in a check step therefore show the model identical text at every probe and get fingerprint distance 0 **by construction**, while their outcomes may differ. Including such a factor would test whether a fingerprint can see something it is blind to by definition.

That is a real limitation of policy fingerprints, and an interesting question in itself (see the observation at the end), but it is not the question of Study 01. The reminder acts through the text the model reads, so it is visible to the probes, and it costs no extra model calls (P5).

---

## Part 2. Why this iteration is needed

1. **F never changed an outcome.** In 176 episodes over 9 templates, raw and structured error feedback gave identical outcomes (iteration 02b). Pairs of harnesses that differ only in F therefore always have outcome distance 0: a quarter of the panel's structure carries no information.
2. **Every observed full-memory failure was a silent mistake.** No error feedback can act on those. A check before submission is the simplest harness feature that *could*.
3. **It might also hurt.** A reminder to double-check can make an agent abandon a correct answer, or keep checking until it runs out of its 12 calls. Whether it helps, hurts, or does nothing is not known, which is why it is a real experiment and not a fix.

Proposal: **replace** the error-feedback factor by the check reminder. F = 0: closing line `What is the next action?` (as now). F = 1: closing line with the reminder above. Error messages become raw for every harness.

---

## Part 3. The design

**Harnesses:** the complete candidate study panel, 2 × 2 × 2 = 8 harnesses, stored in `configs/harnesses_dev/04/`, named `C{M}{I}{F}`:
- M: low memory = window of 1 step with the header `Steps {first}-{last} (earlier steps are hidden):` (decided in [iteration 03](03_memory_window.md)); high memory = full history.
- I: generic / strategy instructions (unchanged).
- F: no reminder / check reminder in the closing line. Error messages raw in all eight (`feedback.mode: raw`).

Each is a copy of study harness `H{M}{I}0` (raw error messages), changing only `context.header_window` (for M = 0), `context.closing` (for F = 1), and the name. A test checks this. **No interpreter change is needed**: all three are existing YAML fields.

**How the reminder appears in probes (P5):** it is part of every rendered prompt, so every probe can see it.

**Compute (P5):** no extra model calls; the reminder adds about 30 input tokens per step.

**Tasks:** six development templates, 2 seeds each (1401, 1402), following P3 (more structures, fewer seeds):
- informative in development: `revenue_from_items`, `shipped_revenue`;
  (the reference for F = 0 with full memory is iterations 02/02b, and with low memory iteration 03, on other seeds; F = 0 is re-run here so that every comparison in Q4.1 is within this batch)
- easy in development, included to detect harm: `revenue_per_customer`, `revenue_by_name`, `top_customers`, `revenue_in_eur`.

**Total:** 8 harnesses × 6 templates × 2 seeds = **96 episodes**, roughly an hour.

---

## Part 4. The questions

**Q4.1 Does the check change outcomes?** Compare harness pairs that differ only in F (4 pairs) on each template (6): 24 *cells* of 2 episodes each.

**Q4.2 In which direction?** Does it rescue silent mistakes (helps), make the agent abandon correct answers or run out of calls (hurts), or both?

**Q4.3 Does the agent behave differently?** Do F = 1 harnesses take more steps or run more queries before submitting than their F = 0 partners? (If behavior is identical, the reminder is ignored.)

**Q4.4 Panel outcome geometry (descriptive).** With the candidate panel, how many harness pairs have a non-zero outcome distance, and do any two factors interact (a factor's effect depends on another factor)?

---

## Part 5. What the answers mean (decided before running)

### Q4.1 and Q4.2: is the check a usable factor?

A cell *differs* if the two harnesses have different success counts on that template.

| We see | It means | Then we |
|---|---|---|
| 3 or more of 24 cells differ, and no harness is broken (row 3) | F now has a lever on outcomes. | **Adopt** the reminder as factor F in the study panel. |
| 0–2 cells differ | Like the old F, the reminder does not change outcomes here. | Under P4 no further calibration: **adopt it anyway** (it targets the observed failure mode, error feedback does not) and record that F is expected to be near-dead. |
| An F = 1 harness fails all 8 episodes on the four easy templates while its F = 0 partner succeeds on at least 6 | The reminder breaks the agent (e.g. endless re-checking). | Keep the old error-feedback factor in the study panel; record why. |

### Q4.3: does the agent behave differently?

| We see, over the 24 cells | Meaning |
|---|---|
| Identical transcripts in every cell | The reminder is ignored by the model. |
| Different transcripts in some cells | The model reacts to the reminder. Report where, and whether it changed outcomes (behavior can differ without outcomes differing, as in iterations 01 and 02). |

### Q4.4: descriptive only

Reported as a table of outcome distances $d_Y$ over the six templates for all 28 pairs. **These numbers will not be used to choose anything** (they come from development templates and would otherwise invite tailoring); they show whether the candidate panel has any outcome structure at all.

---

## Part 6. What we do

1. Generate the 8 YAML files; a test checks that each differs from its source only in the intended fields.
2. Commit plan and files **before** running.
3. Run:

```bash
for t in revenue_per_customer revenue_by_name top_customers revenue_in_eur revenue_from_items shipped_revenue; do
  uv run python studies/01_geometry/run_episodes.py --name 04_check_reminder_$t \
      --harness-dir studies/01_geometry/configs/harnesses_dev/04 \
      --template $t --task-seeds 1401 1402 --reps 1
done
```

4. If the reminder is adopted, the eight study harness files `H000`–`H111` are replaced by the `C` harnesses (renamed), with a **new** golden snapshot file, in the commit that records the decision.

---

## Part 7. What we will not be able to conclude

- **Whether the check helps in general.** Six development templates, two seeds each.
- **Whether a different reminder, or a check step, would work better.** One wording is tested; it is not tuned (tuning on development data would be the kind of tailoring P1 guards against).
- **Anything about the hypothesis.** No fingerprints are measured; the panel's outcome distances here are on development templates and are not used for the test.

---

## Observation recorded while planning (a question for later, not a conclusion)

**Policy fingerprints cannot see control flow.** A harness is more than the text the model reads: it also decides what happens after each action (retries, check steps, when to stop). A fingerprint built from $p(\text{action} \mid \text{rendered history})$ is blind to such differences by construction. A later study could extend the representation with the harness's transition rules, or ask how much of real harness variation is prompt-level versus control-flow.

---

## Result

*(filled in after the run)*

## Decision

*(filled in after the run)*
