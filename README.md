# Harness Lab

**Towards a mathematical foundation for training agentic systems.**

> Can we represent an agent harness mathematically so that distances between harnesses predict differences in behavior on unseen tasks?

**Status:** Research proposal and experimental protocol. The Study 01 infrastructure is implemented and the first milestone has been reached. Calibration iterations 00–04 are finished (see [lab notebook](studies/01_geometry/iterations/)) and the probe bank is frozen and the fingerprints of the study panel are measured; the protocol was frozen on 2026-12-11 ([FROZEN.md](studies/01_geometry/FROZEN.md)) and the one-time final test on the 12 held-out templates has been run and analysed ([results](studies/01_geometry/final_test.md)): pilot-level support within this panel, which **did not replicate** on twelve fresh templates ([iteration 06](studies/01_geometry/iterations/06_replication.md)). On a reliable yardstick of 400 real-world Spider questions the fingerprint predicts outcome differences well (+0.85) but not detectably better than the configuration ([iteration 07](studies/01_geometry/iterations/07_spider.md)). A decisive panel without the memory factor gave outcome differences too small to measure reliably on 320 questions, so the main question is still open ([iteration 08](studies/01_geometry/iterations/08_decisive_panel.md)). **New here? Start with the [plain-language overview](studies/01_geometry/explainer.md); the latest result is summarized in [plain words with figures](studies/01_geometry/spider_result.md).**

## 1. Motivation

An AI agent is more than its language model. Its instructions, memory, tools, context construction and execution logic all influence what it does.

Our long-term goal is to investigate whether these systems can be trained systematically, without updating the underlying language model's weights. Rather than treating every harness modification as an isolated software engineering experiment, we want to learn a mathematical structure that makes previous modifications informative about future ones.

The first study investigates one building block: **behavioral geometry**. Automatic optimization, compositionality and transfer between models are future research questions, not requirements for this study.

## 2. Research question

Can a behavioral fingerprint, constructed from a fixed set of diagnostic decision situations, predict how differently two harnesses perform on independent tasks, beyond what we can infer from their configurations alone?

```mermaid
flowchart TD
    M[Fixed local LLM] --> A[Harness A]
    M --> B[Harness B]
    A --> P[Same diagnostic probes]
    B --> P
    P --> Z[Behavioral fingerprints]
    Z --> D[Mathematical distance]
    A --> E[Independent full-task evaluations]
    B --> E
    E --> Y[Observed performance difference]
    D --> V{Does distance predict difference?}
    Y --> V
```

**Hypothesis:** Harnesses with similar tool-choice and tool-argument fingerprints tend to have similar task-specific success probabilities on previously unseen tasks. The combined fingerprint should provide information beyond a structural distance calibrated on previous evaluations.

This is not a claim that nearby harnesses are equally good, or that a distance reveals the direction of improvement. Those are separate questions.

## 3. Experimental environment: Mini Data Agent

A small data analysis agent interacts with a procedurally generated, read-only SQLite database. Its task is to produce the correct result table for a natural-language analytical question.

For example:

```text
Task: Calculate total revenue per customer.

Customers                  Orders
id   name                  customer_id   amount
1    Alice                 1             100
2    Bob                   2              70
                           1              50

Expected result (hidden from the agent):
Alice    150
Bob       70
```

The environment exposes four tools:

| Tool | Purpose |
|---|---|
| `list_tables()` | Discover available tables. |
| `inspect_schema(table)` | Inspect column names and types. |
| `execute_sql(query)` | Run a read-only query; return a bounded result or error. |
| `submit_result()` | Submit the most recent successful query result and terminate. |

Tasks cover simple filters, aggregations, joins and rankings. Database schemas, values and task instances are generated from seeded templates. A reference query produces the hidden ground truth. The final test uses entire held-out task templates that are never run during development and never excluded because of their results ([protocol decision P1](studies/01_geometry/protocol.md)).

The evaluator compares result tables deterministically, using predefined column mappings, row multiplicity, ordering requirements and numeric tolerances. The agent never receives correctness feedback during a run. Invalid actions, missing submissions and budget exhaustion count as failures. No LLM judge is involved.

