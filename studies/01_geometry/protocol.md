# Study 01 protocol decisions

This file records experimental decisions that constrain the rest of the study: what has been decided, when, why, and what remains open. The README describes the protocol; this file is the log of decisions that refine or change it. Decisions here are only reversed by a new, dated entry that says why.

---

## Decided

### P1. The final test set consists of entire held-out task templates

*Decided 2026-12-05, after iteration 02b, following an external review.*

**Decision.** The final test of the hypothesis uses **task templates that are never run during development**, not just new seeds of development templates.

**Why.** During development we select tasks and harness factors *because* they produce informative outcome variation (iterations 01–03). That is legitimate for calibrating the instrument, but a test on new seeds of the same templates would only show that the geometry generalizes to new numbers in already-selected problem structures. It would not show generalization to new kinds of tasks, and it would leave open that we had, step by step, built an environment tailored to confirm the hypothesis. Iteration 02b also showed that seeds of a template almost never change outcomes (42 of 44 harness × template cells were all-or-nothing), so new seeds add little independent evidence anyway.

**Rules.**
1. Test templates are **designed and committed before iteration 03 is run**, so that later calibration results cannot shape them.
2. They are designed from a written list of task structures ([heldout_templates.md](heldout_templates.md)), not by trying them out. **No harness is run on a test template before the protocol is frozen.**
3. **No test template is excluded because of its results**, including when every harness succeeds or every harness fails. The only valid reason to exclude one is a defect in the template itself (wrong reference query, grading error), detected by unit tests without running any harness, and reported.
4. Development templates (the nine used in iterations 00–02b and any added during calibration) are never used as test templates.

### P2. Sampling temperature stays at 1.0

*Decided 2026-12-05.*

**Decision.** We do not raise the temperature to create variation.

**Why.** The study measures the policy of a harness as it is. Raising the temperature to make distributions less extreme would change the policy we are trying to characterize. A near-deterministic policy gives a discrete behavioral space (see progress report, section 8.1). A discrete space is still a mathematical space, and still useful.

### P3. Spend compute on distinct task structures, not identical repetitions

*Decided 2026-12-05.*

**Decision.** Prefer more task templates over more seeds or repetitions. Keep a small number of replicates (at least 2 per harness and test task) to monitor variation in tool choice and SQL generation.

**Why.** Identical repetitions have so far reproduced identical transcripts. New problem structures are what produce new information. The exact numbers are set when the protocol is frozen.

### P4. At most two more calibration iterations, then freeze

*Decided 2026-12-05.*

**Decision.** Calibration ends after:
- **Iteration 03:** a bounded memory window (making the memory factor "worse, but not hopeless").
- **Iteration 04:** replacing the error-feedback factor with a verification step before submission.

After iteration 04 the protocol is frozen and the first geometry experiment is run (probe bank, fingerprints, distance matrices, predictive test on the held-out templates). **If iteration 03 or 04 does not meet its criteria, we freeze anyway** with the best available design and report the limitation, rather than adding further calibration iterations.

**Why.** The SQL agent is a research instrument, not the goal. The goal is to find out whether a behavioral geometry predicts outcome differences. Each further calibration iteration also adds degrees of freedom in which the environment could drift towards confirming the hypothesis (P1).

### P5. Cost of a verification mechanism is part of the measured compute

*Decided 2026-12-05.*

**Decision.** If the iteration 04 verification step uses additional model calls, they are counted in every compute comparison (README section 7), and the protocol must specify how the verification decision appears in the probes (for example as its own decision point).

### P6. Twelve held-out test templates

*Decided 2026-12-05, before iteration 03.*

**Decision.** Twelve templates, one per task structure, mostly in new domains, listed with their design rule in [heldout_templates.md](heldout_templates.md) and implemented in `src/harness_lab/heldout.py` (test seeds 9001–9999). They are verified by unit tests only (reference query against an independent Python computation, typical wrong queries graded wrong; `tests/test_heldout.py`). They are not registered in `environment.TEMPLATES`, so the episode runner cannot reach them, and `run_episodes.py` refuses seeds ≥ 9000.

**Why twelve.** The README pilot plans 12 tasks, and iteration 02b showed that seeds rarely add independent outcome information, so the number of effectively distinct test tasks is the number of templates.

### P7. Iteration 04 uses a prompt-level check reminder, not a check step

*Decided 2026-12-05, while planning iteration 04. Refines P4 and P5.*

**Decision.** The "verification mechanism" of P4 is implemented as a reminder in the closing line of every prompt, not as an extra step in the control flow.

**Why.** The fingerprint measures $p(\text{action} \mid \text{rendered history})$. A check step changes what happens after a submission, not what the model reads at any probe, so two harnesses differing only in a check step would have fingerprint distance 0 by construction. A prompt-level reminder is visible to the probes and costs no extra model calls (P5). The limitation that policy fingerprints cannot see control flow is recorded as a question for later in the iteration 04 file.

