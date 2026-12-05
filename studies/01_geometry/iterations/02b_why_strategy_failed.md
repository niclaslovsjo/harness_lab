# Iteration 02b: Why did the strategy fail, and can tasks make harnesses differ in more than one way?

**Status:** Done. The plan (parts 1–8), templates and tests were committed before the run (`656de66`); only Result and Decision were written afterwards.

---

## Part 1. Concepts

Only the concepts that are new compared with iterations 01 and 02.

### Loud and silent mistakes

When the agent writes a wrong SQL query, one of two things happens:

- **Loud mistake:** the query is invalid, the database returns an **error** (e.g. `no such column: customer_id`). The agent sees that something went wrong.
- **Silent mistake:** the query is valid SQL but computes the **wrong thing**. The database returns a normal-looking table. Nothing tells the agent that something went wrong.

Example from iteration 02 (task `revenue_from_items`): joining `customers.id = order_items.id` matches customer number 3 with *item* number 3. That is meaningless, but it is valid SQL, so it runs without error.

### Crossing effects

Two harnesses A and B have a **crossing effect** when A is better on some tasks and B is better on others. Without crossing effects, one harness is simply "better", and the outcome distance between harnesses collapses to a single ranking. With crossing effects, outcome differences become *patterns*, which is what the study needs.

### Twin tasks

A **twin** of a task template is an exact copy with **one deliberate change**. Running both on the same seeds (so the data is identical) shows the effect of that one change. This is the same idea as "one change at a time", applied to tasks instead of harnesses.

---

## Part 2. Why this iteration is needed: what we need to know

The study needs a pool of tasks on which the outcome distance $d_Y$ between harnesses takes **graded** values, not only 0 or 1. That requires harnesses to succeed on **different** tasks. So far:

- Iteration 01: memory decided everything (short memory always failed).
- Iteration 02: on the one usable task (`revenue_from_items`, "T5"), instructions decided everything: generic instructions 8 of 8, strategy instructions 0 of 8.

Every usable task so far splits harnesses by **one factor, in one direction**. Four things are unknown, and each one changes what we do next:

| # | Unknown | Why it matters for our decisions |
|---|---|---|
| U1 | Does the T5 result **replicate** on new databases? | It is based on 4 databases of a single template. If it was a fluke, we must not build on it. |
| U2 | **Why** did strategy fail on T5? Our explanation (observation O9): the strategy harness guessed a wrong join that happened to be valid SQL, so no error ever prompted it to look further. | If the explanation is right, "silent vs. loud mistakes" is a lever we can use to design tasks deliberately, instead of by trial and error. |
| U3 | Is there **any** task where the strategy instructions win? | Without such a task, there are no crossing effects between the instruction settings, and $d_Y$ stays one-dimensional. |
| U4 | Does error feedback (F) **ever** change an outcome? It has not in 112 episodes (observation O10). | If F never matters, one of our three harness factors is dead, and the harness design must be revised before the pilot. |

And one about the tasks themselves:

| # | Unknown | Why it matters |
|---|---|---|
| U5 | Do different databases (seeds) of the same template ever give different outcomes for the same harness? So far: never (28 of 28 harness × template cells in iterations 01–02 were all-or-nothing: 4 of 4 or 0 of 4). | If not, a "task" is effectively a *template*, and the pilot's "12 tasks" must mean 12 templates, not 12 seeds of 3 templates. This changes the pilot design and how uncertainty is computed (README section 7). |

---

## Part 3. The design

Four templates, in two parts. All are run with the four full-memory harnesses (H100, H101, H110, H111) on the same four new seeds (1201–1204). As before, harnesses are not changed; only tasks are.

### Part A: a controlled test of the explanation (U1, U2)

| ID | Template | What it is |
|---|---|---|
| **A1** | `revenue_from_items` | T5, unchanged, on new seeds. **Replication.** |
| **A2** | `revenue_from_items_lineno` | **Twin of A1** with one change: the first column of `order_items` is called `line_no` instead of `id`. Same seeds, so the data is identical. |

**Why this tests the explanation.** The wrong join the strategy harness wrote in iteration 02 was `customers.id = order_items.id`. In A2, `order_items.id` does not exist, so the same guess now causes an **error** (a loud mistake). If the explanation is right, that error should make the strategy harness look further, find `orders`, and succeed, just as the generic harness did after its error in iteration 02.

What could go differently: the strategy harness may write a *different* valid-but-wrong join instead (for example `customers.id = order_items.order_id`, which still runs silently). We record exactly which join each episode uses, so we can tell these cases apart.

### Part B: searching for tasks where the strategy wins (U3)

The explanation also suggests where a strategy of "inspect first" should *help*: tasks where the natural guess is a **silent** mistake, and the information needed to avoid it is visible **only by inspecting the schema**.