## 4. The agent and its harness

```mermaid
flowchart TD
    T[Task + raw execution history] --> H
    subgraph H[Harness: variable]
        C[Context construction]
        C --> I[Instructions + memory + feedback]
        I --> R[Model invocation and action selection]
    end
    R --> M[Qwen3 4B: frozen weights]
    M --> R
    R --> E[Environment: execute tool]
    E --> O[Observation or error]
    O --> T
    E --> S[Submit result]
    S --> G[Deterministic evaluator]
```

The harness maps the task and execution history into model inputs, selects actions, generates tool arguments and dispatches tools. The environment owns database state and the raw event log. The harness controls which parts of that log the model sees.

### Initial harness space

We vary three binary factors in a complete factorial design:

| Factor | Level 0 | Level 1 |
|---|---|---|
| M — Memory | Current task and latest event only | Current task and full event history |
| I — Instructions | Generic task instructions | Explicit inspect, query and check strategy |
| F — Check reminder | Closing line `What is the next action?` | The same line plus a reminder to check, before submitting, that the result answers the question |

*Protocol change (iterations 03–04):* in panel v1 the low memory level showed only the latest event under a different header, and F was error feedback (raw database error vs. structured category and hint). Error feedback never changed an outcome, and the old short-memory condition never succeeded, so the panel was revised ([iteration 03](studies/01_geometry/iterations/03_memory_window.md), [iteration 04](studies/01_geometry/iterations/04_check_reminder.md)). In panel v2, M = 0 shows the latest step under the header `Steps {first}-{last} (earlier steps are hidden):`, and error messages are raw in all harnesses.

This produces eight executable harnesses: `H000` through `H111`. Each bit corresponds to M, I and F, respectively. `H000` is the structural baseline, not an assumed worst performer.

All other components are fixed: model checkpoint and quantization, tokenizer, tool definitions, action encoding, argument generation protocol, decoding settings, environment and resource limits. The check reminder is the same fixed sentence for every task; it must not expose ground truth or hidden schema information.

## 5. Behavioral probes

A probe is a **standardized execution history ending at a decision point**. It contains the task, raw events and the common action set. It is not a new task to complete.

```text
Task: Calculate total revenue per customer.

History:
  list_tables()              -> customers, orders
  inspect_schema(orders)     -> customer_id, amount
  execute_sql(...)           -> ERROR: unknown column 'revenue'

Measure the next tool choice:
                           Harness A     Harness B
  list_tables                  10%           3%
  inspect_schema               25%          85%
  execute_sql                  60%          10%
  submit_result                 5%           2%
```

*Illustrative probabilities, not measured results.*

Replay the same raw history into every harness, allowing each to construct its own context. Do not copy one harness's rendered prompt into another. Probes include information discovery, multi-step memory, successful queries, ambiguous next steps and error recovery. Include both controlled histories and histories collected from development trajectories. Freeze a common probe bank before examining holdout results.

### Measuring the policy

Use a two-stage action protocol in both probes and full evaluations:

1. Select one of four tools using a constrained, single-token action encoding.
2. If required, generate its arguments using a fixed decoding protocol.

Read the next-token logits directly from the local model and normalize over the four action tokens using a fixed temperature. Verify that each token is distinct in the actual prompt context. Disable thinking mode for the initial experiment, and do not generate a hidden reasoning sequence before tool selection.

The resulting distribution is exact for this constrained tool-choice policy, conditional on the supplied history and numerical inference settings. Direct logits remove Monte Carlo noise from this measurement, not uncertainty arising from probe selection or task variation.

### Two levels of behavioral measurement

Tool choice alone can miss an important change: two harnesses may both choose `execute_sql`, yet one generates a correct query while the other repeats an error. We therefore measure two distinct aspects of the policy.

```mermaid
flowchart TD
    P[Shared task and execution history] --> H[Harness-specific context]
    H --> T[Level 1: tool-choice distribution]
    H --> A[Level 2: conditional SQL candidate scores]
    T --> Z[Combined fingerprint]
    A --> Z
    Z --> E[Independent full-task evaluation]
```

