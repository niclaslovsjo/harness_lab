# Study 01 in plain words

*What we are trying to find out, why it is worth knowing, what we have learned so far, and what comes next. No prior knowledge needed. Status: 2026-12-11.*

The detailed records are in the [lab notebook](iterations/), the [final test](final_test.md) and the [progress report](progress_report.md). This page is the map.

---

## 1. The idea in one picture

An AI agent is a language model plus a **harness**: the program around the model that decides what the model sees, which tools it may use and which instructions it gets. Two agents with the same model but different harnesses can behave very differently.

To know how good a harness is, you normally **run it on many tasks** and count successes. That is slow and expensive. Our idea is a shortcut: **ask each harness a few quick, standard questions** and compare the answers. If two harnesses answer alike, do they also succeed and fail on the same tasks?

```mermaid
flowchart LR
    H["Two harnesses<br/>A and B"]
    H -->|"cheap: 18 minutes"| P["Ask the same<br/>quick questions<br/>(probes)"]
    P --> F["How different are<br/>their answers?<br/>(fingerprint distance)"]
    H -->|"expensive: hours"| R["Run them on many<br/>new tasks"]
    R --> O["How differently do<br/>they succeed?<br/>(outcome distance)"]
    F -. "Does the cheap number<br/>predict the expensive one?" .-> O
    style F fill:#dbeafe,stroke:#2563eb
    style O fill:#ffedd5,stroke:#ea580c
```

**The research question:** does the cheap number on the left predict the expensive number on the right, on tasks the harnesses have never seen, and better than simply looking at how the harnesses are configured?

## 2. The words we use

| Word | What it means | Everyday comparison |
|---|---|---|
| **Harness** | The program around the model: memory, instructions, tools. | The car around the engine. |
| **Task / template** | A database question the agent must answer with SQL. A template is a *kind* of question; a seed picks one concrete database. | One kind of exam question, with different numbers each time. |
| **Probe** | A frozen moment in the middle of a task. We show it to the harness and read off what it would do next (and how sure it is). Nothing is run. | Stopping a driver at a junction and asking "left or right?" |
| **Fingerprint** | All probe answers of one harness, stacked into one list of numbers. | A driver's answers to 24 junction questions. |
| **Fingerprint distance** | How different two harnesses' fingerprints are (0 = identical). | How often two drivers would choose differently. |
| **Outcome distance** | How differently two harnesses actually succeed, task by task. | Whether two drivers arrive at the same destinations. |
| **Baseline** | A simpler competing predictor the fingerprint must beat. The main one (B2) looks only at the settings: "these two differ in memory, so they are far apart." | Guessing from the car's spec sheet instead of watching it drive. |
| **Spearman** | A score from −1 to +1: do two lists put things in the same order? +1 = exactly the same order, 0 = no relation. | |

Our **panel** is eight harnesses built from three on/off settings: **memory** (sees only the last step, or the full history), **instructions** (a strategy text or not) and a **reminder** to check the result before submitting. The names `H000` … `H111` spell these out. Eight harnesses give 28 pairs to compare.

## 3. Why this is worth knowing

- **Speed.** Fingerprinting the whole panel took 18 minutes. Running the final test took almost 3 hours, and a trustworthy test needs more (see section 6).
- **Design.** If the shortcut works, you could screen many harness ideas cheaply and only run the promising ones in full.
- **Understanding.** If behavior at a few decision points predicts success, it tells us *which* decisions matter.
- **The comparison is fair only against a strong rival.** Configuration alone (B2) is free. The fingerprint is only useful if it knows something the configuration does not.

## 4. How we test it honestly

The easiest way to fool yourself is to tune the method until it looks good on the data you test it on. So we fixed everything in advance:

```mermaid
flowchart LR
    A["Development<br/>6 templates<br/>build and tune"] --> B["Freeze<br/>probes, baselines,<br/>analysis and the<br/>meaning of every<br/>outcome written down"]
    B --> C["Final test<br/>12 never-seen<br/>templates<br/>run once"]
    C --> D["Replication<br/>12 more new<br/>templates"]
    style B fill:#f3f4f6,stroke:#6b7280
    style C fill:#dbeafe,stroke:#2563eb
    style D fill:#ffedd5,stroke:#ea580c
```

Before each run we wrote a table of the form "if the result is X, it means Y, and we do Z", and committed it. The result then picks a row; we cannot move the goalposts afterwards.

## 5. What happened

![How well each predictor ranked the harness pairs, in the final test and the replication](figures/predictors.svg)

**Final test (blue): support.** The fingerprint ranked the 28 pairs almost perfectly (+0.89), clearly ahead of the configuration baseline (+0.77). The difference, +0.12, had an uncertainty range of +0.03 to +0.18, entirely above zero. That is the row "support" of our pre-written table.

*Where the lead came from.* Memory dominated the outcomes, and both predictors knew that: both put every "different memory" pair above every "same memory" pair. The fingerprint won on the finer order *inside* those groups, for example whether H011 and H110 differ more than H000 and H101. The configuration has no opinion about that; the fingerprint's opinion was right. (An earlier explanation of ours, that the fingerprint simply weighted memory more, was wrong and is corrected in the records.)

