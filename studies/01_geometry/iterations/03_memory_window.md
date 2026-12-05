# Iteration 03: How much memory does the agent need?

**Status:** Approved 2026-12-05 under a mandate delegated by the project owner ("free rein for a few iterations, following the repository's rules"). Plan, harness files and tests committed before the run.

*Amended before the run* to agree with [protocol decision P4](../protocol.md) (at most two more calibration iterations): the outcome rows that led to an iteration 03b or a redesign now lead to a fixed fallback rule instead. The held-out test templates (P1, P6) were committed before this iteration, as required.

---

## Part 1. Concepts

### Memory, as used in this study

The model has no memory of its own. At every step, the harness writes a text containing the question and some of the steps taken so far, and the model reads only that text. "Memory" means **how many of the previous steps are included**.

Until now there were two levels:

- **Full memory:** every previous step is shown.
- **Latest step only:** only the most recent step is shown.

### Memory window

A **memory window of size k** shows the last k steps and hides everything earlier. "Latest step only" is a window of size 1. Full memory is a window larger than the episode.

Example. After four steps, with a window of size 2, the model sees:

```text
Steps 3-4 (earlier steps are hidden):

[3] inspect_schema(orders)
id INTEGER, customer_id INTEGER, amount INTEGER

[4] execute_sql(SELECT customer_id, SUM(revenue) FROM orders GROUP BY customer_id)
ERROR: no such column: revenue
```

Steps 1 and 2 (for example `list_tables` and `inspect_schema(customers)`) are gone.

### Dose-response

Trying several window sizes and looking at how success changes with size is a **dose-response** measurement: the "dose" is how much memory the agent gets, the "response" is how often it succeeds. It tells us where the memory effect lies: a gradual slope, or a cliff between two sizes.

---

## Part 2. Why this iteration is needed

### The memory factor is currently an on/off switch

In iteration 01, "latest step only" failed in **all 16 episodes**, while full memory succeeded in all 16. The agent kept forgetting which tables existed and looped until it ran out of calls.

A factor that always breaks the agent is useless for the study. If one harness setting always fails, *any* way of measuring distance between harnesses will detect it, a good fingerprint and a bad one alike. The study wants to know whether the fingerprint captures **finer** differences. The memory factor must therefore make the agent **worse, but not hopeless**.

### What we now have to work with

Iterations 02 and 02b produced two templates on which full-memory harnesses sometimes fail, and where the instruction factor has a **crossing effect**:

| Full memory, successes of 4 per harness | `revenue_from_items` | `shipped_revenue` |
|---|---|---|
| Generic instructions (H100, H101) | 4 | 1 (by luck of the data) |
| Strategy instructions (H110, H111) | 0 | 4 |

The memory window should be chosen on these tasks, because they are the ones the study will use. We also include `revenue_per_customer` (the easy task from iteration 01), because a memory level that fails even on the easiest task is still an on/off switch.

### Why error feedback (F) is left out here

F has not changed a single outcome in 176 episodes (iteration 02b). It will be redesigned in a later iteration. Running both F levels here would double the cost without a reason to expect a difference. All harnesses in this iteration use raw error messages (F = 0). This is a choice for this iteration only; the study design still has three factors.

---

## Part 3. The design

**Harnesses:** 8 development harnesses, window size k ∈ {1, 2, 3, 4} × instructions I ∈ {generic, strategy}, all with F = 0. They are stored separately from the study's eight harnesses, in `configs/harnesses_dev/03/`, named `W{k}-I{i}`:

| | Generic (I = 0) | Strategy (I = 1) |
|---|---|---|
| k = 1 | `W1-I0` | `W1-I1` |
| k = 2 | `W2-I0` | `W2-I1` |
| k = 3 | `W3-I0` | `W3-I1` |
| k = 4 | `W4-I0` | `W4-I1` |

Each file is a copy of `H000` (I = 0) or `H010` (I = 1) with exactly two changes:
1. `memory: {mode: window, size: k}`
2. The window header. The old text, *"Most recent step (step 3; earlier steps are not shown):"*, only fits a window of one step. All eight new harnesses use the same new text, *"Steps 2-3 (earlier steps are hidden):"* (template `Steps {first}-{last} (earlier steps are hidden):`). Two consequences of using one template for all sizes, accepted for simplicity: with k = 1 it reads *"Steps 3-3 ..."*, and early in an episode, when fewer than k steps exist, it still says earlier steps are hidden although none are.

**Why also k = 1?** `W1-I0` is identical to `H000` except for the header text. Comparing them checks that the new header alone does not change anything. Without this check, a difference between "latest step only" (iteration 01) and k = 2 could be caused by the new wording instead of the extra memory.

**Tasks:** `revenue_per_customer`, `revenue_from_items`, `shipped_revenue`, each on 4 new seeds (1301–1304).

