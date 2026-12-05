# Iteration 02: Harder tasks

**Status:** Done. The plan (parts 1–7), templates and tests were committed before the run (`6c20ad2`); only Result and Decision were written afterwards.

---

## Part 1. Concepts

### Task template and task instance

A **task template** is a *kind* of question, with a fixed way of generating a database and the correct answer. Example: `revenue_per_customer` ("Calculate total revenue per customer").

A **task instance** is one concrete database plus question, produced by a template and a **seed** (a number). Same template + same seed = exactly the same database. Iteration 01 used one template and four seeds.

### Reference query

For each template we write a **reference query**: the SQL that produces the correct answer. The agent never sees it. The evaluator runs it on the same database and compares the agent's submitted table with the result.

### The two measurements of the study (README sections 5–7)

The study measures every harness in two independent ways and compares them.

1. **Behavior: the fingerprint.** On a fixed set of frozen situations (*probes*) we read out how likely the harness is to choose each of the four tools, and how strongly it prefers a few fixed SQL candidates. All these numbers together form the harness's fingerprint, a point in a space. The distance between two fingerprints, $d_B$, is 0 when two harnesses behave identically and 1 when they always choose completely different things.
2. **Outcome.** On a set of tasks we measure how often each harness succeeds on each task, $q(t)$. The outcome distance $d_Y$ is 0 when two harnesses succeed and fail on exactly the same tasks, and grows when they differ.

**The hypothesis:** pairs of harnesses with a small $d_B$ also have a small $d_Y$, and $d_B$ predicts this better than simply counting which settings differ (baseline B2).

---

## Part 2. Why this iteration is needed

### Iteration 01 made the outcome distance trivial

On `revenue_per_customer`, full memory always succeeded ($q = 1$) and short memory never did ($q = 0$). For the 28 pairs of harnesses that gives:

| Pair | Number of pairs | $d_Y$ |
|---|---|---|
| Same memory setting | 12 | 0 |
| Different memory setting | 16 | 1 |

So $d_Y$ only says "is the memory setting different?". Baseline B2 (a weighted count of differing settings) predicts that perfectly, and no fingerprint can do better. **On this task the hypothesis cannot be tested at all**: it can be neither supported nor refuted.

For the study to be informative, $d_Y$ must be able to take values *between* 0 and 1. That requires tasks where harnesses succeed **sometimes**, and where **different harnesses fail on different tasks**.

### Why we start with the full-memory harnesses

Short memory never succeeded, and harder tasks will not change that. Running those harnesses again would cost time and tell us nothing new. The memory window (the next iteration) will fix the short-memory condition. This iteration therefore runs only the four full-memory harnesses: H100, H101, H110, H111. They differ in instructions (I) and error feedback (F).

### A rule against fooling ourselves

We choose tasks **only** by looking at outcomes: how often harnesses succeed and whether they differ. We do **not** look at fingerprints when choosing tasks. If we chose the tasks on which the fingerprint happens to predict well, the final test would be rigged. No probes are run in this iteration.

---

## Part 3. The candidate templates

Five new templates, each harder than `revenue_per_customer` in one specific way. Each targets a known source of difficulty for SQL agents.

| ID | Question (as the agent sees it, roughly) | What makes it harder | Reference query (sketch) |
|---|---|---|---|
| **T1** `revenue_by_name` | Total revenue per customer. Return customer **name** and total revenue. | Requires a join between two tables. | `JOIN customers ... GROUP BY customers.id` |
| **T2** `frequent_customers` | Which customers placed **more than N** orders? Return customer_id and number of orders. | Filtering on an aggregate (`HAVING`), N varies per seed. | `GROUP BY customer_id HAVING COUNT(*) > N` |
| **T3** `top_customers` | The **3** customers with the highest total revenue, **highest first**. Return customer_id and total revenue. | Row order matters (`ORDER BY ... LIMIT`). Generator guarantees no ties. | `ORDER BY SUM(amount) DESC LIMIT 3` |
| **T4** `revenue_including_inactive` | Total revenue per customer, **including customers with no orders** (revenue 0). | Needs `LEFT JOIN` and `COALESCE`. An inner join, like the one every agent wrote in iteration 01, silently drops rows. Generator guarantees at least one customer without orders. | `customers LEFT JOIN orders ... COALESCE(SUM(amount), 0)` |
| **T5** `revenue_from_items` | Total revenue per customer. Return customer_id and total revenue. Revenue = quantity × unit price. | Three tables (`customers`, `orders`, `order_items`); the amount is not stored, it must be computed. | `JOIN order_items ... SUM(quantity * unit_price)` |