**A side experiment: sharper questions predicted worse.** We built a second set of probes at the exact moments where harnesses had split apart on the development tasks. They told the harnesses apart far better, but predicted *worse*. Questions tied to particular tasks carry what is particular to those tasks, which does not carry over to new ones. **Telling harnesses apart is not the same as predicting them.**

**Replication (orange): it did not hold.** On twelve fresh templates *every* predictor fell to about +0.3, and the fingerprint's lead vanished (−0.01, range −0.28 to +0.13). The next section explains why.

## 6. Why the replication failed: the target moves

![Successes per template and harness, final test and replication](figures/outcomes.svg)

Look at the two grids. Almost every cell is 0 or 4: the agent **either always or never** solves a given task with a given harness. So each template acts like a single coin flip per harness.

- **Final test (left):** the flips lined up with one setting. Short memory fails, full memory succeeds. The pattern is clear, so the "right answer" was stable.
- **Replication (right):** the flips are scattered. `nights_per_guest` is solved by H000 but not H001; `average_order_total` by H001 and H100 only. No single setting explains it.

With only twelve coin flips per harness, the outcome distance mostly reflects **which twelve tasks we happened to pick**. We checked this directly: split the replication templates at random into two halves of six, and the two halves agree on the outcome distances at only 0.18. The final test and the replication agree with each other at only 0.22.

**No predictor can hit a target that jumps this much.** That is why everything landed near 0.3. It is not mainly the fingerprint that failed; the yardstick was too short.

## 7. How long the yardstick has to be

![How agreement between two independent template sets grows with the number of templates](figures/reliability.svg)

From the 24 templates we now have, we can measure how well two independent sets of k templates agree, and extrapolate with a standard formula (Spearman–Brown):

| Templates per set | Agreement |
|---|---|
| 12 (what each of our tests used) | about 0.5 |
| **about 45** | **0.8 (good)** |
| about 100 | 0.9 (very good) |

Good news: because outcomes are all-or-nothing, **one attempt per template is almost as informative as four**. 45 templates × 8 harnesses = 360 runs, about the same compute as the final test. The real cost is writing and checking 45 new templates.

## 8. The long yardstick: 400 real-world questions

So we built one. Spider is a public collection of database questions written by other people, over real-world databases we had never used (concerts, pets, flights, ...). We took 40 databases × 10 questions and ran all eight harnesses once on each: 3,200 attempts, about 18 hours on the laptop.

**First, check the yardstick.** Split the 40 databases into two random halves of 20 and compare the outcome distances: they agree at 0.87, which corresponds to **0.93 for all 40**. Far above the 0.8 we required, and far above the 0.18 of the replication. The target now stands still.

**Then, the comparison.**

| Predictor | How well it ranks the 28 pairs |
|---|---|
| Running the harnesses on 24 other templates (expensive) | +0.87 |
| **The fingerprint** (measured only on our own small databases) | **+0.85** |
| The configuration, with learned weights | +0.76 |
| Sharper, task-specific probes (bank v2) | +0.76 |
| Counting differing settings | +0.43 |
| Text similarity of the prompts | +0.07 |

- **The fingerprint works on tasks it has never seen, in domains it has never seen.** That is the first firm "yes" of the study.
- **It is not clearly better than the configuration.** Its lead of +0.09 is within the uncertainty (−0.09 to +0.24). In this panel memory decides most outcomes, and knowing which harnesses have full memory already gets you most of the way.
- **Sharper questions predicted worse, for the third time.** Telling harnesses apart is still not the same as predicting them.

The full story of this test, with figures: [spider_result.md](spider_result.md).

## 9. Where we stand

| | |
|---|---|
| **Does behavior predict outcome differences on unseen tasks?** | Yes, on a reliable yardstick and in new domains. |
| **Better than the configuration?** | Not detectably, in this panel. One setting dominates, so there is little left for behavior to add. |
| **Was the failed replication a real failure?** | Mostly no: with a reliable target the numbers of the first test came back. |
| **What would settle the remaining question?** | A more varied panel in which no single setting decides most outcomes. |

## 10. Ideas for the next study

Steps 1–3 below are now done (section 8); step 4 is the open one.

```mermaid
flowchart TD
    S1["1. Build a reliable yardstick<br/>45–100 new templates, 1 attempt each"] --> S2["2. Check it first<br/>do two halves agree at 0.8 or more?"]
    S2 -->|yes| S3["3. Compare fingerprint vs<br/>configuration again<br/>(same frozen fingerprints)"]
    S2 -->|no| S1
    S3 --> S4["4. Second panel<br/>settings other than memory,<br/>so one factor does not decide everything"]
    style S1 fill:#dcfce7,stroke:#16a34a
    style S3 fill:#dbeafe,stroke:#2563eb
```

Other ideas worth considering later:

- **Graded instead of pass/fail outcomes.** Partial credit (how close the answer was) would turn each coin flip into a measurement and could cut the number of templates needed.
- **More variety per harness.** Sampling with some randomness would let each harness show its *tendencies* instead of one fixed path.
- **Keep the probes generic.** The first, hand-written probe set (general situations: exploring, remembering, handling errors, silent mistakes) transferred better than task-specific ones.

The choice of next step is the project owner's.