**Level 1 — Tool choice:** Record probabilities for all four tool tokens on every probe.

**Level 2 — Tool arguments:** On a subset of SQL-relevant probes, fix the selected tool to `execute_sql` and score a small shared set of candidate SQL strings using teacher forcing. Candidates are defined before measurement: for example, a correct query, a query that repeats a known column error, and a syntactically valid but logically incorrect query.

```text
Example: the task is to calculate total revenue per customer.
Known schema: orders(customer_id, amount)
Previous error: no such column: revenue

Candidate 1: SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id
Candidate 2: SELECT customer_id, SUM(revenue) FROM orders GROUP BY customer_id
Candidate 3: SELECT customer_id, COUNT(amount) FROM orders GROUP BY customer_id
```

Use the same argument-generation context and output format as in the actual agent, with the tool selection fixed. Score each candidate token sequence (including its defined termination marker) under the fixed argument policy. Candidates are not shown to the model as a multiple-choice list and are never supplied to full-task evaluations. Use distinct complete candidate outputs that fit the argument budget. Construct and check the candidates using development tasks only; use reference queries and targeted data cases to verify their intended correctness or failure modes.

For candidate tokens $c_{1:L}$, the conditional sequence log probability is:

$$
\ell_H(c\mid s,a)=\sum_{r=1}^{L}\log p_H(c_r\mid s,a,c_{<r}).
$$

Use the same temperature and any decoding constraints as in the argument-generation policy. For the pilot, use positive fixed temperatures and no top-k/top-p truncation for arguments. Normalize sequence probabilities over the fixed candidate set using a numerically stable softmax of the log scores. This is a **candidate-conditioned distribution**, not the probability of producing correct SQL in general. Other valid SQL programs may be absent from the candidate set; sequence length and output formatting can also affect scores. Report length-normalized log-score comparisons as a sensitivity analysis, not as probabilities of complete outputs.

This is a deliberately conditional measurement: it captures how the harness uses `execute_sql` even when its probability of choosing that tool is low. The combined fingerprint is a diagnostic representation, not an exact joint distribution over tools and all their arguments. Neither level requires sampling in this controlled measurement protocol.

## 6. Mathematical representation

### Tool-level geometry

For harness $H$, let $p_H(a\mid s_j)$ be the probability of tool $a$ at probe history $s_j$. With $J$ shared probes and $K=4$ tools, construct:

$$
P_H[j,a] = p_H(a\mid s_j), \qquad \sum_a P_H[j,a]=1.
$$

The behavioral fingerprint is the vectorized square-root probability matrix:

$$
z_H=\frac{1}{\sqrt{J}}\operatorname{vec}(\sqrt{P_H}).
$$

Define the tool-level distance:

$$
d_{\mathrm{tool}}(H_i,H_j)=\frac{1}{\sqrt{2}}\|z_{H_i}-z_{H_j}\|_2.
$$

This is the root mean squared Hellinger distance across the shared probes, bounded between zero and one. Identical probe behavior implies zero distance, even if the implementations differ. It is therefore a pseudometric on executable harnesses. The square-root transformation also gives us a common coordinate system for future studies of modification vectors.

### Argument-level and combined geometry

Let $C_j$ be the fixed SQL candidate set for argument probe $j$. For $J_A$ such probes, define:

$$
R_H[j,c]=\frac{\exp(\ell_H(c\mid s_j,\texttt{execute_sql}))}{\sum_{c'\in C_j}\exp(\ell_H(c'\mid s_j,\texttt{execute_sql}))}.
$$

With a common candidate ordering across harnesses, define the argument fingerprint as the concatenation of the square-root distributions, scaled by $1/\sqrt{J_A}$. Its Hellinger-based distance $d_{\mathrm{arg}}$ is constructed in the same way as the tool-level distance.

The initial combined representation weights the two blocks equally:

$$
z_H^{\mathrm{combined}}=\frac{1}{\sqrt{2}}[z_H^{\mathrm{tool}};z_H^{\mathrm{arg}}],
\qquad
d_{\mathrm{combined}}^2=\tfrac12 d_{\mathrm{tool}}^2+\tfrac12 d_{\mathrm{arg}}^2.
$$

