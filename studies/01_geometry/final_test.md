# Study 01 final test: results

**Status:** Done (2026-12-11). The one-time test on the twelve held-out templates, run after the protocol freeze ([FROZEN.md](FROZEN.md)) and analysed exactly as fixed in [protocol P9](protocol.md). Pre-registered results come first; everything labelled *exploratory* was chosen after seeing the data (except bank v2, which was fixed before, see [iteration 05](iterations/05_divergence_probes.md)).

---

## 1. What was run

- **Panel:** study panel v2, eight harnesses `H{M}{I}{F}` (M = memory: 0 = last step only, 1 = full history; I = strategy instructions; F = check reminder).
- **Tasks:** 12 held-out templates, never run before, seeds 9001–9004, one episode each: **384 episodes**, all completed (no crash, no exclusion). Raw data: `results/test_*/`.
- **Provenance:** every run from a clean tree. Two templates ran at commit `a51c495` (the freeze), ten at `28d2899` (the iteration 05 pre-registration, committed during the run); `src/` and `configs/` are identical in both (`git diff a51c495 28d2899 -- src studies/01_geometry/configs` is empty).
- **Fingerprints:** the frozen measurement `results/fingerprints/20261205T173550Z` (bank v1, 24 probes, measured on development templates before the freeze).
- **Analysis:** `analyze.py`, unchanged since the freeze. Output: `results/analysis/20261211T021831Z/`.

## 2. Outcomes

Successes out of 4 seeds per template and harness:

| template | 000 | 001 | 010 | 011 | 100 | 101 | 110 | 111 |
|---|---|---|---|---|---|---|---|---|
| amount_in_month | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| average_salary_by_department | 0 | 0 | 0 | 0 | 4 | 4 | 4 | 4 |
| books_per_genre | 4 | 4 | 0 | 0 | 4 | 4 | 4 | 4 |
| direct_reports | 0 | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| distinct_products_per_customer | 0 | 0 | 0 | 0 | 1 | 0 | 4 | 0 |
| employees_in_department | 0 | 1 | 0 | 3 | 1 | 1 | 1 | 1 |
| large_orders | 4 | 4 | 4 | 4 | 4 | 4 | 4 | 4 |
| most_expensive_per_category | 0 | 0 | 0 | 0 | 1 | 0 | 2 | 0 |
| readers_without_loans | 0 | 0 | 0 | 0 | 4 | 4 | 4 | 4 |
| sales_share_by_category | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| students_per_course | 0 | 0 | 0 | 4 | 4 | 4 | 4 | 4 |
| top_selling_products | 0 | 0 | 0 | 0 | 4 | 4 | 4 | 4 |
| **total (of 48)** | 12 | 13 | 8 | 19 | 31 | 29 | 35 | 29 |

Outcomes are again near all-or-nothing per template. Memory dominates (full memory 124/192, short memory 52/192), but not uniformly: `direct_reports` is solved only by the short-memory harness H011, and `books_per_genre` is lost only by short memory *with* instructions.

## 3. Pre-registered result (P9)

Spearman correlation of each pairwise distance (28 harness pairs) with the split-half outcome distance $d_Y^2$ on the held-out templates:

| representation | Spearman |
|---|---|
| M1 tool fingerprint | +0.815 |
| M2 argument fingerprint | +0.832 |
| **M3 combined fingerprint** | **+0.891** |
| B1 Hamming (count differing factors) | +0.435 |
| **B2 learned factor weights** (calibration) | **+0.771** |
| B2+ Gram matrix of effect profiles (secondary) | +0.691 |
| B3 text similarity of the specifications | +0.050 |
| B4 few-shot: outcome distances on calibration tasks | +0.241 |

- **Primary contrast M3 − B2 = +0.121, 95 % CI [+0.033, +0.178]** (2000 family-bootstrap resamples, all defined).
- Secondary M3 − B4 = +0.650, 95 % CI [+0.190, +0.650].

**Reading (row fixed in advance):** "> 0, CI excludes 0: Within this panel and these templates, the behavioral representation predicts outcome distances better than the learned structural baseline. Pilot-level evidence, not a general claim."

**Cost.** The fingerprints took 480 forward passes, 168k input tokens and 18 minutes. B4 and the B2 fit use the 96 calibration episodes: 6,428 forward passes, 371k input tokens, 42 minutes. The held-out test itself took 384 episodes, 1.5M input tokens, 172 minutes.