| ID | Template | Question (roughly) | The silent trap | Where the needed information is |
|---|---|---|---|---|
| **B1** | `revenue_in_eur` | Total revenue per customer **in EUR**, converting each order with the exchange rates in the database. | `SUM(amount)` runs and ignores currencies. | `orders` has a `currency` column; table `exchange_rates(currency, rate_to_eur)`. |
| **B2** | `shipped_revenue` | Total revenue per customer from orders that have been **shipped**. | `SUM(amount)` without filter runs and includes pending/cancelled orders. Guessing a status code (e.g. `status_id = 1`) runs and filters the wrong orders. | `orders.status_id` refers to table `order_statuses(id, name)`; the id of "shipped" differs between seeds. |

Fairness: in both templates, the question plus the schema contain everything needed. Nothing requires outside knowledge. Exchange rates are simplified values (1, 0.5, 2, 0.25) so that the arithmetic is exact; they are not real rates, and the question says to use the rates in the database.

**This part is exploratory.** The explanation predicts that the strategy harness has an advantage here, but we have seen that the generic harness also inspects tables before querying on most tasks. We may well find that both succeed (too easy) or both fail.

### Checks before any episode is run (as in iteration 02)

For each new template, on many seeds:
- the reference query matches an answer computed independently in Python;
- typical wrong queries are graded wrong: for A2 the wrong joins `customers.id = order_items.line_no` and `customers.id = order_items.order_id`; for B1 `SUM(amount)` without conversion; for B2 no status filter, and a filter on the wrong status id.
- A1 and A2 generate **identical data** for the same seed, apart from the column name.

---

## Part 4. The questions

All counts are out of 8 episodes per instruction setting (2 harnesses × 4 seeds) and out of 16 per template.

**Q2b.1 (U1) Does the T5 split replicate?**
On A1: generic successes vs. strategy successes.

**Q2b.2 (U2) Does turning the silent wrong join into a loud one rescue the strategy harness?**
Strategy successes on A2 compared with A1. Plus, for every strategy episode on A1 and A2: which join it wrote, and whether it got an error.

**Q2b.3 (U3) Is there a usable template where strategy beats generic?**
On B1 and B2: total successes (usable?) and generic vs. strategy successes.

**Q2b.4 (U4) Does error feedback ever change outcomes?**
On every template: F = 0 successes vs. F = 1 successes (8 each).

**Q2b.5 (U5) Do outcomes ever differ between seeds of the same template?**
Number of harness × template cells (16 in total) where the 4 seeds do not all have the same outcome.

---

## Part 5. What the answers mean (decided before running)

A **clear difference** between two settings means a difference of **at least 4 of 8** successes. Smaller differences are reported but treated as "no clear difference". (The model is close to deterministic, so differences tend to be all-or-nothing; 4 of 8 corresponds to half the episodes changing outcome.)

### Q2b.1: Replication

| We see on A1 | It means | Then we |
|---|---|---|
| Generic ≥ strategy + 4 | The T5 split replicates. | Keep `revenue_from_items` in the task pool. |
| Otherwise | The iteration 02 split does not hold up on new databases. | Treat the instruction effect on T5 as unstable. Do not use T5 as evidence of anything; interpret A2 with caution. |

### Q2b.2: Explanation

Only interpreted if Q2b.1 replicated.

| We see | It means | Then we |
|---|---|---|
| Strategy successes on A2 ≥ A1 + 4, and the strategy episodes on A2 got an error from the wrong join before succeeding | **Explanation supported**: the strategy failed on T5 because its mistake was silent. "Silent vs. loud" is a usable design lever. | Use it deliberately when designing tasks. |
| Strategy still fails on A2, using a **different** valid-but-wrong join | Explanation **partly** supported: the problem is silent wrong joins, but removing one just leads to another. | Record; the lever is weaker than hoped. |
| Strategy still fails on A2 **after** getting an error | Explanation **wrong**: an error alone does not make the strategy harness explore. Something else about the strategy instructions causes the failure. | Record; look at the transcripts in the next iteration's design. |
| A2 changes the *generic* harness's outcome | The column name matters in a way the explanation did not predict. | Record; A1/A2 are not a clean twin pair for that harness. |

### Q2b.3: Strategy-favoring tasks

| We see on B1/B2 | It means |
|---|---|
| A usable template (3–13 of 16) where **strategy ≥ generic + 4** | **Crossing effect found.** Together with T5 (generic wins), the instruction factor now produces outcome *patterns*, not a ranking. |
| Usable, but generic wins or no clear difference | Usable task, no crossing. |
| Too easy (14–16) or too hard (0–2, after reading logs) | Not usable. |

### Q2b.4: Error feedback

