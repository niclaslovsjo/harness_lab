# Does behavior predict performance? The result on 400 real-world questions

*Plain-language summary of [iteration 07](iterations/07_spider.md) (2026-12-12). New to the project? The [overview](explainer.md) explains the background.*

---

## The hypothesis in one minute

An AI agent is a language model wrapped in a **harness**: the program around the model that decides what it sees (instructions, memory of earlier steps, feedback) and which tools it may use. The same model in different harnesses can behave and perform very differently.

Today the only way to know how a harness performs on a task is to **run it on that task**. That is slow and expensive, and it says nothing about tasks you have not tried yet.

**The hypothesis:** if you watch *how* a harness behaves on a small, fixed set of test situations (its **fingerprint**), you can predict how differently two harnesses will perform on tasks they have never seen, better than by just reading their configuration files.

```mermaid
flowchart LR
    A["8 harnesses<br/>(same model, different settings)"] --> B["Fingerprint<br/>how each one behaves<br/>in 24 fixed test situations"]
    B --> C["Prediction<br/>which pairs of harnesses<br/>will perform differently"]
    A --> D["Run them on<br/>400 unseen real-world questions"]
    D --> E["Truth<br/>which pairs actually<br/>performed differently"]
    C -.->|"compare"| E
    style B fill:#dbeafe,stroke:#2563eb
    style E fill:#dcfce7,stroke:#16a34a
```

The honest competitor is the **configuration**: each harness is defined by three switches (memory short/full, strategy instructions off/on, a reminder off/on). A simple formula that knows which switches differ, with weights learned from earlier runs, is a strong and free predictor. The fingerprint has to beat it to show that *behavior* tells us something the settings do not.

## Why we needed a new test

Our first test, on 12 hand-written task types, came out in favor of the fingerprint. A replication on 12 new task types did not. The reason turned out to be the answer key, not the predictors: with only 12 task types, the "true" differences between harnesses changed a lot with which tasks happened to be picked. **A target that moves cannot be hit.**

So this time we used **Spider**, a public collection of database questions written by other researchers, over real-world databases (concerts, pets, flights, ...) that our harnesses and fingerprints had never touched. We ran 40 databases × 10 questions × 8 harnesses = **3,200 attempts** (18.5 hours on a laptop, zero crashes). Everything, including what each outcome would mean, was written down and committed before the run.

## Step 1: Is the answer key stable now?

Before reading any result we checked the yardstick: split the 40 databases into two random halves and see whether both halves tell the same story about which harness pairs differ.

![Agreement between halves: replication 0.18, Spider halves 0.87, all 40 databases 0.93](figures/spider_yardstick.svg)

**Yes.** The two halves agree at 0.87, which corresponds to **0.93 for all 40 databases**, well above the 0.8 we required in advance (the replication managed 0.18). This time the results can be read.

## Step 2: What happened on the tasks

![Success rate per harness: about 43 % with short memory, about 56 % with full memory](figures/spider_success.svg)

Memory is the one setting that matters: harnesses with full memory solve about 14 percentage points more questions. The other two switches barely change anything on these tasks. Keep this in mind; it explains the main result.

## Step 3: Which predictor got it right?

Each predictor ranks the 28 pairs of harnesses from "will perform most alike" to "will perform most differently". We score it by how well that ranking matches the truth (Spearman correlation: 1 = perfect order, 0 = no relation).

![Spearman per predictor in the final test, the replication and Spider](figures/spider_predictors.svg)

The final test's picture **comes back** on the reliable yardstick: fingerprint +0.85 (then +0.89), configuration +0.76 (then +0.77). The replication's collapse to about +0.3 was the short yardstick, not the predictors.

Here is what that looks like, one dot per harness pair:

![Scatter of predicted vs actual distance for the fingerprint and the configuration](figures/spider_scatter.svg)

Both predictors separate the big groups (pairs that differ in memory, purple, are far apart in outcomes). Inside the groups, the configuration has only a few possible answers; the fingerprint gives each pair its own prediction. The dashed trend line is the prediction rule in its simplest form: the further apart two harnesses are in behavior, the more differently they perform.

### The same thing as a space

Distances between eight harnesses can be drawn as a map: each harness is a dot, and dots that are close are similar. We draw three maps of the same eight harnesses, one from each kind of information, and turn them to face the same way:

![Three maps of the eight harnesses: settings, behavior, outcome](figures/spider_maps.svg)

- **Map 3 (outcome)** is the truth. Short-memory harnesses (grey) are bunched together on the right: on Spider they all perform about the same. Full-memory harnesses (blue) are far away on the left and split into two pairs: with strategy instructions (H110, H111) and without (H100, H101).
- **Map 2 (behavior)**, measured weeks earlier on different databases, has the same layout: the same left–right split, the same two blue pairs. That is what "the fingerprint predicts" means.
- **Map 1 (settings)** has the same coarse layout too, because the switches that matter (memory first, then instructions) are the ones the configuration knows about. That is why the fingerprint cannot clearly win in this panel: all three maps share one dominant direction, memory.

## Step 4: The answers, with their uncertainty

With 28 pairs, numbers wobble. To see how much, we redid the analysis 2,000 times on resampled sets of databases. A difference counts only if its whole 95 % range lies on one side of zero.

![Forest plot of the five answers with 95 % ranges](figures/spider_contrasts.svg)

| Question | Answer |
|---|---|
| Does the fingerprint predict performance on unseen real-world tasks? | **Yes.** +0.85, range +0.31 to +0.91 |
| Does it predict **better than the configuration**? (the main question) | **Not shown.** +0.09, range −0.09 to +0.24 |
| Is it as good as actually running the harnesses on 24 other task types? | **Yes, about equal**, without running any tasks |
| Is it better than simply counting differing settings? | **Yes.** +0.42 |
| Do sharper, task-specific test situations predict better? | **No, worse** (third time in a row) |

## What it means

**The good news.** The fingerprint was measured only in our own small shop and staff databases, yet it predicts how differently the harnesses perform on 40 unrelated real-world databases. Behavior measured in one place carries over to tasks and domains it has never seen. That is the first firm "yes" of the study.

**The limit.** It does not clearly beat the configuration. The reason is visible in Step 2: in this panel one switch (memory) decides most of the outcome differences, and a formula that knows about memory already gets most of the answer. There is little left over for behavior to explain, so the panel cannot tell the two apart.

**A lesson that keeps repeating.** Test situations designed to tell harnesses apart as sharply as possible predict *worse*. Telling harnesses apart is not the same as predicting them.

## What we cannot conclude

- One panel (8 harnesses, 28 related pairs), one small model (Qwen3 4B), one kind of task (SQL questions).
- Spider is public and may have been in the model's training data. This affects all harnesses alike, since we compare differences between them.
- "Not better than the configuration" holds for *this* panel, where one setting dominates. It says nothing yet about harnesses that differ in many subtle ways, which is exactly where a fingerprint would be most useful.

## What next

The result points to one clear test: a **more varied set of harnesses in which no single setting decides most outcomes**, measured on the same reliable Spider yardstick. Only there can behavior and configuration be told apart.

---

*Numbers: [iteration 07](iterations/07_spider.md), raw data in `results/spider_main/`, analysis in `results/analysis_spider/`. Figures are drawn from the analysis file by [`figures/make_spider_figures.py`](figures/make_spider_figures.py).*