Here $z_H^{\mathrm{tool}}=z_H$ as defined above. Equal block weighting is a prespecified starting point, not an assumption that both behaviors are equally predictive. Compare all three representations; do not select a weight using test outcomes.

PCA or multidimensional scaling may be used for illustration. All quantitative analysis uses the original fingerprint space, not its two-dimensional projection.

## 7. Independent validation

Probe histories and evaluation tasks must not overlap. Development tasks are used to verify model competence, tune task difficulty and construct the probe bank. A separate calibration/validation task set is used to fit structural weights, construct the few-shot baseline and select any analysis settings. The final test set remains untouched until those settings are frozen. It consists of entire task templates, designed and committed before the last calibration iterations, never run during development, and never filtered by results ([protocol.md](studies/01_geometry/protocol.md), P1). Pilot evaluation tasks are development data for the eventual confirmatory study; they must not be reused as confirmatory holdout tasks.

For every harness $H_i$ and held-out task $t$, estimate its success probability $q_i(t)$ using repeated, seeded executions. The target distance is:

$$
d_Y(H_i,H_j)=\sqrt{\frac{1}{T}\sum_{t=1}^T[q_i(t)-q_j(t)]^2}.
$$

This preserves task-specific differences rather than reducing a harness to one aggregate success rate. With few repetitions the plug-in distance is noisy and upward-biased. Report it as descriptive and use independent replicate halves to estimate the squared distance with reduced bias:

$$
\widehat{d_Y^2}=\frac{1}{T}\sum_t
(\hat q_i^{(1)}(t)-\hat q_j^{(1)}(t))
(\hat q_i^{(2)}(t)-\hat q_j^{(2)}(t)).
$$

The two halves must be independent; the estimate can be negative due to sampling noise. Do not silently truncate negative values in the primary analysis.

### Baselines and representation variants

| ID | Representation | Distance |
|---|---|---|
| B1 | Unweighted structural | Normalized Hamming distance between M/I/F configurations. |
| B2 | Learned structural | Nonnegative, calibrated weights for the three binary factor differences. |
| B3 | Textual | Cosine distance between fixed text embeddings of canonical harness specifications. |
| B4 | Few-shot evaluation | Distance between task-outcome fingerprints on a small, disjoint calibration set. |
| M1 | Tool-level behavior | Hellinger distance over tool-choice probes. |
| M2 | Argument-level behavior | Hellinger distance over SQL candidate-conditioned distributions. |
| M3 | Combined behavior | Equal-weight combination of M1 and M2 in squared distance. |

B2 is essential: a behavioral representation should not receive credit for merely discovering that one known configuration factor matters more than the others. Fit nonnegative, regularized weights on calibration outcomes only, using the squared target-distance estimator and a prespecified regularization rule. For example, fit an intercept-free regression on the three binary indicators of factor differences, shrinking coefficients toward a common weight. Use the resulting weighted sum as a structural score (or normalize weights to sum to one for a weighted Hamming distance). If all fitted weights are zero, report the baseline as uninformative. B2 and B4 may reuse the same calibration runs; never fit them to final test outcomes. B4 is the most important practical alternative because a small number of full evaluations may be more informative than probing.

**Primary analysis:** Compare the Spearman rank association between M3 and the independently estimated squared outcome distance with the corresponding association for B2. Report the difference in correlations and its uncertainty, not just the two individual correlations. M1 and M2 are ablations that test whether argument-level probing adds information beyond tool choice. Report B1, B3 and B4 as additional comparisons, highlighting M3 versus B4 at comparable measurement budgets. A constant distance vector or insufficient variation makes a rank association undefined; report this rather than substituting a zero.

Use a task-family-aware paired bootstrap for uncertainty where enough independent families exist, resampling tasks/families jointly across all harnesses and re-estimating the target distances; report uncertainty conditional on the frozen fingerprints and fitted calibration baselines. A larger study can separately quantify calibration and probe-selection uncertainty. The 28 pairwise distances from eight harnesses are not 28 independent observations. Results are conditional on this harness panel, not evidence of population-wide generalization. The pilot cannot support strong inferential claims.