## 4. Exploratory diagnostics (chosen after seeing the data)

These checks ask whether the primary result is fragile or trivially explained. None of them changes the pre-registered reading.

1. **Robust to any single template.** Dropping each template in turn gives M3 − B2 between +0.099 and +0.129. In the bootstrap, 0 of 2000 resamples gave M3 − B2 ≤ 0 (the percentile CI is asymmetric: the bootstrap mean is +0.102).
2. **Memory dominates, and both M3 and B2 see it.** Test outcome distances follow "differs in memory" (Spearman 0.87 with that indicator; about 0 for I and F). Both M3 and B2 put **every** memory-differing pair above **every** same-memory pair (M3: smallest cross-memory distance 0.422 > largest same-memory distance 0.294; B2: 0.309 > 0.285, since its memory weight exceeds the sum of the other two). So the memory split does **not** explain the difference between them. *Correction:* an earlier version of this file (commit `4e31cf1`) said the fingerprint won by weighting memory more heavily than B2; in rank terms that is wrong, as this check shows.
3. **The difference is the order within the groups.** Among the 16 pairs that differ in memory, M3 orders the outcome distances (Spearman +0.71); B2 does not (+0.02), nor do B2+ (−0.38) and B4 (−0.65). Among the 12 same-memory pairs, M3 +0.26, B2 +0.22, B4 +0.61. A post-hoc indicator "differs in memory", which makes no distinction within groups, reaches +0.868: above B2 (whose within-group order, by counting I and F differences, carries no information) and below M3 (whose within-group order does). (Subgroup correlations on 16 and 12 dependent pairs; no uncertainty attached.)
4. **The calibration outcomes did not transfer.** B4 (+0.24) shows that which harness pairs differed on the six development templates says little about the held-out templates. The fingerprint, measured on the same development templates, transferred much better.

## 5. What this does and does not show

- **Does:** with a pre-registered plan, on 12 task templates never used before, a cheap behavioral fingerprint ranked harness pairs by outcome difference better than the pre-registered structural baseline (and much better than a few-shot baseline that cost more compute).
- **Where the advantage comes from:** not from the dominant memory factor, which the fingerprint and B2 both separate completely, but from ordering harness pairs *within* the memory groups, mainly among the 16 cross-memory pairs (how far a given short-memory harness is from a given full-memory harness). That is information the configuration alone does not carry.
- **Does not:** show this in general. The within-group signal rests on subgroup correlations of dependent pairs in one panel; it needs replication on fresh templates (iteration 06).
- **Limits:** one panel of 8 harnesses (28 dependent pairs), one model (Qwen3 4B), one domain (SQL), 12 templates, uncertainty conditional on frozen fingerprints. Pilot-level evidence only.

## 6. Exploratory addendum: bank v2 (iteration 05)

Bank v2 (30 probes at the states where panel harnesses diverged in the calibration episodes, 14 with on-policy SQL candidates) was fixed and committed (`28d2899`) before any test outcome was read; it was measured after the test (`results/fingerprints_v2/20261211T021916Z`, 528 passes, 19 minutes) and analysed with the fixed script (`results/analysis_bank_v2/20261211T023820Z`).

| | Spearman with test $d_Y^2$ |
|---|---|
| M3v2 (bank v2) | +0.801 |
| M3v1 (bank v1, primary) | +0.891 |
| B2 | +0.771 |
| B4 | +0.241 |

- M3v2 − B2 = +0.031, 95 % CI [−0.022, +0.071]: inconclusive.
- M3v2 − B4 = +0.560, 95 % CI [+0.112, +0.582].
- **M3v2 − M3v1 = −0.090, 95 % CI [−0.140, −0.027]: bank v2 predicts worse than bank v1.**

Bank v2 separates the panel far better (4 of 30 probes saturated, against 14 of 24) but predicts held-out outcome distances worse. Probes chosen where the panel splits *on the calibration templates* inherit what is specific to those templates, the same thing that made B4 fail; the hand-written probes of bank v1 (generic situations: discovery, memory, errors, silent mistakes) transferred better. **Discriminating the panel is not the same as predicting it.** See [iteration 05](iterations/05_divergence_probes.md).
