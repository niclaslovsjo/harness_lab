# Iteration 06: Does the result replicate on twelve fresh templates?

**Status:** Planned (2026-12-11). Approved under the mandate delegated by the project owner on 2026-12-11 ("keep going ... stay close to answering the research question"). Committed before any harness is run on the replication templates ([protocol P12](../protocol.md)).

---

## Part 1. Concepts

### What the final test found

On 12 held-out templates, the fingerprint (bank v1) ranked the 28 harness pairs by how differently they succeed with Spearman +0.891, against +0.771 for the learned structural baseline B2 (difference +0.121, 95 % CI [+0.033, +0.178]). See [final_test.md](../final_test.md).

### Where the advantage came from

The outcomes split mainly by memory. Both the fingerprint and B2 put every pair that differs in memory above every pair that does not, so that split does not separate them. The difference was the order **within** the groups. Example: the short-memory harness H011 and the full-memory harness H110 are a cross-memory pair, and so are H000 and H101. Is the first pair further apart in success than the second? The configuration alone says the two pairs differ in the same number of factors. The fingerprint has an opinion, and among the 16 cross-memory pairs its opinion matched the outcomes (Spearman +0.71); B2's did not (+0.02).

This is exactly the kind of information the research question is about (behavior tells you something the configuration does not), but it rests on one set of 12 templates and on a subgroup of dependent pairs. It may be chance.

### Replication

A **replication** repeats the test, unchanged, on new data. Here: the same eight harnesses, the same frozen fingerprints (measured 2026-12-05, never changed), twelve **new** task templates ([replication_templates.md](../replication_templates.md)) that no harness has seen.

### Refitted baselines

The outcomes of the final test (384 episodes) are now known and can serve as calibration data, so the baselines get more to learn from:

- **B2r:** B2 weights fitted on the final test (instead of the six development templates). In the pipeline check the weights are M 0.32, I 0.07, F 0.06. Note: in *rank* terms B2r orders the pairs exactly as B2 did (memory first, then instructions, then reminder), so the primary comparison is in effect a straight replication of the first primary comparison.
- **B4r:** the few-shot baseline: outcome distances on the 12 final-test templates. This is a strong, expensive baseline: 384 episodes, 172 minutes, against 18 minutes for the fingerprint.

---

## Part 2. Why this iteration is needed

A single pilot result is weak evidence. If the fingerprint's advantage is real it should reappear on new task structures; if it was luck in 12 templates it should not. This is the most direct next step towards answering the research question.

---

## Part 3. Questions

- **Q6.1 (primary).** Does the fingerprint still rank harness pairs better than the structural baseline? Spearman(M3, replication $d_Y^2$) − Spearman(B2r, replication $d_Y^2$), P9 bootstrap over the 12 replication templates.
- **Q6.2.** Does the within-group signal replicate? Spearman of M3 with $d_Y^2$ over the 16 cross-memory pairs (final test: +0.71), compared with B2r.
- **Q6.3.** How does the fingerprint compare with the expensive few-shot baseline B4r? M3 − B4r, same bootstrap.
- **Q6.4.** Does bank v2 again predict worse than bank v1? M3v2 − M3, same bootstrap.

## Part 4. Outcome table (fixed before running)

| Question | Outcome | Meaning | Decision |
|---|---|---|---|
| Q6.1 | > 0, CI excludes 0 | The primary result replicates on new task structures | Two independent pilot-level supports; next: a second panel (factors other than memory) |
| Q6.1 | CI includes 0 | Not replicated at this size | The first result may have been chance; report both honestly |
| Q6.1 | < 0, CI excludes 0 | Reversed | Evidence against; the first result was likely chance |
| Q6.1 | Undefined | Constant $d_Y^2$ (e.g. every template solved by all or none) | Report as undefined |
| Q6.2 | M3 ≥ +0.4 and above B2r | The within-group signal replicates | The fingerprint carries information beyond the configuration |
| Q6.2 | M3 between 0 and +0.4, or not above B2r | Weak or no replication | The within-group signal is not established |
| Q6.2 | M3 ≤ 0 | Does not replicate | The first within-group signal was likely chance |
| Q6.3 | > 0, CI excludes 0 | The fingerprint beats a baseline costing about 10× more | Strong practical value |
| Q6.3 | CI includes 0 | Comparable to a baseline costing about 10× more | Practical value (same accuracy at a fraction of the cost) |
| Q6.3 | < 0, CI excludes 0 | Running tasks predicts better | The fingerprint is a cheaper but worse alternative |
| Q6.4 | < 0, CI excludes 0 | Bank v2 is worse again | "Discriminating is not predicting" replicates |
| Q6.4 | otherwise | Not replicated | The bank v2 result is not established |

**Prediction (stated in advance):** Q6.1 inconclusive or positive; Q6.3 negative (B4r has 384 episodes of directly relevant outcome data). Predictions do not change the reading.

## Part 5. Experiment

```bash
studies/01_geometry/run_replication.sh          # 8 harnesses x 12 templates x seeds 9001-9004 = 384 episodes
uv run python studies/01_geometry/analyze_replication.py \
    --fingerprints results/fingerprints/20261205T173550Z \
    --fingerprints-v2 results/fingerprints_v2/20261211T021916Z \
    --calibration-dev 'results/04_check_reminder_*/*' \
    --calibration-test 'results/test_*/*' \
    --replication 'results/test2_*/*'
```

The episode runner refuses the replication split unless `FROZEN_REPLICATION.md` exists and the tree is clean. The analysis code was checked end to end on the final-test data (`--dry-run`, `results/analysis_replication_DRYRUN/`; in-sample, not evidence).

## Part 6. What we will not be able to conclude

- Same panel, same model, same domain: a replication over task structures, not over harnesses or models.
- The replication templates were designed after seeing the final-test results (see the known-risk note in [replication_templates.md](../replication_templates.md)).
- Q6.2 is a subgroup correlation of dependent pairs; it has no confidence interval.

---

## Result

*(to be filled in after the run)*

## Decision

*(to be filled in after the run)*