As a secondary diagnostic, inspect aggregate success-rate differences and task-family-specific outcomes. Two harnesses can have identical average success rates but solve different tasks; the task-level outcome distance above is the primary target.

Compare the total measurement cost of each method, including probe construction inference, candidate scoring, text embedding and calibration runs as applicable. Report forward passes, processed tokens and wall-clock time; a teacher-forced sequence pass is not equivalent to a single-token decision pass. For the practical comparison against B4, examine performance across comparable measured compute budgets, using additional calibration runs only if needed. If budgets cannot be matched in the pilot, report the mismatch rather than claiming sample-efficiency gains.

A complementary plot reports pairwise behavioral distance against the held-out squared outcome-distance estimates. If the combined representation does not outperform simpler baselines, report that rather than treating a visually compelling embedding as evidence. Stronger claims about prediction for previously unseen harnesses require a larger design and separate held-out configurations.

## 8. First pilot

Start small enough to debug on a single MacBook. The following counts are provisional, not a power calculation.

| Item | Pilot target |
|---|---:|
| Harnesses | 8 |
| Diagnostic probes | 24 |
| Tool-choice probe forward passes | 192 |
| SQL argument probes (subset of the 24) | 12 |
| SQL candidates per argument probe | 3 |
| SQL candidate sequence-scoring passes (unbatched) | 288 |
| Separate pilot evaluation tasks | 12 |
| Repetitions per task and harness | 4 |
| Full pilot evaluation episodes | 384 |
| Disjoint calibration tasks (B2/B4) | 4 |
| Calibration repetitions per task and harness | 4 |
| Additional calibration episodes | 128 |

The pilot is for feasibility, not confirmation. The counts correspond to 192 tool-choice measurements and 288 candidate sequence scores, or 480 logical inference passes if scored separately without batching or cache reuse. Actual compute depends on sequence length and implementation. The 384 pilot evaluation episodes are unchanged; the 128 disjoint calibration episodes are additional and can wait until the feasibility checks pass. Four calibration tasks and four repetitions are deliberately small and may not support reliable weight estimation.

Check that the model can solve some but not all tasks, that action and candidate distributions are not universally saturated, and that each factor is actually exercised. In particular, check whether the latest-event memory condition makes most tasks impossible, or whether the geometry simply separates into two memory-defined clusters. If so, revise the memory contrast to a bounded recent-history window versus full history during development, then freeze it and regenerate measurements before confirmation. Report the main effects and within-memory-group patterns as exploratory diagnostics. Check candidate score sensitivity to length and equivalent SQL formulations. Measure runtime and token use. Before collecting confirmatory data, freeze the protocol, set sample sizes based on pilot variability and specify the desired precision of the primary contrast.

Use a shared limit of 12 tool calls per episode and a fixed argument-token limit (initially 128 per call), plus a context limit verified to accommodate the full-history condition without truncation. Log actual input and generated tokens, forward passes and wall-clock time; a common tool-call limit is not the same as a common compute cost. Adjust these limits only during development. Do not scale the experiment if the small model cannot reliably use the tool protocol.

## 9. Implementation