All amounts are whole numbers, so the evaluator's numeric comparison cannot cause false failures.

### Checks before any episode is run

For each template, unit tests verify, on several seeds, that:
- the reference query produces the intended answer, and
- typical **wrong** queries are graded as wrong: e.g. an inner join for T4, a missing `ORDER BY` for T3, `SUM(unit_price)` instead of `SUM(quantity * unit_price)` for T5.

If a wrong query were graded as correct, the template would be easier than intended and the results would be misleading.

---

## Part 4. The questions

**Q2.1 How difficult is each template for full-memory harnesses?**
For each template: the number of successful episodes out of 16 (4 harnesses × 4 task instances).

**Q2.2 Do the full-memory harnesses differ from each other in outcome?**
For each usable template (see part 5): on how many of the 4 task instances do the four harnesses *not* all have the same outcome? Across all templates: does any pair of harnesses have $d_Y > 0$?

**Q2.3 How do they fail?** (Descriptive only.)
Per template: ran out of calls, submitted a wrong table, submitted without a result. For wrong tables we also record the SQL, to understand the mistake.

---

## Part 5. What the answers mean (decided before running)

### Q2.1: Difficulty per template

| We see (of 16) | It means | Then we |
|---|---|---|
| **14–16** | Too easy. Like iteration 01. | Drop the template. |
| **3–13** | **Usable.** Harnesses succeed sometimes, so outcomes can differ. | Keep it for the task pool. |
| **0–2** | Too hard, **or a bug**. | First read the logs of every failed episode. If the evaluator or the generator is wrong, fix it and rerun that template (reported as such). If the agent is genuinely failing, drop the template. |

The usable range is roughly 20–80 % success. Because the model is nearly deterministic (iteration 01, O5), each harness × task instance is close to "always" or "never", so the 16 episodes mostly measure how many *combinations* are solvable, not luck.

### Q2.2: Do harnesses differ?

| We see | It means | Then we |
|---|---|---|
| At least one usable template where harnesses disagree on at least one task instance | Instructions and/or error feedback change outcomes. $d_Y$ between full-memory harnesses can be non-zero. | Good. Move on. |
| Usable templates exist, but all four harnesses always have the same outcome on every instance | Difficulty varies by *task*, but I and F do not change *who* succeeds. $d_Y$ within the full-memory group stays 0. | Record it. Move on to the memory window, but add a later iteration to reconsider the I and F factors (they may be too weak to matter). |

### Together: what is the next iteration?

| Number of usable templates | Next |
|---|---|
| **2 or more** | **Iteration 03: memory window**, run on the usable templates. |
| **0 or 1** | **Iteration 02b: design other or harder templates** before anything else. |

### How reliable is this?

- **16 episodes per template** distinguish "too easy", "usable" and "too hard" well, but the exact success rate is uncertain by roughly ±20 percentage points.
- **4 task instances per template** is the weakest point: if a template happens to produce an unusually easy database on all four seeds, we misjudge it. We accept this for a development decision and report it.

---

## Part 6. What we do

1. **Implement** the five templates in `src/harness_lab/environment.py`, with the unit tests from part 3. All tests must pass before any episode is run.
2. **Commit** the plan, the templates and the tests **before** running, so the plan is verifiably fixed in git history.
3. **Run**, one command per template:

```bash
for t in revenue_by_name frequent_customers top_customers revenue_including_inactive revenue_from_items; do
  uv run python studies/01_geometry/run_episodes.py \
      --name 02_harder_tasks_$t \
      --template $t --task-seeds 1101 1102 1103 1104 \
      --harnesses H100 H101 H110 H111 --reps 1
done
```

- **5 templates × 4 harnesses × 4 task instances = 80 episodes.** At 15–40 seconds each: roughly 30–50 minutes.
- New seeds (1101–1104), all development seeds.
- Everything else as in iteration 01: same model, temperature 1.0, at most 12 calls, at most 128 tokens per argument.
- Ollama must not be running.

---

## Part 7. What we will not be able to conclude

- **Anything about short memory** on these templates. Not run.
- **Whether instructions or error feedback are *better*.** At most we learn whether they change outcomes at all. With 4 instances per template, "H110 solved 3 and H100 solved 2" is a description, not evidence.
- **Anything about the hypothesis.** No fingerprints are measured, on purpose (part 2).
- **Exact difficulty.** See part 5.

---

## Result

Raw data: `results/02_harder_tasks_<template>/<timestamp>/` (code commit `6c20ad2`, clean working tree; the plan was committed in that same commit, before the run). 80 episodes, 23 minutes.