### P8. The probe bank is frozen

*Decided 2026-12-05, after iteration 04, before any fingerprint of panel v2 was measured.*

**Decision.** The probe bank is `src/harness_lab/probe_bank.py` as committed with this entry: 24 probes on development templates (seed 1501), 5 kinds (information discovery 5, multi-step memory 5, error recovery 5, correct result just computed 4, silent mistake just computed 5). 12 of them are argument probes with three SQL candidates each: correct, loud (produces an error) and silent (runs, wrong result). `tests/test_probe_bank.py` checks that every history and candidate is what its label says.

**Why these kinds.** The README lists discovery, memory, success, ambiguity and error recovery. "Silent mistake" was added because every observed full-memory failure was a silent mistake (iterations 02–02b), and the F factor targets it. The probes were written from these categories and from the development transcripts, without measuring any fingerprint.

**Known limitation.** P01 has an empty history, so memory cannot affect it: it renders identically for harnesses that differ only in M.

### P9. Analysis plan (binding since the freeze, 2026-12-11)

*Written 2026-12-05.*

| Item | Decision | Reason |
|---|---|---|
| Panel | Study panel v2, `configs/harnesses/H000`–`H111` (iteration 04) | |
| Test tasks | The 12 held-out templates (P6), seeds 9001–9004, 1 episode each: 8 × 12 × 4 = **384 episodes** | README pilot size; seeds instead of repetitions (P3), since repeated episodes on one instance are near-identical |
| $d_Y^2$ estimator | Split half: seeds 9001–9002 vs. 9003–9004, per template | README section 7; different instances are independent |
| Calibration (O-C) | The iteration 04 episodes: 6 development templates × 2 seeds (halves: 1401 vs. 1402) | They exist for exactly this panel, cost nothing, and are disjoint from the test templates. They were *selected* for discriminating harnesses, which favours the structural baselines B2/B2+/B4: a conservative choice for the hypothesis. |
| B2 | Non-negative weights on the three $\lvert\delta_k\rvert$, fitted to calibration split-half $d_Y^2$, shrinkage towards the common weight with $\lambda = 1$ | README section 7 |
| B2+ (O-A) | $\delta^\top G \delta$ with $G$ the Gram matrix of calibration effect profiles. **Secondary**, not primary | Progress report 3.4. Kept secondary because it was introduced after the README's primary comparison was fixed. |
| B3 | Cosine distance of TF-IDF vectors (word unigrams + bigrams) of the canonical JSON of each harness specification | Needs no further model; fixed before seeing data |
| B4 | Plug-in $d_Y$ on the calibration outcomes | README: few-shot evaluation |
| Primary | Spearman(M3, test $d_Y^2$) − Spearman(B2, test $d_Y^2$), 95 % percentile CI from 2000 bootstrap resamples of the 12 templates (seed 0) | README section 7 |
| Secondary | M1, M2 ablations; B1, B2+, B3, B4 correlations; M3 − B4 with the same bootstrap; compute per method | README section 7 |

**Reading the primary result (fixed in advance).**

| Primary contrast | Reading |
|---|---|
| > 0, CI excludes 0 | Within this panel and these templates, the behavioral representation predicts outcome distances better than the learned structural baseline. Pilot-level evidence, not a general claim. |
| CI includes 0 | Inconclusive at this size. |
| < 0, CI excludes 0 | Within this panel, the structural baseline predicts better: evidence against the hypothesis at pilot level. |
| Undefined (a constant distance vector) | Reported as undefined, not as zero. |

**Dry run.** Before the freeze, the full pipeline is run once with development episodes in place of test episodes (`analyze.py --dry-run`), to check the code. Its numbers are reported, but **nothing in the probe bank, the panel or this plan may be changed because of them**; only bugs (code that does not do what this plan says) may be fixed, and any such fix is logged here.

**Bug fixes logged during the dry run (2026-12-05).** (1) `analyze.py` renamed the iteration 04 harnesses (`C...` to `H...`) for the calibration data but not for the development data used as "test" in the dry run; fixed by applying the same renaming in dry-run mode only. No other change.

### P10. Freeze; the probe bank is kept unchanged

*Decided 2026-12-11, with the project owner's approval.*

The protocol is frozen (`FROZEN.md`). The fingerprint measurement showed that on 14 of 24 probes all eight harnesses choose the same tool, so these probes contribute almost nothing to the distances. The bank could still be revised (no test outcome has been seen), but it is **kept unchanged**: it was frozen before any fingerprint was measured (P8), and revising it after seeing the fingerprints would add a degree of freedom chosen with knowledge of the panel's behavior. The saturation is reported as a finding. Consequence: the behavioral distances rest mainly on the argument probes and a few tool probes; a negative result may partly reflect this.