- **Language:** Python
- **Local inference:** Apple MLX / `mlx-lm` on Apple Silicon; the MLX buffer cache is capped at 1 GB and cleared after each model call (memory reuse only, outputs unchanged), so long runs fit on a 16 GB machine
- **Model:** Qwen3 4B, 4-bit ([`mlx-community/Qwen3-4B-4bit`](https://huggingface.co/mlx-community/Qwen3-4B-4bit)); the checkpoint revision is pinned in `studies/01_geometry/configs/model.json`
- **Environment:** SQLite with read-only, resource-bounded queries
- **Analysis:** NumPy, SciPy, scikit-learn
- **Data:** JSONL event traces, Parquet measurements

No external agent framework, cloud infrastructure, API keys or model training required. Local computation still has a time and energy cost.

```text
harness_lab/
├── README.md
├── pyproject.toml               # Python 3.12, managed with uv
├── src/harness_lab/
│   ├── environment.py           # SQLite database, tools, development task templates, evaluator
│   ├── heldout.py               # Held-out test templates (used once, in the final test)
│   ├── heldout2.py              # Replication templates (used once, in iteration 06)
│   ├── spider.py                # Spider questions as tasks: adapter, grading, eligibility rules (iteration 07)
│   ├── harness.py               # Interpreter: turns a harness YAML into model input
│   ├── model.py                 # MLX inference: action logits, candidate scoring, generation
│   ├── probes.py                # History replay and fingerprints
│   ├── probe_bank.py            # The frozen bank of 24 probes (protocol decision P8)
│   ├── geometry.py              # Distances, baselines B1-B4 and the primary analysis (numpy only)
│   ├── evaluation.py            # Full episodes with the two-stage protocol
│   └── provenance.py            # Records the code version behind every result
├── studies/01_geometry/
│   ├── configs/
│   │   ├── model.json           # Pinned checkpoint and decoding settings
│   │   ├── harnesses/H000-H111.yaml   # Study panel v2: complete definition of each harness
│   │   ├── harnesses_v1/        # Panel v1 (iterations 00-02b), kept for reproducibility
│   │   ├── harnesses_v3_candidates/  # 32 generated full-memory candidates for panel v3 (iteration 08)
│   │   └── harnesses_dev/       # Development-only harness variants (e.g. iteration 03 memory windows)
│   ├── protocol.md              # Logged protocol decisions
│   ├── FROZEN.md                # The protocol freeze: what is fixed before the final test
│   ├── heldout_templates.md     # Design rule and list of the 12 held-out test templates
│   ├── explainer.md             # Plain-language overview of the study, with figures
│   ├── spider_result.md         # Plain-language summary of the iteration 07 result, with figures
│   ├── figures/                 # SVG figures of explainer.md and spider_result.md, and the scripts that draw them
│   ├── progress_report.md       # In-depth report: results, tests, reasoning and theory so far
│   ├── iterations/              # Lab notebook: questions, predictions, results
│   ├── milestone.py             # First milestone: one probe, two harnesses
│   ├── run_episodes.py          # Full episodes; --split test is locked until FROZEN.md exists
│   ├── measure_fingerprints.py  # Probe bank x study panel -> tool and SQL-candidate distributions
│   ├── analyze.py               # Behavioral vs. outcome distances; --dry-run on development data
│   ├── run_test.sh              # The one-time final test (held-out templates; locked before the freeze)
│   ├── final_test.md            # Results of the final test
│   ├── bank_v2.py               # Exploratory probe bank v2 (divergence states) and its measurement
│   ├── analyze_bank_v2.py       # Exploratory analysis of bank v2 (protocol P11)
│   ├── replication_templates.md # Design rule and list of the 12 replication templates
│   ├── FROZEN_REPLICATION.md    # What is fixed before the replication
│   ├── run_replication.sh       # The replication run (iteration 06)
│   ├── analyze_replication.py   # Replication analysis with refitted baselines
│   ├── fetch_spider.sh          # Downloads Spider into data/ (git-ignored) and checks its checksum
│   ├── select_spider.py         # Frozen Spider task selection -> spider_tasks.json (indices only)
│   ├── run_spider.py            # Spider episodes: round-robin, resumable; main split locked per panel (FROZEN_SPIDER.md, FROZEN_PANEL_V3.md)
│   ├── run_spider_main.sh       # The long iteration 07 run (keeps the Mac awake)
│   ├── run_panel_v3_main.sh     # The long iteration 08 run (panel v3, k = 8)
│   ├── FROZEN_PANEL_V3.md       # What is fixed before the iteration 08 main run
│   ├── analyze_spider.py        # Reliability gate, then the comparison on Spider
│   ├── make_panel_v3.py         # Generates the 32 panel v3 candidates (iteration 08)
│   ├── select_panel_v3.py       # Chooses panel v3 from candidate fingerprints only (iteration 08)
│   ├── analyze_panel_v3.py      # Iteration 08 analysis: gate, cross-fitted fingerprint vs configuration
│   └── results/                 # Raw measurements, one folder per run
├── studies/02_scaling/IDEAS.md  # Ideas for a second study (harness size x model size); nothing run
├── AGENTS.md                    # Working rules for contributors and AI agents
├── scripts/ollama_chat.py       # Small utility for chatting with a model served by Ollama
└── tests/                       # Includes a golden snapshot of every harness prompt
```

**Harnesses are data.** Each harness is fully defined by one YAML file together with the interpreter version (git commit). The files mark the three fields that vary in Study 01; tests check that all other fields are identical across the eight harnesses and that the rendered prompts match a stored golden snapshot character for character. Every result records the YAML hash and the code commit.

Task templates: `revenue_per_customer` (used in iterations 00–01) and five harder candidates evaluated in [iteration 02](studies/01_geometry/iterations/02_harder_tasks.md), of which only `revenue_from_items` was usable, plus three more evaluated in [iteration 02b](studies/01_geometry/iterations/02b_why_strategy_failed.md), of which `shipped_revenue` was usable. Twelve held-out test templates (`heldout.py`, [design rule](studies/01_geometry/heldout_templates.md)) were never run by any harness before the protocol freeze and have now been used once, for the final test; they can no longer serve as unseen templates for this panel. Twelve further replication templates (`heldout2.py`, [design rule](studies/01_geometry/replication_templates.md)) were used once, in iteration 06. Iteration 07 uses questions from the public Spider dataset (Yu et al., 2018; CC BY-SA 4.0), downloaded by `fetch_spider.sh` and not redistributed here: one database is one task family, one question one task instance, selected by fixed eligibility rules. The probe bank, the baselines B1–B4 (plus B2+) and the analysis are implemented and tested, and were frozen before the final test. Pin dependencies, checkpoint, prompts, seeds and data splits. Save raw action logits, SQL candidate texts and token-level log probabilities, token counts, event histories, results and run configuration so the analysis can be repeated without rerunning inference.

### Running it

Requires an Apple Silicon Mac (MLX) with about 4 GB of free unified memory, and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                                          # install dependencies (Python 3.12)
uv run pytest                                    # run the tests
uv run python studies/01_geometry/milestone.py   # first milestone (downloads Qwen3 4B, ~2.3 GB)
```

Close other programs that hold a model in GPU memory (for example Ollama) before running; otherwise MLX can run out of memory.

### Lab notebook

The study proceeds in small iterations. Each iteration in [`studies/01_geometry/iterations/`](studies/01_geometry/iterations/) states its questions, what each possible outcome would mean and what we would do next, written before anything is run. [`progress_report.md`](studies/01_geometry/progress_report.md) connects the iterations into one in-depth account of the results, the tests, the reasoning and what they mean for the theory.

## 10. Scope and future work

A successful first study establishes evidence that behavior-based distances provide information about unseen task outcomes beyond calibrated structural distances. Practical value additionally requires a favorable comparison with small-scale evaluations under comparable measurement budgets. A negative result is also informative: our probes, tool-choice or candidate-conditioned argument representation may be insufficient. Conclusions apply to this constrained two-stage agent protocol, not automatically to native tool calling, reasoning-enabled models or arbitrary agents.

If supported, the next questions are whether modifications have predictable directions, whether effects compose, and whether a learned geometry helps an optimizer select better executable harnesses under a matched experiment budget. Transfer between language models is another potential extension. None of these claims is established by Study 01.

### Related work — starting points

- [Agent Behavior Maps](https://arxiv.org/abs/2610.30014) — agent behavior representations.
- [Policy Evaluation Networks](https://arxiv.org/abs/2002.11833) — policy fingerprints and value prediction.
- [General Policy Evaluation and Improvement by Learning to Identify Few But Crucial States](https://arxiv.org/abs/2207.01566) — informative probing states.
- [Statistical Inference on Representational Geometries](https://doi.org/10.7554/eLife.82566) — inference on representation distances.
- [Meta-Harness](https://arxiv.org/abs/2603.28052) — automated harness optimization.

These are background reading, not a verified novelty claim. A formal literature review and independent reference checks are required before publication.

---

**First milestone (reached):** run one task with two harness configurations, replay one history, extract two valid action distributions and score the same three SQL candidates under each harness. **Development so far:** on the first task template, the latest-event memory condition never succeeds (0/16) and full memory always succeeds (16/16), with near-deterministic behavior ([iteration 01](studies/01_geometry/iterations/01_memory_and_difficulty.md)). Of five harder templates, four were also solved every time; one (`revenue_from_items`, three tables) split the full-memory harnesses exactly by their instructions ([iteration 02](studies/01_geometry/iterations/02_harder_tasks.md)). On `shipped_revenue` the effect reverses: strategy instructions win, giving the first crossing effect between harnesses. Error feedback has not changed a single outcome in 176 episodes ([iteration 02b](studies/01_geometry/iterations/02b_why_strategy_failed.md)). Changing only the wording of the short-memory header turned 0 of 16 into 8 of 8 on the easy task; with that header, short memory gives 9 of 24 successes on three templates (full memory 17), and the instruction effect depends on the memory setting ([iteration 03](studies/01_geometry/iterations/03_memory_window.md)). A reminder to check the result before submitting changed outcomes in 6 of 24 comparisons (3 better, 3 worse) without ever making the agent check; it replaces error feedback as factor F in study panel v2 ([iteration 04](studies/01_geometry/iterations/04_check_reminder.md)). **Final test (2026-12-11):** on 12 held-out templates (384 episodes), the fingerprint ranked harness pairs by outcome distance better than the pre-registered structural baseline (Spearman +0.89 vs. +0.77; difference +0.12, 95 % CI [+0.03, +0.18]) and far better than a few-shot baseline that cost more compute (+0.24). Both separate the dominant memory factor completely; the fingerprint's advantage comes from ordering pairs within the memory groups. An exploratory probe bank placed where the panel diverged predicted worse ([final test](studies/01_geometry/final_test.md), [iteration 05](studies/01_geometry/iterations/05_divergence_probes.md)). **Replication (iteration 06):** on twelve fresh templates every representation, fingerprint and baselines alike, reached only about +0.3, and the difference vanished (−0.01, CI [−0.28, +0.13]). The outcome geometry itself proved unstable across template sets (two random halves of six templates agree at 0.18), so twelve templates are too few to measure what the fingerprint is meant to predict ([iteration 06](studies/01_geometry/iterations/06_replication.md)). **Reliable test on real-world tasks (iteration 07, 2026-12-12):** on 400 public Spider questions over 40 unseen real-world databases (3,200 episodes), the outcome geometry is reliable (gate 0.93 ≥ 0.8). The fingerprint, measured only on our own databases, predicts the harness pairs' outcome distances (Spearman +0.85, 95 % CI [+0.31, +0.91]) as well as running the harnesses on 24 other templates (+0.87), but not detectably better than the learned configuration baseline (+0.76; difference +0.09, CI [−0.09, +0.24]), because one factor (memory) dominates this panel's outcomes. The divergence-placed bank v2 predicts worse for the third time ([iteration 07](studies/01_geometry/iterations/07_spider.md)). **Decisive panel (iteration 08, 2026-12-14):** memory held constant (full), five other switches varied, and the eight harnesses chosen from probes alone so that fingerprint and configuration disagree as much as possible (agreement −0.05), then run on 320 Spider questions (2,560 episodes). Without memory the harnesses differ little (52–58 % success) and the outcome geometry was not reliable (gate 0.565 < 0.8), so by the pre-set rule the comparison is descriptive only: the fingerprint correlates +0.43 with outcome distances, every configuration baseline ≤ +0.28, which is not evidence ([iteration 08](studies/01_geometry/iterations/08_decisive_panel.md)). **Next:** a longer yardstick for the same panel (about 25 questions per database, by the Spearman–Brown estimate), to be planned in iteration 09. Ideas for a second study on harness size × model size are in [studies/02_scaling/IDEAS.md](studies/02_scaling/IDEAS.md). Establish the geometry before attempting to train the system.
