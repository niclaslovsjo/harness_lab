# AGENTS.md

Instructions for AI coding agents (and humans) working in this repository.
Read this file before making changes. If an instruction here conflicts with a habit, follow this file.

## What this repository is

A research project: can a behavioral fingerprint of an agent harness predict how differently harnesses perform on unseen tasks? The full research question, protocol and design are in [README.md](README.md). Study 01 lives in `studies/01_geometry/`.

## 1. Keep the README current (required)

The README is the public front page of the project. It must always describe the repository **as it is**, not as it was planned.

**In the same commit as any change, check whether the README is still true, and update it if not.** In particular:

| If you change... | ...check these README parts |
|---|---|
| What is implemented or not yet implemented | `Status` line at the top; section 9 "Not yet implemented" |
| Files, folders or module responsibilities | Section 9 directory tree |
| How to install, test or run anything | Section 9 "Running it" |
| Model, checkpoint or inference settings | Section 9 bullet list; `configs/model.json` |
| Harness factors, tools, task templates or limits | Sections 3, 4 and 8 |
| Iteration status (a new iteration, a result, a decision) | `Status` line; the "Next" line at the bottom; [iterations overview](studies/01_geometry/iterations/README.md) |
| The protocol itself (design decisions, analysis plan) | The relevant section, and say so explicitly in the iteration file that motivated it |

Rules for README edits:
- State facts, not plans dressed up as facts. If something is planned, say "planned" or "not yet implemented".
- Never claim results that are not in `studies/*/results/` and documented in an iteration file.
- Keep the research text (motivation, question, mathematics) unchanged unless an iteration explicitly decides to change the protocol.
- No personal information, local paths or secrets.

Before committing, re-read the `Status` line and section 9 and confirm they match the repository.

## 2. Language

Everything in the repository is written in **English**: code, comments, docs, iteration files, commit messages, file names. (Conversation with the project owner may happen in another language; the repository does not.)

## 3. How research work is done: iterations

All experimental work follows the iteration process in [studies/01_geometry/iterations/README.md](studies/01_geometry/iterations/README.md). Summary:

1. Write the iteration file **before** running anything: concepts explained from scratch with concrete examples, why it matters, precise questions, an outcome table (outcome → meaning → decision, with numeric thresholds), the exact command, and what we will not be able to conclude.
2. Get the project owner's approval of the plan.
3. Run. **Do not edit the plan after the run**; only fill in the Result and Decision sections.
4. Record which row of the outcome table occurred and what happens next.
5. Update the iterations overview table and the README (see section 1).

One change per iteration. Observations become questions for later iterations, not conclusions.

Explain things simply. Assume the reader does not know the jargon (harness, probe, logits, saturation, ...): define it, show an example, then use it.

## 4. Harnesses are data

- Each harness is completely defined by a YAML file in `studies/01_geometry/configs/harnesses/` plus the interpreter version (`src/harness_lab/harness.py` at a git commit).
- Do not change an existing harness file without an iteration that decides to. Changing a harness changes the experiment.
- `tests/test_study_panel.py` checks that the eight study harnesses (panel v2, `configs/harnesses/`) match the golden snapshot `tests/golden/prompts_v2.json` and differ only in the factor fields; `tests/test_harness_yaml.py` does the same for panel v1 (`configs/harnesses_v1/`). If a change is intentional, create a **new** golden file in the same commit and explain why in the iteration file. Never edit a golden file by hand to make a test pass.
- New harness capabilities go into the interpreter first (with tests), then become available as YAML options.

## 5. Data and evaluation rules

- Development tasks only (seed ≥ 1000) until the protocol is frozen. Calibration and test splits are not touched.
- **Held-out test templates are never run** (no episodes, no probes) before the protocol is frozen, and never excluded because of their results. See `studies/01_geometry/protocol.md` (P1).
- The replication templates (`src/harness_lab/heldout2.py`) are likewise never run before `studies/01_geometry/FROZEN_REPLICATION.md` is committed (P12).
- The Spider main split (`run_spider.py --split main`) is likewise never run before `studies/01_geometry/FROZEN_SPIDER.md` is committed (P13). Spider itself is downloaded by `fetch_spider.sh` into `data/` (git-ignored) and never committed.
- Protocol decisions (and their reversal) are logged with a date and a reason in `studies/01_geometry/protocol.md`.
- Raw results are saved under `studies/*/results/<run name>/<timestamp>/` and committed together with the iteration file that uses them.
- Every run records the model config, harness YAML hashes and the code commit (`provenance.py`). **Do not modify `src/` or `configs/` while a run is in progress**, or the recorded code version will not match what ran.
- Delete only incomplete runs (crashed, no `usage.json`/`summary.txt`), and say so in the commit message.
- Results must never contain personal information or absolute local paths.

## 6. Running things

```bash
uv sync                      # Python 3.12 environment
uv run pytest                # must pass before every commit
```

- Inference uses MLX on Apple Silicon (16 GB machine). Make sure no other process holds a model in GPU memory (e.g. `ollama ps` must be empty), or MLX can run out of memory.
- Long runs (full episodes) take minutes to hours: run them in the background and do not poll.

## 7. Commits

- Tests pass; README checked (section 1); English only; no secrets, model weights or personal paths.
- Commit results together with the iteration file that documents them.