### The answers

**Q2.1 Difficulty per template**

| Template | Successful (of 16) | Outcome-table row |
|---|---|---|
| T1 `revenue_by_name` | 16 | Too easy → drop |
| T2 `frequent_customers` | 16 | Too easy → drop |
| T3 `top_customers` | 16 | Too easy → drop |
| T4 `revenue_including_inactive` | 16 | Too easy → drop |
| T5 `revenue_from_items` | **8** | **Usable** → keep |

**Q2.2 Do harnesses differ?** Yes, on T5, and sharply:

| Harness | Instructions | T5 successful |
|---|---|---|
| H100 | generic | 4 of 4 |
| H101 | generic | 4 of 4 |
| H110 | strategy | **0 of 4** |
| H111 | strategy | **0 of 4** |

The four harnesses disagree on all 4 task instances. The split follows the instructions factor exactly; error feedback made no difference.

**Q2.3 How they failed.** All 8 failures: submitted a wrong table. None ran out of calls.

### What happened on T5

T5 has three tables: `customers`, `orders` (which order belongs to which customer) and `order_items` (quantity and price per item). To answer, the agent must find out that `order_items` connects to customers *through* `orders`.

**Generic instructions (succeeded), task 1101:**

```text
list_tables
inspect_schema(order_items)
execute_sql: SELECT customer_id, SUM(quantity * unit_price) ... FROM order_items ...
  -> ERROR: no such column: customer_id
inspect_schema(order_items)
inspect_schema(orders)              <- the error made it look further
execute_sql: ... FROM orders INNER JOIN order_items ON orders.id = order_items.order_id ...   (correct)
submit_result
```

**Strategy instructions (failed), task 1101:**

```text
list_tables
inspect_schema(order_items)
inspect_schema(customers)           <- never inspects orders
execute_sql: ... FROM customers INNER JOIN order_items ON customers.id = order_items.id ...
  -> runs without error, returns a plausible-looking table
submit_result
```

The strategy harness joins customer ids to *item* ids, a meaningless match. The query is valid SQL, so there is no error and nothing tells the agent something is wrong. Submitted `[(1, 315), (2, 600), ...]`; correct `[(1, 70), (2, 1245), ...]`.

We read the logs of all 8 failed episodes; the failures are genuine agent mistakes, not evaluator errors.

### Observations (not conclusions; candidates for later iterations)

**O8. The dangerous failures are silent.** Every failure in this iteration was a query that ran fine and returned a wrong table. No harness ever checked whether a result made sense.

**O9. An error can help.** The generic harnesses succeeded *because* their first guess failed: the error made them inspect more tables. The strategy harnesses inspected first, guessed a wrong join that happened to be valid SQL, and never got an error. The instruction "Never guess column names" was followed; the agent guessed a *relationship* instead.

**O10. Error feedback (F) has not changed any outcome yet.** Across iterations 01 and 02 (112 episodes), F = 0 and F = 1 harnesses always had identical outcomes. On T5 the only error happened in harnesses that succeeded either way. F may be too weak to matter on these tasks, or only matter on tasks with more errors.

**O11. Behavior is still near-deterministic** (top tool probability > 0.99 in 100 % of decisions on T1–T4, 81 % on T5). T5 is the first template with some variation in trajectories (H101: two different paths).

### How this connects to the mathematical representation

On T5 alone, the outcome distance $d_Y$ between full-memory harnesses is again a one-factor split: 0 within the same instructions setting, 1 across. Combined with iteration 01, $d_Y$ over these 8 harnesses would be fully explained by two factors (memory, then instructions), which a calibrated structural baseline (B2) can predict perfectly. For the hypothesis to be testable, we need **several** usable templates on which **different** factors matter, so that $d_Y$ takes graded values.

## Decision

Usable templates: **1** (T5). The outcome table says: **0 or 1 usable templates → iteration 02b: design other or harder templates** before the memory window.

What T5 teaches about where difficulty lies, as input for 02b: the model handles single SQL constructs well (joins, `HAVING`, ordering, `LEFT JOIN` + `COALESCE` were all solved every time). It failed when it had to **discover how tables relate** and nothing signalled a mistake. Iteration 02b should therefore build templates around schema discovery, chosen only by outcomes, as in this iteration.

### What this iteration does not tell us

- Whether strategy instructions are *worse* in general. They failed on one template, with 4 task instances, for one specific reason.
- Anything about short memory on the new templates (not run).
- Anything about the hypothesis (no fingerprints measured, by design).