| We see | It means | Then we |
|---|---|---|
| F = 0 and F = 1 differ by ≥ 4 on some template | F can matter. | Keep F. |
| No clear difference on any template | F has made no difference in 176 episodes across 9 templates. | Plan an iteration to redesign or replace the F factor before the pilot. |

### Q2b.5: Seeds

| We see | It means | Then we |
|---|---|---|
| 0–1 of 16 cells have mixed outcomes across seeds | Outcomes are a property of the template, not the database. | The pilot must count templates as tasks. Record for the pilot-design iteration. |
| 2 or more cells mixed | Seeds do add variation. | Instances within a template can count as (partly) separate tasks. |

### Overall: what is the next iteration?

Usable templates are counted over iterations 02 and 02b together (A1 counts as T5 if it replicates; A2 counts separately only if its outcome pattern differs from A1).

| Result | Next |
|---|---|
| ≥ 2 usable templates **and** a crossing effect | **Iteration 03: memory window**, on the usable templates. |
| ≥ 2 usable templates, **no** crossing effect | Iteration 03 (memory window) can still proceed, but record that within full memory, $d_Y$ is a single instructions split. Before the pilot, the harness factors themselves must be reconsidered, together with the F result. |
| < 2 usable templates | Iteration 02c: rethink the task design. |

---

## Part 6. What we learn in every case

The iteration is designed so that every outcome gives us knowledge we act on:

| Question | If yes | If no |
|---|---|---|
| U1 replicates? | We have a reliable task where instructions matter. | We avoid building the study on a fluke. |
| U2 explanation right? | We can design tasks for loud/silent mistakes on purpose. | We know our story about O9 is wrong, before it shapes later decisions. |
| U3 crossing found? | The outcome geometry can be richer than a ranking. | We know tasks alone may not create patterns; the harness factors may be the bottleneck. |
| U4 F matters? | Keep the factor. | Redesign F before the pilot, instead of discovering a dead factor after spending the pilot budget. |
| U5 seeds matter? | Instances add information. | The pilot must be designed around templates; this changes its size and its uncertainty estimates. |

---

## Part 7. What we do

1. Implement A2, B1 and B2 in `src/harness_lab/environment.py` (A1 exists). A2 shares A1's generator, so the same seed gives the same data.
2. Add the tests from part 3. All tests pass before any episode is run.
3. Commit the plan, templates and tests **before** running.
4. Run:

```bash
for t in revenue_from_items revenue_from_items_lineno revenue_in_eur shipped_revenue; do
  uv run python studies/01_geometry/run_episodes.py \
      --name 02b_$t \
      --template $t --task-seeds 1201 1202 1203 1204 \
      --harnesses H100 H101 H110 H111 --reps 1
done
```

- **4 templates × 4 harnesses × 4 seeds = 64 episodes**, roughly 25–35 minutes.
- Same model and settings as iterations 01–02. Ollama must not be running.

---

## Part 8. What we will not be able to conclude

- **That strategy instructions are better or worse in general.** We test a specific explanation on specific tasks.
- **That the explanation holds for other models or other kinds of mistakes.** One model, one kind of silent mistake (wrong joins), and two exploratory templates.
- **Anything about short memory** (not run) **or about the hypothesis** (no fingerprints measured, by design, so that task selection cannot be tuned to make the fingerprint look good).
- **Exact effect sizes.** 8 episodes per setting, near-deterministic behavior: we see whether a difference is large, not precisely how large.

---

## Result

Raw data: `results/02b_<template>/<timestamp>/` (code commit `656de66`, clean working tree; the plan was committed in that same commit, before the run). 64 episodes, 26 minutes.

### Summary

| Template | Generic (H100+H101) | Strategy (H110+H111) | Total (of 16) | Usable? |
|---|---|---|---|---|
| A1 `revenue_from_items` | 8 of 8 | 0 of 8 | 8 | Yes |
| A2 `revenue_from_items_lineno` | 8 of 8 | 0 of 8 | 8 | Yes (same pattern as A1) |
| B1 `revenue_in_eur` | 8 of 8 | 8 of 8 | 16 | No, too easy |
| B2 `shipped_revenue` | 2 of 8 | **8 of 8** | 10 | **Yes** |

Error feedback: H100 = H101 and H110 = H111 on every template and every seed.

### Q2b.1 (U1): Does the T5 split replicate? **Yes.**

Generic 8 of 8, strategy 0 of 8 on four new databases. The transcripts are step-for-step the same as in iteration 02: the generic harness guesses `customer_id` in `order_items`, gets an error, inspects `orders` and succeeds; the strategy harness inspects `order_items` and `customers`, never `orders`, and submits a wrong join.

### Q2b.2 (U2): Does turning the wrong join into an error rescue the strategy? **No. It wrote a different silent join.**

On A2 the strategy harness never got an error. It did not write `order_items.id` (which no longer exists); in all 8 episodes it wrote

