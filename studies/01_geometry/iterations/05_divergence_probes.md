# Iteration 05: Do probes taken where the panel actually splits see more?

**Status:** Done (2026-12-11). Approved under a mandate delegated by the project owner. Written and committed while the one-time final test was running, **before any test outcome was read**. Its test-data part is an exploratory addendum ([protocol P11](../protocol.md)); the pre-registered primary analysis (P9) is unchanged and is reported first.

---

## Part 1. Concepts

### Probe and fingerprint (recap)

A **probe** is a paused moment of an agent's work: a fixed history of tool calls (e.g. "listed the tables, looked at `orders`") at which we ask the model, under each harness, *how likely is each next action?* We do not let it continue; we only read the probabilities. A harness's **fingerprint** is its answers to all probes of a bank. Two harnesses with similar answers are close; the research question is whether closeness in fingerprints predicts closeness in success on unseen tasks.

### Why bank v1 sees little

Bank v1 (24 probes) was written by hand before we knew where harness decisions split. When measured, on 14 of its 24 probes all eight harnesses gave the same most likely action (those probes add nothing to any distance), and the remaining distances mostly say **whether two harnesses differ in memory**: Spearman 0.86 between the bank v1 distance and the indicator "differs in memory", and about 0 for the other two factors. The learned structural baseline B2 also weights memory most, so the two rank harness pairs almost the same way (0.78), which makes the planned comparison hard to win or lose.

### On-policy divergence probes

The iteration 04 calibration episodes show what the eight harnesses actually did on six development templates. A **divergence state** is a history that at least two harnesses reached and after which they did different things. Example (`revenue_per_customer`, seed 1401, after `list_tables` and `inspect_schema(customers)`): seven harnesses inspected `orders` next, one wrote SQL directly. Decisions like this one are what decided outcomes in iterations 03–04 (for instance, a single header change flipped one decision from probability 1.0 to 0.0 and turned 0/16 into 8/8).

**Bank v2** takes *every* divergence state as a probe, by a fixed rule with no hand-picking: 30 tool probes. Where harnesses executed two or more different SQL queries at the state, those queries become the candidates of an argument probe (14 probes, 2–4 candidates each). Code: `studies/01_geometry/bank_v2.py`; tests: `tests/test_bank_v2.py`.

### What bank v2 costs and what it competes with

Bank v2 needs full calibration episodes of the panel to find where it splits. So does the few-shot baseline **B4** (outcome distances on the same calibration episodes). Bank v2 therefore competes fairly with B4: both use the same calibration episodes, but B4 uses only success/failure while bank v2 uses the decisions inside the episodes. If bank v2 beats B4, decisions carry information about unseen tasks that outcomes do not.

---

## Part 2. Why this iteration is needed

The research question is whether a behavioral fingerprint predicts outcome differences on unseen tasks. A negative or inconclusive primary result with bank v1 could mean *the idea fails* or *the probes were in the wrong places*. Bank v2 separates these two readings: it puts the probes where decisions demonstrably differ, using no test information.

---

## Part 3. Questions

- **Q5.1 (no test data).** Does bank v2 separate the panel? Measure: the share of tool probes on which all eight harnesses have the same most likely action (bank v1: 14/24 = 58 %).
- **Q5.2 (no test data).** Does bank v2 see more than memory? Measure: Spearman between the bank v2 distance M3v2 and the indicator "differs in memory" (bank v1: 0.86).
- **Q5.3 (test data, exploratory).** Does bank v2 predict held-out outcome distances better than B2, than B4, and than bank v1? Measure: Spearman(M3v2, test $d_Y^2$) minus Spearman(baseline, test $d_Y^2$), with the P9 family bootstrap (2000 resamples, seed 0).

## Part 4. Outcome table (fixed before running)

| Question | Outcome | Meaning | Decision |
|---|---|---|---|
| Q5.1 | ≤ 30 % of tool probes saturated | On-policy probes separate the panel | Bank design matters; recommend divergence probes for the next study |
| Q5.1 | > 30 % saturated | Even where the panel splits, single decisions saturate | Saturation is a property of the model, not only of bank v1 |
| Q5.2 | Spearman ≤ 0.6 | Bank v2 sees structure beyond memory | Q5.3 is informative about the other factors |
| Q5.2 | Spearman > 0.6 | Bank v2 also mostly sees memory | Expect Q5.3 to look like P9 |
| Q5.3 | Contrast > 0, CI excludes 0 | Within this panel, bank v2 predicts better than that baseline | Exploratory support; must be confirmed on fresh templates |
| Q5.3 | CI includes 0 | Inconclusive at this size | Report as such |
| Q5.3 | Contrast < 0, CI excludes 0 | The baseline predicts better | Exploratory evidence against bank v2 |
| Q5.3 | Undefined | A constant distance vector | Report as undefined |

## Part 5. Experiment

After the final test has finished and this plan is committed:

```bash
uv run python studies/01_geometry/bank_v2.py --measure
uv run python studies/01_geometry/analyze_bank_v2.py \
    --fingerprints-v2 results/fingerprints_v2/<ts> \
    --fingerprints-v1 results/fingerprints/20261205T173550Z \
    --calibration 'results/04_check_reminder_*/*' --test 'results/test_*/*'
```

About 30 × 8 tool passes plus 14 × 8 argument scorings: roughly 15 minutes.

## Part 6. What we will not be able to conclude

- Q5.3 is **exploratory**: the bank was designed after the protocol freeze, though blind to test outcomes. A positive result is a hypothesis for a new confirmatory test on fresh templates, not a confirmation.
- Bank v2 comes from six development templates with two near-identical seeds each (states come in pairs), so it has about 15 distinct situations, not 30.
- One panel, one model, one domain (SQL).

---

## Result

Measured after the final test: `results/fingerprints_v2/20261211T021916Z` (528 forward passes, 177k input tokens, 19 minutes); analysis `results/analysis_bank_v2/20261211T023820Z`.

- **Q5.1:** 4 of 30 tool probes (13 %) have the same most likely action for all eight harnesses (bank v1: 14 of 24). The top action has probability > 0.99 in 79 % of measurements (bank v1: 94 %).
- **Q5.2:** Spearman(M3v2, "differs in memory") = 0.86 (I: 0.11, F: −0.09). Bank v2 rank-correlates 0.92 with bank v1, 0.88 with B2 and 0.24 with B4.
- **Q5.3:** Spearman with held-out $d_Y^2$: M3v2 +0.801 (M1v2 +0.658, M2v2 +0.670), M3v1 +0.891, B2 +0.771, B4 +0.241.
  - M3v2 − B2 = +0.031, 95 % CI [−0.022, +0.071]
  - M3v2 − B4 = +0.560, 95 % CI [+0.112, +0.582]
  - M3v2 − M3v1 = −0.090, 95 % CI [−0.140, −0.027]

## Decision

- Q5.1: row "≤ 30 % saturated": on-policy probes separate the panel.
- Q5.2: row "> 0.6": bank v2 also mostly sees memory.
- Q5.3: against B2, "CI includes 0" (inconclusive); against B4, "> 0, CI excludes 0"; against bank v1, "< 0, CI excludes 0": bank v2 predicts worse.

The "bank design matters" decision of Q5.1 holds, but in the opposite direction from the one we expected: selecting probes for how well they separate the panel on the calibration templates made prediction *worse*. The extra separation comes from decisions specific to those six templates, which do not transfer, just as the calibration outcomes themselves (B4) did not. For the next study, probes should be chosen for generic situations, not for panel divergence on particular tasks; and "separates the panel" must not be used as a quality criterion for a probe bank.
