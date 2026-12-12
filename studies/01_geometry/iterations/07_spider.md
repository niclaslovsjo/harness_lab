# Iteration 07: A reliable test on real-world tasks (Spider)

**Status:** Done (2026-12-12). Gate passed (0.93); fingerprint predicts (+0.85) but not detectably better than the configuration (+0.09, CI [−0.09, +0.24]). Approved by the project owner on 2026-12-11 ("we can run the long one", with Spider as the task source), on the condition that everything is tested before the long run. Written and committed before any harness is run on the main split ([protocol P13](../protocol.md)).

---

## Part 1. Concepts

### Why another test

Iteration 06 showed that twelve task templates are too few: the answer we want to predict, "how differently do two harnesses succeed?", changed a lot with the choice of templates (two halves of six agreed at only 0.18). From the 24 templates run so far, about 45 or more independent tasks are needed for two independent halves to agree at 0.8 ([progress report](../progress_report.md), section 10). This iteration builds that reliable yardstick and then repeats the comparison.

### Spider

**Spider** (Yu et al., 2018, licence CC BY-SA 4.0) is a public collection of natural-language database questions with correct ("gold") SQL queries, over 200 small real-world SQLite databases (concerts, pets, flights, ...). Its public test part has 2,147 questions over 40 databases that are not in its training part. We use it because it gives hundreds of varied tasks at once, written by other people, so their choice is not influenced by what we know about our harnesses.

Example task: *"List the writers who have written more than one book."* Gold: `SELECT Writer FROM book GROUP BY Writer HAVING COUNT(*) > 1`.

The data is downloaded by `fetch_spider.sh` (checksum-verified) and not stored in this repository; only question indices are (`spider_tasks.json`).

### How Spider maps onto the study

- **One Spider database = one task family** (what a template was before). **One question = one task instance.** Questions from the same database share tables and style, so they are not fully independent; the bootstrap therefore resamples whole databases.
- **One episode per harness and question** (one seed). Outcomes are almost always all-or-nothing, so repeated seeds add little (iteration 06 diagnostic: 88 % of cells all-or-nothing).
- The split-half outcome distance $d_Y^2$ (P9) works unchanged: the first and second half of each database's questions are two independent halves.

### Grading

The agent's submitted table must equal the gold result: same rows (as a multiset; in order if the gold query sorts at top level), and, as in Spider's own execution match, **the columns may come in any order**. Our own templates keep strict column order.

### Which questions are allowed (fixed before any run)

A question is used only if, in our environment and without any harness or model:
1. its gold query runs (read-only, within 2 s, at most 1,000 rows);
2. the gold result is not empty and not all NULL;
3. the gold result does not depend on row order: it is identical on a copy of the database with every table's rows reversed (this catches, e.g., `ORDER BY ... LIMIT 1` with a tie, where the "correct" answer would be arbitrary);
4. it is the first question with its gold query in that database (Spider often asks the same query twice in different words; the duplicates are dropped).

On the main split this leaves 1,077 of 2,147 questions, at least 13 in each of the 40 databases. **Known limitation:** some Spider gold queries are simply wrong (e.g. a join condition `T2.actid = T2.actid`). No harness can solve those; they make the yardstick a little less efficient but do not favour any harness.

### Pilot and main run

- **Pilot** (shakedown, *never evidence*): 12 databases from Spider's *training* part (disjoint from the main databases) × 2 questions × 8 harnesses = 192 episodes. It checks the whole chain (runner, grading, resume, analysis), measures time per episode, and checks that the tasks are not trivially easy or impossible.
- **Main run:** all 40 test databases × k questions × 8 harnesses. k is set by the pilot's speed alone, by the rule below, never by its outcomes.

---

## Part 2. Why this iteration is needed

Without a reliable outcome target, neither "yes" nor "no" to the research question can be read from a test (iteration 06). This is the smallest study that can give a readable answer for the current panel. It is also a harder test than before: the fingerprints were measured on our own small shop/staff databases, and Spider's databases are different domains.

---

## Part 3. Pilot (go/no-go checks before the main run)