```sql
... FROM customers INNER JOIN order_items ON customers.id = order_items.line_no ...
```

that is, it joined customers to the *first column* of `order_items`, whatever that column is called. This is valid SQL, so again nothing signalled the mistake.

Outcome-table row: **"Strategy still fails on A2, using a different valid-but-wrong join" → explanation partly supported.** What fails is not one specific column name: the strategy harness decides how the tables relate *before* it has seen the bridging table, and any join it then writes happens to run. Removing one silent wrong join leads to another. Renaming a column is too weak a lever to turn this mistake into a loud one.

The generic harness was not affected by the rename (identical transcripts on A1 and A2), so A1/A2 are a clean twin pair.

### Q2b.3 (U3): Is there a task where the strategy wins? **Yes: B2.**

On `shipped_revenue`, strategy 8 of 8, generic 2 of 8 (difference 6 ≥ 4). **Crossing effect found**: on T5 generic wins by 8, on B2 strategy wins by 6.

What happened on B2:

| | Inspected | Final query |
|---|---|---|
| Generic (all 8 episodes) | `orders` only | `... WHERE status_id IN (1, 2) ...` (a guess) |
| Strategy (all 8 episodes) | `orders`, then `order_statuses` | `... WHERE status_id IN (SELECT id FROM order_statuses WHERE name = 'shipped') ...` |

The generic harness never looked up what the status ids mean. Its 2 successes are **luck**: on seed 1201, "shipped" has id 2 and no order has status 1, so `IN (1, 2)` happens to select exactly the shipped orders. On the other three seeds the same guess is wrong.

B1 (`revenue_in_eur`) was solved by every harness: the question mentions "exchange rates in the database", and every harness found the table.

### Q2b.4 (U4): Does error feedback ever change outcomes? **No.**

No difference between F = 0 and F = 1 on any template. Across iterations 01, 02 and 02b: **176 episodes, 9 templates, never a difference.** Outcome-table row: **plan an iteration to redesign or replace the F factor before the pilot.**

Why F cannot matter here, as far as the transcripts show: the only errors in these runs were "no such column", whose raw message is already clear, and they occurred in harnesses that recovered either way. The harmful mistakes were silent, and F only acts on errors.

### Q2b.5 (U5): Do outcomes differ between seeds? **Yes, in 2 of 16 cells, but only through the data.**

H100 and H101 on B2 had mixed outcomes (1 of 4 each). Outcome-table row: **"2 or more cells mixed: seeds do add variation."** Important nuance: the *agent's behavior* was identical on all four seeds (same inspection, same guess); only the database differed, and on one seed the guess happened to be right. So seeds add variation when a template contains a guessable trap whose correctness depends on the data. In the other 14 cells (and all 28 cells of iterations 01–02), outcomes were all-or-nothing.

### Observations

**O12. The strategy harness commits to a join before it has seen the bridging table**, then fills in whatever column fits (A1: `id`, A2: `line_no`). A natural next lever is not the task but the harness: e.g. a check step that compares the result against the question, which the strategy instructions ask for but the agent does not do.

**O13. Behavior remains near-deterministic.** On every template, all four seeds produced the same transcript per harness (up to the data in the results).

## Decision

Usable templates over iterations 02 and 02b: **`revenue_from_items`** (replicated) and **`shipped_revenue`**. A2 has the same outcome pattern as A1, so it does not count separately. That is **2 usable templates with a crossing effect**: on `revenue_from_items` generic instructions win, on `shipped_revenue` strategy instructions win.

Outcome-table row: **"≥ 2 usable templates and a crossing effect" → iteration 03: memory window**, on these two templates.

In addition, from Q2b.4: **the F factor must be redesigned before the pilot.** It is now the clearest weakness of the harness design: 176 episodes without a single outcome difference. This becomes its own iteration after the memory window.

From Q2b.5: seeds can add variation, but only through data that makes a guess right or wrong by chance. The pilot-design iteration must decide whether such "lucky" variation is wanted.

### How this connects to the mathematical representation

With both usable templates, the outcome vectors of the four full-memory harnesses are, per template (successes of 4):

| | `revenue_from_items` | `shipped_revenue` |
|---|---|---|
| H100, H101 (generic) | 4, 4 | 1, 1 |
| H110, H111 (strategy) | 0, 0 | 4, 4 |

For the first time the instruction factor produces a **pattern** rather than a ranking: neither setting is better on both. But $d_Y$ is still 0 between harnesses that differ only in F, because F never changes anything. Graded outcome distances therefore need both a working memory factor (iteration 03) and a working third factor (the F redesign).

### What this iteration does not tell us

- Whether strategy instructions are generally better or worse: they win on one template and lose on another, for reasons specific to each.
- Whether the silent-join explanation applies to other models.
- Anything about short memory (not run) or about the hypothesis (no fingerprints measured).
