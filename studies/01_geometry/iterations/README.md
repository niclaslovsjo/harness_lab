# Iterations: how we work

The study is built up in small steps. Each step is an **iteration** with its own file (`NN_name.md`).
The rule is simple: **we decide what the answers mean before we see them.**

## Process

1. **Concepts.** Explain every term the iteration relies on, from scratch, with a concrete example (preferably the exact text the model sees). Assume no prior knowledge.
2. **Why.** Which part of the study (README section) the iteration unlocks, in plain language.
3. **Question.** One or a few questions, phrased so they can be answered with yes/no or a number.
4. **Outcome table.** *Before running:* each possible outcome → what it means → what we do next.
   Thresholds are written as numbers, never as "if it looks good".
5. **Experiment.** The smallest thing that answers the question. Exact command, exact measurement.
6. **Approval.** The plan is reviewed before it runs. After running, the plan is not changed; only the result sections are filled in.
7. **Result.** Numbers, and where the raw data is.
8. **Decision.** Which row of the outcome table occurred, and what we therefore do.
9. **What we cannot conclude.** The limits of the conclusion (e.g. small n, a single task template).

## Ground rules

- **One change at a time.** If we change two things at once, we cannot tell which one made the difference.
- **Observations are not conclusions.** Something we happen to notice becomes a question in a later iteration, not a result.
- **Development data only.** Everything in these iterations runs on development tasks (seed ≥ 1000). Calibration and test tasks are not touched until the protocol is frozen.
- **Raw data is always saved** in `results/`, so analyses can be redone without rerunning the model.
- **Negative answers are answers.** "No" is as useful as "yes" if we decided in advance what it means.

## Overview

| # | Question in brief | Status |
|---|---|---|
| 00 | Does the measurement pipeline work at all? | Done (documented afterwards) |
| 00b | Do harnesses defined as YAML files produce exactly the same text as before? | Done: identical |
| 01 | Is the task appropriately difficult, and does short memory make it impossible? | Done: short memory 0/16, full memory 16/16 → harder tasks next, then memory window |
| 02 | Which harder task templates make full-memory harnesses succeed sometimes, and do the harnesses then differ? | Done: 4 of 5 templates too easy (16/16); `revenue_from_items` usable (8/16), split exactly by instructions → design more templates (02b) |
| 02b | Why did the strategy fail on `revenue_from_items`, and is there a task where it wins? | Done: split replicates; renaming the join column does not help; strategy wins on `shipped_revenue` (crossing effect); F never matters → memory window next, then redesign F |
| 03 | How much memory does the agent need? (window sizes 1–4) | Done. The header text alone changed short memory from 0/16 to 8/8 on the easy task; window sizes 1–3 identical (9/24). Low memory = window 1 + new header (9/24 vs 17/24 full). Memory × instruction interaction found. |
| 04 | Can a reminder to check the result catch silent mistakes? (replaces error feedback) | Done. Changes outcomes in 6/24 cells (3 helped, 3 hurt) but never makes the agent check. Adopted as factor F: study panel v2. Last calibration iteration. |
| 05 | Do probes taken where the panel actually splits (bank v2) see more, and predict held-out outcomes better? | Done. Separates the panel far better (4/30 saturated) but predicts held-out outcomes worse than bank v1 (−0.09, CI excludes 0). Discriminating ≠ predicting. |
| 06 | Does the final-test result replicate on twelve fresh templates? (same panel, frozen fingerprints, refitted baselines) | Done. Not replicated: all representations ≈ +0.3, M3 − B2r = −0.01 (CI [−0.28, +0.13]). The outcome geometry itself is unstable across template sets (two halves of 6 templates agree at 0.18). Next: a reliable outcome target (many more templates). |
| 07 | On a reliable target (Spider: 40 real-world databases × k questions), does the fingerprint predict outcome differences, and better than the configuration? | Done. Gate passed (reliability 0.93). Fingerprint predicts on unseen real-world databases (+0.85, CI [+0.31, +0.91]) and matches the few-shot baseline, but is not detectably better than the configuration (+0.09, CI [−0.09, +0.24]); bank v2 worse again |
| 08 | With memory held constant and the panel chosen (from probes only) so that fingerprint and configuration disagree, which predictor does the outcome side with? | Done. Panel chosen as planned (agreement −0.05), but the gate failed: reliability 0.565 < 0.8, so the comparison is descriptive only (fingerprint +0.43 vs. configuration ≤ +0.28, not evidence). The switches barely change success (52–58 %). Next: a longer yardstick (≈ 25 questions per database). |