| Check | Pass | If it fails |
|---|---|---|
| P-a Errors | No episode ends in a runner error | Fix the cause, re-run the pilot |
| P-b Not trivial | At least 10 % of pilot questions split the harnesses (some succeed, some fail) | Stop: Spider is too easy or too hard for this panel; report and rethink |
| P-c Pipeline | `analyze_spider.py --pilot` runs end to end | Fix, re-run the analysis |
| P-d Speed | Mean episode time measured | Sets k (rule below) |

**Rule for k (fixed now):** k is the largest even number from {4, 6, 8, 10, 12} for which `1.15 × (mean pilot seconds per episode) × 8 × 40 × k` is at most 20 hours. (12 is the maximum because the smallest database has 13 eligible questions.)

The pilot outcomes are not used for anything else, and the pilot databases do not appear in the main run.

---

## Part 4. Questions (main run)

- **Q7.0 (gate).** Is the Spider outcome geometry reliable? Split the 40 databases at random into two halves of 20 (1,000 splits, seed 0), compute the plug-in outcome distances for the 28 harness pairs in each half, take the mean Spearman between halves, and step it up to all 40 databases with Spearman–Brown, $2r/(1+r)$. **Threshold: 0.8.**
- **Q7.1 (primary).** Spearman(M3, $d_Y^2$) − Spearman(B2c, $d_Y^2$), family bootstrap over databases (P9: 2,000 resamples, seed 0).
- **Q7.2.** Does the fingerprint predict at all on Spider? Spearman(M3, $d_Y^2$) with a bootstrap 95 % CI.
- **Q7.3.** M3 − B4c (few-shot from the 24 held-out templates already run).
- **Q7.4.** M3v2 − M3 (bank v2 against bank v1, third time).
- **Q7.5.** Spearman of M3 and B2c with $d_Y^2$ within the 16 cross-memory pairs (descriptive).

Representations: M3 and M3v2 are the frozen fingerprints (unchanged since 2026-12-05 and 2026-12-11). Baselines are refitted on all 24 held-out templates run so far (final test and replication, 768 episodes): **B2c** (learned factor weights), B2+c, **B4c** (outcome distances on those 24 templates); B1 and B3 need no fitting.

## Part 5. Outcome table (fixed before running)

| Question | Outcome | Meaning | Decision |
|---|---|---|---|
| Q7.0 | reliability ≥ 0.8 | The yardstick is reliable; Q7.1–7.5 are readable | Read Q7.1–7.5 |
| Q7.0 | reliability < 0.8 | Still unreliable, even with 40 × k real questions | Q7.1–7.5 are reported as descriptive only; next: graded outcomes (partial credit) or more questions per database |
| Q7.1 | > 0, CI excludes 0 | On a reliable target and in new domains, behavior predicts outcome differences better than the configuration | Support for the hypothesis within this panel; next: a second, more varied panel |
| Q7.1 | CI includes 0 | No detectable advantage over the configuration | Read Q7.2: either both predict (behavior adds nothing beyond configuration here) or neither does |
| Q7.1 | < 0, CI excludes 0 | The configuration predicts better | Evidence against the hypothesis for this panel |
| Q7.2 | > 0, CI excludes 0 | The fingerprint carries over to real-world tasks in new domains | The fingerprint is informative, whatever Q7.1 says |
| Q7.2 | CI includes 0 or < 0 | The fingerprint does not predict Spider outcome differences | The probes (measured on our own databases) do not transfer to new domains |
| Q7.3 | > 0, CI excludes 0 | The fingerprint beats running the harnesses on 24 other templates | Strong practical value |
| Q7.3 | CI includes 0 | Comparable | Practical value (same accuracy for far less compute) |
| Q7.3 | < 0, CI excludes 0 | Running tasks predicts better | Cheaper but worse |
| Q7.4 | < 0, CI excludes 0 | Bank v2 worse again | "Discriminating is not predicting" replicates |
| Q7.4 | otherwise | Not established | |
| Q7.5 | descriptive | | No decision is based on it alone |

**Prediction (stated in advance):** gate passes; memory again dominates Spider outcomes less than in the final test; Q7.1 inconclusive; Q7.2 positive. Predictions do not change the reading.

