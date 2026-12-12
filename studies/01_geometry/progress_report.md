# Study 01 progress report: results, tests, reasoning and theory so far

*Status as of 2026-12-05, after iteration 02b (commit `5f88331`); section 3.4 corrected after an external review. This document is self-contained: it can be read without the conversation or the code. Iteration files in [`iterations/`](iterations/) hold the full pre-registered plans and raw-data pointers; this report connects them.*

---

## Contents

1. [Summary](#1-summary)
2. [The research question in plain terms](#2-the-research-question-in-plain-terms)
3. [Theory: the mathematical representation](#3-theory-the-mathematical-representation)
4. [The experimental system as built](#4-the-experimental-system-as-built)
5. [How we work: iterations, pre-registration and tests](#5-how-we-work-iterations-pre-registration-and-tests)
6. [Results, iteration by iteration](#6-results-iteration-by-iteration)
7. [Synthesis: what we have learned](#7-synthesis-what-we-have-learned)
8. [What this means for the theory](#8-what-this-means-for-the-theory)
9. [Threats to validity and open problems](#9-threats-to-validity-and-open-problems)
10. [Plan ahead](#10-plan-ahead)
11. [Appendix](#11-appendix)

---

## 1. Summary

**Goal of Study 01.** Find out whether a *behavioral fingerprint* of an agent harness (how the agent chooses tools in a fixed set of frozen situations) predicts how differently two harnesses *perform* on unseen tasks, better than a comparison of their configurations does.

**State of the work.** The full measurement system is built and tested: a small SQL data-analysis environment, eight harnesses defined completely as YAML files, exact tool-choice probabilities read from a local model (Qwen3 4B), scoring of SQL candidates, full agent episodes and automatic grading. Five development iterations have been run: 182 episodes, 1,118 tool decisions, about 65 minutes of model time. **No fingerprint-versus-outcome analysis has been done yet, on purpose**: we are still building a task pool and a harness panel on which that analysis can be informative.

**Main findings so far.**

1. **The model is almost deterministic.** In 91 % of all tool decisions, the most likely tool had probability above 0.99. Repeating an episode gives the same transcript. This changes what both of the study's distances measure (section 8.1).
2. **Easy tasks carry no information.** On 6 of 9 task templates, every full-memory harness succeeded every time. When every harness always succeeds, the outcome distance between harnesses is zero and the hypothesis cannot be tested.
3. **"Latest step only" memory is an on/off switch.** It failed in all 16 episodes; the agent forgets which tables exist and loops. Such a factor makes the outcome geometry trivial.
4. **The harmful mistakes are silent.** Every failure of a full-memory harness was a valid SQL query that computed the wrong thing. No harness ever noticed. Errors (loud mistakes) were always recovered from.
5. **A crossing effect exists.** On `revenue_from_items`, generic instructions win (8 of 8 vs. 0 of 8); on `shipped_revenue`, strategy instructions win (8 of 8 vs. 2 of 8). This is the first time a harness factor produces an outcome *pattern* rather than a ranking, which is what the study needs.
6. **Error feedback never mattered.** In 176 episodes over 9 templates, the two error-feedback settings never produced different outcomes. The reason is finding 4: error feedback acts on errors, but the harmful mistakes produce none.

**Next.** Iteration 03 chooses a memory window size that makes the memory factor "worse, but not hopeless". After that, the error-feedback factor will be redesigned, then the probe bank and the pilot.

---

## 2. The research question in plain terms

### 2.1 Model, agent, harness

A **language model** reads a text and produces a continuation. It has no memory between calls: everything it knows at a given moment is in the text it is given.

An **agent** is a loop around the model:

1. A program writes a text for the model: the task plus what has happened so far.
2. The model answers with an action, for example "run this SQL query".
3. The program carries out the action and records the result (or the error).
4. Back to step 1.

The **harness** is everything in that loop except the model itself: which instructions the model gets, how much history it sees, how errors are presented, how its answer is turned into an action. Two agents with the same model but different harnesses can behave very differently.

### 2.2 Why a geometry of harnesses?

Today, improving a harness is mostly trial and error: change something, run an evaluation, look at the score. Each change is an isolated experiment. The long-term idea behind this project is that harness changes could become *informative about each other*: if we had a space in which harnesses are points, and distances in that space meant something, we could reason about which changes are similar, which are large, and eventually search the space systematically.

Study 01 tests one building block: **does a cheap behavioral measurement place harnesses so that nearby harnesses perform similarly?**

### 2.3 The two measurements

Every harness is measured in two independent ways:

- **Behavior (cheap):** a fixed set of *probes*. A probe is a frozen situation, e.g. "the agent has listed the tables, inspected one, and just got an error". We show the same situation to every harness (each renders it in its own way) and read out how likely the model is to choose each of the four tools next, and how strongly it prefers each of a few fixed SQL candidates. This needs one model call per probe, no full runs.
- **Outcome (expensive):** full episodes on independent tasks. For each harness and task, how often does the harness solve it?

**The hypothesis:** pairs of harnesses that behave similarly on the probes also succeed similarly on the tasks, and the behavioral measurement predicts this better than simply comparing configurations.

---

## 3. Theory: the mathematical representation

### 3.1 The behavioral fingerprint

For harness $H$ and probe $j$ (one of $J$ probes), the model's next-token logits over the four tool codes give a probability distribution

$$
p_H(a \mid s_j), \qquad a \in \{\texttt{list\_tables}, \texttt{inspect\_schema}, \texttt{execute\_sql}, \texttt{submit\_result}\}.
$$

These rows form a $J \times 4$ matrix $P_H$. The fingerprint is

$$
z_H = \frac{1}{\sqrt{J}} \operatorname{vec}\big(\sqrt{P_H}\big),
$$

where the square root is taken element-wise.

**Why the square root.** For a probability vector $p$, the vector $\sqrt{p}$ has length one: $\|\sqrt{p}\|^2 = \sum_a p_a = 1$. Every row of $\sqrt{P_H}$ therefore lies on the unit sphere, and after dividing by $\sqrt{J}$ the whole fingerprint $z_H$ has length one as well. Distances between such points are the **Hellinger distance**, a standard, well-behaved distance between probability distributions:

$$
d_{\text{tool}}(H_i, H_j) = \frac{1}{\sqrt{2}} \, \| z_{H_i} - z_{H_j} \|_2
= \sqrt{ \frac{1}{J} \sum_{j=1}^{J} \mathrm{Hel}^2\big(p_{H_i}(\cdot \mid s_j),\, p_{H_j}(\cdot \mid s_j)\big) }.
$$

It is the root-mean-square of the per-probe Hellinger distances, it lies between 0 and 1, and it equals $\sqrt{1 - \text{BC}}$ per probe, where BC is the Bhattacharyya coefficient (overlap) of the two distributions. Two harnesses with identical behavior on all probes have distance 0 even if their implementations differ, so it is a *pseudometric* on harnesses.

**Argument level.** Tool choice alone misses *how* a tool is used. On SQL-relevant probes we fix the tool to `execute_sql` and score a fixed set of candidate queries by teacher forcing (the log probability the model assigns to producing exactly that query, including its end marker). Normalizing over the candidate set gives a second distribution per probe, and the same construction gives $d_{\text{arg}}$. The combined distance is $d_{\text{combined}}^2 = \tfrac12 d_{\text{tool}}^2 + \tfrac12 d_{\text{arg}}^2$.

### 3.2 The outcome distance

For harness $H_i$ and held-out task $t$, let $q_i(t)$ be the probability that $H_i$ solves $t$, estimated from repeated episodes. The outcome distance over $T$ tasks is

$$
d_Y(H_i, H_j) = \sqrt{ \frac{1}{T} \sum_{t=1}^{T} \big( q_i(t) - q_j(t) \big)^2 }.
$$

It is zero when two harnesses succeed and fail on exactly the same tasks, and it keeps *which* tasks differ, not only the overall success rate. Because plug-in estimates of $q$ are noisy and the squared difference is biased upward, the README specifies a split-half estimator using two independent halves of the repetitions.

### 3.3 The test

With 8 harnesses there are 28 pairs. For each pair we have a behavioral distance and an outcome distance. The primary analysis compares the rank correlation (Spearman) between $d_{\text{combined}}$ and $d_Y$ with that of baseline representations:

| ID | Baseline | Idea |
|---|---|---|
| B1 | Unweighted structural | Count how many of the three factors differ. |
| B2 | Learned structural | Weighted count, weights fitted on separate calibration tasks. |
| B3 | Textual | Distance between text embeddings of the harness specifications (the YAML files). |
| B4 | Few-shot evaluation | Outcome distance on a small separate set of tasks. |

**B2 is the critical comparison.** If one factor matters much more than others, a fingerprint "wins" against an unweighted count simply by discovering that. B2 already knows the weights, so the fingerprint only beats B2 if it captures something the configuration does not reveal.

### 3.4 What makes the hypothesis testable

This requirement was not explicit in the README; it emerged from the iterations and is central to everything that follows.

**If outcomes are determined by a single binary factor, the test is uninformative.** Suppose every harness with setting $x = 1$ solves every task and every harness with $x = 0$ solves none. Then $d_Y(H_i, H_j) = 1$ if $x_i \neq x_j$ and $0$ otherwise. Any distance that is larger for pairs differing in $x$ achieves the maximal possible rank correlation, and B2 (which can put all weight on $x$) does exactly that. The fingerprint cannot beat B2, and it cannot lose to it either. The hypothesis is neither supported nor refuted.

More generally, B2 is a weighted sum of per-factor differences, $d_{B2}^2 = \sum_k w_k\,|\delta_k|$ with $\delta_k = x_{ik} - x_{jk} \in \{-1, 0, 1\}$. **An earlier version of this report claimed that B2 can represent any outcome geometry that is additive across factors. That is wrong** (pointed out in an external review). Suppose the success profiles over tasks are exactly additive, $q_i = \mu + \sum_k x_{ik} v_k$, where $v_k \in \mathbb{R}^T$ is factor $k$'s *effect profile* (how much it changes success on each task). Then

$$
T \cdot d_Y^2(H_i, H_j) = \Big\| \sum_k \delta_k v_k \Big\|^2 = \sum_k \delta_k^2 \|v_k\|^2 \;+\; 2 \sum_{k<l} \delta_k \delta_l \,\langle v_k, v_l \rangle .
$$

B2 captures the first sum. The second, the **cross terms**, depends on the *signs* of the differences: a pair that differs in two factors in the same direction (e.g. `H000` vs. `H110`) and a pair that differs in the same two factors in opposite directions (`H010` vs. `H100`) get the same B2 distance, but their squared outcome distances differ by $4\langle v_M, v_I\rangle / T$. Example with two tasks: $v_M = (1, 1)$, $v_I = (0, 1)$ gives $\|v_M + v_I\|^2 = 5$ but $\|v_M - v_I\|^2 = 1$. So additive effects give a non-additive distance whenever the effect profiles are **not orthogonal**. (In addition, success probabilities are bounded by 0 and 1, which breaks additivity on its own.)

This strengthens the case for a geometric representation: a harness modification is better described by an **effect vector** than by a scalar weight, and distances depend on how such vectors are oriented relative to each other. It also suggests a stronger structural baseline than B2: estimate the Gram matrix $G_{kl} = \langle v_k, v_l\rangle$ on calibration tasks and use $d^2 = \delta^\top G \delta$. Whether to add this baseline is an open protocol decision (see [protocol.md](protocol.md)).

The fingerprint can therefore show added value when outcomes depend on harnesses in ways that a scalar weight per factor cannot represent: **non-orthogonal effect profiles**, **interactions** between factors (e.g. an instruction whose effect depends on the memory setting), and **crossing effects** (setting A better on some tasks, setting B on others). A single crossing effect is not sufficient; what matters is how the effect profiles of different factors relate to each other.

**Requirements on the task pool and harness panel**, therefore:

1. Tasks on which harnesses succeed *sometimes* (not always, not never).
2. Factors that each change outcomes, without any of them being an on/off switch.
3. Tasks on which *different* factors, or different directions of the same factor, matter.

Iterations 01–03 are, in effect, a search for a task pool and harness panel that satisfy these requirements, chosen **only by outcomes**, never by looking at fingerprints, so that the final test is not rigged.

---

## 4. The experimental system as built

### 4.1 Environment: Mini Data Agent

A procedurally generated, read-only SQLite database. The agent has four tools:

| Code | Tool | What it does |
|---|---|---|
| 1 | `list_tables()` | Names of all tables. |
| 2 | `inspect_schema(table)` | Columns and types of one table. |
| 3 | `execute_sql(query)` | Runs one read-only query; shows up to 10 rows or the raw error. |
| 4 | `submit_result()` | Submits the result of the most recent successful query and ends the episode. |

Read-only access is enforced three ways: `PRAGMA query_only`, an SQLite authorizer that only allows reads, and a time limit per query. An episode ends at submission or after **12 tool calls**. Arguments are limited to 128 generated tokens.

**Grading** is deterministic: the submitted table must match the result of a hidden reference query (columns compared by position, row multiplicity respected, row order only where the task requires it, numbers compared after rounding to 6 decimals). There is no LLM judge, and the agent never sees whether it was right.

### 4.2 Task templates

A **template** is a kind of question with a data generator and a reference query; a **seed** picks one concrete database. Nine templates exist:

| Template | Question (short) | Difficulty element | Introduced |
|---|---|---|---|
| `revenue_per_customer` | Total revenue per customer_id | One-table aggregation | 00 |
| `revenue_by_name` | Total revenue per customer *name* | Join | 02 |
| `frequent_customers` | Customers with more than N orders | `HAVING` | 02 |
| `top_customers` | Top 3 by revenue, highest first | Ordering matters | 02 |
| `revenue_including_inactive` | Revenue per customer incl. those without orders (0) | `LEFT JOIN` + `COALESCE` | 02 |
| `revenue_from_items` | Revenue = quantity × unit price over order items | Three tables, bridge table | 02 |
| `revenue_from_items_lineno` | Same, `order_items.id` renamed `line_no` | Twin (one change) | 02b |
| `revenue_in_eur` | Revenue in EUR via an exchange-rate table | Lookup + arithmetic | 02b |
| `shipped_revenue` | Revenue from shipped orders; status ids in a lookup table | Lookup of a code | 02b |

Generators enforce constraints so that typical wrong queries produce a *different* table (e.g. `frequent_customers` picks N equal to some customer's order count, so `>=` instead of `>` changes the answer; `shipped_revenue` never gives "shipped" id 1 and shuffles ids per seed).

### 4.3 Harnesses as data

Each harness is **one YAML file** containing every text and setting the model's input depends on: the protocol description, the instructions, how history is rendered and how much of it is shown, how errors are rendered (with the full rule list for structured error categories and hints), and the action protocol. `src/harness_lab/harness.py` is an **interpreter** with no texts or settings of its own. A harness is exactly defined by (YAML file, interpreter commit); every result records the YAML's SHA-256 hash and the commit.

The study panel has eight harnesses, a full factorial of three binary factors:

| Factor | Level 0 | Level 1 |
|---|---|---|
| **M**emory | Latest step only (window of size 1) | Full history |
| **I**nstructions | *"Choose the next tool call that helps you answer the question."* | A three-step strategy: inspect, query, check; *"Never guess column names."* |
| **F**eedback | Raw error: `ERROR: no such column: revenue` | Category + hint: `ERROR [UNKNOWN_COLUMN]: ...` / `Hint: The column revenue does not exist ...` |

Named `H{M}{I}{F}`, e.g. `H101` = full memory, generic instructions, structured feedback.

### 4.4 Measuring the policy

**Two-stage action protocol.** At every step the prompt ends with `Action: `. Stage 1: the next token must be one of the codes `1`–`4`. Stage 2 (only for tools with arguments): the prompt continues with the chosen code and `\nTable:` or `\nSQL:`, and the model generates the argument until its end-of-turn token.

**Exact probabilities.** For stage 1 we read the logits of the four code tokens directly from one forward pass and normalize them (temperature 1.0). Before each measurement the code verifies that each code is a single, distinct token *in that exact context* (tokenizers can merge characters across boundaries). We also record the **action mass**: the share of the full-vocabulary probability that falls on the four codes. It has been 100 % in every measurement, so the model always "means" one of the tools.

**Thinking disabled.** Qwen3 can produce hidden reasoning before answering. The chat template is applied with `enable_thinking=False`, which inserts an empty `<think></think>` block, and the action is read at the very next token, so no reasoning sequence is generated before tool selection.

**Episodes** sample the tool from the stage-1 distribution with a seeded random generator and generate arguments with seeded sampling at temperature 1.0.

### 4.5 Reproducibility

- Model: `mlx-community/Qwen3-4B-4bit`, revision pinned in `configs/model.json`; inference with MLX on a 16 GB M1 MacBook Pro.
- Every run folder contains the model config, harness hashes, code commit and whether the working tree was clean, the full event history of every step, all tool probabilities, every generated argument and token counts. All runs in iterations 01–02b recorded a clean working tree.
- No personal information or local paths in results (one leak was found and fixed before the first commit).

---

## 5. How we work: iterations, pre-registration and tests

### 5.1 The iteration process

Each iteration is one file with a fixed structure: concepts explained from scratch, why the iteration is needed, precise questions, an **outcome table written before running** (each possible outcome → what it means → what we do next, with numeric thresholds), the exact command, and what the iteration will *not* be able to conclude. After the run, only the Result and Decision sections are filled in.

**Pre-registration via git.** From iteration 02 onwards, the plan, templates and tests were committed **before** the run (`6c20ad2`, `656de66`), and each run records that commit. The git history therefore shows that the decision rules existed before the results.

**Rules that shaped decisions:**
- One change at a time (including for tasks: the twin template in 02b changes exactly one column name).
- Observations are not conclusions: an unexpected pattern becomes a question in a later iteration.
- Tasks are selected by outcomes only, never by fingerprints.
- Development seeds only (≥ 1000); calibration and test splits untouched.

### 5.2 Tests, and tests of the tests

571 automated tests, all passing. The important ones:

| Test | What it guarantees |
|---|---|
| Golden prompt snapshot (144 cases) | The YAML-based harnesses produce exactly, character for character, the prompts of the original Python implementation, across all 11 error categories and all history lengths. |
| Fixed fields | The eight study harnesses differ *only* in the three factor fields. |
| Validation | Malformed YAML (missing/unknown keys, invalid values, bad regex, duplicate codes) is rejected, never silently defaulted. |
| Template correctness | For every template and 44 seeds: the reference query matches an answer computed independently in Python. |
| Wrong queries graded wrong | For every template and 44 seeds: typical mistakes (inner instead of left join, missing `ORDER BY`, `>=` for `>`, no currency conversion, wrong status id, ...) are graded as failures. |
| Data pinning | `revenue_per_customer` and `revenue_from_items` generate exactly the data used in earlier iterations (SHA-256 digests); the twin template shares its data exactly. |
| Read-only database | Writes, DDL and `ATTACH` are refused. |

**Mutation checks** (deliberately breaking something to confirm a test catches it): changing one character in one harness's instructions failed the golden test; changing a fixed text in one harness failed the fixed-fields test; disabling row-order checking failed all 44 `top_customers` cases; setting all exchange rates to 1.0 failed all 44 currency cases. Each was restored afterwards.

**End-to-end equality.** After the YAML refactoring, the first milestone was rerun with the real model: tool logits and SQL log probabilities differed from the pre-refactoring run by exactly 0.

---

## 6. Results, iteration by iteration

### 6.1 Iteration 00: does the pipeline work? (documented afterwards)

One probe, two harnesses. The probe: the agent has listed tables, inspected `orders`, and run `SUM(revenue)`, which failed with `no such column: revenue`.

| | `H000` (latest step, generic, raw) | `H111` (full, strategy, structured) |
|---|---|---|
| Next tool | `inspect_schema` 100 % | `execute_sql` 100 % |
| SQL candidate log probabilities: correct / repeats error / `COUNT` | −2.7 / −9.5 / −42.2 | −0.0 / −25.0 / −31.1 |
| Normalized probability of correct candidate | 0.999 | 1.000 |

$d_{\text{tool}} = 1.000$, $d_{\text{arg}} = 0.024$ (one probe, illustration only). All three technical questions answered yes. Two observations became later questions: tool choice was saturated (0 % / 100 %), and `H000` looped in full episodes.

### 6.2 Iteration 00b: the harness as a YAML file (refactoring)

Question: do YAML-defined harnesses give the model exactly the same text as the original code? Answer: yes, in all 144 golden cases and end-to-end with the real model (difference 0). One bug was found during the refactoring: a YAML comment placed after a text block becomes part of the text; caught before anything ran.

### 6.3 Iteration 01: is the task appropriately hard, and is short memory an on/off switch?

8 harnesses × 4 seeds of `revenue_per_customer`.

| | Successful |
|---|---|
| Latest step only (M = 0) | **0 of 16**, all ran out of calls |
| Full memory (M = 1) | **16 of 16** |

Both landed in the pre-registered cell "first harder tasks, then memory window".

All 16 full-memory episodes were **identical**: the same 5 steps and the same SQL, character for character, across four harnesses and four databases. Short memory looped in two ways, decided by the instructions: generic instructions invented a table `transactions` that does not exist; strategy instructions never guessed and simply relisted tables for 12 calls. Neither ever inspected `orders`: after inspecting `customers` the agent had forgotten `orders` existed.

### 6.4 Iteration 02: five harder templates

Full-memory harnesses only (short memory cannot succeed). 5 templates × 4 harnesses × 4 seeds.

| Template | Successful (of 16) |
|---|---|
| `revenue_by_name` (join) | 16 |
| `frequent_customers` (`HAVING`) | 16 |
| `top_customers` (ordering) | 16 |
| `revenue_including_inactive` (`LEFT JOIN`) | 16 |
| `revenue_from_items` (three tables) | **8**: generic 8 of 8, strategy **0 of 8** |

The model handles individual SQL constructs well. On `revenue_from_items`, the two instruction settings failed and succeeded in opposite ways:

```text
Generic:   list_tables > inspect(order_items) > execute_sql(... customer_id ... FROM order_items)
             -> ERROR: no such column: customer_id
           > inspect(order_items) > inspect(orders) > execute_sql(correct join) > submit       SUCCESS

Strategy:  list_tables > inspect(order_items) > inspect(customers)
           > execute_sql(... customers JOIN order_items ON customers.id = order_items.id ...)
           > submit                                                                              WRONG
```

The strategy harness joined customer ids to *item* ids: meaningless, but valid SQL, so no error. The generic harness succeeded *because* its first guess failed and the error made it look further.

### 6.5 Iteration 02b: why did the strategy fail, and is there a task where it wins?

Four templates × 4 harnesses × 4 new seeds. Designed around five open questions, each with pre-registered consequences:

| Question | Answer | Evidence |
|---|---|---|
| U1. Does the split replicate? | **Yes** | `revenue_from_items` on new seeds: generic 8/8, strategy 0/8, identical transcripts. |
| U2. Does making the wrong join an error rescue the strategy? | **No** | Twin with `line_no` instead of `id`: the strategy wrote `customers.id = order_items.line_no`, a *different* silent wrong join. It joins customers to the first column of `order_items`, whatever it is called. |
| U3. Is there a task where the strategy wins? | **Yes** | `shipped_revenue`: strategy 8/8, generic 2/8. The generic harness guessed `status_id IN (1, 2)` without looking up the codes; the strategy harness inspected `order_statuses` and filtered on `name = 'shipped'`. |
| U4. Does error feedback ever matter? | **No** | Identical outcomes for F = 0 and F = 1 on every template and seed. |
| U5. Do seeds produce different outcomes? | **Only via the data** | Generic on `shipped_revenue` succeeded on one seed, where "shipped" has id 2 and no order has status 1, so the same guess happened to be right. Behavior was identical on all seeds. |

`revenue_in_eur` was solved by every harness.

**Usable templates (succeed sometimes):** `revenue_from_items` and `shipped_revenue`, with a crossing effect between instruction settings.

---

## 7. Synthesis: what we have learned

### 7.1 The model is close to deterministic

Over all 1,118 tool decisions: the top tool had probability > 0.99 in **91.3 %** and > 0.9 in **97.9 %** of decisions. With full memory on the easy templates it was 100 %; the lowest share was 81 % on `revenue_from_items`. Same harness + same template ⇒ (almost always) the same transcript; SQL sampled at temperature 1.0 often came out character-for-character identical across episodes.

Consequences:
- **Repetitions are almost worthless.** The README's pilot plans 4 repetitions per task and harness, and a split-half estimator to correct noise. With deterministic behavior both halves agree and repetitions add nothing.
- **Seeds of a template mostly do not count as separate tasks.** 42 of 44 harness × template cells so far were all-or-nothing across 4 seeds. The exception came from data, not behavior.
- Both distances degenerate, see section 8.1.

### 7.2 Difficulty lies in discovering how tables relate, not in SQL syntax

The model solved joins, `HAVING`, ordering, `LEFT JOIN` + `COALESCE` and currency conversion every time. It failed only when it had to **discover a relationship** it could not see: a bridge table (`orders` between customers and items) or the meaning of a code (`status_id`).

### 7.3 Silent mistakes are the failure mode; loud mistakes help

Every full-memory failure was a valid query with a wrong meaning, submitted without any check. Every error (loud mistake) was recovered from, and in `revenue_from_items` an early error was the very thing that led to success. Renaming a column to make one particular silent mistake loud did not help: the agent produced another silent mistake. **The agent commits to how tables relate before it has seen the bridging information, then writes whatever join fits.**

### 7.4 Instructions produce a crossing effect

| Successes of 4, full memory | `revenue_from_items` | `shipped_revenue` |
|---|---|---|
| Generic instructions | 4 | 1 |
| Strategy instructions | 0 | 4 |

"Inspect first" helps when the missing information sits in a table the agent would otherwise not look at (status codes). It hurts when inspecting first leads the agent to commit to a join before it has found the bridge table, whereas guessing first produces an error that triggers further exploration. Neither setting is better overall.

### 7.5 Error feedback has no lever on these tasks

F acts only on errors. Errors were rare, informative already in raw form (`no such column: customer_id`), and recovered from either way. The mistakes that mattered produced no error, so F never had anything to act on. In 176 episodes over 9 templates, F never changed an outcome.

### 7.6 Memory, in its current form, is a cliff

With the latest step only, the agent cannot remember which tables exist and loops until the call limit (0 of 16). With full memory it succeeds wherever the task allows. There is no middle ground yet.

### 7.7 Behavior can differ while outcomes do not

Under short memory, the instructions clearly changed what the agent did (inventing a `transactions` table vs. not guessing), but both always failed. On the easy templates, harnesses sometimes wrote different SQL (e.g. `LEFT JOIN` vs. `JOIN` on `frequent_customers`) with identical outcomes. Behavioral differences that do not show up in outcomes are exactly the cases where a fingerprint could mislead: a fingerprint distance above zero with an outcome distance of zero.

---

## 8. What this means for the theory

### 8.1 Under determinism, both distances become counting

If every probe distribution is one-hot (the model puts all probability on one tool), $\sqrt{p}$ is the same one-hot vector, and the per-probe Hellinger distance is 0 if the two harnesses choose the same tool and 1 otherwise. Then

$$
d_{\text{tool}}^2 = \frac{1}{J} \, \#\{\, j : \text{the harnesses choose different tools at probe } j \,\}.
$$

Likewise, if every $q_i(t) \in \{0, 1\}$,

$$
d_Y^2 = \frac{1}{T} \, \#\{\, t : \text{exactly one of the two harnesses solves task } t \,\}.
$$

The smooth geometry of the README reduces to **Hamming geometry**: the hypothesis becomes "the share of probes on which two harnesses decide differently predicts the share of tasks on which they succeed differently". That is still a meaningful and testable statement. But:

- the resolution of $d_{\text{tool}}$ is limited by the number of probes ($J = 24$ gives at most 25 distinct values), and of $d_Y$ by the number of *effectively distinct* tasks, which is closer to the number of templates than to the number of seeds;
- the argument-level distribution (normalized over 3 candidates) was already 0.999 vs. 1.000 in iteration 00, so $d_{\text{arg}}$ may carry almost no signal unless raw or length-normalized log probabilities are used, which the README lists as a sensitivity analysis.

Whether to accept the counting interpretation, use more probes and templates, or deliberately soften the policy (e.g. a higher action temperature) is an open design decision (section 10).

### 8.2 Current outcome geometry

Using the two usable templates and the full-memory harnesses (successes of 4 per template):

| Pair | Differ in | $d_Y$ |
|---|---|---|
| H100 – H101 | F | 0.000 |
| H110 – H111 | F | 0.000 |
| H100 – H110 | I | 0.884 |

So far $d_Y$ is a function of the instruction setting alone among full-memory harnesses, plus a hard split by memory. In the language of section 3.4, with only one factor changing outcomes among these harnesses there are no cross terms, so B2 would match any fingerprint. What has changed since iteration 01 is that the instruction factor's effect is now a **pattern** across tasks rather than a ranking. Once more than one factor changes outcomes, the orientation of their effect profiles relative to each other (cross terms) and interactions between factors determine the geometry, and that is where a fingerprint could add value.

### 8.3 Behavior is richer than outcome, which cuts both ways

Iterations 01 and 02 show behavioral differences without outcome differences (section 7.7). For the hypothesis that is a risk (false "distance") and an opportunity: on harder tasks, the same behavioral difference may start to matter. Whether it does is exactly what the final test measures, and it is why tasks must be selected by outcome spread alone.

---

## 9. Threats to validity and open problems

| Issue | Why it matters | Status |
|---|---|---|
| Near-deterministic policy | Repetitions add nothing; distances degenerate to counts; few distinct outcome values. | Open; needs its own iteration before the pilot. |
| Few usable templates (2) | $d_Y$ over 2 effective tasks has very low resolution. The README pilot's "12 tasks" must mean ~12 templates. | Open; more templates needed, designed around relationship discovery. |
| Dead F factor | Pairs differing only in F always have $d_Y = 0$; a quarter of the panel's structure is uninformative. | Planned redesign after iteration 03. |
| Memory cliff | Pairs differing in M are dominated by a hard split. | Iteration 03. |
| Small samples | 4 seeds per template; 2 harnesses per setting. | Accepted for development decisions; the pilot will be sized from this variability. |
| One model, one domain | Findings (e.g. silent joins) may be specific to Qwen3 4B and to SQL. | Out of scope for Study 01; noted in the README's scope. |
| Constrained protocol | Single-token action codes and a separate argument stage differ from native tool calling. | By design (exact probabilities); conclusions are conditional on it. |
| Cross-iteration comparisons | E.g. iteration 03 compares window sizes with full-memory results from earlier seeds. | Acceptable given determinism; weaker than same-batch comparisons. |
| Lucky successes | A guess that is right by coincidence of the data (`shipped_revenue`, seed 1201). | Decide in the pilot design whether templates should allow this. |

---

## 10. Plan ahead

*Revised after an external review; the binding decisions are logged in [protocol.md](protocol.md).*

The SQL agent is an instrument, not the goal. Calibration is therefore capped (protocol decision P4): **at most two more calibration iterations, then freeze and measure the geometry**, even if calibration is imperfect.

1. **Design and commit the held-out test templates** (P1), before iteration 03 runs. Entire templates, drawn from a written list of task structures, never run during development, never excluded because of results.
2. **Iteration 03: memory window** ([plan](iterations/03_memory_window.md)). Window sizes 1–4 on development templates; adopt the smallest size with 5–13 of 24 successes.
3. **Iteration 04: replace error feedback with a verification step before submission.** Every full-memory failure so far was a silent mistake, which error feedback cannot act on. Extra model calls count towards compute (P5), and the verification decision must be representable in the probes.
4. **Freeze the protocol**, including the open decisions in protocol.md: a stronger structural baseline using the Gram matrix of effect profiles (O-A), test template list (O-B), calibration tasks (O-C), replicates (O-D).
5. **First geometry experiment:** probe bank, fingerprints, distance matrices, predictive test on the held-out templates.

Temperature stays at 1.0 (P2): a near-deterministic policy gives a discrete behavioral space, which is still a valid space to study. Compute goes to distinct task structures rather than identical repetitions (P3).

---

## Addendum (2026-12-05): iterations 03–04 and preparing the freeze

*Added after the sections above were written; those sections describe the state after iteration 02b.*

**Iteration 03 (memory window).** The header text alone was the switch: with only the wording of the short-memory header changed, the latest-step-only agent went from 0 of 16 to 8 of 8 on the easy task. A probe on the same history shows a decision moving from probability 1.0 to 0.0. Window sizes 1–3 gave the same result (9 of 24); full memory 17 of 24. The instruction crossing effect disappears under a short window, and the strategy harness did better with a 4-step window than with full memory. Adopted: window 1 with the new header as the low memory level.

**Iteration 04 (check reminder).** A sentence asking the agent to check its result before submitting changed outcomes in 6 of 24 harness comparisons (3 better, all with short memory; 3 worse, all with full memory), but the agent never once ran a second query after a successful one. The reminder perturbs decisions, it does not verify. It replaced error feedback as factor F, giving **study panel v2**. Across six development templates, all 28 pairs of the candidate panel differ in outcomes, and the outcome geometry is clearly not additive in the factors (a pair differing in all three factors is closer than one differing only in memory).

**What this adds to the theory.** Sections 3.4 and 8 asked for outcome geometries that a weighted count of factor differences cannot represent; panel v2 has one on development data. But iterations 03 and 04 also show *why*: a nearly deterministic model turns small text changes into all-or-nothing decision changes, which then redirect whole episodes (observations O13, O15). That is both the opportunity for a fingerprint (it measures exactly such decision flips) and the main risk (the flips that matter happen at states of the test tasks, not at the probe states).

**Policy fingerprints cannot see control flow** (iteration 04, protocol P7): a harness change that alters what happens after an action, rather than what the model reads, has fingerprint distance 0 by construction. Study 01 therefore varies only prompt-level factors.

**Freeze preparation.** Twelve held-out test templates were designed and committed before iteration 03 (P1, P6) and have never been run. The probe bank (24 probes, 12 with SQL candidates) was frozen before any fingerprint was measured (P8). The analysis plan, including how the primary result will be read, is written down (P9). Fingerprints of panel v2 have been measured (480 forward passes, 18 minutes). Feasibility observations, reported but **not acted on** (the bank is frozen):
- tool choice is saturated in 94 % of measurements (top probability > 0.99);
- on 14 of 24 probes all eight harnesses choose the same most likely tool, so these probes contribute (almost) nothing to distances; in particular, after a silent mistake, nearly every harness submits;
- the argument level does discriminate on the memory probes: with short memory the model prefers the candidate that repeats a known error, with full memory the correct one.

A dry run of the complete analysis on development data worked end to end; its numbers are in-sample and meaningless as evidence.

---

## Addendum (2026-12-11): the final test

Full results: [final_test.md](final_test.md).

- **Pre-registered primary result.** On the 12 held-out templates (384 episodes), the bank v1 fingerprint ranks harness pairs by outcome distance with Spearman +0.891; the learned structural baseline B2 reaches +0.771. M3 − B2 = +0.121, 95 % CI [+0.033, +0.178]: the "support" row of the reading table (pilot level, this panel only). The few-shot baseline B4, built from 96 calibration episodes at more than twice the fingerprint's compute, reaches only +0.241.
- **Where the advantage comes from.** Held-out outcomes split by memory (Spearman 0.87 with "differs in memory"). Both the fingerprint and B2 put every memory-differing pair above every same-memory pair, so the memory split does not separate them. The difference is the order within the groups: among the 16 cross-memory pairs the fingerprint orders outcome distances (+0.71) where B2 (+0.02) and B4 (−0.65) do not. (Corrected the same night: a first version said the fingerprint won by weighting memory more; in rank terms that is wrong.)
- **Bank v2 (iteration 05, fixed before reading test outcomes).** Probes placed where the panel diverged on calibration templates separate the panel far better (4/30 saturated) but predict worse than bank v1 (−0.090, CI [−0.140, −0.027]). Discriminating a panel on particular tasks is not the same as predicting it on new ones.
- **What this changes in section 8.** Section 8.3 warned that behavior is richer than outcome "which cuts both ways": the richness that transfers is in generic situations (bank v1), not in task-specific decisions (bank v2, B4).
- **Open.** Whether the within-group signal replicates on fresh templates (iteration 06).

## Addendum (2026-12-11, morning): the replication did not replicate

Full results: [iteration 06](iterations/06_replication.md).

- On twelve fresh templates, with the same frozen fingerprints and panel, every representation correlates about +0.3 with the outcome distances (M3 +0.300, B2r +0.310, B4r +0.230). M3 − B2r = −0.010, 95 % CI [−0.278, +0.129]: not replicated. The within-memory-group signal of the final test (+0.71) shrank to +0.19.
- **The bottleneck is the target, not (only) the fingerprint.** The outcome distance between two harnesses depends strongly on which templates are drawn: the final-test and replication geometries agree at only 0.22, and two random halves of the replication templates at 0.18. Section 8.1 predicted that near-determinism turns outcome distances into counting of all-or-nothing flips; this shows the consequence: with 12 templates the count is dominated by which few templates happen to flip.
- **Revised reading of the final test.** It remains a pre-registered pilot-level support, but one that did not replicate; it was obtained on a template set where one factor (memory) dominated the outcomes, which made the outcome geometry unusually stable (two halves agreed at 0.58).
- **How many templates are needed (exploratory, from the 24 templates now run).** Drawing two disjoint sets of k templates and comparing their outcome geometries: k = 2 agree at 0.15, k = 6 at 0.35, k = 12 at 0.53. Extrapolating with the Spearman–Brown formula, every k gives the same answer: about **45 templates** per set for agreement 0.8 and about **100** for 0.9. Seeds add little: 88 % of harness × template cells are all-or-nothing over four seeds, so one seed per template is nearly as informative as four (P3). At one seed, 45 templates × 8 harnesses = 360 episodes, about the cost of the final test.
- **Consequence for the research question.** "Does a fingerprint predict outcome distances on unseen tasks?" can only be answered once the outcome distances are themselves reliable. The next step is a reliability analysis of $d_Y$: how many templates are needed for two independent halves to agree well, followed by a comparison of representations on that many templates.

## Addendum (2026-12-12): a reliable test on real-world tasks

Iteration 07 replaced the short template sets with 400 public Spider questions over 40 real-world databases that our harnesses and probes had never seen (one database = one task family, ten questions each, one episode per harness and question: 3,200 episodes, 0 errors). The reliability gate passed: two random halves of 20 databases agree at 0.87 on the outcome distances, 0.93 when stepped up to all 40 (threshold 0.8).

On this target the fingerprint ranks the 28 harness pairs at Spearman +0.85 (95 % CI [+0.31, +0.91]), the learned configuration baseline B2c at +0.76, and the few-shot baseline (outcomes on the 24 earlier templates) at +0.87. The primary contrast M3 − B2c is +0.09, CI [−0.09, +0.24]: no detectable advantage. Bank v2 is worse than bank v1 again (−0.09, CI [−0.16, −0.02]). Memory still dominates the outcomes (+14 points), less than on our own templates (+38 final test, +23 replication).

Reading: the fingerprint transfers to unseen real-world domains, and the final test's numbers (+0.89 vs +0.77) return once the target is reliable, which supports the explanation of iteration 06. But in a panel where one setting explains most outcome differences, the configuration already captures most of what there is to predict. Separating behavior from configuration needs a more varied panel. Details: [iteration 07](iterations/07_spider.md).

## 11. Appendix

### 11.1 Iterations and commits

| Iteration | Plan committed before run | Result commit | Episodes |
|---|---|---|---|
| 00 milestone | (documented afterwards) | `1f3f7ff` | 6 |
| 00b YAML refactor | n/a (refactoring) | `1f3f7ff` | 0 new (rerun of milestone) |
| 01 memory and difficulty | no (process adopted during this iteration) | `2b5d58a` | 32 |
| 02 harder tasks | `6c20ad2` | `4719261` | 80 |
| 02b why strategy failed | `656de66` | `5f88331` | 64 |

### 11.2 Reproducing a run

```bash
uv sync
uv run pytest
uv run python studies/01_geometry/run_episodes.py --name <name> \
    --template <template> --task-seeds <seeds> --harnesses <H...> --reps 1
```

Make sure no other program holds a model in GPU memory (`ollama ps` must be empty).

### 11.3 Where things are

| Path | Contents |
|---|---|
| `src/harness_lab/environment.py` | Database, tools, templates, evaluator |
| `src/harness_lab/harness.py` | YAML interpreter |
| `src/harness_lab/model.py` | Action probabilities, candidate scoring, generation |
| `src/harness_lab/probes.py` | Probe measurement, fingerprints, Hellinger distance |
| `src/harness_lab/evaluation.py` | Full episodes |
| `studies/01_geometry/configs/harnesses_v1/` | The eight harnesses used in iterations 00–02b (panel v1; the current panel v2 is described in iteration 04) |
| `studies/01_geometry/iterations/` | Pre-registered plans and results |
| `studies/01_geometry/results/` | Raw data of every run |
| `tests/` | Tests, including the golden prompt snapshot |

### 11.4 Glossary

| Term | Meaning |
|---|---|
| Harness | Everything around the model that decides what it reads and how its answer becomes an action. |
| Factor | One harness setting varied in the study (M, I, F). |
| Episode | One attempt at a task, until submission or 12 calls. |
| Template / seed | Kind of question / number that picks one concrete database. |
| Probe | A frozen situation; we read out the next tool distribution. |
| Fingerprint | All probe distributions of a harness, square-rooted and stacked. |
| Hellinger distance | Distance between probability distributions, 0 (identical) to 1 (disjoint). |
| $d_Y$ | Outcome distance: how differently two harnesses succeed, task by task. |
| Saturation | A distribution with (almost) all probability on one option. |
| Silent / loud mistake | A wrong query that runs / that produces an error. |
| Crossing effect | Setting A better on some tasks, setting B on others. |
| Twin template | A copy of a template with one deliberate change and identical data. |
| Pre-registration | Writing down, and committing, what each outcome will mean before running. |