### P11. Exploratory addendum: on-policy divergence probes (bank v2)

*Decided 2026-12-11, while the final test was running and before any test outcome was read.*

The fingerprint measurement showed that bank v1 distances mostly encode the memory factor (Spearman 0.86 with "differs in memory"), so the primary comparison with B2 has little room to separate them. To distinguish "the idea fails" from "the probes were in the wrong places", a second bank is built by a fixed rule from the calibration episodes: every state where at least two panel harnesses took different next actions (30 tool probes, 14 with on-policy SQL candidates). Its analysis (`analyze_bank_v2.py`: M3v2 vs. B2, B4 and M3v1, P9 bootstrap and reading table) is fixed in [iteration 05](iterations/05_divergence_probes.md). It is **exploratory**: reported after and separately from the P9 primary result, which it does not replace.

### P12. Replication on twelve fresh templates

*Decided 2026-12-11, after the final test, under the mandate delegated by the project owner.*

The final test supported the hypothesis at pilot level, with the advantage coming from the order of harness pairs within the memory groups, a subgroup observation. Before anything else is built on it, the same frozen fingerprints and panel are tested on twelve new templates (`heldout2.py`, designed by the P6 rule, [replication_templates.md](replication_templates.md)), with baselines refitted on the final-test outcomes. Questions, reading table and analysis: [iteration 06](iterations/06_replication.md). Locked by `FROZEN_REPLICATION.md`. The final-test templates are no longer held out; they are calibration data from now on.

### P13. A reliable test on Spider

*Decided 2026-12-11, with the project owner's approval (Spider as task source; test everything before the long run).*

Iteration 06 showed that twelve templates give an unreliable outcome geometry. The next comparison uses public Spider questions (one database = one task family, one question = one instance, one episode per harness and question), with fixed eligibility rules and a seeded draw (`src/harness_lab/spider.py`, `spider_tasks.json`), a pilot on Spider training databases that is never evidence, and a **reliability gate** (Spearman–Brown reliability of the outcome geometry ≥ 0.8) that must pass before the comparison is read. Baselines are refitted on all 24 held-out templates run so far. Questions, reading table, analysis and the rule that sets the number of questions per database: [iteration 07](iterations/07_spider.md). The main split is locked by `FROZEN_SPIDER.md`.


### P14. A decisive panel with memory held constant (2026-12-12)

Iteration 07 left the main question open because one factor (memory) dominated panel v2, so the fingerprint and the configuration made almost the same predictions. Panel v3 holds memory constant (full) and varies five other switches (instructions, check reminder, structured error messages, a worked example, protocol wording): 32 candidates (`make_panel_v3.py`). The 8 harnesses are chosen **from probes only**, as the set on which the fingerprint is least explainable by any weighting of the switches (`select_panel_v3.py`), and then run on the iteration 07 Spider yardstick. Because there are no earlier outcomes for these switches, the primary configuration baseline is cross-fitted on two folds of Spider databases. Questions, reading table and rules: [iteration 08](iterations/08_decisive_panel.md). The main split for panel v3 is locked by `FROZEN_PANEL_V3.md`. The harness schema now accepts any 0/1 factor labels (memory required); panels v1 and v2 are unchanged.

*Addendum 2026-12-13 (from the pilot, before any main-run episode):* if the cross-fitted B2 has all weights zero (it predicts the same distance for every pair), its Spearman correlation is taken as 0 (no ranking information) instead of undefined, for the point estimate and every bootstrap replicate. Reason: on the pilot this made Q8.1 undefined. From the pilot's speed, k = 8 questions per database (2,560 episodes). See [iteration 08](iterations/08_decisive_panel.md), "Checks before the main run".
---

## Formerly open items

### O-A. A stronger structural baseline — *decided in P9 (B2+ as secondary)*

The progress report (section 3.4) shows that additive factor effects give non-additive outcome distances when effect profiles are not orthogonal, through cross terms that depend on the signs of factor differences. B2 (one scalar weight per factor) cannot represent these. A natural stronger baseline estimates the Gram matrix of factor effect profiles on calibration tasks and uses $d^2 = \delta^\top G \delta$. Decide whether to add it as B2+, and whether B2 or B2+ is the primary comparison.

### O-B. Test template design — *decided 2026-12-05, see P6*

### O-C. Calibration tasks — *decided in P9 (iteration 04 episodes)*

Which tasks are used to fit B2/B2+ and construct the few-shot baseline B4: a separate group of held-out templates (cleanest), or development templates (cheaper, but they were selected for being informative).

### O-D. Replicates and the split-half estimator — *decided in P9 (4 seeds, split by seed)*

With near-deterministic behavior, the split-half estimator of $d_Y^2$ (README section 7) reduces to the plug-in estimate. Decide the number of replicates (P3) and how uncertainty is reported.