## Part 6. Experiment

```bash
studies/01_geometry/fetch_spider.sh                                  # download + checksum
uv run python studies/01_geometry/select_spider.py --split pilot --k 2 --n-dbs 12
uv run python studies/01_geometry/run_spider.py --split pilot --name spider_pilot
uv run python studies/01_geometry/analyze_spider.py --pilot \
    --fingerprints results/fingerprints/20261205T173550Z \
    --fingerprints-v2 results/fingerprints_v2/20261211T021916Z \
    --calibration 'results/test_*/*' 'results/test2_*/*' --spider 'results/spider_pilot/*'
# then: k by the rule above; select_spider.py --split main --k K; commit FROZEN_SPIDER.md
studies/01_geometry/run_spider_main.sh                              # long run, resumable
uv run python studies/01_geometry/analyze_spider.py ... --spider 'results/spider_main/*'
```

Safeguards for the long run: tasks run in round-robin order over databases, each task with all eight harnesses, so a stopped run still has balanced data; each episode is written at once; `--resume` continues a stopped run (same code version required) and drops a partially written last line; an exception inside one episode is recorded as a failure with type `error` (three in a row stop the run); the Mac is kept awake with `caffeinate`. The main split refuses to start without `FROZEN_SPIDER.md` and a clean working tree.

What has been checked before the pilot: unit tests for the adapter and grading (`tests/test_spider.py`: read-only access, column-order matching only for Spider, a tie case that the row-order rule must catch, gold graded correct and a wrong answer graded wrong on real questions); the gate on synthetic data with a known answer (`tests/test_analyze_spider.py`: strong structure passes at 0.97, pure noise fails at 0.21); a model smoke test (2 harnesses × 2 questions, `results/spider_smoke/`); resume of a finished run; the analysis on synthetic pilot-shaped data.

## Part 7. What we will not be able to conclude

- Still one panel (8 harnesses, 28 dependent pairs), one model, one task type (SQL).
- Spider is public and may have been in the model's training data. This affects all harnesses alike and we compare differences between harnesses, but it may make tasks easier than truly unseen ones.
- Wrong gold queries in Spider make some tasks unsolvable for everyone (uninformative, not biased).
- The fingerprints were measured in our own databases; a negative Q7.2 could mean "the idea fails" or "probes must come from the same kind of tasks". The design cannot tell these apart.

---

## Pilot result (shakedown, not evidence)

192 episodes, `results/spider_pilot/20261211T143933Z/`, analysis `results/analysis_spider_PILOT/`.

| Check | Result |
|---|---|
| P-a Errors | 0 errors: **pass** |
| P-b Not trivial | 6 of 24 questions split the harnesses (25 %): **pass** |
| P-c Pipeline | `analyze_spider.py --pilot` ran end to end: **pass** (gate 0.10 on 12 × 2 questions, as expected for so few) |
| P-d Speed | mean 18.1 s per episode (max 71 s) → 1.15 × 18.1 × 8 × 40 × k ≤ 20 h gives **k = 10** (18.5 h) |

Grading audit of the 10 questions that every harness failed: 8 are genuine agent mistakes (wrong table, an extra column, a missing join), 2 have wrong Spider gold queries (`activity_1-6801`, `insurance_policies-3894`, both noted before the pilot). No grading defect was found; nothing was changed.

Observation (not used for any decision): memory matters much less on Spider than on our own templates (short memory 40/96, full 44/96; Spider questions take about four steps). If the harnesses differ little on Spider, the gate may fail even with 400 questions; that outcome has its own row in the table.

## Result

Main run: 40 databases × 10 questions × 8 harnesses = 3,200 episodes, 0 errors, no restarts (`results/spider_main/20261211T154104Z/`, 18.5 h). Analysis: `results/analysis_spider/20261212T101334Z/` (command in Part 6).

**Outcomes.** Success per harness: H000 0.44, H001 0.43, H010 0.42, H011 0.42, H100 0.56, H101 0.54, H110 0.59, H111 0.56. 34 % of questions split the harnesses. Memory is again the largest factor, but smaller than before: full minus short memory is +14 points on Spider, against +38 in the final test and +23 in the replication. Short memory fails mostly by running out of steps (422 of its 918 failures); full memory almost never does (6).