**Total:** 8 harnesses × 3 templates × 4 seeds = **96 episodes**. Short-memory episodes often run to the 12-call limit (about 30–40 seconds each), so roughly 50–60 minutes.

**Reference for comparison:** full-memory results on the same templates from iterations 01 and 02b (different seeds; behavior has been identical across seeds so far, see iteration 02b, U5). Summed over the three templates, full memory reached **9 of 12** with generic and **8 of 12** with strategy instructions, **17 of 24** together.

---

## Part 4. The questions

**Q3.1 Header check.** Does `W1` (new header) behave like `H000`/`H010` (old header) on `revenue_per_customer`? Both are expected to fail every time.

**Q3.2 Dose-response.** For each window size k: how many of the 24 episodes (2 instruction settings × 3 templates × 4 seeds) succeed?

**Q3.3 Choice.** Which window size makes memory "worse, but not hopeless"?

**Q3.4 Interaction (descriptive).** Does the window size affect generic and strategy instructions differently? For example, the strategy harness inspects more tables, so it may need a larger window to keep them in view.

---

## Part 5. What the answers mean (decided before running)

### Q3.1: Header check

| We see on `revenue_per_customer` | It means | Then we |
|---|---|---|
| `W1-I0` and `W1-I1`: 0 of 4 each (like `H000`, `H010`) | The header text does not matter. | Interpret Q3.2 as planned. |
| Either `W1` harness succeeds at least 2 of 4 | The new header changes behavior on its own. | Q3.2 cannot be cleanly attributed to window size. Report; redesign the comparison before choosing k. |

### Q3.2 and Q3.3: Choosing the window size

A window size is **usable** if its 24 episodes reach **5 to 13 successes**:
- **at least 5** means clearly better than nothing (on/off switch problem solved);
- **at most 13** means clearly worse than full memory (17 of 24), so the factor still has an effect.

| We see | It means | Then we |
|---|---|---|
| At least one of k = 2, 3, 4 is usable | Memory can be made "worse, but not hopeless". | **Adopt the smallest usable k** as the low memory level of the study harnesses (`H0xx`). That changes four study harness files; we regenerate the golden prompt snapshot in the same commit, as AGENTS.md requires. |
| All of k = 2, 3, 4 reach 14 or more | A cliff between k = 1 and k = 2: one extra step is almost as good as full memory. The memory factor has no useful middle ground in this range. | **Fallback rule** (below). Record the limitation. |
| All of k = 2, 3, 4 reach 4 or fewer | Even 4 steps are too few. | **Fallback rule** (below). Record the limitation. |
| Not monotonic (e.g. k = 3 better than k = 4 by 4 or more) | Something other than "more is better" is going on. | Read transcripts and report; then apply the rule above (smallest usable k) or the fallback rule. |

**Fallback rule (P4: no further calibration iteration).** If no k in {2, 3, 4} is usable, adopt the k in {1, 2, 3, 4} whose success count is closest to 9 (the middle of the usable range 5–13); ties go to the smaller k. If that is k = 1, the study harnesses stay unchanged.

Why the smallest usable k: a larger window behaves more like full memory, so the smallest usable k keeps the two memory levels as different as possible while avoiding the on/off problem.

### Q3.4: Interaction

Descriptive only. If one instruction setting needs a clearly larger window than the other (difference of 4 or more successes at the same k), we record it, because it means the memory and instruction factors interact. That is good for the study: interactions produce outcome patterns that a sum of separate factor effects (baseline B2) cannot predict.

---

## Part 6. What we do

1. Generate the 8 YAML files in `configs/harnesses_dev/03/` from `H000` and `H010`, changing only the two fields above. A test checks that each differs from its source exactly in those fields.
2. Add a `--harness-dir` option to `run_episodes.py`.
3. Commit the plan and files **before** running.
4. Run:

```bash
for t in revenue_per_customer revenue_from_items shipped_revenue; do
  uv run python studies/01_geometry/run_episodes.py \
      --name 03_memory_window_$t \
      --harness-dir studies/01_geometry/configs/harnesses_dev/03 \
      --template $t --task-seeds 1301 1302 1303 1304 --reps 1
done
```

Same model and settings as before. Ollama must not be running.

---

## Part 7. What we will not be able to conclude

- **How memory interacts with error feedback.** F is fixed at 0 here.
- **The exact best window size.** Window sizes are compared on 24 episodes each; nearby sizes may not differ reliably.
- **Anything about the hypothesis.** No fingerprints are measured.
- **Comparisons with full memory are across iterations** (different seeds). This is acceptable because behavior has been identical across seeds, but it is weaker than running full memory in the same batch.

---

## Result

*(filled in after the run)*

## Decision

*(filled in after the run)*