| Question | Measured | Row of the outcome table |
|---|---|---|
| Q7.0 gate | half agreement +0.866 → reliability **0.928** (1,000 of 1,000 splits defined) | **≥ 0.8: the yardstick is reliable; Q7.1–7.5 are readable** |
| Q7.1 M3 − B2c | +0.849 − 0.763 = **+0.086**, 95 % CI [−0.093, +0.238] | **CI includes 0: no detectable advantage over the configuration** |
| Q7.2 M3 alone | **+0.849**, 95 % CI [+0.310, +0.908] | **> 0, CI excludes 0: the fingerprint carries over to real-world tasks in new domains** |
| Q7.3 M3 − B4c | +0.849 − 0.871 = **−0.021**, CI [−0.207, +0.152] | **CI includes 0: comparable** |
| Q7.4 M3v2 − M3 | **−0.089**, CI [−0.158, −0.020] | **< 0, CI excludes 0: bank v2 worse again** |
| Q7.5 (descriptive) | within the 16 cross-memory pairs: M3 +0.53, B4c +0.66, B2c −0.06, B1 −0.03, M3v2 +0.04 | no decision |

All representations (Spearman with split-half Spider $d_Y^2$, all 28 pairs): B4c +0.871, **M3 +0.849**, B2c +0.763, M3v2 +0.760, B2+c +0.739, B1 +0.430, B3 +0.073. Also reported: M3 − B1 = +0.419, CI [+0.075, +0.550]. B2c weights (memory, instructions, feedback), fitted on the 24 earlier held-out templates: 0.225, 0.073, 0.072.

**Interim look (for transparency):** at the project owner's request, one descriptive look was taken during the run, on the first 2 questions of every database (640 episodes): gate 0.49, all correlations negative (M3 −0.56, B2c −0.59), as expected from a split-half target with one question per half. It changed nothing in the plan or the run.

**Prediction check (stated in advance):** gate passes ✓; memory dominates less than in the final test ✓; Q7.1 inconclusive ✓; Q7.2 positive ✓.

**What this means, in plain words.**
- With a reliable target, the picture of the final test came back (fingerprint +0.85 vs configuration +0.76 here; +0.89 vs +0.77 then), and the replication's +0.3 is explained: that target was too short to measure (iteration 06).
- The fingerprint, measured only on our own small shop and staff databases, predicts how differently the harnesses succeed on 40 unrelated real-world databases. That is the first readable, positive answer to the transfer question in this study.
- It is not detectably better than knowing the configuration: in this panel one factor (memory) explains most outcome differences, and a learned weighting of the three factors captures that. The fingerprint's lead (+0.09) is within noise.
- It is as accurate as running all eight harnesses on 24 other templates (768 episodes), which needs task episodes the fingerprint does not.
- A probe bank built to separate the harnesses as sharply as possible predicts worse, for the third time: discriminating is not predicting.
- Descriptive only (Q7.5): among the pairs that differ in memory, the configuration has no opinion about which differ most (B2c −0.06), while the fingerprint does (+0.53). This echoes the final test and is a question for a panel where memory does not dominate, not a finding.

## Decision

Rows that occurred: **Q7.0 passes; Q7.1 "CI includes 0" with Q7.2 positive, i.e. both predict: behavior adds nothing detectable beyond the configuration in this panel; Q7.3 comparable (practical value); Q7.4 replicates.**

Conclusion for study 01: within this panel and model, the behavioral fingerprint is informative and transfers to unseen real-world tasks in new domains, but the panel cannot show that it beats the configuration, because one configuration factor dominates the outcomes.

Proposed next step (the choice is the project owner's): a second, more varied panel in which no single setting decides most outcomes, evaluated with the same reliable Spider yardstick; this is the test the outcome table points to and the only design in which Q7.1 can separate behavior from configuration. Separately, ideas for a second study (how harness size and model size combine) are collected in [`studies/02_scaling/IDEAS.md`](../../02_scaling/IDEAS.md).
